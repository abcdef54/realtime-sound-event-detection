"""End-to-end checks for independent projects and portable scores."""
import asyncio
import json
from pathlib import Path

import pytest

from rsed.cli import main
from rsed.recordings import RecordingStore, write_json
from rsed.recordings.benchmarks import export_scores, import_scores, shared, unpack
from rsed.samples import prepare_sample
from rsed.workspace import FOLDERS, Project
from rsed.workspace.legacy import import_library


def test_workspace_switch_keeps_labels_cache_and_predictions_separate(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    main(["workspace", "create", "Dự án A"])
    first = RecordingStore.named()
    assert all((first.project.path / name).is_dir() for name in FOLDERS)
    slug = prepare_sample(first, "alarm")
    original = first.labels_of(slug)
    assert original["events"][0]["start"] == pytest.approx(1.3151875)
    write_json(first.labels / "alarm.json", {"events": []})
    write_json(first.model_file(slug, "demo"), {})
    write_json(first.features_file(slug, "demo"), {})
    assert prepare_sample(first, "alarm") == slug
    assert first.labels_of(slug) == {"events": []}
    main(["workspace", "create", "B"])
    second = RecordingStore.named()
    assert not second.slugs() and not second.labels_of(slug)
    assert not second.models(slug) and not second.features_file(slug, "demo").exists()
    assert prepare_sample(second, "alarm") == slug
    assert second.labels_of(slug) == original
    main(["workspace", "use", "Dự án A"])
    assert RecordingStore.named() == first
    assert not list(tmp_path.iterdir())


def test_workspace_does_not_adopt_unrelated_folders(tmp_path):
    (tmp_path / "other.txt").touch()
    with pytest.raises(ValueError, match="empty folder"):
        Project.open(tmp_path, create=True)
    with pytest.raises(ValueError):
        Project.open("../elsewhere", create=True)
    assert not (tmp_path / "project.json").exists()


def test_legacy_copy_needs_explicit_labels_and_preserves_source(tmp_path):
    old = RecordingStore("old", tmp_path / "old", tmp_path / "labels")
    prepare_sample(old, "glass_break")
    write_json(old.model_file("glass_break", "demo"), {"model": "old"})
    new = Project.current()
    assert import_library(new, old.root) == 1
    assert import_library(new, old.root, old.labels) == 0
    assert RecordingStore.from_project(new).labels_of("glass_break") is None
    other = Project.open("with labels", create=True)
    assert import_library(other, old.root, old.labels) == 1
    store = RecordingStore.from_project(other)
    assert store.labels_of("glass_break") == old.labels_of("glass_break")
    assert store.models("glass_break") == ["demo"]


def test_share_scores_without_original_recordings(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    from rsed.reallife.run import run
    from rsed.comparisons.engine import Settings
    from rsed.tui.published import archives, published_pair
    monkeypatch.chdir(tmp_path)
    store = RecordingStore.named()
    slug = prepare_sample(store, "glass_break")
    write_json(store.path(slug) / "meta.json", dict(store.meta(slug), title="private recording"))
    labels = store.labels_of(slug)
    labels["events"][0]["note"] = "private note"
    write_json(store.labels / (slug + ".json"), labels)
    receiver = RecordingStore.named("receiver")
    for model in ("strix_3.8", "strix_4.0"):
        doc = run(store, slug, model)
        p = doc["performance"]
        assert p["elapsed_ms"] > 0 and p["real_time_factor"] == p["elapsed_ms"] / 10000
        assert p["mean_window_ms"] == p["elapsed_ms"] / 9
        path = export_scores(store, model)
        text = path.read_text(encoding="utf-8")
        assert all(x not in text for x in ("private", "source_file", "recording_slugs", str(store.root)))
        imported = import_scores(receiver, path)
        assert import_scores(receiver, path) == imported
        with pytest.raises(FileExistsError):
            export_scores(store, model, target=path)
    items = archives(receiver)
    assert len(items) == 2 and not receiver.slugs()
    settings = Settings(*sorted(items), profile="home", published=True)
    assert published_pair(settings, items)["metrics"]["delta"]["recall"] == 0
    items[settings.left]["cohort"] = "1" * 64
    assert not published_pair(settings, items)["metrics"]["delta"]
    doc = next(shared(receiver))[1]
    doc["scores"]["class_aware_any"][0]["hits"] = 1000
    with pytest.raises(ValueError):
        unpack(doc)
    assert not list(tmp_path.iterdir())


def test_switch_from_terminal_clears_recordings_and_comparisons(tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from textual.widgets import Input
    app = RsedApp(state_dir=tmp_path / "config")
    prepare_sample(app.store, "alarm")

    async def check():
        async with app.run_test(size=(110, 35)) as pilot:
            assert "alarm" in app.clips
            await pilot.press("7")
            await app.workers.wait_for_complete()
            await pilot.press("1", "f10", "enter")
            app.screen.query_one(Input).value = "New project"
            await pilot.press("enter")
            await pilot.pause()
            assert app.store.name == "New project" and app.page == 1 and not app.clips
            assert app.comparisons.settings is None
            assert app.tasks_panel.queue.store == app.review.store == app.store
            assert app.store == RecordingStore.named()
    asyncio.run(check())


@pytest.mark.parametrize("key", ["S", "shift+s"])
def test_choose_labeled_sample_by_keyboard(key):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.compare_panel import Pick
    app = RsedApp(lang="vi")

    async def check():
        async with app.run_test(size=(90, 28)) as pilot:
            await pilot.press(key)
            assert isinstance(app.screen, Pick)
            await pilot.press("escape")
            assert not app.clips
    asyncio.run(check())


def test_first_workspace_is_in_recent_list():
    from rsed.workspace import recent
    first = Project.current()
    other = Project.open("another", create=True)
    other.activate()
    assert recent() == [other.path, first.path]


def test_collision_with_personal_recording_does_not_replace_it():
    store = RecordingStore.named()
    write_json(store.path("alarm") / "meta.json", {"slug": "alarm"})
    original = store.meta("alarm")
    assert prepare_sample(store, "alarm") == prepare_sample(store, "alarm") == "alarm_2"
    assert store.meta("alarm") == original
    assert not store.labels_of("alarm")


def test_cli_rejects_duplicate_input_without_replacing_saved_audio(tmp_path):
    from rsed.samples import SAMPLES
    from shutil import copyfile
    path = tmp_path / "personal.mp3"
    copyfile(SAMPLES["glass_break"], path)
    main(["real-life", "prepare", str(path), "--parts", "1"])
    store = RecordingStore.named()
    original = store.pcm("personal")
    copyfile(SAMPLES["alarm"], path)
    with pytest.raises(SystemExit, match="already exists"):
        main(["real-life", "prepare", str(path)])
    assert (store.pcm("personal") == original).all()


def test_unavailable_external_project_does_not_recreate_it(tmp_path):
    old = Project.open(tmp_path / "removable", create=True)
    old.activate()
    old.path.rename(tmp_path / "moved")
    assert Project.current().name == "Default"
    assert not old.path.exists()
