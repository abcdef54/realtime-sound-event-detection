"""Recall and false alarms of the deployed int8 detectors (as they run on the ESP32-S3) on SINS.

    PYTHONPATH=src:<dir with pyloudnorm> .venv-export/bin/python scripts/strix_int8_board_benchmark.py

Models: the exact int8 files flashed to the board (exports/deployed/{tyto,strix}_w2s_int8.tflite),
run with TFLite Micro's reference kernels, which matched the board bit for bit on 296 windows
(research/benchmark_results/esp32s3_parity). Inputs are quantised like the board does,
round(x / scale) + zero_point, from the Python mel front end (the same front end as the FP32
benchmark), so the comparison isolates int8.

Stage 1 re-renders every window of the three SINS parts used by strix_compact_benchmark.py
(first 24 h calibration, 13.58 h test background, hazard mixtures) and stores the raw int8
outputs in results/esp32_parity/int8board_<part>.npz (resumable per part).
Stage 2 scores, per model:
  FP32            the published compact benchmark (Tyto 1 Refit, Strix 1 Folded)
  int8, FP32 thr  int8 scores with the FP32 thresholds
  int8, recal     int8 scores, every threshold recalibrated on the int8 first 24 h
  (and FP32 recal-all, to check that the recalibration reproduces the FP32 thresholds)
Writes research/benchmark_results/labelled_hazards/strix_int8_board_24h.md.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/host"))

PARTS = ["sins_8k_tune_stream_w2_h1_first24h", "sins_8k_test_stream_w2_h1", "sins_8k_test_mix_w2_h1"]
MODELS = {"tyto": "mn02", "strix": "mn04"}
ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}
SR, WIN = 32000, 64000
OUT_DIR = ROOT / "results/esp32_parity"

_W = {}  # per-worker state


def _init():
    import torch
    from tflite_micro import runtime

    from rsed.hazard_mix import EventAudio
    from rsed.memguard import start_memory_guard
    from rsed.models.frontend import LogMelFrontend
    start_memory_guard(900)
    torch.set_num_threads(1)
    _W["fe"] = LogMelFrontend().eval()
    _W["events"] = EventAudio({k: str(ROOT / v) for k, v in ROOTS.items()})
    _W["models"] = {}
    for name in MODELS:
        meta = json.loads((ROOT / f"rsed_c/deployed/{name}.json").read_text())
        it = runtime.Interpreter.from_bytes((ROOT / f"exports/deployed/{name}_w2s_int8.tflite").read_bytes(),
                                            arena_size=4 * 1024 * 1024)
        _W["models"][name] = (it, meta["int8"]["input"])


def _work(task):
    import torch

    from rsed.hazard_mix import band_limit, render
    row, starts = task
    try:
        y, _, _ = render(row, _W["events"])
        y = band_limit(y)
    except Exception as e:  # noqa: BLE001
        return None, repr(e)
    segs = []
    for s in starts:
        seg = y[s:s + WIN]
        segs.append(np.pad(seg, (0, WIN - len(seg))) if len(seg) < WIN else seg)
    with torch.inference_mode():
        mel = _W["fe"](torch.from_numpy(np.stack(segs).astype(np.float32))).numpy()
    out = {}
    for name, (it, q) in _W["models"].items():
        rows = []
        for m in mel:
            x = np.clip(np.round(m / np.float32(q["scale"])) + q["zero_point"], -128, 127).astype(np.int8)
            it.set_input(x[None, ..., None], 0)
            it.invoke()
            rows.append(np.concatenate([it.get_output(0).ravel(), it.get_output(1).ravel()]))
        out[name] = np.stack(rows)
    return out, ""


def extract(workers: int) -> None:
    from strix_compact_train import load
    for part in PARTS:
        path = OUT_DIR / f"int8board_{part}.npz"
        if path.exists():
            print(f"{part}: cached", flush=True)
            continue
        hw = load("mn04", part)
        order = [np.flatnonzero(hw.row == r) for r in range(len(hw.rows))]
        tasks = [(hw.rows[r], [int(round(float(s) * SR)) for s in hw.start_s[w]]) for r, w in enumerate(order)]
        res = {}
        errors = {}
        t0, done = time.time(), 0
        with Pool(workers, initializer=_init) as pool:
            for r, (out, err) in enumerate(pool.imap(_work, tasks, chunksize=4)):
                if err:
                    errors[hw.rows[r].mix_id] = err
                else:
                    for n, a in out.items():
                        if n not in res:
                            res[n] = np.zeros((len(hw.row), a.shape[1]), np.int8)
                        res[n][order[r]] = a
                done += len(order[r])
                if (r + 1) % 200 == 0:
                    el = time.time() - t0
                    print(f"  {part}: {r + 1}/{len(tasks)} rows, {done}/{len(hw.row)} windows, "
                          f"{el / 60:.1f} min, ~{el / done * (len(hw.row) - done) / 60:.0f} min left", flush=True)
        assert not errors, errors
        np.savez(path, **res, manifest_sha256=hw.meta["manifest_sha256"])
        print(f"{part}: {len(hw.row)} windows in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------------------------- scoring
def evaluate(windows, rules, columns, thresholds=None, recal=()):
    """strix_compact_benchmark.evaluate with explicit thresholds and a set of hazards to recalibrate."""
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import choose_threshold_rule, event_hits, kofn, stream_hours
    from rsed.hazards import canonical_key, enabled_hazards
    from strix_compact_benchmark import BANDS
    from strix_fallback import calibrate, fallback_score
    cal, bg, mix = windows
    hours = stream_hours(cal).sum()
    flags = np.zeros((len(rules), len(bg.row)), bool)
    keys = np.array([canonical_key(r.hazard) for r in mix.rows])
    levels = np.array([r.ebr for r in mix.rows])
    detected = np.zeros(len(keys), bool)
    used = {}
    for i, (key, detector) in enumerate(rules.items()):
        rule = tuple(detector["rule"])
        s, b, x = [hw.probs(columns[key]) for hw in windows]
        t, u = (thresholds or {}).get(key, (detector["primary_threshold"], detector["fallback_threshold"]))
        if key in recal:
            budget = 0.5 / len(rules)
            t = choose_threshold_rule(s, cal.row, hours, budget, rule)
            p = kofn(s >= t, cal.row, rule)
            u = calibrate(np.zeros_like(p), fallback_score(s, cal.row, p), cal.row, hours, budget)
        used[key] = (float(t), float(u))
        q = kofn(b >= t, bg.row, rule)
        flags[i] = q | (fallback_score(b, bg.row, q) >= u)
        r = kofn(x >= t, mix.row, rule)
        primary, _ = event_hits(x, t, mix, rule)
        extended = replace(mix, offset=mix.offset + (rule[1] - 1) * mix.meta["hop_seconds"])
        fallback, _ = event_hits(fallback_score(x, mix.row, r), u, extended)
        own = keys == key
        detected[own] = (primary | fallback)[own]
    scored = np.isin(keys, [h.key for h in enabled_hazards() if h.recall_scored])
    recalls = [float(detected[scored & np.isin(levels, band)].mean()) for band in BANDS]
    per = {k: [float(detected[(keys == k) & np.isin(levels, band)].mean()) if ((keys == k) & np.isin(levels, band)).any()
               else None for band in BANDS] for k in rules}
    n = int(episode_starts(flags.any(0), bg.row).sum())
    per_fa = {k: int(episode_starts(flags[i], bg.row).sum()) for i, k in enumerate(rules)}
    return {"recall": recalls, "false_alarms": n, "fa_per_hour": n / stream_hours(bg).sum(), "thresholds": used,
            "per_hazard_recall": per, "per_hazard_false_alarms": per_fa}


def score() -> dict:
    from rsed.hazard_head import LinearHead
    from rsed.models.extractor import EfficientATExtractor
    from strix_compact_benchmark import project
    from strix_compact_train import CONFIG, OUT, direct_columns, load, model_specs
    specs = model_specs(False)
    results = {}
    for name, model in MODELS.items():
        meta = json.loads((ROOT / f"rsed_c/deployed/{name}.json").read_text())
        spec = specs[model]
        rules = spec["hazards"]
        tags = direct_columns(rules)
        weak = [k for k, d in rules.items() if d["classes"][0] >= 527]
        assert tags == meta["direct_audioset_classes"] and weak == meta["supervised_hazards"]
        full = LinearHead.load(CONFIG.parent / spec["head_file"])
        trained = LinearHead.load(OUT / f"{model}.npz")
        net = EfficientATExtractor.from_pretrained(model, device="cpu").net
        cols = {k: [len(tags) + weak.index(k)] if k in weak else [tags.index(i) for i in d["classes"]]
                for k, d in rules.items()}
        variant = 2 if meta["head"] == "refit" else 3  # strix_compact_benchmark VARIANTS: 1B refit, 2 folded
        fp32, int8 = [], []
        oq = meta["int8"]["outputs"]
        scale = np.r_[[oq["direct"]["scale"]] * len(tags), [oq["supervised"]["scale"]] * len(weak)].astype(np.float32)
        zp = np.r_[[oq["direct"]["zero_point"]] * len(tags), [oq["supervised"]["zero_point"]] * len(weak)].astype(np.float32)
        for part in PARTS:
            hw = load(model, part)
            outputs, _ = project(hw, net, full, trained, tags, weak)
            fp32.append(replace(hw, logits=outputs[variant], extra={}))
            with np.load(OUT_DIR / f"int8board_{part}.npz") as z:
                assert str(z["manifest_sha256"]) == hw.meta["manifest_sha256"]
                raw = z[name].astype(np.float32)
            int8.append(replace(hw, logits=((raw - zp) * scale).astype(np.float32), extra={}))
        recal_fp32 = set(weak) if meta["head"] == "refit" else set()
        ref = evaluate(fp32, rules, cols, recal=recal_fp32)
        results[name] = {
            "fp32": ref,
            "int8_fp32_thresholds": evaluate(int8, rules, cols, thresholds=ref["thresholds"]),
            "int8_recalibrated": evaluate(int8, rules, cols, recal=set(rules)),
            "fp32_recalibrated_check": evaluate(fp32, rules, cols, recal=set(rules)),
        }
        for k, v in results[name].items():
            print(f"{name} {k:26s} loud {v['recall'][0]:.1%} mid {v['recall'][1]:.1%} 0 dB {v['recall'][2]:.1%} "
                  f"FA {v['false_alarms']} ({v['fa_per_hour']:.2f}/h)", flush=True)
    return results


def write_report(results: dict) -> None:
    from rsed.hazard_eval import stream_hours
    labels = {"fp32": "FP32 (published)", "int8_fp32_thresholds": "int8, FP32 thresholds",
              "int8_recalibrated": "int8, recalibrated on int8 first 24 h", "fp32_recalibrated_check": "FP32, recalibrated (check)"}
    L = ["# Deployed int8 detectors (as on the ESP32-S3) vs FP32 on SINS, 24 h calibration", "",
         "Tyto 1 Refit (MN02) and Strix 1 Folded (MN04). int8 = the exact models flashed to the board, run with "
         "TFLite Micro reference kernels (bit-exact with the board on 296 windows), inputs quantised like the board. "
         "Same windows, rules, fallback and 13.58 h home test as `strix_compact_24h_with_mn01.md`. "
         "Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream), fire counts toward false alarms only.", "",
         "| Model | Scores and thresholds | Loud | Mid | 0 dB | False alarms | FA/h |", "|---|---|---:|---:|---:|---:|---:|"]
    for name, res in results.items():
        for k, v in res.items():
            L.append(f"| {name.capitalize()} | {labels[k]} | {v['recall'][0]:.1%} | {v['recall'][1]:.1%} | "
                     f"{v['recall'][2]:.1%} | {v['false_alarms']} | {v['fa_per_hour']:.2f} |")
    L += ["", "## Per hazard, loud recall and false alarms", "",
          "| Model | Hazard | FP32 loud | int8 recal loud | FP32 FA | int8 recal FA |", "|---|---|---:|---:|---:|---:|"]
    for name, res in results.items():
        a, b = res["fp32"], res["int8_recalibrated"]
        for k in a["per_hazard_recall"]:
            ra, rb = a["per_hazard_recall"][k][0], b["per_hazard_recall"][k][0]
            fmt = lambda r: "–" if r is None else f"{r:.1%}"
            L.append(f"| {name.capitalize()} | {k} | {fmt(ra)} | {fmt(rb)} | {a['per_hazard_false_alarms'][k]} | "
                     f"{b['per_hazard_false_alarms'][k]} |")
    L += ["", "Produced by `scripts/strix_int8_board_benchmark.py`; numbers in `strix_int8_board_24h.json`."]
    out = ROOT / "research/benchmark_results/labelled_hazards/strix_int8_board_24h.md"
    out.write_text("\n".join(L) + "\n")
    out.with_suffix(".json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--stage", choices=["all", "extract", "score"], default="all")
    args = ap.parse_args()
    os.chdir(ROOT)
    if args.stage in ("all", "extract"):
        extract(args.workers)
    if args.stage in ("all", "score"):
        write_report(score())


if __name__ == "__main__":
    main()
