"""Compare the SDK, command line, queue and live results with the frozen detector references."""
from contextlib import closing
import json
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from rsed.adapters import BuiltinDetector, load_builtin
from rsed.audio import load_audio, to_int16
from rsed.detector import DEFAULT_BUNDLE, bundle_names
from rsed.reallife.board import check_board
from rsed.reallife.run import predict_document, run
from rsed.recordings import RecordingStore, SR, write_json
from rsed.recordings.results import episode_events, validate_result
from rsed.sdk import (
    Audio, AudioFormat, Detection, DetectorInfo, Prediction, StreamingDetector,
    predict_once, validate_prediction,
)
from rsed.tui.batch import Queue, Runner
from rsed.tui.services import SAMPLE

FIXTURES = Path(__file__).parent / "golden" / "detector_samples.npz"


@pytest.mark.parametrize("model", bundle_names())
def test_sdk_and_stream_match_native_references(model, monkeypatch):
    # Replay frozen int8 features to exercise all decision rules without loading LiteRT.
    with closing(load_builtin(model)) as adapter, np.load(FIXTURES) as data:
        assert isinstance(adapter, StreamingDetector)
        assert adapter.info.id == model and adapter.info.version in model
        with closing(adapter.open_stream()) as stream:
            for case, size in (("short", SR), ("glass", 10 * SR), ("tail", 10 * SR - 137)):
                stream.reset()
                key = model + "/" + case
                expected = json.loads(str(data[key + "/document"]))
                main, extra = data[key + "/main"], data[key + "/extra"]
                indices = iter(range(len(main)))
                starts = list(adapter.info.windowing.starts(size))

                def extract(det, pcm, offsets, progress):
                    assert offsets == starts
                    return main, extra

                def step(det, pcm, offsets):
                    i = next(indices)
                    assert offsets == [0]
                    np.testing.assert_array_equal(pcm, samples[starts[i]:starts[i] + 2 * SR])
                    return main[i:i + 1], extra[i:i + 1]

                monkeypatch.setattr("rsed.adapters.builtin.int8_stream", extract)
                monkeypatch.setattr("rsed.adapters.stream.int8_stream", step)
                samples = np.arange(size, dtype=np.int16)
                whole = adapter.predict(Audio(samples, SR))
                validate_prediction(adapter.info, whole, size)
                assert whole.events == episode_events(expected)
                chunks = [stream.push(Audio(part, SR)) for part in np.array_split(samples, 7)]
                chunks.append(stream.finish())
                assert next(indices, None) is None
                assert set(e for part in chunks for e in part.events) == set(whole.events)
                assert sum(len(part.events) for part in chunks) == len(whole.events)
                streamed = [w for part in chunks for w in part.windows]
                assert len(streamed) == len(whole.windows) == len(starts) * len(adapter.info.profiles)
                for i, (a, b) in enumerate(zip(streamed, whole.windows)):
                    j = i // len(adapter.info.profiles)
                    assert a.profile == b.profile
                    assert a.start_s == b.start_s == expected["window_starts"][j]
                    assert a.end_s == b.end_s
                    decisions = expected["decisions"][a.profile]
                    assert a.onset == b.onset == bool(decisions["onset"][j])
                    assert a.fired == b.fired == tuple(k for k, v in zip(adapter.info.labels,
                                                                         decisions["fired"][j]) if v)
                    for w in (a, b):
                        np.testing.assert_allclose(w.values, expected["scores_by_set"][w.profile][j], atol=3e-6, rtol=0)


def test_detector_cancellation_close_and_reset(tmp_path):
    adapter = load_builtin()
    stream = adapter.open_stream(retain_features=True)
    audio = Audio(np.zeros(2, np.int16), SR)
    signal = Event()
    signal.set()
    with pytest.raises(InterruptedError):
        stream.push(audio, cancel=signal)
    with pytest.raises(RuntimeError, match="reset"):
        stream.finish()
    stream.reset()
    assert stream.finish() == Prediction()
    with pytest.raises(RuntimeError, match="reset"):
        stream.push(audio)
    stream.close()
    stream.close()
    with pytest.raises(RuntimeError, match="closed"):
        stream.reset()
    with pytest.raises(InterruptedError):
        predict_once(adapter, audio, cancel=signal)
    assert adapter.closed
    store = RecordingStore("test", tmp_path, tmp_path)
    with pytest.raises(InterruptedError):
        run(store, "test", DEFAULT_BUNDLE, pcm=audio.samples[:, 0], cancel=signal)
    assert not store.model_file("test", DEFAULT_BUNDLE).exists()


def test_queue_calls_sdk_and_preserves_cache(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("test", tmp_path / "recordings", tmp_path / "labels")
    audio = to_int16(load_audio(SAMPLE))
    write_json(store.path("test") / "meta.json", {"duration": len(audio) / SR})
    np.save(store.path("test") / "pcm.npy", audio)
    calls = []
    original = BuiltinDetector.predict

    def predict(self, pcm, **kwargs):
        calls.append(self)
        return original(self, pcm, **kwargs)

    monkeypatch.setattr(BuiltinDetector, "predict", predict)
    queue = Queue(store)
    queue.add(["test"], DEFAULT_BUNDLE, False)
    Runner(queue, "", Event(), {"test": 10.}, lambda *_: None).run(queue.tasks)
    assert queue.tasks[0].state == "Done", queue.tasks[0].error
    doc = json.loads(store.model_file("test", DEFAULT_BUNDLE).read_text())
    validate_result(doc, "test", len(audio) / SR)
    assert doc["events"][0]["alert_s"] == 6
    cached = run(store, "test", DEFAULT_BUNDLE, extract=False)
    assert cached.pop("performance")["cache_hit"] == 1
    assert doc.pop("performance")["cache_hit"] == 0
    assert cached == doc
    assert len(calls) == 2 and all(c.closed for c in calls)


def test_recording_service_accepts_event_only_detector():
    class Pulses:
        info = DetectorInfo("pulse", "1", "abc", ("pulse",), AudioFormat(16000))
        closed = False

        def predict(self, audio, *, cancel=None):
            return Prediction((Detection("pulse", 0, 0.5),))

        def close(self):
            self.closed = True

    detector = Pulses()
    result = predict_document(detector, Audio(np.zeros(16000, np.int16), 16000), "x", runtime="NumPy", hardware="CPU")
    validate_result(result, "x", 1)
    assert detector.closed and result["events"][0]["label"] == "pulse"


def test_multi_label_alert_and_board_identity():
    with closing(load_builtin()) as adapter:
        events = episode_events({"episodes": {"home": [
            {"t_on": 2, "span": [0, 4], "hazards": ["alarm", "siren"]}]}})
        assert events == (Detection("alarm", 0, 4, "home", 2), Detection("siren", 0, 4, "home", 2))
        detector = adapter.detector
        sha = detector.spec.files_sha256[detector.spec.feature_model]
        valid = dict(bundle_sha256=adapter.info.fingerprint, feature_model_sha256=sha, model_sha256=sha,
                     model_ok="1", hazards=detector.keys, sites=list(adapter.info.profiles))

        class Board:
            def info(self):
                return values

        values = valid
        assert check_board(Board(), detector) == valid
        for field in valid:
            values = {**valid, field: "mismatch"}
            with pytest.raises(RuntimeError):
                check_board(Board(), detector)


def test_off_grid_alert_stays_within_recording():
    # Floating addition goes one representable value past this frame boundary.
    end = 66067 / SR
    start = (66067 - 2 * SR) / SR
    assert start + 2 > end
    event, = episode_events({"episodes": {"home": [
        {"span": [start, start + 2], "t_on": start + 2, "hazards": ["alarm"]}]}})
    assert event.end_s == event.alert_s == end


def test_stream_rejects_cache_for_different_audio(tmp_path, monkeypatch):
    store = RecordingStore("test", tmp_path, tmp_path)
    store.path("other").mkdir()
    np.save(store.path("other") / "pcm.npy", np.ones(SR, dtype=np.int16))
    with closing(load_builtin()) as adapter, closing(adapter.open_stream(retain_features=True)) as stream:
        with np.load(FIXTURES) as data:
            pair = tuple(data[f"{DEFAULT_BUNDLE}/short/{key}"] for key in ("main", "extra"))
        monkeypatch.setattr("rsed.adapters.stream.int8_stream", lambda *_: pair)
        stream.push(Audio(np.zeros(SR, dtype=np.int16), SR))
        stream.finish()
        with pytest.raises(ValueError, match="differs"):
            stream.save_cache(store, "other", DEFAULT_BUNDLE)
        assert not store.features_file("other", DEFAULT_BUNDLE).exists()
