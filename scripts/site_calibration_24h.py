"""Site calibration with the first 24 h at the site (SINS, 8 kHz): old vs new int8 export, MN04.

    .venv/bin/python scripts/site_calibration_24h.py --windows 5 3

Thresholds per hazard (classes and k-of-n rules stay those chosen on ASC 8 kHz tune):
  global  - TUT ASC 2016 dev at 8 kHz (another place, no site data)
  site 24h - the first 24 contiguous hours at the site (SINS from 30 Jan 04:38)
  max 24h  - the higher of the two
Test: SINS test days (2-5 Feb, every 6th minute, 13.6 h). Same code as the 2026-11-26 experiment
(research/benchmark_results/labelled_hazards/site_calibration_24h_windows.md); the old-model rows must reproduce it.

Needs, per variant cache dir: hazards_mn04-int8_asc_8k_tune_{mix,stream}, hazards_mn04-int8_sins_8k_tune_stream
..._first24h and hazards_mn04-int8_sins_8k_test_{mix,stream} (rsed hazards extract).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from rsed.hazard_eval import site_calibration
from rsed.hazard_mix import HazardWindows

VARIANTS = {"int8 old (ESC-50 calib)": "cache", "int8 new (neutral calib)": "cache/calib_neutral"}
COLS = ("global", "site 24h", "max 24h")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+", type=float, default=[5.0, 3.0])
    ap.add_argument("--tagger", default="mn04-int8")
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/site_calibration_24h_int8_recalibrated.md")
    ap.add_argument("--json", default="results/hazards/site_calibration_24h_int8_recalibrated.json")
    args = ap.parse_args()

    res = {}
    for w in args.windows:
        for label, cdir in VARIANTS.items():
            def load(cond, split, kind, suf=""):
                return HazardWindows.load(f"{cdir}/hazards_{args.tagger}_{cond}_{split}_{kind}_w{w:g}_h{w / 2:g}{suf}.npz")
            r = site_calibration(load("asc_8k", "tune", "mix"), load("asc_8k", "tune", "stream"),
                                 load("sins_8k", "tune", "stream", "_first24h"),
                                 load("sins_8k", "test", "mix"), load("sins_8k", "test", "stream"), hours_list=(24,))
            res[f"w{w:g}s/{label}"] = r
            for b, rb in r["budgets"].items():
                print(f"w{w:g} {label:<25} {b:>3}/h " + "  ".join(
                    f"{c}: {rb[c]['recall_micro']:.1%}/{rb[c]['fa_per_hour']:.2f}({rb[c]['fa_episodes']})" for c in COLS),
                      flush=True)

    cell = lambda v: f"{v['recall_micro']:.1%} / {v['fa_per_hour']:.2f} ({v['fa_episodes']})"  # noqa: E731
    L = ["# Site calibration with 24 h at the site: old vs new int8 export (MN04, SINS test days, 8 kHz)", "",
         "Old int8 = calibrated on ESC-50 (the model of baseline v1); new int8 = neutral calibration (CochlScene Train +",
         "FSD50K dev, baseline v1.1). global = thresholds from TUT ASC dev 8 kHz; site 24h = from the first 24 contiguous",
         "hours at the site; max 24h = higher of the two. Classes and k-of-n rules (n-shots) are those chosen on ASC.", "",
         "Cells: system recall (own detector) / false alarms per hour on the SINS test days, 13.6 h (episodes).", "",
         "| budget | window | model | global | site 24h | max 24h |", "|---|---|---|---|---|---|"]
    for b in ("3", "1", "0.5"):
        for w in args.windows:
            for label in VARIANTS:
                rb = res[f"w{w:g}s/{label}"]["budgets"][b]
                L.append(f"| {b}/h | {w:g} s | {label} | " + " | ".join(cell(rb[c]) for c in COLS) + " |")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n")
    js = Path(args.json)
    js.parent.mkdir(parents=True, exist_ok=True)
    js.write_text(json.dumps(res, indent=1, default=float))
    print(f"wrote {out} and {js}")


if __name__ == "__main__":
    main()
