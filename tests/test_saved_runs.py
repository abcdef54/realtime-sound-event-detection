"""Portable runs use the recording clock and can coexist with old Strix files."""
import asyncio
import csv
import json

import numpy as np
import pytest

from rsed.cli import main
from rsed.recordings import RecordingStore, SR, write_json
from rsed.recordings.results import import_result, read_result, result_document, saved_results
from rsed.sdk import AudioFormat, Detection, DetectorInfo, Prediction, WindowScores


@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = RecordingStore.named("demo")
    folder = store.path("bird")
    write_json(folder / "meta.json", {"duration": 20, "slug": "bird"})
    np.save(folder / "pcm.npy", np.zeros(SR * 20, dtype=np.int16))
    write_json(store.model_file("bird", "strix_3.2"), {
        "model": "Strix 3.2 (int8)", "episodes": {"home": [
            {"span": [3, 6], "t_on": 5, "hazards": ["alarm", "siren"]}]}})
    info = DetectorInfo("outside", "7", "weights-1234", ("chirp",), AudioFormat(16000), score_kind="logit")
    prediction = Prediction((Detection("chirp", 11, 12, score=-1.75, evidence=("reason",)),
                             Detection("chirp", 11, 13, alert_s=11)), (WindowScores(11, 12, (-2.,)),))
    doc = result_document(info, prediction, "bird", 20, runtime="Custom", hardware="CPU")
    doc["future"] = {"extra": True}
    source = tmp_path / "tín hiệu.json"
    write_json(source, doc)
    return store, source, doc


def test_import_and_export_without_detector(library, tmp_path):
    store, source, data = library
    old = store.model_file("bird", "strix_3.2")
    before = old.read_bytes()
    main(["real-life", "import-results", "bird", str(source), "--store", "demo"])
    path = import_result(store, "bird", source)
    assert list(saved_results(store, "bird")) == [old, path]
    assert read_result(path, "bird", 20) == data
    assert store.models("bird") == ["strix_3.2"]
    for item in (old, path):
        out = tmp_path / (item.stem + ".csv")
        main(["real-life", "export-results", "bird", str(item), "--store", "demo", "--out", str(out)])
        with out.open(encoding="utf-8-sig") as f:
            a, b = csv.DictReader(f)
        if item == old:
            assert (a["start_s"], a["end_s"], a["alert_s"]) == ("3", "6", "5")
            assert [a["label"], b["label"]] == ["alarm", "siren"]
        else:
            assert (a["score"], a["score_kind"], a["evidence"]) == ("-1.75", "logit", "reason")
            assert b["end_s"] == "13"
    assert before == old.read_bytes()


@pytest.mark.parametrize("field, value, reason", [
    ("label", "unknown", "unknown class"), ("start_s", -1, "start_s"), ("start_s", 12, "start_s"),
    ("end_s", 21, "end_s"), ("alert_s", float("inf"), "finite"), ("score", float("nan"), "finite"),
    ("profile", "unknown", "profile"), ("end_s", "12", "number"),
])
def test_bad_event_never_saved(library, field, value, reason):
    store, source, data = library
    data["events"][0][field] = value
    write_json(source, data)
    with pytest.raises(ValueError, match=reason):
        import_result(store, "bird", source)
    assert len(list(saved_results(store, "bird"))) == 1


@pytest.mark.parametrize("patch", [{"recording": {"id": "other"}}, {"time_unit": "ms"}, {"result_version": 2},
                                    {"recording": {"id": "bird", "duration_s": 19}}, {"windows": [{}]},
                                    {"classes": ["chirp", "chirp"]}])
def test_wrong_recording_or_schema(library, patch):
    store, source, data = library
    write_json(source, {**data, **patch})
    with pytest.raises(ValueError):
        import_result(store, "bird", source)


def test_saved_timeline_keyboard_import_playback_and_csv(library, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.player import Playback
    from rsed.tui.timeline import Timeline
    store, source, _ = library
    app = RsedApp(store="demo")
    playback, opened = [], []
    monkeypatch.setattr("rsed.tui.review.open_browser", lambda url: opened.append(url) or True)

    def play(audio, start, end):
        playback.append((start, end))
        audio.offset, audio.end, audio.process = start, end, True

    monkeypatch.setattr("rsed.tui.player.ffplay", lambda: "fake")
    monkeypatch.setattr(Playback, "play", play)
    monkeypatch.setattr(Playback, "pause", lambda audio: setattr(audio, "process", None))
    monkeypatch.setattr(Playback, "position", property(lambda self: self.offset))
    monkeypatch.setattr(Playback, "finished", lambda self: False)

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "k", "a")
            app.screen.query_one("Input").value = str(source)
            await pilot.press("enter", "x")
            assert len(list(store.path("bird").glob("events_*.csv"))) == 1
            await pilot.press("escape", "b")
            assert isinstance(app.screen, Timeline)
            assert [p.time for p in app.screen.points] == [5, 5, 11]
            await pilot.press("space", "left")
            assert playback == [(2, 8), (8, 14)]
            assert "-1.75" in str(app.screen.query_one("#inspector").content)
            await pilot.press("p")
            assert "13" in str(app.screen.query_one("#inspector").content)
            await pilot.press("w")
            await pilot.pause()
            assert "events.html?" in opened[0] and "event=1" in opened[0] and "t=11" in opened[0]
            await pilot.press("g", "k", "down", "enter")
            assert isinstance(app.screen, Timeline)
            assert len(app.screen.points) == 1
    asyncio.run(exercise())


def test_overlap_scoring_keeps_duplicates_and_profiles_separate(library):
    from rsed.recordings.results import overlap_counts
    _, _, doc = library
    labels = {"events": [{"start": 10.9, "end": 11.4, "hazard": "chirp"}]}
    assert overlap_counts(doc, labels) == {None: (1, 1, 2)}
    doc["profiles"] = ["outside", "inside"]
    for event in doc["events"]:
        event["profile"] = "outside"
    assert overlap_counts(doc, labels) == {"outside": (1, 1, 2), "inside": (0, 1, 0)}
    labels["events"][0]["hazard"] = "unknown"
    assert overlap_counts(doc, labels) == {}
