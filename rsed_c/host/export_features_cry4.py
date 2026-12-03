"""Export the Strix (or Tyto) int8 feature model with 4 extra AudioSet outputs for the crying / distress heads.

    PYTHONPATH=src:<dir with pyloudnorm> .venv-export/bin/python rsed_c/host/export_features_cry4.py [strix|tyto]

Same model, calibration set and converter settings as export_features.py (Generation 2), plus one 1-element output
tensor per class, each with its own int8 scale: as22 Crying, sobbing; as24 Whimper; as25 Wail, moan; as38 Groan
(rows of the AudioSet head fc2 on the same hidden layer as `direct`). The existing outputs (b5, b11, b13, b15,
direct) must stay byte-identical to exports/features/strix_w2s_int8.tflite: checked here on the calibration check
windows; the full pipeline check is scripts/gen3_features.py check. The original files are not touched.
Writes exports/features/<name>_w2s_int8_cry4.tflite (+ float32) and rsed_c/deployed/<name>_cry4_features.json
(name = strix, the default, or tyto: Tyto 3.2, 2026-12-03, same output range for the extra outputs).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_features as X  # noqa: E402
from deployed_heads import DEPLOYED, ROOT, deployed_head  # noqa: E402
from export_deployed import io_details  # noqa: E402
from rsed.export.calibration import neutral_calibration_audio  # noqa: E402
from rsed.export.tflite import TFLiteRunner, convert, dense_1x1  # noqa: E402
from rsed.models import EfficientATExtractor  # noqa: E402

EXTRA = [22, 24, 25, 38]
# int8 range of the extra outputs. The Generation 2 calibration set has no crying, so the converter's ranges end at
# logit 0 (p = 0.5) and would clip every confident crying window. FP32 MN04 logits of these classes over CochlScene
# Train (all windows), the hazard and crying / laughter mixtures and 24 h of SINS reach -17.5 .. +1.7; the output
# tensors (CONV_2D output and its RESHAPE) are re-scaled to [-18, +6]. Only these tensors change (the kernels derive
# the requantisation from the tensor scale at prepare); weights, biases and every other tensor stay as converted.
EXTRA_RANGE = (-18.0, 6.0)


def patch_extra_ranges(model: bytes) -> bytes:
    from tensorflow.lite.tools import flatbuffer_utils as fu
    m = fu.read_model_from_bytearray(bytearray(model))
    sg = m.subgraphs[0]
    lo, hi = EXTRA_RANGE
    scale = (hi - lo) / 255.0
    zp = int(round(-128 - lo / scale))
    outs = {o.name.decode(): o.tensorIndex for o in m.signatureDefs[0].outputs}
    for c in EXTRA:
        t = outs[f"as{c}"]
        producer = next(op for op in sg.operators if t in op.outputs)  # RESHAPE
        for idx in (t, producer.inputs[0]):  # the reshape output and the conv output it reshapes
            q = sg.tensors[idx].quantization
            q.scale, q.zeroPoint = [scale], [zp]
    return bytes(fu.convert_object_to_bytearray(m))


class TFFeaturesCry4(X.TFFeatures):
    def __init__(self, head: dict):
        super().__init__(head)
        fc2 = head["net"].classifier[5]
        W, b = fc2.weight.detach().double().numpy(), fc2.bias.detach().double().numpy()
        self.extra_wb = {c: (tf.constant(np.asarray(W[[c]].T[None, None], np.float32)),
                             tf.constant(np.asarray(b[[c]], np.float32))) for c in EXTRA}

    def __call__(self, mel):
        out = X.TFMobileNetV3.__call__(self, mel)
        pooled = tf.reshape(out["pooled"], [-1, 1, 1, out["pooled"].shape[-1]])
        h = self.hswish(dense_1x1(pooled, self.fc1))
        d = dense_1x1(h, self.direct_wb)
        res = {f"b{c}": out[f"b{c}"] for c in self.collect}
        res["direct"] = tf.reshape(d, [-1, d.shape[-1]])
        for c, wb in self.extra_wb.items():
            e = dense_1x1(h, wb)
            res[f"as{c}"] = tf.reshape(e, [-1, 1])
        return res


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "strix"
    out_dir, meta_dir = ROOT / "exports/features", ROOT / "rsed_c/deployed"
    torch.set_num_threads(4)
    neutral, info = neutral_calibration_audio(400, 2.0, "/mnt/e/datasets/cochlscene", ROOT / "data/fsd50k",
                                              ROOT / "results/hazards/events.csv")
    hazard = X.hazard_windows(200)
    fe = EfficientATExtractor.from_pretrained("mn02", device="cpu").frontend
    wav = np.concatenate([neutral, hazard])
    with torch.inference_mode():
        cal = np.concatenate([fe(torch.from_numpy(wav[i:i + 64])).numpy() for i in range(0, len(wav), 64)])
    check = cal[np.random.default_rng(1).choice(len(cal), 96, replace=False)]
    model, method = DEPLOYED[name]
    head = deployed_head(model, method)
    i8 = patch_extra_ranges(convert(TFFeaturesCry4(head), 128, check.shape[-1], cal, mode="int8"))
    f32 = convert(TFFeaturesCry4(head), 128, check.shape[-1], mode="float32")
    old = (out_dir / f"{name}_w2s_int8.tflite").read_bytes()
    # existing outputs identical (raw int8) on the check windows
    ro, rn = tf.lite.Interpreter(model_content=old), tf.lite.Interpreter(model_content=i8)
    so, sn = ro.get_signature_runner(), rn.get_signature_runner()
    s, z = so.get_input_details()[next(iter(so.get_input_details()))]["quantization"]
    same, n_extra = True, {}
    for m in check:
        x = np.clip(np.round(m[None, ..., None] / s) + z, -128, 127).astype(np.int8)
        a, b = so(**{next(iter(so.get_input_details())): x}), sn(**{next(iter(sn.get_input_details())): x})
        same &= all(np.array_equal(a[k], b[k]) for k in a)
    iod, iod_old = io_details(i8), io_details(old)
    same_q = all(iod["outputs"][k] == iod_old["outputs"][k] for k in iod_old["outputs"])
    # extra outputs vs the float reference
    with torch.inference_mode():
        logits, _ = head["net"](torch.from_numpy(check).unsqueeze(1))
    r8 = TFLiteRunner(i8, num_threads=4)
    q = [r8(m) for m in check]
    for c in EXTRA:
        err = np.abs(np.array([o[f"as{c}"].ravel()[0] for o in q]) - logits.numpy()[:, c])
        n_extra[f"as{c}"] = {"mean_abs_logit_error": float(err.mean()), "max_abs_logit_error": float(err.max()),
                             "range": [(-128 - iod["outputs"][f"as{c}"]["zero_point"]) * iod["outputs"][f"as{c}"]["scale"],
                                       (127 - iod["outputs"][f"as{c}"]["zero_point"]) * iod["outputs"][f"as{c}"]["scale"]]}
    print(f"existing outputs byte-identical on {len(check)} windows: {same}; same quantisation: {same_q}")
    for k, v in n_extra.items():
        print(f"  {k}: int8 vs float logit error mean {v['mean_abs_logit_error']:.3f} max {v['max_abs_logit_error']:.3f}, "
              f"range {v['range'][0]:.2f}..{v['range'][1]:.2f}")
    if not (same and same_q):
        sys.exit("existing outputs changed: not writing the new model")
    (out_dir / f"{name}_w2s_int8_cry4.tflite").write_bytes(i8)
    (out_dir / f"{name}_w2s_float32_cry4.tflite").write_bytes(f32)
    base = json.loads((meta_dir / f"{name}_features.json").read_text())
    meta = {**base, "name": f"{name}_cry4", "extra_audioset_classes": EXTRA,
            "extra_outputs": [f"as{c}" for c in EXTRA], "int8": iod, "float32": io_details(f32),
            "int8_bytes": len(i8), "float32_bytes": len(f32),
            "checks": {**base["checks"], "existing_outputs_byte_identical_on_check_windows": bool(same),
                       "existing_outputs_same_quantisation": bool(same_q), "extra": n_extra},
            "extra_range": list(EXTRA_RANGE), "derived_from": f"exports/features/{name}_w2s_int8.tflite (Generation 2), same calibration and converter"}
    (meta_dir / f"{name}_cry4_features.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"wrote exports/features/{name}_w2s_int8_cry4.tflite ({len(i8) / 1024:.0f} KB, old {len(old) / 1024:.0f} KB); "
          f"outputs {iod['output_order']}")


if __name__ == "__main__":
    main()
