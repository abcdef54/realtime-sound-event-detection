"""Paired Strix evaluation with float32 mixtures that retain the background level at every EBR."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from cochl_report import keep_scenes
from site_window_report import BANDS, band
from strix_site_experiment import HEADS
from rsed.datasets.cochlscene import GROUPS
from rsed.hazard_eval import (apply_detectors, choose_threshold_rule, event_hits, keep_hazards, scores,
                              stream_hours, tune_detector)
from rsed.hazard_head import LinearHead, apply_hybrid, hybrid_hazards
from rsed.hazard_mix import EventAudio, HazardWindows, MixRow, SR, band_limit, extract, render
from rsed.hazards import canonical_key, enabled_hazards
from rsed.memguard import start_memory_guard
from rsed.taggers import load_tagger

CACHE = Path("cache/v6")
OUT = Path("cache/strix_unlimited_mix")
ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}
CONDITIONS = ("sins_8k", "asc_full", "cochl_full")


def path(model, part, root=CACHE):
    return root / f"hazards_{model}_{part}.npz"


def extract_test():
    models = [load_tagger(m, "cuda", "checkpoints", "fp32") for m in HEADS]
    for cond in CONDITIONS:
        part = f"{cond}_test_mix_w2_h1"
        with np.load(path("mn04", part)) as z:
            rows = [MixRow(**r) for r in json.loads(str(z["rows_json"]))]
        bw = "8k" if cond == "sins_8k" else "full"
        if cond == "sins_8k":
            verify_fireworks(next(r for r in rows if r.hazard == "fireworks"))
        outputs = extract(models, rows, ROOTS, bandwidths=(bw,), window_seconds=2, hop_seconds=1,
                          num_workers=8, batch_size=8, embeddings=True, limit_peak=False,
                          extra_meta={"condition": cond, "split": "test", "kind": "mix"}, progress=False)
        for (model, _), hw in outputs.items():
            if hw.meta["errors"] or not np.isfinite(hw.logits).all():
                raise ValueError(hw.meta["errors"] or "nonfinite features")
            hw.save(path(model, part, OUT))
        print(cond, len(rows), "rows", flush=True)


def verify_fireworks(row):
    events = EventAudio(ROOTS)
    bg, _, _ = render(replace(row, hazard=""), events)
    mixtures = []
    foreground = []
    for db in (6, 10, 20):
        y, onset, _ = render(replace(row, ebr=db), events, limit_peak=False)
        np.testing.assert_array_equal(y[:int(onset * SR)], bg[:int(onset * SR)])
        mixtures.append(y)
        foreground.append(band_limit(y) - band_limit(bg))
    rms = [np.sqrt(np.mean(f.astype(float)**2)) for f in foreground]
    steps = 20 * np.log10(np.array(rms[1:]) / rms[:-1])
    np.testing.assert_allclose(steps, [4, 10], atol=0.001)
    print("Fireworks background prefix identical; foreground steps (dB)", steps,
          "float peaks", [float(np.abs(y).max()) for y in mixtures], flush=True)


def evaluate(model):
    head = LinearHead.load(HEADS[model])
    hz = hybrid_hazards(enabled_hazards(), head,
                        {k: {"source": "head"} for k in ("glass_break", "scream", "fire")})
    per = 0.5 / len(hz)

    def load(part, root=CACHE):
        return apply_hybrid(HazardWindows.load(path(model, part, root)), head)

    def generic(cond):
        mix = keep_hazards(load(f"{cond}_tune_mix_w2_h1"), [h.key for h in hz])
        bg = load(f"{cond}_tune_stream_w2_h1")
        return {h.key: tune_detector(h, mix, bg, per, "n-shots") for h in hz}

    full = generic("asc_full")
    output = {}
    for cond in CONDITIONS:
        part = f"{cond}_test_mix_w2_h1"
        old, new = load(part), load(part, OUT)
        assert old.rows == new.rows and new.meta["limit_peak"] is False
        for attr in ("row", "start_s", "onset", "offset"):
            np.testing.assert_equal(getattr(old, attr), getattr(new, attr))
        bg = load(f"{cond}_test_stream_w2_h1")
        generic_dets = generic("asc_8k") if cond == "sins_8k" else full
        groups = {"all": None}
        cal = None
        if cond == "sins_8k":
            cal = load("sins_8k_tune_stream_w2_h1_first24h")
        if cond == "cochl_full":
            cal = load("cochl_full_val_stream_w2_h1")
            groups["hospital"] = set(GROUPS["hospital_approx"])
        for group, scenes in groups.items():
            dets = generic_dets.copy()
            if cal is not None:
                site = keep_scenes(cal, scenes)
                hours = float(stream_hours(site).sum())
                for key, d in generic_dets.items():
                    t = choose_threshold_rule(scores(site, d["classes"]), site.row, hours, per, tuple(d["rule"]))
                    dets[key] = dict(d, threshold=t)
            result = {}
            paired = {}
            for label, mix in (("original", old), ("unlimited", new)):
                test = keep_scenes(mix, scenes)
                r = apply_detectors(dets, test, keep_scenes(bg, scenes), hz)
                keys = np.array([canonical_key(row.hazard) for row in test.rows])
                # Each event at each tested level contributes one paired decision.
                own = np.zeros(len(keys), dtype=bool)
                for h in hz:
                    if h.recall_scored:
                        d = dets[h.key]
                        hits, _ = event_hits(scores(test, d["classes"]), d["threshold"], test, d["rule"])
                        own |= (keys == h.key) & hits
                paired[label] = own
                scored = {h.key: r["per_hazard"][h.key] for h in hz if h.recall_scored}
                result[label] = dict(bands=[band(scored, levels) for levels in BANDS.values()],
                                     fa=r["fa_episodes"], hours=r["test_hours"], per_hazard=scored)
            result["gained"] = int(np.count_nonzero(paired["unlimited"] & ~paired["original"]))
            result["lost"] = int(np.count_nonzero(paired["original"] & ~paired["unlimited"]))
            output[f"{cond}/{group}"] = result
    return output


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--extract", action="store_true")
    args = ap.parse_args()
    start_memory_guard(6500)
    if args.extract:
        extract_test()
    else:
        results = {m: evaluate(m) for m in HEADS}
        Path("results/hazards/strix_mixer.json").write_text(json.dumps(results, indent=1))
