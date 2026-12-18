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


def test_glass_candidates_separate_from_test_and_overlap(tmp_path):
    import numpy as np
    import soundfile as sf
    from rsed.review.training_clips import prepare_glass

    root = tmp_path / "glass"
    folder = root / "review/datased"
    folder.mkdir(parents=True)
    sf.write(folder / "a.wav", np.zeros(32000), 32000)
    (root / "manifest.csv").write_text(
        "path,split,recording,start_s,end_s,labels,license,source\n"
        "review/datased/a.wav,Polyphonic,a.wav,0.0,1.0,Glass breaking,see record,15346092\n"
        "held_out/test/b.wav,test,b.wav,,,Shatter,cc0,111\n"
        "fsd50k_overlap/train_curated/c.wav,train_curated,c.wav,,,Shatter,cc0,222\n"
        "conflict/datased/d.wav,Monophonic,d.wav,0,1,Glass breaking,see record,15346092\n"
    )
    doc = prepare_glass(tmp_path / "media", root)
    clip, = doc["clips"]
    assert clip["used"] == [0, 1.0]
    file = tmp_path / "candidates.csv"
    api = ReviewCSVAPI("glass_break", doc, file)
    api.put("verdicts", {clip["fname"]: {"label": "negative", "note": "clink"}})
    with file.open() as handle:
        row, = csv.DictReader(handle)
    assert (row["split"], row["start"], row["label"]) == ("Polyphonic", "0.0", "negative")


def test_normal_is_specific_to_candidates(tmp_path):
    api = _api(tmp_path)
    with pytest.raises(Reply):
        api.put("verdicts", {"11": {"label": "normal"}})
    manifest = {"candidates": True, "clips": list(api.clips.values())}
    candidates = ReviewCSVAPI("glass_break", manifest, tmp_path / "candidates.csv")
    candidates.put("verdicts", {"11": {"label": "negative"}, "22": {"label": "drop"}})
    saved = candidates.get("verdicts")
    saved["33"] = {"label": "normal", "note": "bước chân trên sỏi", "reviewed": "2026-12-12"}
    candidates.put("verdicts", saved)
    assert candidates.get("verdicts") == saved
    assert api.get("verdicts") == {}


def test_glass_audit_multiple_ranges_and_original_times(tmp_path):
    from rsed.review.glass_audit import GlassAuditAPI

    c = dict(fname="a", label="glass_break", limit=12, recording="r.wav", offset=9.38,
             split="validation", reason="long", path="a.wav")
    manifest = {"clips": [c, dict(c, fname="b", reason="", path="b.wav", label="negative", limit=1.0)]}
    api = GlassAuditAPI(manifest, tmp_path)
    file = tmp_path / "segments.csv"
    with file.open() as f:
        assert [r["fname"] for r in csv.DictReader(f)] == ["b"]
    doc = dict(format=2, segments=[[0, 1.5, "glass_break"], [8.2, 9, "negative"]], note="hai lần")
    saved = api.put("segments/a", doc)
    assert GlassAuditAPI(manifest, tmp_path).get("verdicts") == {"a": saved}
    with file.open() as f:
        rows = list(csv.DictReader(f))
    assert [r["source_start"] for r in rows] == ["9.38", "17.58", "9.38"]
    assert all(r["split"] == "validation" for r in rows)
    assert [r["label"] for r in rows] == ["glass_break", "negative", "negative"]
    assert rows[1]["source_end"] == "18.38"
    with pytest.raises(Reply) as conflict:
        api.put("segments/a", doc)
    assert conflict.value.code == 409
    api.put("segments/b", dict(format=2, label="drop", segments=[]))
    with file.open() as f:
        assert [r["fname"] for r in csv.DictReader(f)] == ["a", "a"]


@pytest.mark.parametrize("spans", [[], [[0, 0]], [[-1, 1]], [[1, 4]], [[0, 2], [1, 3]],
                                  [[0, float("nan")]], [[0, True]], [[0, "1"]]])
def test_glass_audit_rejects_bad_times(tmp_path, spans):
    from rsed.review.glass_audit import GlassAuditAPI

    api = GlassAuditAPI({"clips": [dict(fname="a", limit=3, reason="long")]}, tmp_path)
    with pytest.raises(Reply) as error:
        api.put("segments/a", dict(format=2, segments=[[*s, "negative"] for s in spans]))
    assert error.value.code == 400
    assert not api.get("verdicts")


def test_legacy_mixed_review_keeps_times_until_confirmed(tmp_path):
    import json
    from rsed.review.glass_audit import GlassAuditAPI

    clip = dict(fname="a", limit=5, reason="long", split="train", path="a.wav", recording="r.wav", offset=0)
    old = dict(label="negative", segments=[[0, 1], [2, 3], [4, 5]], note="old", version=1)
    (tmp_path / "reviews.json").write_text(json.dumps({"a": old}))
    api = GlassAuditAPI({"clips": [clip]}, tmp_path)
    entry = api.get("verdicts")["a"]
    assert entry["needs_confirmation"]
    assert [span[:2] for span in entry["segments"]] == old["segments"]
    with (tmp_path / "segments.csv").open() as f:
        assert not list(csv.DictReader(f))
    with pytest.raises(Reply):
        api.put("segments/a", old)
    saved = api.put("segments/a", dict(entry, segments=[[0, 1, "normal"], [2, 3, "glass_break"], [4, 5, "drop"]]))
    assert saved["label"] == "mixed" and saved["note"] == "old"
    assert not saved.get("needs_confirmation")
    assert GlassAuditAPI({"clips": [clip]}, tmp_path).get("verdicts")["a"] == saved
    with (tmp_path / "segments.csv").open() as f:
        assert [r["label"] for r in csv.DictReader(f)] == ["normal", "glass_break"]


def test_reviews_write_to_user_data(tmp_path, monkeypatch):
    from rsed.review import REVIEWS
    monkeypatch.chdir(tmp_path)
    api = ReviewCSVAPI("glass_break", {"clips": []})
    api.put("verdicts", {})
    assert api.file == REVIEWS / "fsd50k_glass_break_review.csv"
    assert api.file.is_file()
