"""The int8 feature model of a recipe: a log-mel window (1, 128, 200, 1) -> what the board's detector reads.

Outputs (one int8 tensor each, its own scale):
  b5, b11, b13, b15   the pooled block features of the backbone (the heads' "blocks")
  direct              AudioSet logits of `recipe.direct_classes` (rows of the AudioSet head on its hidden layer)
  as<c>               one logit per class of `recipe.extra_classes` (crying-like sounds for the adult crying head)
The heads run in float on the board on the dequantised outputs, so heads trained on the PC see exactly what the board
computes. int8 calibration (no test audio): 400 neutral windows (CochlScene Train + FSD50K dev, test-event clips
excluded) and 200 hazard windows of the head-training mixtures, so the ranges cover loud hazards too. The calibration
set holds no crying, so the converter would clip every confident crying logit: the extra outputs are re-scaled to
EXTRA_RANGE afterwards (only those tensors; the kernels derive the requantisation from the tensor scale).

Needs TensorFlow (the export environment, .venv-export). Writes recipe.feature_model and recipe.feature_metadata.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import data

SR, WIN = 32000, 64000
EXTRA_RANGE = (-18.0, 6.0)  # logits; FP32 MN04 crying-like logits over all build parts reach -17.5 .. +1.7
CALIBRATION_HAZARD_PART = str(data.window_table(data.TRAIN_MIX))  # the head-training mixtures


def hazard_windows(n: int, seed: int = 0) -> np.ndarray:
    """n windows of head-training mixtures (one per row), each the window that overlaps its event most."""
    from ..hazards.mixtures import EVENT_ROOTS, EventAudio, HazardWindows, render
    hw = HazardWindows.load(CALIBRATION_HAZARD_PART)
    rows = [i for i, r in enumerate(hw.rows) if r.hazard]
    rng = np.random.default_rng(seed)
    events = EventAudio(EVENT_ROOTS)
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


def io_details(model_bytes: bytes) -> dict:
    """Input / output quantisation and the subgraph output order (what TFLite Micro sees)."""
    import tensorflow as tf

    from ..export.tflite import TFLiteRunner
    r = TFLiteRunner(model_bytes, num_threads=1)
    plain = tf.lite.Interpreter(model_content=model_bytes, experimental_op_resolver_type=
                                tf.lite.experimental.OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES)
    plain.allocate_tensors()
    by_index = {d["index"]: n for n, d in r.outs.items()}
    order = [by_index[d["index"]] for d in plain.get_output_details()]

    def q(d):
        return {"scale": float(d["quantization"][0]), "zero_point": int(d["quantization"][1]),
                "dtype": np.dtype(d["dtype"]).name, "shape": [int(s) for s in d["shape"]]}
    return {"input": q(r.inp), "outputs": {n: q(r.outs[n]) for n in order}, "output_order": order,
            "ops": r.op_names(model_bytes)}


def patch_extra_ranges(model: bytes, extra: list[int]) -> bytes:
    """Re-scale the extra output tensors (and the convolution outputs they reshape) to EXTRA_RANGE."""
    from tensorflow.lite.tools import flatbuffer_utils as fu
    m = fu.read_model_from_bytearray(bytearray(model))
    sg = m.subgraphs[0]
    lo, hi = EXTRA_RANGE
    scale = (hi - lo) / 255.0
    zp = int(round(-128 - lo / scale))
    outs = {o.name.decode(): o.tensorIndex for o in m.signatureDefs[0].outputs}
    for c in extra:
        t = outs[f"as{c}"]
        producer = next(op for op in sg.operators if t in op.outputs)  # RESHAPE
        for idx in (t, producer.inputs[0]):
            q = sg.tensors[idx].quantization
            q.scale, q.zeroPoint = [scale], [zp]
    return bytes(fu.convert_object_to_bytearray(m))


def _tf_model(net, direct: list[int], extra: list[int]):
    import tensorflow as tf

    from ..export.tflite import TFMobileNetV3, dense_1x1

    fc2 = net.classifier[5]
    W, b = fc2.weight.detach().double().numpy(), fc2.bias.detach().double().numpy()

    class TFFeatures(TFMobileNetV3):
        def __init__(self):
            super().__init__(net, with_audioset_head=False)
            self.direct_wb = (tf.constant(np.asarray(W[direct].T[None, None], np.float32)),
                              tf.constant(np.asarray(b[direct], np.float32)))
            self.extra_wb = {c: (tf.constant(np.asarray(W[[c]].T[None, None], np.float32)),
                                 tf.constant(np.asarray(b[[c]], np.float32))) for c in extra}

        def __call__(self, mel):
            out = TFMobileNetV3.__call__(self, mel)
            pooled = tf.reshape(out["pooled"], [-1, 1, 1, out["pooled"].shape[-1]])
            h = self.hswish(dense_1x1(pooled, self.fc1))
            d = dense_1x1(h, self.direct_wb)
            res = {f"b{c}": out[f"b{c}"] for c in self.collect}
            res["direct"] = tf.reshape(d, [-1, d.shape[-1]])
            for c, wb in self.extra_wb.items():
                res[f"as{c}"] = tf.reshape(dense_1x1(h, wb), [-1, 1])
            return res
    return TFFeatures


def project_blocks(raw: bytes, metadata: dict, blocks: tuple[str, ...], name: str) -> tuple[bytes, dict]:
    """Expose a subset of pooled blocks while preserving all retained INT8 tensors and logits."""
    import copy
    import hashlib

    import flatbuffers
    from ai_edge_litert import schema_py_generated as schema

    original_blocks = metadata["block_order"]
    if tuple(b for b in original_blocks if b in blocks) != blocks:
        raise ValueError(f"block projection must be an ordered subset of {original_blocks}")
    model = schema.ModelT.InitFromObj(schema.Model.GetRootAsModel(raw, 0))
    graph, = model.subgraphs
    signature, = model.signatureDefs
    order = metadata["int8"]["output_order"]
    signature_outputs = {out.name.decode(): out.tensorIndex for out in signature.outputs}
    if [signature_outputs.get(key) for key in order] != list(graph.outputs):
        raise ValueError("feature metadata output order differs from the model signature")

    dropped = set(original_blocks) - set(blocks)
    kept_names = [key for key in order if key not in dropped]
    graph.outputs = [signature_outputs[key] for key in kept_names]
    signature.outputs = [out for out in signature.outputs if out.name.decode() not in dropped]

    # Trace dependencies from the exported outputs. Only the now-unused pooling taps disappear.
    needed = set(graph.outputs)
    live = []
    for op in reversed(graph.operators):
        if needed.intersection(op.outputs):
            live.append(op)
            needed.update(idx for idx in op.inputs if idx >= 0)
    graph.operators = live[::-1]

    builder = flatbuffers.Builder(1024)
    builder.Finish(model.Pack(builder), file_identifier=b"TFL3")
    projected = bytes(builder.Output())

    info = copy.deepcopy(metadata)
    info["name"] = name
    info["block_order"] = list(blocks)
    info["block_dims"] = [dim for key, dim in zip(original_blocks, metadata["block_dims"], strict=True)
                          if key in blocks]
    info["int8"]["output_order"] = kept_names
    info["int8"]["outputs"] = {key: metadata["int8"]["outputs"][key] for key in kept_names}
    info["int8_bytes"] = len(projected)
    for key in ("float32", "float32_bytes", "checks"):
        info.pop(key, None)
    info["derived_from"] = {"feature_model_sha256": hashlib.sha256(raw).hexdigest(),
                            "kind": "int8_block_projection", "removed_blocks": sorted(dropped)}
    return projected, info


def export(recipe, cochlscene_root: str, events_csv: str = "results/hazards/events.csv",
           fsd50k_root: str = "data/fsd50k") -> tuple[Path, Path]:
    """Converts and writes the int8 feature model and its metadata; returns their paths."""
    if recipe.block_projection is not None:
        from ..detector import DetectorSpec, bundle_path

        projection = recipe.block_projection
        bundle = bundle_path(projection.source_bundle)
        spec = DetectorSpec.load(bundle)
        raw = (bundle / spec.feature_model).read_bytes()
        metadata = json.loads((bundle / spec.feature_metadata).read_text())
        model, projected = project_blocks(raw, metadata, projection.blocks, recipe.name)
        recipe.feature_model.parent.mkdir(parents=True, exist_ok=True)
        recipe.feature_model.write_bytes(model)
        recipe.feature_metadata.write_text(json.dumps(projected, indent=2) + "\n")
        return recipe.feature_model, recipe.feature_metadata

    import torch

    from ..models import EfficientATExtractor
    from ..export.calibration import neutral_calibration_audio
    from ..export.tflite import TFLiteRunner, convert
    torch.set_num_threads(4)
    neutral, info = neutral_calibration_audio(400, recipe.window_seconds, cochlscene_root, fsd50k_root, events_csv)
    hazard = hazard_windows(200)
    fe = EfficientATExtractor.from_pretrained("mn02", device="cpu").frontend  # the front end is the same for every backbone
    wav = np.concatenate([neutral, hazard])
    with torch.inference_mode():
        cal = np.concatenate([fe(torch.from_numpy(wav[i:i + 64])).numpy() for i in range(0, len(wav), 64)])
    check = cal[np.random.default_rng(1).choice(len(cal), 96, replace=False)]
    net = EfficientATExtractor.from_pretrained(recipe.backbone, device="cpu").net.eval()
    direct, extra = list(recipe.direct_classes), list(recipe.extra_classes)
    model = _tf_model(net, direct, extra)
    i8 = patch_extra_ranges(convert(model(), 128, check.shape[-1], cal, mode="int8"), extra)
    iod = io_details(i8)
    with torch.inference_mode():
        logits, feats = net(torch.from_numpy(check).unsqueeze(1))
    q = [TFLiteRunner(i8, num_threads=4)(m) for m in check]
    blocks_ref = torch.cat(feats["block_features"], 1).numpy()
    blocks_q = np.stack([np.concatenate([o[f"b{c}"].ravel() for c in net.collect_component_ids]) for o in q])
    direct_q = np.stack([o["direct"].ravel() for o in q])
    meta = {"name": recipe.name, "backbone": recipe.backbone, "window_seconds": recipe.window_seconds,
            "direct_audioset_classes": direct, "block_order": [f"b{c}" for c in net.collect_component_ids],
            "block_dims": [int(d) for d in net.block_feature_dims], "extra_audioset_classes": extra,
            "extra_outputs": [f"as{c}" for c in extra], "extra_range": list(EXTRA_RANGE),
            "calibration": {"neutral": info, "hazard_windows": len(hazard), "hazard_source": CALIBRATION_HAZARD_PART},
            "int8": iod, "int8_bytes": len(i8),
            "checks": {"int8_block_rel_error": float(np.linalg.norm(blocks_q - blocks_ref) / np.linalg.norm(blocks_ref)),
                       "int8_direct_mean_abs_logit_error": float(np.abs(direct_q - logits.numpy()[:, direct]).mean()),
                       "extra_mean_abs_logit_error": {f"as{c}": float(np.abs(np.array([o[f"as{c}"].ravel()[0] for o in q])
                                                                             - logits.numpy()[:, c]).mean()) for c in extra}}}
    Path(recipe.feature_model).parent.mkdir(parents=True, exist_ok=True)
    Path(recipe.feature_model).write_bytes(i8)
    Path(recipe.feature_metadata).write_text(json.dumps(meta, indent=2) + "\n")
    return Path(recipe.feature_model), Path(recipe.feature_metadata)
