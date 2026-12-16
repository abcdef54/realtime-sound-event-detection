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
    monkeypatch.setattr(app, "play_at", lambda *args: played.append(args))

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("3", "enter", "enter")
            panel = app.screen
            assert isinstance(panel, Timeline)
            await pilot.press("right", "plus", "p", "space")
            assert panel.zoom == 2 and panel.hit.profile == "hospital"
            assert played == [(17, [3, 17])]
            await pilot.press("minus", "left")
            assert panel.index == 0
            x, _ = panel.targets[2][-1]
            assert await pilot.click("#plot", offset=(x, 2))
            assert panel.index == 1
            await pilot.press("p", "w")
            assert opened == [("pc", "hospital", 17)]
            await pilot.press("g", "n")
            assert "Dòng thời gian" in str(app.screen.query_one("#timeline-title").content)
    asyncio.run(exercise())
