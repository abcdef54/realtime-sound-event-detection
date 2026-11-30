"""Freeze Strix 2.1 (PC only for now; user decision 2026-11-30): Strix 2 + adult crying.

  8 hazards  the Strix 2 int8 head retrained with the adult crying mixtures as negatives
             (scripts/strix21_crying_negatives.py); same feature model, head choices, rules and fallback as Strix 2;
             thresholds recalibrated
  adult_cry  linear head on [x_t, mean(x_{t-1}, x_t)] of the same int8 features, i.e. 3 s of audio
             (scripts/adult_cry_context.py, k = 2), its own rule and thresholds, its own budget share (0.5/8 per hour)
  arbitration a dog bark window is reported as adult crying when the crying score there is >= 0.9
             (scripts/adult_cry_arbitration.py; scream is not arbitrated)
Stored thresholds: SINS home (first 24 h of SINS Node1, the example site, as Generation 2) and, for reference, the
hospital-like CochlScene Train draw 2 (the hospital-like board build of Strix 2). Results are copied from the
committed result files. Writes src/rsed/metadata/hazard_models/strix21_int8_site24h.json and copies the heads.

    PYTHONPATH=src .venv/bin/python scripts/freeze_strix21.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "src/rsed/metadata/hazard_models"
CRY = ROOT / "research/benchmark_results/labelled_hazards/adult_cry"
HOSPITAL_DRAW = 2


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    gen2 = json.loads((MODELS / "gen2_int8_site24h.json").read_text())
    s2 = gen2["models"]["Strix 2"]
    r21 = json.loads((CRY / "strix21/results.json").read_text())["Strix 2.1 (crying negatives)"]
    ctx = json.loads((CRY / "context.json").read_text())["k2"]
    system = json.loads((CRY / "system_strix21_cry3s.json").read_text())
    heads = {"strix21_heads_int8.npz": CRY / "strix21/strix21_heads_int8.npz",
             "strix21_adult_cry_context3s_int8.npz": CRY / "strix_int8_context3s.npz"}
    for dst, src in heads.items():
        shutil.copyfile(src, MODELS / dst)
    home, hosp = r21["home"]["thresholds"], r21["hospital"]["draw_thresholds"][HOSPITAL_DRAW]
    hazards = {}
    for k, h in s2["hazards"].items():
        hazards[k] = {**h, "primary_threshold": home[k][0], "fallback_threshold": home[k][1]}
    hazards["adult_cry"] = {"source": "head_context", "column": "context_head:adult_cry", "context_windows": 2,
                            "rule": ctx["rule"], "primary_threshold": ctx["home"][0], "fallback_threshold": ctx["home"][1]}
    sh = system["home (SINS test)"]
    hh = system["hospital-like (CochlScene Test)"]
    model = {
        "codename": "Strix 2.1", "backbone": "mn04", "frozen": "2026-11-30", "deployed": "PC only (not on the ESP32 yet)",
        "feature_model": s2["feature_model"], "feature_model_sha256": s2["feature_model_sha256"],
        "feature_model_metadata": s2["feature_model_metadata"],
        "head_file": "strix21_heads_int8.npz", "head_sha256": sha(MODELS / "strix21_heads_int8.npz"),
        "head_keys": s2["head_keys"], "head_input": s2["head_input"],
        "head_training": "Strix 2 recipe and weight decay + the 660 adult crying training mixtures as negatives",
        "context_head_file": "strix21_adult_cry_context3s_int8.npz",
        "context_head_sha256": sha(MODELS / "strix21_adult_cry_context3s_int8.npz"),
        "context_head_input": "[x_t, mean(x_{t-1}, x_t)] with x = the head input of the window (2 s windows, hop 1 s: "
                              "3 s of audio); at the first window of a stream the mean is x_t",
        "direct_audioset_classes": s2["direct_audioset_classes"],
        "arbitration": {"rename": "dog_bark", "to": "adult_cry", "when": "adult_cry score >= 0.9 in the same window",
                        "theta": 0.9},
        "hazards": hazards,
        "hospital_like_draw2_thresholds": {**{k: v for k, v in hosp.items()},
                                           "adult_cry": ctx["hospital_draws"][HOSPITAL_DRAW]},
        "results": {
            "sins_home_test": {"eight_hazards_loud_mid_0db": r21["home"]["recall"],
                               "adult_cry_loud_mid": sh["crying_events_loud_mid"]["crying"],
                               "false_alarms_8_then_9_hazards": [sh["fa8"], sh["fa9"]], "hours": sh["hours"],
                               "per_hazard_loud_recall": {k: v[0] for k, v in r21["home"]["per_hazard_recall"].items()}},
            "hospital_like_cochlscene_test_median_of_5_draws": {
                "eight_hazards_loud_mid_0db": r21["hospital"]["recall"],
                "adult_cry_loud_mid": hh["crying_events_loud_mid"]["crying"],
                "false_alarms_8_then_9_hazards": [hh["fa8"], hh["fa9"]], "false_alarms_9_per_draw": hh["fa9_draws"],
                "hours": hh["hours"], "per_hazard_loud_recall": r21["hospital"]["per_hazard_loud"]},
            "vtv_real_clip_hospital_like": {"alerts": len(system["vtv_hospital"]["alerts"]),
                                            "crying_segments_labelled_crying": system["vtv_hospital"]["crying_segments_with_crying_label"],
                                            "crying_segments": 7,
                                            "note": "the VTV clip was looked at while choosing between crying variants, "
                                                    "so it is no longer a clean test"}},
        "provenance": ["scripts/adult_cry_head.py", "scripts/adult_cry_context.py", "scripts/strix21_crying_negatives.py",
                       "scripts/adult_cry_arbitration.py", "scripts/strix21_cry3s_system.py",
                       "research/benchmark_results/labelled_hazards/adult_cry/README.md"],
    }
    doc = {"name": "Strix 2.1: Strix 2 + adult crying (int8 features, float heads)",
           "precision": gen2["precision"], "window_seconds": 2.0, "hop_seconds": 1.0,
           "calibration": gen2["calibration"] + "; hospital-like reference: CochlScene Train draw 2",
           "fallback": gen2["fallback"],
           "budget": "0.5 false alarms per hour per branch split over the 8 hazards, plus the same share (0.0625/h) "
                     "for adult crying: 0.5625/h",
           "frozen": "2026-11-30", "models": {"Strix 2.1": model}}
    out = MODELS / "strix21_int8_site24h.json"
    out.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"wrote {out.relative_to(ROOT)}; heads {list(heads)}")


if __name__ == "__main__":
    main()
