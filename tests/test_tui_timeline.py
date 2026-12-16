"""The timeline groups for display without altering profile and device evidence."""
import asyncio

import numpy as np
import pytest

from rsed.recordings import SR, write_json
from rsed.tui.comparison import Alert
from rsed.tui.events import evidence, group_events


def test_exact_grouping_and_device_filters():
    glass = ("glass_break",)
    rows = [Alert(4, "home", glass, glass), Alert(4, "hospital", glass, ("alarm",)),
            Alert(5, "home", (), glass)]
    assert [len(g.hits) for g in group_events(rows, "both")] == [3, 1, 1]
    assert [len(g.hits) for g in group_events(rows, "pc")] == [2]
    assert [g.sounds for g in group_events(rows, "board")] == [glass, ("alarm",), glass]
    assert [h.row for g in group_events(rows, "both", True) for h in g.hits] == [1, 1, 2]


def test_inspector_uses_first_firing_window_for_each_sound():
    doc = {"episodes": {"home": [{"i0": 0, "i1": 1, "t_on": 2}]}, "hazards": ["alarm", "scream"],
           "decisions": {"home": {"fired": [[1, 0], [1, 1]]}}, "rules": {"scream": [2, 3]},
           "scores_by_set": {"home": [[0.8, 0.4], [0.8, 0.6]]},
           "window_starts": [0, 1], "window_seconds": 2, "thresholds": {"home": {"scream": [0.7, 0.9]}}}
    old = evidence(doc, "home", 2, "scream")
    assert old.window == (1, 3) and old.history == [(2, 0.4), (3, 0.6)]
    assert old.primary is None and old.early is None
    doc["rule_trace"] = {"home": {"primary": {"scream": []}, "fallback": {"scream": [1]}}}
    hit = evidence(doc, "home", 2, "scream")
    assert hit.fallback and not hit.primary
    assert evidence({}, "home", 2, "scream") is None


def test_timeline_navigation_and_selected_web_result(monkeypatch, tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.timeline import Timeline, waveform
    monkeypatch.chdir(tmp_path)
    app = RsedApp(store="test")
    folder = app.store.path("test")
    write_json(folder / "meta.json", {"duration": 20})
    pcm = np.zeros(20 * SR, dtype=np.int16)
    pcm[100] = -32768
    np.save(folder / "pcm.npy", pcm)
    assert waveform(folder / "pcm.npy").max() == 32768
    early, late = ({"t_on": t, "hazards": ["alarm"]} for t in [3, 17])
    write_json(app.store.model_file("test", app.model), {"episodes": {"home": [early, late], "hospital": [late]}})
    opened, played = [], []
    monkeypatch.setattr(app, "open_review", lambda *args: opened.append(args))
    from rsed.tui.player import Playback

    def play(audio, start, end):
        played.append((start, end))
        audio.offset, audio.end, audio.process = start, end, True

    monkeypatch.setattr("rsed.tui.player.ffplay", lambda: "fake")
    monkeypatch.setattr(Playback, "play", play)
    monkeypatch.setattr(Playback, "pause", lambda audio: setattr(audio, "process", None))
    monkeypatch.setattr(Playback, "position", property(lambda self: self.offset))
    monkeypatch.setattr(Playback, "finished", lambda self: False)

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "enter", "enter")
            panel = app.screen
            assert isinstance(panel, Timeline)
            await pilot.press("right", "plus", "p", "space")
            assert panel.zoom == 2 and panel.hit.profile == "hospital"
            assert app.screen is panel and len(app.screen_stack) == 2
            assert played == [(14, 20)]
            await pilot.press("space", "shift+right", "s", "l", "comma")
            assert panel.audio.process is None and panel.audio.position == 16
            assert panel.audio.volume == 70 and panel.looping and panel.audio.speed == 1.25
            await pilot.press("full_stop", "space")
            assert panel.audio.volume == 75 and played[-1] == (16, 20)
            await pilot.press("f")
            assert played[-1] == (0, 20)
            await pilot.press("f")
            assert played[-1] == (14, 20)
            await pilot.press("minus", "left")
            assert panel.index == 0 and played[-1] == (0, 6)
            x, _ = panel.targets[2][-1]
            assert await pilot.click("#plot", offset=(x, 2))
            assert panel.index == 1 and played[-1] == (14, 20)
            await pilot.press("p", "w")
            assert opened == [("pc", "hospital", 17)]
            assert panel.audio.process is None
            await pilot.press("g", "enter", "n")
            assert "Dòng thời gian" in str(app.screen.query_one("#timeline-title").content)
            await pilot.resize_terminal(64, 24)
            await pilot.click("#preview-play")
            preview = app.screen
            assert isinstance(preview, Timeline) and preview.audio.process is not None
            assert preview.query_one("#preview-readout").display
            assert preview.query_one("#preview-scope").region.right <= preview.query_one("#timeline-panel").region.right
            assert "Âm lượng" in preview.query_one("#preview-progress").content
            await pilot.press("comma", "escape")
            assert preview.audio.process is None and app.state.prefs.volume == 70
            assert app.focused.id == "events"
            assert "Esc Bản ghi" in app.query_one("#keys").content
            await pilot.press("escape")
            assert app.focused.id == "clips"
    asyncio.run(exercise())


def test_escape_returns_to_same_recording_and_missing_player_keeps_timeline(monkeypatch, tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("rsed.tui.player.ffplay", lambda: None)
    app = RsedApp(store="test")
    for slug in ("first", "second"):
        write_json(app.store.path(slug) / "meta.json", {"duration": 10})
        write_json(app.store.model_file(slug, app.model), {"episodes": {"home": [
            {"t_on": t, "hazards": ["alarm"]} for t in (3, 6)]}})

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "down", "enter", "down", "enter")
            timeline = app.screen
            await pilot.press("space")
            assert app.screen is timeline and timeline.audio is None and timeline.index == 1
            await pilot.press("escape")
            assert app.focused.id == "events" and app.focused.cursor_row == 1
            await pilot.press("escape")
            assert app.focused.id == "clips" and app.slug == "second" and app.focused.cursor_row == 1
            await pilot.press("enter")
            assert app.focused.cursor_row == 1
            await pilot.press("escape", "n", "escape")
            assert app.focused.id == "clips"
    asyncio.run(exercise())
