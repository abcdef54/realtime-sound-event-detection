"""Frozen RSED bundles behind the SDK. Keep native traces for research and board comparisons."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

import numpy as np

from ..detector import DEFAULT_BUNDLE, Decisions, Detector, bundle_path
from ..detector.identity import bundle_info
from ..recordings import SR, model_document
from ..recordings.results import episode_events
from ..sdk import Audio, Cancellation, Prediction, WindowScores, check_cancelled
from .features import FeatureCache, feature_models, int8_stream

if TYPE_CHECKING:
    from .stream import BuiltinStream

Progress = Callable[[int, int], None]


@dataclass(frozen=True, kw_only=True)
class DecisionWindow(WindowScores):
    """Immediate per-window status. An episode may stay active across multiple windows."""
    fired: tuple[str, ...]
    onset: bool


@dataclass(frozen=True, kw_only=True)
class BuiltinPrediction(Prediction):
    """Native arrays and traces let existing review tools retain their exact decisions."""
    native: dict = field(repr=False, compare=False)


class BuiltinDetector:
    def __init__(self, detector: Detector, *, cache: FeatureCache | None = None, progress: Progress | None = None):
        self.detector = detector
        self.info = bundle_info(detector)
        self.cache = cache
        self.progress = progress
        self.closed = False

    def check_input(self, audio: Audio) -> None:
        if self.closed:
            raise RuntimeError("detector is closed")
        if audio.format != self.info.audio:
            raise ValueError(f"expected {self.info.audio}, got {audio.format}")

    def warm_up(self) -> None:
        """Prepare interpreters before opening an input device."""
        if self.closed:
            raise RuntimeError("detector is closed")
        feature_models(self.detector)

    def predict(self, audio: Audio, *, cancel: Cancellation | None = None) -> BuiltinPrediction:
        self.check_input(audio)
        check_cancelled(cancel)
        samples = audio.samples[:, 0]
        starts = list(self.info.windowing.starts(len(samples)))

        def progress(done, total):
            if self.progress:
                self.progress(done, total)
            check_cancelled(cancel)

        callback = progress if cancel is not None or self.progress else None
        extract = self.cache.read if self.cache else int8_stream
        main, extra = extract(self.detector, samples, starts, callback)
        check_cancelled(cancel)
        return self.from_features(starts, main, extra, cancel=cancel)

    def decisions(self, main, extra, *, trace=False, cancel=None) -> dict[str, Decisions]:
        if self.closed:
            raise RuntimeError("detector is closed")
        features = self.detector.features(main, extra)
        outputs = {}
        for profile in self.info.profiles:
            check_cancelled(cancel)
            outputs[profile] = self.detector.run(features, profile, trace=trace)
        return outputs

    def window(self, start: int, profile: str, result: Decisions, i: int) -> DecisionWindow:
        # Use integer frame boundaries, including an off-grid tail.
        end = start + self.info.windowing.window_frames
        return DecisionWindow(start / SR, end / SR, tuple(round(float(v), 6) for v in result.scores[i]),
                              profile, fired=tuple(result.keys[j] for j in np.flatnonzero(result.fired[i])),
                              onset=bool(result.onset[i]))

    def from_features(self, starts, main, extra, *, cancel=None) -> BuiltinPrediction:
        if len(starts) != len(main) or len(starts) != len(extra):
            raise ValueError("window and feature counts differ")
        outputs = self.decisions(main, extra, trace=True, cancel=cancel)
        native = model_document(self.detector, [s / SR for s in starts], outputs, "pc")
        windows = tuple(self.window(start, profile, result, i) for i, start in enumerate(starts)
                        for profile, result in outputs.items())
        check_cancelled(cancel)
        return BuiltinPrediction(events=episode_events(native), windows=windows, native=native)

    def open_stream(self, *, retain_features: bool = False) -> BuiltinStream:
        from .stream import BuiltinStream
        if self.closed:
            raise RuntimeError("detector is closed")
        return BuiltinStream(self, retain_features=retain_features)

    def close(self) -> None:
        # Interpreters are shared by the bounded feature-model cache.
        self.closed = True


def load_builtin(name: str = DEFAULT_BUNDLE, *, cache: FeatureCache | None = None,
                 progress: Progress | None = None) -> BuiltinDetector:
    return BuiltinDetector(Detector.load(bundle_path(name)), cache=cache, progress=progress)
