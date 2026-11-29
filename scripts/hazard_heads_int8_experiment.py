"""Generation 2 experiment: linear heads for every trainable hazard, FP32 vs int8 (as on the ESP32-S3).

Fire is disabled (8 hazards). Baby cry has no training events (FSD50K has no baby-cry label), so heads
exist for the other 7 hazards and baby cry always uses its AudioSet output.

Stages (run in this order):
  extract  int8 features of the exact board models (exports/features/<name>_w2s_int8.tflite, TFLite Micro
           reference kernels = bit-exact with the board, board-style input rounding) for the SINS benchmark
           parts and the CochlScene Train head-training windows -> results/esp32_parity/feat_<name>_<part>.npz
           PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/hazard_heads_int8_experiment.py extract
  train    heads on [blocks, AudioSet logits of the detectors] with the strix_compact_train recipe
           (CochlScene Train mixtures + 150,000 background windows, user hold-out for weight decay),
           once on FP32 features (cache/v6) and once on int8 features -> research/.../gen2_heads/
           PYTHONPATH=src .venv/bin/python scripts/hazard_heads_int8_experiment.py train
  select   per hazard, head or AudioSet output, chosen on the CochlScene user hold-out (Generation 1 rule)
           PYTHONPATH=src .venv/bin/python scripts/hazard_heads_int8_experiment.py select
  score    every variant on SINS: 24 h calibration of all thresholds on the variant's own scores,
           13.58 h home test, mixtures; k-of-n rules and fallback of Strix 1 / Tyto 1
           PYTHONPATH=src .venv/bin/python scripts/hazard_heads_int8_experiment.py score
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

MODELS = {"tyto": "mn02", "strix": "mn04"}
SINS = ["sins_8k_tune_stream_w2_h1_first24h", "sins_8k_test_stream_w2_h1", "sins_8k_test_mix_w2_h1"]
TRAIN = ["cochl_full_tune_mix_w2_h1_r3", "cochl_full_tune_stream_w2_h1"]
N_BACKGROUND = 150000  # strix_compact_train.training_data
ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}
SR, WIN = 32000, 64000
FEAT = ROOT / "results/esp32_parity"
HEADS = ROOT / "research/benchmark_results/labelled_hazards/gen2_heads"
_W = {}


def meta(name: str) -> dict:
    return json.loads((ROOT / f"rsed_c/deployed/{name}_features.json").read_text())


def columns(m: dict) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Output names in the stored column order (blocks in collect order, then direct) and the dequantisation."""
    names = m["block_order"] + ["direct"]
    scale, zp = [], []
    for n in names:
        q = m["int8"]["outputs"][n]
        k = int(np.prod(q["shape"]))
        scale += [q["scale"]] * k
        zp += [q["zero_point"]] * k
    return names, np.asarray(scale, np.float32), np.asarray(zp, np.float32)


# ---------------------------------------------------------------------------------------------- extract
def _init():
    import torch
    from tflite_micro import runtime

    from rsed.hazard_mix import EventAudio
    from rsed.memguard import start_memory_guard
    from rsed.models.frontend import LogMelFrontend
    start_memory_guard(1000)
    torch.set_num_threads(1)
    _W["fe"] = LogMelFrontend().eval()
    _W["events"] = EventAudio({k: str(ROOT / v) for k, v in ROOTS.items()})
    _W["models"] = {}
    for name in MODELS:
        m = meta(name)
        it = runtime.Interpreter.from_bytes((ROOT / f"exports/features/{name}_w2s_int8.tflite").read_bytes(),
                                            arena_size=4 * 1024 * 1024)
        order = m["int8"]["output_order"]
        _W["models"][name] = (it, m["int8"]["input"], [order.index(n) for n in columns(m)[0]])


def _work(task):
    import torch

    from rsed.hazard_mix import band_limit, render
    row, starts, eight_k = task
    try:
        y, _, _ = render(row, _W["events"])
        if eight_k:
            y = band_limit(y)
    except Exception as e:  # noqa: BLE001
        return None, repr(e)
    if len(y) < WIN:
        y = np.pad(y, (0, WIN - len(y)))
    segs = [y[s:s + WIN] if s + WIN <= len(y) else np.pad(y[s:], (0, WIN - len(y[s:]))) for s in starts]
    with torch.inference_mode():
        mel = _W["fe"](torch.from_numpy(np.stack(segs).astype(np.float32))).numpy()
    out = {}
    for name, (it, q, idx) in _W["models"].items():
        rows = []
        for x in mel:
            it.set_input((np.clip(np.round(x / np.float32(q["scale"])) + q["zero_point"], -128, 127)
                          .astype(np.int8))[None, ..., None], 0)
            it.invoke()
            rows.append(np.concatenate([it.get_output(k).ravel() for k in idx]))
        out[name] = np.stack(rows)
    return out, ""


def manifest(part: str):
    """Rows, window rows, window starts and meta of a cache, without loading its (large) feature arrays."""
    from types import SimpleNamespace

    from rsed.hazard_mix import MixRow
    with np.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz", allow_pickle=False) as z:
        return SimpleNamespace(rows=[MixRow(**r) for r in json.loads(str(z["rows_json"]))], row=z["row"],
                               start_s=z["start_s"], meta=json.loads(str(z["meta_json"])))


def extract(workers: int) -> None:
    import multiprocessing as mp
    for part in SINS + TRAIN:
        path = FEAT / f"feat_{part}.npz"
        if path.exists():
            print(f"{part}: cached", flush=True)
            continue
        hw = manifest(part)
        keep = np.arange(len(hw.row))
        if part == "cochl_full_tune_stream_w2_h1":  # the same 150,000 windows as strix_compact_train
            keep = np.sort(np.random.default_rng(0).choice(len(hw.row), N_BACKGROUND, replace=False))
        pos = -np.ones(len(hw.row), np.int64)
        pos[keep] = np.arange(len(keep))
        by_row: dict[int, list[int]] = {}
        for w in keep:
            by_row.setdefault(int(hw.row[w]), []).append(int(w))
        eight_k = hw.meta.get("bandwidth") == "8k"
        tasks = [(hw.rows[r], [int(round(float(hw.start_s[w]) * SR)) for w in ws], eight_k) for r, ws in by_row.items()]
        rows = list(by_row)
        res, errors, t0, done = {}, {}, time.time(), 0
        with mp.get_context("spawn").Pool(workers, initializer=_init) as pool:  # fresh workers, small RSS
            for i, (out, err) in enumerate(pool.imap(_work, tasks, chunksize=8)):
                ws = by_row[rows[i]]
                if err:
                    errors[hw.rows[rows[i]].mix_id] = err
                    continue
                for n, a in out.items():
                    if n not in res:
                        res[n] = np.zeros((len(keep), a.shape[1]), np.int8)
                    res[n][pos[ws]] = a
                done += len(ws)
                if (i + 1) % 1000 == 0:
                    el = time.time() - t0
                    print(f"  {part}: {i + 1}/{len(tasks)} rows, {done}/{len(keep)} windows, {el / 60:.1f} min, "
                          f"~{el / done * (len(keep) - done) / 60:.0f} min left", flush=True)
        assert not errors, list(errors.items())[:3]
        np.savez(path, windows=keep, manifest_sha256=hw.meta["manifest_sha256"], **res)
        print(f"{part}: {len(keep)} windows in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------------------------------------ train
def int8_features(name: str, part: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(windows, blocks (W, D) float32, direct (W, T) float32) dequantised from the stored int8 outputs."""
    m = meta(name)
    names, scale, zp = columns(m)
    with np.load(FEAT / f"feat_{part}.npz") as z:
        raw = z[name].astype(np.float32)
        windows = z["windows"]
    x = (raw - zp) * scale
    d = sum(m["block_dims"])
    return windows, x[:, :d], x[:, d:]


def trainable_keys() -> list[str]:
    from rsed.hazards import enabled_hazards
    return [h.key for h in enabled_hazards() if h.key != "baby_cry"]


def training_set(name: str, model: str) -> dict:
    """FP32 and int8 features, labels and the user hold-out mask of the head-training windows."""
    from embedding_head_experiment import held, user_of
    from rsed.hazard_head import window_labels
    from rsed.hazard_mix import HazardWindows
    keys = trainable_keys()
    tags = meta(name)["direct_audioset_classes"]
    mix = HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_{TRAIN[0]}.npz")
    stream = HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_{TRAIN[1]}.npz")
    y, use = window_labels(mix, keys)
    pick = np.sort(np.random.default_rng(0).choice(len(stream.row), N_BACKGROUND, replace=False))
    val = np.r_[[held(user_of(mix.rows[i])) or (bool(mix.rows[i].hazard) and held(mix.rows[i].event_clip))
                 for i in mix.row[use]],
                [held(user_of(stream.rows[i])) for i in stream.row[pick]]].astype(bool)
    labels = np.concatenate([y[use], np.zeros((len(pick), len(keys)), np.uint8)])
    fp32 = np.concatenate([np.column_stack([mix.extra["blocks"][use], mix.logits[np.ix_(use, tags)]]),
                           np.column_stack([stream.extra["blocks"][pick], stream.logits[np.ix_(pick, tags)]])])
    w_mix, b_mix, d_mix = int8_features(name, TRAIN[0])
    w_st, b_st, d_st = int8_features(name, TRAIN[1])
    assert np.array_equal(w_mix, np.arange(len(mix.row))) and np.array_equal(w_st, pick)
    int8 = np.concatenate([np.column_stack([b_mix[use], d_mix[use]]), np.column_stack([b_st, d_st])])
    return {"fp32": fp32, "int8": int8, "labels": labels, "val": val, "keys": keys, "tags": tags}


def train() -> None:
    from rsed.hazard_head import train_linear_head
    HEADS.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, model in MODELS.items():
        d = training_set(name, model)
        val, labels, keys, tags = d["val"], d["labels"], d["keys"], d["tags"]
        for kind in ("fp32", "int8"):
            x = d[kind]
            t0 = time.time()
            head, rep = train_linear_head(x[~val], labels[~val], keys, x[val], labels[val], feature="blocks+selected_logits")
            head.meta["audioset_columns"] = tags
            head.meta["trained_on"] = kind
            head.save(HEADS / f"{name}_{kind}.npz")
            report[f"{name}_{kind}"] = rep
            print(f"{name} {kind}: {x.shape} trained in {time.time() - t0:.0f} s; {rep}", flush=True)
    (HEADS / "training_report.json").write_text(json.dumps(report, indent=2, default=float) + "\n")


def select() -> dict:
    """Generation 1 rule (hazard_head.choose_sources) on the CochlScene user hold-out: per hazard, the head if its
    validation average precision beats the hazard's AudioSet columns. The head is refit on the training users only
    (weight decay from training_report.json), so the hold-out is unseen. Glass break and scream have no AudioSet
    columns in these models and keep their heads."""
    from sklearn.metrics import average_precision_score
    from rsed.hazard_head import train_linear_head
    cfg = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json").read_text())["models"]
    rep = json.loads((HEADS / "training_report.json").read_text())
    out = {}
    for name, model in MODELS.items():
        d = training_set(name, model)
        val, labels, keys, tags = d["val"], d["labels"], d["keys"], d["tags"]
        bg = labels[val].sum(1) == 0
        for kind in ("fp32", "int8"):
            x = d[kind]
            head, _ = train_linear_head(x[~val], labels[~val], keys, weight_decays=(rep[f"{name}_{kind}"]["weight_decay"],),
                                        feature="blocks+selected_logits")
            z = head.logits(x[val])
            direct = x[val][:, -len(tags):]
            table = {}
            for j, k in enumerate(keys):
                y = labels[val][:, j]
                cls = [c for c in cfg[model]["hazards"][k]["classes"] if c < 527]
                row = {"val_positives": int(y.sum()), "ap_head": float(average_precision_score(y, z[:, j]))}
                if cls:
                    a = direct[:, [tags.index(c) for c in cls]].max(1)
                    row["ap_audioset"] = float(average_precision_score(y, a))
                    row["source"] = "head" if row["ap_head"] > row["ap_audioset"] else "audioset"
                else:
                    row["ap_audioset"], row["source"] = None, "head"
                table[k] = row
            out[f"{name}_{kind}"] = table
            chosen = [k for k, r in table.items() if r["source"] == "head"]
            print(f"{name} {kind}: heads chosen on validation: {chosen}", flush=True)
            for k, r in table.items():
                a = "   –  " if r["ap_audioset"] is None else f"{r['ap_audioset']:.3f}"
                print(f"    {k:12s} val positives {r['val_positives']:4d}  AP head {r['ap_head']:.3f}  AP AudioSet {a}  -> {r['source']}")
    (HEADS / "validation_selection.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


# ------------------------------------------------------------------------------------------------ score
VARIANTS = {  # hazards scored by their linear head; the others use their AudioSet columns
    "heads: glass break, scream": ("glass_break", "scream"),  # the Generation 1 scheme (fire dropped)
    "heads: all 7": "all",
}


def score() -> None:
    from rsed.hazard_mix import HazardWindows
    from rsed.hazard_head import LinearHead
    from strix_int8_board_benchmark import evaluate
    keys_all = trainable_keys()
    cfg = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json").read_text())["models"]
    results, lines = {}, []
    for name, model in MODELS.items():
        rules = {k: d for k, d in cfg[model]["hazards"].items() if k != "fire"}
        tags = meta(name)["direct_audioset_classes"]
        heads = {k: LinearHead.load(HEADS / f"{name}_{k}.npz") for k in ("fp32", "int8")}
        fp32, int8 = [], []
        for part in SINS:
            hw = HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_{part}.npz")
            w, b8, d8 = int8_features(name, part)
            assert np.array_equal(w, np.arange(len(hw.row)))
            fp32.append((hw, hw.extra["blocks"].astype(np.float32), hw.logits[:, tags].astype(np.float32)))
            int8.append((hw, b8, d8))
        runs = [("FP32", fp32, "fp32"), ("int8", int8, "fp32"), ("int8", int8, "int8")]
        sel_path = HEADS / "validation_selection.json"
        selection = json.loads(sel_path.read_text()) if sel_path.exists() else {}
        for prec, data, trained in runs:
            variants = dict(VARIANTS)
            key = f"{name}_{trained}"
            if key in selection and not (prec == "int8" and trained == "fp32"):
                chosen = tuple(k for k, r in selection[key].items() if r["source"] == "head")
                variants["heads chosen on validation: " + ", ".join(k.replace("_", " ") for k in chosen)] = chosen
            for vname, which in variants.items():
                use = keys_all if which == "all" else list(which)
                windows = []
                for hw, blocks, direct in data:
                    z = heads[trained].logits(np.column_stack([blocks, direct]))
                    windows.append(replace(hw, logits=np.column_stack([direct, z]).astype(np.float32), extra={}))
                cols = {k: ([len(tags) + keys_all.index(k)] if k in use else [tags.index(c) for c in d["classes"] if c < 527])
                        for k, d in rules.items()}
                assert all(cols.values()), cols
                label = f"{prec}, {vname}" + (" (heads trained on int8)" if trained == "int8" else "")
                r = evaluate(windows, rules, cols, recal=set(rules))
                results[f"{name} | {label}"] = r
                lines.append((name, label, r))
                print(f"{name:5s} {label:55s} loud {r['recall'][0]:.1%} mid {r['recall'][1]:.1%} 0 dB {r['recall'][2]:.1%} "
                      f"FA {r['false_alarms']} ({r['fa_per_hour']:.2f}/h)", flush=True)
    write_report(results, lines)


def write_report(results: dict, lines: list) -> None:
    keys = trainable_keys()
    L = ["# Generation 2 heads: a linear head for every hazard, FP32 vs int8 (ESP32-S3)", "",
         "Fire disabled (8 hazards). Heads: linear, on the pooled block features + the detectors' AudioSet logits, "
         "trained on CochlScene Train (strix_compact_train recipe) for the 7 hazards with training events; baby cry "
         "always uses its AudioSet output (no training events). int8 = the exact board feature models "
         "(`exports/features`, TFLite Micro reference kernels, bit-exact with the board), heads in float on the "
         "dequantised int8 features. Every variant recalibrates all thresholds on its own scores over the first "
         "24 h of SINS (0.5 false alarms per hour per branch, split over 8 hazards) and keeps the k-of-n rules and "
         "fallback of Strix 1 / Tyto 1. Test: 13.58 h of home background and the SINS mixtures. "
         "Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream).", "",
         "| Model | Variant | Loud | Mid | 0 dB | False alarms | FA/h |", "|---|---|---:|---:|---:|---:|---:|"]
    for name, label, r in lines:
        L.append(f"| {name.capitalize()} | {label} | {r['recall'][0]:.1%} | {r['recall'][1]:.1%} | {r['recall'][2]:.1%} | "
                 f"{r['false_alarms']} | {r['fa_per_hour']:.2f} |")
    L += ["", "## Loud recall per hazard (false alarms in brackets)", ""]
    labels = [l for n, l, _ in lines if n == "strix"]
    L.append("| Model | Hazard | " + " | ".join(labels) + " |")
    L.append("|---|---|" + "---:|" * len(labels))
    for name in MODELS:
        for k in ["explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "fireworks", "dog_bark"]:
            cells = []
            for label in labels:
                r = results[f"{name} | {label}"]
                v = r["per_hazard_recall"][k][0]
                cells.append(f"{'–' if v is None else f'{v:.1%}'} ({r['per_hazard_false_alarms'][k]})")
            L.append(f"| {name.capitalize()} | {k}{' (no head)' if k not in keys else ''} | " + " | ".join(cells) + " |")
    L += ["", "Produced by `scripts/hazard_heads_int8_experiment.py`; numbers in `gen2_heads_int8.json`, heads in `gen2_heads/`."]
    out = ROOT / "research/benchmark_results/labelled_hazards/gen2_heads_int8.md"
    out.write_text("\n".join(L) + "\n")
    out.with_suffix(".json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["extract", "train", "select", "score"])
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    import os
    os.chdir(ROOT)
    {"extract": lambda: extract(args.workers), "train": train, "select": select, "score": score}[args.stage]()


if __name__ == "__main__":
    main()
