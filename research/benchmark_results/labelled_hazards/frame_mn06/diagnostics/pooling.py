"""Compare frozen frame_mn06 readouts with matched linear probes and labelled audio."""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import sys
from time import monotonic

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiment import (CANDIDATE, DIRECT, EXTRA, ROOT, FrameMicro, FrameRef, labelled_store)
from rsed.audio import tile_starts
from rsed.build import data, extract
from rsed.build.recipe import BUBO_35, STRIX_35, TYTO_35
from rsed.build.splits import HOSPITAL_SCENES, held_row
from rsed.detector import bundle_path
from rsed.detector.features import FeatureLayout
from rsed.hazards import canonical_key
from rsed.recordings import SR, write_json
from rsed.runtime.tflm import FEATURE_MODELS

OUT = Path("results/frame_mn06_diagnostics")
MODEL = OUT / "frame_mn06_taps.tflite"
META = OUT / "taps.json"
BASELINE = ROOT / "research/benchmark_results/labelled_hazards/frame_mn06/results.json"
TAPS = (("b5", 160, 24), ("b11", 203, 64), ("b13", 224, 96), ("b15", 246, 96))
KEYS = tuple(STRIX_35.keys)
READOUTS = ("last_mean", "last_max", "block_means")
WIDTH = 2 * 576 + sum(t[2] for t in TAPS) + len(DIRECT) + len(EXTRA)
BG_TRAIN, BG_VAL = data.TRAIN_STREAM, data.VAL_STREAM
LABELS = ROOT / "research/real_life_labels"
RECIPE = replace(CANDIDATE, feature_model=MODEL)


class PoolReadouts:
    def __init__(self, path, layout):
        super().__init__(path, replace(layout, output_order=(*layout.output_order, *(t[0] for t in TAPS))))

    def segments(self, segs):
        with self._torch.inference_mode():
            mel = self.frame_mel(np.ascontiguousarray(segs, np.float32))
        out = np.empty((len(mel), WIDTH), np.int8)
        for i, q in enumerate(self.layout.quantise_input(mel)):
            logits, emb, *blocks = self._invoke(q[None, ..., None])
            direct = logits.reshape(50, 447).max(axis=0)[list(DIRECT + EXTRA)]
            emb = emb.reshape(50, 576)
            pooled = [np.rint(b.mean(axis=(0, 1, 2))) for b in blocks]
            out[i] = np.concatenate([np.rint(emb.mean(axis=0)), emb.max(axis=0), *pooled, direct])
        return out, np.empty((len(out), 0), np.int8)


class PoolRef(PoolReadouts, FrameRef):
    pass


class PoolMicro(PoolReadouts, FrameMicro):
    pass


FEATURE_MODELS.update(pool_ref=PoolRef, pool_micro=PoolMicro)


def stage():
    import flatbuffers
    from ai_edge_litert import schema_py_generated as schema

    raw = CANDIDATE.feature_model.read_bytes()
    source_sha = json.loads(BASELINE.read_text())["models"][CANDIDATE.name]["feature_model_sha256"]
    assert hashlib.sha256(raw).hexdigest() == source_sha, "use the checked INT8 comparison export"
    model = schema.ModelT.InitFromObj(schema.Model.GetRootAsModel(raw, 0))
    g, = model.subgraphs
    direct, embedding = g.outputs
    for _, i, width in TAPS:
        assert g.tensors[i].shape[-1] == width
    g.outputs = [direct, embedding, *(t[1] for t in TAPS)]
    builder = flatbuffers.Builder(1024)
    builder.Finish(model.Pack(builder), file_identifier=b"TFL3")
    OUT.mkdir(parents=True, exist_ok=True)
    MODEL.write_bytes(builder.Output())
    scales, zeros = [], []
    for i, width in [(embedding, 1152), *((t[1], t[2]) for t in TAPS), (direct, len(DIRECT) + len(EXTRA))]:
        q = g.tensors[i].quantization
        scales.extend([float(q.scale[0])] * width)
        zeros.extend([int(q.zeroPoint[0])] * width)
    write_json(META, dict(scale=scales, zero_point=zeros))
    print("Taps model SHA-256", extract._model_sha(RECIPE), flush=True)


def partition(part, table):
    """Select the same rows for every readout, retaining complete streams."""
    rows = table.rows
    held = np.array([held_row(r) for r in rows])
    rng = np.random.default_rng(18)

    def pick(indices, count):
        return rng.choice(indices, min(len(indices), count), replace=False)

    if part == data.TRAIN_MIX:
        # Preserve all held-out positives and draw training rows by event class.
        hazard = np.array([r.hazard or "" for r in rows])
        train = np.concatenate([pick(np.flatnonzero((hazard == k) & ~held), 180) for k in np.unique(hazard)])
        test = np.flatnonzero(held & (hazard != ""))
        ids = np.r_[train, test]
    elif part in (BG_TRAIN, BG_VAL):
        bad = data.background_hazard_clips()
        ok = np.array([r.scene in HOSPITAL_SCENES and r.bg_key not in bad for r in rows])
        if part == BG_TRAIN:
            ok &= ~held
        ids = pick(np.flatnonzero(ok), 600)
    else:
        ids = np.arange(len(rows))
    return np.flatnonzero(np.isin(table.row, ids))


def assert_original(packed, source):
    tail = packed[:, -len(DIRECT) - len(EXTRA):]
    np.testing.assert_array_equal(np.hstack([packed[:, :576], tail[:, :len(DIRECT)]]), source[0])
    np.testing.assert_array_equal(tail[:, len(DIRECT):], source[1])


def extract_dataset(workers):
    for part in (data.TRAIN_MIX, "train", "baby_train", BG_TRAIN, BG_VAL):
        table = extract.table_of(part)
        need = partition(part, table)
        path = OUT / f"{part}.npz"
        sha = extract._model_sha(RECIPE)
        if path.exists():
            with np.load(path) as z:
                if str(z["model_sha256"]) == sha and np.array_equal(z["windows"], need):
                    continue
        print(f"{part} {len(need)} windows", flush=True)
        out = extract.run(RECIPE, part, need, workers, table, "pool_ref")
        with np.load(extract.feature_file(CANDIDATE, part)) as z:
            j = np.searchsorted(z["windows"], need)
            np.testing.assert_array_equal(z["windows"][j], need)
            assert_original(out["main"], (z[CANDIDATE.features_key][j], z["cry4"][j]))
        rng = np.random.default_rng(18)
        rows = np.unique(table.row[need])
        pick = rng.choice(rows, max(1, round(len(rows) * .01)), replace=False)
        use = np.isin(table.row[need], pick)
        exact = extract.run(RECIPE, part, need[use], min(workers, len(pick)), table, "pool_micro")
        np.testing.assert_array_equal(out["main"][use], exact["main"])
        tmp = path.with_suffix(".tmp.npz")
        np.savez(tmp, windows=need, x=out["main"], model_sha256=sha)
        tmp.replace(path)
        print(f"{part}: {len(need)} verified mean readouts, {int(use.sum())} full parity checks, "
              f"{out['seconds']:.0f} s", flush=True)


def init_real():
    import torch

    torch.set_num_threads(1)
    layout = FeatureLayout.load(CANDIDATE.feature_metadata)
    global RUNTIMES
    RUNTIMES = PoolRef(MODEL, layout), PoolMicro(MODEL, layout)


def extract_recording(slug):
    store = labelled_store(LABELS)
    pcm = store.pcm(slug)
    starts = tile_starts(len(pcm), 2 * SR, SR)
    x, _ = RUNTIMES[0].stream(pcm, starts, 2 * SR)
    source = CANDIDATE.window_features.parent / "real" / f"{slug}.npz"
    with np.load(source) as z:
        np.testing.assert_array_equal(z["starts"], np.asarray(starts) / SR)
        assert_original(x, (z["main"], z["extra"]))
    rng = np.random.default_rng(len(starts))
    pick = rng.choice(len(starts), max(1, (len(starts) + 99)//100), replace=False)
    exact, _ = RUNTIMES[1].stream(pcm, [starts[i] for i in pick], 2 * SR)
    np.testing.assert_array_equal(exact, x[pick])
    path = OUT / "real" / f"{slug}.npz"
    tmp = path.with_suffix(".tmp.npz")
    np.savez(tmp, x=x, starts=np.asarray(starts) / SR, model_sha256=extract._model_sha(RECIPE))
    tmp.replace(path)
    return len(starts)


def slugs_of(store):
    return [slug for slug in store.slugs() if store.labels_of(slug) is not None]


def extract_real(workers):
    slugs = slugs_of(labelled_store(LABELS))
    (OUT / "real").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=init_real) as pool:
        windows = sum(pool.map(extract_recording, slugs))
    print(f"{len(slugs)} recordings, {windows} verified mean readouts", flush=True)


def label_of(key):
    return "explosion" if key == "fireworks" else canonical_key(key)


def indices_of(readout):
    pools = {"last_mean": np.arange(576), "last_max": np.arange(576, 1152),
             "block_means": np.arange(1152, WIDTH - len(DIRECT) - len(EXTRA))}
    return np.r_[pools[readout], np.arange(WIDTH - len(DIRECT) - len(EXTRA), WIDTH)]


def measure(positive, negative):
    from sklearn.metrics import roc_auc_score

    scores = np.r_[positive, negative]
    assert np.isfinite(scores).all()
    y = np.arange(len(scores)) < len(positive)
    cutoff = np.sort(negative)[-(len(negative)//100 + 1)]
    return dict(events=len(positive), roc_auc=float(roc_auc_score(y, scores)),
                recall_at_1pct_bg_clips=float(np.mean(positive > cutoff)),
                observed_bg_clip_fraction=float(np.mean(negative > cutoff)))


def read_features(name, meta, z, reference=None, indices=None):
    if reference is not None:
        return reference.windows(name, indices)
    out = z["x"][:, indices].astype(np.float32)
    return (out - np.asarray(meta["zero_point"], np.float32)[indices]) * np.asarray(meta["scale"], np.float32)[indices]


def fit_readout(name, reference, slugs):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    meta = json.loads(META.read_text())
    columns = None if reference is not None else indices_of(name)
    train_x, train_y = [], []
    held_out = []
    for part in (data.TRAIN_MIX, "train", "baby_train", BG_TRAIN, BG_VAL):
        table = data._windows_of(part)
        with np.load(OUT / f"{part}.npz") as z:
            windows = z["windows"]
            x = read_features(part, meta, z, reference, windows if reference is not None else columns)
        rows, starts = table.row[windows], table.start_s[windows]
        labels = np.array([label_of(r.hazard) if r.hazard else "" for r in table.rows])
        val = np.array([held_row(r) for r in table.rows])[rows]
        has_event = labels[rows] != ""
        begin, end = table.onset[rows], table.offset[rows]
        overlap = np.minimum(starts + 2, end) - np.maximum(starts, begin)
        target = np.where(has_event & (overlap >= .2), labels[rows], "")
        permitted = ~has_event | (overlap >= .2) | (overlap <= 0)
        if part == BG_VAL:
            background = (x, rows)
            continue
        fit = ~val & permitted
        train_x.append(x[fit])
        train_y.append(target[fit])
        if part != BG_TRAIN:
            use = val & has_event & (starts < end + 2) & (starts + 2 > begin) & (starts + 2 - begin <= 5)
            held_out.append((x[use], rows[use], labels))

    train_x, train_y = np.concatenate(train_x), np.concatenate(train_y)
    probes = []
    for hazard in KEYS:
        probe = make_pipeline(StandardScaler(), LogisticRegression(
            C=.03, max_iter=400, class_weight="balanced"))
        probe.fit(train_x, train_y == hazard)
        probes.append(probe)
    print(f"{name}: {len(train_x)} training windows", flush=True)

    def predict(x):
        return np.column_stack([p.decision_function(x) for p in probes])

    dataset_events = {k: [] for k in KEYS}
    for x, rows, labels in held_out:
        peak = np.full((len(labels), len(KEYS)), -np.inf)
        np.maximum.at(peak, rows, predict(x))
        for j, h in enumerate(KEYS):
            dataset_events[h].extend(peak[(labels == h) & np.isfinite(peak[:, j]), j])
    x, rows = background
    _, ids = np.unique(rows, return_inverse=True)
    negative = np.full((ids.max() + 1, len(KEYS)), -np.inf)
    np.maximum.at(negative, ids, predict(x))

    store = labelled_store(LABELS)
    real_events = {k: [] for k in KEYS}
    model_sha = (extract._model_sha(RECIPE) if reference is None else
                 hashlib.sha256((bundle_path(name) / "features_int8.tflite").read_bytes()).hexdigest())
    for slug in slugs:
        events = store.labels_of(slug)["events"]
        if reference is None:
            with np.load(OUT / "real" / f"{slug}.npz") as z:
                assert str(z["model_sha256"]) == model_sha, slug
                x = read_features(slug, meta, z, indices=columns)
                starts = z["starts"]
        else:
            with np.load(store.features_file(slug, name)) as z:
                assert str(z["feature_model_sha256"]) == model_sha, (name, slug)
                x = reference.layout.dequantise(z["main"], z["extra"]).x
            starts = np.asarray(store.window_starts(slug, 2, 1))
        assert len(x) == len(starts)
        pred = predict(x)
        for e in events:
            if e["hazard"] == "other":
                continue
            key = label_of(e["hazard"])
            use = (starts < e["end"] + 2) & (starts + 2 > e["start"]) & (starts + 2 - e["start"] <= 5)
            if use.any():
                real_events[key].append(pred[use, KEYS.index(key)].max())

    report = {"training_windows": len(train_x), "background_clips": len(negative)}
    for label, events in (("held_mixtures", dataset_events), ("real", real_events)):
        report[label] = {k: measure(np.array(events[k]), negative[:, j]) for j, k in enumerate(KEYS)}
        report[label]["macro_auc"] = float(np.mean([r["roc_auc"] for r in report[label].values()]))
        report[label]["macro_recall_at_1pct_bg_clips"] = float(np.mean(
            [report[label][k]["recall_at_1pct_bg_clips"] for k in KEYS]))
        print(name, label, report[label]["macro_auc"], report[label]["macro_recall_at_1pct_bg_clips"], flush=True)
    return report


def evaluate():
    from rsed.memguard import start_memory_guard

    start_memory_guard(3500)
    store = labelled_store(LABELS)
    slugs = slugs_of(store)
    runs = {name: fit_readout(name, None, slugs) for name in READOUTS}
    for recipe in (TYTO_35, STRIX_35, BUBO_35):
        layout = FeatureLayout.load(bundle_path(recipe.name) / "features.json")
        cache = data.FeatureCache(recipe.features_key, layout, recipe.window_features)
        runs[recipe.name] = fit_readout(recipe.name, cache, slugs)
    write_json(OUT / "pooling.json", runs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("extract", "evaluate"))
    p.add_argument("--workers", type=int, default=12)
    args = p.parse_args()
    start = monotonic()
    if args.phase == "extract":
        stage()
        extract_dataset(args.workers)
        extract_real(args.workers)
    else:
        evaluate()
    print(f"{args.phase}: {monotonic() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
