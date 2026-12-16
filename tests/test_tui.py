"""Terminal navigation, saved benchmarks and an isolated run on the bundled sample."""
import asyncio
from pathlib import Path
from threading import Event

import pytest

from rsed.recordings import RecordingStore, write_json
from rsed.tui import benchmark, services as svc


def test_tui_store_is_a_folder_under_results():
    from rsed.cli import build_parser

    parser = build_parser()
    assert parser.parse_args(["tui", "--store", "demo"]).store == "demo"
    for path in ("..", "/tmp/elsewhere", "../other", r"C:\audio"):
        with pytest.raises(SystemExit):
            parser.parse_args(["tui", "--store", path])


def test_published_results_distinguish_profiles_sources_and_deadlines():
    def scores(metric):
        return {(s.model, s.source, s.profile): s for s in benchmark.published(metric)}

    any_time = scores("class_aware_any")
    quiet = any_time["strix_4.0", "PC", "home"]
    assert (quiet.recordings, quiet.hits, quiet.events) == (98, 305, 355)
    assert quiet.inferred and round(quiet.f1 * 100, 2) == 77.20
    assert any_time["strix_4.0", "ESP32", "hospital"].hits == 270
    assert any_time["strix_3.7_quiet", "PC", "home"].hits == 302
    assert ("strix_3.7_quiet", "PC", "hospital") not in any_time
    assert scores("class_aware_at_5s")["strix_4.0", "ESP32", "hospital"].hits == 244


def test_import_preserves_labels_and_existing_recordings(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = RecordingStore.named("demo")
    path = Path("test.wav")
    path.write_bytes(b"invalid audio")
    with pytest.raises(RuntimeError):
        svc.import_audio(store, path)
    assert not store.path("test").exists()
    write_json(store.labels / "test.json", {"events": []})
    with pytest.raises(ValueError, match="already exists"):
        svc.import_audio(store, path)
    assert store.labels_of("test") == {"events": []}
    write_json(store.path("other") / "meta.json", {"title": "Original"})
    Path("other.mp3").touch()
    with pytest.raises(ValueError, match="already exists"):
        svc.import_audio(store, Path("other.mp3"))
    assert store.meta("other") == {"title": "Original"}


@pytest.fixture
def app(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    monkeypatch.setattr(svc, "SAMPLE", svc.SAMPLE.resolve())
    monkeypatch.chdir(tmp_path)
    return RsedApp(store="demo")


async def wait_for_jobs(app):
    async def idle():
        while app.busy or len(app.workers):
            await asyncio.sleep(0.02)

    await asyncio.wait_for(idle(), timeout=30)


def test_navigation_and_missing_device(app, monkeypatch):
    def offline(port):
        raise OSError(f"Disconnected {port}")

    monkeypatch.setattr(svc, "probe", offline)

    async def exercise():
        async with app.run_test(size=(110, 32)) as pilot:
            assert not app.clips and not app.scores
            names = list(app.specs)
            previous = names[names.index(app.model) - 1]
            await pilot.press("2", "up", "enter")
            assert app.model == previous
            await pilot.press("3", "a", "escape", "4", "p", "t")
            assert (app.page, app.profile, app.deadline) == (4, "hospital", "@5s")
            await pilot.resize_terminal(80, 24)
            await pilot.press("5", "question_mark", "escape")
            assert await pilot.click("#probe")
            await wait_for_jobs(app)
            assert not app.busy
            assert "Disconnected" in str(app.query_one("#status").content)

    asyncio.run(exercise())


def test_escape_cancels_worker_before_saving(app):
    release = Event()

    def job():
        release.wait(timeout=3)
        app.progress(1, 2)

    async def exercise():
        async with app.run_test() as pilot:
            app.start_job("Test", job, lambda _: pytest.fail("Unexpected completion"), can_stop=True)
            await pilot.press("escape")
            release.set()
            await wait_for_jobs(app)
            assert not app.busy and "Stopped" in str(app.query_one("#status").content)

    asyncio.run(exercise())


def test_sample_alerts_and_local_score(app):
    pytest.importorskip("tflite_micro")
    pytest.importorskip("ai_edge_litert")

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            assert await pilot.click("#sample")
            await wait_for_jobs(app)
            await pilot.pause()
            assert app.page == 3 and app.slug == svc.SAMPLE.stem
            assert app.query_one("#events").row_count == 2
            doc = svc.read_json(app.store.model_file(app.slug, app.model))
            for profile in ("hospital", "home"):
                episode, = doc["episodes"][profile]
                assert episode["t_on"] == 6 and episode["hazards"] == ["glass_break"]
            await pilot.press("slash", "z", "enter")
            assert app.slug is None
            await pilot.press("slash", "ctrl+a", "ctrl+k", "enter")
            assert app.slug == svc.SAMPLE.stem
            write_json(app.store.labels / f"{app.slug}.json", {
                "events": [{"hazard": "glass_break", "start": 5, "end": 6}], "verdicts": {}})
            await pilot.press("4", "e")
            await wait_for_jobs(app)
            assert len(app.rows) == 1 and app.rows[0].source == "Local PC"
            assert app.rows[0].recall == app.rows[0].precision == 1
            assert not svc.REPORTS.exists()

    asyncio.run(exercise())


def test_class_agnostic_scores_use_other_class_verdicts():
    rows = {(r.model, r.profile, r.source): r for r in benchmark.published("class_agnostic_any")}
    quiet = rows["strix_4.0", "home", "PC"]
    assert quiet.hits == 323 and quiet.precision == pytest.approx((314 + 13) / 448)
    assert ("glass_break", 31, 44) in quiet.breakdown
    assert rows["strix_4.0", "hospital", "ESP32"].hits == 291
    assert rows["strix_3.7_quiet", "home", "PC"].f1 is None
    early = benchmark.published("class_agnostic_at_5s")
    assert next(r.hits for r in early if (r.model, r.profile, r.source) == ("strix_4.0", "home", "ESP32")) == 311


def test_compare_and_export_distinguish_missing_changed_and_shifted_alerts(tmp_path):
    import csv

    from rsed.tui.comparison import compare_alerts, export_alerts

    def alert(time, *sounds):
        return {"t_on": time, "hazards": list(sounds)}

    pc = {"episodes": {"home": [alert(1, "alarm", "siren"), alert(4, "scream"), alert(6, "dog_bark")]}}
    board = {"episodes": {"home": [alert(1, "siren", "alarm"), alert(4, "siren"), alert(7, "dog_bark")],
                          "hospital": [alert(6, "dog_bark")]}}
    rows = compare_alerts(pc, board)
    assert [row.verdict for row in rows] == ["Match", "Different", "PC only", "ESP32 only", "ESP32 only"]
    path = export_alerts(tmp_path, "model", rows, paired=True)
    with path.open(encoding="utf-8-sig") as file:
        data = list(csv.DictReader(file))
    assert data[0]["pc"] == "alarm, siren" and data[2]["esp32"] == ""
    assert data[3]["profile"] == "hospital" and data[4]["comparison"] == "ESP32 only"
    assert export_alerts(tmp_path, "model", rows, paired=True) != path


def test_command_menu_themes_and_metric_controls(app, monkeypatch):
    from rsed.tui.controls import Details

    report_root = Path(__file__).resolve().parents[1] / svc.REPORTS
    published = benchmark.published
    monkeypatch.setattr(benchmark, "published", lambda metric: published(metric, report_root))

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            assert app.theme == "paper"
            await pilot.press("ctrl+p", *"theme", "enter")
            assert app.theme == "graphite"
            assert await pilot.click("#nav-4")
            assert app.metric == "class_aware_any"
            assert await pilot.click("#mode")
            await pilot.press("t", "p")
            assert app.metric == "class_agnostic_at_5s" and app.rows[0].hits == 276
            await pilot.press("enter")
            assert isinstance(app.screen, Details)
            await pilot.press("escape", "l")
            assert app.theme == "paper"
            await pilot.resize_terminal(64, 24)
            await pilot.press("c", "t", "p")
            assert app.rows[0].hits == 305
            await pilot.press("question_mark", *"import", "enter", "escape")
            assert len(app.screen_stack) == 1

    asyncio.run(exercise())


@pytest.mark.parametrize("connected", [True, False])
def test_run_both_and_recover_from_usb_failure(app, monkeypatch, connected):
    from textual.widgets import DataTable

    calls = []
    write_json(app.store.path("clip") / "meta.json", {"duration": 10})
    doc = {"episodes": {"home": [{"t_on": 6, "hazards": ["glass_break"]}]}}

    def pc(store, slug, model, progress):
        calls.append("pc")
        progress(1, 1)
        write_json(store.model_file(slug, model), doc)
        return doc

    def replay(store, slug, model, port, progress):
        calls.append("board")
        progress(1, 2)
        if not connected:
            raise OSError("USB disconnected")
        board = {**doc, "board": {"comparison": {"windows": 9},
                                 "ms_median": {"mel": 41, "invoke": 301, "detector": 1.7}}}
        write_json(store.model_file(slug, model + "_board"), board)
        return {"detector": model}, board

    monkeypatch.setattr(svc, "detect", pc)
    monkeypatch.setattr(svc, "replay", replay)

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "b")
            await wait_for_jobs(app)
            assert calls == ["pc", "board"]
            grid = app.query_one("#events", DataTable)
            assert grid.row_count == 1 and app.store.model_file("clip", app.model).exists()
            if not connected:
                assert "PC saved" in str(app.query_one("#status").content)
                assert app.source == "pc" and not app.busy
                return
            assert app.source == "both" and grid.get_row_at(0)[-1] == "Match"
            await pilot.press("d")
            assert grid.row_count == 0
            assert await pilot.click("#differences")
            assert grid.row_count == 1
            await pilot.press("v", "v")
            assert app.source == "board"
            await pilot.press("x", "escape")
            assert len(list(app.store.path("clip").glob("alerts_*.csv"))) == 1

    asyncio.run(exercise())
