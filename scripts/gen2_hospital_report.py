"""Hospital-like results of the frozen Generation 2 detectors (Strix 2 / Tyto 2 and their All variants).

Reporting only: the models are frozen (src/rsed/metadata/hazard_models/gen2_int8_site24h.json). The user
allowed CochlScene Test for these numbers on 2026-11-29; nothing is chosen from them.

Protocol of scripts/strix_hospital_calibration.py: thresholds recalibrated on 24 h of hospital-like CochlScene
Train background (6 h each of Cafe, CrowdedIndoor, Elevator, Restaurant; 5 seeded draws, medians reported),
tested on the hospital-like CochlScene Test background (6.61 h) and hazard mixtures. Rules, fallback and the
0.5 false alarms per hour per branch budget (split over 8 hazards) are those of the frozen models.
int8 = the board feature models (TFLite Micro reference kernels, bit-exact with the board) + int8-trained heads;
FP32 = the same backbone in FP32 + FP32-trained heads with the same head choices, for reference.

  PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/gen2_hospital_report.py extract
  PYTHONPATH=src .venv/bin/python scripts/gen2_hospital_report.py score
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hazard_heads_int8_experiment as E  # noqa: E402

SCENES = ("Cafe", "CrowdedIndoor", "Elevator", "Restaurant")  # = GROUPS["hospital_approx"]
SEEDS = range(5)
PARTS = {"cal": "cochl_full_tune_stream_w2_h1", "bg": "cochl_full_test_stream_w2_h1", "mix": "cochl_full_test_mix_w2_h1"}
FROZEN = ROOT / "src/rsed/metadata/hazard_models/gen2_int8_site24h.json"
OUT = ROOT / "research/benchmark_results/labelled_hazards/gen2_hospital_cochlscene.md"


def feat_path(part: str) -> Path:
    return E.FEAT / f"feat_{part}_hospital.npz"


def extract(workers: int) -> None:
    import multiprocessing as mp
    from rsed.datasets.cochlscene import GROUPS
    assert set(SCENES) == set(GROUPS["hospital_approx"])
    for part in PARTS.values():
        path = feat_path(part)
        if path.exists():
            print(f"{part}: cached", flush=True)
            continue
        hw = E.manifest(part)
        rows = np.flatnonzero([r.scene in SCENES for r in hw.rows])
        keep = np.flatnonzero(np.isin(hw.row, rows))
        pos = -np.ones(len(hw.row), np.int64)
        pos[keep] = np.arange(len(keep))
        by_row: dict[int, list[int]] = {}
        for w in keep:
            by_row.setdefault(int(hw.row[w]), []).append(int(w))
        tasks = [(hw.rows[r], [int(round(float(hw.start_s[w]) * E.SR)) for w in ws], hw.meta.get("bandwidth") == "8k")
                 for r, ws in by_row.items()]
        order = list(by_row)
        res, t0, done = {}, time.time(), 0
        with mp.get_context("spawn").Pool(workers, initializer=E._init) as pool:
            for i, (out, err) in enumerate(pool.imap(E._work, tasks, chunksize=8)):
                assert not err, (hw.rows[order[i]].mix_id, err)
                ws = by_row[order[i]]
                for n, a in out.items():
                    res.setdefault(n, np.zeros((len(keep), a.shape[1]), np.int8))[pos[ws]] = a
                done += len(ws)
                if (i + 1) % 2000 == 0:
                    el = time.time() - t0
                    print(f"  {part}: {done}/{len(keep)} windows, {el / 60:.1f} min, "
                          f"~{el / done * (len(keep) - done) / 60:.0f} min left", flush=True)
        np.savez(path, windows=keep, manifest_sha256=hw.meta["manifest_sha256"], **res)
        print(f"{part}: {len(keep)} hospital-like windows in {(time.time() - t0) / 60:.1f} min", flush=True)


def score() -> None:
    from cochl_report import keep_scenes
    from rsed.hazard_head import LinearHead
    from rsed.hazard_mix import HazardWindows
    from strix_int8_board_benchmark import evaluate
    frozen = json.loads(FROZEN.read_text())["models"]
    keys_all = E.trainable_keys()
    results, rows_md = {}, []
    for name, model in E.MODELS.items():
        tags = E.meta(name)["direct_audioset_classes"]
        heads = {"fp32": LinearHead.load(E.HEADS / f"{name}_fp32.npz"),
                 "int8": LinearHead.load(ROOT / "src/rsed/metadata/hazard_models" / f"gen2_{name}_heads_int8.npz")}
        data = {}
        for role, part in PARTS.items():
            full = HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_{part}.npz")
            hw = keep_scenes(full, set(SCENES))
            with np.load(feat_path(part)) as z:
                assert str(z["manifest_sha256"]) == full.meta["manifest_sha256"]
                assert np.array_equal(z["windows"], np.flatnonzero(np.isin(full.row, np.flatnonzero(
                    [r.scene in SCENES for r in full.rows]))))
                raw = z[name]
            del full
            m = E.meta(name)
            _, scale, zp = E.columns(m)
            x8 = (raw.astype(np.float32) - zp) * scale
            d = sum(m["block_dims"])
            data[role] = {"hw": hw, "fp32": (hw.extra["blocks"].astype(np.float32), hw.logits[:, tags].astype(np.float32)),
                          "int8": (x8[:, :d], x8[:, d:])}
        cal_full = data["cal"]["hw"]
        scene = np.array([r.scene for r in cal_full.rows])
        hours_ok = np.allclose([(cal_full.start_s[cal_full.row == r].max() + 2.0) for r in range(3)], 10.0, atol=0.01)
        assert hours_ok
        for codename, spec in frozen.items():
            if spec["backbone"] != model:
                continue
            rules = {k: {"rule": h["rule"], "classes": [], "primary_threshold": h["primary_threshold"],
                         "fallback_threshold": h["fallback_threshold"]} for k, h in spec["hazards"].items()}
            use = [k for k, h in spec["hazards"].items() if h["source"] == "head"]
            cols = {k: ([len(tags) + keys_all.index(k)] if k in use else
                        [tags.index(int(c.split(":")[1])) for c in spec["hazards"][k]["column"]]) for k in rules}
            for prec in ("fp32", "int8"):
                wins = {}
                for role, d in data.items():
                    b, a = d[prec]
                    z = heads[prec].logits(np.column_stack([b, a]))
                    wins[role] = replace(d["hw"], logits=np.column_stack([a, z]).astype(np.float32), extra={})
                runs = []
                for seed in SEEDS:
                    rng = np.random.default_rng(seed)
                    order = [rng.permutation(np.flatnonzero(scene == s)) for s in SCENES]
                    rows = np.concatenate([idx[:24 * 90] for idx in order])
                    assert len(np.unique(rows)) == 24 * 360
                    keep = np.zeros(len(cal_full.rows), bool)
                    keep[rows] = True
                    cal = wins["cal"].select_rows(keep)
                    runs.append(evaluate([cal, wins["bg"], wins["mix"]], rules, cols, recal=set(rules)))
                label = f"{codename} {'int8' if prec == 'int8' else 'FP32 reference'}"
                results[label] = runs
                rows_md.append((label, runs))
                med = lambda f: float(np.median([f(r) for r in runs]))
                print(f"{label:28s} loud {med(lambda r: r['recall'][0]):.1%} mid {med(lambda r: r['recall'][1]):.1%} "
                      f"0 dB {med(lambda r: r['recall'][2]):.1%} FA {med(lambda r: r['false_alarms']):.0f} "
                      f"({min(r['false_alarms'] for r in runs)}-{max(r['false_alarms'] for r in runs)})", flush=True)
            if prec == "int8" and " All" not in codename:  # cross-check: frozen SINS home thresholds, no recalibration
                r = evaluate([wins["cal"], wins["bg"], wins["mix"]], rules, cols)
                results[f"{codename} int8, SINS home thresholds"] = [r]
                rows_md.append((f"{codename} int8, SINS home thresholds (no recalibration)", [r]))
                print(f"{codename} int8 with SINS home thresholds: loud {r['recall'][0]:.1%} FA {r['false_alarms']}", flush=True)
    write(results, rows_md, data["bg"]["hw"])


def write(results: dict, rows_md: list, bg) -> None:
    from rsed.hazard_eval import stream_hours
    test_hours = float(stream_hours(bg).sum())
    med = lambda runs, f: float(np.median([f(r) for r in runs]))
    L = ["# Generation 2 on hospital-like CochlScene (frozen models, reporting only)", "",
         "Strix 2 / Tyto 2 (heads for glass break, scream, alarm, siren, dog bark) and their All variants (heads for all 7 "
         "trainable hazards), frozen in `src/rsed/metadata/hazard_models/gen2_int8_site24h.json`. int8 = the board feature "
         "model + int8-trained heads; FP32 reference = same backbone in FP32 + FP32-trained heads with the same head choices. "
         "Thresholds recalibrated on 24 h of hospital-like CochlScene Train background (6 h each of Cafe, CrowdedIndoor, "
         "Elevator, Restaurant; 5 seeded draws; medians, false-alarm range in brackets), as in "
         f"`strix_hospital_calibration_fp32.md`. Test: hospital-like CochlScene Test, {test_hours:.2f} h of background and "
         "the hazard mixtures. **CochlScene Test was used with the user's permission (2026-11-29) only to report these frozen "
         "models; nothing was chosen on it.** Rules, fallback and budget (0.5 false alarms per hour per branch, split over 8 "
         "hazards) are the frozen models'. Fire is disabled. Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream).", "",
         "| Model | Loud | Mid | 0 dB | False alarms | FA/h |", "|---|---:|---:|---:|---:|---:|"]
    for label, runs in rows_md:
        fa = [r["false_alarms"] for r in runs]
        rng = f" ({min(fa)}–{max(fa)})" if len(runs) > 1 else ""
        L.append(f"| {label} | {med(runs, lambda r: r['recall'][0]):.1%} | {med(runs, lambda r: r['recall'][1]):.1%} | "
                 f"{med(runs, lambda r: r['recall'][2]):.1%} | {np.median(fa):.0f}{rng} | {np.median(fa) / test_hours:.2f} |")
    L += ["", "## Loud recall per hazard (median over the 5 draws)", ""]
    labels = [l for l, runs in rows_md if len(runs) > 1]
    L.append("| Hazard | " + " | ".join(labels) + " |")
    L.append("|---|" + "---:|" * len(labels))
    for k in ["explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "fireworks", "dog_bark"]:
        cells = []
        for l in labels:
            v = [r["per_hazard_recall"][k][0] for r in results[l] if r["per_hazard_recall"][k][0] is not None]
            cells.append(f"{np.median(v):.1%}" if v else "–")
        L.append(f"| {k} | " + " | ".join(cells) + " |")
    L += ["", "Produced by `scripts/gen2_hospital_report.py`; per-draw numbers in `gen2_hospital_cochlscene.json`."]
    OUT.write_text("\n".join(L) + "\n")
    OUT.with_suffix(".json").write_text(json.dumps(results, indent=1) + "\n")
    print(f"wrote {OUT}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["extract", "score"])
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    import os
    os.chdir(ROOT)
    extract(args.workers) if args.stage == "extract" else score()


if __name__ == "__main__":
    main()
