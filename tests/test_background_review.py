"""The background review API: verdicts round-trip through the CSV, one clip at a time."""
import csv

import pytest

from rsed.review.background_clips import COLUMNS, BackgroundReviewAPI
from rsed.review.server import Reply


def _api(tmp_path, keys=("b", "a")):
    clips = [{"id": f"{i:03d}", "bg_key": k, "start": 6.0, "duration": 10.0, "group": "home_calibration",
              "suspects": {"siren": 4.0}} for i, k in enumerate(keys, 1)]
    return BackgroundReviewAPI({"clips": clips}, tmp_path / "review.csv")


def test_verdicts_round_trip(tmp_path):
    api = _api(tmp_path)
    assert api.get("verdicts") == {}
    api.put("verdicts/001", {"result": "hazard", "hazards": ["siren", "baby_cry"], "note": " x "})
    api.put("verdicts/002", {"result": "none", "hazards": []})
    with open(tmp_path / "review.csv") as f:
        rows = list(csv.DictReader(f))
    assert tuple(rows[0]) == COLUMNS and [(r["bg_key"], r["start"], r["end"]) for r in rows] == [("a", "6", "16"), ("b", "6", "16")]
    assert api.get("verdicts")["001"] == {"result": "hazard", "hazards": ["baby_cry", "siren"], "note": "x"}
    api.put("verdicts/002", {"result": "", "hazards": []})
    assert set(api.get("verdicts")) == {"001"}


def test_verdicts_survive_a_new_manifest(tmp_path):
    _api(tmp_path).put("verdicts/001", {"result": "unsure", "hazards": []})
    api = _api(tmp_path, ("c", "b"))  # clip b has another id now, clip a is gone
    api.put("verdicts/001", {"result": "none", "hazards": []})
    assert {i: v["result"] for i, v in api.get("verdicts").items()} == {"001": "none", "002": "unsure"}


@pytest.mark.parametrize("path, doc", [("verdicts/009", {"result": "none"}), ("verdicts/001", {"result": "maybe"}),
                                       ("verdicts/001", {"result": "hazard", "hazards": []}),
                                       ("verdicts/001", {"result": "none", "hazards": ["siren"]}),
                                       ("verdicts/001", {"result": "hazard", "hazards": ["cat"]})])
def test_bad_verdicts_are_refused(tmp_path, path, doc):
    with pytest.raises(Reply):
        _api(tmp_path).put(path, doc)
