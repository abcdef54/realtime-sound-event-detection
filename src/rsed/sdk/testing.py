"""Reusable API v1 conformance checks. The caller owns the detector."""
from __future__ import annotations

from contextlib import closing
from time import perf_counter
import sys

import numpy as np

from .audio import Audio
from .contracts import Capability, Detector, Prediction, StreamingDetector, validate_prediction


def _peak_bytes():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("rest", ctypes.c_size_t * 7)]

        values = Counters()
        values.size = ctypes.sizeof(values)
        if not ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(-1), ctypes.byref(values), values.size):
            raise ctypes.WinError()
        return values.peak
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def _compare(expected, actual):
    def ordered(items):
        return sorted(items, key=lambda x: (x.start_s, x.end_s, x.profile or "", getattr(x, "label", "")))

    if ordered(expected.events) != ordered(actual.events):
        raise ValueError("stream events differ from file inference")
    if len(actual.windows) != len(expected.windows):
        raise ValueError("stream window count differs from file inference")
    for a, b in zip(ordered(expected.windows), ordered(actual.windows)):
        if (a.start_s, a.end_s, a.profile) != (b.start_s, b.end_s, b.profile) or not np.allclose(
                a.values, b.values, atol=1e-6, rtol=1e-6):
            raise ValueError("stream window scores or timestamps differ from file inference")


def _stream(detector, audio, reference):
    if not isinstance(detector, StreamingDetector):
        raise TypeError("streaming requires open_stream")
    with closing(detector.open_stream()) as stream:
        stream.push(Audio(audio.samples[:1], audio.sample_rate))
        for step in (len(audio.samples) // 7 + 1, len(audio.samples)):
            stream.reset()
            events, windows = [], []
            for i in range(0, len(audio.samples), step):
                chunk = Audio(audio.samples[i:i + step], audio.sample_rate)
                update = stream.push(chunk)
                validate_prediction(detector.info, update, i + len(chunk.samples), final=False)
                events.extend(update.events)
                windows.extend(update.windows)
            tail = stream.finish()
            validate_prediction(detector.info, tail, len(audio.samples))
            _compare(reference, Prediction(tuple(events) + tail.events, tuple(windows) + tail.windows))


def check_detector(detector: Detector, *, labels=None) -> dict:
    """Exercise short, silent and irregular recordings. Supply independent expected class IDs in score order."""
    info = detector.info
    if labels is not None and tuple(labels) != info.labels:
        raise ValueError("label order differs from expected labels")
    rate, channels = info.audio.sample_rate, info.audio.channels
    plan = info.windowing
    length = plan.window_frames + plan.hop_frames + 1 if plan else rate + 1
    if length * channels > 32_000_000:
        raise ValueError("validation audio exceeds 32 million samples")
    for wrong in (Audio(np.zeros((1, channels), np.int16), rate + 1),
                  Audio(np.zeros((1, channels + 1), np.int16), rate)):
        try:
            detector.predict(wrong, cancel=None)
        except (ValueError, TypeError):
            continue
        raise ValueError(f"adapter accepted wrong audio format {wrong.format}")

    stream = Capability.STREAMING in info.capabilities
    for size in (1, plan.window_frames if plan else rate, length):
        samples = np.zeros((size, channels), np.int16)
        if size == length:
            samples[::31] = 24576
            samples[1::43] = -20480
        audio = Audio(samples, rate)
        start = perf_counter()
        prediction = detector.predict(audio, cancel=None)
        elapsed = perf_counter() - start
        validate_prediction(info, prediction, size)
        if plan and Capability.WINDOW_SCORES in info.capabilities:
            expected = sorted((offset / rate, (offset + plan.window_frames) / rate, profile)
                              for offset in plan.starts(size) for profile in info.profiles or (None,))
            actual = sorted((w.start_s, w.end_s, w.profile) for w in prediction.windows)
            if actual != expected:
                raise ValueError("window timestamps or profiles differ from the declared plan")
        if stream:
            _stream(detector, audio, prediction)
    return dict(id=info.id, labels=list(info.labels), streaming_checked=stream,
                duration_s=audio.duration_s, latency_ms=elapsed * 1000,
                real_time_factor=elapsed / audio.duration_s, peak_rss_bytes=_peak_bytes(),
                events=len(prediction.events), windows=len(prediction.windows))
