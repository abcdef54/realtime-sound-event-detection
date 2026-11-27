"""Supervised linear head on the 527 AudioSet logits vs baseline v2's AudioSet-class scores (MN04 fp32, 2 s, N-shots).

    .venv/bin/python scripts/logit_head_experiment.py

Training data: CochlScene **Train** only (hazard tune events mixed into Train backgrounds, 3 mixtures per event, and
Train background windows as negatives). Nothing of SINS, TUT ASC or CochlScene Val / Test is used for training, so:
  home     SINS: classes/rules from ASC dev 8 kHz, thresholds re-chosen on the first 24 h at the home (as baseline v2)
  unseen   ASC: generic thresholds from ASC dev (full band), scored on ASC eval
  cochl    CochlScene: thresholds re-chosen on CochlScene **Val** (all scenes / hospital-like), scored on Test
           (calibrating on Train would reuse the head's training negatives)
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cochl_report import keep_scenes  # noqa: E402
from site_window_report import BANDS, band, pct  # noqa: E402

from rsed.datasets.cochlscene import GROUPS  # noqa: E402
from rsed.hazard_eval import (apply_detectors, choose_threshold_rule, evaluate_condition, keep_hazards,  # noqa: E402
                              load_condition, scores, site_calibration, stream_hours, tune_detector)
from rsed.hazard_head import (apply_head, apply_hybrid, choose_sources, head_hazards, hybrid_hazards,  # noqa: E402
                              train_linear_head, window_labels)
from rsed.hazard_mix import HazardWindows  # noqa: E402
from rsed.hazards import enabled_hazards  # noqa: E402


def user_of(row) -> str:
    k = row.bg_key
    return k.split("_user")[1].split("_")[0] if "_user" in k else k


def training_set(cd, tg, w, neg_windows, seed=0):
    L = lambda n: HazardWindows.load(f"{cd}/hazards_{tg}_{n}_w{w:g}_h{w / 2:g}.npz")  # noqa: E731
    mix = HazardWindows.load(f"{cd}/hazards_{tg}_cochl_full_tune_mix_w{w:g}_h{w / 2:g}_r3.npz")
    st = L("cochl_full_tune_stream")
    keys = [h.key for h in enabled_hazards()]
    y_mix, use = window_labels(mix, keys)
    rng = np.random.default_rng(seed)
    pick = np.sort(rng.choice(len(st.row), size=min(neg_windows, len(st.row)), replace=False))
    x = np.concatenate([mix.logits[use], st.logits[pick]]).astype(np.float32)
    y = np.concatenate([y_mix[use], np.zeros((len(pick), len(keys)), np.uint8)])
    # validation: 20 % of the CochlScene users (backgrounds) and 20 % of the event clips, never in training
    def held(u):  # deterministic across runs (str hash is salted per process)
        return zlib.crc32(u.encode()) % 5 == 0
    mrow = [mix.rows[i] for i in mix.row[use]]
    vm = np.array([held(user_of(r)) or (bool(r.hazard) and held(r.event_clip)) for r in mrow])
    vs = np.array([held(user_of(st.rows[i])) for i in st.row[pick]])
    val = np.concatenate([vm, vs])
    return keys, x[~val], y[~val], x[val], y[val]


def calibrated(dets, calib_stream, per):
    hrs = float(stream_hours(calib_stream).sum())
    return {k: {**d, "threshold": choose_threshold_rule(scores(calib_stream, d["classes"]), calib_stream.row, hrs, per,
                                                        tuple(d["rule"]))} for k, d in dets.items()}


def evaluate_all(cd, tg, w, transform, hazards, budgets):
    """{setting: {budget: result}} for one score source; transform maps cached windows to that source."""
    hz_keys = [h.key for h in hazards]
    L = lambda c, s, k, suf="": transform(HazardWindows.load(f"{cd}/hazards_{tg}_{c}_{s}_{k}_w{w:g}_h{w / 2:g}{suf}.npz"))  # noqa: E731
    out = {}
    home = site_calibration(L("asc_8k", "tune", "mix"), L("asc_8k", "tune", "stream"), L("sins_8k", "tune", "stream", "_first24h"),
                            L("sins_8k", "test", "mix"), L("sins_8k", "test", "stream"), hours_list=(24,),
                            budgets=tuple(budgets), shots="n-shots", hazards=hazards)
    out["home (SINS, 24 h site calibration)"] = {f"{b:g}": home["budgets"][f"{b:g}"]["site 24h"] for b in budgets}
    tm, ts, um, us = (transform(x) for x in load_condition(cd, tg, "asc_full", w, w / 2))
    ev = evaluate_condition(tm, ts, um, us, budgets=list(budgets), shots="n-shots", hazards=hazards)
    out["unseen site (ASC, no calibration)"] = {f"{b:g}": {**ev["budgets"][f"{b:g}"]["system"],
                                                           "per_hazard": ev["budgets"][f"{b:g}"]["per_hazard"]} for b in budgets}
    tm = keep_hazards(tm, hz_keys)
    val, xm, xs = L("cochl_full", "val", "stream"), L("cochl_full", "test", "mix"), L("cochl_full", "test", "stream")
    for gname, sc in (("all scenes", None), ("hospital-like", set(GROUPS["hospital_approx"]))):
        res = {}
        for b in budgets:
            per = b / len(hazards)
            dets = calibrated({h.key: tune_detector(h, tm, ts, per, "n-shots") for h in hazards}, keep_scenes(val, sc), per)
            res[f"{b:g}"] = apply_detectors(dets, keep_scenes(xm, sc), keep_scenes(xs, sc), hazards)
        out[f"CochlScene {gname} (calibrated on Val)"] = res
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", type=float, default=2.0)
    ap.add_argument("--cache-dir", default="cache/v5")
    ap.add_argument("--tagger", default="mn04")
    ap.add_argument("--neg-windows", type=int, default=150000)
    ap.add_argument("--budgets", nargs="+", type=float, default=[1.0, 0.5])
    ap.add_argument("--head-out", default="results/heads/logit_head_w2.npz")
    ap.add_argument("--head-for", nargs="*", default=None,
                    help="use the head only for these hazards (the others keep their AudioSet classes), "
                         "e.g. the hazards the AudioSet head is known to be weak on")
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/logit_head_v5_fp32.md")
    ap.add_argument("--json", default="results/hazards/logit_head_v5_fp32.json")
    args = ap.parse_args()
    w, cd, tg = args.window, args.cache_dir, args.tagger
    keys, x, y, xv, yv = training_set(cd, tg, w, args.neg_windows)
    print(f"train {len(x)} windows, val {len(xv)}; positives per hazard: "
          + ", ".join(f"{k} {int(y[:, j].sum())}" for j, k in enumerate(keys)), flush=True)
    head, rep = train_linear_head(x, y, keys, xv, yv)
    head.save(args.head_out)
    print("val mean AP by weight decay:", {k: round(v, 3) for k, v in rep["val_mean_ap"].items()}, "chosen", rep["weight_decay"], flush=True)

    hazards = enabled_hazards()
    all_scored = tuple(dataclasses.replace(h, recall_scored=True) for h in hazards)
    sources = choose_sources(head, hazards, xv, yv)  # on the validation split of the training data, never on test
    print("score source per hazard (validation AP head / audioset):",
          {k: (v["source"], None if v["ap_head"] is None else round(v["ap_head"], 3),
               None if v["ap_audioset"] is None else round(v["ap_audioset"], 3)) for k, v in sources.items()}, flush=True)
    variants = {"baseline v2 (AudioSet classes)": (lambda hw: hw, hazards, all_scored),
                "linear head on AudioSet logits": (lambda hw: apply_head(hw, head), head_hazards(hazards, head),
                                                   head_hazards(all_scored, head)),
                "hybrid (source per hazard chosen on validation)": (
                    lambda hw: apply_hybrid(hw, head), hybrid_hazards(hazards, head, sources),
                    hybrid_hazards(all_scored, head, sources))}
    if args.head_for:
        fixed = {k: {"source": "head" if k in args.head_for else "audioset"} for k in head.keys}
        variants["head only for " + ", ".join(args.head_for)] = (
            lambda hw: apply_hybrid(hw, head), hybrid_hazards(hazards, head, fixed), hybrid_hazards(all_scored, head, fixed))
    res = {}
    for name, (tf, hz, hz_all) in variants.items():
        res[name] = evaluate_all(cd, tg, w, tf, hz, args.budgets)
        res[name + " [bonus]"] = evaluate_all(cd, tg, w, tf, hz_all, args.budgets)
        for setting, bs in res[name].items():
            for b, r in bs.items():
                print(f"{name:<32} {setting:<42} {b}/h near {pct(band(r['per_hazard'], BANDS['near (+20/+30 dB)']))} "
                      f"mid {pct(band(r['per_hazard'], BANDS['mid (+6/+10 dB)']))} FA {r['fa_per_hour']:.2f} ({r['fa_episodes']})", flush=True)

    names = list(variants)
    T = ["# Supervised linear head on the AudioSet logits vs baseline v2 (MN04 fp32, 2 s windows, N-shots)", "",
         __doc__.split("\n\n", 2)[2].strip(), "",
         f"Head: {len(keys)} outputs ({', '.join(keys)}), 527 inputs; {len(x)} training windows; weight decay "
         f"{rep['weight_decay']} (validation mean AP {rep['val_mean_ap'][rep['weight_decay']]:.3f}). Fire is trained but "
         "stays a bonus.", "",
         "Cells: **near recall** (+20/+30 dB) / mid (+6/+10 dB) / false alarms per hour (count).", "",
         "| setting | budget | " + " | ".join(names) + " |", "|---|---|" + "---|" * len(names)]
    for setting in res[names[0]]:
        for b in (f"{x:g}" for x in args.budgets):
            cells = []
            for n in names:
                r = res[n][setting][b]
                cells.append(f"**{pct(band(r['per_hazard'], BANDS['near (+20/+30 dB)']))}** / "
                             f"{pct(band(r['per_hazard'], BANDS['mid (+6/+10 dB)']))} / {r['fa_per_hour']:.2f} ({r['fa_episodes']})")
            T.append(f"| {setting} | {b}/h | " + " | ".join(cells) + " |")
    for setting in res[names[0]]:
        b = f"{args.budgets[-1]:g}"
        T += ["", f"## Per hazard: {setting}, budget {b}/h — near recall, baseline → head (false alarms)", "",
              "| hazard | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
        for h in hazards:
            cells = []
            for n in names:
                src = res[n + " [bonus]"] if not h.recall_scored else res[n]
                p = src[setting][b]["per_hazard"][h.key]
                cells.append(f"{pct(band({h.key: p}, BANDS['near (+20/+30 dB)']))} ({p['fa_episodes']})")
            T.append(f"| {h.key}{' (bonus)' if not h.recall_scored else ''} | " + " | ".join(cells) + " |")
    Path(args.out).write_text("\n".join(T) + "\n")
    T.insert(6, "Score source per hazard in the hybrid (validation AP, head vs AudioSet classes): " + "; ".join(
        f"{k} {v['source']}" + ("" if v["ap_head"] is None else f" ({v['ap_head']:.2f} vs {v['ap_audioset']:.2f})")
        for k, v in sources.items()) + ".")
    T.insert(7, "")
    Path(args.json).write_text(json.dumps({"head": rep, "sources": sources, "results": res}, indent=1, default=float))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
