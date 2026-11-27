"""Branch-A results after the DC fix (render v3) with per-hazard mixing levels, far / near recall.

    .venv/bin/python scripts/hazard_report_v3.py --windows 5 3

Model: MN04 int8 with neutral calibration (exports/calib_neutral), cache/v3. Three settings:
  generic  thresholds tuned on TUT ASC 2016 dev (full band), scored on ASC eval (unseen sites)
  SINS     thresholds tuned on the SINS tune days (every 6th minute), scored on the SINS test days (same home)
  site 24h classes/rules from ASC dev 8 kHz; thresholds from the first 24 h at the SINS home (also: global ASC 8 kHz
           thresholds, and the higher of the two)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from rsed.hazard_eval import evaluate_condition, load_condition, site_calibration
from rsed.hazard_mix import HazardWindows
from rsed.hazards import NEAR_EBR_DB, enabled_hazards

TAG = "mn04-int8"


def pct(x):
    return "—" if x != x else f"{x:.0%}"


def cell(s):
    return (f"{s['recall_micro']:.1%} (xa {pct(s['recall_far'])}, gần {pct(s['recall_near'])}) / "
            f"{s['fa_per_hour']:.2f} ({s['fa_episodes']})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+", type=float, default=[5.0, 3.0])
    ap.add_argument("--cache-dir", default="cache/v3")
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/v3_levels_report.md")
    ap.add_argument("--json", default="results/hazards/v3_levels_report.json")
    args = ap.parse_args()
    cd = args.cache_dir
    res: dict = {}
    for w in args.windows:
        for cond in ("asc_full", "sins_8k"):
            r = evaluate_condition(*load_condition(cd, TAG, cond, w, w / 2), budgets=[0.5, 1.0, 3.0, 6.0], shots="n-shots")
            res[f"w{w:g}/{cond}"] = r
            s = r["budgets"]["3"]["system"]
            print(f"w{w:g} {cond:<8} 3/h: {cell(s)}", flush=True)
        L = lambda cond, split, kind, suf="": HazardWindows.load(  # noqa: E731
            f"{cd}/hazards_{TAG}_{cond}_{split}_{kind}_w{w:g}_h{w / 2:g}{suf}.npz")
        sc = site_calibration(L("asc_8k", "tune", "mix"), L("asc_8k", "tune", "stream"),
                              L("sins_8k", "tune", "stream", "_first24h"), L("sins_8k", "test", "mix"),
                              L("sins_8k", "test", "stream"), hours_list=(24,))
        res[f"w{w:g}/site24h"] = sc
        for b in ("1", "0.5"):
            print(f"w{w:g} site 24h {b}/h: " + "  ".join(f"{c}: {cell(sc['budgets'][b][c])}"
                                                        for c in ("global", "site 24h", "max 24h")), flush=True)

    hz = [h.key for h in enabled_hazards()]
    lv = {h.key: h.ebrs for h in enabled_hazards()}
    T = ["# Branch A after the DC fix, per-hazard mixing levels (MN04 int8, neutral calibration)", "",
         __doc__.split("\n\n", 2)[2].strip(), "",
         f"Mixing levels (event-to-background ratio, dB; near = at least {NEAR_EBR_DB:g} dB): " +
         "; ".join(f"{k} {', '.join(f'{e:+g}' for e in v)}" for k, v in lv.items()) + ".", "",
         "Cells: **system recall (far, near) / false alarms per hour on test (episodes)**.", ""]
    for w in args.windows:
        T += [f"## {w:g} s windows", "", "| setting | budget | result |", "|---|---|---|"]
        for cond, lab in (("asc_full", "generic (ASC, unseen sites)"), ("sins_8k", "SINS (tuned on the same home)")):
            for b in ("0.5", "1", "3", "6"):
                T.append(f"| {lab} | {b}/h | {cell(res[f'w{w:g}/{cond}']['budgets'][b]['system'])} |")
        for b in ("3", "1", "0.5"):
            for c, lab in (("global", "home, no site calibration (ASC 8 kHz thresholds)"),
                           ("site 24h", "home, 24 h site calibration"), ("max 24h", "home, higher of the two")):
                T.append(f"| {lab} | {b}/h | {cell(res[f'w{w:g}/site24h']['budgets'][b][c])} |")
        g, s24 = res[f"w{w:g}/asc_full"]["budgets"]["3"]["per_hazard"], res[f"w{w:g}/site24h"]["budgets"]["1"]["site 24h"]["per_hazard"]
        T += ["", f"### Per hazard ({w:g} s): generic at 3/h and home with 24 h site calibration at 1/h", "",
              "| hazard | rule | generic far | generic near | delay | generic FA | home 24 h far | home 24 h near | home FA |",
              "|---|---|---|---|---|---|---|---|---|"]
        for h in hz:
            a, b = g[h], s24[h]
            T.append(f"| {h} | {a['rule']} | {pct(a['recall_far'])} | {pct(a['recall_near'])} | {a['median_delay_s']:.1f} s"
                     f" | {a['fa_episodes']} | {pct(b['recall_far'])} | {pct(b['recall_near'])} | {b['fa_episodes']} |")
        T.append("")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(T) + "\n")
    Path(args.json).write_text(json.dumps(res, indent=1, default=float))
    print(f"wrote {out} and {args.json}")


if __name__ == "__main__":
    main()
