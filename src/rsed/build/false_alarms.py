"""The background false alarms of a frozen detector, cut out for listening in the review app (user request 2026-12-03).

  crowded hospital  CochlScene Val hospital-like scenes, the bundle's hospital thresholds
  quiet hospital    SINS test background, the bundle's home thresholds
Each alert episode (one stream per background row, as the evaluation counts them) becomes one recording of the
store "false_alarm_review_<bundle>" (one store per detector: the recordings and labels of two detectors never mix): its background audio rendered as in the benchmark (SINS band-limited to 8 kHz), from
PRE_S before the alert to POST_S after the episode, with the detector output of the full-row run at both sites
(sliced, not re-run). Review: `rsed review false-alarms --model <bundle>`.
"""
from __future__ import annotations

import numpy as np

from ..detector import Decisions, Detector
from ..reallife.run import model_document
from ..reallife.store import RecordingStore, write_json
from . import data
from .extract import EVENT_ROOTS
from .freeze import hazard_specs
from .recipe import Recipe
from .system import System

PRE_S, POST_S = 10.0, 4.0


def store_name(bundle: str) -> str:
    """The recording store of one detector's false alarms."""
    return f"false_alarm_review_{bundle}"
BACKGROUNDS = ((data.VAL_STREAM, "hospital", "cochl_val", "CochlScene Val, {scene} · ngưỡng bệnh viện đông người"),
               (data.SINS_PARTS["home_bg"], "home", "sins_test", "SINS test · ngưỡng nhà yên tĩnh"))


def cut(recipe: Recipe, det: Detector, store: RecordingStore | None = None) -> list[dict]:
    import soundfile as sf

    from ..hazards.mixtures import EventAudio, band_limit, render
    from ..memguard import start_memory_guard
    from ..detector.features import FeatureLayout
    from .heads import heads as train_heads
    start_memory_guard(3500)
    store = store or RecordingStore.named(store_name(recipe.name))
    cache = data.FeatureCache(recipe.features_key, FeatureLayout.load(recipe.feature_metadata), recipe.window_features)
    final = train_heads(recipe, cache)[0]["final"]
    system = System(hazard_specs(recipe), recipe.fallback, recipe.budget_per_hour, det.spec.relabelling)
    events = EventAudio(EVENT_ROOTS)
    audio_dir = store.root / "_audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    for part, site, tag, title in BACKGROUNDS:
        scored = system.score(cache.part(part), final)
        hw, man = scored.hw, data.manifest(part)
        by_site = {}
        for s in det.spec.sites:
            probs = np.column_stack([system.probs(scored, det.site(s), k) for k in det.keys])
            by_site[s] = det.decide(probs, hw.row, s)
        d = by_site[site]
        print(f"{part}: {int(d.onset.sum())} false alarms with the {site} thresholds", flush=True)
        for n, i in enumerate(np.flatnonzero(d.onset), 1):
            r, j = hw.row[i], i
            while j + 1 < len(hw.row) and hw.row[j + 1] == r and d.fired[j + 1].any():
                j += 1
            row = hw.rows[r]
            y, _, _ = render(row, events)
            if man.meta.get("bandwidth") == "8k":
                y = band_limit(y)
            win = det.spec.window_seconds
            a = max(0.0, float(hw.start_s[i]) + win - PRE_S)
            b = min(len(y) / 32000, float(hw.start_s[j]) + win + POST_S)
            hz = sorted({det.keys[q] for q in np.flatnonzero(d.fired[i:j + 1].any(0))})
            slug = f"{tag}_{n:02d}_{'_'.join(hz)}"
            wav = audio_dir / f"{slug}.wav"
            sf.write(wav, y[int(a * 32000):int(b * 32000)], 32000, subtype="PCM_16")
            store.prepare(wav, 1, slug)
            idx = [q for q in np.flatnonzero(hw.row == r) if a - 1e-6 <= hw.start_s[q] and hw.start_s[q] + win <= b + 1e-6]
            sliced = {s: Decisions(x.keys, x.scores[idx], x.primary[idx], x.fired[idx], x.onset[idx]) for s, x in by_site.items()}
            doc = model_document(det, [round(float(hw.start_s[q]) - a, 3) for q in idx], sliced, "pc")
            doc["benchmark"] = {"part": part, "row": int(r), "scene": row.scene, "background": row.bg_key,
                                "excerpt_s": [round(a, 2), round(b, 2)], "counted_with": site}
            write_json(store.model_file(slug, recipe.name), doc, indent=None)
            meta = store.meta(slug)
            meta["title"] = (f"Báo nhầm {n}/{int(d.onset.sum())} · {title.format(scene=row.scene)}"
                             f" · mô hình báo: {', '.join(hz)}")
            write_json(store.path(slug) / "meta.json", meta)
            summary.append({"slug": slug, "set": site, "scene": row.scene, "background": row.bg_key, "hazards": hz,
                            "alert_at_s_in_excerpt": round(float(hw.start_s[i]) + win - a, 2)})
            print(f"  {slug}: {row.bg_key} {a:.0f}-{b:.0f} s", flush=True)
    write_json(store.root / "summary.json", summary)
    return summary
