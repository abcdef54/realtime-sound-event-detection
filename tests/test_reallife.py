"""rsed.reallife and rsed.review on small hand-made recordings."""
from __future__ import annotations

import json

import numpy as np
import pytest

from rsed.detector import Decisions
from rsed.recordings import RecordingStore, episodes
from rsed.reallife.evaluate import detection_delays, match_verdicts
from rsed.reallife.verdicts import inferred
from rsed.review.server import RecordingsAPI, Reply

KEYS = ["alarm", "siren", "scream"]


def _decisions(fired, onset):
    fired = np.array(fired, bool)
    return Decisions(KEYS, np.zeros(fired.shape, np.float32), fired, fired, np.array(onset, bool))


def test_episodes_follow_onsets_while_some_hazard_fires():
    d = _decisions([[1, 0, 0], [0, 1, 0], [0, 0, 0], [0, 0, 1]], [1, 0, 0, 1])
    eps = episodes(d, [0.0, 1.0, 2.0, 3.0], 2.0)
    assert eps == [{"i0": 0, "i1": 1, "t_on": 2.0, "span": [0.0, 3.0], "hazards": ["alarm", "siren"]},
                   {"i0": 3, "i1": 3, "t_on": 5.0, "span": [3.0, 5.0], "hazards": ["scream"]}]


def _doc(fired, scores):
    return {"hazards": KEYS, "window_seconds": 2.0, "window_starts": [0.0, 1.0, 2.0, 3.0],
            "decisions": {"home": {"fired": fired}}, "scores_by_set": {"home": scores}}


def test_detection_delay_class_aware_any_and_swap_pair():
    fired = [[0, 0, 0], [0, 1, 0], [1, 0, 0], [0, 0, 0]]
    low = [[0.0] * 3] * 4
    d = detection_delays(_doc(fired, low), "home", "alarm", 1.5, 2.5)
    assert d == {"aware": 2.5, "any": 1.5}  # window 2 (alarm) ends at 4.0; window 1 (siren) ends at 3.0
    high = [[0.0] * 3, [0.95, 0, 0], [0.0] * 3, [0.0] * 3]  # alarm scores high in the siren window: counts
    assert detection_delays(_doc(fired, high), "home", "alarm", 1.5, 2.5)["aware"] == 1.5


def test_verdicts_match_by_key_then_by_time_and_hazard():
    eps = [{"t_on": 4.0, "span": [2.0, 5.0], "hazards": ["siren"]}, {"t_on": 9.0, "span": [7.0, 10.0], "hazards": ["explosion"]}]
    verdicts = {"home@4.00": {"verdict": "ok"}, "home@8.00": {"verdict": "bad", "time": 8.0, "hazards": ["fireworks"]},
                "hospital@9.00": {"verdict": "ok", "time": 9.0, "hazards": ["explosion"]}}
    assert match_verdicts("home", eps, verdicts, {"fireworks": "explosion"}) == ["ok", "bad"]


def test_inferred_verdict():
    ep = {"span": [10.0, 12.0], "hazards": ["siren"]}
    assert inferred(ep, [{"start": 11.0, "end": 15.0, "hazard": "alarm"}]) == "ok"
    assert inferred(ep, [{"start": 11.0, "end": 15.0, "hazard": "dog_bark"}]) == "other_class"
    assert inferred(ep, [{"start": 20.0, "end": 25.0, "hazard": "siren"}]) == "bad"


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = RecordingStore.named("rl")
    (s.root / "rec1").mkdir(parents=True)
    (s.root / "rec1" / "meta.json").write_text(json.dumps(
        {"slug": "rec1", "title": "t", "duration": 3.0, "parts": [], "source_file": "data/x.wav"}))
    s.predictions("rec1").mkdir()
    s.model_file("rec1", "strix_3.2").write_text("{}")
    return s


def test_review_prefers_strix40_when_available(store):
    store.model_file("rec1", "strix_4.0").write_text("{}")
    assert RecordingsAPI(store).get("recordings")[0]["sources"] == ["strix_4.0", "strix_3.2"]


def test_recordings_api_labels(store):
    api = RecordingsAPI(store)
    assert api.get("recordings")[0]["sources"] == ["strix_3.2"]
    with pytest.raises(Reply):
        api.put("labels/rec1", {"slug": "other"})
    with pytest.raises(Reply):
        api.put("labels/rec2", {"slug": "rec2"})  # not a prepared recording
    api.put("labels/rec1", {"slug": "rec1", "events": [{"hazard": "siren"}]})
    assert api.get("recordings")[0]["events"] == 1 and store.labels_of("rec1")["slug"] == "rec1"
    with pytest.raises(Reply):
        api.get("labels/../x")


def test_each_detector_gets_its_own_false_alarm_store():
    from rsed.build.false_alarms import store_name
    a, b = RecordingStore.named(store_name("strix_3.2")), RecordingStore.named(store_name("tyto_3.2"))
    assert len({a.root, b.root}) == 2 and len({a.labels, b.labels}) == 2


class _FakeSerial:
    """Replies like the detect firmware: INFO text, RESET, one window per chunk once 2 s are held, and the
    MEL / MODEL diagnostics (here: the first bytes of the request, negated)."""

    timeout = 1.0

    def __init__(self, n_sites=2, n_hazards=3, n_features=5):
        import struct
        self.struct, self.buf, self.have = struct, b"", 0
        self.S, self.H, self.D = n_sites, n_hazards, n_features
        self.chunks = []

    def write(self, b):
        st = self.struct
        cmd, n, _ = st.unpack("<III", b[4:16])
        if cmd == 1:
            text = b"detector X\nmodel_ok 1\nhazard 0 a\nhazard 1 b\nhazard 2 c\nsite 0 home\nsite 1 hospital\n"
            self.buf += b"RSIF" + st.pack("<I", len(text)) + text
        elif cmd == 4:
            self.have = 0
            self.chunks.clear()
            self.buf += b"RSOK"
        elif cmd in (6, 7):
            body = (-np.frombuffer(b[16:16 + (2 * n if cmd == 6 else n)], "<i2" if cmd == 6 else np.int8)[:4]).astype(np.int8)
            self.buf += (b"RSIN" if cmd == 6 else b"RSMO") + st.pack("<I", len(body)) + body.tobytes()
        else:
            assert 0 < n <= 32000 and len(b) == 16 + 2 * n
            self.chunks.append(np.frombuffer(b[16:], "<i2"))
            self.have += n
            if self.have < 64000:
                self.buf += b"RSDT" + st.pack("<I", 0)
                return
            out = b"RSDT" + st.pack("<IIIII", 1, 40000, 320000, 50, self.S)
            for s in range(self.S):
                out += st.pack("<IIII", s, 0b101, 0b001, self.H) + np.arange(self.H, dtype="<f4").tobytes()
            self.buf += out + st.pack("<I", self.D) + np.arange(self.D, dtype=np.int8).tobytes()

    def read(self, n):
        b, self.buf = self.buf[:n], self.buf[n:]
        return b


def test_board_client_decodes_info_and_windows():
    from rsed.runtime.board import DetectBoard
    b = DetectBoard.__new__(DetectBoard)
    b.s = _FakeSerial()
    info = b.info()
    assert info["hazards"] == ["a", "b", "c"] and info["sites"] == ["home", "hospital"] and info["model_ok"] == "1"
    updates = []
    wins = b.stream(np.zeros(32000 * 3, np.int16), progress=lambda n, total: updates.append((n, total)))
    assert updates == [(32000, 96000), (64000, 96000), (96000, 96000)]
    assert len(wins) == 2  # windows end at 2 s and 3 s
    w = wins[0]
    assert w.onset.tolist() == [False, True] and w.fired.tolist() == [[True, False, True]] * 2
    assert w.primary[0].tolist() == [True, False, False] and w.features.tolist() == [0, 1, 2, 3, 4]
    assert (w.mel_us, w.invoke_us, w.detector_us) == (40000, 320000, 50)
    assert b.mel_input(np.array([1, 2, 3, 4, 5], np.int16)).tolist() == [-1, -2, -3, -4]
    assert b.model(np.array([5, 6, 7, 8, 9], np.int8)).tolist() == [-5, -6, -7, -8]


@pytest.mark.parametrize("samples", [1, 32000, 63422, 63999, 64000, 64100, 96000])
def test_board_replay_pads_only_short_recordings(tmp_path, monkeypatch, samples):
    from rsed.reallife.board import run_board
    from rsed.runtime.board import DetectBoard

    run, store, det, _, _ = _feature_cache(tmp_path, monkeypatch)
    path = store.path("clip") / "pcm.npy"
    pcm = np.arange(samples, dtype=np.int16)
    np.save(path, pcm)
    before = path.read_bytes()
    pc = run.run(store, "clip", det, "m")
    board = DetectBoard.__new__(DetectBoard)
    board.s = _FakeSerial(len(det.spec.sites), len(det.keys), det.layout.width)
    doc = run_board(store, "clip", det, "m", board)

    sent = np.concatenate(board.s.chunks)
    assert len(sent) == max(samples, 64000)
    np.testing.assert_array_equal(sent[:samples], pcm)
    assert not sent[samples:].any()
    assert doc["window_starts"] == pc["window_starts"]
    assert doc["board"]["comparison"]["windows"] == (1 if samples <= 64000 else 2)
    assert path.read_bytes() == before


@pytest.mark.parametrize("wrong", [False, True])
def test_fast_features_are_checked_against_tflite_micro(monkeypatch, wrong):
    from importlib import import_module

    from rsed.detector import Detector, bundle_path
    run = import_module("rsed.reallife.run")
    seen = {}

    class Model:
        def __init__(self, name):
            self.name = name

        def stream(self, pcm, starts, win, progress=None):
            seen[self.name] = len(starts)
            main = np.array([[pcm[s]] for s in starts], np.int8)
            return main + (wrong and self.name == "tflm"), np.zeros((len(starts), 1), np.int8)

    monkeypatch.setattr(import_module("rsed.adapters.features"), "_models", lambda tflite, metadata: (Model("ref"), Model("tflm")))
    det = Detector.load(bundle_path("tyto_3.5"))
    pcm = np.repeat(np.arange(100, dtype=np.int16), 10)
    starts = list(range(0, 1000, 5))
    if wrong:
        with pytest.raises(RuntimeError, match="differ from TFLite Micro"):
            run.int8_stream(det, pcm, starts)
    else:
        assert run.int8_stream(det, pcm, starts)[0][:, 0].tolist() == [s // 10 for s in starts]
    assert seen == {"ref": 200, "tflm": 2}  # every window fast, 1 % again under TFLite Micro


def test_a_verdict_is_not_reused_for_a_duplicate_episode_key():
    eps = [{"t_on": 4.0, "span": [2.0, 5.0], "hazards": ["siren"]}] * 2
    assert match_verdicts("home", eps, {"home@4.00": {"verdict": "ok"}}, {}) == ["ok", None]


def _feature_cache(tmp_path, monkeypatch):
    """A one-recording store with 5 s of audio and the Tyto 3.5 detector; int8_stream returns constant features."""
    from importlib import import_module

    from rsed.detector import Detector, bundle_path
    from rsed.detector.spec import sha256
    run = import_module("rsed.reallife.run")
    store = RecordingStore("t", tmp_path / "rec", tmp_path / "labels")
    store.path("clip").mkdir(parents=True)
    np.save(store.path("clip") / "pcm.npy", np.zeros(5 * 32000, np.int16))
    det = Detector.load(bundle_path("tyto_3.5"))
    calls = []

    def fake_stream(det_, audio, starts, progress=None):
        calls.append(len(starts))
        return (np.ones((len(starts), det.layout.n_main), np.int8),
                np.ones((len(starts), det.layout.width - det.layout.n_main), np.int8))
    monkeypatch.setattr(import_module("rsed.adapters.features"), "int8_stream", fake_stream)
    return run, store, det, sha256(det.bundle / det.spec.feature_model), calls


def test_legacy_feature_cache_is_read_only_until_reextraction(tmp_path, monkeypatch):
    run, store, det, sha, calls = _feature_cache(tmp_path, monkeypatch)
    path = store.path("clip") / "features_m.npz"
    n = len(run.tile_starts(5 * 32000, int(det.spec.window_seconds * 32000), int(det.spec.hop_seconds * 32000)))
    main = np.full((n, det.layout.n_main), 7, np.int8)
    extra = np.full((n, det.layout.width - det.layout.n_main), 7, np.int8)
    np.savez(path, main=main, extra=extra, feature_model_sha256=np.array(sha))  # the format before cache keys
    got = run.features(store, "clip", det, "m", extract=False)
    assert calls == [] and (got[0] == 7).all() and (got[1] == 7).all()
    with np.load(path) as z:
        assert "cache_key" not in z.files
    assert run.features(store, "clip", det, "m", extract=False)[0].shape == main.shape and calls == []
    np.savez(path, main=main[:-1], extra=extra[:-1], feature_model_sha256=np.array(sha))  # other windows
    with pytest.raises(FileNotFoundError):
        run.features(store, "clip", det, "m", extract=False)
    np.savez(path, main=main, extra=extra, feature_model_sha256=np.array(sha))
    before = path.read_bytes()
    assert (run.features(store, "clip", det, "m")[0] == 1).all() and calls == [n]
    assert path.read_bytes() == before and store.features_file("clip", "m").exists()


@pytest.mark.parametrize("damage", ["empty", "truncated"])
def test_a_corrupt_feature_cache_is_recomputed(tmp_path, monkeypatch, damage):
    run, store, det, sha, calls = _feature_cache(tmp_path, monkeypatch)
    path = store.features_file("clip", "m")
    run.features(store, "clip", det, "m")
    data = path.read_bytes()
    path.write_bytes(b"" if damage == "empty" else data[:len(data) // 2])
    assert (run.features(store, "clip", det, "m")[0] == 1).all() and len(calls) == 2
    assert run.features(store, "clip", det, "m", extract=False)[0].shape[0] == calls[0]  # rewritten whole
    assert sorted(p.name for p in path.parent.iterdir()) == ["features_c_m.npz", "pcm.npy"]  # no temporary left
