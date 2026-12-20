"""Exercise folder benchmarks without relying on a local archive or saved research runs."""
import asyncio
import io
from pathlib import Path
import shutil
from threading import Event
from zipfile import ZipFile

import numpy as np
import pytest
import soundfile as sf

from rsed.recordings import RecordingStore, write_json
from rsed.recordings.benchmarks import compare_shared, unpack
from rsed.recordings.dataset import scan
from rsed.recordings.dataset_runs import history, run_dataset
from rsed.comparisons.engine import Settings
from rsed.samples import ROOT, SAMPLES


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "Bộ thử"
    path.mkdir()
    shutil.copy(SAMPLES["dog_bark"], path)
    shutil.copy(ROOT / "annotations/dog_bark.json", path)
    return path


def test_dataset_isolation_and_changed_labels(folder):
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore.named("demo")
    (folder / "sub").mkdir()
    shutil.copy(SAMPLES["dog_bark"], folder / "sub")
    dataset, = scan(folder)
    first = run_dataset(store, dataset, "strix_4.0")
    assert first.labeled == 1 and first.seconds == pytest.approx(20)
    assert first.alerts["home"] >= 2
    scores = unpack(first.benchmark)["class_aware_any"]["home"]
    assert scores.recordings == 2 and scores.events == scores.hits == 1
    assert first.rate("home") == pytest.approx(first.alerts["home"] * 180)
    write_json(folder / "dog_bark.json", {"events": []})
    second = run_dataset(store, dataset, "strix_4.0")
    assert first.benchmark["cohort"] != second.benchmark["cohort"]
    report = compare_shared(Settings("a", "b", "home"), [first.benchmark, second.benchmark])
    assert not report["metrics"]["delta"]
    assert list(history(store)) == [second, first]
    assert not store.slugs() and not list(history(RecordingStore.named("other")))
    write_json(folder / "dog_bark.json", {"events": [{"start": 1, "end": 100, "hazard": "alarm"}]})
    with pytest.raises(ValueError, match="dog_bark.json"):
        run_dataset(store, dataset, "strix_4.0")
    stop = Event()
    stop.set()
    with pytest.raises(InterruptedError):
        run_dataset(store, dataset, "strix_4.0", cancel=stop)
    assert len(list(history(store))) == 2


@pytest.mark.parametrize("split", [False, True])
def test_cochl_archive_without_event_annotations(tmp_path, split, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    buf = io.BytesIO()
    sf.write(buf, np.zeros(44100), 44100, format="WAV")
    with ZipFile(tmp_path / "CochlScene.zip", "w") as z:
        for group in ["Val", "Train"]:
            z.writestr(f"CochlScene/{group}/Cafe/Cafe_user001_01_01.wav", buf.getvalue())
        z.writestr("../x.wav", buf.getvalue())
    if split:
        # Keep the local file records on disk 0 and put the directory on disk 1.
        from rsed.datasets.zipvolumes import END
        path = tmp_path / "CochlScene.zip"
        raw = path.read_bytes()
        footer = list(END.unpack(raw[-END.size:]))
        offset = footer[6]
        footer[1:3] = [1, 1]
        footer[6] = 0
        path.with_suffix(".z01").write_bytes(raw[:offset])
        path.write_bytes(raw[offset:-END.size] + END.pack(*footer))
        # Exercise the seek/read fallback used on native Windows.
        monkeypatch.delattr("os.pread", raising=False)
    train, val = scan(tmp_path)
    assert train.split == "Train" and val.split == "Val"
    run = run_dataset(RecordingStore.named("demo"), val, "strix_3.7_quiet")
    assert run.labeled == 0 and run.seconds == 1
    row = unpack(run.benchmark)["class_aware_any"]["home"]
    assert row.precision is row.recall is row.f1 is None
    assert list(tmp_path.glob("*.wav")) == []


def test_external_dataset(folder, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    from rsed.packages import install_package
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(folder.parent / "packages"))
    model = install_package(Path(__file__).resolve().parents[1] / "examples/detectors/peaks_tflite.zip")
    write_json(folder / "dog_bark.json", {"events": [{"hazard": "positive_peak", "start": 0, "end": 9}]})
    item = run_dataset(RecordingStore.named("demo"), scan(folder)[0], model["id"])
    assert item.benchmark["rule"] == "overlap"
    assert unpack(item.benchmark)["class_aware_any"]["studio"].events == 1


async def settle(app, pilot):
    # Preparing missing runs starts comparison in a second worker.
    for _ in range(4):
        await app.workers.wait_for_complete()
        await pilot.pause()
        if not app.busy:
            return
    assert not app.busy


def test_tui_run_reopen_and_compare_dataset(folder):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from textual.widgets import Input
    from rsed.tui.app import RsedApp
    from rsed.tui.compare_panel import Pick

    async def exercise():
        app = RsedApp(store="demo", lang="vi")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("4")
            assert await pilot.click("#dataset")
            app.screen.query_one(Input).value = str(folder)
            await pilot.press("enter")
            await settle(app, pilot)
            assert isinstance(app.screen, Pick)
            await pilot.press("enter")
            assert await pilot.click("#run-dataset")
            await settle(app, pilot)
            assert app.rows[0].events == app.rows[0].hits == 1 and not app.clips
        app = RsedApp(store="demo", lang="vi")
        async with app.run_test(size=(110, 32)) as pilot:
            await pilot.press("4", "d")
            assert app.screen.query_one("#add-folder")
            await pilot.press("escape")
            assert len(app.rows) == 1
            await pilot.press("h", "enter")
            assert await pilot.click("#rerun")
            await settle(app, pilot)
            await pilot.press("home", "enter")
            assert await pilot.click("#run-dataset")
            await settle(app, pilot)
            assert len({r.model for r in app.rows}) == 2
            await pilot.press("h", "enter")
            assert await pilot.click("#compare-dataset")
            await settle(app, pilot)
            assert app.page == 8
            await pilot.press("r")
            await settle(app, pilot)
            assert app.comparisons.report["shared_count"] == 1
            assert app.comparisons.report["rates"]
            assert not app.clips
            scope = str(app.query_one("#pair-scope").content)
            assert folder.name in scope and "1 tệp" in scope and "A " not in scope
            await pilot.press("n")
            assert len(app.screen.options) == 1 and "2 lần chạy" in app.screen.options[0][1]
            before = app.comparisons.settings
            await pilot.press("enter")
            assert {before.left, before.right} == {app.comparisons.settings.left, app.comparisons.settings.right}
            await pilot.press("s", "a")
            assert set(app.specs) <= {k for k, _ in app.screen.options}
            await pilot.press("escape", "s")
            assert app.comparisons.settings.published
    asyncio.run(exercise())


def test_sample_navigation_and_missing_comparison_runs(folder):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.tui.app import RsedApp

    async def exercise():
        app = RsedApp(store="demo")
        async with app.run_test(size=(90, 26)) as pilot:
            await pilot.press("3", "enter")
            await settle(app, pilot)
            assert app.query_one("#clips").row_count == 3 and len(app.clips) == 1
            assert app.tasks_panel.visible_slugs == ["glass_break"]
            await pilot.press("down")
            assert app.pending_sample == "dog_bark" and not app.slug
            await pilot.press("enter")
            await settle(app, pilot)
            assert len(app.clips) == 2 and app.slug == "dog_bark"
            await pilot.press("7")
            await settle(app, pilot)
            await pilot.press("a")
            assert set(app.specs) <= {k for k, _ in app.screen.options}
            await pilot.press("home", "enter", "r")
            assert await pilot.click("#prepare-pair")
            await settle(app, pilot)
            assert app.comparisons.report["metrics"]["a"]["events"] == 2
            assert app.model == "strix_4.0"
    asyncio.run(exercise())


def test_remember_dataset_before_first_run(folder):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.compare_panel import Pick

    async def exercise():
        app = RsedApp(store="folders", lang="vi", port="manual")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("4")
            grid = app.query_one("#dataset-folders")
            assert grid.row_count == 1 and "tone.wav" in str(grid.get_row_at(0))
            for _ in range(2):
                app.scan_dataset(folder, remember=True)
                await settle(app, pilot)
                assert isinstance(app.screen, Pick)
                await pilot.press("escape")
            assert grid.row_count == 2 and grid.cursor_row == 1
            assert not app.datasets and not app.clips

        app = RsedApp(store="folders", lang="vi", port="manual")
        async with app.run_test(size=(80, 24)) as pilot:
            assert app.folders == [folder]
            await pilot.press("4", "down", "enter")
            await settle(app, pilot)
            assert isinstance(app.screen, Pick) and folder.name in app.screen.title_text

    asyncio.run(exercise())


def test_forget_only_the_path(folder):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.tui.app import RsedApp

    async def exercise():
        originals = {p: p.read_bytes() for p in folder.iterdir()}
        app = RsedApp(store="forget", lang="vi", port="manual")
        run = run_dataset(app.store, scan(folder)[0], "strix_4.0")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("4")
            grid = app.query_one("#dataset-folders")
            assert app.query_one("#forget-folder").disabled
            grid.focus()
            await pilot.press("down", "delete", "escape")
            assert grid.row_count == 2
            assert await pilot.click("#forget-folder")
            assert await pilot.click("#forget-path")
            await pilot.pause()
            assert grid.row_count == 1
        app = RsedApp(store="forget", lang="vi", port="manual")
        async with app.run_test() as pilot:
            assert app.folders == [] and app.datasets == [run]
            assert {p: p.read_bytes() for p in folder.iterdir()} == originals

    asyncio.run(exercise())
