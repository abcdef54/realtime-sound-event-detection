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
    assert read_result(output_path(external, "example", doc), "example", .5) == direct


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
