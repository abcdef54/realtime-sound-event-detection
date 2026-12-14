"""Pair background windows with the identical windows containing a training event."""
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from extract import HERE, OUT, detector, segment
from rsed.audio import to_int16
from rsed.build import data
from rsed.build.splits import is_calibration_user, user_of
from rsed.datasets import sins
from rsed.hazards.mixtures import (EVENT_ROOTS, SR, EventAudio, _read_background, background_loudness,
                                   band_limit, event_cap, event_loudness, prepare_event)
from rsed.reallife.run import int8_stream

WORK = OUT / "normal_head"
AUDIO = EventAudio(EVENT_ROOTS)


def waveforms(job):
    row, glass, home, cochl = job
    sound = segment(glass) if glass else AUDIO.load(row.event_source, row.event_ref)
    event = prepare_event(sound, None if glass else row.event_start, None if glass else row.event_end,
                          event_cap(row.hazard))
    event = event - event.mean()
    # Take the two-second window centred on the loudest 400 ms of the event.
    power = np.cumsum(np.r_[0., event.astype(np.float64) ** 2])
    width = min(len(event), int(.4 * SR))
    peak = int(np.argmax(power[width:] - power[:-width])) + width // 2
    onset = int(.5 * SR + row.onset_u * (9 * SR - len(event)))
    start = int(np.clip(onset + peak - SR, 0, 8 * SR))
    frames = []
    for path, offset, narrow in ((str(home.path), 20, True), (cochl.bg_path, 0, False)):
        bg = _read_background(path, offset, 10)
        assert len(bg) == 10 * SR
        bg = bg - bg.mean()
        mixed = bg.copy()
        mixed[onset:onset+len(event)] += event * 10 ** ((row.ebr + background_loudness(bg)
                                                         - event_loudness(event)) / 20)
        if narrow:
            mixed, bg = band_limit(mixed), band_limit(bg)
        gain = min(1., .99 / max(float(abs(mixed).max()), float(abs(bg).max()), 1e-8))
        frames.extend(y[start:start+2*SR] * gain for y in (bg, mixed))
    return frames


def pair(job):
    frames = waveforms(job)
    d = detector()
    return d.features(*int8_stream(d, to_int16(np.concatenate(frames)), [i*2*SR for i in range(4)])).x


def jobs():
    rng = np.random.default_rng(3615)
    with (HERE / "segments.csv").open() as f:
        reviewed = {r["fname"][7:]: r for r in csv.DictReader(f)
                    if r["fname"].startswith("FSD50K_") and r["split"] == "train" and r["label"] == "glass_break"}
    rows = []
    for part in (data.TRAIN_MIX, "train", "baby_train"):
        rows.extend(data._windows_of(part).rows)
    rng.shuffle(rows)
    counts = Counter()
    events = []
    for r in rows:
        key = "explosion" if r.hazard == "fireworks" else r.hazard
        if key not in detector().keys or counts[key] >= 100:
            continue
        glass = reviewed.get(r.event_clip.split("/")[-1]) if key == "glass_break" else None
        if key == "glass_break" and glass is None:
            continue
        assert r.event_source == "fsd50k" and r.event_clip.startswith("dev/")
        events.append((r, glass))
        counts[key] += 1
    assert len(events) == 751 and counts["siren"] == 51
    with data.BACKGROUND_REVIEW.open() as f:
        blocked = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}
    # Leave the first 24 h of Tune for calibration and Feb 1 for the isolated trials.
    home = [f for f in sins.list_files(split="tune") if f.day == "20170131" and f.time >= "050000"
            and f.key not in blocked]
    cal = {r.bg_key for r in data.manifest(data.SINS_PARTS["home_cal"]).rows}
    assert not {f.key for f in home} & cal
    val = {user_of(r) for r in data.manifest(data.VAL_STREAM).rows}
    cochl = [r for r in data.manifest(data.TRAIN_STREAM).rows if not is_calibration_user(user_of(r))
             and r.bg_key not in blocked and user_of(r) not in val]
    rng.shuffle(home)
    rng.shuffle(cochl)
    draws = [(r, g, h, c) for (r, g), h, c in zip(events, home, cochl)]
    assert len(draws) == len(events)
    return draws, counts


def main():
    WORK.mkdir(exist_ok=True, parents=True)
    draws, counts = jobs()
    print(counts, flush=True)
    with ProcessPoolExecutor(max_workers=5) as pool:
        xs = []
        for x in pool.map(pair, draws, chunksize=3):
            xs.append(x)
            if len(xs) % 100 == 0:
                print(len(xs), flush=True)
    assert np.stack(xs).shape == (751, 4, 221)
    np.savez(WORK / "pairs.npz", x=np.stack(xs), counts=json.dumps(counts),
             events=[r.mix_id for r, _, _, _ in draws], sins=[h.key for _, _, h, _ in draws],
             cochl=[c.bg_key for _, _, _, c in draws])


if __name__ == "__main__":
    main()
