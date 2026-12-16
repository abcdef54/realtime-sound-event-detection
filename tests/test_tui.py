"""Terminal navigation, saved benchmarks and an isolated run on the bundled sample."""
import asyncio
from pathlib import Path
from threading import Event

import pytest

from rsed.recordings import RecordingStore, write_json
from rsed.tui import services as svc


def test_tui_store_is_a_folder_under_results():
    from rsed.cli import build_parser

    parser = build_parser()
    assert parser.parse_args(["tui", "--store", "demo"]).store == "demo"
    for path in ("..", "/tmp/elsewhere", "../other", r"C:\audio"):
        with pytest.raises(SystemExit):
            parser.parse_args(["tui", "--store", path])


def test_published_results_distinguish_profiles_sources_and_deadlines():
    def scores(metric):
        return {(s.model, s.source, s.profile): s for s in svc.published(metric)}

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
