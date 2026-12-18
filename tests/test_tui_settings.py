"""Local preferences, diagnostics and contextual controls."""
import asyncio

import pytest

from rsed.recordings import write_json
from rsed.tui.preferences import LocalState, Preferences
from rsed.tui.services import read_json


def test_state_loads_partial_settings_and_bounds_history(tmp_path):
    write_json(tmp_path / "settings.json", {"lang": "vi", "model": "missing", "theme": 2,
                                            "volume": False, "folders": ["a", None]})
    state = LocalState(tmp_path)
    assert state.prefs == Preferences(lang="vi", folders=("a",))
    for i in range(54):
        state.log(str(i))
    assert LocalState(tmp_path).messages == list(map(str, range(4, 54)))
    state.clear()
    assert not LocalState(tmp_path).messages
    (tmp_path / "settings.json").write_text("{")
    assert LocalState(tmp_path).error


def test_tui_preferences_overrides_and_reset(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui import settings
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "ports", lambda: ["COM8"])
    folder = tmp_path / "prefs"

    async def exercise():
        first = RsedApp(state_dir=folder)
        async with first.run_test(size=(80, 24)) as pilot:
            await pilot.press("g", "l", "4", "t", "c", "p", "o")
            first.screen.query_one("Select").value = "COM8"
            await pilot.pause()
            assert await pilot.click("#use-port")
            assert first.port == "COM8"
            await pilot.press("f1", "escape", "f3", "escape", "f4", "escape", "3")
            assert first.query_one("#run").disabled
            assert first.focused.id == "sample-list"
            assert "Enter" in str(first.query_one("#keys").content)
        app = RsedApp(state_dir=folder, lang="en")
        assert app.theme == "graphite" and app.tr.lang == "en" and app.port == "COM8"
        assert app.profile == "hospital" and app.metric == "class_agnostic_at_5s"
        assert read_json(folder / "settings.json")["lang"] == "vi"
        async with app.run_test(size=(64, 24)) as pilot:
            await pilot.press("f2")
            assert await pilot.click("#defaults")
            await pilot.press("escape")
            assert app.port == "COM8"
            await pilot.press("f2")
            assert await pilot.click("#defaults")
            assert await pilot.click("#apply")
            assert app.theme == "paper" and app.metric == "class_aware_any"
        assert LocalState(folder).prefs == Preferences()
    asyncio.run(exercise())


def test_recent_recording_and_context(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    monkeypatch.chdir(tmp_path)
    app = RsedApp()
    write_json(app.store.path("recent") / "meta.json", {"duration": 5043, "title": "Recent"})
    write_json(app.store.model_file("recent", app.model), {"episodes": {}})

    async def exercise():
        async with app.run_test() as pilot:
            assert "1h 24m 03s" in app.query_one("#recent-0").label.plain
            assert await pilot.click("#recent-0")
            assert app.page == 3 and app.slug == "recent"
            assert "V Switch" not in str(app.query_one("#keys").content)
            assert not app.query_one("#replay").disabled
            assert not app.query_one("#alert-controls").display
    asyncio.run(exercise())
