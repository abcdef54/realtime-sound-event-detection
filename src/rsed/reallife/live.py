"""Streaming PC detection with the same windows, calibration and cache as a file run."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from typing import Callable

import numpy as np
import soundfile as sf

from ..detector import Detector, bundle_path
from ..recordings import SR, RecordingStore, write_json
from . import microphone
from .run import feature_key, feature_models, int8_stream, run, save_features


@dataclass(frozen=True)
class Window:
    end: float
    fired: dict[str, tuple[str, ...]]
    onsets: set[str]


class LiveDetector:
    """Keep only the latest audio window. Cache the small int8 outputs for saving."""

    def __init__(self, det: Detector):
        self.det = det
        spec = det.spec
        self.win = int(spec.window_seconds * SR)
        self.hop = int(spec.hop_seconds * SR)
        self.samples = 0
        self.tail = np.empty(0, np.int16)
        self.main: list[np.ndarray] = []
        self.extra: list[np.ndarray] = []
        # Include the previous decision for episode onsets, plus all dependencies
        # of that decision (context heads, k-of-n, fallback and early alerts).
        context = max(h.source.head_context() for h in spec.hazards)
        primary = max(h.rule.span for h in spec.hazards)
        early = max((r.windows for s in spec.sites.values() for r in s.early_alerts.values()), default=0)
        self.history = context + 1 + max(early, primary + max(2, spec.fallback.windows) - 1)

    def push(self, pcm: np.ndarray) -> list[Window]:
        buf = np.concatenate((self.tail, pcm))
        self.samples += len(pcm)
        self.tail = buf[-self.win:]
        updates = []
        end = self.win + len(self.main) * self.hop
        while end <= self.samples:
            pos = len(buf) - (self.samples - end)
            self.extract(buf[pos - self.win:pos])
            features = self.det.features(np.concatenate(self.main[-self.history:]),
                                         np.concatenate(self.extra[-self.history:]))
            fired, onsets = {}, set()
            for site in self.det.spec.sites:
                result = self.det.run(features, site)
                fired[site] = tuple(result.keys[i] for i in np.flatnonzero(result.fired[-1]))
                if result.onset[-1]:
                    onsets.add(site)
            updates.append(Window(end / SR, fired, onsets))
            end += self.hop
        return updates

    def extract(self, pcm: np.ndarray) -> None:
        main, extra = int8_stream(self.det, pcm, [0])
        self.main.append(main)
        self.extra.append(extra)

    def finish(self, store: RecordingStore, slug: str, model: str) -> None:
        # Match tile_starts: pad a short clip or align the last window to the end.
        if not self.main or self.samples > self.win + (len(self.main) - 1) * self.hop:
            self.extract(self.tail)
        save_features(store.features_file(slug, model), np.concatenate(self.main), np.concatenate(self.extra),
                      *feature_key(self.det, store.pcm(slug)))
        run(store, slug, self.det, model, extract=False)


def record(store: RecordingStore, model: str, mic: microphone.Microphone, stop: Event, discard: Event,
           update: Callable[[float, int, list[Window]], None], interrupted: Callable[[str], None]) -> str | None:
    """Open the mic only after model loading. Publish audio and results together on stop."""
    det = Detector.load(bundle_path(model))
    feature_models(det)
    live = LiveDetector(det)
    if stop.is_set():
        return None
    store.root.mkdir(parents=True, exist_ok=True)
    slug = datetime.now().strftime("mic_%Y%m%d_%H%M%S_%f")
    with TemporaryDirectory(dir=store.root) as tmp:
        staging = RecordingStore(store.name, Path(tmp), store.labels)
        folder = staging.path(slug)
        folder.mkdir()
        wav = folder / "microphone.wav"
        try:
            with (sf.SoundFile(wav, "w", SR, 1, subtype="PCM_16") as audio,
                  closing(microphone.blocks(mic, stop)) as stream):
                for pcm in stream:
                    audio.write(pcm)
                    windows = live.push(pcm)
                    update(live.samples / SR, int(np.abs(pcm.astype(np.int32)).max()), windows)
        except microphone.InputStopped as exc:
            if not live.samples:
                raise
            interrupted(str(exc))
            stop.wait()  # Let the user save the captured part or discard it.
        if discard.is_set() or not live.samples:
            return None
        parts = 1 + live.samples // (60 * SR)
        staging.prepare(wav, parts=parts, slug=slug, title=f"Microphone · {mic.name}")
        meta = staging.meta(slug)
        meta["source_file"] = str(store.path(slug) / wav.name)
        write_json(folder / "meta.json", meta)
        live.finish(staging, slug, model)
        folder.rename(store.path(slug))
    return slug
