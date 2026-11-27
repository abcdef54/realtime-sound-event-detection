"""Freeze a site-calibrated branch-A baseline into a JSON file (what a device or a later experiment reproduces).

    .venv/bin/python scripts/freeze_site_baseline.py --window 2 --budget 0.5 \
        --out src/rsed/metadata/hazard_baselines/baseline_v2_mn04_fp32_w2s_site24h.json

Procedure frozen here:
  1. per hazard: AudioSet classes and k-of-n rule (N-shots) chosen on TUT ASC 2016 dev at 8 kHz, and a generic
     threshold for the same system false-alarm budget (used during the first 24 h at a new site);
  2. at the site: after 24 h of listening, each threshold is re-chosen on that audio for the same budget.
The site thresholds stored are those of the SINS home (an example; a new site gets its own).
Validation: SINS test days (13.6 h), mixtures rendered with render version 4 at each hazard's levels.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
from pathlib import Path

import numpy as np

from rsed.hazard_eval import (apply_detectors, choose_threshold_rule, evaluate_condition, keep_hazards, load_condition,
                              scores, stream_hours, tune_detector)
from rsed.hazard_head import LinearHead, apply_hybrid, hybrid_hazards
from rsed.hazard_mix import RENDER_VERSION, HazardWindows
from rsed.hazards import enabled_hazards
from rsed.labels import audioset_names

BANDS = {"near": ("+20", "+30"), "mid": ("+6", "+10", "+12"), "very_far": ("+0",)}


def band(per_hazard, levels, hz):
    num = den = 0.0
    for k, v in per_hazard.items():
        req = [e for e in v["recall_by_ebr"] if float(e) >= hz[k].alert_min_ebr]
        n = v["n_required"] / len(req) if req else 0.0
        for e in levels:
            if e in v["recall_by_ebr"] and n:
                num, den = num + v["recall_by_ebr"][e] * n, den + n
    return num / den if den else float("nan")


def nan_none(x):
    return None if isinstance(x, float) and math.isnan(x) else x


def summary(r, hz):
    return {"recall_required": r["recall_required"], **{f"recall_{b}": nan_none(band(r["per_hazard"], lv, hz))
                                                        for b, lv in BANDS.items()},
            "fa_per_hour": r["fa_per_hour"], "fa_episodes": r["fa_episodes"], "test_hours": r["test_hours"],
            "per_hazard": {k: {"recall_required": nan_none(v["recall_required"]),
                               "recall_near": nan_none(band({k: v}, BANDS["near"], hz)),
                               "recall_by_ebr": {e: nan_none(x) for e, x in v["recall_by_ebr"].items()},
                               "fa_episodes": v["fa_episodes"]} for k, v in r["per_hazard"].items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--window", type=float, default=2.0)
    ap.add_argument("--budget", type=float, default=0.5, help="system false alarms per hour")
    ap.add_argument("--tagger", default="mn04")
    ap.add_argument("--cache-dir", default="cache/v5")
    ap.add_argument("--site-hours", type=float, default=24.0)
    ap.add_argument("--head", default=None, help="LinearHead .npz on the AudioSet logits (hybrid detector)")
    ap.add_argument("--head-for", nargs="*", default=[], help="hazards scored by the head; the others keep AudioSet classes")
    ap.add_argument("--name", default=None)
    ap.add_argument("--codename", default=None, help="the model's name (owl genera: Scops, Tyto, Strix, Bubo...)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    w, cd, tg = args.window, args.cache_dir, args.tagger
    head = LinearHead.load(args.head) if args.head else None
    tf = (lambda hw: apply_hybrid(hw, head)) if head else (lambda hw: hw)  # noqa: E731
    L = lambda c, s, k, suf="": tf(HazardWindows.load(f"{cd}/hazards_{tg}_{c}_{s}_{k}_w{w:g}_h{w / 2:g}{suf}.npz"))  # noqa: E731
    hazards = enabled_hazards()
    if head:
        sources = {k: {"source": "head" if k in args.head_for else "audioset"} for k in head.keys}
        hazards = hybrid_hazards(hazards, head, sources)
    hz = {h.key: h for h in hazards}
    per = args.budget / len(hazards)
    gm, gs = keep_hazards(L("asc_8k", "tune", "mix"), list(hz)), L("asc_8k", "tune", "stream")
    site = L("sins_8k", "tune", "stream", "_first24h")
    rh = stream_hours(site)
    keep = np.flatnonzero(np.cumsum(rh) <= args.site_hours + 1e-6)
    m, hrs = np.isin(site.row, keep), float(rh[keep].sum())
    names = audioset_names()
    generic, at_site = {}, {}
    for h in hazards:
        d = tune_detector(h, gm, gs, per, "n-shots")
        generic[h.key] = d
        at_site[h.key] = {**d, "threshold": choose_threshold_rule(scores(site, d["classes"])[m], site.row[m], hrs, per,
                                                                  tuple(d["rule"]))}
    xm, xs = L("sins_8k", "test", "mix"), L("sins_8k", "test", "stream")
    main_res = apply_detectors(at_site, xm, xs, hazards)
    generic_res = apply_detectors(generic, xm, xs, hazards)
    bonus = [k for k, h in hz.items() if not h.recall_scored]
    # unseen site, no calibration, full-band microphone: thresholds tuned on ASC dev (full band), scored on ASC eval
    tm, ts, um, us = (tf(x) for x in load_condition(cd, tg, "asc_full", w, w / 2))
    ub = evaluate_condition(tm, ts, um, us, budgets=[args.budget], shots="n-shots",
                            hazards=hazards)["budgets"][f"{args.budget:g}"]
    unseen_res = {**ub["system"], "per_hazard": ub["per_hazard"], "test_hours": float(stream_hours(us).sum())}
    all_scored = tuple(dataclasses.replace(h, recall_scored=True) for h in hazards)
    cls_name = lambda c: {"index": int(c), "name": names[c]} if c < 527 else {"head_output": head.keys[c - 527]}  # noqa: E731
    bonus_res = apply_detectors(at_site, xm, xs, all_scored)["per_hazard"]
    cfg = {
        "codename": args.codename,
        "name": args.name or f"baseline_v2_{tg}_w{w:g}s_site{args.site_hours:g}h",
        "head": None if not head else {"file": args.head, "used_for": args.head_for, "inputs": head.feature,
                                       "parameters": head.n_params,
                                       "outputs": head.keys, "trained_on": "CochlScene Train only (scripts/logit_head_experiment.py or "
                                       "scripts/embedding_head_experiment.py)", "training_report": head.meta},
        "model": tg, "precision": "fp32 (PyTorch)" if not tg.endswith("-int8") else "int8 (LiteRT)",
        "model_note": "fp32: no 2 s int8 export exists yet; earlier int8 exports cost about 2-3 recall points",
        "window_seconds": w, "hop_seconds": w / 2, "decision": "n-shots (k-of-n rule chosen per hazard on tune)",
        "system_budget_per_hour": args.budget, "per_hazard_budget_per_hour": per,
        "procedure": ["classes and k-of-n rules: TUT ASC 2016 dev at 8 kHz (tune)",
                      "first 24 h at a new site: generic thresholds (ASC dev 8 kHz)",
                      f"then: thresholds re-chosen on the first {args.site_hours:g} h at the site, same budget"],
        "mixing": {"render_version": RENDER_VERSION, "event_to_background": "BS.1770 loudness, loudest 0.4 s of the "
                   "event vs gated loudness of the background segment; DC removed",
                   "levels_db": {k: list(h.ebrs) for k, h in hz.items()},
                   "alert_required_from_db": {k: h.alert_min_ebr for k, h in hz.items()},
                   "bands": {"near": "+20/+30 dB (main KPI)", "mid": "+6/+10 dB (improvement target)",
                             "very_far": "0 dB (bonus)"}},
        "hazards_scored": [k for k, h in hz.items() if h.recall_scored],
        "hazards_bonus": bonus,
        "hazards_disabled": ["gunshot (Viet Nam; kitchen impacts)", "shout_yell (mostly mislabelled speech)"],
        "hazards": {k: {"score": ("linear head output" if head and k in args.head_for else "max of AudioSet classes"),
                        "audioset": [cls_name(c) for c in generic[k]["classes"]],
                        "rule_k_of_n": list(generic[k]["rule"]), "generic_threshold": generic[k]["threshold"],
                        "site_threshold_sins_example": at_site[k]["threshold"]} for k in hz},
        "tuned_on": {"generic": f"ASC dev 8 kHz, {float(stream_hours(gs).sum()):.2f} h of background",
                     "site": f"SINS Node1, first {hrs:.1f} contiguous hours (from 2017-01-30 04:38)"},
        "validation": {"home_sins_site_calibrated": summary(main_res, hz),
                                      "home_sins_generic_thresholds": summary(generic_res, hz),
                                      "unseen_site_asc_full_band": {
                                          **summary(unseen_res, hz),
                                          "note": "no site calibration; classes, rules and thresholds tuned on ASC dev "
                                                  "(full band), scored on ASC eval (other locations); only 3.25 h of "
                                                  "test background, so one false alarm = 0.31/h"},
                                      "home_sins_bonus": {k: {"recall_required": nan_none(bonus_res[k]["recall_required"]),
                                                    "recall_near": nan_none(band({k: bonus_res[k]}, BANDS["near"], hz))}
                                                for k in bonus}},
        "validation_note": "home: one home (SINS), 13.6 h of test audio; unseen: ASC eval, 3.25 h. The method (window, rule, levels) was chosen on "
                           "these results, so they are validation, not a final test (CochlScene Test is held out).",
        "reproduce": "scripts/freeze_site_baseline.py on caches from `rsed hazards extract --taggers mn04 --backends "
                     f"fp32 --cache-dir {cd}` (asc_8k tune, sins_8k test, sins_8k first 24 h stream; add --embeddings "
                     "for heads on blocks / clf1)",
    }
    Path(args.out).write_text(json.dumps(cfg, indent=1, ensure_ascii=False, default=float))
    s = cfg["validation"]["home_sins_site_calibrated"]
    print(f"wrote {args.out}: near {s['recall_near']:.1%}, mid {s['recall_mid']:.1%}, very far {s['recall_very_far']:.1%}, "
          f"{s['fa_per_hour']:.2f} FA/h ({s['fa_episodes']})")
    u = cfg["validation"]["unseen_site_asc_full_band"]
    print(f"  unseen site (ASC full band): near {u['recall_near']:.1%}, mid {u['recall_mid']:.1%}, very far "
          f"{u['recall_very_far']:.1%}, {u['fa_per_hour']:.2f} FA/h ({u['fa_episodes']})")


if __name__ == "__main__":
    main()
