"""Small, synthetic archives for benchmark and comparison tests."""
from importlib.util import find_spec

import pytest


@pytest.fixture(autouse=True)
def isolated_projects(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("RSED_HOME", str(tmp_path_factory.mktemp("user-projects")))
    monkeypatch.delenv("RSED_WORKSPACE", raising=False)
    config = str(tmp_path_factory.mktemp("user-config"))
    monkeypatch.setenv("XDG_CONFIG_HOME", config)
    monkeypatch.setenv("APPDATA", config)


@pytest.fixture(autouse=True)
def no_board(monkeypatch):
    """Tests must not open or attach a board that is connected to this computer."""
    monkeypatch.delenv("WSL_DISTRO_NAME", raising=False)
    if find_spec("serial"):
        monkeypatch.setattr("serial.tools.list_ports.comports", lambda *args, **kwargs: [])


@pytest.fixture
def saved_benchmarks(tmp_path, monkeypatch):
    from rsed.recordings import write_json
    from rsed.tui.services import REPORTS

    monkeypatch.chdir(tmp_path)
    review = REPORTS / "real_life_review"
    board = REPORTS / "esp32s3_detector"

    def result(hits):
        counts = dict(events=5, class_aware_any=hits, class_aware_at_5s=hits - 1,
                      class_agnostic_any=hits + 1, class_agnostic_at_5s=hits)
        return dict(event_recall=dict(all=counts, per_hazard={"glass_break": counts}),
                    alert_verdicts=dict(all=dict(ok=2, bad=1, unsure=1)))

    for model, hits, arena in (("baseline", 2, 1024), ("strix_4.0", 4, 2048)):
        for suffix in ("", "_board"):
            env = {"home": result(hits), "hospital": result(hits - 1)}
            write_json(review / (model + suffix) / "results.json",
                       dict(recordings=1, recording_slugs=["clip"], env=env))
        write_json(board / f"replay_{model}.json", dict(
            recordings={"clip": {"comparison": {"windows": 8}}},
            total=dict(ms_median={"invoke": 40}, board={"arena": arena})))
    write_json(review / "quiet_only/results.json", dict(recordings=1, env={"home": result(2)}))
    votes = dict(ok=2, bad=1, other_class=1, user_ok=2, user_bad=1, ok_share=0.5, ok_or_other_share=0.75)
    write_json(board / "strix_4.0/verdicts.json", dict(pc=dict(precision={"home": votes})))
    (review / "by_sound.csv").write_text(
        "model,profile,source,sound,events,class_aware_any,class_aware_at_5s,class_agnostic_any,"
        "class_agnostic_at_5s,ok,bad,other_class\n"
        "strix_4.0,home,PC,glass_break,5,4,3,5,4,2,1,1\n", encoding="utf-8")
