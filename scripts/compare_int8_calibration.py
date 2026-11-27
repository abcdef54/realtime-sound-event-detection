"""Compare the old (ESC-50-calibrated) and new (neutral: CochlScene Train + FSD50K dev) int8 exports on the
branch-A hazard benchmark. Same rendered audio for both (seeded mixtures); fp32 is the reference.

    .venv/bin/python scripts/compare_int8_calibration.py --windows 5 3
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from rsed.hazard_eval import evaluate_condition, load_condition

VARIANTS = [("fp32", "cache", "{m}"), ("int8 old (ESC-50 calib)", "cache", "{m}-int8"),
            ("int8 new (neutral calib)", "cache/calib_neutral", "{m}-int8")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+", type=float, default=[5.0, 3.0])
    ap.add_argument("--models", nargs="+", default=["mn04", "mn02"])
    ap.add_argument("--conditions", nargs="+", default=["asc_full", "sins_8k"])
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.5, 1.0, 3.0, 6.0])
    ap.add_argument("--shots", nargs="+", default=["one-shot", "n-shots"])
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/int8_recalibration.md")
    ap.add_argument("--json", default="results/hazards/int8_recalibration.json")
    args = ap.parse_args()

    res = {}
    for w in args.windows:
        for m in args.models:
            for cond in args.conditions:
                for label, cdir, tag in VARIANTS:
                    try:
                        data = load_condition(cdir, tag.format(m=m), cond, w, w / 2)
                    except FileNotFoundError as e:
                        print(f"skip w{w:g} {m} {label} {cond}: {e}")
                        continue
                    for shots in args.shots:
                        r = evaluate_condition(*data, budgets=args.budgets, shots=shots)
                        res[(w, m, cond, shots, label)] = r
                        s = r["budgets"]["3"]["system"] if 3.0 in args.budgets else None
                        if s:
                            print(f"w{w:g} {m} {cond:<8} {shots:<8} {label:<26} recall {s['recall_micro']:.1%} "
                                  f"FA/h {s['fa_per_hour']:.2f} ({s['fa_episodes']})", flush=True)

    L = ["# int8 re-export with neutral calibration data", "",
         "Old int8: calibrated on 400 ESC-50 windows (ESC-50 clips are also hazard test events).",
         "New int8: 400 windows, CochlScene Train backgrounds (13 scenes, 400 distinct users), 1/3 of them with an",
         "FSD50K dev event mixed in at SNR -6..12 dB; Freesound IDs of hazard test events excluded",
         "(`python -m rsed.export --calib-source neutral`, src/rsed/export/calibration.py).",
         "Same rendered mixtures and streams for every variant; thresholds and N-shots rules chosen on tune.", "",
         "Each cell: **system recall / FA per hour on test (FA episodes)**.", ""]
    for w in args.windows:
        for m in args.models:
            for cond in args.conditions:
                for shots in args.shots:
                    rows = [(lab, res.get((w, m, cond, shots, lab))) for lab, *_ in VARIANTS]
                    if not any(r for _, r in rows):
                        continue
                    L += [f"## {m}, {w:g} s window, {cond}, {shots}", "",
                          "| variant | " + " | ".join(f"budget {b:g}/h" for b in args.budgets) + " |",
                          "|---|" + "---|" * len(args.budgets)]
                    for lab, r in rows:
                        if r is None:
                            continue
                        cells = []
                        for b in args.budgets:
                            s = r["budgets"][f"{b:g}"]["system"]
                            cells.append(f"{s['recall_micro']:.1%} / {s['fa_per_hour']:.2f} ({s['fa_episodes']})")
                        L.append(f"| {lab} | " + " | ".join(cells) + " |")
                    L.append("")
    # per hazard at the baseline operating point (3/h, n-shots)
    for w in args.windows:
        for m in args.models:
            for cond in args.conditions:
                rows = [(lab, res.get((w, m, cond, "n-shots", lab))) for lab, *_ in VARIANTS]
                rows = [(lab, r) for lab, r in rows if r]
                if not rows or 3.0 not in args.budgets:
                    continue
                hz = list(rows[0][1]["budgets"]["3"]["per_hazard"])
                L += [f"### per-hazard recall, {m} {w:g} s {cond}, n-shots, budget 3/h", "",
                      "| hazard | " + " | ".join(lab for lab, _ in rows) + " |", "|---|" + "---|" * len(rows)]
                for h in hz:
                    L.append(f"| {h} | " + " | ".join(
                        f"{r['budgets']['3']['per_hazard'][h]['recall']:.0%}" for _, r in rows) + " |")
                L.append("")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n")
    js = Path(args.json)
    js.parent.mkdir(parents=True, exist_ok=True)
    js.write_text(json.dumps({"/".join(map(str, k)): v for k, v in res.items()}, indent=1, default=float))
    print(f"wrote {out} and {js}")


if __name__ == "__main__":
    main()
