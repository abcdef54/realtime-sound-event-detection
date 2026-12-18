"""Batch persistence, per-stage recovery and interactive queue workflows."""
import asyncio
from threading import Event

import pytest

from rsed.recordings import RecordingStore, write_json
from rsed.tui import services as svc
from rsed.tui.batch import Queue, Runner


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = RecordingStore.named("demo")
    for slug in ("one", "two", "unrelated"):
        write_json(store.path(slug) / "meta.json", {"title": slug, "duration": 10})
    return store


def test_queue_protects_stale_sessions_and_corrupt_files(store):
    first, second = Queue(store), Queue(store)
    assert first.add(["one", "one"], "strix_4.0", False) == 1
    assert first.add(["one"], "strix_4.0", False) == 0
    assert first.add(["one"], "strix_4.0", True) == 1
    with pytest.raises(OSError, match="changed on disk"):
        second.add(["two"], "strix_4.0", False)
    assert [t.board for t in Queue(store).tasks] == [False, True]
    write_json(first.path, {"version": 1, "revision": "a", "tasks": [
        {"slug": "../bad", "model": "strix_4.0", "board": False}]})
    broken = Queue(store)
    assert broken.problem and not broken.tasks
    with pytest.raises(OSError):
        broken.save()
    assert "../bad" in first.path.read_text()


def save_pc(store, slug, model, progress):
    progress(1, 2)
    progress(2, 2)
    hit = {"t_on": 2, "hazards": ["glass_break"]}
    write_json(store.model_file(slug, model), {"episodes": {"home": [hit]}})
    store.cache(slug).mkdir(parents=True, exist_ok=True)
    store.features_file(slug, model).touch()


@pytest.mark.parametrize("keep_cache", [True, False])
def test_resume_after_interrupted_board_replay(store, monkeypatch, keep_cache):
    queue = Queue(store)
    queue.add(["one", "two"], "strix_4.0", True)
    cancelled = Event()
    calls, updates = [], []

    def detect(*args):
        calls.append("pc " + args[1])
        save_pc(*args)

    def replay(store, slug, model, port, progress):
        calls.append("usb " + slug)
        if len(calls) == 2:
            cancelled.set()
        progress(1, 2)
        progress(2, 2)

    monkeypatch.setattr(svc, "detect", detect)
    monkeypatch.setattr(svc, "replay", replay)

    def run(queue):
        runner = Runner(queue, "COM4", cancelled, {"one": 10, "two": 20},
                        lambda task, p: updates.append(p) if p else None)
        runner.run(queue.tasks)

    run(queue)
    assert [(t.state, t.stage) for t in Queue(store).tasks] == [("Paused", "ESP32"), ("Queued", "PC")]
    # Also simulate closing the terminal during replay with no graceful pause.
    queue.tasks[0].state = "Running"
    queue.save()
    restored = Queue(store)
    assert restored.tasks[0].state == "Paused"
    assert "Interrupted" in restored.tasks[0].log[-1]
    if not keep_cache:
        store.features_file("one", "strix_4.0").unlink()
    cancelled.clear()
    updates.clear()
    run(restored)
    assert calls == ["pc one", "usb one"] + ([] if keep_cache else ["pc one"]) + ["usb one", "pc two", "usb two"]
    assert [t.state for t in Queue(store).tasks] == ["Done", "Done"]
    assert updates[-1].overall == 1
    assert [p.overall for p in updates] == sorted(p.overall for p in updates)
    assert any(p.remaining is not None and p.remaining > 0 for p in updates)


async def wait_until(predicate):
    async def wait():
        while not predicate():
            await asyncio.sleep(0.02)
    await asyncio.wait_for(wait(), timeout=8)


def test_filtered_batch_continues_on_failure_and_retries_one_row(store, monkeypatch, tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    app = RsedApp(store=store.name, state_dir=tmp_path / "prefs", port="COM9")
    calls = []

    def replay(store, slug, model, port, progress):
        calls.append((slug, port))
        if len(calls) == 1:
            raise OSError("USB disconnected")
        progress(1, 1)
        write_json(store.model_file(slug, model + "_board"), {"episodes": {}})

    monkeypatch.setattr(svc, "detect", save_pc)
    monkeypatch.setattr(svc, "replay", replay)

    async def exercise():
        async with app.run_test(size=(80, 25)) as pilot:
            await pilot.press("3", "slash", "o", "enter")
            await pilot.click("#open-queue")
            assert app.page == 7 and app.focused.id == "tasks"
            await pilot.press("p", "a", "k", "r")
            await wait_until(lambda: not app.busy)
            first, second = Queue(store).tasks
            assert (first.slug, first.state, second.slug, second.state) == ("one", "Failed", "two", "Done")
            assert calls == [("one", "COM9"), ("two", "COM9")]
            await pilot.press("d")
            assert app.query_one("#task-log").display
            assert "USB disconnected" in app.query_one("#task-lines").content
            monkeypatch.setattr(svc, "detect", lambda *args: pytest.fail("Repeated PC"))
            await pilot.press("y")
            await wait_until(lambda: not app.busy)
            assert calls[-1] == ("one", "COM9") and len(calls) == 3
            assert [t.attempts for t in Queue(store).tasks] == [2, 1]
            await pilot.press("g", "enter")
            assert app.page == 3 and app.slug == "one" and app.available == {"pc", "board"}
            assert app.filter_text == "o"
            await pilot.press("f6", "c", "f6")
            assert app.page == 3 and not Queue(store).tasks
            assert store.model_file("one", app.model).exists()
    asyncio.run(exercise())


def test_browse_finished_result_while_busy_then_pause_and_resume(store, monkeypatch, tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    app = RsedApp(store=store.name, state_dir=tmp_path / "prefs")
    calls = []
    waiting = Event()

    def detect(store, slug, model, progress):
        calls.append(slug)
        if len(calls) == 2:
            waiting.set()
            app.cancel.wait(6)
        save_pc(store, slug, model, progress)

    monkeypatch.setattr(svc, "detect", detect)

    async def exercise():
        async with app.run_test(size=(64, 24)) as pilot:
            await pilot.press("f6", "a", "r")
            await wait_until(waiting.is_set)
            await pilot.press("enter")
            assert app.busy and app.page == 3 and app.available == {"pc"} and len(app.groups) == 1
            assert not app.query_one("#timeline").disabled
            await pilot.press("enter")
            assert app.focused.id == "events"
            await pilot.press("escape")
            assert app.focused.id == "clips" and not app.cancel.is_set()
            await pilot.press("escape")
            await wait_until(lambda: not app.busy)
            assert [t.state for t in Queue(store).tasks] == ["Done", "Paused", "Queued"]
            await pilot.press("f6", "r")
            await wait_until(lambda: not app.busy)
            assert calls == ["one", "two", "two", "unrelated"]
            assert all(t.state == "Done" for t in Queue(store).tasks)
            await pilot.press("end")
            assert app.tasks_panel.current.slug == "unrelated"
            await pilot.press("home")
            assert app.tasks_panel.current.slug == "one"
            await pilot.press("delete")
            assert len(Queue(store).tasks) == 2
    asyncio.run(exercise())


def test_command_search_and_timeline_stay_usable_during_completion(store, monkeypatch, tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.timeline import Timeline
    app = RsedApp(store=store.name, state_dir=tmp_path / "prefs")
    waiting, finish = Event(), Event()
    opened = []

    def review(slug, model, profile, timestamp):
        opened.append(slug)
        return "http://localhost/", True

    monkeypatch.setattr(app.review, "open", review)

    def detect(store, slug, model, progress):
        if slug == "two":
            waiting.set()
            finish.wait(6)
        save_pc(store, slug, model, progress)

    monkeypatch.setattr(svc, "detect", detect)

    async def exercise():
        async with app.run_test(size=(106, 31)) as pilot:
            await pilot.press("f6", "question_mark", *"visible", "enter")
            assert len(app.tasks_panel.queue.tasks) == 3
            await pilot.click("#queue-start")
            await wait_until(waiting.is_set)
            await pilot.press("3", "w")
            await wait_until(lambda: opened and not app.review_pending)
            assert opened == ["one"] and app.busy
            await pilot.press("n")
            assert isinstance(app.screen, Timeline)
            finish.set()
            await wait_until(lambda: not app.busy)
            assert isinstance(app.screen, Timeline)
            await pilot.press("escape", "f6")
            assert all(t.state == "Done" for t in Queue(store).tasks)
            assert "100.0%" in app.query_one("#batch-meter").content
    asyncio.run(exercise())
