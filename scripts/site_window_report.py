"""Window length and decision rule compared where it matters: a fixed install tuned at its site.

    .venv/bin/python scripts/site_window_report.py --windows 1 2 3 5

The device listens to its first 24 h at the site (SINS home, 8 kHz), then re-chooses each hazard's threshold;
AudioSet classes and k-of-n rules come from TUT ASC dev at 8 kHz. Scored on the SINS test days (13.6 h of
ordinary home sound for false alarms; hazard mixtures in the same days). Main recall = levels where an alert is
required (from +6 dB, baby cry from 0 dB). Model MN04 fp32, cache/v5 (render v4).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from rsed.hazard_eval import site_calibration
from rsed.hazard_mix import HazardWindows
from rsed.hazards import enabled_hazards


def bonus_hazards():
    """Hazards that run but are not in the main recall (fire): scored on their own, reported as a bonus."""
    import dataclasses
    return [h.key for h in enabled_hazards() if not h.recall_scored], tuple(
        dataclasses.replace(h, recall_scored=True) for h in enabled_hazards())

LEVELS = ("+0", "+6", "+10", "+20", "+30")
BANDS = {"near (+20/+30 dB)": ("+20", "+30"), "mid (+6/+10 dB)": ("+6", "+10", "+12"), "very far (0 dB)": ("+0",)}


def band(per_hazard: dict, levels) -> float:
    """Recall over the given levels, every scored event weighted once per level."""
    from rsed.hazards import by_key
    num = den = 0.0
    for k, v in per_hazard.items():
        req = [e for e in v["recall_by_ebr"] if float(e) >= by_key()[k].alert_min_ebr]
        n = v["n_required"] / len(req) if req else 0.0
        for e in levels:
            if e in v["recall_by_ebr"] and n:
                num, den = num + v["recall_by_ebr"][e] * n, den + n
    return num / den if den else float("nan")


def pct(x):
    return "—" if x != x else f"{x:.0%}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+", type=float, default=[1.0, 2.0, 3.0, 5.0])
    ap.add_argument("--cache-dir", default="cache/v5")
    ap.add_argument("--tagger", default="mn04")
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/site_windows_v5_fp32.md")
    ap.add_argument("--json", default="results/hazards/site_windows_v5_fp32.json")
    args = ap.parse_args()
    res = {}
    for w in args.windows:
        L = lambda c, s, k, suf="": HazardWindows.load(  # noqa: E731
            f"{args.cache_dir}/hazards_{args.tagger}_{c}_{s}_{k}_w{w:g}_h{w / 2:g}{suf}.npz")
        data = [L("asc_8k", "tune", "mix"), L("asc_8k", "tune", "stream"), L("sins_8k", "tune", "stream", "_first24h"),
                L("sins_8k", "test", "mix"), L("sins_8k", "test", "stream")]
        for shots in ("one-shot", "n-shots"):
            r = site_calibration(*data, hours_list=(24,), budgets=(3.0, 1.0, 0.5), shots=shots)
            res[f"w{w:g}/{shots}"] = r
        bonus_keys, all_scored = bonus_hazards()
        if bonus_keys:  # same detectors and thresholds; only the scoring includes the bonus hazards' events
            res[f"w{w:g}/bonus"] = site_calibration(*data, hours_list=(24,), budgets=(1.0, 0.5), shots="n-shots",
                                                    hazards=all_scored)
            s = r["budgets"]["1"]["site 24h"]
            print(f"w{w:g} {shots:<8} 1/h: {s['recall_required']:.1%} / {s['fa_per_hour']:.2f} ({s['fa_episodes']})", flush=True)

    T = ["# Window length and one-shot / N-shots for a site-calibrated install (MN04 fp32)", "",
         __doc__.split("\n\n", 2)[2].strip(), "",
         "Cells: **recall where an alert is required / false alarms per hour (count in 13.6 h)**. "
         "N-shots: each hazard's k-of-n rule is chosen on tune (one-shot stays when a longer rule does not help).", ""]
    cell = lambda s: f"**{s['recall_required']:.1%}** / {s['fa_per_hour']:.2f} ({s['fa_episodes']})"  # noqa: E731
    T += ["## 0. By loudness band (site thresholds, 24 h)", "",
          "| window | rule | budget | " + " | ".join(BANDS) + " | FA per hour (count) |", "|---|---|---|" + "---|" * (len(BANDS) + 1)]
    for w in args.windows:
        for shots in ("one-shot", "n-shots"):
            for b in ("1", "0.5"):
                s = res[f"w{w:g}/{shots}"]["budgets"][b]["site 24h"]
                T.append(f"| {w:g} s | {shots} | {b}/h | " + " | ".join(pct(band(s["per_hazard"], lv)) for lv in BANDS.values())
                         + f" | {s['fa_per_hour']:.2f} ({s['fa_episodes']}) |")
    T += ["", "## 1. Site thresholds (24 h), per budget: recall where an alert is required", "",
          "| window | rule | budget 3/h | budget 1/h | budget 0.5/h | higher of generic and site, 1/h |",
          "|---|---|---|---|---|---|"]
    for w in args.windows:
        for shots in ("one-shot", "n-shots"):
            b = res[f"w{w:g}/{shots}"]["budgets"]
            T.append(f"| {w:g} s | {shots} | {cell(b['3']['site 24h'])} | {cell(b['1']['site 24h'])} | "
                     f"{cell(b['0.5']['site 24h'])} | {cell(b['1']['max 24h'])} |")
    T += ["", "## 2. Recall per level, site thresholds at 1/h, N-shots", "",
          "| window | " + " | ".join(f"{e} dB" for e in LEVELS) + " |", "|---|" + "---|" * len(LEVELS)]
    for w in args.windows:
        s = res[f"w{w:g}/n-shots"]["budgets"]["1"]["site 24h"]
        T.append(f"| {w:g} s | " + " | ".join(pct(s["recall_by_ebr"].get(e, float("nan"))) for e in LEVELS) + " |")
    T += ["", "## 3. Per hazard, site thresholds at 1/h, N-shots: near recall / false alarms", "",
          "Recall over the near levels (+20/+30 dB); fire: detector on, recall not scored (ambiguous test clips).", "",
          "| hazard | " + " | ".join(f"{w:g} s" for w in args.windows) + " |", "|---|" + "---|" * len(args.windows)]
    for hz in enabled_hazards():
        cells = []
        for w in args.windows:
            p = res[f"w{w:g}/n-shots"]["budgets"]["1"]["site 24h"]["per_hazard"][hz.key]
            cells.append(f"{pct(band({hz.key: p}, BANDS['near (+20/+30 dB)']))} / {p['fa_episodes']}")
        T.append(f"| {hz.key} | " + " | ".join(cells) + " |")
    bonus_keys, _ = bonus_hazards()
    if bonus_keys:
        T += ["", "## 4. Bonus (not in the main recall): " + ", ".join(bonus_keys), "",
              "Detectors that run on the device (their false alarms are already counted above) but whose test clips "
              "are not trustworthy enough for the main number (fire: most clips ambiguous by ear). N-shots, site "
              "thresholds (24 h).", "",
              "| hazard | window | budget | recall from +6 dB | near (+20/+30 dB) | mid (+6/+10 dB) | false alarms |",
              "|---|---|---|---|---|---|---|"]
        for k in bonus_keys:
            for w in args.windows:
                for b in ("1", "0.5"):
                    p = res[f"w{w:g}/bonus"]["budgets"][b]["site 24h"]["per_hazard"][k]
                    T.append(f"| {k} | {w:g} s | {b}/h | {pct(p['recall_required'])} | "
                             f"{pct(band({k: p}, BANDS['near (+20/+30 dB)']))} | {pct(band({k: p}, BANDS['mid (+6/+10 dB)']))}"
                             f" | {p['fa_episodes']} |")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(T) + "\n")
    Path(args.json).write_text(json.dumps(res, indent=1, default=float))
    print(f"wrote {out} and {args.json}")


if __name__ == "__main__":
    main()
