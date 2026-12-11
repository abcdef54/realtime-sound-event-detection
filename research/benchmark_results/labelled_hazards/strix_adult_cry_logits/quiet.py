"""Evaluate adult-cry head candidates using only the quiet profile."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import hashlib
import json
import multiprocessing
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

import study
from extract_features import export, recipe
from rsed.build import data, extract
from rsed.build.sites import HOME
from rsed.datasets.sins import SPLIT_DAYS
from rsed.detector.calibration import calibrate
from rsed.hazards.events import select_events
from rsed.hazards.mixtures import HazardWindows, MixRow, build_mixtures, build_streams, sins_backgrounds
from rsed.hazards import by_key
from rsed.recordings import RecordingStore

WORK = study.WORK / "quiet"
MODEL = WORK / "features.tflite"
METADATA = WORK / "features.json"
KEY = study.KEY
STOCK = study.STOCK
CANDIDATE = "speech_laughter_hiccup_screaming"
CALIBRATION_CAPS = {"calibration_13_2": (13, 2), "calibration_12_1": (12, 1)}
TEST_CAP = (6, 1)
MINUTES_PER_DAY = 120


def release():
    return study.Detector.load(study.bundle_path("strix_3.6"))


def quiet_rows():
    """Held-out Dev event clips against SINS tune days beyond calibration."""
    clips = [e for e in select_events(hazards=(by_key()[KEY],))[0] if e.split == "tune" and study.bench.held(e.clip_id)]
    first_day = {r.bg_key for r in data.manifest(HOME.calibration_part).rows}
    bg = [b for b in sins_backgrounds("data/sins", "tune", 6)
          if b.key not in first_day and b.key.split("/")[1][:8] != SPLIT_DAYS["tune"][0]]
    return [r for seed in range(3)
            for r in build_mixtures([replace(e, split="test") for e in clips], bg, "test", f"quiet-dev-{seed}")
            if r.hazard]


def extra_test_rows():
    """A fixed sample of additional minutes, disjoint from both previous SINS tests."""
    used = {r.bg_key for name in (HOME.background_part, HOME.mixture_part) for r in data.manifest(name).rows}
    used.update(r["bg_key"] for r in json.loads((data.CRYING / "sins_test_rows.json").read_text()))
    days = defaultdict(list)
    for b in sins_backgrounds("data/sins", "test", 1):
        if b.key not in used:
            days[b.key.split("/")[1][:8]].append(b)
    assert set(days) == set(SPLIT_DAYS["test"])
    selected = []
    for day in SPLIT_DAYS["test"]:
        bg = days[day]
        assert len(bg) >= MINUTES_PER_DAY
        selected.extend(bg[i] for i in np.linspace(0, len(bg) - 1, MINUTES_PER_DAY, dtype=int))
    assert len({b.key for b in selected}) == len(selected) and not used.intersection(b.key for b in selected)
    return build_streams(selected, "test", "quiet-extra")


def extract_rows(rows, outfile, workers):
    init = (str(MODEL), str(METADATA), 64000, 32000)
    tasks = [(asdict(r), None, True) for r in rows]
    with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"),
                             initializer=extract._init, initargs=(*init, "ref")) as pool:
        outputs = []
        for i, (value, error) in enumerate(pool.map(extract._work, tasks, chunksize=2), 1):
            if error:
                raise RuntimeError(error)
            outputs.append(value)
            if i % 60 == 0 or i == len(rows):
                print(f"{outfile.stem}: {i}/{len(rows)} rows", flush=True)
    reference = study.TFLMFeatureModel(MODEL, study.FeatureLayout.load(METADATA))
    extract._WORKER.update(model=reference, events=study.EventAudio(study.EVENT_ROOTS), win=64000, hop=32000)
    for i in np.linspace(0, len(tasks) - 1, min(len(tasks), 12), dtype=int):
        value, error = extract._work(tasks[i])
        if error:
            raise RuntimeError(error)
        for got, expected in zip(outputs[i][:2], value[:2], strict=True):
            np.testing.assert_array_equal(got, expected)
    main, extra, starts, on, off = zip(*outputs, strict=True)
    np.savez(outfile, main=np.concatenate(main), extra=np.concatenate(extra), onset=on, offset=off,
             row=np.repeat(np.arange(len(rows)), [len(x) for x in starts]),
             start_s=np.concatenate(starts) / 32000,
             rows_json=json.dumps([asdict(r) for r in rows]),
             model_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest())


def prepare(workers):
    det = release()
    WORK.mkdir(parents=True, exist_ok=True)
    base = json.loads((det.bundle / det.spec.feature_metadata).read_text())
    classes = base["additional_audioset_classes"] + list(study.IDS)
    export(MODEL, METADATA, classes)
    extract_rows(quiet_rows(), WORK / "development.npz", workers)
    extract_rows(extra_test_rows(), WORK / "extra_background.npz", workers)


def extracted(path, layout):
    with np.load(path) as z:
        assert str(z["model_sha256"]) == hashlib.sha256(MODEL.read_bytes()).hexdigest()
        row = z["row"]
        rows = [MixRow(**r) for r in json.loads(str(z["rows_json"]))]
        hw = HazardWindows(np.zeros((len(row), 1), np.float32), row, z["start_s"], z["onset"], z["offset"],
                           rows, dict(window_seconds=2., hop_seconds=1.))
        return data.Part(hw, layout.dequantise(z["main"], z["extra"], row))


def compare_outputs(det, archive, cols):
    """Check the compact graph against the original wide outputs independently of scores."""
    layout = study.FeatureLayout.load(METADATA)
    compact = study.TFLMFeatureModel(MODEL, layout)
    store = RecordingStore.named()
    checked = 0
    for path in sorted(study.bench.LABELS.glob("*.json")):
        slug = path.stem
        pcm = store.pcm(slug)
        starts = store.window_starts(slug, 2, 1)
        indices = np.unique([0, len(starts) - 1])
        main, extra = compact.stream(pcm, [round(starts[i] * 32000) for i in indices], 64000)
        with np.load(archive / f"{slug}.npz") as wide:
            want = np.column_stack([wide["main"][indices], wide["extra"][indices]])[:, cols]
        assert main.shape[1] == det.layout.n_main
        np.testing.assert_array_equal(np.column_stack([main, extra]), want, err_msg=slug)
        checked += len(indices)
    return checked


def bootstrap(runner, recordings, site, base, arm, limits, target=KEY):
    """Paired resampling by recording source, retaining all excerpts of the same source."""
    sources = {}
    store = RecordingStore.named()
    labels = sorted(study.bench.LABELS.glob("*.json"))
    for label, rec in zip(labels, recordings, strict=True):
        url = urlparse(store.meta(label.stem).get("youtube") or "")
        video = parse_qs(url.query).get("v", [url.path.rstrip("/").rsplit("/", 1)[-1]])[0]
        group = video if len(video) == 11 else label.stem
        before = runner.real_stats([rec], site, STOCK, base)
        after = runner.real_stats([rec], site, arm, limits)
        b, a = before["classes"][target], after["classes"][target]
        counters = np.array([b["events"], a["hits_5s"] - b["hits_5s"], before["alerts"]["hours"],
                             after["alerts"]["inferred_false"] - before["alerts"]["inferred_false"]])
        sources[group] = sources.get(group, np.zeros(4)) + counters
    values = np.stack(list(sources.values()))
    rng = np.random.default_rng(0)
    draws = values[rng.integers(len(values), size=(10000, len(values)))].sum(axis=1)
    usable = draws[:, 0] > 0
    recall = 100 * draws[usable, 1] / draws[usable, 0]
    alarms = draws[:, 3] / draws[:, 2]
    return dict(sources=len(values), recall_delta_points_95=np.percentile(recall, [2.5, 97.5]).tolist(),
                real_inferred_fa_per_h_delta_95=np.percentile(alarms, [2.5, 97.5]).tolist())


def run():
    study.torch.set_num_threads(2)
    det = release()
    site = det.site(HOME.name)
    previous = json.loads((study.HERE / "results.json").read_text())
    meta = json.loads(recipe().feature_metadata.read_text())
    graph_hash = hashlib.sha256(recipe().feature_model.read_bytes()).hexdigest()
    assert graph_hash == previous["graph_sha256"]
    wide = study.FeatureLayout.load(recipe().feature_metadata)
    cols = study.columns(det, meta)
    cache = data.FeatureCache(recipe().features_key, wide, recipe().window_features)
    heads = {a: study.LinearHead.load(study.WORK / f"{a}.npz") for a in study.ARMS}
    assert all(h.meta == previous["training"]["arms"][a] for a, h in heads.items())
    runner = study.Study(det, heads, cols)
    compact_layout = study.FeatureLayout.load(METADATA)
    compact_runner = study.Study(det, heads, np.arange(compact_layout.width))
    dev = compact_runner.part(extracted(WORK / "development.npz", compact_layout))
    original = runner.part(cache.part(HOME.calibration_part))
    test = runner.part(cache.part(HOME.background_part))
    limits = site.thresholds[KEY]
    centres = {STOCK: limits, **{
        a: calibrate(runner.target_scores(original.raw, a), original.row, study.stream_hours(original.hw),
                     det.spec.budget_per_hour, runner.rule) for a in study.ARMS}}
    policies = {k: runner.policies(original, dev, site, centres, cap) for k, cap in CALIBRATION_CAPS.items()}
    policies["sins_test_6_1"] = runner.policies(test, dev, site, centres, TEST_CAP)
    assert policies["sins_test_6_1"]["matched"] == TEST_CAP
    assert all(policies[k]["matched"] == cap for k, cap in CALIBRATION_CAPS.items())
    print("Matched budgets:", {k: p["matched"] for k, p in policies.items()}, flush=True)
    study.save(WORK / "locked.json", study.finite(policies))

    archive = study.bench.OUT / "real"
    parity_windows = compare_outputs(det, archive, cols)
    recordings = study.real(runner, wide)
    extra = compact_runner.part(extracted(WORK / "extra_background.npz", compact_layout))
    backgrounds = dict(calibration=original, sins_test=test, sins_extra=extra)
    cry = runner.part(cache.part("sins_test"))
    mixtures = runner.part(cache.part(HOME.mixture_part))
    results = {}
    phases = {"shipping": {STOCK: limits}, **{k: p["thresholds"] for k, p in policies.items()}}
    for stage, arms in phases.items():
        rows = {}
        for arm, pair in arms.items():
            rows[arm] = dict(
                real=runner.real_stats(recordings, site, arm, pair),
                crying_mixtures=runner.dataset_stats([(cry, {KEY})], site, arm, pair),
                all_mixtures=runner.dataset_stats([(mixtures, set(det.keys)), (cry, {KEY})], site, arm, pair),
                background={k: runner.background(g, site, arm, pair) for k, g in backgrounds.items()})
        if CANDIDATE in arms:
            rows[CANDIDATE]["paired_vs_shipping"] = bootstrap(runner, recordings, site, limits, CANDIDATE, arms[CANDIDATE])
            rows[CANDIDATE]["paired_vs_matched_stock"] = bootstrap(
                runner, recordings, site, arms[STOCK], CANDIDATE, arms[CANDIDATE])
        results[stage] = rows

    stock = results["shipping"][STOCK]
    assert stock["real"] == previous["profiles"]["home"]["released"][STOCK]["real"]
    assert stock["all_mixtures"] == previous["profiles"]["home"]["released"][STOCK]["mixtures"]
    assert stock["background"]["sins_test"] == previous["profiles"]["home"]["released"][STOCK]["background"]["reviewed"]
    study.save(study.HERE / "quiet_results.json", dict(
        compact_graph_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),
        compact_bytes=MODEL.stat().st_size, parity_windows=parity_windows,
        development_clips=sorted({r.event_clip for r in dev.hw.rows}), development_mixtures=len(dev.hw.rows),
        extra_background_minutes=len(extra.hw.rows), extra_background_days=list(SPLIT_DAYS["test"]),
        policies=study.finite(policies), results=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "run"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.phase == "prepare":
        prepare(args.workers)
    else:
        run()
