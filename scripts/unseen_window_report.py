"""Window length and one-shot / N-shots at an UNSEEN site (no calibration at the site): generic thresholds tuned on
TUT ASC 2016 dev (full band), scored on ASC eval (other recording locations). Same bands and bonus as
scripts/site_window_report.py. Model MN04 fp32, cache/v5 (render v4).

    .venv/bin/python scripts/unseen_window_report.py --windows 1 2 3 5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_window_report import BANDS, band, bonus_hazards, pct  # noqa: E402

from rsed.hazard_eval import evaluate_condition, load_condition  # noqa: E402
from rsed.hazards import enabled_hazards  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+", type=float, default=[1.0, 2.0, 3.0, 5.0])
    ap.add_argument("--cache-dir", default="cache/v5")
    ap.add_argument("--tagger", default="mn04")
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/unseen_windows_v5_fp32_9hz.md")
    ap.add_argument("--json", default="results/hazards/unseen_windows_v5_fp32_9hz.json")
    args = ap.parse_args()
    budgets = [3.0, 1.0, 0.5]
    bonus_keys, all_scored = bonus_hazards()
    res = {}
    for w in args.windows:
        data = load_condition(args.cache_dir, args.tagger, "asc_full", w, w / 2)
        for shots in ("one-shot", "n-shots"):
            res[f"w{w:g}/{shots}"] = evaluate_condition(*data, budgets=budgets, shots=shots)
            s = res[f"w{w:g}/{shots}"]["budgets"]["0.5"]
            print(f"w{w:g} {shots:<8} 0.5/h: near {band(s['per_hazard'], BANDS['near (+20/+30 dB)']):.0%} "
                  f"FA {s['system']['fa_per_hour']:.2f} ({s['system']['fa_episodes']})", flush=True)
        if bonus_keys:
            res[f"w{w:g}/bonus"] = evaluate_condition(*data, budgets=budgets, shots="n-shots", hazards=all_scored)
    T = ["# Window length and one-shot / N-shots at an unseen site (MN04 fp32)", "", __doc__.split("\n\n")[0].strip(), "",
         "Cells: recall per loudness band, and false alarms per hour on ASC eval backgrounds (count).", "",
         "## 1. By loudness band", "",
         "| window | rule | budget | " + " | ".join(BANDS) + " | FA per hour (count) |", "|---|---|---|" + "---|" * (len(BANDS) + 1)]
    for w in args.windows:
        for shots in ("one-shot", "n-shots"):
            for b in ("3", "1", "0.5"):
                s = res[f"w{w:g}/{shots}"]["budgets"][b]
                T.append(f"| {w:g} s | {shots} | {b}/h | " + " | ".join(pct(band(s["per_hazard"], lv)) for lv in BANDS.values())
                         + f" | {s['system']['fa_per_hour']:.2f} ({s['system']['fa_episodes']}) |")
    T += ["", "## 2. Per hazard, N-shots, budget 0.5/h: near recall / false alarms", "",
          "| hazard | " + " | ".join(f"{w:g} s" for w in args.windows) + " |", "|---|" + "---|" * len(args.windows)]
    for hz in enabled_hazards():
        cells = []
        for w in args.windows:
            src = res[f"w{w:g}/bonus" if hz.key in bonus_keys else f"w{w:g}/n-shots"]["budgets"]["0.5"]["per_hazard"][hz.key]
            cells.append(f"{pct(band({hz.key: src}, BANDS['near (+20/+30 dB)']))} / {src['fa_episodes']}")
        T.append(f"| {hz.key}{' (bonus)' if hz.key in bonus_keys else ''} | " + " | ".join(cells) + " |")
    out = Path(args.out)
    out.write_text("\n".join(T) + "\n")
    Path(args.json).write_text(json.dumps(res, indent=1, default=float))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
