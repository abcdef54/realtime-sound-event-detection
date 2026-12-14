"""Isolated glass trials with matched background controls. Run from the repo root."""
import csv
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import soxr

from replay import HERE, reviewed
from rsed.audio import load_audio, to_int16
from rsed.build.splits import HOSPITAL_SCENES
from rsed.datasets import cochlscene, sins
from rsed.detector import Detector, bundle_path
from rsed.hazards.classes import by_key
from rsed.hazards.mixtures import background_loudness, band_limit, event_loudness, load_segment
from rsed.reallife.run import int8_stream
from rsed.recordings import SR

SECONDS = 21
STARTS = list(range(0, (SECONDS - 1) * SR, SR))
ENDS = np.arange(2, SECONDS + 1)
LEVELS = by_key()["glass_break"].ebrs
SEED = 3612637


def backgrounds(n, rng):
    """One unshared recording per trial, picked without detector scores."""
    # SINS tune day after the first 24 hours of home calibration.
    files = [f for f in sins.list_files(split="tune") if f.day == "20170201"]
    rng.shuffle(files)
    with Path("src/rsed/metadata/background_review.csv").open() as f:
        blocked = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}
    recordings = defaultdict(dict)
    for c in cochlscene.list_clips(cochlscene.ROOT, ("Val",), HOSPITAL_SCENES):
        if f"cochl/Val/{Path(c.member).stem}" not in blocked:
            recordings[c.scene, c.user, c.recording][c.segment] = c
    pools = defaultdict(list)
    for (scene, _, _), parts in recordings.items():
        seq = [j for j in parts if j+1 in parts and j+2 in parts]
        if seq:
            j = int(rng.choice(seq))
            pools[scene].append([parts[j + i] for i in range(3)])
    for pool in pools.values():
        rng.shuffle(pool)
    for i in range(n):
        group = pools[HOSPITAL_SCENES[i % len(HOSPITAL_SCENES)]].pop()
        yield files[i], group


@lru_cache
def detector():
    return Detector.load(bundle_path("strix_3.6"))


@lru_cache
def reader():
    return cochlscene.CochlAudio(cochlscene.ROOT)


def decisions(pcm, site):
    det = detector()
    features = det.features(*int8_stream(det, pcm, STARTS))
    d = det.run(features, site)  # independent history, including the early-alert rule
    return d.fired[:, det.keys.index("glass_break")]


def score(mix, control, start, end):
    """Credit only a new glass decision during a window touching the inserted clip."""
    before = ENDS <= start
    if not np.array_equal(mix[before], control[before]):
        raise AssertionError("Decisions changed before insertion")
    eligible = (ENDS > start) & (ENDS - 2 < end) & (ENDS <= start + 5)
    new = mix & ~np.r_[False, mix[:-1]]
    fired = ENDS[new & eligible]
    pre = bool(mix[before].any())
    bg = bool(control[eligible].any())
    return dict(pre=int(pre), control=int(bg), new_at=int(fired[0]) if len(fired) else "",
                clean=int(bool(len(fired)) and not pre and not bg))


def run(job):
    name, label, recording, path, site, source, start = job
    ev = load_audio(path, SR)
    if site == "home":
        bg = load_segment(source.path, 15, SECONDS)
        key = source.key
        ev = band_limit(ev)
    else:
        # Resample once, keeping the insertion away from the 10 s file joins.
        raw = np.concatenate([reader().read(c, cochlscene.SAMPLE_RATE) for c in source])
        bg = soxr.resample(raw, cochlscene.SAMPLE_RATE, SR)[2*SR:(2+SECONDS)*SR]
        key = Path(source[0].member).stem
    assert len(bg) == SECONDS * SR and 0 < len(ev) <= 5 * SR
    bg = bg - bg.mean()
    ev = ev - ev.mean()
    ramp = np.linspace(0, 1, int(0.005 * SR), dtype=np.float32)
    ev[:len(ramp)] *= ramp
    ev[-len(ramp):] *= ramp[::-1]
    base, loud = background_loudness(bg), event_loudness(ev)
    if min(base, loud) <= -70:
        raise ValueError(f"Silent input {name} {key}")
    a = round(start * SR)
    b = a + len(ev)
    assert a >= 10 * SR and b <= (SECONDS - 5) * SR
    rows, controls = [], {}
    for level in LEVELS:
        y = bg.copy()
        y[a:b] += ev * 10 ** ((level + base - loud) / 20)
        scale = min(1., 0.99 / max(float(abs(y).max()), float(abs(bg).max())))
        if scale not in controls:
            controls[scale] = decisions(to_int16(bg * scale), site)
        mix = decisions(to_int16(y * scale), site)
        result = score(mix, controls[scale], start, b / SR)
        rows.append(dict(clip=name, recording=recording, label=label, site=site, background=key,
                         start=start, end=round(b / SR, 5), ebr=int(level), **result))
    return rows


def main():
    clips = [r for r in reviewed() if r[1] in {"glass_break", "negative"}
             and len(load_audio(r[3], SR)) <= SR * 5]
    rng = np.random.default_rng(SEED)
    rng.shuffle(clips)
    jobs = []
    for clip, (home, hospital) in zip(clips, backgrounds(len(clips), rng), strict=True):
        start = 10 + int(rng.integers(1, 100)) / 100
        for site, source in (("home", home), ("hospital", hospital)):
            jobs.append((*clip, site, source, start))
    rows = []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for i, part in enumerate(pool.map(run, jobs), 1):
            rows.extend(part)
            if i % 10 == 0:
                print(i, "/", len(jobs), flush=True)
    with (HERE / "isolated.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for site in ("home", "hospital"):
        for label in ("glass_break", "negative"):
            sub = [r for r in rows if r["site"] == site and r["label"] == label]
            print(site, label, [sum(r["clean"] for r in sub if r["ebr"] == e) for e in LEVELS],
                  "pre", sum(r["pre"] for r in sub), "control", sum(r["control"] for r in sub))


if __name__ == "__main__":
    main()
