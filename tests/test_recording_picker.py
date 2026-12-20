"""Choose recordings for the queue and the comparison, and see what the comparison uses."""
import asyncio

import pytest

pytest.importorskip("textual")

from textual.widgets import Button, Input  # noqa: E402

from rsed.comparisons import history  # noqa: E402
from rsed.comparisons.engine import Settings, compare  # noqa: E402
from rsed.recordings import RecordingStore, write_json  # noqa: E402
from rsed.tui.app import RsedApp  # noqa: E402
from rsed.tui.batch import Queue  # noqa: E402
from rsed.tui.compare_panel import Pick  # noqa: E402
from rsed.tui.recording_picker import RecordingPicker  # noqa: E402

NAMES = ("ward", "kitchen", "corridor", "lobby")


def portable(slug, revision, when):
    return dict(result_version=1, time_unit="seconds", detector=dict(id="det", version=revision, fingerprint=revision),
                recording=dict(id=slug, duration_s=30), profiles=["home"], score_kind="probability", hardware="CPU",
                runtime="onnx", classes=["bell"],
                events=[dict(label="bell", profile="home", start_s=when, end_s=when + 2, alert_s=when + 1)])


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("RSED_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    store = RecordingStore.named("picker")
    for name in NAMES:
        store.path(name).mkdir(parents=True)
        write_json(store.path(name) / "meta.json", dict(duration=30, title=name.title() + " room"))
        write_json(store.labels / f"{name}.json", {"events": [{"hazard": "bell", "start": 1, "end": 5}]})
        for revision, when in (("one", 1), ("two", 1 if name == "ward" else 20)):
            if (name, revision) != ("lobby", "two"):
                write_json(store.portable(name) / f"{revision}.json", portable(name, revision, when))
    return store


def runs(store):
    from rsed.comparisons.engine import inventory
    return sorted(inventory(store)[0])


def test_compare_only_the_chosen_recordings(store):
    a, b = runs(store)
    every = compare(store, Settings(a, b, "home"))
    assert every["scored"] == ["corridor", "kitchen", "ward"] and every["only_a"] == ["lobby"]
    chosen = compare(store, Settings(a, b, "home", recordings=("ward", "lobby")))
    assert chosen["scored"] == ["ward"] and chosen["only_a"] == ["lobby"]
    assert chosen["metrics"]["b"]["recall"] == 1 and every["metrics"]["b"]["recall"] == pytest.approx(1 / 3)
    with pytest.raises(ValueError, match="No shared recordings"):
        compare(store, Settings(a, b, "home", recordings=("lobby",)))
    assert history.load(history.save(store, chosen))[0]["settings"]["recordings"] == ["ward", "lobby"]


def test_queue_several_recordings_from_the_list(store):
    async def exercise():
        app = RsedApp(store=store.name, port="manual")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("f6", "n")
            assert isinstance(app.screen, RecordingPicker)
            assert app.screen.query_one("#picker-done", Button).disabled
            await pilot.press("enter")
            assert isinstance(app.screen, RecordingPicker)  # nothing is selected yet
            await pilot.press("space", "down", "space", "enter")
            await pilot.pause()
            first = [t.slug for t in Queue(store).tasks]
            assert len(first) == 2 and app.page == 7
            # A search limits "all" to the rows that it shows.
            await pilot.press("n", "slash", *"kitch", "enter", "a")
            assert app.screen.selected == {"kitchen"} and app.focused.id == "picker-list"
            app.screen.query_one(Input).value = ""
            await pilot.pause()
            assert len(app.screen.shown) == 4 and app.screen.selected == {"kitchen"}
            await pilot.press("a", "a")
            assert not app.screen.selected
            await pilot.press("escape")
            assert [t.slug for t in Queue(store).tasks] == first
    asyncio.run(exercise())


@pytest.mark.parametrize("size", [(120, 36), (80, 24), (64, 24)])
def test_comparison_names_its_source_and_recordings(store, size):
    async def exercise():
        app = RsedApp(store=store.name, port="manual")
        async with app.run_test(size=size) as pilot:
            async def settle():
                await app.workers.wait_for_complete()
                await pilot.pause()

            await pilot.press("7")
            await settle()
            panel = app.comparisons
            scope = lambda: str(app.query_one("#pair-scope").content)  # noqa: E731
            label = lambda key: app.query_one("#pair-" + key, Button).label.plain  # noqa: E731
            assert "picker" in scope() and "4 recordings" in scope() and "3 with results" in scope()
            assert label("s").startswith("S Source: Recordings") and label("n") == "N Recordings: all"
            await pilot.press("s")  # there is no dataset score to switch to
            assert not panel.settings.published
            await pilot.press("n")
            assert list(app.screen.rows) and len(app.screen.selected) == len(app.screen.rows) == 3
            await pilot.press("a", "space", "enter")
            await pilot.pause()
            chosen = panel.settings.recordings
            assert len(chosen) == 1 and label("n") == "N Recordings: 1 selected" and "1 with results" in scope()
            await pilot.press("r")
            await settle()
            assert panel.report["scored"] == list(chosen)
            panel.settings = None
            panel.restore(panel.folder)
            assert panel.settings.recordings == chosen
            await pilot.press("n", "a", "enter")
            assert panel.settings.recordings is None
    asyncio.run(exercise())


def test_workspace_button_names_and_switches(store):
    async def exercise():
        app = RsedApp(store=store.name, port="manual")
        async with app.run_test(size=(120, 36)) as pilot:
            assert "picker" in app.query_one("#workspace", Button).label.plain
            assert "picker" in app.query_one("#project", Button).label.plain
            assert await pilot.click("#workspace")
            assert isinstance(app.screen, Pick)
            await pilot.press("enter")
            app.screen.query_one(Input).value = "Second place"
            await pilot.press("enter")
            await pilot.pause()
            assert app.store.name == "Second place"
            assert "Second place" in app.query_one("#workspace", Button).label.plain
            await pilot.press("g")
            assert app.query_one("#project", Button).label.plain == "F10  Dự án: Second place"
        async with RsedApp(store=store.name, port="manual").run_test(size=(80, 24)) as pilot:
            assert not pilot.app.query_one("#workspace").display
    asyncio.run(exercise())
