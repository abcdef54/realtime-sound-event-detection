"""Export the deployed Generation 1 detectors to TFLite (float32 and int8) for the ESP32-S3.

    PYTHONPATH=src .venv-export/bin/python rsed_c/host/export_deployed.py

  tyto  = Tyto 1 Refit   (MN02 backbone, refitted reduced head)
  strix = Strix 1 Folded (MN04 backbone, original head folded into the AudioSet projection)

Each model maps a normalised log-mel window (1, 128, 200, 1) to two outputs:
  direct      (1, T)  the AudioSet logits the detector uses (T = 18 for Tyto, 19 for Strix)
  supervised  (1, 3)  the linear-head logits for glass_break, scream, fire
Both heads reduce to   direct = h Wd^T + bd   and   supervised = h A + blocks B + c,
with h = hardswish(fc1(pooled)) and blocks = the pooled block features (b5, b11, b13, b15).
The two outputs are separate tensors so each gets its own int8 scale.

The float graph is checked against the original head formulas (LinearHead on [blocks, logits]),
then exported with neutral int8 calibration (CochlScene Train + FSD50K dev, as for baseline v1.1).
Writes exports/deployed/<name>_w2s_{float32,int8}.tflite and rsed_c/deployed/<name>.json
(columns, hazard -> output mapping, rules, thresholds, quantisation, check results).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import tensorflow as tf
import torch

import sys

from rsed.export.calibration import neutral_calibration_audio
from rsed.export.tflite import TFLiteRunner, TFMobileNetV3, convert, dense_1x1
from rsed.models import EfficientATExtractor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deployed_heads import DEPLOYED, ROOT, deployed_head, reference  # noqa: E402

SR, SECONDS = 32000, 2.0


class TFDeployed(TFMobileNetV3):
    def __init__(self, head: dict):
        super().__init__(head["net"], with_audioset_head=False)
        f32 = lambda a: tf.constant(np.asarray(a, np.float32))
        self.direct_wb = (f32(head["Wd"].T[None, None]), f32(head["bd"]))
        self.sup_h = (f32(head["A"][None, None]), f32(head["c"]))
        self.sup_blocks, off = [], 0
        for d in head["net"].block_feature_dims:
            self.sup_blocks.append((f32(head["B"][off:off + d][None, None]), f32(np.zeros(3))))
            off += d
        assert off == head["dim"]

    def __call__(self, mel):
        out = super().__call__(mel)
        col = lambda x: tf.reshape(x, [-1, 1, 1, x.shape[-1]])
        pooled = col(out["pooled"])
        h = self.hswish(dense_1x1(pooled, self.fc1))
        sup = dense_1x1(h, self.sup_h)
        for cid, wb in zip(self.collect, self.sup_blocks):
            sup = sup + dense_1x1(col(out[f"b{cid}"]), wb)
        d = dense_1x1(h, self.direct_wb)
        return {"direct": tf.reshape(d, [-1, d.shape[-1]]), "supervised": tf.reshape(sup, [-1, 3])}


def run_tflite(model_bytes: bytes, mels: np.ndarray) -> dict[str, np.ndarray]:
    r = TFLiteRunner(model_bytes, num_threads=4)
    outs = [r(m) for m in mels]
    return {k: np.stack([o[k] for o in outs]) for k in outs[0]}


def sig(x):
    return 1.0 / (1.0 + np.exp(-x.astype(np.float64)))


def compare(ref: dict, test: dict) -> dict:
    return {k: {"logit_max_abs": float(np.abs(ref[k] - test[k]).max()),
                "prob_max_abs": float(np.abs(sig(ref[k]) - sig(test[k])).max()),
                "prob_mean_abs": float(np.abs(sig(ref[k]) - sig(test[k])).mean())} for k in ("direct", "supervised")}


def io_details(model_bytes: bytes) -> dict:
    """Input / output quantisation and the subgraph output order (what TFLite Micro sees)."""
    r = TFLiteRunner(model_bytes, num_threads=1)
    plain = tf.lite.Interpreter(model_content=model_bytes, experimental_op_resolver_type=
                                tf.lite.experimental.OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES)
    plain.allocate_tensors()
    by_index = {d["index"]: n for n, d in r.outs.items()}
    order = [by_index[d["index"]] for d in plain.get_output_details()]
    q = lambda d: {"scale": float(d["quantization"][0]), "zero_point": int(d["quantization"][1]),
                   "dtype": np.dtype(d["dtype"]).name, "shape": [int(s) for s in d["shape"]]}
    return {"input": q(r.inp), "outputs": {n: q(r.outs[n]) for n in order}, "output_order": order,
            "ops": r.op_names(model_bytes)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", default=list(DEPLOYED))
    ap.add_argument("--calib-windows", type=int, default=400)
    ap.add_argument("--cochlscene-root", default="/mnt/e/datasets/cochlscene")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "exports/deployed")
    ap.add_argument("--meta-dir", type=Path, default=ROOT / "rsed_c/deployed")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.meta_dir.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)

    wav, info = neutral_calibration_audio(args.calib_windows, SECONDS, args.cochlscene_root, ROOT / "data/fsd50k",
                                          ROOT / "results/hazards/events.csv")
    fe = EfficientATExtractor.from_pretrained("mn02", device="cpu").frontend
    with torch.inference_mode():
        cal = np.concatenate([fe(torch.from_numpy(wav[i:i + 64])).numpy() for i in range(0, len(wav), 64)])
    print(f"calibration: {info['n_windows']} windows, mel {cal.shape}")
    check = cal[np.random.default_rng(1).choice(len(cal), 64, replace=False)]

    for name in args.models:
        model, method = DEPLOYED[name]
        head = deployed_head(model, method)
        ref = reference(head, check)
        tfm = TFDeployed(head)
        graph = {k: v.numpy() for k, v in tfm(tf.constant(check[..., None])).items()}
        f32 = convert(tfm, 128, check.shape[-1], mode="float32")
        i8 = convert(TFDeployed(head), 128, check.shape[-1], cal, mode="int8")
        (args.out_dir / f"{name}_w2s_float32.tflite").write_bytes(f32)
        (args.out_dir / f"{name}_w2s_int8.tflite").write_bytes(i8)
        checks = {"tf_graph_vs_reference": compare(ref, graph), "tflite_float32_vs_reference": compare(ref, run_tflite(f32, check)),
                  "tflite_int8_vs_reference_calib_windows": compare(ref, run_tflite(i8, check))}
        rules = head["rules"]
        hazards = {k: {"output": "supervised", "columns": [head["weak"].index(k)]} if k in head["weak"] else
                   {"output": "direct", "columns": [head["tags"].index(c) for c in d["classes"]]} for k, d in rules.items()}
        meta = {"name": name, "backbone": model, "head": method, "window_seconds": SECONDS, "hop_seconds": 1.0,
                "direct_audioset_classes": head["tags"], "supervised_hazards": head["weak"],
                "hazards": hazards, "rules": {k: d["rule"] for k, d in rules.items()},
                "thresholds_from_config": {k: [d["primary_threshold"], d["fallback_threshold"]] for k, d in rules.items()},
                "threshold_note": ("Folded keeps the original thresholds." if method == "folded" else
                                   "Refit recalibrates both thresholds of the supervised hazards on the first SINS day "
                                   "(scripts/strix_compact_benchmark.py); the config values for them are not the deployed ones."),
                "calibration": info, "float32_bytes": len(f32), "int8_bytes": len(i8),
                "int8": io_details(i8), "float32": io_details(f32), "checks": checks}
        (args.meta_dir / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n")
        g, l8 = checks["tf_graph_vs_reference"], checks["tflite_int8_vs_reference_calib_windows"]
        print(f"{name}: T={len(head['tags'])}, float32 {len(f32) / 1024:.0f} KB, int8 {len(i8) / 1024:.0f} KB | "
              f"graph vs reference logit max {g['direct']['logit_max_abs']:.2e} / {g['supervised']['logit_max_abs']:.2e} | "
              f"int8 prob mean|diff| {l8['direct']['prob_mean_abs']:.4f} / {l8['supervised']['prob_mean_abs']:.4f} | "
              f"outputs {meta['int8']['output_order']} | ops {meta['int8']['ops']}")


if __name__ == "__main__":
    main()
