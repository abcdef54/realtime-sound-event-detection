"""Branch-A results report, written to be read without the code.

    .venv/bin/python scripts/hazard_report.py --windows 5 3 --cache-dir cache/v5 --tagger mn04

Main number = recall at the levels where an alert is required (Hazard.alert_min_ebr: from +6 dB, baby cry from
0 dB; decided by ear, metadata/far_near_ladder_review.csv). Lower levels are reported per level for reference.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from rsed.hazard_eval import evaluate_condition, load_condition, site_calibration
from rsed.hazard_mix import HazardWindows
from rsed.hazards import enabled_hazards

LEVELS = ("+0", "+6", "+10", "+12", "+20", "+30")
LEVEL_HEAD = {"+12": "+12 dB (scream only)"}
INTRO = """\
## How to read this report
**Where the device is installed** (two situations):
- **Unseen site** (TUT ASC: streets, offices, cafes, home...): one generic threshold set, chosen on other places;
  no calibration at the site. Full band.
- **Home with 24 h calibration** (SINS, a real home recorded for days; 8 kHz): the device listens for its first
  24 h, then re-chooses its thresholds. Closest to a fixed install in a hospital room.

**How loud the hazard is**, as the event-to-background ratio (EBR) in dB, chosen by ear:
- 0 dB "the neighbour's dog": reference only (a miss is acceptable), except baby cry;
- +6 dB "a dog in the back yard while watching TV", +10 dB, +20 / +30 dB "4-5 m away": an alert is required.

**Main number** = recall over the levels where an alert is required. False alarms are counted on long recordings
of ordinary sound (no hazards) at the same place: per hour and as a count (episodes).
"""


def pct(x):
    return "—" if x != x else f"{x:.0%}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+", type=float, default=[5.0, 3.0])
    ap.add_argument("--cache-dir", default="cache/v5")
    ap.add_argument("--tagger", default="mn04", help="mn04 = PyTorch fp32 (GPU); mn04-int8 = the exported int8 model")
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/report_v4.md")
    ap.add_argument("--json", default="results/hazards/report_v4.json")
    args = ap.parse_args()
    cd, TAG = args.cache_dir, args.tagger
    res: dict = {}
    for w in args.windows:
        res[f"w{w:g}/unseen"] = evaluate_condition(*load_condition(cd, TAG, "asc_full", w, w / 2),
                                                   budgets=[1.0, 3.0], shots="n-shots")
        L = lambda cond, split, kind, suf="": HazardWindows.load(  # noqa: E731
            f"{cd}/hazards_{TAG}_{cond}_{split}_{kind}_w{w:g}_h{w / 2:g}{suf}.npz")
        res[f"w{w:g}/home"] = site_calibration(L("asc_8k", "tune", "mix"), L("asc_8k", "tune", "stream"),
                                               L("sins_8k", "tune", "stream", "_first24h"), L("sins_8k", "test", "mix"),
                                               L("sins_8k", "test", "stream"), hours_list=(24,), budgets=(1.0, 0.5))
        u, h = res[f"w{w:g}/unseen"]["budgets"]["3"]["system"], res[f"w{w:g}/home"]["budgets"]["1"]["site 24h"]
        print(f"w{w:g} unseen 3/h: {u['recall_required']:.1%} / {u['fa_per_hour']:.2f}  |  home 24h 1/h: "
              f"{h['recall_required']:.1%} / {h['fa_per_hour']:.2f}", flush=True)

    def points(w):
        U, H = res[f"w{w:g}/unseen"]["budgets"], res[f"w{w:g}/home"]["budgets"]
        return [("unseen site, budget 3/h", U["3"]["system"]), ("unseen site, budget 1/h", U["1"]["system"]),
                ("home, 24 h calibration, budget 1/h", H["1"]["site 24h"]),
                ("home, 24 h calibration, budget 0.5/h", H["0.5"]["site 24h"]),
                ("home, higher of generic and site thresholds, 1/h", H["1"]["max 24h"]),
                ("home, no calibration (generic 8 kHz thresholds), 1/h", H["1"]["global"])]

    model = "MN04 int8 (neutral calibration)" if TAG.endswith("-int8") else "MN04 fp32 (PyTorch)"
    T = ["# Branch A: labelled hazards from the AudioSet head (" + model + ")", "", INTRO]
    T += ["## 1. Main results", "", "| situation | " + " | ".join(f"{w:g} s: recall / FA per hour (count)"
                                                                     for w in args.windows) + " |",
          "|---|" + "---|" * len(args.windows)]
    for i, (lab, _) in enumerate(points(args.windows[0])):
        cells = [points(w)[i][1] for w in args.windows]
        T.append(f"| {lab} | " + " | ".join(f"**{s['recall_required']:.1%}** / {s['fa_per_hour']:.2f} ({s['fa_episodes']})"
                                           for s in cells) + " |")
    for w in args.windows:
        T += ["", f"## 2. Recall per level, {w:g} s windows", "",
              "| situation | " + " | ".join(LEVEL_HEAD.get(e, f"{e} dB") for e in LEVELS) + " |",
              "|---|" + "---|" * len(LEVELS)]
        for lab, s in points(w)[:4]:
            T.append(f"| {lab} | " + " | ".join(pct(s["recall_by_ebr"].get(e, float("nan"))) for e in LEVELS) + " |")
    for w in args.windows:
        g = res[f"w{w:g}/unseen"]["budgets"]["3"]["per_hazard"]
        hh = res[f"w{w:g}/home"]["budgets"]["1"]["site 24h"]["per_hazard"]
        T += ["", f"## 3. Per hazard, {w:g} s windows (unseen site at 3/h, home with 24 h calibration at 1/h)", "",
              "Main recall over the levels from 'alert from'; then home recall per level (— = level not used for "
              "that hazard).", "",
              "| hazard | alert from | unseen: recall | unseen: delay | unseen: FA | home: recall | home: FA | "
              + " | ".join(f"home {e} dB" for e in LEVELS) + " |", "|---|---|---|---|---|---|---|" + "---|" * len(LEVELS)]
        for hz in enabled_hazards():
            a, b = g[hz.key], hh[hz.key]
            lv = " | ".join(pct(b["recall_by_ebr"].get(e, float("nan"))) for e in LEVELS)
            T.append(f"| {hz.key} | {hz.alert_min_ebr:+g} dB | {pct(a['recall_required'])} | {a['median_delay_s']:.1f} s"
                     f" | {a['fa_episodes']} | {pct(b['recall_required'])} | {b['fa_episodes']} | {lv} |")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(T) + "\n")
    Path(args.json).write_text(json.dumps(res, indent=1, default=float))
    print(f"wrote {out} and {args.json}")


if __name__ == "__main__":
    main()
