"""The background false alarms of Strix 3.2, cut out for listening in the review app (user request 2026-12-03).

The frozen false-alarm counts of Strix 3.2 (scripts/freeze_strix32.py):
  crowded hospital  CochlScene Val hospital-like scenes, hospital thresholds of calibration draw 2 (the frozen ones;
                    all 5 draws gave 8)
  quiet hospital    SINS test background, home thresholds (SINS 24 h)
Each alert episode (8 classes, one stream per background row, as counted) becomes one recording for the review app:
its background audio rendered as in the benchmark (SINS band-limited to 8 kHz), from 10 s before the alert to 4 s
after the episode, with the scores and decisions of the full-row run for both threshold sets (sliced, not re-run).
Written to results/false_alarm_review/<slug>/ (not results/real_life: these are not part of the real-life set).

    PYTHONPATH=src .venv-export/bin/python scripts/false_alarm_review.py
    RSED_REVIEW_SET=false_alarms python3 tools/real_life_review/server.py --port 8767
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import fallback_length_experiment as FL  # noqa: E402
import freeze_strix32 as S32  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402
import real_life_run as RR  # noqa: E402

OUT = ROOT / "results/false_alarm_review"
PRE, POST = 10.0, 4.0
KEYS = ["explosion", "glass_break", "scream", "alarm", "siren", "dog_bark", "adult_cry", "baby_cry"]  # as model_pc.json


def decisions(hw, thr, spec) -> dict:
    """fired (W, 8) after the relabelling rules, onsets (W,), scores (W, 8) on an hw holding the merged column."""
    from rsed.context.alerts import episode_starts
    sc = np.column_stack([hw.probs([S32.COL[k]]) for k in KEYS])
    fired = np.column_stack([G.decide(hw.probs([S32.COL[k]]), hw.row, S32.RULES[k], *thr[k]) for k in KEYS])
    for arb in spec["arbitration"]:
        i, j = KEYS.index(arb["rename"]), KEYS.index(arb["to"])
        moved = fired[:, i] & (sc[:, j] >= arb["theta"])
        fired[moved, i] = False
        fired[moved, j] = True
    return {"fired": fired, "onset": episode_starts(fired.any(1), hw.row), "scores": sc}


def main() -> None:
    import soundfile as sf
    from rsed.hazard_mix import EventAudio, band_limit, render
    from rsed.memguard import start_memory_guard
    start_memory_guard(3500)
    FL.use((3, "equal", "logit"))
    spec = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix32_int8_site24h.json").read_text())["models"]["Strix 3.2"]
    fin = FL.final_heads()
    sw = lambda part: G.score_windows(None, G.load(part), fin)  # noqa: E731
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))
    draw = G.calibration_draws(G.score_windows(None, cal, fin))[A.HOSPITAL_DRAW]
    del cal
    sets = {"hospital": S32.system(draw), "home": S32.system(sw("sins_8k_tune_stream_w2_h1_first24h"))}
    for env, (thr, off) in sets.items():  # the frozen thresholds
        ref = spec["hazards"] if env == "home" else None
        for k in KEYS:
            t = spec["hazards"][k]["primary_threshold"] if ref else spec["hospital_like_draw2_thresholds"][k][0]
            assert abs(thr[k][0] - t) < 1e-6, (env, k, thr[k][0], t)
    events = EventAudio({k: str(ROOT / v) for k, v in E.ROOTS.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    summary = []
    for part, env, tag in (("cochl_full_val_stream_w2_h1", "hospital", "cochl_val"), ("sins_8k_test_stream_w2_h1", "home", "sins_test")):
        hw0 = sw(part)
        man = E.manifest(part)
        dec = {e: decisions(S32.merged(hw0, sets[e][1]), sets[e][0], spec) for e in sets}
        d = dec[env]
        n_fa = int(d["onset"].sum())
        print(f"{part}: {n_fa} false alarms with the {env} thresholds", flush=True)
        for n, i in enumerate(np.flatnonzero(d["onset"]), 1):
            r = hw0.row[i]
            j = i
            while j + 1 < len(hw0.row) and hw0.row[j + 1] == r and d["fired"][j + 1].any():
                j += 1
            row = hw0.rows[r]
            y, _, _ = render(row, events)
            if man.meta.get("bandwidth") == "8k":
                y = band_limit(y)
            a = max(0.0, float(hw0.start_s[i]) + 2 - PRE)
            b = min(len(y) / 32000, float(hw0.start_s[j]) + 2 + POST)
            hz = sorted({KEYS[q] for q in np.flatnonzero(d["fired"][i:j + 1].any(0))})
            slug = f"{tag}_{n:02d}_{'_'.join(hz)}"
            wav = OUT / "_audio" / f"{slug}.wav"
            wav.parent.mkdir(parents=True, exist_ok=True)
            sf.write(wav, y[int(a * 32000):int(b * 32000)], 32000, subtype="PCM_16")
            RR.OUT = OUT
            RR.prepare(wav, 1)
            win = [q for q in np.flatnonzero(hw0.row == r) if a - 1e-6 <= hw0.start_s[q] and hw0.start_s[q] + 2 <= b + 1e-6]
            doc = {"model": "Strix 3.2 (int8)", "source": "pc", "hazards": KEYS,
                   "rules": {k: S32.RULES[k] for k in KEYS},
                   "thresholds": {e: {k: list(sets[e][0][k]) for k in KEYS} for e in sets},
                   "window_seconds": 2.0, "hop_seconds": 1.0,
                   "window_starts": [round(float(hw0.start_s[q]) - a, 3) for q in win],
                   "scores_by_set": {e: [[round(float(v), 6) for v in dec[e]["scores"][q]] for q in win] for e in sets},
                   "decisions": {e: {"fired": dec[e]["fired"][win].astype(int).tolist(),
                                     "onset": dec[e]["onset"][win].astype(int).tolist()} for e in sets},
                   "benchmark": {"part": part, "row": int(r), "scene": row.scene, "background": row.bg_key,
                                 "excerpt_s": [round(a, 2), round(b, 2)], "counted_with": env}}
            doc["scores"] = doc["scores_by_set"]["hospital"]
            (OUT / slug / "model_pc.json").write_text(json.dumps(doc) + "\n")
            meta = json.loads((OUT / slug / "meta.json").read_text())
            meta["title"] = (f"Báo nhầm {n}/{n_fa} · {'CochlScene Val, ' + row.scene + ' · ngưỡng bệnh viện đông người' if env == 'hospital' else 'SINS test · ngưỡng nhà yên tĩnh'}"
                             f" · mô hình báo: {', '.join(hz)}")
            (OUT / slug / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
            summary.append({"slug": slug, "set": env, "scene": row.scene, "background": row.bg_key, "hazards": hz,
                            "alert_at_s_in_excerpt": round(float(hw0.start_s[i]) + 2 - a, 2)})
            print(f"  {slug}: {row.bg_key} {a:.0f}-{b:.0f} s", flush=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
