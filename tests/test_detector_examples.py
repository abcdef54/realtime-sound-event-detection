"""Use a temporary library and never authorize Python execution implicitly."""
import asyncio
import json
import os
from pathlib import Path

import pytest

from rsed.adapters.external import load_external, unavailable
from rsed.packages import install_package, remove_package
from rsed.reallife.run import run
from rsed.recordings import RecordingStore, write_json
from rsed.recordings.results import import_result, overlap_counts, read_result

HERE = Path(__file__).resolve().parents[1] / "examples/detectors"
FIXTURES = HERE / "fixtures"


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "packages"))
    library = RecordingStore.named("tones_demo")
    library.prepare(FIXTURES / "tones.wav", parts=1)
    write_json(library.labels / "tones.json", json.loads((FIXTURES / "labels.json").read_text()))
    return library


def test_import_reference_without_model(store):
    result = import_result(store, "tones", FIXTURES / "expected.json")
    doc = read_result(result, "tones", 2)
    assert overlap_counts(doc, store.labels_of("tones")) == {"bench": (2, 2, 2)}
    assert [e["alert_s"] for e in doc["events"]] == [.5, .75]
    package = install_package(HERE / "tone_pair")
    assert "trust-python" in unavailable(package)
    with pytest.raises(ValueError, match="trust-python"):
        load_external(package["id"])


@pytest.mark.parametrize("package", ["peaks_tflite.zip", "tone_pair"])
def test_same_recording_overlay_after_removal(store, package):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.adapters.plugin import set_trust
    from rsed.tui.app import RsedApp
    from rsed.tui.benchmark import package_scores
    from rsed.tui.timeline import Timeline

    doc = install_package(HERE / package)
    if doc["runtime"] == "python":
        python = os.getenv("RSED_TEST_TRUST_TONE_PYTHON")
        if not python:
            pytest.skip("Explicit trust and a dedicated Python interpreter are required")
        set_trust(doc["id"], python)
    async def select_and_run():
        app = RsedApp(store="tones_demo")
        async with app.run_test(size=(100, 32)) as pilot:
            await pilot.press("2")
            grid = app.query_one("#models")
            grid.move_cursor(row=grid.get_row_index(doc["id"]))
            await pilot.press("enter", "3", "r")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.model == doc["id"] and app.alerts
            if doc["runtime"] == "python":
                await pilot.press("4", "e")
                await app.workers.wait_for_complete()
                await pilot.pause()
                assert app.rows[0].f1 == 1
            return app.documents["pc"]

    custom = asyncio.run(select_and_run())
    if doc["runtime"] == "python":
        assert package_scores(store, doc)[0].f1 == 1
        assert [e["label"] for e in custom["events"]] == doc["labels"]
    native = run(store, "tones", "strix_4.0")
    assert native["events"] and custom["events"]
    assert not overlap_counts(native, store.labels_of("tones"))
    remove_package(doc["id"])

    async def review():
        app = RsedApp(store="tones_demo")
        async with app.run_test(size=(100, 32)) as pilot:
            await pilot.press("3", "k", "b")
            assert isinstance(app.screen, Timeline)
            assert {d["detector"]["id"] for d in app.screen.docs.values()} == {"strix_4.0", doc["id"]}
            assert set(app.screen.lanes) == {e["label"] for d in (custom, native) for e in d["events"]}

    asyncio.run(review())
