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
