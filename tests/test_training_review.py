"""The training-clip review API: verdicts round-trip through the hazard's review CSV."""
import csv

import pytest

from rsed.review.server import Reply
from rsed.review.training_clips import COLUMNS, ReviewCSVAPI


def _api(tmp_path):
    clips = [{"fname": f, "start": None, "end": None, "duration": 2.5, "title": f"t{f}", "license": "cc0"}
             for f in ("11", "22", "33")]
    return ReviewCSVAPI("glass_break", {"clips": clips}, tmp_path / "review.csv")


def test_verdicts_round_trip_in_manifest_order(tmp_path):
    api = _api(tmp_path)
    assert api.get("verdicts") == {}
    doc = {"33": {"label": "drop", "reviewed": "2026-12-04"}, "11": {"label": "glass_break", "note": " ok "},
           "22": {"label": "", "note": ""}}
    assert api.put("verdicts", doc)["written"] == 2  # 22 has neither a verdict nor a note
    with open(tmp_path / "review.csv") as f:
        rows = list(csv.DictReader(f))
    assert tuple(rows[0]) == COLUMNS and [r["fname"] for r in rows] == ["11", "33"]
    assert api.get("verdicts")["11"] == {"label": "glass_break", "note": "ok", "reviewed": ""}


def test_unknown_label_is_refused(tmp_path):
    with pytest.raises(Reply):
        _api(tmp_path).put("verdicts", {"11": {"label": "scream"}})


def test_reviews_write_to_user_data(tmp_path, monkeypatch):
    from rsed.review import REVIEWS
    monkeypatch.chdir(tmp_path)
    api = ReviewCSVAPI("glass_break", {"clips": []})
    api.put("verdicts", {})
    assert api.file == REVIEWS / "fsd50k_glass_break_review.csv"
    assert api.file.is_file()
