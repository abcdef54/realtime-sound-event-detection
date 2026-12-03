"""Hazard configuration and example-clip selection (synthetic metadata, no audio)."""
import csv
import json

import pytest

from rsed.hazards.events import HazardEvent, aob_freesound_id, deduplicate, select_events
from rsed.hazards import HAZARDS, Hazard, canonical_key, enabled_hazards, validate_hazards


def test_config_is_valid_and_covers_agreed_hazards():
    validate_hazards()
    keys = {h.key for h in HAZARDS}
    assert {"gunshot", "explosion", "glass_break", "scream", "alarm", "baby_cry"} <= keys
    assert "gunshot" not in {h.key for h in enabled_hazards()}  # disabled for Viet Nam (2026-11-27)
    assert "shout_yell" not in {h.key for h in enabled_hazards()}  # mostly mislabelled speech (2026-11-27)
    assert "fire" not in {h.key for h in enabled_hazards()}  # disabled 2026-11-29 (user decision)
    assert "adult_cry" not in {h.key for h in enabled_hazards()}  # add-on head, selected explicitly (2026-11-30)


def test_absorbed_keys_map_to_the_new_hazard():
    hz = (Hazard("a", "a", 1, ((426, "Explosion"),), absorbs=("old",)), Hazard("b", "b", 1, ((436, "Boom"),)))
    assert canonical_key("old", hz) == "a" and canonical_key("b", hz) == "b" and canonical_key("", hz) == ""
    assert canonical_key("gunshot") == "gunshot"  # no merge in the current list
    with pytest.raises(ValueError, match="absorbed"):
        validate_hazards((Hazard("a", "a", 1, ((426, "Explosion"),), absorbs=("b",)),
                          Hazard("b", "b", 1, ((436, "Boom"),))))


def test_validation_rejects_wrong_names_and_shared_classes():
    with pytest.raises(ValueError, match="not 'Gun'"):
        validate_hazards((Hazard("x", "x", 1, ((427, "Gun"),)),))
    with pytest.raises(ValueError, match="used by both"):
        validate_hazards((Hazard("a", "a", 1, ((427, "Gunshot, gunfire"),)),
                          Hazard("b", "b", 1, ((427, "Gunshot, gunfire"),))))


def test_aob_freesound_ids():
    assert aob_freesound_id("232176.wav") == "232176"
    assert aob_freesound_id("274142_1.wav") == "274142"
    assert aob_freesound_id("381957__avensol__security-alarm.wav") == "381957"
    assert aob_freesound_id("DogShepherd+2004_73_2_10.wav") == "" and aob_freesound_id("0003.wav") == ""


def _ev(split, source, fid, clip, hazard="gunshot"):
    return HazardEvent(hazard, source, split, clip, clip, freesound_id=fid)


def test_deduplicate_across_sources_only():
    events = [_ev("tune", "fsd50k", "1", "dev/1"), _ev("test", "esc50", "1", "e1"),  # tune clip leaks into test
              _ev("test", "fsd50k", "2", "eval/2"), _ev("test", "esc50", "2", "e2"),  # same recording in 2 tests
              _ev("test", "esc50", "3", "e3a"), _ev("test", "esc50", "3", "e3b"),  # two takes of one recording
              _ev("test", "aob", "", "nigens/a.wav")]
    out, dropped = deduplicate(events)
    assert [e.clip_id for e in out] == ["e1", "eval/2", "e3a", "e3b", "nigens/a.wav"]
    assert dropped == {"tune_id_also_in_test": 1, "test_id_in_earlier_source:esc50": 1}


def test_fsd50k_selection_needs_predominant_label_and_no_excluded_label(tmp_path):
    gt, meta = tmp_path / "FSD50K.ground_truth", tmp_path / "FSD50K.metadata"
    gt.mkdir(); meta.mkdir()
    (gt / "vocabulary.csv").write_text("0,Gunshot_and_gunfire,/m/g\n1,Fireworks,/m/f\n2,Music,/m/mu\n3,Boom,/m/b\n"
                                          "4,Thunder,/m/t\n5,Thunderstorm,/m/ts\n")
    rows = [("10", "Gunshot_and_gunfire"), ("11", "Gunshot_and_gunfire"), ("12", "Gunshot_and_gunfire,Fireworks"),
            ("13", "Gunshot_and_gunfire,Music")]
    with open(gt / "dev.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["fname", "labels", "mids", "split"]); w.writerows([(a, b, "", "train") for a, b in rows])
    (gt / "eval.csv").write_text("fname,labels,mids\n")
    (meta / "pp_pnp_ratings_FSD50K.json").write_text(json.dumps(
        {"10": {"/m/g": [1.0, 1.0]}, "11": {"/m/g": [1.0, 0.5]}, "12": {"/m/g": [1.0, 1.0]}, "13": {"/m/g": [1.0]}}))
    review = tmp_path / "review.csv"
    review.write_text("split,fname,label,start,end,duration,note,title,license,reviewed\n"
                      "eval,99,smoke_fire_alarm,1.5,3,9,,t,l,d\neval,98,not_alarm,,,2,,t,l,d\n")
    hz = tuple(h for h in HAZARDS if h.key in ("gunshot", "alarm"))  # selection works for disabled hazards too
    events, _ = select_events(tmp_path, None, None, hazards=hz, review_file=review)
    got = {(e.hazard, e.clip_id, e.split, e.start, e.end) for e in events}
    assert got == {("gunshot", "dev/10", "tune", None, None), ("alarm", "eval/99", "test", 1.5, 3.0)}
