"""CochlScene member-name parsing, scene groups and folder (no audio)."""
from pathlib import Path

import pytest

from rsed.datasets.cochlscene import GROUPS, ROOT, SCENES, list_clips, parse_member, volumes_root


def test_parse_member():
    c = parse_member("CochlScene/Test/CrowdedIndoor/CrowdedIndoor_user0827_14981574_002.wav")
    assert (c.split, c.scene, c.user, c.recording, c.segment) == ("Test", "CrowdedIndoor", "0827", "14981574", 2)
    assert c.key == "cochlscene/Test/CrowdedIndoor_user0827_14981574_002.wav"
    assert parse_member("CochlScene/Test/Park/") is None and parse_member("other.wav") is None


def test_groups_cover_each_scene_once():
    grouped = [s for g in GROUPS.values() for s in g]
    assert sorted(grouped) == sorted(SCENES)
    assert GROUPS["hospital_approx"] == ("CrowdedIndoor", "Restaurant", "Elevator", "Cafe")


def test_folder_works_on_any_computer(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("RSED_COCHLSCENE", raising=False)
    assert not Path(ROOT).is_absolute() and volumes_root() == Path(ROOT)
    with pytest.raises(FileNotFoundError, match="RSED_COCHLSCENE"):
        list_clips(ROOT)
    monkeypatch.setenv("RSED_COCHLSCENE", str(tmp_path))
    assert volumes_root(ROOT) == tmp_path
