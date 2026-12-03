"""rsed.reallife and rsed.review on small hand-made recordings."""
from __future__ import annotations

import json

import numpy as np
import pytest

from rsed.detector import Decisions
from rsed.reallife import RecordingStore, episodes
from rsed.reallife.evaluate import detection_delays, match_verdicts
from rsed.reallife.verdicts import inferred
from rsed.review.server import RecordingsAPI, Reply, VerdictsAPI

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
    (s.root / "rec1" / "model_strix_3.2.json").write_text("{}")
    return s


def test_recordings_api_labels_and_remove_restore(store):
    api = RecordingsAPI(store)
    assert api.get("recordings")[0]["sources"] == ["strix_3.2"]
    with pytest.raises(Reply):
        api.put("labels/rec1", {"slug": "other"})
    api.put("labels/rec1", {"slug": "rec1", "events": [{"hazard": "siren"}]})
    assert api.get("recordings")[0]["events"] == 1
    api.post("remove/rec1", {"reason": "noisy"})
    assert store.slugs() == [] and api.get("removed")[0]["reason"] == "noisy"
    api.post("restore/rec1", None)
    assert store.slugs() == ["rec1"] and store.labels_of("rec1")["slug"] == "rec1"
    with pytest.raises(Reply):
        api.get("labels/../x")


def test_each_detector_gets_its_own_false_alarm_store():
    from rsed.build.false_alarms import store_name
    a, b = RecordingStore.named(store_name("strix_3.2")), RecordingStore.named(store_name("tyto_3.2"))
    assert len({a.root, b.root}) == 2 and len({a.labels, b.labels}) == 2 and len({a.removed_log, b.removed_log}) == 2


def test_verdicts_api_round_trip(tmp_path):
    api = VerdictsAPI(tmp_path / "v.json")
    assert api.get("verdicts") == {}
    api.put("verdicts", {"b": 1, "a": 2})
    assert api.get("verdicts") == {"a": 2, "b": 1}


class _FakeSerial:
    """Replies like the detect firmware: INFO text, RESET, and one window per full 1 s chunk once 2 s are held."""

    def __init__(self, n_sites=2, n_hazards=3, n_features=5):
        import struct
        self.struct, self.buf, self.have = struct, b"", 0
        self.S, self.H, self.D = n_sites, n_hazards, n_features

    def write(self, b):
        st = self.struct
        cmd, n, _ = st.unpack("<III", b[4:16])
        if cmd == 1:
            text = b"detector X\nmodel_ok 1\nhazard 0 a\nhazard 1 b\nhazard 2 c\nsite 0 home\nsite 1 hospital\n"
            self.buf += b"RSIF" + st.pack("<I", len(text)) + text
        elif cmd == 4:
            self.have = 0
            self.buf += b"RSOK"
        else:
            self.have = min(2, self.have + 1)
            if self.have < 2:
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
    wins = b.stream(np.zeros(32000 * 3, np.int16))
    assert len(wins) == 2  # windows end at 2 s and 3 s
    w = wins[0]
    assert w.onset.tolist() == [False, True] and w.fired.tolist() == [[True, False, True]] * 2
    assert w.primary[0].tolist() == [True, False, False] and w.features.tolist() == [0, 1, 2, 3, 4]
    assert (w.mel_us, w.invoke_us, w.detector_us) == (40000, 320000, 50)
