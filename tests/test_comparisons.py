import asyncio
from collections import Counter
import json
from pathlib import Path

import numpy as np
import pytest

from rsed.cli import main
from rsed.comparisons import history
from rsed.comparisons.engine import Settings, compare
from rsed.recordings import RecordingStore, SR, write_json
from rsed.reallife import evaluate
from rsed.reallife.verdicts import compare as verdicts
from rsed.tui.published import archives, published_pair


def document(name, times):
    windows = list(range(30))
    decisions = [[i in times, False] for i in windows]
    episodes = [dict(t_on=i+1, span=[i, i+1], hazards=["bell"]) for i in times]
    return dict(model=name, source="pc", hazards=["bell", "tone"], window_seconds=1,
                window_starts=windows, scores_by_set=dict(home=decisions),
                decisions=dict(home=dict(fired=decisions)), episodes=dict(home=episodes),
                performance=dict(latency_ms=15 if name == "a" else 11, peak_rss_bytes=256))


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "packages"))
    s = RecordingStore.named("demo")
    write_json(s.path("clip") / "meta.json", dict(slug="clip", title="clip", duration=30, parts=[]))
    np.save(s.path("clip") / "pcm.npy", np.zeros(30 * SR, np.int16))
    labels = [dict(start=t, end=t+2, hazard="bell", note="preserve") for t in [0, 5, 10, 15, 20]]
    write_json(s.labels / "clip.json", dict(events=labels, verdicts={}, parts={"1": {"done": True}}))
    write_json(s.model_file("clip", "a"), document("a", [0, 11, 15, 24]))
    write_json(s.model_file("clip", "b"), document("b", [5, 10, 16, 28]))
    return s


def test_paired_metrics_and_review(store, capsys):
    report = compare(store, Settings("a", "b", "home"))
    kinds = Counter(r["kind"] for r in report["rows"])
    assert all(kinds[k] == 1 for k in ("Earlier", "Later", "Lost", "Gained", "New false alert",
                                       "Resolved false alert", "Missed by both"))
    assert kinds["Needs judgment"] == 4
    assert report["performance"]["latency_ms"]["delta"] == -4
    assert report["metrics"]["a"]["hits"] == 3 and report["classes"]["bell"]["b"]["events"] == 5
    assert report["metrics"]["b"]["precision"] == .75
    folder = history.save(store, report)
    i = next(i for i,r in enumerate(report["rows"]) if r["kind"] == "Needs judgment")
    state = history.review(store, folder, report, {}, i, "bad")
    assert compare(store, Settings("a", "b", "home"))["metrics"]["b"]["precision"] == .5
    assert verdicts(store, ["b"])["b"]["precision"]["home"]["ok_share"] == .5
    assert evaluate(store, "a")["env"]["home"]["alert_verdicts"]["all"] == {"unjudged": 4}
    assert evaluate(store, "b")["env"]["home"]["alert_verdicts"]["all"]["bad"] == 1
    assert history.load(folder) == (report, state)
    assert list(history.history(store))[0][0] == folder
    state = history.review(store, folder, report, state, 0, "edit", label="tone")
    assert store.labels_of("clip")["events"][0] == dict(start=0, end=2, hazard="tone", note="preserve")
    assert json.loads((folder/"original/clip.json").read_text())["events"][0]["hazard"] == "bell"
    exported = history.export(folder, report, state)
    assert "tone" in (exported/"events.csv").read_text()
    assert "recall" in (exported/"metrics.csv").read_text()
    assert json.loads((exported/"comparison.json").read_text())["progress"] == state
    with pytest.raises(ValueError, match="changed"):
        history.review(store, folder, report, {}, 0, "edit", label="bell")
    main(["real-life","compare","a","b","--store","demo","--json"])
    assert json.loads(capsys.readouterr().out)["metrics"]["a"]["hits"] == 2


def test_incompatible_labels_no_delta_and_device_disagreements(store):
    write_json(store.path("extra")/"meta.json", {"duration": 1})
    write_json(store.model_file("extra","a"), {})
    doc = document("a", [4])
    write_json(store.model_file("clip","a_board"), doc)
    report = compare(store, Settings("a", "a_board", "home"))
    assert report["only_a"] == ["extra"]
    assert any(r["kind"] == "Device mismatch" for r in report["rows"])
    doc["hazards"].append("different")
    write_json(store.model_file("clip","a_board"), doc)
    report = compare(store, Settings("a", "a_board", "home"))
    assert not report["metrics"] and "label" in report["excluded"]["clip"]


def test_published_cohorts(saved_benchmarks):
    reports = archives()
    settings = Settings("baseline", "strix_4.0", "hospital", True, 5, True)
    report = published_pair(settings, reports)
    assert not report["rows"]
    assert report["metrics"]["delta"]["hits"] == 2
    assert report["metrics"]["delta"]["recall"] == pytest.approx(2/5)
    reports["baseline"]["recording_slugs"][0] = "other"
    assert not published_pair(settings, reports)["metrics"]["delta"]


def test_compare_dashboard(store, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.pair_review import PairReview
    from rsed.tui.player import Playback

    played = []
    monkeypatch.setattr("rsed.tui.player.ffplay", lambda: "fake")
    monkeypatch.setattr(Playback, "play", lambda self, a, b: played.append((a,b)))

    async def exercise():
        app = RsedApp(store="demo")
        async with app.run_test(size=(100, 32)) as pilot:
            async def settle():
                await app.workers.wait_for_complete()
                await pilot.pause()

            await pilot.press("7")
            await settle()
            panel = app.comparisons
            assert not app.query_one("#status").has_class("working")
            assert "Loading saved runs" not in str(app.query_one("#status").content)
            assert panel.settings.profile == "home"
            await pilot.press("r")
            await settle()
            assert len(panel.indices_shown) == 6
            await pilot.press("enter")
            assert isinstance(app.screen, PairReview)
            await pilot.press("space", "right")
            assert played
            await pilot.press("escape", "f", "end", "enter")
            await pilot.press("u")
            assert isinstance(app.screen, PairReview)
            await pilot.press("d", "escape")
            assert len(panel.progress) == 1
            await pilot.press("h", "enter", "i", "escape", "x")
            assert (next(panel.folder.glob("export-*"))/"metrics.csv").exists()
            await pilot.press("escape", "g")
            assert "So sánh" in str(app.query_one("#nav-7").label)

    asyncio.run(exercise())


def test_review_judgment_and_correction_from_keyboard(store, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.pair_review import PairReview
    urls = []
    monkeypatch.setattr("rsed.tui.review.open_browser", lambda url: urls.append(url) or True)

    async def exercise():
        app = RsedApp(store="demo", lang="vi")
        async with app.run_test(size=(80, 24)) as pilot:
            async def settle():
                await app.workers.wait_for_complete()
                await pilot.pause()

            assert await pilot.click("#nav-7")
            await settle()
            assert await pilot.click("#pair-r")
            await settle()
            p = app.comparisons
            p.show_filter("Needs judgment")
            await pilot.pause()
            await pilot.press("enter", "2")
            assert await pilot.click("#save-review")
            assert "other_class" in store.labels_of("clip")["run_verdicts"]["b"].values()
            assert isinstance(app.screen, PairReview)
            await pilot.press("escape")
            p.show_filter("Lost")
            await pilot.pause()
            await pilot.press("enter", "e", "down", "enter")
            assert await pilot.click("#save-review")
            await pilot.pause()
            assert store.labels_of("clip")["events"][0]["hazard"] == "tone"
            await pilot.press("enter", "w")
            await settle()
            assert "source=model_a.json" in urls[0] and "#clip/" in urls[0]

    asyncio.run(exercise())


def test_deadline_and_sound_matching(store):
    doc = document("b", [6])
    doc["decisions"]["home"]["fired"][6] = [False, True]
    doc["episodes"]["home"][0]["hazards"] = ["tone"]
    write_json(store.model_file("clip", "b"), doc)
    write_json(store.labels/"clip.json", {"events": [{"hazard": "bell", "start": 0, "end": 10}]})
    for aware, limit, hits in [(True, None, 0), (False, 5, 0), (False, None, 1)]:
        data = compare(store, Settings("a", "b", "home", aware, limit))
        assert data["metrics"]["b"]["hits"] == hits
        assert data["metrics"]["b"]["precision"] == int(not aware)


def test_replaced_candidate_blocks_stale_vote(store):
    report = compare(store, Settings("a", "b", "home"))
    folder = history.save(store, report)
    i = next(i for i, r in enumerate(report["rows"]) if r["kind"] == "Needs judgment")
    write_json(store.model_file("clip", "b"), document("b", [1]))
    with pytest.raises(ValueError, match="Candidate changed"):
        history.review(store, folder, report, {}, i, "bad")
    assert "run_verdicts" not in store.labels_of("clip")


def test_external_detector_uses_one_to_one_matching_on_both_sides(store):
    from rsed.comparisons.engine import inventory
    doc = dict(result_version=1, time_unit="seconds", detector=dict(id="outside", version="2", fingerprint="123"),
               recording=dict(id="clip", duration_s=30), profiles=["home"], score_kind="probability",
               hardware="cpu", runtime="onnx", classes=["tone", "bell"],
               events=[dict(label="bell", profile="home", start_s=0, end_s=7, alert_s=6)])
    write_json(store.portable("clip") / "external.json", doc)
    name = next(n for n in inventory(store)[0] if n.startswith("outside "))
    report = compare(store, Settings("a", name, "home"))
    assert report["rule"] == "Interval overlap"
    assert report["metrics"]["b"]["hits"] == 1
    assert not any(r["kind"] == "Needs judgment" for r in report["rows"])
    limited = compare(store, Settings("a", name, "home", deadline=5))
    assert limited["metrics"]["b"]["hits"] == 0
    assert limited["metrics"]["b"]["precision"] == 1


def test_board_measurements_use_shared_replays(saved_benchmarks):
    settings = Settings("baseline_board", "strix_4.0_board", published=True)
    reports = archives()
    perf = published_pair(settings, reports)["performance"]
    assert perf["invoke_ms"]["recordings"] == 1
    assert perf["tensor_arena_bytes"]["delta"] == 1024
    reports[settings.right]["recording_slugs"].pop()
    assert not published_pair(settings, reports)["performance"]
