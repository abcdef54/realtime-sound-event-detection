"""Freeze Strix 3.1 (PC only; user choice 2026-12-01): Strix 3 with another evidence-accumulation fallback.

Fallback of Strix 3 (and Strix 2): s_t + 0.7 s_(t-1) + 0.49 s_(t-2) of the probabilities. Strix 3.1: the sum of the
log-odds of the last 3 windows, equal weights (variant "3 windows, equal, logit" of
scripts/fallback_length_experiment.py, option B of its report). Everything else is Strix 3: feature model, heads,
linear layer, primary rules and thresholds, relabelling rules. Only the fallback thresholds change (recalibrated
with the same budget; home SINS 24 h, hospital-like calibration-user draw 2).

    PYTHONPATH=src .venv/bin/python scripts/freeze_strix31.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import fallback_length_experiment as X  # noqa: E402

MODELS = ROOT / "src/rsed/metadata/hazard_models"
VARIANT = "3 windows, equal, logit"
RULE = {"windows": 3, "weights": "equal", "values": "logit"}


def main() -> None:
    res = json.loads((X.OUT / "results.json").read_text())["variants"]
    b, cur = res[VARIANT], res[X.CURRENT]
    assert X.variants()[VARIANT] == (RULE["windows"], RULE["weights"], RULE["values"])
    s3 = json.loads((MODELS / "strix3_int8_site24h.json").read_text())
    m3 = s3["models"]["Strix 3"]
    home = b["home"]["thresholds"]
    hosp = b["hospital_val"]["thresholds_draws"][A.HOSPITAL_DRAW]
    # primary thresholds and the Strix 3 fallback thresholds must be the frozen ones (same calibration, same heads)
    for k, h in m3["hazards"].items():
        assert abs(home[k][0] - h["primary_threshold"]) < 1e-6, k
        assert abs(cur["home"]["thresholds"][k][1] - h["fallback_threshold"]) < 1e-5, k
        assert abs(hosp[k][0] - m3["hospital_like_draw2_thresholds"][k][0]) < 1e-6, k
    hazards = {k: {**h, "fallback_threshold": home[k][1]} for k, h in m3["hazards"].items()}

    def home_res(r):
        h = r["home"]
        return {"eight_hazards_loud_mid_0db": h["recall8"], "per_hazard_loud_mid_0db": h["per_hazard"],
                "false_alarms_9": h["fa9"], "false_alarms_9_per_hour": h["fa9"] / h["hours"], "hours": h["hours"],
                "median_delay_s": h["median_delay_s"]}

    def hosp_res(r):
        return {"held_out_pooled_9_loud_mid": r["hospital_held_out"]["pooled9"],
                "held_out_per_hazard_loud_mid_0db": r["hospital_held_out"]["per_hazard"],
                "cochlscene_val_false_alarms_9": r["hospital_val"]["fa9"],
                "cochlscene_val_false_alarms_9_per_hour": r["hospital_val"]["fa9"] / r["hospital_val"]["hours"],
                "val_hours": r["hospital_val"]["hours"]}
    model = {
        **{k: v for k, v in m3.items() if k not in ("codename", "results", "hazards", "hospital_like_draw2_thresholds",
                                                    "provenance")},
        "codename": "Strix 3.1", "frozen": "2026-12-01", "deployed": "PC only (not on the ESP32 yet)",
        "fallback_rule": {**RULE, "definition": "after two consecutive primary misses, the sum of the log-odds (clipped at "
                          "+-13.8) of the last 3 windows (equal weights; history reset at a primary hit and at the start "
                          "of a stream) >= fallback_threshold; scripts/strix_fallback.make_fallback",
                          "replaces": "Strix 3: s_t + 0.7 s_(t-1) + 0.49 s_(t-2) of the probabilities"},
        "hazards": hazards,
        "hospital_like_draw2_thresholds": {k: list(v) for k, v in hosp.items()},
        "results": {
            "note": "scripts/fallback_length_experiment.py: home = SINS test with SINS 24 h thresholds; hospital-like = "
                    "held-out mixtures (heads refitted without the hold-out, thresholds of the 5 calibration-user draws, "
                    "mean) and CochlScene Val hospital-like false alarms (median of the draws). CochlScene Test was not "
                    "used, so the Strix 3 hospital-like Test numbers do not apply to Strix 3.1",
            "strix31": {"home_sins_test": home_res(b), "hospital_like": hosp_res(b)},
            "strix3_same_setup": {"home_sins_test": home_res(cur), "hospital_like": hosp_res(cur)},
            "real_life_alerts_hospital_draw2": {"recordings": b["real_life"]["recordings"],
                                                "strix31": b["real_life"]["alerts"], "strix3": cur["real_life"]["alerts"]}},
        "provenance": ["scripts/freeze_strix31.py", "scripts/fallback_length_experiment.py", "scripts/strix_fallback.py",
                       *m3["provenance"]],
    }
    doc = {**{k: v for k, v in s3.items() if k != "models"},
           "name": "Strix 3.1: Strix 3 with a 3-window log-odds evidence-accumulation fallback",
           "frozen": "2026-12-01", "models": {"Strix 3.1": model}}
    (MODELS / "strix31_int8_site24h.json").write_text(json.dumps(doc, indent=1) + "\n")
    print("wrote src/rsed/metadata/hazard_models/strix31_int8_site24h.json", flush=True)


if __name__ == "__main__":
    main()
