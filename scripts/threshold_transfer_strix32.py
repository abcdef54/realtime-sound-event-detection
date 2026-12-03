"""Strix 3.2: false alarms of each threshold set on each background (user question 2026-12-03).

The quiet (SINS 24 h) and the crowded (CochlScene calibration draw 2) thresholds, each run on the SINS test background
(13.6 h) and on the CochlScene Val hospital-like background (6.5 h): automatic counts (8 classes, as
scripts/freeze_strix32.py). Shows what the higher real-life recall of the quiet thresholds costs in a noisy place.
Writes research/benchmark_results/labelled_hazards/strix32/threshold_transfer.json.

    PYTHONPATH=src .venv/bin/python scripts/threshold_transfer_strix32.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import fallback_length_experiment as FL  # noqa: E402
import freeze_strix32 as S32  # noqa: E402


def main() -> None:
    from rsed.hazard_eval import stream_hours
    D, _ = FL.load_data()
    FL.use((3, "equal", "logit"))
    sets = {"home": S32.system(D["home_cal"]), "hospital": S32.system(D["cal_final"][A.HOSPITAL_DRAW])}
    out = {}
    for name, (thr, off) in sets.items():
        for bg, key in (("home_bg", "sins_test"), ("val", "cochlscene_val_hospital_like")):
            n = S32.false_alarms(S32.merged(D[bg], off), thr)
            h = float(stream_hours(D[bg]).sum())
            out.setdefault(f"{name}_thresholds", {})[key] = {"false_alarms": n, "hours": h, "per_hour": n / h}
    (S32.OUT / "threshold_transfer.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
