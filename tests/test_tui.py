"""Terminal navigation, saved benchmarks and an isolated run on the bundled sample."""
import asyncio
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from rsed.recordings import RecordingStore, write_json
from rsed.tui import benchmark, services as svc


def test_tui_store_is_a_folder_under_results():
    from rsed.cli import build_parser

    parser = build_parser(argv=["tui"])
    assert parser.parse_args(["tui", "--store", "demo"]).store == "demo"
    assert parser.parse_args(["tui", "--lang", "vi"]).lang == "vi"
    for path in ("..", "/tmp/elsewhere", "../other", r"C:\audio"):
        with pytest.raises(SystemExit):
            parser.parse_args(["tui", "--store", path])


def test_published_results_distinguish_profiles_sources_and_deadlines(saved_benchmarks):
    def scores(metric):
        return {(s.model, s.source, s.profile): s for s in benchmark.published(metric)}

    any_time = scores("class_aware_any")
    quiet = any_time["strix_4.0", "PC", "home"]
    assert (quiet.recordings, quiet.hits, quiet.events) == (1, 4, 5)
    assert quiet.inferred and round(quiet.f1 * 100, 2) == 61.54
    assert any_time["strix_4.0", "ESP32", "hospital"].hits == 3
    assert any_time["quiet_only", "PC", "home"].hits == 2
    assert ("quiet_only", "PC", "hospital") not in any_time
    assert scores("class_aware_at_5s")["strix_4.0", "ESP32", "hospital"].hits == 2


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


async def until(pilot, ready):
    for _ in range(250):
        if ready():
            return
        await pilot.pause(0.02)
    raise AssertionError("timeout: " + str(pilot.app.query_one("#status").content))


def test_navigation_and_missing_device(app, monkeypatch):
    def offline(port):
        raise OSError(f"Disconnected {port}")

    monkeypatch.setattr(svc, "probe", offline)

    async def exercise():
        async with app.run_test(size=(110, 32)) as pilot:
            assert not app.clips and not app.scores
            assert "No scores" in str(app.query_one("#recall").content)
            await pilot.press("7")
            await wait_for_jobs(app)
            assert "Recordings on page 3" in app.query_one("#pair-s").label.plain
            await pilot.press("s")
            assert "Run two detectors" in str(app.query_one("#pair-notes").content)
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
    pytest.importorskip("ai_edge_litert")

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            assert await pilot.click("#sample")
            await wait_for_jobs(app)
            await pilot.pause()
            assert app.page == 3 and app.slug == svc.SAMPLE.stem
            assert app.query_one("#events").row_count == 1
            assert app.query_one("#events").get_row_at(0)[1] == "Quiet + Hospital"
            assert len(app.groups[0].hits) == 2
            doc = svc.read_json(app.store.model_file(app.slug, app.model))
            from rsed.tui.events import evidence
            hit = evidence(doc, "home", 6, "glass_break")
            assert hit.early and not hit.primary and hit.early_rule["value"] > hit.early_rule["threshold"]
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
            glass = next(c for c in app.rows[0].breakdown if c.key == "glass_break")
            assert glass.recall == glass.precision == glass.f1 == 1
            assert "1/1" in str(app.query_one("#recall").content)
            assert not svc.REPORTS.exists()
            assert not Path("research").exists()

    asyncio.run(exercise())


def test_class_agnostic_scores_use_other_class_verdicts(saved_benchmarks):
    rows = {(r.model, r.profile, r.source): r for r in benchmark.published("class_agnostic_any")}
    quiet = rows["strix_4.0", "home", "PC"]
    assert quiet.hits == 5 and quiet.precision == 0.75
    glass = next(s for s in quiet.breakdown if s.key == "glass_break")
    assert (glass.hits, glass.events, glass.correct, glass.alerts) == (5, 5, 3, 4)
    assert glass.precision == 0.75
    assert rows["strix_4.0", "hospital", "ESP32"].hits == 4
    assert rows["quiet_only", "home", "PC"].f1 is None
    early = benchmark.published("class_agnostic_at_5s")
    assert next(r.hits for r in early if (r.model, r.profile, r.source) == ("strix_4.0", "home", "ESP32")) == 4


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


def test_command_menu_themes_and_metric_controls(app, saved_benchmarks, monkeypatch):
    published = benchmark.published
    monkeypatch.setattr(benchmark, "published", lambda metric, root: published(metric, svc.REPORTS))
    from rsed.tui.controls import Details


    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            assert app.theme == "paper"
            assert app.query_one("#theme-switch").label.plain == "L  Dark"
            await pilot.press("ctrl+p", *"theme", "enter")
            assert app.theme == "graphite"
            assert app.query_one("#theme-switch").label.plain == "L  Light"
            assert await pilot.click("#nav-4")
            assert app.metric == "class_aware_any"
            assert await pilot.click("#mode")
            await pilot.press("t", "p")
            assert app.metric == "class_agnostic_at_5s" and app.rows[0].hits == 3
            await pilot.press("enter")
            assert isinstance(app.screen, Details)
            await pilot.press("escape", "l")
            assert app.theme == "paper"
            await pilot.resize_terminal(64, 24)
            await pilot.press("c", "t", "p")
            assert app.rows[0].hits == 4
            await pilot.press("question_mark", *"import", "enter", "escape")
            assert len(app.screen_stack) == 1

    asyncio.run(exercise())


def test_recording_buttons_show_next_action_and_fit_terminal(app):
    from textual.widgets import Button

    write_json(app.store.path("clip") / "meta.json", {"duration": 10})
    alert = {"t_on": 6, "hazards": ["glass_break"]}
    write_json(app.store.model_file("clip", app.model), {"episodes": {"home": [alert], "hospital": [alert]}})
    write_json(app.store.model_file("clip", app.model + "_board"), {"episodes": {"home": [alert]}})

    def check_buttons():
        # Check the painted cells. A correct label can still wrap off a one-line button.
        rows = app.screen._compositor.render_strips()
        for button in app.screen.query(Button):
            if button.is_on_screen and button.region.width:
                x, y, width, height = button.region
                assert button.label.plain in rows[y + height // 2].text[x:x + width], button.id

    async def exercise():
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.press("3")
            source = app.query_one("#source")
            differences = app.query_one("#differences")
            grid = app.query_one("#events")
            assert source.label.plain == "V  Show PC only"
            assert differences.label.plain == "D  Show mismatched alerts"
            check_buttons()
            assert await pilot.click("#source")
            assert app.source == "pc" and source.label.plain == "V  Show ESP32 only"
            await pilot.press("v")
            assert app.source == "board" and source.label.plain == "V  Compare PC + ESP32"
            check_buttons()
            await pilot.press("g")
            assert app.query_one("#import").label.plain == "A  Thêm tệp"
            assert app.query_one("#help").label.plain == "?  Lệnh"
            assert app.query_one("#theme-switch").label.plain == "L  Tối"
            assert source.label.plain == "V  So sánh cả 2"
            assert differences.label.plain == "D  Xem cảnh báo không khớp"
            for size in [(106, 31), (80, 24), (64, 24)]:
                await pilot.resize_terminal(*size)
                await pilot.pause()
                check_buttons()
            await pilot.press("l", "v", "d")
            assert app.query_one("#theme-switch").label.plain == "L  Sáng"
            assert app.source == "both" and grid.row_count == 1
            assert differences.label.plain == "D  Xem tất cả cảnh báo"
            check_buttons()
            await pilot.press("g")
            assert differences.label.plain == "D  Show all alerts"
            assert await pilot.click("#differences")
            assert grid.row_count == 2
            check_buttons()

    asyncio.run(exercise())


def test_short_clip_padding_notice_tracks_selection_and_language(app):
    write_json(app.store.path("a") / "meta.json", {"duration": 63422 / 32000})
    write_json(app.store.path("b") / "meta.json", {"duration": 2.0})

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3")
            title = app.query_one("#recording-title")
            assert "18 ms of silence" in str(title.content)
            assert app.query_one("#clips").get_row_at(0)[1] == "1.982s"
            await pilot.press("down")
            assert "silence" not in str(title.content)
            await pilot.press("up", "g")
            assert "18 ms im lặng" in str(title.content)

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
                assert not app.query_one("#alert-controls").display
                return
            assert app.source == "both" and grid.get_row_at(0)[-1] == "Match"
            await pilot.press("d")
            assert grid.row_count == 0
            assert "All alerts match." in str(app.query_one("#selected").content)
            assert await pilot.click("#differences")
            assert grid.row_count == 1
            await pilot.press("v", "v")
            assert app.source == "board"
            await pilot.press("x", "escape")
            assert len(list(app.store.path("clip").glob("alerts_*.csv"))) == 1

    asyncio.run(exercise())


@pytest.mark.parametrize("metric", ("class_aware_any", "class_aware_at_5s", "class_agnostic_any", "class_agnostic_at_5s"))
def test_published_sound_counts_sum_to_each_benchmark(metric, saved_benchmarks):
    rows = benchmark.published(metric)
    assert rows
    for row in rows:
        assert row.breakdown
        assert sum(c.hits for c in row.breakdown) == row.hits
        assert sum(c.events for c in row.breakdown) == row.events
        for c in row.breakdown:
            assert 0 <= c.correct <= c.alerts
            if not c.alerts:
                assert c.precision is None and c.f1 is None
    if metric == "class_aware_any":
        quiet = next(s for s in rows if (s.model, s.source, s.profile) == ("strix_4.0", "PC", "home"))
        glass = next(s for s in quiet.breakdown if s.key == "glass_break")
        assert glass.recall == pytest.approx(4 / 5)
        assert glass.precision == 0.5
        assert round(glass.f1 * 100, 2) == 61.54


def test_sound_precision_does_not_copy_a_group_approval_to_every_sound():
    from rsed.reallife.verdicts import sound_verdicts

    episode = {"span": [1, 4], "hazards": ["glass_break", "dog_bark"]}
    events = [{"start": 1, "end": 3, "hazard": "glass_break"}]
    assert dict(sound_verdicts(episode, "ok", events)) == {"glass_break": "ok", "dog_bark": "other_class"}
    assert dict(sound_verdicts(episode, "bad", events)) == {"glass_break": "bad", "dog_bark": "bad"}


@pytest.mark.parametrize("choice", ["y", "n", "escape"])
def test_video_prompt_and_import(app, monkeypatch, choice):
    from textual.widgets import Input
    from rsed.tui.controls import VideoChoice

    class Media:
        def tracks(self, path):
            return svc.MediaTracks(has_video=True)

        def extract(self, path, audio, preview, tracks):
            import soundfile as sf
            import numpy as np
            sf.write(audio, np.zeros(64000), 32000)
            if preview:
                preview.write_bytes(b"preview")

    monkeypatch.setattr(svc, "FFmpeg", Media)
    path = Path("my clip.MP4")
    path.write_bytes(b"original")

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "a")
            app.screen.query_one(Input).value = str(path)
            await pilot.press("enter")
            await wait_for_jobs(app)
            await pilot.pause()
            assert isinstance(app.screen, VideoChoice)
            if choice == "y":
                assert await pilot.click("#keep-video")
            else:
                await pilot.press(choice)
            await wait_for_jobs(app)
            await pilot.pause()
            assert path.read_bytes() == b"original"
            if choice == "escape":
                assert app.store.slugs() == []
                return
            assert app.slug == "my_clip"
            meta = app.store.meta(app.slug)
            assert meta["source_file"] == str(path.resolve())
            assert (app.store.path(app.slug) / "video.mp4").exists() == (choice == "y")
            assert bool(meta.get("video")) == (choice == "y")
            assert len(app.store.pcm(app.slug)) == 64000
            assert not list(app.store.root.rglob("*.wav"))

    asyncio.run(exercise())


def test_review_opens_selected_store_and_board_then_closes(app, monkeypatch):
    from http.client import HTTPConnection
    from urllib.parse import parse_qs, urlsplit
    from urllib.request import urlopen

    opened = []
    monkeypatch.setattr("rsed.tui.review.open_browser", lambda url: opened.append(url) or True)
    write_json(app.store.path("clip") / "meta.json", {"slug": "clip", "duration": 4, "title": "clip", "parts": []})
    for suffix in ("", "_board"):
        write_json(app.store.model_file("clip", app.model + suffix), {"episodes": {}})

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("p", "3", "v", "v")
            assert await pilot.click("#review")
            await wait_for_jobs(app)
            url = urlsplit(opened[0])
            assert url.hostname == "127.0.0.1" and url.fragment == "clip/1"
            assert parse_qs(url.query) == {"source": [app.model + "_board"], "profile": ["hospital"]}
            with urlopen(f"http://{url.netloc}/api/recordings", timeout=3) as response:
                assert b'"slug": "clip"' in response.read()
            for host, status in ((f"localhost:{url.port}", 200), ("evil.example", 403), (f"127.0.0.1.evil.example:{url.port}", 403)):
                connection = HTTPConnection("127.0.0.1", url.port, timeout=3)
                connection.request("GET", "/api/recordings", headers={"Host": host})
                assert connection.getresponse().status == status, host
                connection.close()
            await pilot.press("w")
            await wait_for_jobs(app)
            assert opened[1] == opened[0]
        assert app.review.server is None

    asyncio.run(exercise())


def test_media_probe_ignores_cover_art_and_rejects_silent_video(monkeypatch):
    import json
    import subprocess

    streams = [{"codec_type": "video", "disposition": {"attached_pic": 1}}]

    def probe(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"streams": streams}))

    monkeypatch.setattr(subprocess, "run", probe)
    ff = svc.FFmpeg("ffmpeg")
    with pytest.raises(ValueError, match="no audio track"):
        ff.tracks(Path("video.mp4"))
    streams.append({"codec_type": "audio", "start_time": "0.5", "duration": "5.0"})
    assert ff.tracks(Path("cover.m4a")) == svc.MediaTracks(False, 5.5)


def test_media_conversion_failure_never_commits_partial_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = Path("recording.mp4")
    path.write_bytes(b"original")

    def fail(self, src, audio, preview, tracks):
        audio.write_bytes(b"partial audio")
        preview.write_bytes(b"partial video")
        raise ValueError("decode failed")

    monkeypatch.setenv("RSED_FFMPEG", "ffmpeg")
    monkeypatch.setattr(svc.FFmpeg, "extract", fail)
    store = RecordingStore.named("demo")
    with pytest.raises(ValueError, match="decode failed"):
        svc.import_audio(store, path, keep_video=True, tracks=svc.MediaTracks(True))
    assert not list(store.root.iterdir()) and path.read_bytes() == b"original"


def test_live_mic_explicit_start_save_and_discard(app, monkeypatch):

    from rsed.reallife import live, microphone

    devices = [microphone.Microphone(name, "unused", ()) for name in ("Built-in", "USB")]
    monkeypatch.setattr(microphone, "microphones", lambda: devices)
    started = []

    def record(store, model, mic, stop, discard, update, interrupted, **options):
        started.append(mic.name)
        update(2.0, 1024, [live.Window(2.0, {"home": ("glass_break",), "hospital": ()}, {"home"})])
        assert stop.wait(timeout=5)
        if discard.is_set():
            return None
        write_json(store.path("mic_test") / "meta.json", {"duration": 2.0})
        write_json(store.model_file("mic_test", model),
                   {"episodes": {"home": [{"t_on": 2.0, "hazards": ["glass_break"]}]}})
        return "mic_test"

    monkeypatch.setattr(live, "record", record)

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            assert await pilot.click("#microphone")
            await wait_for_jobs(app)
            assert app.page == 6 and len(app.screen_stack) == 1
            assert not started
            app.mic.inputs.value = 1
            await pilot.press("r")
            await pilot.pause()
            assert started == ["USB"]
            assert "Glass break" in str(app.screen.query_one("#mic-window").content)
            assert "dBFS" in str(app.screen.query_one("#mic-level").content)
            await pilot.press("3")
            assert app.page == 3 and app.mic.recording
            assert not app.query("#record-mic")
            assert "REC" in str(app.query_one("#mic-indicator").content)
            assert app.query_one("#stop").display
            assert await pilot.click("#nav-6")
            assert await pilot.click("#mic-stop")
            await wait_for_jobs(app)
            await pilot.pause()
            assert (app.page, app.slug, app.source) == (6, "mic_test", "pc")
            assert app.query_one("#events").row_count == 1
            await pilot.press("3", "6")
            assert app.mic.inputs.value == 1
            app.mic.inputs.value = 0
            await wait_for_jobs(app)
            await pilot.press("r", "x")
            await wait_for_jobs(app)
            assert started == ["USB", "Built-in"]
            assert app.store.slugs() == ["mic_test"]
            await pilot.press("1", "m", "escape")
            assert app.page == 6 and not app.busy
            assert len(started) == 2

    asyncio.run(exercise())


def test_live_mic_on_esp32(app, monkeypatch):
    from contextlib import contextmanager
    from rsed.reallife import live, microphone
    from rsed.reallife.board import board_model
    from rsed.tui import connection

    monkeypatch.setattr(microphone, "microphones", lambda: [microphone.Microphone("USB", "unused", ())])
    boards, lost = [], []

    @contextmanager
    def connected(port):
        yield port, "board"

    def record(store, model, mic, stop, discard, update, interrupted, board=None, **options):
        boards.append(board)
        if len(boards) == 1:
            raise live.WrongFirmware("other bundle")
        slug = f"mic_{len(boards)}"
        write_json(store.path(slug) / "meta.json", {"duration": 2.0})
        for name in (model, *(() if lost else (board_model(model),))):
            write_json(store.model_file(slug, name), {"episodes": {"home": [{"t_on": 2.0, "hazards": ["glass_break"]}]}})
        return slug

    monkeypatch.setattr(connection, "connected", connected)
    monkeypatch.setattr(live, "record", record)
    app.port = "/dev/test"

    async def exercise():
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.press("6")
            await wait_for_jobs(app)
            state = app.query_one("#mic-state")
            app.query_one("#mic-target").value = "board"
            await pilot.pause()
            assert "Connect the ESP32" in str(state.content)
            spec = app.specs[app.model][0]
            for detector, hint in (("other", "Press F on page 2 to install strix_4.0"), (spec.name, "Press R to send")):
                app.device_result({"detector": detector})
                await pilot.pause()
                assert hint in str(state.content)
            await pilot.press("r")
            await wait_for_jobs(app)
            assert "It must match strix_4.0" in str(app.query_one("#status").content)
            await pilot.press("r")
            await wait_for_jobs(app)
            assert (app.slug, app.source, boards) == ("mic_2", "board", ["board"] * 2)
            lost.append(True)
            await pilot.press("r")
            await wait_for_jobs(app)
            await pilot.pause()
            assert app.source == "pc" and "PC result only" in str(state.content)
            app.query_one("#mic-target").value = "pc"
            await pilot.pause()
            assert "stay on this computer" in str(state.content)

    asyncio.run(exercise())


def test_live_alerts_reach_the_user_on_any_page(app, monkeypatch):
    from textual.widgets import SelectionList
    from rsed.reallife import live, microphone
    from rsed.tui import alerts

    monkeypatch.setattr(microphone, "microphones", lambda: [microphone.Microphone("USB", "unused", ())])
    sent, shown, feed = [], [], []
    monkeypatch.setattr("rsed.tui.microphone.deliver", lambda title, body, **ways: sent.append((title, ways)))
    monkeypatch.setattr(app, "notify", lambda *args, **kwargs: shown.append(kwargs.get("title")))

    def record(store, model, mic, stop, discard, update, interrupted, **options):
        feed.append(update)
        stop.wait(timeout=20)

    monkeypatch.setattr(live, "record", record)

    async def exercise():
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.press("6")
            await wait_for_jobs(app)
            await pilot.press("ctrl+n")
            await pilot.pause()
            for size in ((64, 24), (100, 30)):
                await pilot.resize_terminal(*size)
                await pilot.pause()
                assert app.screen.query_one("#alert-save").region.bottom < size[1]
            app.screen.query_one("#alert-sounds", SelectionList).deselect("dog_bark")
            app.screen.query_one("#alert-ways", SelectionList).deselect("chime")
            assert await pilot.click("#alert-save")
            await pilot.pause()
            assert app.page == 6 and "Dog bark" in str(app.query_one("#mic-rule").content)
            await pilot.press("r", "3")
            await until(pilot, lambda: feed)

            def hear(end, quiet, hospital=()):
                app.mic.update_stream(end, 1000, [live.Window(end, {"home": quiet, "hospital": hospital}, set())])

            hear(2.0, (), ("glass_break",))  # The other profile does not alert.
            hear(3.0, ("dog_bark",))
            assert not sent and not shown and app.mic.count == 1
            hear(4.0, ("dog_bark", "glass_break"))  # No onset: the dog already started this episode.
            hear(5.0, ("glass_break",))
            hear(14.0, ("glass_break",))
            await pilot.pause()
            assert shown == ["Glass break"]
            assert sent == [("Glass break", dict(chime=False, desktop=True))]
            assert "Glass break" in str(app.query_one("#mic-indicator").content) and app.page == 3
            hear(24.0, ("glass_break",))
            assert shown == ["Glass break"] * 2 and app.mic.count == 3
            await pilot.press("6", "ctrl+n")  # Also while the microphone is on.
            await pilot.pause()
            assert isinstance(app.screen, alerts.AlertSettings)
            await pilot.press("escape", "escape")
            await wait_for_jobs(app)
            assert "silenced" in str(app.query_one("#mic-history").content)
        assert app.state.prefs.muted == ("dog_bark",) and not app.state.prefs.alert_chime

    asyncio.run(exercise())


def test_monitoring_session(app, monkeypatch):
    from textual.widgets import DataTable
    from rsed.reallife import live, microphone
    from rsed.reallife.monitor import AlertLog

    monkeypatch.setattr(microphone, "microphones", lambda: [microphone.Microphone("USB", "unused", ())])
    monkeypatch.setattr("rsed.tui.microphone.deliver", lambda *args, **ways: None)
    heard, shown = Event(), []

    def record(store, model, mic, stop, discard, update, interrupted, *, keep, notice, published):
        assert keep == "alerts"
        log = AlertLog(store.alert_log, model)
        log.write("started")
        alert, = update(3725.0, 1000, [live.Window(3725.0, {"home": ("glass_break",)}, set())])
        log.alert(alert, "PC", "alert_1")
        assert alert.loud == ("glass_break",) and alert.title.startswith("Glass break · 20")
        write_json(store.path("alert_1") / "meta.json", {"duration": 20.0, "title": alert.title})
        write_json(store.model_file("alert_1", model), {"episodes": {"home": [{"t_on": 12, "hazards": ["glass_break"]}]}})
        published("alert_1")
        notice("Device unplugged", "Trying again every few seconds.")
        heard.set()
        stop.wait(timeout=20)

    monkeypatch.setattr(live, "record", record)
    write_json(app.store.path("mine") / "meta.json", {"duration": 3.0})
    write_json(app.store.model_file("mine", app.model), {"episodes": {"home": [{"t_on": 2, "hazards": ["alarm"]}]}})

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("6")
            await wait_for_jobs(app)
            app.query_one("#mic-keep").value = "alerts"
            await pilot.pause()
            assert "Start listening" in str(app.query_one("#mic-start").label)
            assert "around each alert" in str(app.query_one("#mic-state").content)
            await pilot.press("r")
            await until(pilot, heard.is_set)
            assert "1:02:05" in str(app.query_one("#mic-indicator").content)
            assert "Trying again" in str(app.query_one("#mic-state").content)
            assert not app.query_one("#mic-discard").display
            # Recordings stay usable during a long session, and a new one does not move the selection.
            assert app.slug == "mine" and set(app.clips) == {"mine", "alert_1"}
            monkeypatch.setattr(app, "open_playback", lambda folder: shown.append(folder.name))
            await pilot.press("3", "space")
            assert shown == ["mine"] and not app.unavailable("timeline") and app.unavailable("detect")
            await pilot.press("ctrl+e")
            await pilot.pause()
            grid = app.screen.query_one("#alert-log-rows", DataTable)
            assert [str(c) for c in grid.get_row_at(0)][1:] == ["Glass break", "Quiet", "✓"]
            assert "Listening started" in str(grid.get_row_at(1)[1])
            await pilot.press("enter")
            await pilot.pause()
            assert (app.page, app.slug) == (3, "alert_1") and app.mic.recording
            await pilot.press("6", "escape")
            await wait_for_jobs(app)
            assert "Listened for 1:02:05" in str(app.query_one("#mic-state").content)
            assert "1 recordings saved" in str(app.query_one("#mic-state").content)
        assert app.state.prefs.keep == "alerts"

    asyncio.run(exercise())


@pytest.mark.parametrize("choice", ["recover-draft", "drop-draft", "cancel"])
def test_offer_an_unfinished_recording(app, monkeypatch, choice):
    import os
    from rsed.reallife import drafts

    draft = drafts.Draft.create(app.store, "mic_cut", "Microphone · USB", app.model)
    draft.audio.write(np.ones(64000, np.int16))
    draft.close()
    os.utime(draft.folder / drafts.WAV, (1, 1))
    monkeypatch.setattr(drafts, "pc_result", lambda staging, target, slug, model: [])

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.pause()
            assert "Unfinished recording" in str(app.screen.query_one(".heading").content)
            await pilot.click("#" + choice)
            await wait_for_jobs(app)
            await pilot.pause()
            assert len(app.screen_stack) == 1
            assert list(app.clips) == (["mic_cut"] if choice == "recover-draft" else [])
            assert bool(drafts.unfinished(app.store)) == (choice == "cancel")

    asyncio.run(exercise())


def test_alert_delivery_is_best_effort(monkeypatch):
    import base64
    import subprocess
    from rsed.tui import alerts

    calls = []
    monkeypatch.setattr(alerts.shutil, "which", lambda name: name)
    monkeypatch.setattr(alerts, "ffplay", lambda: None)
    monkeypatch.setattr(alerts.subprocess, "run", lambda command, **options: calls.append(command))
    monkeypatch.setenv("WSL_DISTRO_NAME", "Ubuntu")
    assert alerts.deliver("<Kính> & vỡ", "$(x)", chime=True, desktop=True) == ["Install FFmpeg with F2 to hear alerts."]
    script = base64.b64decode(calls[0][-1]).decode("utf-16-le")
    xml = base64.b64decode(script.split("FromBase64String('")[1].split("'")[0]).decode()
    assert "<text>&lt;Kính&gt; &amp; vỡ</text><text>$(x)</text>" in xml and "$(x)" not in script
    monkeypatch.delenv("WSL_DISTRO_NAME")
    monkeypatch.setattr(alerts.sys, "platform", "linux")
    alerts.desktop_message("-title", "body")
    assert calls[1] == ["notify-send", "--app-name=RSED", "--", "-title", "body"]

    def fail(command, **options):
        raise subprocess.TimeoutExpired(command, 15)

    monkeypatch.setattr(alerts.subprocess, "run", fail)
    assert len(alerts.deliver("a", "b", chime=False, desktop=True)) == 1


def test_live_mic_missing_ffmpeg(app, monkeypatch):
    from rsed.reallife import microphone

    def missing():
        raise FileNotFoundError("ffmpeg not found")

    monkeypatch.setattr(microphone, "microphones", missing)

    async def exercise():
        async with app.run_test(size=(64, 24)) as pilot:
            await pilot.press("m")
            await wait_for_jobs(app)
            assert "ffmpeg not found" in str(app.screen.query_one("#mic-state").content)
            # The microphone on an ESP32 does not need FFmpeg.
            assert app.mic.board_input and not app.screen.query_one("#mic-start").disabled
            app.device_result({"detector": "Strix 4.0", "mic": "i2s"})
            await pilot.pause()
            assert "press R" in str(app.screen.query_one("#mic-state").content)
            await pilot.press("escape")
            assert len(app.screen_stack) == 1 and not app.clips

    asyncio.run(exercise())


def test_vietnamese_workspace_and_language_switch(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.reallife import microphone

    scans = []

    def devices():
        scans.append(True)
        return [microphone.Microphone("USB", "unused", ())]

    monkeypatch.setattr(microphone, "microphones", devices)
    monkeypatch.chdir(tmp_path)
    app = RsedApp(store="demo", lang="vi")
    write_json(app.store.path("clip") / "meta.json", {"duration": 10})
    write_json(app.store.model_file("clip", app.model),
               {"episodes": {"hospital": [{"t_on": 6, "hazards": ["glass_break"]}]}})

    async def exercise():
        async with app.run_test(size=(104, 32)) as pilot:
            assert not scans
            assert "Thu âm" in str(app.query_one("#nav-6").label)
            assert "Chưa có điểm" in str(app.query_one("#recall").content)
            await pilot.press("3")
            assert app.query_one("#events").get_row_at(0)[1:] == ["Bệnh viện", "Kính vỡ"]
            await pilot.press("4", "c", "t", "p", "down")
            before = (app.metric, app.profile, app.model, app.slug, app.query_one("#scores").cursor_row)
            assert before[:2] == ("class_agnostic_at_5s", "hospital")
            assert await pilot.click("#language")
            await pilot.pause()
            assert app.page == 4 and app.tr.lang == "en"
            assert before == (app.metric, app.profile, app.model, app.slug, app.query_one("#scores").cursor_row)
            await pilot.press("g", "question_mark", *"thu am", "enter")
            await wait_for_jobs(app)
            assert app.page == 6 and "Bắt đầu thu" in str(app.query_one("#mic-start").label)
            assert len(scans) == 1
            await pilot.press("f5")
            await wait_for_jobs(app)
            assert len(scans) == 2

    asyncio.run(exercise())


def test_missing_serial_port_guidance_and_reconnect(app, monkeypatch):
    import errno

    def missing(port):
        raise OSError(errno.ENOENT, "could not open port", port)

    app.port = "/dev/ttyACM0"
    monkeypatch.setenv("WSL_DISTRO_NAME", "Ubuntu")
    monkeypatch.setattr(svc, "probe", missing)
    notifications = []
    monkeypatch.setattr(app, "notify", lambda *args, **kwargs: notifications.append(args))

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            for _ in range(2):
                await pilot.press("u")
                await wait_for_jobs(app)
            device = app.query_one("#device")
            assert device.content.count("usbipd attach --wsl --busid <BUSID>") == 1
            assert app.port in device.content and not notifications
            await pilot.press("g")
            assert "Không tìm thấy cổng" in device.content
            monkeypatch.delenv("WSL_DISTRO_NAME")
            await pilot.press("u")
            await wait_for_jobs(app)
            assert "usbipd" not in device.content
            monkeypatch.setattr(svc, "probe", lambda port: {"detector": "Strix 4.0"})
            await pilot.press("u")
            await wait_for_jobs(app)
            assert "Strix 4.0" in device.content and not app.missing_port

    asyncio.run(exercise())


def test_recordings_browse_preview_and_run_bundled_samples(app, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    from rsed.tui import player
    from rsed.samples import SAMPLES

    monkeypatch.setattr(player, "ffplay", lambda: "unused")
    monkeypatch.setattr(player.Player, "on_mount", lambda self: None)

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "down", "g")
            grid = app.query_one("#sample-list")
            assert grid.display and grid.has_focus and grid.row_count == len(SAMPLES)
            assert grid.get_row_at(1)[:2] == ["Chó sủa", "dog_bark.mp3"]
            assert not app.query_one("#clips").display
            assert await pilot.click("#preview-sample")
            assert isinstance(app.screen, player.Player)
            assert app.screen.audio.duration == pytest.approx(10)
            await pilot.press("escape")
            assert not app.store.slugs()
            await pilot.press("enter")
            await wait_for_jobs(app)
            assert app.slug == "dog_bark" and app.available == {"pc"}
            assert not grid.display and app.query_one("#clips").has_focus
            assert app.store.slugs() == ["dog_bark"] and app.store.labels_of(app.slug)["events"]
            await pilot.press("4", "e")
            await wait_for_jobs(app)
            assert app.rows[0].recordings == 1
            await pilot.press("shift+e")
            await wait_for_jobs(app)
            assert app.rows[0].recordings == 3
            assert set(app.store.slugs()) == set(SAMPLES)
    asyncio.run(exercise())


@pytest.mark.parametrize("method", ["keyboard", "mouse"])
def test_empty_benchmark_runs_and_scores_samples(app, method):
    pytest.importorskip("ai_edge_litert")
    from rsed.samples import SAMPLES

    async def exercise():
        async with app.run_test(size=(80, 24) if method == "keyboard" else (120, 36)) as pilot:
            await pilot.press("4")
            assert "Run & score" in app.query_one("#evaluate").label.plain
            assert not app.store.slugs() and not app.rows
            if method == "keyboard":
                await pilot.press("e")
            else:
                assert await pilot.click("#evaluate")
            await wait_for_jobs(app)
            assert app.page == 4 and app.query_one("#scores").has_focus
            assert app.rows[0].events == app.rows[0].recordings == len(SAMPLES)
            assert app.rows[0].recall == 1 and app.rows[0].f1 is not None
            assert {s.key for s in app.rows[0].breakdown if s.events} == set(SAMPLES)
            for slug in SAMPLES:
                assert app.store.model_file(slug, app.model).exists()
            await pilot.press("t", "p", "c")
            assert app.rows[0].profile == "hospital" and app.metric == "class_agnostic_at_5s"
            await pilot.press("3")
            assert app.query_one("#clips").row_count == len(SAMPLES)
    asyncio.run(exercise())


def test_existing_recordings_do_not_trigger_a_sample_benchmark(app):
    write_json(app.store.path("mine") / "meta.json", {"duration": 10, "title": "Mine"})

    async def exercise():
        async with app.run_test() as pilot:
            await pilot.press("3")
            assert not app.query_one("#sample-list").display
            assert app.query_one("#more-samples").display
            await pilot.press("4")
            assert not app.query_one("#score-samples").display
            await pilot.press("e")
            await wait_for_jobs(app)
            assert app.store.slugs() == ["mine"] and not app.rows
    asyncio.run(exercise())


def test_same_alert_time_with_different_end_is_a_mismatch():
    from rsed.tui.comparison import compare_alerts
    from rsed.tui.events import group_events

    def run(end):
        return {"episodes": {"hospital": [{"t_on": 6., "span": [4., end], "hazards": ["glass_break"]}]}}
    rows = compare_alerts(run(10.), run(9.))
    assert rows[0].verdict == "Span"
    assert len(group_events(rows, "both", True)) == 1


class SettingsBoard:
    """The requests that the settings dialog and the alert log send."""
    def __init__(self):
        from rsed.runtime.board import MicSettings
        self.kept, self.now, self.peak, self.applied = MicSettings(), MicSettings(), 900, []
        self.alerts = 2

    def info(self):
        return dict(detector="Strix 4.0", mic=self.now.source, events=str(self.alerts), sites=["home", "hospital"],
                    hazards=["explosion", "glass_break"])

    def settings(self):
        return self.now

    def apply(self, settings, *, save=False):
        self.now = settings
        self.applied.append((settings, save))
        if save:
            self.kept = settings

    def live(self, window=0, block=0, **options):
        from rsed.runtime.board import LiveReply
        return LiveReply(1, 1, 0, [], block, np.full(320, self.peak, np.int16))

    def events(self, keep=0):
        from rsed.runtime.board import BoardEvent
        found = [BoardEvent(5, 0, 0b10, 0b10)] * self.alerts
        if keep:
            self.alerts = 0
        return 10, 0, found


@pytest.fixture
def wired_board(app, monkeypatch):
    from contextlib import contextmanager
    from rsed.reallife import microphone
    from rsed.tui import board_mic, connection
    board = SettingsBoard()

    @contextmanager
    def connected(port, **options):
        yield port, board

    level = board_mic.level
    monkeypatch.setattr(connection, "connected", connected)
    monkeypatch.setattr(microphone, "microphones", lambda: [microphone.Microphone("USB", "unused", ())])
    monkeypatch.setattr(board_mic, "level", lambda board, settings: level(board, settings, 0.01))
    monkeypatch.setattr(board_mic, "sleep", lambda seconds: None)
    monkeypatch.setattr("rsed.tui.services.probe", lambda port, **options: board.info())
    app.port = "/dev/test"
    return board


@pytest.mark.parametrize("size", [(64, 24), (110, 30)])
def test_choose_the_microphone_of_the_board(app, wired_board, size):
    from textual.widgets import Input, Select
    board = wired_board

    async def exercise():
        async with app.run_test(size=size) as pilot:
            async def settle():
                await pilot.pause()
                await wait_for_jobs(app)
                await pilot.pause()

            def note():
                return str(app.screen.query_one("#board-mic-note").content)

            await pilot.press("6")
            await settle()
            state = app.query_one("#mic-state")
            app.query_one("#mic-device", Select).value = 1
            for info, hint in (({}, "Connect the ESP32"), ({"detector": "Strix 4.0"}, "press F"),
                               ({"detector": "Strix 4.0", "mic": "error"}, "Check its pins"),
                               ({"detector": "Strix 4.0", "mic": "none"}, "Ctrl+B")):
                app.device_result(info)
                await pilot.pause()
                assert hint in str(state.content)
            assert app.query_one("#mic-board").display and not app.query_one("#mic-rescan").display
            await pilot.press("ctrl+b")
            await settle()
            screen = app.screen
            save, test = screen.query_one("#board-mic-save"), screen.query_one("#board-mic-test")
            assert test.disabled and not screen.query_one("#row-clk").display
            assert save.region.bottom <= size[1] - 1  # Reachable on the smallest terminal
            screen.query_one("#source", Select).value = "i2s"
            await pilot.pause()
            pins = [screen.query_one("#" + pin, Input) for pin in ("clk", "ws", "din")]
            assert [pin.value for pin in pins] == ["4", "5", "6"] and all(pin.content_size.height == 1 for pin in pins)
            screen.query_one("#din", Input).value = "35"  # PSRAM
            await pilot.pause()
            save.press()
            await settle()
            assert "Use GPIO" in note() and not board.applied
            screen.query_one("#din", Input).value = "7"
            screen.query_one("#alert_pin", Input).value = "48"
            await pilot.pause()
            for peak, text in ((900, "microphone works"), (0, "No signal"), (32767, "Lower the gain"), (20, "Raise the gain")):
                board.peak = peak
                test.press()
                await settle()
                assert text in note()
            assert not any(saved for _, saved in board.applied)
            screen.query_one("#board-alert-test").press()
            await settle()
            assert [s.alert_low for s, _ in board.applied[-2:]] == [True, False]
            # Leaving without saving gives the board its old settings back.
            await pilot.press("escape")
            await settle()
            assert board.now == board.kept and board.now.source == "none" and len(app.screen_stack) == 1
            await pilot.press("ctrl+b")
            await settle()
            app.screen.query_one("#source", Select).value = "pdm"
            await pilot.pause()
            assert not app.screen.query_one("#row-ws").display
            app.screen.query_one("#board-mic-save").press()
            await settle()
            assert (board.kept.source, board.kept.clk, board.kept.ws, board.kept.din) == ("pdm", 42, -1, 41)
            assert len(app.screen_stack) == 1 and "heard without the PC: 2" in str(state.content)

    asyncio.run(exercise())


@pytest.mark.parametrize("size", [(64, 24), (110, 30)])
def test_connect_the_board_to_wifi(app, wired_board, monkeypatch, size):
    from textual.widgets import Input, Select
    from rsed.reallife import board_wifi
    from rsed.runtime.board import WifiStatus
    board, sent = wired_board, []
    board.network = WifiStatus("off", "", "", False, 0, "", 0, 0)
    info = board.info
    monkeypatch.setattr(board_wifi, "sleep", lambda seconds: None)

    def join(name, password=""):
        sent.append((name, password))
        board.network = (WifiStatus("waiting", "password", name, False, 0, "", 0, 0) if password == "wrong-password" else
                         WifiStatus("joined" if name else "off", "", name, not password, -50, "10.0.0.2", 0, 1766570000))
        return board.network

    board.wifi, board.join_wifi, board.forget_wifi = lambda: board.network, join, lambda: join("")

    async def exercise():
        async with app.run_test(size=size) as pilot:
            async def settle():
                await pilot.pause()
                await wait_for_jobs(app)
                await pilot.pause()

            def note():
                return str(app.screen.query_one("#board-wifi-note").content)

            await pilot.press("5")
            app.device_result(info())
            await pilot.pause()
            assert not app.query_one("#board-wifi").display  # Older firmware
            await pilot.press("ctrl+l")
            await settle()
            assert len(app.screen_stack) == 1
            board.info = lambda: dict(info(), wifi=board.network.state)
            app.device_result(board.info())
            await pilot.pause()
            assert app.query_one("#board-wifi").display and app.query_one("#board-wifi").region.right <= size[0]
            await pilot.press("ctrl+l")
            await settle()
            screen = app.screen
            connect = screen.query_one("#wifi-connect")
            assert "Not set up" in note() and connect.region.bottom <= size[1] - 1
            assert screen.query_one("#wifi-forget").disabled
            connect.press()
            await settle()
            assert "Type the name" in note() and not sent
            screen.query_one("#wifi-name", Input).value = "Home"
            connect.press()
            await settle()
            assert "Type the password" in note() and not sent
            secret = screen.query_one("#wifi-password", Input)
            assert secret.password
            for password, text in (("short", "8 to 63"), ("wrong-password", "did not accept"), ("right-password", "10.0.0.2")):
                secret.value = password
                connect.press()
                await settle()
                assert text in note() and password not in note()
            assert sent == [("Home", "wrong-password"), ("Home", "right-password")]
            screen.query_one("#wifi-open", Select).value = True
            await pilot.pause()
            assert not screen.query_one("#row-wifi-password").display
            connect.press()
            await settle()
            assert sent[-1] == ("Home", "")
            screen.query_one("#wifi-forget").press()
            await settle()
            assert sent[-1] == ("", "") and "Not set up" in note() and screen.query_one("#wifi-forget").disabled
            await pilot.press("escape")
            await settle()
            assert len(app.screen_stack) == 1

    asyncio.run(exercise())


@pytest.mark.parametrize("size", [(64, 24), (110, 30)])
def test_choose_the_mqtt_server_of_the_board(app, wired_board, monkeypatch, tmp_path, size):
    from dataclasses import replace
    from textual.widgets import Input, Select
    from rsed.reallife import board_mqtt
    from rsed.tui.i18n import Translator
    from rsed.runtime import board as runtime
    from rsed.runtime.board import MqttStatus
    board, sent = wired_board, []
    board.server = MqttStatus("off", "", "", 0, "", False, "", 0, 0)
    info = board.info
    monkeypatch.setattr(board_mqtt, "sleep", lambda seconds: None)
    monkeypatch.setattr(runtime, "read_ca", lambda path: path.read_bytes())

    def use(host, port=8883, user="", password="", ca=None):
        sent.append((host, port, user, password, ca))
        good = password != "wrong"
        board.server = MqttStatus("connected" if good else "retrying", "" if good else "login", host, port, user, bool(ca),
                                  "0a1b2c3d", 12, 0)
        return board.server

    def forget():
        sent.append("forget")
        board.server = MqttStatus("off", "", "", 0, "", False, "0a1b2c3d", 0, 0)

    def test():
        sent.append("test")
        board.server = replace(board.server, test="confirmed")
        return board.server

    board.mqtt, board.use_mqtt, board.forget_mqtt, board.test_mqtt = lambda: board.server, use, forget, test

    async def exercise():
        async with app.run_test(size=size) as pilot:
            async def settle():
                await pilot.pause()
                await wait_for_jobs(app)
                await pilot.pause()

            def note():
                return str(app.screen.query_one("#board-mqtt-note").content)

            await pilot.press("5")
            app.device_result(info())
            await pilot.pause()
            assert not app.query_one("#board-mqtt").display  # Older firmware
            await pilot.press("ctrl+o")
            await settle()
            assert len(app.screen_stack) == 1
            board.info = lambda: dict(info(), wifi="joined", mqtt=board.server.state)
            app.device_result(board.info())
            await pilot.pause()
            assert app.query_one("#board-mqtt").display and app.query_one("#board-mqtt").region.right <= size[0]
            await pilot.press("ctrl+o")
            await settle()
            screen = app.screen
            connect, forget, trial = (screen.query_one("#mqtt-" + name) for name in ("connect", "forget", "test"))
            server, user, secret, ca = (screen.query_one("#mqtt-" + name, Input) for name in ("server", "user", "password", "ca"))
            assert "Not set up" in note() and forget.disabled and trial.disabled and secret.password and not ca.parent.display

            panel, close = screen.query_one("#board-mqtt-panel"), list(screen.query(".dialog-actions Button"))[-1]

            async def press(expected):
                connect.press()
                await settle()
                assert expected in note() and not (secret.value and secret.value in note())
                assert connect.region.bottom <= size[1] - 1 and close.region.right < panel.region.right

            await press("Type the name of the server")
            server.value = "mqtts://example.com"
            await press("name:port")
            server.value, user.value = "mqtt.example.com:1234", "ward-3"
            await press("Type the password")
            assert not sent
            secret.value = "wrong"
            await press("did not accept")
            secret.value = "right"
            await press("rsed/0a1b2c3d/alerts")
            assert "12" in note() and [row[:4] for row in sent] == [("mqtt.example.com", 1234, "ward-3", "wrong"),
                                                                     ("mqtt.example.com", 1234, "ward-3", "right")]
            screen.query_one("#mqtt-own-ca", Select).value = True
            await pilot.pause()
            assert ca.parent.display
            await press("Choose the certificate file")
            ca.value = str(tmp_path / "ca.crt")
            (tmp_path / "ca.crt").write_bytes(b"certificate")
            await press("rsed/0a1b2c3d/alerts")
            assert sent[-1][4] == tmp_path / "ca.crt" and board.server.own_ca
            trial.press()
            await settle()
            assert sent[-1] == "test" and "confirmed the test message" in note() and "Connected" in note()
            assert connect.region.bottom <= size[1] - 1
            for app.tr in (Translator("vi"), Translator("en")):  # The longest note
                screen.show_status(replace(board.server, state="retrying", problem="certificate", lost=3))
                await pilot.pause()
                assert "3" in note() and connect.region.bottom <= size[1] - 1
            await pilot.press("escape")
            await settle()
            await pilot.press("ctrl+o")  # The saved server fills the fields. The password stays empty.
            await settle()
            screen = app.screen
            assert screen.query_one("#mqtt-server", Input).value == "mqtt.example.com:1234"
            assert screen.query_one("#row-mqtt-ca").display and not screen.query_one("#mqtt-password", Input).value
            screen.query_one("#mqtt-forget").press()
            await settle()
            assert sent[-1] == "forget" and "Not set up" in note() and screen.query_one("#mqtt-forget").disabled
            await pilot.press("escape")
            await settle()
            assert len(app.screen_stack) == 1

    asyncio.run(exercise())


def test_a_restart_keeps_the_alerts_of_the_board(app, wired_board):
    from dataclasses import replace
    from rsed.reallife.monitor import read_log
    board, order = wired_board, []
    board.now = replace(board.now, source="i2s", clk=4, ws=5, din=6)

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            app.device_result(board.info())
            app.flash_job("Check ESP32", lambda watch: order.append(board.alerts), lambda _: None)
            await wait_for_jobs(app)
            board.alerts = 2
            app.flash_job("Flash model", lambda watch: order.append(board.alerts), lambda _: None, dict(folder=None))
            await wait_for_jobs(app)
            await pilot.pause()

    asyncio.run(exercise())
    assert order == [0, 2] and len(read_log(app.store.alert_log)) == 2


def test_listen_with_the_microphone_of_the_board(app, wired_board, monkeypatch):
    from dataclasses import replace
    from textual.widgets import Select
    from rsed.reallife import live
    from rsed.reallife.board_mic import BoardMicrophone
    from rsed.reallife.monitor import read_log
    board, runs = wired_board, []
    board.now = board.kept = replace(board.now, source="i2s", clk=4, ws=5, din=6)

    def record(store, model, mic, stop, discard, update, interrupted, *, board=None, **options):
        runs.append((type(mic), board is mic))
        assert mic.board.now.muted == 0b10 and mic.board.kept == mic.board.now

    monkeypatch.setattr(live, "record", record)
    app.remember(muted=("glass_break",))

    async def exercise():
        async with app.run_test(size=(110, 30)) as pilot:
            await pilot.press("6")
            await wait_for_jobs(app)
            app.device_result(board.info())
            app.query_one("#mic-device", Select).value = 1
            await pilot.pause()
            await pilot.press("ctrl+e")
            await pilot.pause()
            app.screen.query_one("#alert-board").press()
            await pilot.pause()
            await wait_for_jobs(app)
            await pilot.pause()
            assert app.screen.query_one("#alert-log-rows").row_count == 2 and not board.alerts
            await pilot.press("escape")
            await pilot.pause()
            assert "without the PC" not in str(app.query_one("#mic-state").content)
            for target in ("pc", "board"):
                app.query_one("#mic-target", Select).value = target
                board.alerts = 1
                await pilot.pause()
                await pilot.press("r")
                await wait_for_jobs(app)
                await pilot.pause()
            assert runs == [(BoardMicrophone, False), (BoardMicrophone, True)] and not board.alerts
            assert len(read_log(app.store.alert_log)) == 4
            assert sum(saved for _, saved in board.applied) == 1  # Only a changed rule reaches the flash.
        assert app.state.prefs.microphone == "ESP32 microphone"

    asyncio.run(exercise())
