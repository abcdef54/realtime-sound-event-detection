"""Expose the other 504 AudioSet logits on the released Strix 3.5 INT8 graph."""
from __future__ import annotations

import argparse
import copy
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from rsed.build import data, extract
from rsed.build.recipe import STRIX_35
from rsed.build.selection import AllWindows
from rsed.detector import Detector, bundle_path

OUT = Path("results/strix_full_audioset")
ADDITIONAL = "audioset_additional"
COCHL_TEST_MIX = "cochl_full_test_mix_w2_h1_hospital"
COCHL_TEST_STREAM = "cochl_full_test_stream_w2_h1_hospital"


def recipe():
    return replace(STRIX_35, feature_model=OUT / "features.tflite", feature_metadata=OUT / "features.json",
                   window_features=OUT / "cache")


def export(model_path=None, metadata_path=None, classes=None):
    from tensorflow.lite.python import schema_py_generated as schema
    from tensorflow.lite.tools import flatbuffer_utils as flat
    from rsed.models import EfficientATExtractor

    detector = Detector.load(bundle_path(STRIX_35.name))
    m = flat.read_model(str(detector.bundle / detector.spec.feature_model))
    meta = json.loads((detector.bundle / detector.spec.feature_metadata).read_text())
    old = set(meta["direct_audioset_classes"] + meta["extra_audioset_classes"])
    unused = set(range(527)) - old
    classes = sorted(unused) if classes is None else list(classes)
    if not classes or not set(classes) <= unused or len(classes) != len(set(classes)):
        raise ValueError("additional logits must be a nonempty, unique subset of unused AudioSet classes")
    g = m.subgraphs[0]
    direct_output = next(x.tensorIndex for x in m.signatureDefs[0].outputs if x.name == b"direct")
    reshape = next(op for op in g.operators if direct_output in op.outputs)
    conv = next(op for op in g.operators if reshape.inputs[0] in op.outputs)
    assert m.operatorCodes[conv.opcodeIndex].builtinCode == schema.BuiltinOperator.CONV_2D
    hidden, old_weight, old_bias = [int(x) for x in conv.inputs]

    classifier = EfficientATExtractor.from_pretrained("mn04", device="cpu").net.classifier[5]
    w = classifier.weight.detach().numpy()[classes]
    b = classifier.bias.detach().numpy()[classes]
    weight_scale = np.max(np.abs(w), axis=1) / 127
    bias_scale = weight_scale * g.tensors[hidden].quantization.scale[0]
    qw = np.rint(w / weight_scale[:, None]).clip(-127, 127).astype(np.int8).reshape(len(w), 1, 1, -1)
    qb = np.rint(b / bias_scale).astype("<i4")

    def tensor(source, name, shape, scale, zero, values=None):
        t = copy.deepcopy(g.tensors[source])
        t.name = name.encode()
        t.shape = np.array(shape, dtype=np.int32)
        t.shapeSignature = None
        t.quantization.scale = np.asarray(scale, np.float32)
        t.quantization.zeroPoint = np.asarray(zero, np.int64)
        if values is not None:
            buf = schema.BufferT()
            buf.data = np.frombuffer(values.tobytes(), dtype=np.uint8)
            t.buffer = len(m.buffers)
            m.buffers.append(buf)
        else:
            t.buffer = 0
        idx = len(g.tensors)
        g.tensors.append(t)
        return idx

    weight = tensor(old_weight, "full_audioset_weight", qw.shape, weight_scale, np.zeros(len(w)), qw)
    bias = tensor(old_bias, "full_audioset_bias", qb.shape, bias_scale, np.zeros(len(w)), qb)
    # One output quantization for the additional classes. It spans roughly [-24, 8] logits.
    scale, zero = np.float32(0.125), 64
    output = tensor(int(conv.outputs[0]), ADDITIONAL, [1, 1, 1, len(w)], [scale], [zero])
    node = copy.deepcopy(conv)
    node.inputs = np.array([hidden, weight, bias], dtype=np.int32)
    node.outputs = np.array([output], dtype=np.int32)
    g.operators.append(node)
    g.outputs = np.append(g.outputs, np.int32(output))
    signature = schema.TensorMapT()
    signature.name, signature.tensorIndex = ADDITIONAL.encode(), output
    m.signatureDefs[0].outputs.append(signature)
    meta["int8"]["output_order"].append(ADDITIONAL)
    meta["extra_outputs"].append(ADDITIONAL)
    meta["additional_audioset_classes"] = classes
    meta["int8"]["outputs"][ADDITIONAL] = dict(scale=float(scale), zero_point=zero, dtype="int8",
                                              shape=[1, 1, 1, len(w)])
    model_path = Path(model_path or recipe().feature_model)
    metadata_path = Path(metadata_path or recipe().feature_metadata)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    flat.write_model(m, str(model_path))
    meta["int8_bytes"] = model_path.stat().st_size
    metadata_path.write_text(json.dumps(meta, indent=2) + "\n")


def run(parts, workers):
    r = recipe()
    wants = extract.dataset_parts(r)
    for part in parts or [*wants, *data.CRYING_PARTS, COCHL_TEST_MIX, COCHL_TEST_STREAM]:
        extract.extract_part(r, part, wants.get(part, AllWindows()), workers)


def parity():
    """Build the paired 23-column cache and audit it against the historical cache."""
    stock = STRIX_35.window_features
    cache = recipe().window_features
    paired = OUT / "cache_23"
    paired.mkdir(parents=True, exist_ok=True)
    counts = {}
    for p in sorted(cache.glob("feat_*.npz")):
        with np.load(p) as wide:
            arrays = {k: wide[k] for k in wide.files}
            arrays["cry4"] = arrays["cry4"][:, :4].copy()
            target = paired / p.name
            tmp = target.with_suffix(".tmp.npz")
            np.savez(tmp, **arrays)
            tmp.replace(target)
        old = stock / p.name
        if old.exists():
            with np.load(old) as a:
                assert str(a["manifest_sha256"]) == str(arrays["manifest_sha256"]), p.name
                common, ia, ib = np.intersect1d(a["windows"], arrays["windows"], return_indices=True)
                if "window_keys" in a.files:
                    np.testing.assert_array_equal(a["window_keys"][ia], arrays["window_keys"][ib], err_msg=p.name)
                diff = ((a["strix"][ia] != arrays["strix"][ib]).any(1)
                        | (a["cry4"][ia] != arrays["cry4"][ib]).any(1))
                counts[p.stem.removeprefix("feat_")] = dict(shared=len(common), different=int(diff.sum()))
                print(f"{p.stem}: {len(common)} shared, {diff.sum()} differ from the old cache", flush=True)
    (OUT / "parity.json").write_text(json.dumps(counts, indent=2) + "\n")



def real(workers):
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    from rsed.recordings import RecordingStore

    store = RecordingStore.named()
    slugs = [s for s in store.slugs() if store.features_file(s, STRIX_35.name).exists()]
    assert len(slugs) == 98
    directory = OUT / "real"
    directory.mkdir(exist_ok=True, parents=True)
    differences = {}
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=init_real) as pool:
        for slug, main, extra, n_changed in pool.map(one_recording, slugs):
            if n_changed:
                differences[slug] = n_changed
            path = directory / f"{slug}.npz"
            tmp = path.with_suffix(".tmp.npz")
            np.savez(tmp, main=main, extra=extra)
            tmp.replace(path)
    (OUT / "real_cache_differences.json").write_text(json.dumps(differences, indent=2) + "\n")
    print(f"Stock graph output parity on {len(slugs)} recordings; old cache differs on "
          f"{sum(differences.values())} windows across {len(differences)} recordings", flush=True)


def init_real():
    import torch
    from rsed.detector.features import FeatureLayout
    from rsed.runtime.tflm import TFLiteRefFeatureModel

    torch.set_num_threads(1)
    global model, stock
    detector = Detector.load(bundle_path(STRIX_35.name))
    stock = TFLiteRefFeatureModel(detector.bundle / detector.spec.feature_model, detector.layout)
    model = TFLiteRefFeatureModel(recipe().feature_model, FeatureLayout.load(recipe().feature_metadata))


def one_recording(slug):
    from rsed.audio import tile_starts
    from rsed.recordings import RecordingStore

    store = RecordingStore.named()
    pcm = store.pcm(slug)
    if len(pcm) < 64000:
        pcm = np.pad(pcm, (0, 64000 - len(pcm)))
    starts = tile_starts(len(pcm), 64000, 32000)
    main, extra = model.stream(pcm, starts, 64000)
    with np.load(store.features_file(slug, STRIX_35.name)) as old:
        changed = np.flatnonzero((main != old["main"]).any(1) | (extra[:, :4] != old["extra"]).any(1))
    # Both replays read fresh features. Check the original graph on every frame
    # whose new features differ from the previously archived extraction.
    if len(changed):
        a, b = stock.stream(pcm, [starts[i] for i in changed], 64000)
        np.testing.assert_array_equal(main[changed], a, err_msg=slug)
        np.testing.assert_array_equal(extra[changed, :4], b, err_msg=slug)
    return slug, main, extra, len(changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("export", "datasets", "real", "parity"))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--parts", nargs="+")
    args = parser.parse_args()
    if args.phase == "export":
        export()
    elif args.phase == "datasets":
        run(args.parts, args.workers)
    elif args.phase == "real":
        real(args.workers)
    else:
        parity()
