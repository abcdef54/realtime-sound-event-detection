"""Repeat paired 24/48-hour threshold calibration on full-band CochlScene hospital-like scenes."""
import json
from pathlib import Path

import numpy as np

from cochl_report import keep_scenes
from site_window_report import BANDS, band
from strix_site_experiment import HEADS
from rsed.datasets.cochlscene import GROUPS
from rsed.hazard_eval import apply_detectors, choose_threshold_rule, keep_hazards, scores, stream_hours, tune_detector
from rsed.hazard_head import LinearHead, apply_hybrid, hybrid_hazards
from rsed.hazard_mix import HazardWindows
from rsed.hazards import enabled_hazards
from rsed.memguard import start_memory_guard

SCENES = sorted(GROUPS["hospital_approx"])
SEEDS = range(5)


def evaluate(model):
    head = LinearHead.load(HEADS[model])
    hazards = hybrid_hazards(enabled_hazards(), head, {k: {"source": "head"} for k in ("glass_break", "scream", "fire")})

    def load(part, scenes=None):
        hw = HazardWindows.load(f"cache/v6/hazards_{model}_{part}_w2_h1.npz")
        if hw.meta["errors"] or hw.meta["render_version"] != 4 or not hw.meta.get("limit_peak", True):
            raise ValueError(f"unexpected cache metadata for {part}")
        return apply_hybrid(keep_scenes(hw, scenes), head)

    per = 0.5 / len(hazards)
    tm = keep_hazards(load("asc_full_tune_mix"), [h.key for h in hazards])
    ts = load("asc_full_tune_stream")
    generic = {h.key: tune_detector(h, tm, ts, per, "n-shots") for h in hazards}
    del tm, ts
    train = load("cochl_full_tune_stream", SCENES)
    mix = load("cochl_full_test_mix", SCENES)
    bg = load("cochl_full_test_stream", SCENES)
    assert {r.bg_key for r in train.rows}.isdisjoint(r.bg_key for r in bg.rows + mix.rows)
    np.testing.assert_allclose(stream_hours(train) * 3600, 10, atol=0.001)
    scene = np.array([r.scene for r in train.rows])
    train_scores = {k: scores(train, d["classes"]) for k, d in generic.items()}
    def score(dets, hours, seed):
        result = apply_detectors(dets, mix, bg, hazards)
        ph = {h.key: result["per_hazard"][h.key] for h in hazards if h.recall_scored}
        return dict(seed=seed, hours=hours, fa=result["fa_episodes"], fa_h=result["fa_per_hour"],
                         test_hours=result["test_hours"], bands=[band(ph, levels) for levels in BANDS.values()],
                         per_hazard=result["per_hazard"])

    runs = [score(generic, 0, None)]
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        order = [rng.permutation(np.flatnonzero(scene == s)) for s in SCENES]
        for hours in (24, 48):
            rows = np.concatenate([idx[:hours * 90] for idx in order])
            assert len(np.unique(rows)) == hours * 360
            mask = np.isin(train.row, rows)
            dets = {k: dict(d, threshold=choose_threshold_rule(train_scores[k][mask], train.row[mask],
                                                               hours, per, tuple(d["rule"])))
                    for k, d in generic.items()}
            runs.append(score(dets, hours, seed))
    return runs, [r.bg_key for r in train.rows + bg.rows + mix.rows]


if __name__ == "__main__":
    start_memory_guard(6500)
    results = {}
    reference = None
    for model in HEADS:
        results[model], keys = evaluate(model)
        if reference is not None:
            assert reference == keys
        reference = keys
        print(model, [(r["seed"], r["hours"], r["bands"][:2], r["fa"]) for r in results[model]], flush=True)
    Path("results/hazards/strix_hospital_calibration.json").write_text(json.dumps(results, indent=1))
