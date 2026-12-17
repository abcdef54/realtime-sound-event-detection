"""Structural contracts for detector adapters. No model loader or runtime imports."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from itertools import chain
from math import isfinite
from typing import Protocol, runtime_checkable

from .audio import Audio, AudioFormat, Windowing


class Capability(Enum):
    STREAMING = "streaming"
    WINDOW_SCORES = "window_scores"
    EVIDENCE = "evidence"
    CALIBRATION = "calibration"
    EMBEDDED = "embedded"


@dataclass(frozen=True)
class DetectorInfo:
    id: str
    version: str
    fingerprint: str
    labels: tuple[str, ...]
    audio: AudioFormat
    profiles: tuple[str, ...] = ()
    score_kind: str = "raw"
    windowing: Windowing | None = None
    capabilities: frozenset[Capability] = frozenset()

    def __post_init__(self) -> None:
        if not all(s.strip() for s in (self.id, self.version, self.fingerprint)):
            raise ValueError("detector identity must be nonempty")
        if not self.score_kind.strip():
            raise ValueError("empty score kind")
        if not isinstance(self.audio, AudioFormat):
            raise TypeError("expected AudioFormat")
        if self.windowing is not None and not isinstance(self.windowing, Windowing):
            raise TypeError("expected Windowing")
        if not self.labels:
            raise ValueError("at least one label is required")
        for names in (self.labels, self.profiles):
            if not isinstance(names, tuple):
                raise TypeError("labels and profiles must be tuples")
            if len(set(names)) != len(names) or any(not name.strip() for name in names):
                raise ValueError("labels and profiles must be unique and nonempty")
        if not isinstance(self.capabilities, frozenset):
            raise TypeError("capabilities must be a frozenset")
        if not all(isinstance(c, Capability) for c in self.capabilities):
            raise ValueError("unknown detector capability")


def _interval(start: float, end: float) -> None:
    if not (isfinite(start) and isfinite(end) and 0 <= start < end):
        raise ValueError("expected a finite, nonempty interval in seconds")


@dataclass(frozen=True)
class Detection:
    """One label over [start_s, end_s). Alert time may differ from event start."""
    label: str
    start_s: float
    end_s: float
    profile: str | None = None
    alert_s: float | None = None
    score: float | None = None
    evidence: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _interval(self.start_s, self.end_s)
        if self.alert_s is not None and (not isfinite(self.alert_s) or self.alert_s < 0):
            raise ValueError("invalid alert time")
        if self.score is not None and not isfinite(self.score):
            raise ValueError("non-finite event score")


@dataclass(frozen=True)
class WindowScores:
    """Scores in DetectorInfo.labels order for one interval and profile."""
    start_s: float
    end_s: float
    values: tuple[float, ...]
    profile: str | None = None

    def __post_init__(self) -> None:
        _interval(self.start_s, self.end_s)
        if not all(map(isfinite, self.values)):
            raise ValueError("non-finite window score")


@dataclass(frozen=True)
class Prediction:
    events: tuple[Detection, ...] = ()
    windows: tuple[WindowScores, ...] = ()


class Cancellation(Protocol):
    """Satisfied by threading.Event. The caller owns the signal."""
    def is_set(self) -> bool: ...


def check_cancelled(cancel: Cancellation | None) -> None:
    if cancel is not None and cancel.is_set():
        raise InterruptedError("detection cancelled")


@runtime_checkable
class Detector(Protocol):
    @property
    def info(self) -> DetectorInfo: ...

    def predict(self, audio: Audio, *, cancel: Cancellation | None = None) -> Prediction:
        """Run one independent recording, checking for cancellation between batches."""
        ...

    def close(self) -> None:
        """Release owned resources. Repeated calls are harmless."""
        ...


class Stream(Protocol):
    """A single recording. Each update contains only newly finalized outputs."""
    def push(self, audio: Audio, *, cancel: Cancellation | None = None) -> Prediction: ...
    def finish(self, *, cancel: Cancellation | None = None) -> Prediction: ...
    def reset(self) -> None: ...
    def close(self) -> None: ...


@runtime_checkable
class StreamingDetector(Detector, Protocol):
    def open_stream(self) -> Stream: ...


def validate_prediction(info: DetectorInfo, result: Prediction, frames: int, *, final: bool = True) -> None:
    """Validate one final recording or the stream prefix processed so far."""
    if not isinstance(result, Prediction):
        raise TypeError("predict must return a Prediction")
    if not all(isinstance(e, Detection) for e in result.events):
        raise TypeError("events must contain Detection objects")
    if not all(isinstance(w, WindowScores) for w in result.windows):
        raise TypeError("windows must contain WindowScores objects")
    if result.windows and Capability.WINDOW_SCORES not in info.capabilities:
        raise ValueError("undeclared window scores")
    limit = info.windowing.processed_frames(frames, final=final) if info.windowing else frames
    seconds = limit / info.audio.sample_rate
    for item in chain(result.events, result.windows):
        if item.profile not in (info.profiles or (None,)):
            raise ValueError(f"unknown profile {item.profile!r}")
        if item.end_s > seconds:
            raise ValueError("interval exceeds processed audio")
    if info.score_kind == "probability":
        values = chain((event.score for event in result.events if event.score is not None),
                       (score for window in result.windows for score in window.values))
        if any(not 0 <= value <= 1 for value in values):
            raise ValueError("probability must be in [0, 1]")
    for event in result.events:
        if event.label not in info.labels:
            raise ValueError(f"unknown label {event.label!r}")
        if event.alert_s is not None and event.alert_s > seconds:
            raise ValueError("alert exceeds processed audio")
        if event.evidence and Capability.EVIDENCE not in info.capabilities:
            raise ValueError("undeclared decision evidence")
    for window in result.windows:
        if len(window.values) != len(info.labels):
            raise ValueError("window score count does not match labels")


def predict_once(detector: Detector, audio: Audio, *, cancel: Cancellation | None = None) -> Prediction:
    """Own one detector for one file, validate its output and always close it."""
    try:
        check_cancelled(cancel)
        info = detector.info
        if audio.format != info.audio:
            raise ValueError(f"expected {info.audio}, got {audio.format}")
        if Capability.STREAMING in info.capabilities and not isinstance(detector, StreamingDetector):
            raise TypeError("streaming requires open_stream")
        result = detector.predict(audio, cancel=cancel)
        check_cancelled(cancel)
        validate_prediction(info, result, len(audio.samples))
        return result
    finally:
        detector.close()
