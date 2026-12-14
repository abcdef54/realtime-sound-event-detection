"""Prepare new training mixtures and paired, isolated validation trials on the shipping graph."""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soxr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "glass_sources"))
from isolated import backgrounds, detector, reader, LEVELS
from rsed.audio import load_audio, tile_starts, to_int16
from rsed.build.splits import is_calibration_user
from rsed.datasets import cochlscene
from rsed.hazards.mixtures import SR, prepare_event, load_segment, band_limit, background_loudness, event_loudness
from rsed.reallife.run import int8_stream

OUT = Path("results/glass_retrain")


def features(y):
    det = detector()
    starts = tile_starts(len(y), 2 * SR, SR)
    return det.features(*int8_stream(det, to_int16(y), starts)).x


def segment(r):
    a, b = [round(float(r[k]) * SR) for k in ("start", "end")]
    return load_audio(r["path"])[a:b]


def train(job):
    r, draws = job
    ev = segment(r)
    if r["label"] == "normal":
        return features(ev)
    ev = prepare_event(ev)
    ev -= ev.mean()
    loud = event_loudness(ev)
    rows = []
    for clip, level, frac in draws:
        bg = reader().read(clip, SR)
        bg -= bg.mean()
        a = int(0.5 * SR + frac * (len(bg) - len(ev) - SR))
        bg[a:a+len(ev)] += ev * 10 ** ((level + background_loudness(bg) - loud) / 20)
        bg *= min(1., 0.99 / float(abs(bg).max()))
        # Only windows overlapping the inserted event are additional training examples.
        overlap = np.minimum(np.arange(2, 11), (a+len(ev))/SR) - np.maximum(np.arange(9), a/SR)
        rows.append(features(bg)[overlap >= 0.2])
    return np.vstack(rows)


def validation(job):
    r, site, source, start = job
    ev = segment(r)
    if site == "home":
        bg = load_segment(source.path, 15, 30)
        key = source.key
        ev = band_limit(ev)
    else:
        raw = np.concatenate([reader().read(c, cochlscene.SAMPLE_RATE) for c in source])
        bg = soxr.resample(raw, cochlscene.SAMPLE_RATE, SR)
        key = source[0].member
    assert len(bg) == 30 * SR
    bg -= bg.mean()
    ev -= ev.mean()
    ramp = np.linspace(0, 1, int(.005*SR), dtype=np.float32)
    ev[:len(ramp)] *= ramp
    ev[-len(ramp):] *= ramp[::-1]
    a = round(start * SR)
    b = a + len(ev)
    assert b <= 25 * SR
    delta = background_loudness(bg) - event_loudness(ev)
    controls = {}
    result = []
    for level in LEVELS:
        mix = bg.copy()
        mix[a:b] += ev * 10 ** ((level + delta) / 20)
        scale = min(1., 0.99 / max(float(abs(bg).max()), float(abs(mix).max())))
        if scale not in controls:
            controls[scale] = features(bg * scale)
        info = dict(id=r["id"], site=site, label=r["label"], recording=r["recording"],
                    start=start, end=b/SR, level=int(level), background=key)
        result.append((info, np.stack([features(mix*scale), controls[scale]])))
    return result


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with (HERE / "segments.csv").open() as f:
        rows = [dict(r, id=i) for i, r in enumerate(csv.DictReader(f))]
    fit = [r for r in rows if r["split"] == "train" and not r["fname"].startswith("FSD50K_")]
    val = [r for r in rows if r["split"] == "validation"]
    assert not {r["recording"] for r in rows if r["split"] == "train"} & {r["recording"] for r in val}
    rng = np.random.default_rng(3612637)
    pool = [c for c in cochlscene.list_clips(cochlscene.ROOT, ("Train",)) if not is_calibration_user(c.user)]
    rng.shuffle(pool)
    jobs = [(r, [(pool.pop(), rng.choice(LEVELS), rng.random()) for _ in range(3)]) for r in fit]
    with ProcessPoolExecutor(max_workers=4) as workers:
        xs, ids = [], []
        for i, (r, x) in enumerate(zip(fit, workers.map(train, jobs), strict=True)):
            xs.append(x)
            ids.extend([r["id"]] * len(x))
            if i % 50 == 0:
                print("train", i, len(ids))
        np.savez(OUT/"extra.npz", x=np.vstack(xs), ids=ids)
        print("train done", len(ids))
        normal = [r for r in val if r["label"] == "normal"]
        sounds = [r for r in val if r["label"] != "normal"]
        nx = list(workers.map(train, [(r, []) for r in normal]))
        np.savez(OUT/"normal.npz", x=np.vstack(nx), row=np.repeat([r["id"] for r in normal], list(map(len, nx))))
        rng = np.random.default_rng(15346092)
        jobs = []
        for r, (home, hospital) in zip(sounds, backgrounds(len(sounds), rng), strict=True):
            start = 10 + int(rng.integers(1, 51)) / 100
            jobs.extend([(r, "home", home, start), (r, "hospital", hospital, start)])
        trials, xs = [], []
        for i, group in enumerate(workers.map(validation, jobs)):
            for info, x in group:
                trials.append(info)
                xs.append(x)
            if i % 10 == 0:
                print("val", i, len(trials))
        np.savez(OUT/"validation.npz", x=np.stack(xs), trials=json.dumps(trials))


if __name__ == "__main__":
    main()
