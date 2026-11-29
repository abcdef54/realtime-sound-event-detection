"""Export the int8 feature models for Generation 2: backbone features out, hazard heads in float on the device.

    PYTHONPATH=src:<dir with pyloudnorm> .venv-export/bin/python rsed_c/host/export_features.py

For Tyto (MN02) and Strix (MN04) the model maps a log-mel window (1, 128, 200, 1) to
  b5, b11, b13, b15   the pooled block features (the 'blocks' the linear heads use)
  direct              the AudioSet logits the detectors use (Tyto 18, Strix 19 columns)
The linear hazard heads run in float on the device on the dequantised outputs, so heads trained on
the PC see exactly the features the board computes.

int8 calibration (no test audio): the 400 neutral windows of baseline v1.1 (CochlScene Train +
FSD50K dev) plus 200 hazard windows from the head-training mixtures (FSD50K dev hazard events mixed
into CochlScene Train, cache/v6/hazards_mn04_cochl_full_tune_mix_w2_h1_r3.npz), so the output ranges
also cover loud hazard sounds.
Writes exports/features/<name>_w2s_{float32,int8}.tflite and rsed_c/deployed/<name>_features.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
import torch

from rsed.export.calibration import neutral_calibration_audio
from rsed.export.tflite import TFLiteRunner, TFMobileNetV3, convert, dense_1x1
from rsed.hazard_mix import EventAudio, HazardWindows, render
from rsed.models import EfficientATExtractor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deployed_heads import DEPLOYED, ROOT, deployed_head  # noqa: E402
from export_deployed import io_details  # noqa: E402

ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}
SR, WIN = 32000, 64000


class TFFeatures(TFMobileNetV3):
    def __init__(self, head: dict):
        super().__init__(head["net"], with_audioset_head=False)
        self.direct_wb = (tf.constant(np.asarray(head["Wd"].T[None, None], np.float32)),
                          tf.constant(np.asarray(head["bd"], np.float32)))

    def __call__(self, mel):
        out = super().__call__(mel)
        pooled = tf.reshape(out["pooled"], [-1, 1, 1, out["pooled"].shape[-1]])
        h = self.hswish(dense_1x1(pooled, self.fc1))
        d = dense_1x1(h, self.direct_wb)
        res = {f"b{c}": out[f"b{c}"] for c in self.collect}
        res["direct"] = tf.reshape(d, [-1, d.shape[-1]])
        return res


def hazard_windows(n: int, seed: int = 0) -> np.ndarray:
    """n windows of head-training mixtures (one per row), each the window that overlaps its event most."""
    hw = HazardWindows.load(ROOT / "cache/v6/hazards_mn04_cochl_full_tune_mix_w2_h1_r3.npz")
    rows = [i for i, r in enumerate(hw.rows) if r.hazard]
    rng = np.random.default_rng(seed)
    events = EventAudio({k: str(ROOT / v) for k, v in ROOTS.items()})
    out = []
    for r in rng.choice(rows, n, replace=False):
        w = np.flatnonzero(hw.row == r)
        s = hw.start_s[w]
        ov = np.minimum(s + 2.0, hw.offset[r]) - np.maximum(s, hw.onset[r])
        y, _, _ = render(hw.rows[r], events)
        a = int(round(float(s[np.argmax(ov)]) * SR))
        seg = y[a:a + WIN]
        out.append(np.pad(seg, (0, WIN - len(seg))))
    return np.stack(out).astype(np.float32)


def reference(head: dict, mels: np.ndarray) -> dict[str, np.ndarray]:
    net, out = head["net"], {}
    with torch.inference_mode():
        logits, feats = net(torch.from_numpy(mels).unsqueeze(1))
    for c, f in zip(net.collect_component_ids, feats["block_features"]):
        out[f"b{c}"] = f.numpy()
    out["direct"] = logits.numpy()[:, head["tags"]]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--neutral-windows", type=int, default=400)
    ap.add_argument("--hazard-windows", type=int, default=200)
    ap.add_argument("--cochlscene-root", default="/mnt/e/datasets/cochlscene")
    args = ap.parse_args()
    out_dir, meta_dir = ROOT / "exports/features", ROOT / "rsed_c/deployed"
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)

    neutral, info = neutral_calibration_audio(args.neutral_windows, 2.0, args.cochlscene_root, ROOT / "data/fsd50k",
                                              ROOT / "results/hazards/events.csv")
    hazard = hazard_windows(args.hazard_windows)
    fe = EfficientATExtractor.from_pretrained("mn02", device="cpu").frontend
    wav = np.concatenate([neutral, hazard])
    with torch.inference_mode():
        cal = np.concatenate([fe(torch.from_numpy(wav[i:i + 64])).numpy() for i in range(0, len(wav), 64)])
    print(f"calibration: {len(neutral)} neutral + {len(hazard)} hazard windows")
    check = cal[np.random.default_rng(1).choice(len(cal), 96, replace=False)]

    for name, (model, method) in DEPLOYED.items():
        head = deployed_head(model, method)
        ref = reference(head, check)
        tfm = TFFeatures(head)
        graph = {k: v.numpy() for k, v in tfm(tf.constant(check[..., None])).items()}
        f32 = convert(tfm, 128, check.shape[-1], mode="float32")
        i8 = convert(TFFeatures(head), 128, check.shape[-1], cal, mode="int8")
        (out_dir / f"{name}_w2s_float32.tflite").write_bytes(f32)
        (out_dir / f"{name}_w2s_int8.tflite").write_bytes(i8)
        r8 = TFLiteRunner(i8, num_threads=4)
        o8 = [r8(m) for m in check]
        q = {k: np.stack([o[k] for o in o8]) for k in o8[0]}
        blocks = lambda d: np.concatenate([d[f"b{c}"] for c in head["net"].collect_component_ids], 1)
        rel = float(np.linalg.norm(blocks(q) - blocks(ref)) / np.linalg.norm(blocks(ref)))
        iod = io_details(i8)
        dq = iod["outputs"]["direct"]
        meta = {"name": name, "backbone": model, "window_seconds": 2.0, "direct_audioset_classes": head["tags"],
                "block_order": [f"b{c}" for c in head["net"].collect_component_ids],
                "block_dims": [int(d) for d in head["net"].block_feature_dims],
                "calibration": {"neutral": info, "hazard_windows": len(hazard),
                                "hazard_source": "cache/v6/hazards_mn04_cochl_full_tune_mix_w2_h1_r3.npz (FSD50K dev + CochlScene Train)"},
                "int8": iod, "float32": io_details(f32), "float32_bytes": len(f32), "int8_bytes": len(i8),
                "checks": {"tf_graph_vs_torch_max_abs": {k: float(np.abs(graph[k] - ref[k]).max()) for k in ref},
                           "int8_block_rel_error": rel,
                           "int8_direct_mean_abs_logit_error": float(np.abs(q["direct"] - ref["direct"]).mean()),
                           "int8_direct_range": [(-128 - dq["zero_point"]) * dq["scale"], (127 - dq["zero_point"]) * dq["scale"]]}}
        (meta_dir / f"{name}_features.json").write_text(json.dumps(meta, indent=2) + "\n")
        c = meta["checks"]
        print(f"{name}: float32 {len(f32) / 1024:.0f} KB, int8 {len(i8) / 1024:.0f} KB | graph max err "
              f"{max(c['tf_graph_vs_torch_max_abs'].values()):.1e} | int8 block rel err {rel:.3f} | direct logit err "
              f"{c['int8_direct_mean_abs_logit_error']:.3f}, range {c['int8_direct_range'][0]:.2f}..{c['int8_direct_range'][1]:.2f} | "
              f"outputs {iod['output_order']}")


if __name__ == "__main__":
    main()
