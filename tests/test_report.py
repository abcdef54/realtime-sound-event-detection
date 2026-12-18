"""Offline reports share saved events and only the media the user selected."""
import asyncio
import json
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from rsed.cli import main
from rsed.recordings import RecordingStore, SR, write_json
from rsed.recordings.report import export_report
from rsed.recordings.results import import_result


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "packages"))
    store = RecordingStore.named("demo")
    sf.write("secret-source.wav", np.zeros(3 * SR, np.int16), SR)
    store.prepare(Path("secret-source.wav"), parts=3, slug="clip", title="Bell </script><script>alert(1)</script>")
    for suffix, when in [("", 1), ("_board", 2)]:
        run = dict(model="Strix", source="board" if suffix else "pc", extra="private trace",
                   episodes={"hospital": [dict(t_on=when, span=[0, 2], hazards=["bell", "tone"])]})
        write_json(store.model_file("clip", "strix_4.0" + suffix), run)
    return store


def read(path):
    html = path.read_text(encoding="utf-8")
    data = json.loads(html.split('id="data">', 1)[1].split("</script>", 1)[0])
    return html, data


def test_default_cli_has_no_audio_or_local_paths(store, capsys):
    main(["real-life", "report", "clip", "--store", "demo", "--lang", "vi"])
    path = Path(capsys.readouterr().out.strip())
    html, data = read(path)
    assert not data["audio"] and data["lang"] == "vi"
    assert [r["device"] for r in data["runs"]] == ["PC", "ESP32"]
    assert [e["label"] for e in data["runs"][0]["events"]] == ["bell", "tone"]
    assert html.count("data:image/png;base64,") == 3
    assert all(token not in html for token in ("secret-source", "private trace", "data:audio", "<audio",
                                               "</script><script>alert(1)", str(path.resolve().parent)))
    assert "default-src 'none'" in html
    assert "</script>" in data["title"]
    with pytest.raises(SystemExit, match="exists"):
        main(["real-life", "report", "clip", "--store", "demo", "--out", str(path), "--include-audio"])
    assert html == path.read_text(encoding="utf-8")


def test_audio_is_opt_in_and_only_uses_recording_media(store):
    path = export_report(store, "clip", run="model_strix_4.0_board.json", include_audio=True)
    html, data = read(path)
    assert html.count("data:audio/mpeg;base64,") == 3
    assert len(data["runs"]) == 1 and data["runs"][0]["device"] == "ESP32"
    meta = store.meta("clip")
    meta["parts"][0]["audio"] = "../secret-source.wav"
    write_json(store.path("clip") / "meta.json", meta)
    assert export_report(store, "clip", model="strix_4.0").is_file()
    with pytest.raises(ValueError, match="Invalid media"):
        export_report(store, "clip", model="strix_4.0", include_audio=True)


def test_external_report_with_no_detections(store):
    doc = dict(result_version=1, time_unit="seconds", detector=dict(id="custom", version="2", fingerprint="aaa"),
               recording=dict(id="clip", duration_s=3), profiles=[], score_kind="probability",
               hardware="cpu", runtime="onnx", classes=["tone"], events=[])
    write_json(Path("prediction.json"), doc)
    result = import_result(store, "clip", Path("prediction.json"))
    _, data = read(export_report(store, "clip", run=result.name))
    assert data["runs"][0]["events"] == []
    assert data["runs"][0]["detector"] == "custom"
    with pytest.raises(ValueError, match="No saved"):
        export_report(store, "clip", run="missing.json")


def test_cancel_or_save_from_recordings_and_saved_runs(store, tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp

    async def exercise():
        app = RsedApp(store="demo", lang="vi", model="strix_4.0", state_dir=tmp_path / "prefs")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "f9", "escape")
            folder = store.reports("clip")
            assert not list(folder.glob("*.html"))
            assert await pilot.click("#report")
            await pilot.press("1")
            await app.workers.wait_for_complete()
            await pilot.pause()
            path, = folder.glob("*.html")
            _, data = read(path)
            assert not data["audio"] and len(data["runs"]) == 2
            await pilot.press("escape", "k", "f9")
            assert await pilot.click("#audio-report")
            await app.workers.wait_for_complete()
            await pilot.pause()
            second, = set(folder.glob("*.html")) - {path}
            _, data = read(second)
            assert data["audio"] and len(data["runs"]) == 1

    asyncio.run(exercise())
