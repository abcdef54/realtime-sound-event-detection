"""User workflows in a disposable recording library. No audio hardware is opened."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pytest
import soundfile as sf

from rsed.recordings import SR, RecordingStore, write_json
from rsed.tui import services as svc


@pytest.fixture
def app(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    monkeypatch.chdir(tmp_path)
    return RsedApp(store="demo", state_dir=tmp_path / "preferences")


async def idle(app, pilot):
    async def wait():
        while app.busy or len(app.workers):
            await asyncio.sleep(0.02)
        await pilot.pause()
    await asyncio.wait_for(wait(), timeout=20)


def test_picker_paths_and_folder_tree(tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.browser import parse_paths, folder_files

    sub = tmp_path / "Âm thanh"
    sub.mkdir()
    for name in ("Clip 1.wav", "2.mp4", "file.txt", ".hidden.mp3"):
        (sub / name).touch()
    paths = [sub / "Clip 1.wav", sub / "2.mp4"]
    assert parse_paths('"Clip 1.wav" "2.mp4"', sub) == paths
    assert parse_paths(r"Clip\ 1.wav", sub) == paths[:1]
    assert parse_paths("Clip 1.wav", sub) == paths[:1]
    assert set(folder_files(tmp_path)) == set(paths)


def test_multi_file_keyboard_selection_and_import(app):
    for name in ("clip A.wav", "clip B.wav"):
        sf.write(name, np.zeros(SR), SR)

    async def exercise():
        async with app.run_test(size=(64, 24)) as pilot:
            await pilot.press("a", "down", "space", "down", "space", "ctrl+enter")
            await idle(app, pilot)
            assert await pilot.click("#confirm-import")
            await idle(app, pilot)
            assert app.store.slugs() == ["clip_A", "clip_B"]
            assert app.state.prefs.folders == (str(Path.cwd()),)
            assert app.slug == "clip_A"
            assert not app.available
            await pilot.press("z")
            assert app.clip_sort == ("duration", True)
            assert await pilot.click("#manage")
            assert await pilot.click("#rename")
            app.screen.query_one("Input").value = "Kính vỡ [1]"
            await pilot.press("enter")
            assert app.store.meta("clip_A")["title"] == "Kính vỡ [1]"
            assert app.store.slugs() == ["clip_A", "clip_B"]
            assert Path("clip A.wav").exists()
            await pilot.press("j")
            assert await pilot.click("#remove")
            await pilot.press("escape")
            assert app.store.slugs() == ["clip_A", "clip_B"]
            await pilot.press("j")
            assert await pilot.click("#remove")
            assert await pilot.click("#confirm-remove")
            assert app.store.slugs() == ["clip_B"] and Path("clip A.wav").exists()
            await pilot.press("ctrl+u")
            assert app.slug == "clip_A" and app.store.slugs() == ["clip_A", "clip_B"]
    asyncio.run(exercise())


def test_restore_across_launches_preserves_labels_and_duplicate_names(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.library import move_clip, removed_clips
    monkeypatch.chdir(tmp_path)
    store = RecordingStore.named("demo")
    path = Path("clip.wav")
    sf.write(path, np.zeros(SR), SR)
    assert svc.import_audio(store, path) == "clip"
    write_json(store.labels / "clip.json", {"events": []})
    move_clip(store, "clip")
    assert removed_clips(RecordingStore.named("demo")) == ["clip"]
    assert svc.import_audio(store, path, unique=True) == "clip_2"
    assert store.labels_of("clip_2") is None
    move_clip(store, "clip", restore=True)
    assert store.labels_of("clip") == {"events": []}
    assert store.slugs() == ["clip", "clip_2"]
    assert removed_clips(store) == []


def seed_alerts(app):
    write_json(app.store.path("clip") / "meta.json",
               {"duration": 20, "title": "Example", "parts": [
                   {"index": 1, "start": 0, "end": 10}, {"index": 2, "start": 10, "end": 20}]})
    np.save(app.store.path("clip") / "pcm.npy", np.zeros(SR * 20, dtype=np.int16))
    hit = {"t_on": 2, "hazards": ["glass_break"]}
    other = {"t_on": 14, "hazards": ["alarm"]}
    write_json(app.store.model_file("clip", app.model), {"episodes": {"home": [hit]}})
    write_json(app.store.model_file("clip", app.model + "_board"),
               {"episodes": {"home": [hit], "hospital": [other]}})


def test_review_selected_mismatch_in_second_part(app, monkeypatch):
    opened = []
    monkeypatch.setattr("rsed.tui.review.open_browser", lambda url: opened.append(url) or True)
    seed_alerts(app)

    async def exercise():
        async with app.run_test() as pilot:
            await pilot.press("3", "d", "w")
            await idle(app, pilot)
            url = urlsplit(opened[-1])
            assert url.fragment == "clip/2"
            assert parse_qs(url.query) == {"source": [app.model + "_board"], "profile": ["hospital"], "t": ["14.0"]}
    asyncio.run(exercise())


def test_transport_keys_and_event_context(app, monkeypatch):
    from rsed.tui.player import Player, Playback
    seed_alerts(app)
    starts = []

    def play(audio, start, end):
        starts.append((start, end))
        audio.offset, audio.end, audio.process = start, end, True

    def pause(audio):
        audio.process = None

    monkeypatch.setattr("rsed.tui.player.ffplay", lambda: "fake")
    monkeypatch.setattr(Playback, "play", play)
    monkeypatch.setattr(Playback, "pause", pause)
    monkeypatch.setattr(Playback, "position", property(lambda self: self.offset))
    monkeypatch.setattr(Playback, "finished", lambda self: False)

    async def exercise():
        async with app.run_test(size=(64, 24)) as pilot:
            await pilot.press("3", "enter", "down", "space")
            assert isinstance(app.screen, Player)
            assert starts[-1] == (11, 17)
            await pilot.press("space", "right", "s", "l", "minus")
            player = app.screen
            assert player.audio.process is None and player.audio.position == 13
            assert player.looping and player.audio.speed == 1.25
            await pilot.press("left_square_bracket")
            assert starts[-1] == (0, 5)
            await pilot.press("right_square_bracket", "f")
            assert starts[-1] == (0, 20)
            await pilot.press("escape")
            assert app.state.prefs.volume == 70
            assert player.audio.process is None
    asyncio.run(exercise())


def test_folder_import_rejects_bad_file_without_losing_siblings(app):
    nested = Path("room") / "night"
    nested.mkdir(parents=True)
    sf.write("room/clip.wav", np.zeros(SR), SR)
    sf.write(nested / "clip.wav", np.ones(SR), SR)
    (nested / "empty.wav").write_bytes(b"not a wave file")

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("a")
            app.screen.query_one("Input").value = "room"
            await pilot.press("enter")
            assert await pilot.click("#add-folder")
            assert await pilot.click("#scan-folder")
            await idle(app, pilot)
            assert await pilot.click("#confirm-import")
            await idle(app, pilot)
            assert app.store.slugs() == ["clip", "clip_2"]
            assert any("empty.wav" in message for message in app.state.messages)
            assert not np.any(app.store.pcm("clip")) and np.all(app.store.pcm("clip_2"))
    asyncio.run(exercise())


def test_missing_player_reports_recovery_and_keeps_library_usable(app, monkeypatch):
    seed_alerts(app)
    monkeypatch.setattr("rsed.tui.player.ffplay", lambda: None)

    async def exercise():
        async with app.run_test() as pilot:
            await pilot.press("3", "space")
            assert not app.busy and "ffplay" in app.state.messages[-1]
            await pilot.press("enter", "down")
            assert app.selected_alert().time == 14
            await pilot.resize_terminal(96, 28)
            assert app.selected_alert().time == 14
            await pilot.press("f3", "escape")
            assert app.page == 3
    asyncio.run(exercise())
