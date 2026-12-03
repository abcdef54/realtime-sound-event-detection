"""Neutral int8 calibration audio: windows that are in no evaluation set.

The first exports were calibrated on ESC-50 windows, but ESC-50 clips are also hazard test events
(results/hazards/events.csv), so the quantisation ranges had seen test audio. This module builds the
calibration set from data that only ever serves as tuning data:

  * background windows: CochlScene **Train** (13 scenes, crowdsourced, no user shared with Val/Test;
    CochlScene Test is the project's final test set and is never touched);
  * event windows: an FSD50K **dev** clip mixed into a CochlScene Train background at a random SNR,
    so the activation ranges also cover loud transients. FSD50K dev clips whose Freesound ID is a
    hazard *test* event (e.g. an ESC-50 clip cut from the same Freesound upload) are excluded.

Scenes are drawn round-robin and at most one window per CochlScene user, so no single recording
dominates the ranges.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

SR = 32000


def mix_event(bg: np.ndarray, ev: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray:
    """Add `ev` (cut to len(bg) if longer) at a random offset, scaled so that its RMS is `snr_db`
    above the background RMS over the same samples."""
    ev = ev[:len(bg)]
    off = int(rng.integers(0, len(bg) - len(ev) + 1))
    seg = bg[off:off + len(ev)]
    rms_bg = float(np.sqrt(np.mean(seg ** 2))) + 1e-8
    rms_ev = float(np.sqrt(np.mean(ev ** 2))) + 1e-8
    out = bg.copy()
    out[off:off + len(ev)] += ev * (rms_bg / rms_ev) * 10 ** (snr_db / 20)
    return out


def hazard_test_event_ids(events_csv: str | Path) -> set[str]:
    with open(events_csv, newline="") as f:
        return {r["freesound_id"] for r in csv.DictReader(f) if r["split"] == "test" and r["freesound_id"]}


def pick_background_clips(clips: list, n: int, rng: np.random.Generator) -> list:
    """Round-robin over scenes, at most one clip per user."""
    by_scene: dict[str, list] = {}
    for c in clips:
        by_scene.setdefault(c.scene, []).append(c)
    for v in by_scene.values():
        rng.shuffle(v)
    scenes, used, out = sorted(by_scene), set(), []
    while len(out) < n and any(by_scene.values()):
        for s in scenes:
            while by_scene[s]:
                c = by_scene[s].pop()
                if c.user not in used:
                    used.add(c.user)
                    out.append(c)
                    break
            if len(out) == n:
                break
    if len(out) < n:
        raise ValueError(f"only {len(out)} distinct-user background clips available, {n} requested")
    return out


def neutral_calibration_audio(n_windows: int, seconds: float, cochlscene_root: str | Path, fsd50k_root: str | Path,
                              events_csv: str | Path, event_fraction: float = 0.33, snr_db=(-6.0, 12.0),
                              seed: int = 0) -> tuple[np.ndarray, dict]:
    """(n_windows, seconds*SR) float32 calibration audio and a description of what is in it."""
    from ..datasets import cochlscene
    from ..hazards.mixtures import EventAudio

    rng = np.random.default_rng(seed)
    n = int(round(seconds * SR))
    n_ev = int(round(n_windows * event_fraction))
    bgs = pick_background_clips(cochlscene.list_clips(cochlscene_root, splits=("Train",)), n_windows, rng)
    excluded = hazard_test_event_ids(events_csv)
    with open(Path(fsd50k_root) / "FSD50K.ground_truth" / "dev.csv", newline="") as f:
        fsd = [r["fname"] for r in csv.DictReader(f) if r["fname"] not in excluded]
    ev_ids = rng.choice(fsd, n_ev, replace=False)

    reader, events = cochlscene.CochlAudio(cochlscene_root), EventAudio({"fsd50k": str(fsd50k_root)})
    out = np.empty((n_windows, n), dtype=np.float32)
    for i, clip in enumerate(bgs):
        y = reader.read(clip, SR)
        if len(y) < n:
            y = np.pad(y, (0, n - len(y)))
        o = int(rng.integers(0, len(y) - n + 1))
        out[i] = y[o:o + n]
    for i, fid in enumerate(ev_ids):  # the first n_ev background windows get an event
        ev = events.load("fsd50k", f"FSD50K.dev_audio/{fid}.wav")
        if len(ev) > n:
            o = int(rng.integers(0, len(ev) - n + 1))
            ev = ev[o:o + n]
        out[i] = mix_event(out[i], ev, float(rng.uniform(*snr_db)), rng)
    info = {"source": "neutral", "n_windows": n_windows, "window_seconds": seconds,
            "background": f"CochlScene Train, {len({c.scene for c in bgs})} scenes, {len(bgs)} distinct users",
            "event_windows": n_ev, "events": "FSD50K dev clips (test-event Freesound IDs excluded: "
            f"{len(excluded)}) mixed at SNR U{tuple(snr_db)} dB", "seed": seed}
    return out, info
