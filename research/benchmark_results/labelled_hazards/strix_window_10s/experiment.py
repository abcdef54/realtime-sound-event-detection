"""Compare the Strix 3.5 recipe in FP32 at 1 s / 0.5 s, 2 s / 1 s and 10 s / 2.5 s."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import torch

from rsed.build import data
from rsed.build.freeze import system_of
from rsed.build.heads import train
from rsed.build.recipe import STRIX_35
from rsed.build.system import stream_hours
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.hazards.mixtures import EVENT_ROOTS, SR, HazardWindows, MixRow, extract, manifest_hash
from rsed.memguard import start_memory_guard
from rsed.reallife.evaluate import detection_delays, labelled_events, recall
from rsed.recordings import RecordingStore, model_document, write_json
from rsed.taggers import load_tagger

STUDY = Path(__file__).resolve().parent
LABELS = STUDY.parents[2] / "real_life_labels"
SOURCE_CACHE = data.CACHE
SOURCE_CRYING = data.CRYING
ARMS = {"w1_h0p5": (1.0, 0.5), "w2_h1": (2.0, 1.0), "w10_h2p5": (10.0, 2.5)}
HOME_CAL, HOME_BG = (data.SINS_PARTS[name] for name in ("home_cal", "home_bg"))
CRYING = ("train", "laughter_train", "baby_train")
PARTS = (HOME_CAL, HOME_BG, data.TRAIN_MIX, *CRYING, data.TRAIN_STREAM)
BACKGROUND_ROWS = 12_000


def source_file(part):
    return SOURCE_CACHE / f"hazards_mn04_{part}.npz"


def combine_features(blocks, logits):
    return np.column_stack((blocks, logits[:, STRIX_35.direct_classes], logits[:, STRIX_35.extra_classes]))


def select_background(rows):
    # Keep the same 10 s CochlScene recordings in every training arm.
    rng = np.random.default_rng(0)
    return np.sort(rng.choice(len(rows), BACKGROUND_ROWS, replace=False))


def source_rows(part):
    if part in CRYING:
        return [MixRow(**row) for row in json.loads((SOURCE_CRYING / f"{part}_rows.json").read_text())]
    with np.load(source_file(part)) as z:
        return [MixRow(**row) for row in json.loads(str(z["rows_json"]))]


def extract_part(tagger, part, directory, window, hop, workers):
    rows = source_rows(part)
    selected = select_background(rows) if part == data.TRAIN_STREAM else None
    inputs = rows if selected is None else [rows[i] for i in selected]
    path = directory / source_file(part).name
    sha = manifest_hash(inputs)
    if path.exists():
        with np.load(path) as z:
            meta = json.loads(str(z["meta_json"]))
        if (meta["manifest_sha256"], meta["window_seconds"], meta["hop_seconds"],
                meta["checkpoint_sha256"]) != (sha, window, hop, tagger.checkpoint_sha256):
            raise ValueError(f"stale study cache at {path}")
        return
    if (window, hop) == (2.0, 1.0) and part not in CRYING:
        hw = HazardWindows.load(source_file(part))
        assert hw.meta["precision"] == "fp32" and not hw.meta["errors"], part
        assert hw.meta["checkpoint_sha256"] == tagger.checkpoint_sha256, part
        if selected is not None:
            hw = hw.select_rows(np.isin(np.arange(len(rows)), selected))
    else:
        bandwidth = "8k" if part in (HOME_CAL, HOME_BG) else "full"
        hw = extract([tagger], inputs, EVENT_ROOTS, bandwidths=(bandwidth,), window_seconds=window,
                     hop_seconds=hop, batch_size=8, max_windows=64, num_workers=workers, progress=False,
                     embeddings=True)[tagger.name, bandwidth]
        if hw.meta["errors"]:
            raise RuntimeError(f"{part}: {list(hw.meta['errors'].items())[:4]}")
    assert manifest_hash(hw.rows) == sha
    assert (hw.meta["window_seconds"], hw.meta["hop_seconds"]) == (window, hop)
    vectors = combine_features(hw.extra["blocks"], hw.logits)
    assert np.isfinite(vectors).all()
    meta = dict(hw.meta, manifest_sha256=sha, n_rows=len(inputs))
    replace(hw, logits=np.zeros((len(hw.row), 1), np.float16), meta=meta,
            extra={"vectors": vectors}).save(path)
    print(f"{directory.name} {part}: {len(inputs):,} rows, {len(hw.row):,} windows", flush=True)


class Fp32Cache:
    """The existing training sets read the study windows and pooled FP32 outputs."""

    def __init__(self, layout):
        self.layout = layout

    def windows(self, part, windows=None):
        with np.load(data.window_table(part)) as z:
            x = z["x_vectors"]
        return (x if windows is None else x[windows]).astype(np.float32)

    def part(self, part):
        hw = HazardWindows.load(data.window_table(part))
        x = hw.extra["vectors"].astype(np.float32)
        return data.Part(replace(hw, extra={}), Features(self.layout, x, hw.row))

    def crying_part(self, part):
        hw = HazardWindows.load(data.window_table(part))
        # The shared training sets accept row dictionaries and a window table.
        w = {key: getattr(hw, key) for key in ("row", "start_s", "onset", "offset")}
        w["window_seconds"] = hw.meta["window_seconds"]
        return [asdict(row) for row in hw.rows], w, hw.extra["vectors"].astype(np.float32)


def padded_windows(pcm, window, hop):
    # The upstream windowed inference evaluates a final zero-padded window on the hop grid.
    win, step = int(window * SR), int(hop * SR)
    last = max(0, (len(pcm) - win + step - 1) // step)
    starts = np.arange(last + 1) * step
    audio = np.pad(pcm, (0, int(starts[-1]) + win - len(pcm))).astype(np.float32) / 32768
    return starts, win, audio


def score_real_life(tagger, detector, store, slug, labels):
    spec = detector.spec
    starts, win, audio = padded_windows(store.pcm(slug), spec.window_seconds, spec.hop_seconds)
    x = []
    for chunk in np.array_split(starts, (len(starts) + 31) // 32):
        windows = torch.from_numpy(np.stack([audio[s:s + win] for s in chunk]))
        outputs = tagger.features(windows)
        x.append(combine_features(outputs["blocks"].cpu().numpy(), outputs["logits"].cpu().numpy()))
    features = Features(detector.layout, np.concatenate(x).astype(np.float16).astype(np.float32),
                        np.zeros(len(starts), np.int32))
    doc = model_document(detector, (starts / SR).tolist(), {"home": detector.run(features, "home")}, "pc")
    return len(starts), [(e["hazard"], detection_delays(doc, "home", e["hazard"], e["start"], e["end"]))
                         for e in labelled_events(labels, doc)]


def evaluate(tagger, directory, window, hop, baseline, store, recordings):
    data.CACHE = directory
    data.N_BACKGROUND = len(data.manifest(data.TRAIN_STREAM).row)
    recipe = replace(STRIX_35, window_seconds=window, hop_seconds=hop)
    cache = Fp32Cache(baseline.layout)
    trained, info = train(recipe, cache)
    heads = trained["final"]
    print(f"{directory.name}: heads trained, calibrating on SINS", flush=True)
    system = system_of(recipe, baseline.spec.relabelling)
    cal = system.score(cache.part(HOME_CAL), heads)
    site = system.calibrate(cal, "home", "SINS first 24 hours")
    bg = system.score(cache.part(HOME_BG), heads)
    false_alarms = system.false_alarms(bg, site)
    hours = stream_hours(bg.hw)
    spec = replace(baseline.spec, name=f"Strix FP32 {window:g} s / {hop:g} s",
                   window_seconds=window, hop_seconds=hop, sites={"home": site})
    detector = Detector(spec, baseline.layout, heads)
    per = defaultdict(list)
    per_clip = {}
    windows = 0
    for slug, labels in recordings.items():
        count, events = score_real_life(tagger, detector, store, slug, labels)
        windows += count
        per_clip[slug] = recall([delay for _, delay in events])
        for hazard, delay in events:
            per[hazard].append(delay)
    return {
        "window_seconds": window, "hop_seconds": hop, "recordings": len(recordings), "windows": windows,
        "real_life": recall([delay for delays in per.values() for delay in delays]),
        "by_hazard": {hazard: recall(delays) for hazard, delays in sorted(per.items())},
        "by_recording": per_clip, "background_false_alarms": false_alarms,
        "background_hours": hours, "background_false_alarms_per_hour": false_alarms / hours,
        "calibration_hours": stream_hours(cal.hw), "budget_per_hazard_per_hour": recipe.budget_per_hour,
        "heads": info,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work-dir", type=Path, default=Path("results/strix_window_study"))
    p.add_argument("--out", type=Path, default=STUDY / "results.json")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--extract-only", action="store_true")
    p.add_argument("--arm", choices=ARMS)
    args = p.parse_args()
    torch.set_num_threads(1)
    start_memory_guard(6500)
    tagger = load_tagger("mn04", device="cuda", precision="fp32")
    chosen = (args.arm,) if args.arm else ARMS
    for arm in chosen:
        for part in PARTS:
            extract_part(tagger, part, args.work_dir / arm, *ARMS[arm], args.workers)
    if args.extract_only:
        return
    store = RecordingStore("real_life", Path("results/real_life"), LABELS)
    recordings = {s: labels for s in store.slugs() if (labels := store.labels_of(s)) is not None}
    assert recordings, f"no prepared, labelled real-life recordings in {store.root}"
    baseline = Detector.load(bundle_path("strix_3.5"))
    arms = {}
    for arm in chosen:
        arms[arm] = evaluate(tagger, args.work_dir / arm, *ARMS[arm], baseline, store, recordings)
        print(arm, arms[arm]["real_life"], arms[arm]["background_false_alarms_per_hour"], flush=True)
    write_json(args.out, {"checkpoint": tagger.checkpoint_sha256, "background_training_rows": BACKGROUND_ROWS,
                          "real_life_labels": "research/real_life_labels", "arms": arms})


if __name__ == "__main__":
    main()
