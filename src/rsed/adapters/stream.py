"""Incremental frozen detector. Emit live status immediately and each completed episode once."""
from __future__ import annotations

import hashlib
from collections import deque
from dataclasses import dataclass

import numpy as np

from ..recordings import SR, RecordingStore
from ..sdk import Audio, Cancellation, Detection, Prediction, check_cancelled, validate_prediction
from .builtin import BuiltinDetector, DecisionWindow
from .features import feature_key, int8_stream, save_features


@dataclass
class _Episode:
    start: float
    alert: float
    end: float
    labels: set[str]

    def events(self, profile):
        return [Detection(label, self.start, self.end, profile, self.alert) for label in sorted(self.labels)]


class BuiltinStream:
    """History is bounded unless the caller requests a feature cache for a saved recording."""

    def __init__(self, adapter: BuiltinDetector, *, retain_features=False):
        self.adapter = adapter
        self.retain_features = retain_features
        spec = adapter.detector.spec
        self.plan = adapter.info.windowing
        # Include the preceding decision and its context for accurate onset detection.
        context = max(h.source.head_context() for h in spec.hazards)
        primary = max(h.rule.span for h in spec.hazards)
        early = max((r.windows for s in spec.sites.values() for r in s.early_alerts.values()), default=0)
        self.history = context + 1 + max(early, primary + max(2, spec.fallback.windows) - 1)
        self.closed = False
        self.reset()

    def reset(self) -> None:
        if self.closed or self.adapter.closed:
            raise RuntimeError("stream is closed")
        self.samples = self.next_start = 0
        self.tail = np.empty(0, np.int16)
        self.recent = deque(maxlen=self.history)
        self.saved = []
        self.digest = hashlib.sha256() if self.retain_features else None
        self.active: dict[str, _Episode] = {}
        self.finished = False
        self.incomplete = False

    def close(self) -> None:
        self.recent.clear()
        self.saved.clear()
        self.active.clear()
        self.tail = np.empty(0, np.int16)
        self.closed = True

    def _ready(self, cancel):
        if self.closed or self.adapter.closed:
            raise RuntimeError("stream is closed")
        if self.finished or self.incomplete:
            raise RuntimeError("reset required before reusing this stream")
        # If processing is interrupted, require a reset before accepting more audio.
        self.incomplete = True
        check_cancelled(cancel)

    def _step(self, pcm, start, cancel) -> list[DecisionWindow]:
        check_cancelled(cancel)
        pair = int8_stream(self.adapter.detector, pcm, [0])
        self.recent.append(pair)
        if self.retain_features:
            self.saved.append(pair)
        main, extra = (np.concatenate(values) for values in zip(*self.recent))
        decisions = self.adapter.decisions(main, extra, cancel=cancel)
        return [self.adapter.window(start, site, result, -1) for site, result in decisions.items()]

    def _emit(self, windows, final, cancel):
        events = []
        for window in windows:
            profile = window.profile
            if window.fired:
                episode = self.active.setdefault(profile, _Episode(window.start_s, window.end_s, window.end_s, set()))
                episode.end = window.end_s
                episode.labels.update(window.fired)
            elif profile in self.active:
                events.extend(self.active.pop(profile).events(profile))
        if final:
            for profile, episode in self.active.items():
                events.extend(episode.events(profile))
            self.active.clear()
        result = Prediction(tuple(events), tuple(windows))
        validate_prediction(self.adapter.info, result, self.samples, final=final)
        check_cancelled(cancel)
        self.finished = final
        self.incomplete = False
        return result

    def push(self, audio: Audio, *, cancel: Cancellation | None = None) -> Prediction:
        self.adapter.check_input(audio)
        self._ready(cancel)
        buf = np.concatenate((self.tail, audio.samples[:, 0]))
        if self.digest is not None:
            self.digest.update(np.ascontiguousarray(audio.samples))
        base = self.samples - len(self.tail)
        self.samples += len(audio.samples)
        win = self.plan.window_frames
        windows = []
        while self.next_start + win <= self.samples:
            pos = self.next_start - base
            windows.extend(self._step(buf[pos:pos + win], self.next_start, cancel))
            self.next_start += self.plan.hop_frames
        self.tail = buf[-win:].copy()
        return self._emit(windows, False, cancel)

    def finish(self, *, cancel: Cancellation | None = None) -> Prediction:
        self._ready(cancel)
        windows = []
        if self.plan.processed_frames(self.samples) > self.plan.processed_frames(self.samples, final=False):
            start = max(0, self.samples - self.plan.window_frames)
            windows = self._step(self.tail, start, cancel)
        return self._emit(windows, True, cancel)

    def save_cache(self, store: RecordingStore, slug: str, model: str) -> None:
        if not self.finished or not self.saved or self.closed:
            raise RuntimeError("no completed recording cache")
        pcm = store.pcm(slug)
        if self.digest.digest() != hashlib.sha256(np.ascontiguousarray(pcm)).digest():
            raise ValueError("recording differs from streamed audio")
        main, extra = (np.concatenate(values) for values in zip(*self.saved))
        save_features(store.features_file(slug, model), main, extra, *feature_key(self.adapter.detector, pcm))
