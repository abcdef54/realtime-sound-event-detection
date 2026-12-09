"""Exhaustive sweep over the four existing INT8 feature blocks of Tyto or Bubo."""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import hashlib
from itertools import combinations
import json
import multiprocessing as mp
from pathlib import Path
from time import monotonic

import numpy as np

from rsed.build import data, freeze, heads
from rsed.build.evaluate import collect
from rsed.build.recipe import BUBO_35, TYTO_35
from rsed.build.sites import BuildContext, SiteRun, held_out_events
from rsed.build.system import stream_hours
from rsed.detector import Detector, bundle_path
from rsed.detector.features import FeatureLayout, Features
from rsed.detector.head import LinearHead
from rsed.detector.spec import sha256
from rsed.memguard import start_memory_guard
from rsed.reallife.evaluate import detection_delays, labelled_events
from rsed.recordings import RecordingStore, write_json

ROOT = Path(__file__).resolve().parents[4]
RECIPES = {recipe.name: recipe for recipe in (TYTO_35, BUBO_35)}
BUDGETS = (1, 2)
SITES = ("home", "hospital")
FULL = "b5+b11+b13+b15"


def block_columns(metadata, names):
    layout = FeatureLayout.from_metadata(metadata)
    cols = []
    start = n_blocks = 0
    for name in layout.block_order:
        length = int(np.prod(metadata["int8"]["outputs"][name]["shape"]))
        if name in names:
            cols.extend(range(start, start + length))
            n_blocks += length
        start += length
    assert start == layout.n_blocks
    indices = np.asarray([*cols, *range(start, layout.width)])
    sliced = replace(layout, block_order=names, n_blocks=n_blocks, scale=layout.scale[indices],
                     zero_point=layout.zero_point[indices])
    return layout, sliced, indices


class BlockCache(data.FeatureCache):
    """A view of the released feature cache with the selected columns."""

    def __init__(self, recipe, metadata, names):
        full, sliced, self.columns = block_columns(metadata, names)
        self.full = data.FeatureCache(recipe.features_key, full, recipe.window_features)
        super().__init__(recipe.features_key, sliced, recipe.window_features)

    def select(self, features):
        return Features(self.layout, np.ascontiguousarray(features.x[:, self.columns]), features.row)

    def windows(self, part, windows=None):
        return np.ascontiguousarray(self.full.windows(part, windows)[:, self.columns])

    def part(self, part):
        p = self.full.part(part)
        return data.Part(p.hw, self.select(p.features))


def prepare(recipe, cache, shipped_detector):
    if shipped_detector is not None:
        directory = recipe.work_dir / "heads"
        final, held = shipped_detector.heads, {}
        for spec in recipe.heads:
            cached = LinearHead.load(directory / f"{spec.name}_final.npz")
            for key in ("mean", "std", "weight", "bias"):
                np.testing.assert_array_equal(getattr(final[spec.name], key), getattr(cached, key))
            held[spec.name] = LinearHead.load(directory / f"{spec.name}_held.npz")
        fitted = {"final": final, "held": held}
        head_report = json.loads((directory / "report.json").read_text())
    else:
        fitted, head_report = heads.train(recipe, cache)
    system = freeze.system_of(recipe)
    ctx = BuildContext(system, cache, fitted["final"], fitted["held"])
    runs = [SiteRun(protocol, protocol.load(ctx)) for protocol in recipe.sites]
    return freeze.Prepared(cache, fitted, head_report, ctx, runs, held_out_events(ctx, recipe.held_out_parts))


def dataset_scores(system, run, held_events):
    home = run.protocol.name == "home"
    groups = run.data.groups if home else held_events
    draws = run.cals if home else run.held_cals
    records = [collect(system, groups, site, relabel=True) for site in draws]
    out = {}
    for key in ("all", *system.keys):
        subset = [[r for r in recs if key in ("all", r["hazard"])] for recs in records]
        out[key] = {
            "events": len(subset[0]),
            "class_hits_5s": [sum(r["aware"] <= 5.0 for r in recs) for recs in subset],
            "class_hits_any_time": [sum(np.isfinite(r["aware"]).item() for r in recs) for recs in subset],
            "any_hits_5s": [sum(r["any"] <= 5.0 for r in recs) for recs in subset],
        }
    background = run.protocol.background(run.data)
    return dict(recall=out, background_hours=stream_hours(background.hw),
                false_alarms=[system.false_alarms(background, site) for site in run.cals])


def real_data(store, cache, recipe, spec):
    feature_sha = spec.files_sha256[spec.feature_model]
    recordings = []
    for slug in store.slugs():
        labels = store.labels_of(slug)
        if labels is None:
            continue
        with np.load(store.features_file(slug, recipe.name)) as z:
            assert str(z["feature_model_sha256"]) == feature_sha, slug
            f = cache.select(cache.full.layout.dequantise(z["main"], z["extra"]))
        starts = store.window_starts(slug, spec.window_seconds, spec.hop_seconds)
        assert len(starts) == len(f), slug
        events = labelled_events(labels, {"label_map": spec.label_map()})
        recordings.append((starts, f, events))
    return recordings


def real_scores(det, site, recordings):
    observations = []
    episode_count = 0
    for starts, features, events in recordings:
        d = det.run(features, site)
        episode_count += int(d.onset.sum())
        doc = {"hazards": d.keys, "window_seconds": det.spec.window_seconds, "window_starts": starts,
               "decisions": {site.name: {"fired": d.fired.tolist()}},
               "scores_by_set": {site.name: d.scores.tolist()}}
        for event in events:
            key = event["hazard"]
            start, end = event["start"], event["end"]
            delay = detection_delays(doc, site.name, key, start, end)
            column = d.keys.index(key)
            strict = any(d.fired[i, column] for i, st in enumerate(starts)
                         if st < end + 2.0 and start < st + det.spec.window_seconds
                         and st + det.spec.window_seconds - start <= 5.0)
            observations.append((key, delay["aware"] is not None and delay["aware"] <= 5.0, strict,
                                 delay["any"] is not None and delay["any"] <= 5.0))
    counts = {}
    for key in ("all", *det.keys):
        subset = [row for row in observations if key in ("all", row[0])]
        counts[key] = dict(events=len(subset), class_hits_5s=sum(r[1] for r in subset),
                           strict_hits_5s=sum(r[2] for r in subset), any_hits_5s=sum(r[3] for r in subset))
    return counts, episode_count, [int(r[1]) for r in observations]


def run_arm(args):
    import torch

    name, recipe_name, out, fingerprint = args
    path = out / "arms" / f"{name.replace('+', '_')}.json"
    if path.exists():
        cached = json.loads(path.read_text())
        if cached.get("fingerprint") == fingerprint:
            return name, cached
    torch.set_num_threads(1)
    start = monotonic()
    base_recipe = RECIPES[recipe_name]
    bundle = bundle_path(base_recipe.name)
    detector = Detector.load(bundle)
    spec = detector.spec
    shipped = name == "shipped"
    blocks = tuple(FULL.split("+")) if shipped else (() if name == "logits" else tuple(name.split("+")))
    metadata = json.loads((bundle / "features.json").read_text())
    cache = BlockCache(base_recipe, metadata, blocks)
    print(f"{name}: fitting or loading heads ({cache.layout.width} inputs)", flush=True)
    prepared = prepare(base_recipe, cache, detector if shipped else None)
    store = replace(RecordingStore.named(), labels=ROOT / "research/real_life_labels")
    recordings = real_data(store, cache, base_recipe, spec)
    result = dict(fingerprint=fingerprint, blocks=list(blocks), feature_values=cache.layout.width,
                  recordings=len(recordings), event_counts_by_recording=[len(r[2]) for r in recordings],
                  heads={k: v for k, v in prepared.head_report.items() if k != "inputs_key"}, budgets={})
    for budget in BUDGETS:
        recipe = replace(base_recipe, budget_per_hour=(budget + 0.5) / 24)
        system, _ = freeze.calibrate(recipe, prepared)
        # The release check keeps the actual shipped default thresholds and rules.
        use_shipped = shipped and budget == 1
        decision_spec = spec if use_shipped else replace(
            spec, sites={r.protocol.name: r.device for r in prepared.runs},
            relabelling=system.relabelling, budget_per_hour=recipe.budget_per_hour)
        det = Detector(decision_spec, cache.layout, prepared.heads["final"])
        by_site = {}
        for run in prepared.runs:
            site = run.protocol.name
            recall, episodes, event_hits = real_scores(det, det.site(site), recordings)
            dataset = dataset_scores(system, run, prepared.held_events)
            by_site[site] = dict(dataset=dataset, real=dict(recall=recall, alert_episodes=episodes,
                                                            class_hits_by_event=event_hits))
            h = dataset["recall"]["all"]
            ds_pct = 100 * np.mean(h["class_hits_5s"]) / h["events"]
            real = recall["all"]
            print(f"{name} {budget}/day {site}: mixtures {ds_pct:.2f}%, "
                  f"background {np.median(dataset['false_alarms']):g}, "
                  f"real {real['class_hits_5s']}/{real['events']}", flush=True)
        result["budgets"][str(budget)] = by_site
    write_json(path, result)
    print(f"{name}: {monotonic() - start:.0f} s", flush=True)
    return name, result


def measures(arm):
    cells = [arm["budgets"][str(n)][site]["dataset"] for n in BUDGETS for site in SITES]
    recall = np.array([np.mean(c["recall"]["all"]["class_hits_5s"]) / c["recall"]["all"]["events"] for c in cells])
    alarms = np.array([np.median(c["false_alarms"]) for c in cells])
    return recall, alarms


def select_arms(arms):
    """Use only dataset metrics to pick overall, home and hospital readouts."""
    _, baseline = measures(arms[FULL])
    picks = {}
    rankings = {}
    for label, cols in (("overall", slice(None)), ("home", slice(0, None, 2)), ("hospital", slice(1, None, 2))):
        candidates = []
        for name, arm in arms.items():
            if name == "shipped":
                continue
            recall, alarms = measures(arm)
            r, a = recall[cols], alarms[cols]
            admissible = bool(np.all(a <= baseline[cols]))
            candidates.append((name, admissible, float(r.mean()), float(a.sum()), arm["feature_values"]))
        candidates.sort(key=lambda entry: (-entry[1], -entry[2], entry[3], entry[4], entry[0]))
        picks[label] = candidates[0][0]
        rankings[label] = [dict(arm=n, admissible=ok, mean_recall_5s=r, alarm_sum=a, feature_values=d)
                           for n, ok, r, a, d in candidates]
    return picks, rankings


def paired_intervals(arms, picks):
    base = arms[FULL]
    counts = base["event_counts_by_recording"]
    group = np.repeat(np.arange(len(counts)), counts)
    rng = np.random.default_rng(25)
    draws = rng.integers(0, len(counts), (3000, len(counts)))
    weights = np.asarray(counts)[draws].sum(axis=1)
    out = {}
    for name in sorted(set(picks.values())):
        assert arms[name]["event_counts_by_recording"] == counts
        details = {}
        for n in BUDGETS:
            details[str(n)] = {}
            for site in SITES:
                p = str(n)
                x = np.asarray(arms[name]["budgets"][p][site]["real"]["class_hits_by_event"])
                y = np.asarray(base["budgets"][p][site]["real"]["class_hits_by_event"])
                delta = x - y
                values = np.bincount(group, weights=delta, minlength=len(counts))[draws].sum(axis=1)
                ci = np.percentile(100 * values[weights > 0] / weights[weights > 0], [2.5, 97.5])
                details[p][site] = dict(points=float(100 * delta.mean()), ci95=ci.tolist(),
                                        gained=int((delta > 0).sum()), lost=int((delta < 0).sum()))
        out[name] = details
    return out


def main():
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=RECIPES, default=TYTO_35.name)
    parser.add_argument("--workers", type=int)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--arm", help="run just one readout or the shipped replay for a spot check")
    args = parser.parse_args()
    recipe = RECIPES[args.model]
    bundle = bundle_path(recipe.name)
    out = args.out if args.out is not None else Path("results") / f"{recipe.backbone}_block_sweep"
    workers = args.workers if args.workers is not None else (2 if recipe == BUBO_35 else 5)
    if workers < 1:
        parser.error("--workers must be positive")
    layout = FeatureLayout.load(bundle / "features.json")
    names = layout.block_order
    assert "+".join(names) == FULL, names
    arms = ["shipped", FULL, "logits", *("+".join(v) for n in (1, 2, 3) for v in combinations(names, n))]
    if args.arm and args.arm not in arms:
        parser.error(f"unknown arm {args.arm}")
    fingerprint = hashlib.sha256(Path(__file__).read_bytes() + (bundle / "spec.json").read_bytes())
    store = replace(RecordingStore.named(), labels=ROOT / "research/real_life_labels")
    for slug in store.slugs():
        path = store.labels / f"{slug}.json"
        if path.exists():
            fingerprint.update(path.read_bytes())
    for part in (data.TRAIN_MIX, data.TRAIN_STREAM, data.VAL_STREAM, *data.CRYING_PARTS, *data.SINS_PARTS.values()):
        path = recipe.window_features / f"feat_{part}.npz"
        st = path.stat()
        fingerprint.update(f"{part}:{st.st_size}:{st.st_mtime_ns}".encode())
    (out / "arms").mkdir(parents=True, exist_ok=True)
    if args.arm:
        run_arm((args.arm, recipe.name, out, fingerprint.hexdigest()))
        return
    # Each model is independent. One-thread math leaves headroom for the machine and prevents BLAS oversubscription.
    for var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[var] = "1"
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    jobs = [(name, recipe.name, out, fingerprint.hexdigest()) for name in arms]
    results = {}
    memory_limit_mb = 3800 if recipe == BUBO_35 else 2200
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"),
                             initializer=start_memory_guard, initargs=(memory_limit_mb,)) as pool:
        for name, result in pool.map(run_arm, jobs):
            results[name] = result
    picks, rankings = select_arms(results)
    ci = paired_intervals(results, picks)
    for arm in results.values():
        arm.pop("fingerprint")
        for by_site in arm["budgets"].values():
            for site in by_site.values():
                site["real"].pop("class_hits_by_event")
    write_json(out / "results.json", dict(window_seconds=recipe.window_seconds, hop_seconds=recipe.hop_seconds,
               model_sha256=sha256(bundle / "features_int8.tflite"), selected=picks, rankings=rankings,
               paired_real_vs_full=ci, arms=results))
    print("Dataset selections", picks, flush=True)


if __name__ == "__main__":
    main()
