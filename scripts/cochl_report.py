"""CochlScene check of baseline v2's method (MN04 fp32, 2 s windows, N-shots), full band. The 2x2 experiment:
thresholds re-chosen on CochlScene Train {all 13 scenes, hospital-like scenes} and scored on CochlScene Test
{all, hospital-like}; plus no calibration (generic thresholds from TUT ASC dev). AudioSet classes and k-of-n rules
always come from TUT ASC dev (full band). CochlScene Test is the project's final test set: nothing is chosen on it.

    .venv/bin/python scripts/cochl_report.py

Hospital-like scenes (decided by ear, metadata/cochlscene_scene_review.csv): CrowdedIndoor, Restaurant, Elevator, Cafe.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_window_report import BANDS, band, pct  # noqa: E402

from rsed.datasets.cochlscene import GROUPS  # noqa: E402
from rsed.hazard_eval import (apply_detectors, choose_threshold_rule, keep_hazards, load_condition, scores,  # noqa: E402
                              stream_hours, tune_detector)
from rsed.hazard_mix import HazardWindows  # noqa: E402
from rsed.hazards import enabled_hazards  # noqa: E402


def keep_scenes(hw, scenes):
    if scenes is None:
        return hw
    keep = np.array([r.scene in scenes for r in hw.rows])
    new = -np.ones(len(keep), dtype=np.int64)
    new[keep] = np.arange(int(keep.sum()))
    w = keep[hw.row]
    return dataclasses.replace(hw, logits=hw.logits[w], row=new[hw.row[w]], start_s=hw.start_s[w],
                               onset=hw.onset[keep], offset=hw.offset[keep], rows=[r for r, k in zip(hw.rows, keep) if k])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", type=float, default=2.0)
    ap.add_argument("--budgets", nargs="+", type=float, default=[1.0, 0.5])
    ap.add_argument("--cache-dir", default="cache/v5")
    ap.add_argument("--tagger", default="mn04")
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/cochlscene_2x2_v5_fp32.md")
    ap.add_argument("--json", default="results/hazards/cochlscene_2x2_v5_fp32.json")
    args = ap.parse_args()
    w, cd, tg = args.window, args.cache_dir, args.tagger
    L = lambda c, s, k: HazardWindows.load(f"{cd}/hazards_{tg}_{c}_{s}_{k}_w{w:g}_h{w / 2:g}.npz")  # noqa: E731
    hazards = enabled_hazards()
    all_scored = tuple(dataclasses.replace(h, recall_scored=True) for h in hazards)
    bonus = [h.key for h in hazards if not h.recall_scored]
    tm, ts, _, _ = load_condition(cd, tg, "asc_full", w, w / 2)
    tm = keep_hazards(tm, [h.key for h in hazards])
    train, test_mix, test_stream = L("cochl_full", "tune", "stream"), L("cochl_full", "test", "mix"), L("cochl_full", "test", "stream")
    groups = {"all scenes": None, "hospital-like": set(GROUPS["hospital_approx"])}
    res, rows = {}, []
    for b in args.budgets:
        per = b / len(hazards)
        generic = {h.key: tune_detector(h, tm, ts, per, "n-shots") for h in hazards}
        calib = {"none (generic ASC thresholds)": None}
        for gname, sc in groups.items():
            tr = keep_scenes(train, sc)
            hrs = float(stream_hours(tr).sum())
            calib[f"CochlScene Train, {gname} ({hrs:.0f} h)"] = {
                k: {**d, "threshold": choose_threshold_rule(scores(tr, d["classes"]), tr.row, hrs, per, tuple(d["rule"]))}
                for k, d in generic.items()}
        for cname, dets in calib.items():
            dets = dets or generic
            for gname, sc in groups.items():
                xm, xs = keep_scenes(test_mix, sc), keep_scenes(test_stream, sc)
                r = apply_detectors(dets, xm, xs, hazards)
                rb = apply_detectors(dets, xm, xs, all_scored)["per_hazard"]
                worst = {}
                for scene in sorted({x.scene for x in xs.rows}):
                    s1 = keep_scenes(xs, {scene})
                    worst[scene] = apply_detectors(dets, keep_scenes(xm, {scene}), s1, hazards)["fa_per_hour"]
                key = f"{b:g}/{cname}/{gname}"
                res[key] = {**r, "bonus": {k: rb[k] for k in bonus}, "fa_per_scene": worst}
                print(f"{b:g}/h  calib: {cname:<42} test: {gname:<13} near {band(r['per_hazard'], BANDS['near (+20/+30 dB)']):.0%} "
                      f"mid {band(r['per_hazard'], BANDS['mid (+6/+10 dB)']):.0%} FA {r['fa_per_hour']:.2f}/h ({r['fa_episodes']}, "
                      f"{r['test_hours']:.1f} h)", flush=True)
                rows.append((b, cname, gname, r, rb))
    T = ["# CochlScene: baseline v2's method on many places, full band (MN04 fp32, 2 s, N-shots)", "",
         __doc__.split("\n\n")[0].strip(), "",
         "Cells: recall per loudness band (near +20/+30 dB, mid +6/+10 dB, very far 0 dB) and false alarms per hour on "
         "CochlScene Test backgrounds (count, hours). Fire is a bonus (not in the recall).", "",
         "| budget | thresholds chosen on | tested on | near | mid | very far | FA per hour (count) | worst scene FA/h | fire near (bonus) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for b, cname, gname, r, rb in rows:
        fs = res[f"{b:g}/{cname}/{gname}"]["fa_per_scene"]
        ws = max(fs.items(), key=lambda kv: kv[1])
        T.append(f"| {b:g}/h | {cname} | {gname} | **{pct(band(r['per_hazard'], BANDS['near (+20/+30 dB)']))}** | "
                 f"{pct(band(r['per_hazard'], BANDS['mid (+6/+10 dB)']))} | {pct(band(r['per_hazard'], BANDS['very far (0 dB)']))} | "
                 f"{r['fa_per_hour']:.2f} ({r['fa_episodes']}, {r['test_hours']:.1f} h) | {ws[0]} {ws[1]:.2f} | "
                 + ", ".join(f"{pct(band({k: rb[k]}, BANDS['near (+20/+30 dB)']))}" for k in bonus) + " |")
    for b in args.budgets:
        T += ["", f"## Per hazard, budget {b:g}/h: near recall / false alarms", "",
              "| hazard | " + " | ".join(f"{c.split(' (')[0]} → {g}" for bb, c, g, _r, _rb in rows if bb == b) + " |",
              "|---|" + "---|" * sum(1 for x in rows if x[0] == b)]
        for h in hazards:
            cells = []
            for bb, cname, gname, r, rb in rows:
                if bb != b:
                    continue
                p = rb[h.key] if h.key in bonus else r["per_hazard"][h.key]
                cells.append(f"{pct(band({h.key: p}, BANDS['near (+20/+30 dB)']))} / {p['fa_episodes']}")
            T.append(f"| {h.key}{' (bonus)' if h.key in bonus else ''} | " + " | ".join(cells) + " |")
    Path(args.out).write_text("\n".join(T) + "\n")
    Path(args.json).write_text(json.dumps(res, indent=1, default=float))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
