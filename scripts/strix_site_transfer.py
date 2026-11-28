"""Cross-score intact MN04 Strix threshold sets on SINS and hospital-like CochlScene."""
import json
from pathlib import Path

import numpy as np

from cochl_report import keep_scenes
from site_window_report import BANDS, band
from strix_hospital_calibration import SCENES, SEEDS
from strix_site_experiment import HEADS
from rsed.hazard_eval import apply_detectors, choose_threshold_rule, keep_hazards, scores, stream_hours, tune_detector
from rsed.hazard_head import LinearHead, apply_hybrid, hybrid_hazards
from rsed.hazard_mix import HazardWindows
from rsed.hazards import enabled_hazards
from rsed.memguard import start_memory_guard


def run():
    head = LinearHead.load(HEADS["mn04"])
    hz = hybrid_hazards(enabled_hazards(), head, {k: {"source": "head"} for k in ("glass_break", "scream", "fire")})
    per = 0.5 / len(hz)

    def load(part, scenes=None):
        hw = HazardWindows.load(f"cache/v6/hazards_mn04_{part}.npz")
        assert hw.meta["render_version"] == 4 and not hw.meta["errors"] and hw.meta.get("limit_peak", True)
        return apply_hybrid(keep_scenes(hw, scenes), head)

    home = load("sins_8k_tune_stream_w2_h1_first24h")
    hospital = load("cochl_full_tune_stream_w2_h1", SCENES)
    test = {name: (load(prefix+"_test_mix_w2_h1", scenes), load(prefix+"_test_stream_w2_h1", scenes))
            for name, prefix, scenes in (("home", "sins_8k", None), ("hospital", "cochl_full", SCENES))}
    calibration = [("home", None, home, np.ones(len(home.row), bool), stream_hours(home).sum())]
    scenes = np.array([r.scene for r in hospital.rows])
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        rows = np.concatenate([rng.permutation(np.flatnonzero(scenes == s))[:2160] for s in SCENES])
        hours = stream_hours(hospital)[rows].sum()
        assert np.isclose(hours, 24)
        calibration.append(("hospital", seed, hospital, np.isin(hospital.row, rows), hours))
    for site, _, hw, _, _ in calibration:
        assert {r.bg_key for r in hw.rows}.isdisjoint(r.bg_key for t in test[site] for r in t.rows)

    out = []
    for rules in ("asc_8k", "asc_full"):
        tm = keep_hazards(load(rules+"_tune_mix_w2_h1"), [h.key for h in hz])
        ts = load(rules+"_tune_stream_w2_h1")
        generic = {h.key: tune_detector(h, tm, ts, per, "n-shots") for h in hz}
        for site, seed, hw, mask, hours in calibration:
            dets = {k: dict(d, threshold=choose_threshold_rule(scores(hw, d["classes"])[mask], hw.row[mask],
                                                               hours, per, tuple(d["rule"])))
                    for k, d in generic.items()}
            for target, (mix, bg) in test.items():
                r = apply_detectors(dets, mix, bg, hz)
                ph = {h.key: r["per_hazard"][h.key] for h in hz if h.recall_scored}
                out.append(dict(rules=rules, site=site, seed=seed, target=target,
                                bands=[band(ph, v) for v in BANDS.values()], fa=r["fa_episodes"],
                                rate=r["fa_per_hour"], hours=r["test_hours"]))
    return out


if __name__ == "__main__":
    start_memory_guard(6500)
    Path("results/hazards/strix_site_transfer.json").write_text(json.dumps(run(), indent=1))
