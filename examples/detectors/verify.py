"""Run from a standalone copy of this folder with RSED Desktop and a separate plugin venv."""
import argparse
import json
import os
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from unittest.mock import patch
import importlib.util

from rsed import __version__
from rsed.adapters.external import load_external, unavailable
from rsed.cli import main
from rsed.packages import discover, install_package, remove_package, validate_package
from rsed.reallife.run import run
from rsed.recordings import RecordingStore, write_json
from rsed.recordings.results import export_result, import_result, read_result, saved_results
from rsed.review.server import RecordingsAPI
from rsed.tui.benchmark import package_scores
from rsed.tui.saved import saved_points

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"


def check(python):
    print(platform.system(), platform.release(), "RSED", __version__, flush=True)
    store = RecordingStore.named("compatibility")
    slug = store.prepare(FIXTURES / "tones.wav", parts=1)
    source = import_result(store, slug, FIXTURES / "expected.json")
    expected = read_result(source, slug, 2)
    api = RecordingsAPI(store)
    assert api.get(f"events/{slug}/{source.name}")["events"] == expected["events"]
    write_json(store.labels / "tones.json", json.loads((FIXTURES / "labels.json").read_text()))
    print("Model-free review passed", flush=True)

    packages = [HERE / "peaks_tflite.zip", HERE / "tone_pair"]
    for path in packages:
        doc = validate_package(path)
        assert install_package(path) == doc
        assert discover()[0][doc["id"]] == doc
    assert unavailable(doc)
    main(["detectors", "tone_pair", "--trust-python", str(python)])
    main(["detectors", "tone_pair", "--test"])
    main(["detectors", "peaks_tflite", "--test"])
    tones = run(store, slug, "tone_pair")
    assert len(tones["events"]) == len(expected["events"]) == 2
    for event, reference in zip(tones["events"], expected["events"]):
        assert all(event[key] == value for key, value in reference.items())
        assert abs(event["score"] - 24000 / 32768) < .002
    peaks = run(store, slug, "peaks_tflite")
    assert {e["label"] for e in peaks["events"]} == {"positive_peak", "negative_peak"}
    assert not unavailable(doc)
    score, = package_scores(store, doc)
    assert score.hits == 2 and score.precision == score.recall == score.f1 == 1
    print("External inference and overlap scoring passed", flush=True)

    # Simulate missing and broken optional backends even when ONNX Runtime is installed.
    missing = install_package(HERE / "peaks_onnx.zip")
    find_spec = importlib.util.find_spec
    with patch("importlib.util.find_spec", side_effect=lambda name, *args, **kw:
               None if name == "onnxruntime" else find_spec(name, *args, **kw)):
        assert "ONNX Runtime" in unavailable(missing)
        native = run(store, slug, "strix_4.0")
    with patch("rsed.adapters.external._onnx", side_effect=ImportError("broken runtime")), \
            patch("importlib.util.find_spec", return_value=True):
        try:
            load_external(missing["id"])
        except ValueError as exc:
            assert "broken runtime" in str(exc)
        else:
            raise AssertionError("Expected broken runtime to fail")
    assert run(store, slug, "strix_4.0")["events"] == native["events"]
    assert native["events"]
    for name in ("peaks_onnx", "peaks_tflite", "tone_pair"):
        remove_package(name)
    assert not discover()[0]
    runs = {p.name: read_result(p, slug, 2) for p in saved_results(store, slug)}
    assert len(runs) == 4
    assert all(api.get(f"events/{slug}/{name}")["events"] for name in runs)
    overlay = saved_points(runs)
    assert {h.source for point in overlay for h in point.hits} == set(runs)
    export_result(tones, Path("events.csv"))
    assert "tone_1000" in Path("events.csv").read_text(encoding="utf-8-sig")
    print("Strix, timeline, CSV and removal passed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trust-python", type=Path, required=True,
                        help="Allow tone_pair code to run with your permissions using this venv Python")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions must be enabled")
    interpreter = args.trust_python.absolute()
    previous = Path.cwd()
    with TemporaryDirectory() as folder:
        os.environ["RSED_DETECTOR_DIR"] = str(Path(folder) / "packages")
        try:
            os.chdir(folder)
            check(interpreter)
        finally:
            os.chdir(previous)
