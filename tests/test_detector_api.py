"""Core contract checks using independent adapters with no RSED model files."""
from __future__ import annotations

import subprocess
import sys
from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from rsed.audio import tile_starts
from rsed.sdk import (
    Audio, AudioFormat, Cancellation, Capability, Detection, Detector, DetectorInfo,
    Prediction, Stream, StreamingDetector, TailPolicy, Windowing, WindowScores,
    check_cancelled, predict_once, validate_prediction,
)


class ClickDetector:
    """Minimal event-only detector. No inheritance, profiles, scores or optional methods."""
    info = DetectorInfo("click", "1.0", "fixture-v1", ("click",), AudioFormat(16000))

    def __init__(self):
        self.closed = False

    def predict(self, audio: Audio, *, cancel: Cancellation | None = None) -> Prediction:
        check_cancelled(cancel)
        rate = audio.sample_rate
        return Prediction(tuple(Detection("click", i / rate, (i + 1) / rate)
                                for i in np.flatnonzero(audio.samples[:, 0])))

    def close(self) -> None:
        self.closed = True


def test_minimal_event_only_adapter():
    detector: Detector = ClickDetector()
    assert isinstance(detector, Detector) and not isinstance(detector, StreamingDetector)
    assert not detector.info.capabilities
    samples = np.zeros(16000, dtype=np.int16)
    samples[8000] = 1
    audio = Audio(samples, 16000)
    result = predict_once(detector, audio)
    assert result == Prediction((Detection("click", 0.5, 8001 / 16000),))
    assert detector.closed and samples.flags.writeable
    assert audio.samples.shape == (16000, 1) and not audio.samples.flags.writeable
    assert audio.duration_s == 1 and np.shares_memory(samples, audio.samples)
    assert predict_once(ClickDetector(), Audio(samples[:100], 16000)) == Prediction()


def test_core_import_does_not_load_runtimes():
    subprocess.run([sys.executable, "-c", """
import sys
import rsed.sdk
assert not {'rsed.detector', 'textual', 'serial', 'torch', 'ai_edge_litert', 'tensorflow'} & sys.modules.keys()
"""], check=True)


@pytest.mark.parametrize("samples,rate", [
    (np.zeros(10, dtype=np.float32), 16000), (np.zeros(0, dtype=np.int16), 16000),
    (np.zeros((3, 2, 1), dtype=np.int16), 16000), (np.zeros(10, dtype=np.int16), 0),
])
def test_invalid_audio(samples, rate):
    with pytest.raises((TypeError, ValueError)):
        Audio(samples, rate)


@pytest.mark.parametrize("rate, channels", [(32000, 1), (16000, 2)])
def test_no_silent_resampling_or_channel_loss(rate, channels):
    audio = Audio(np.zeros((4, channels), dtype=np.int16), rate)
    assert audio.format == AudioFormat(rate, channels)
    detector = ClickDetector()
    with pytest.raises(ValueError, match="expected AudioFormat"):
        predict_once(detector, audio)
    assert detector.closed


def test_cancellation_is_checked_before_and_after_prediction_and_closes():
    signal = Event()
    calls = []

    class CancelDuringRun(ClickDetector):
        def predict(self, audio, *, cancel=None):
            assert cancel is signal
            calls.append(1)
            signal.set()
            return Prediction()

    for _ in range(2):
        detector = CancelDuringRun()
        with pytest.raises(InterruptedError):
            predict_once(detector, Audio(np.ones(10, dtype=np.int16), 16000), cancel=signal)
        assert detector.closed
    assert calls == [1]


def test_failure_closes_and_preserves_error():
    class Fault(ClickDetector):
        def predict(self, audio, *, cancel=None):
            raise RuntimeError("backend failure")

    detector = Fault()
    with pytest.raises(RuntimeError, match="backend failure"):
        predict_once(detector, Audio(np.ones(1, dtype=np.int16), 16000))
    assert detector.closed


def test_window_contract_matches_existing_short_and_aligned_tail_behavior():
    plan = Windowing(64000, 32000, TailPolicy.ALIGN_END)
    for frames in (1, 32000, 64000, 64001, 96000, 320000, 320137):
        starts = list(plan.starts(frames))
        assert starts == tile_starts(frames, 64000, 32000)
        assert plan.processed_frames(frames) == starts[-1] + 64000
    assert list(plan.starts(0)) == []
    for tail, short, long in [(TailPolicy.DROP, [], [0, 2]), (TailPolicy.PAD, [0], [0, 2, 4]),
                              (TailPolicy.ALIGN_END, [0], [0, 2, 3])]:
        plan = Windowing(4, 2, tail)
        assert list(plan.starts(3)) == short
        assert list(plan.starts(7)) == long
        assert list(plan.starts(6)) == [0, 2]
    with pytest.raises(ValueError):
        Windowing(10, 0, TailPolicy.PAD)


@pytest.mark.parametrize("kwargs", [
    {"labels": ()}, {"labels": ("x", "x")}, {"profiles": ("",)}, {"fingerprint": " "},
])
def test_invalid_metadata(kwargs):
    with pytest.raises(ValueError):
        replace(ClickDetector.info, **kwargs)


def test_profiles_optional_evidence_and_padded_timestamps():
    info = replace(ClickDetector.info, profiles=("outside",), score_kind="logit",
                   windowing=Windowing(32000, 16000, TailPolicy.ALIGN_END),
                   capabilities=frozenset({Capability.WINDOW_SCORES, Capability.EVIDENCE}))
    hit = Detection("click", 0, 2, "outside", alert_s=2, score=4.5, evidence=("threshold crossed",))
    result = Prediction((hit,), (WindowScores(0, 2, (4.5,), "outside"),))
    validate_prediction(info, result, 16000)
    with pytest.raises(ValueError, match="interval"):
        validate_prediction(info, result, 16000, final=False)
    with pytest.raises(ValueError, match="profile"):
        validate_prediction(info, Prediction((replace(hit, profile="home"),)), 16000)
    with pytest.raises(ValueError, match="count"):
        validate_prediction(info, Prediction(windows=(WindowScores(0, 2, (), "outside"),)), 16000)
    with pytest.raises(ValueError, match="evidence"):
        validate_prediction(replace(info, capabilities=frozenset()), Prediction((hit,)), 16000)


@pytest.mark.parametrize("output, message", [
    (Prediction((Detection("alarm", 0, 1),)), "label"),
    (Prediction((Detection("click", 0, 1.1),)), "interval"),
    (Prediction((Detection("click", 0, 1, alert_s=2),)), "alert"),
    (Prediction(windows=(WindowScores(0, 1, (1.,)),)), "undeclared"),
])
def test_invalid_results(output, message):
    with pytest.raises(ValueError, match=message):
        validate_prediction(ClickDetector.info, output, 16000)


def test_invalid_numeric_output():
    for start, end in [(0, 0), (-1, 1), (2, 1), (0, float("inf"))]:
        with pytest.raises(ValueError):
            Detection("x", start, end)
    with pytest.raises(ValueError):
        Detection("x", 0, 1, score=float("nan"))
    with pytest.raises(ValueError):
        WindowScores(0, 1, (float("inf"),))


class ClickStream:
    """A reference stream reporting one event per nonzero sample in recording time."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.offset = 0
        self.finished = False

    def push(self, audio, *, cancel=None):
        if self.finished:
            raise RuntimeError("reset required")
        check_cancelled(cancel)
        rate = audio.sample_rate
        indices = self.offset + np.flatnonzero(audio.samples[:, 0])
        self.offset += len(audio.samples)
        return Prediction(tuple(Detection("click", i / rate, (i + 1) / rate) for i in indices))

    def finish(self, *, cancel=None):
        check_cancelled(cancel)
        self.finished = True
        return Prediction()

    def close(self):
        self.finished = True


class LiveClicks(ClickDetector):
    info = replace(ClickDetector.info, capabilities=frozenset({Capability.STREAMING}))

    def open_stream(self) -> Stream:
        return ClickStream()


def test_optional_stream_independent_chunks_reset_and_finish():
    detector = LiveClicks()
    assert isinstance(detector, StreamingDetector)
    samples = np.array([1, 0, 2, 3, 0, 0, 1], dtype=np.int16)
    stream = detector.open_stream()
    events = []
    for chunk in np.split(samples, [1, 4]):
        events.extend(stream.push(Audio(chunk, 16000)).events)
    events.extend(stream.finish().events)
    whole = Audio(samples, 16000)
    assert tuple(events) == detector.predict(whole).events
    with pytest.raises(RuntimeError, match="reset"):
        stream.push(whole)
    stream.reset()
    signal = Event()
    signal.set()
    with pytest.raises(InterruptedError):
        stream.push(whole, cancel=signal)
    stream.reset()
    assert stream.push(whole) == detector.predict(whole)
    stream.close()
    detector.close()


def test_streaming_declaration_requires_stream_factory():
    detector = ClickDetector()
    detector.info = LiveClicks.info
    with pytest.raises(TypeError, match="open_stream"):
        predict_once(detector, Audio(np.ones(1, dtype=np.int16), 16000))
    assert detector.closed
