"""Step (b): supervised heads on the backbone embeddings vs on the AudioSet logits (MN04 fp32, 2 s, N-shots).

    .venv/bin/python scripts/embedding_head_experiment.py

Heads (all trained on CochlScene Train only, as in scripts/logit_head_experiment.py; 20 % of users / event clips held
out for the weight decay): linear on the AudioSet logits (detector v3's head, retrained here), linear and MLP-128 on
`blocks` (pooled outputs of blocks 5/11/13/15, 192-d), linear on `clf1` (384-d), linear on blocks + logits.
Each head is used in two ways: for the three hazards the AudioSet classes are weak on (glass break, scream, fire;
detector v3's rule), and for every hazard with training positives (baby cry keeps its AudioSet classes).
Evaluation: SINS home (24 h site calibration), unseen ASC sites, CochlScene calibrated on Val, tested on Test.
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
                              scores, site_calibration, stream_hours, tune_detector)
from rsed.hazard_head import LinearHead, apply_hybrid, hybrid_hazards, train_linear_head, window_labels  # noqa: E402
from rsed.hazard_mix import HazardWindows  # noqa: E402
from rsed.hazards import enabled_hazards  # noqa: E402

WEAK = ["glass_break", "scream", "fire"]
HEADS = {"linear on logits": ("audioset_logits", 0), "linear on blocks": ("blocks", 0),
         "MLP-128 on blocks": ("blocks", 128), "linear on clf1": ("clf1", 0),
         "linear on blocks+logits": ("blocks+audioset_logits", 0)}


def feats(hw, feature):
    return LinearHead([], None, None, None, None, feature).inputs(hw)


def user_of(row) -> str:
    k = row.bg_key
    return k.split("_user")[1].split("_")[0] if "_user" in k else k


def held(u: str) -> bool:
    return zlib.crc32(u.encode()) % 5 == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", default="cache/v6")
    ap.add_argument("--tagger", default="mn04")
    ap.add_argument("--neg-windows", type=int, default=150000)
    ap.add_argument("--budget", type=float, default=0.5)
    ap.add_argument("--heads", nargs="+", default=list(HEADS))
    ap.add_argument("--out", default="research/benchmark_results/labelled_hazards/embedding_heads_v6_fp32.md")
    ap.add_argument("--json", default="results/hazards/embedding_heads_v6_fp32.json")
    ap.add_argument("--head-dir", default="results/heads")
    ap.add_argument("--max-rss-mb", type=float, default=7000)
    ap.add_argument("--from-json", action="store_true", help="only rewrite the report from --json")
    args = ap.parse_args()
    if args.from_json:
        d = json.loads(Path(args.json).read_text())
        write_report(d["results"], d["heads"], args)
        print(f"wrote {args.out}")
        return
    from rsed.memguard import start_memory_guard
    start_memory_guard(args.max_rss_mb)
    cd, tg, b = args.cache_dir, args.tagger, args.budget
    L = lambda n: HazardWindows.load(f"{cd}/hazards_{tg}_{n}.npz")  # noqa: E731
    hazards = enabled_hazards()
    keys = [h.key for h in hazards]
    per = b / len(hazards)

    # ---- training data (CochlScene Train)
    mix, st = L("cochl_full_tune_mix_w2_h1_r3"), L("cochl_full_tune_stream_w2_h1")
    y_mix, use = window_labels(mix, keys)
    pick = np.sort(np.random.default_rng(0).choice(len(st.row), size=min(args.neg_windows, len(st.row)), replace=False))
    mrow = [mix.rows[i] for i in mix.row[use]]
    val = np.concatenate([np.array([held(user_of(r)) or (bool(r.hazard) and held(r.event_clip)) for r in mrow]),
                          np.array([held(user_of(st.rows[i])) for i in st.row[pick]])])
    y = np.concatenate([y_mix[use], np.zeros((len(pick), len(keys)), np.uint8)])
    print(f"training windows {len(y)} (validation {int(val.sum())}); positives: "
          + ", ".join(f"{k} {int(y[:, j].sum())}" for j, k in enumerate(keys)), flush=True)

    # ---- evaluation data, loaded once
    E = {n: L(n) for n in ("asc_8k_tune_mix_w2_h1", "asc_8k_tune_stream_w2_h1", "sins_8k_tune_stream_w2_h1_first24h",
                           "sins_8k_test_mix_w2_h1", "sins_8k_test_stream_w2_h1", "asc_full_tune_mix_w2_h1",
                           "asc_full_tune_stream_w2_h1", "asc_full_test_mix_w2_h1", "asc_full_test_stream_w2_h1",
                           "cochl_full_val_stream_w2_h1", "cochl_full_test_mix_w2_h1", "cochl_full_test_stream_w2_h1")}

    def evaluate(tf, hz):
        T = {k: tf(v) for k, v in E.items()}
        out = {}
        r = site_calibration(T["asc_8k_tune_mix_w2_h1"], T["asc_8k_tune_stream_w2_h1"], T["sins_8k_tune_stream_w2_h1_first24h"],
                             T["sins_8k_test_mix_w2_h1"], T["sins_8k_test_stream_w2_h1"], hours_list=(24,), budgets=(b,),
                             shots="n-shots", hazards=hz)
        out["home"] = r["budgets"][f"{b:g}"]["site 24h"]
        ev = evaluate_condition(T["asc_full_tune_mix_w2_h1"], T["asc_full_tune_stream_w2_h1"], T["asc_full_test_mix_w2_h1"],
                                T["asc_full_test_stream_w2_h1"], budgets=[b], shots="n-shots", hazards=hz)["budgets"][f"{b:g}"]
        out["unseen"] = {**ev["system"], "per_hazard": ev["per_hazard"]}
        tm = keep_hazards(T["asc_full_tune_mix_w2_h1"], [h.key for h in hz])
        gen = {h.key: tune_detector(h, tm, T["asc_full_tune_stream_w2_h1"], per, "n-shots") for h in hz}
        for gname, sc in (("cochl_all", None), ("cochl_hospital", set(GROUPS["hospital_approx"]))):
            cal = keep_scenes(T["cochl_full_val_stream_w2_h1"], sc)
            hrs = float(stream_hours(cal).sum())
            dets = {k: {**d, "threshold": choose_threshold_rule(scores(cal, d["classes"]), cal.row, hrs, per, tuple(d["rule"]))}
                    for k, d in gen.items()}
            out[gname] = apply_detectors(dets, keep_scenes(T["cochl_full_test_mix_w2_h1"], sc),
                                         keep_scenes(T["cochl_full_test_stream_w2_h1"], sc), hz)
        return out

    all_scored = tuple(dataclasses.replace(h, recall_scored=True) for h in hazards)
    res, info = {}, {}
    res["baseline v2"] = evaluate(lambda hw: hw, all_scored)
    for name in args.heads:
        feature, hidden = HEADS[name]
        x = np.concatenate([feats(mix, feature)[use], feats(st, feature)[pick]]).astype(np.float32)
        head, rep = train_linear_head(x[~val], y[~val], keys, x[val], y[val], feature=feature, hidden=hidden)
        head.save(Path(args.head_dir) / f"head_{feature.replace('+', '_')}_h{hidden}_w2.npz")
        info[name] = {"val_mean_ap": rep["val_mean_ap"][rep["weight_decay"]], "weight_decay": rep["weight_decay"],
                      "n_params": rep["n_params"]}
        print(f"{name}: validation mean AP {info[name]['val_mean_ap']:.3f}, {rep['n_params']} parameters", flush=True)
        for mode, chosen in (("3 weak hazards", WEAK), ("all but baby cry", [k for k in keys if k != "baby_cry"])):
            src = {k: {"source": "head" if k in chosen else "audioset"} for k in keys}
            res[f"{name} — {mode}"] = evaluate(lambda hw, h=head: apply_hybrid(hw, h), hybrid_hazards(all_scored, head, src))
            r = res[f"{name} — {mode}"]
            print(f"  {mode:<16} " + "  ".join(
                f"{s}: {pct(band({k: v for k, v in r[s]['per_hazard'].items() if k != 'fire'}, BANDS['near (+20/+30 dB)']))}"
                f"/{r[s]['fa_episodes']}" for s in ("home", "unseen", "cochl_all", "cochl_hospital")), flush=True)

    write_report(res, info, args)
    Path(args.json).write_text(json.dumps({"heads": info, "results": res}, indent=1, default=float))
    print(f"wrote {args.out}")


def write_report(res, info, args):
    b, keys = args.budget, [h.key for h in enabled_hazards()]
    def sys_cell(r):  # main recall excludes the bonus hazard (fire)
        ph = {k: v for k, v in r["per_hazard"].items() if k != "fire"}
        return (f"**{pct(band(ph, BANDS['near (+20/+30 dB)']))}** / {pct(band(ph, BANDS['mid (+6/+10 dB)']))} / "
                f"{r['fa_per_hour']:.2f} ({r['fa_episodes']})")

    settings = {"home": "SINS home, 24 h site calibration", "unseen": "unseen site (ASC)",
                "cochl_all": "CochlScene all scenes (Val-calibrated)", "cochl_hospital": "CochlScene hospital-like (Val-calibrated)"}
    T = ["# Step (b): heads on the backbone embeddings (MN04 fp32, 2 s windows, N-shots)", "",
         __doc__.split("\n\n", 2)[2].strip(), "",
         f"Budget {b:g} false alarms/h. Cells: **near recall** (+20/+30 dB) / mid (+6/+10 dB) / false alarms per hour "
         "(count). Main recall excludes fire (bonus); fire's false alarms are counted.", "",
         "| detector | validation mean AP | parameters | " + " | ".join(settings.values()) + " |",
         "|---|---|---|" + "---|" * len(settings)]
    for name, r in res.items():
        meta = info.get(name.split(" — ")[0], {})
        T.append((f"| {name} | {meta['val_mean_ap']:.3f} | {meta['n_params']} | " if meta else f"| {name} | — | — | ")
                 + " | ".join(sys_cell(r[s]) for s in settings) + " |")
    for s, lab in settings.items():
        T += ["", f"## Per hazard, near recall (false alarms): {lab}", "",
              "| hazard | " + " | ".join(res) + " |", "|---|" + "---|" * len(res)]
        for k in keys:
            T.append(f"| {k}{' (bonus)' if k == 'fire' else ''} | " + " | ".join(
                f"{pct(band({k: r[s]['per_hazard'][k]}, BANDS['near (+20/+30 dB)']))} ({r[s]['per_hazard'][k]['fa_episodes']})"
                for r in res.values()) + " |")
    Path(args.out).write_text("\n".join(T) + "\n")



if __name__ == "__main__":
    main()
