"""Compare actual runtime output with direct waveform calculations."""
from contextlib import closing
import json
from pathlib import Path
from threading import Event
from zipfile import ZipFile

import numpy as np
import pytest
import soundfile as sf

from rsed.adapters.external import load_external, output_path, unavailable
from rsed.cli import main
from rsed.packages import install_package, remove_package
from rsed.recordings import RecordingStore, SR, write_json
from rsed.recordings.results import read_result
from rsed.sdk import Audio
from rsed.tui.batch import Queue, Runner

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/detectors"


@pytest.fixture
def external(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "packages"))
    return RecordingStore.named("test")


def example(runtime):
    pytest.importorskip("onnxruntime" if runtime == "onnx" else "ai_edge_litert")
    return install_package(EXAMPLES / f"peaks_{runtime}.zip")


@pytest.mark.parametrize("runtime", ["onnx", "tflite"])
def test_reference_predictions(external, runtime):
    doc = example(runtime)
    x = np.zeros(39000, np.int16)
    x[100:200] = 23000
    x[8800:9500] = -25000
    x[-2] = 29500
    with closing(load_external(doc["id"])) as detector:
        output = detector.predict(Audio(x, 16000))
        expected = []
        for i in (0, 8000, 16000, 23000):
            y = x[i:i+16000].astype(float) / 32768
            expected.append([max(0, y.max()), max(0, -y.min())])
        np.testing.assert_allclose([w.values for w in output.windows], expected,
                                   rtol=0, atol=0.008 if runtime == "tflite" else 1e-6)
        assert [(e.label, e.start_s, e.end_s, e.alert_s) for e in output.events] == [
            ("positive_peak", 0, 1, 1), ("negative_peak", 0, 1.5, 1),
            ("positive_peak", 23000/16000, 39000/16000, 39000/16000)]
        assert all(e.profile == "studio" for e in output.events)
        signal = Event()
        signal.set()
        with pytest.raises(InterruptedError):
            detector.predict(Audio(x, 16000), cancel=signal)


@pytest.mark.parametrize("runtime", ["onnx", "tflite"])
def test_cli_batch_and_removal(external, runtime, capsys):
    doc = example(runtime)
    model = doc["id"]
    samples = np.zeros(SR // 2, np.int16)
    samples[100:900] = -22000
    sf.write("example.wav", samples, SR)
    main(["detect", "example.wav", "--model", model, "--json"])
    direct = json.loads(capsys.readouterr().out)
    assert direct["events"][0]["label"] == "negative_peak"
    write_json(external.path("example") / "meta.json", {"duration": .5})
    np.save(external.path("example") / "pcm.npy", samples)
    queue = Queue(external)
    queue.add(["example"], model, False)
    Runner(queue, "", Event(), {}, lambda *_: None).run(queue.tasks)
    assert queue.tasks[0].state == "Done"
    remove_package(model)
    saved = read_result(output_path(external, "example", doc), "example", .5)
    for output in (saved, direct):
        assert output.pop("performance")["elapsed_ms"] > 0
    assert saved == direct


def test_preflight_before_any_task(external):
    doc = example("tflite")
    remove_package(doc["id"])
    doc["labels"] = ["one"]
    doc["outputs"]["thresholds"] = [.5]
    with ZipFile(EXAMPLES / "peaks_tflite.zip") as src, ZipFile("wrong.zip", "w") as dst:
        dst.writestr("manifest.json", json.dumps(doc))
        dst.writestr(doc["model"], src.read(doc["model"]))
    install_package(Path("wrong.zip"))
    queue = Queue(external)
    queue.add(["example"], "strix_4.0", False)
    queue.add(["example"], doc["id"], False)
    with pytest.raises(ValueError, match="tensor shape"):
        Runner(queue, "", Event(), {}, lambda *_: None).run(queue.tasks)
    assert all(t.attempts == 0 for t in queue.tasks)


def test_missing_dependency_and_layout(external, monkeypatch):
    doc = install_package(EXAMPLES / "peaks_onnx.zip")
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    assert "onnx extra" in unavailable(doc)
    doc["preprocessing"]["layout"] = "NHWC"
    assert "waveform" in unavailable(doc)


def test_recordings_with_custom_detector(external, monkeypatch):
    import asyncio
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp

    opened = []
    monkeypatch.setattr("rsed.tui.review.open_browser", lambda url: opened.append(url) or True)
    model = example("tflite")["id"]
    write_json(external.path("clip") / "meta.json", {"duration": 2})
    np.save(external.path("clip") / "pcm.npy", np.full(2 * SR, 23000, np.int16))
    write_json(external.labels / "clip.json", {"events": [{"hazard": "positive_peak", "start": 0, "end": 1}]})

    async def exercise():
        app = RsedApp(store="test")
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.press("2")
            app.query_one("#models").move_cursor(row=app.query_one("#models").get_row_index(model))
            await pilot.press("enter", "3")
            assert app.model == model
            assert app.query_one("#both").disabled
            assert app.unavailable("microphone")
            await pilot.press("b", "y", "r")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.available == {"pc"}
            assert app.alerts[0].profile == "studio"
            app.action_timeline()
            await pilot.pause()
            assert "Window scores" in str(app.screen.query_one("#inspector").content)
            await pilot.press("w")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert "events.html?" in opened[0] and "profile=studio" in opened[0] and "event=0" in opened[0]
            await pilot.press("x")
            assert "positive_peak" in next(external.path("clip").glob("*.csv")).read_text()
            await pilot.press("escape", "4", "e")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.rows[0].f1 == 1
            assert app.rows[0].breakdown[0].key == "positive_peak"
            await pilot.press("f2")
            assert not app.screen.query_one("#pref-profile").parent.display
            await pilot.press("escape", "f6")
            assert app.query_one("#queue-target").disabled
            await pilot.press("escape", "g", "6")
            assert "mic trực tiếp" in app.unavailable("record_mic")
            assert app.query_one("#mic-start").disabled
            await pilot.press("2")
            remove_package(model)
            app.action_reload()
            assert app.model in app.specs

    asyncio.run(exercise())


def test_overlap_scores_require_matching_labels_and_count_false_alarms(external):
    from rsed.tui.benchmark import package_scores

    package = example("tflite")
    write_json(external.path("test") / "meta.json", {"duration": 1})
    samples = np.full(SR, 24000, np.int16)
    samples[:SR // 2] *= -1
    with closing(load_external(package["id"])) as adapter:
        result = adapter.recording(samples, "test")
    write_json(output_path(external, "test", package), result)
    path = external.labels / "test.json"
    write_json(path, {"events": [{"hazard": "unrelated", "start": 0, "end": 1}]})
    with pytest.raises(ValueError, match="matching class labels"):
        package_scores(external, package)
    write_json(path, {"events": [{"hazard": "negative_peak", "start": 0, "end": 1}]})
    row, = package_scores(external, package)
    assert row.recall == 1 and row.precision == .5 and row.f1 == pytest.approx(2 / 3)
    assert row.breakdown[0].alerts == 1 and row.breakdown[0].correct == 0
    from rsed.tui.benchmark import package_results
    result.update(hardware="ESP32-S3", performance={"max_step_ms": 4.5})
    write_json(output_path(external, "test", package, "board"), result)
    pc, board = package_results(external, package)
    assert board.source == "ESP32" and board.f1 == pc.f1
    assert board.performance["max_step_ms"] == 4.5 and pc.performance == {}


def test_board_job_rejected_before_inference(external):
    package = example("tflite")
    queue = Queue(external)
    queue.add(["clip"], package["id"], True)
    with pytest.raises(ValueError, match="PC inference only"):
        Runner(queue, "", Event(), {}, lambda *_: None).run(queue.tasks)
    assert not queue.tasks[0].attempts
