"""Run the frame_mn06 INT8 accuracy comparison with the 3.5 detector recipe."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import replace
from pathlib import Path
import sys
from time import monotonic
from types import SimpleNamespace

import numpy as np

from rsed.build import data, extract, freeze
from rsed.build.evaluate import LEVELS, collect
from rsed.build.recipe import BUBO_35, STRIX_35
from rsed.build.sites import BuildContext, SiteRun, held_out_events
from rsed.build.system import Scored, stream_hours
from rsed.detector import bundle_path, episode_starts
from rsed.detector.sources import ScoringContext
from rsed.reallife.evaluate import BOTH_HIGH, LAG_S, SWAP
from rsed.detector.features import FeatureLayout
from rsed.detector.head import LinearHead
from rsed.recordings import RecordingStore, SR, write_json
from rsed.runtime.tflm import FEATURE_MODELS, TFLiteRefFeatureModel, TFLMFeatureModel

ROOT = Path(__file__).resolve().parents[4]
OUT = Path("results/frame_mn06_accuracy")
STRONG_SHA = "c059c1137a5d004011811e727dc721bba8da8b5340c07c2f8b6b99beb287bbe4"
# The PretrainedSED 447-class alphabetical map, by exact display name, in the
# order of the corresponding Strix 527-class direct and extra outputs.
DIRECT = (16, 130, 20, 204, 187, 59, 147, 272, 9, 163, 330, 91, 339, 162, 154, 165, 164, 42, 26)
EXTRA = (119, 420, 410, 186)
EXTRA_NAMES = ("crying", "whimper", "wail_moan", "groan")
CANDIDATE = replace(
    STRIX_35, name="frame_mn06_study", title="frame_mn06 study", backbone="frame_mn06",
    features_key="frame_mn06", window_features=OUT / "features",
    feature_model=OUT / "frame_mn06_outputs.tflite", feature_metadata=OUT / "features.json",
    description="Pooled INT8 frame embeddings and selected pretrained strong logits, with the 3.5 recipe",
)


class FrameSegments:
    def __init__(self, path, layout):
        # The experiment maps the two raw output tensors into the vectors that
        # the build cache and its FeatureLayout consume.
        super().__init__(path, replace(layout, extra_outputs=()))
        model_dir = ROOT / "research/benchmark_results/esp32s3_latency/candidates"
        if str(model_dir) not in sys.path:
            sys.path.insert(0, str(model_dir))
        from frame_mn06_frontend import frame_mel

        self.frame_mel = frame_mel

    def segments(self, segs):
        with self._torch.inference_mode():
            mel = self.frame_mel(np.ascontiguousarray(segs, np.float32))
        main = np.empty((len(mel), self.layout.n_main), np.int8)
        extra = np.empty((len(mel), len(EXTRA)), np.int8)
        for i, q in enumerate(self.layout.quantise_input(mel)):
            direct, emb = self._invoke(q[None, ..., None])
            maximum = direct.reshape(50, 447).max(axis=0)
            mean = np.rint(emb.reshape(50, 576).mean(axis=0))
            main[i, :576] = mean
            main[i, 576:] = maximum[list(DIRECT)]
            extra[i] = maximum[list(EXTRA)]
        return main, extra


class FrameRef(FrameSegments, TFLiteRefFeatureModel):
    pass


class FrameMicro(FrameSegments, TFLMFeatureModel):
    pass


FEATURE_MODELS.update(frame_ref=FrameRef, frame_micro=FrameMicro)


def stage(source: Path):
    import flatbuffers
    from ai_edge_litert import schema_py_generated as schema

    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != STRONG_SHA:
        raise ValueError("expected the frame_mn06 strong INT8 model from the ESP32-S3 speed measurement")
    model = schema.ModelT.InitFromObj(schema.Model.GetRootAsModel(raw, 0))
    graph, = model.subgraphs
    strong, = graph.outputs
    op, = (op for op in graph.operators if strong in op.outputs)
    embedding = op.inputs[0]
    if (list(graph.tensors[strong].shape), list(graph.tensors[embedding].shape)) != (
            [1, 1, 50, 447], [1, 1, 50, 576]):
        raise ValueError("unexpected logits or embedding tensor shape")
    graph.outputs = [strong, embedding]
    builder = flatbuffers.Builder(1024)
    builder.Finish(model.Pack(builder), file_identifier=b"TFL3")
    OUT.mkdir(parents=True, exist_ok=True)
    CANDIDATE.feature_model.write_bytes(builder.Output())

    def q(idx, shape):
        quant = graph.tensors[idx].quantization
        return dict(shape=shape, scale=float(quant.scale[0]), zero_point=int(quant.zeroPoint[0]))

    meta = dict(block_order=["temporal_mean"], direct_audioset_classes=STRIX_35.direct_classes,
                extra_outputs=EXTRA_NAMES, int8=dict(input=q(graph.inputs[0], [1, 128, 200, 1]),
                output_order=["direct", "temporal_mean"], outputs={
                    "temporal_mean": q(embedding, [576]), "direct": q(strong, [len(DIRECT)]),
                    **{name: q(strong, [1]) for name in EXTRA_NAMES},
                }))
    write_json(CANDIDATE.feature_metadata, meta)


def extract_dataset(workers: int):
    wants = {**extract.dataset_parts(CANDIDATE), **{p: extract.AllWindows() for p in data.CRYING_PARTS}}
    for part, sel in wants.items():
        table = extract.table_of(part)
        keys = table.keys()
        have, _, _ = extract.cached(CANDIDATE, part, table, keys)
        need = np.flatnonzero(sel.mask(table))
        if np.array_equal(have, need):
            print(f"{part}: cached {len(have)} windows", flush=True)
            continue
        print(f"{part}: extracting {len(need)} windows", flush=True)
        out = extract.run(CANDIDATE, part, need, workers, table, "frame_ref")
        rng = np.random.default_rng(len(need))
        rows = np.unique(table.row[need])
        checked = rng.choice(rows, max(1, round(0.01 * len(rows))), replace=False)
        pos = np.flatnonzero(np.isin(table.row[need], checked))
        ref = extract.run(CANDIDATE, part, need[pos], min(workers, len(checked)), table, "frame_micro")
        for k in ("main", "extra"):
            np.testing.assert_array_equal(out[k][pos], ref[k], err_msg=f"{part} {k}")
        extract._save(CANDIDATE, extract.feature_file(CANDIDATE, part), table, keys,
                      need, out["main"], out["extra"])
        print(f"{part}: cached {len(need)} windows, {len(pos)} matched Micro, {out['seconds']:.0f} s", flush=True)


def real_one(slug):
    from rsed.audio import tile_starts

    store = RecordingStore.named()
    dest = OUT / "real" / f"{slug}.npz"
    sha = extract._model_sha(CANDIDATE)
    if dest.exists():
        with np.load(dest) as z:
            if str(z["model_sha256"]) == sha:
                return slug
    model, micro = REAL_MODELS
    pcm = store.pcm(slug)
    starts = tile_starts(len(pcm), 2 * SR, SR)
    main, extra = model.stream(pcm, starts, 2 * SR)
    rng = np.random.default_rng(len(starts))
    pick = np.sort(rng.choice(len(starts), max(1, int(np.ceil(.01 * len(starts)))), replace=False))
    ref = micro.stream(pcm, [starts[i] for i in pick], 2 * SR)
    np.testing.assert_array_equal(main[pick], ref[0])
    np.testing.assert_array_equal(extra[pick], ref[1])
    tmp = dest.with_suffix(".tmp.npz")
    np.savez(tmp, main=main, extra=extra, starts=np.asarray(starts) / SR, model_sha256=sha)
    tmp.replace(dest)
    return slug


def init_real():
    import torch

    torch.set_num_threads(1)
    layout = FeatureLayout.load(CANDIDATE.feature_metadata)
    global REAL_MODELS
    REAL_MODELS = FrameRef(CANDIDATE.feature_model, layout), FrameMicro(CANDIDATE.feature_model, layout)


def labelled_store(labels: Path) -> RecordingStore:
    return replace(RecordingStore.named(), labels=labels)


def extract_real(workers: int, labels: Path):
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp

    store = labelled_store(labels)
    slugs = [slug for slug in store.slugs() if store.labels_of(slug) is not None]
    (OUT / "real").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=init_real) as pool:
        for i, slug in enumerate(pool.map(real_one, slugs), 1):
            if i % 10 == 0 or i == len(slugs):
                print(f"Real recordings {i}/{len(slugs)}: {slug}", flush=True)


def dataset_scores(system, run, held_events):
    is_home = run.protocol.name == "home"
    groups = run.data.groups if is_home else held_events
    sites = run.cals if is_home else run.held_cals
    records = [collect(system, groups, site, relabel=True) for site in sites]
    keys = ("all", *system.keys)

    def count(rs, field, limit):
        selected = [r[field] for r in rs]
        return sum(delay <= limit for delay in selected)

    scores = {}
    for key in keys:
        selected = [[r for r in recs if key in ("all", r["hazard"])] for recs in records]
        scores[key] = {
            "events": len(selected[0]),
            "class_at_5s": [count(rs, "aware", 5) for rs in selected],
            "class_at_10s": [count(rs, "aware", 10) for rs in selected],
            "class_any_time": [count(rs, "aware", float("inf")) for rs in selected],
            "any_at_5s": [count(rs, "any", 5) for rs in selected],
        }
        assert all(len(rs) == scores[key]["events"] for rs in selected)
    scores["levels"] = {
        name: dict(events=sum(r["level"] in levels for r in records[0]),
                   class_any_time=[count([r for r in rs if r["level"] in levels], "aware", float("inf"))
                                   for rs in records])
        for name, levels in LEVELS.items()
    }

    background = run.protocol.background(run.data)
    by_class = {key: [] for key in system.keys}
    total = []
    for site in run.cals:
        fired = system.fired(background, site, relabel=False)
        total.append(int(episode_starts(fired.any(axis=1), background.row).sum()))
        for j, key in enumerate(system.keys):
            by_class[key].append(int(episode_starts(fired[:, j], background.row).sum()))
    return dict(recall=scores, false_alarms=dict(hours=stream_hours(background.hw), episodes=total, by_class=by_class))


def recording_scores(store, slugs, recipe, prepared):
    is_candidate = recipe == CANDIDATE
    bundle = None if is_candidate else bundle_path(recipe.name)
    layout = FeatureLayout.load(recipe.feature_metadata if is_candidate else bundle / "features.json")
    model_file = recipe.feature_model if is_candidate else bundle / "features_int8.tflite"
    sha = hashlib.sha256(model_file.read_bytes()).hexdigest()
    out = []
    for slug in slugs:
        path = OUT / "real" / f"{slug}.npz" if is_candidate else store.features_file(slug, recipe.name)
        sha_key = "model_sha256" if is_candidate else "feature_model_sha256"
        starts = np.array(store.window_starts(slug, 2.0, 1.0))
        with np.load(path) as z:
            assert str(z[sha_key]) == sha, path
            f = layout.dequantise(z["main"], z["extra"])
            if is_candidate:
                np.testing.assert_array_equal(starts, z["starts"])
        assert len(starts) == len(f), path
        ctx = ScoringContext(f, prepared.heads["final"])
        raw = {h.key: np.asarray(h.source.raw(ctx), np.float32) for h in recipe.hazards}
        out.append((starts, Scored(SimpleNamespace(row=f.row), raw)))
    return out


REAL_METRICS = ("class_at_5s", "strict_at_5s", "any_at_5s", "class_at_10s")


def real_scores(system, site, recordings, labels):
    keys = system.keys
    hit = []
    count = 0
    for (starts, q), events in zip(recordings, labels, strict=True):
        fired = system.fired(q, site)
        probs = np.column_stack([system.probs(q, site, k) for k in keys])
        count += int(episode_starts(fired.any(axis=1), q.row).sum())
        for key, start, end in events:
            overlaps = (starts < end + LAG_S) & (start < starts + 2)
            within_5 = overlaps & (starts + 2 - start <= 5)
            within_10 = overlaps & (starts + 2 - start <= 10)
            j = keys.index(key)
            own = fired[:, j]
            aware = own | (fired[:, keys.index(SWAP[key])] & (probs[:, j] >= BOTH_HIGH)) if key in SWAP else own
            hit.append([(aware & within_5).any(), (own & within_5).any(), fired[within_5].any(),
                        (aware & within_10).any()])
    return np.asarray(hit, bool), count


def paired_differences(hits, hazards, counts):
    # Resample the same labelled recordings for both models. A recording's
    # events stay together, including when a recording has zero labelled events.
    group = np.repeat(np.arange(len(counts)), counts)
    rng = np.random.default_rng(6)
    draws = rng.integers(0, len(counts), (3000, len(counts)))
    out = {}
    for name in ("bubo_3.5", CANDIDATE.name):
        delta = hits[name].astype(int) - hits[STRIX_35.name]
        by_class = {}
        for hazard in ("all", *STRIX_35.keys):
            use = np.ones(len(hazards), bool) if hazard == "all" else hazards == hazard
            if not use.any():
                continue
            totals = np.bincount(group[use], minlength=len(counts))[draws].sum(axis=1)
            values = np.bincount(group[use], weights=delta[use], minlength=len(counts))[draws].sum(axis=1)
            by_class[hazard] = dict(points=float(100 * delta[use].mean()),
                                    ci95=(100 * np.percentile(values[totals > 0] / totals[totals > 0],
                                                              [2.5, 97.5])).tolist(),
                                    gained=int((delta[use] > 0).sum()), lost=int((delta[use] < 0).sum()))
        out[name] = by_class
    return out


def prepare_reference(recipe):
    """Use the shipped final heads and matching held-out build artifacts."""
    bundle = bundle_path(recipe.name)
    directory = recipe.work_dir / "heads"
    cache = data.FeatureCache(recipe.features_key, FeatureLayout.load(bundle / "features.json"),
                              recipe.window_features)
    final, held = {}, {}
    for spec in recipe.heads:
        shipped = LinearHead.load(bundle / spec.file)
        cached = LinearHead.load(directory / f"{spec.name}_final.npz")
        assert shipped.keys == cached.keys
        for field in ("mean", "std", "weight", "bias"):
            np.testing.assert_array_equal(getattr(shipped, field), getattr(cached, field),
                                          err_msg=f"{recipe.name} {spec.name} {field}")
        final[spec.name] = shipped
        held[spec.name] = LinearHead.load(directory / f"{spec.name}_held.npz")
    context = BuildContext(freeze.system_of(recipe), cache, final, held)
    runs = [SiteRun(s, s.load(context)) for s in recipe.sites]
    return freeze.Prepared(cache, dict(final=final, held=held), json.loads((directory / "report.json").read_text()),
                           context, runs, held_out_events(context, recipe.held_out_parts))


def evaluate_recipe(recipe, store, slugs, labels, hazards):
    t0 = monotonic()
    print(f"Preparing {recipe.name}", flush=True)
    p = freeze.prepare(recipe) if recipe == CANDIDATE else prepare_reference(recipe)
    recordings = recording_scores(store, slugs, recipe, p)
    feature_model = recipe.feature_model if recipe == CANDIDATE else bundle_path(recipe.name) / "features_int8.tflite"
    model = dict(feature_model_sha256=hashlib.sha256(feature_model.read_bytes()).hexdigest(),
                 feature_values=p.cache.layout.width,
                 heads={k: v for k, v in p.head_report.items() if k != "inputs_key"}, budgets={})
    hits_by_site = {}
    for n in (1, 2):
        system, _ = freeze.calibrate(replace(recipe, budget_per_hour=(n + 0.5) / 24), p)
        budget = {}
        for run in p.runs:
            name = run.protocol.name
            draws = [real_scores(system, site, recordings, labels) for site in run.cals]
            hits, episodes = draws[run.protocol.device_index]
            hits_by_site[n, name] = hits[:, 0]
            results = {}
            for hazard in ("all", *system.keys):
                use = np.ones(len(hazards), bool) if hazard == "all" else hazards == hazard
                results[hazard] = {"events": int(use.sum()),
                                   **dict(zip(REAL_METRICS, map(int, hits[use].sum(axis=0)), strict=True))}
            dataset = dataset_scores(system, run, p.held_events)
            budget[name] = dict(dataset=dataset, real=dict(
                recall=results, alert_episodes=episodes,
                class_at_5s_draws=[int(draw[:, 0].sum()) for draw, _ in draws]))
            recall = dataset["recall"]["all"]
            total = results["all"]
            print(f"  {n}/day {name}: dataset {np.mean(recall['class_any_time']) / recall['events']:.3f}, "
                  f"background alerts {dataset['false_alarms']['episodes']}, "
                  f"real @5s {total['class_at_5s']}/{total['events']}", flush=True)
        model["budgets"][str(n)] = budget
    print(f"{recipe.name}: {monotonic() - t0:.0f} s", flush=True)
    return model, hits_by_site


def evaluate(labels_path, output):
    from rsed.memguard import start_memory_guard
    import torch

    torch.set_num_threads(2)
    start_memory_guard(8000)
    store = labelled_store(labels_path)
    slugs, labels = [], []
    digest = hashlib.sha256()
    for slug in store.slugs():
        label = store.labels_of(slug)
        if label is None:
            continue
        slugs.append(slug)
        events = [("explosion" if e["hazard"] == "fireworks" else e["hazard"], e["start"], e["end"])
                  for e in label["events"] if e["hazard"] != "other"]
        labels.append(events)
        digest.update(json.dumps([slug, events]).encode())
    print(f"{len(slugs)} paired recordings, {sum(map(len, labels))} events", flush=True)
    hazards = np.asarray([event[0] for events in labels for event in events])
    if not len(hazards):
        raise ValueError("no annotated hazard events in the requested recordings")
    report = dict(window_seconds=2, hop_seconds=1, real_recordings=len(slugs),
                  real_audio_minutes=sum(store.meta(s)["duration"] for s in slugs) / 60,
                  real_events=len(hazards), real_event_label_sha256=digest.hexdigest(),
                  budgets_per_day=[1, 2], frame_mn06_strong_model_sha256=STRONG_SHA, models={})
    all_hits = {}
    for recipe in (STRIX_35, BUBO_35, CANDIDATE):
        report["models"][recipe.name], hits = evaluate_recipe(recipe, store, slugs, labels, hazards)
        for key, value in hits.items():
            all_hits.setdefault(key, {})[recipe.name] = value
    report["paired_real_class_at_5s_differences_vs_strix"] = {
        str(n): {site: paired_differences(all_hits[n, site], hazards, [len(es) for es in labels])
                 for site in ("home", "hospital")}
        for n in (1, 2)
    }
    write_json(output, report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("stage", "dataset", "real", "evaluate"))
    p.add_argument("--strong-model", type=Path)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--output", type=Path, default=OUT / "results.json")
    p.add_argument("--labels", type=Path, default=ROOT / "research/real_life_labels")
    args = p.parse_args()
    start = monotonic()
    if args.phase == "stage":
        if args.strong_model is None:
            p.error("stage requires --strong-model")
        stage(args.strong_model)
    elif args.phase == "dataset":
        extract_dataset(args.workers)
    elif args.phase == "real":
        extract_real(args.workers, args.labels)
    else:
        evaluate(args.labels, args.output)
    print(f"{args.phase}: {monotonic() - start:.1f} s", flush=True)


if __name__ == "__main__":
    main()
