"""CochlScene member-name parsing, scene groups and manifests (no audio)."""
from rsed.datasets.cochlscene import GROUPS, SCENES, parse_member, read_manifest, write_manifest


def test_parse_member():
    c = parse_member("CochlScene/Test/CrowdedIndoor/CrowdedIndoor_user0827_14981574_002.wav")
    assert (c.split, c.scene, c.user, c.recording, c.segment) == ("Test", "CrowdedIndoor", "0827", "14981574", 2)
    assert c.key == "cochlscene/Test/CrowdedIndoor_user0827_14981574_002.wav"
    assert parse_member("CochlScene/Test/Park/") is None and parse_member("other.wav") is None


def test_groups_cover_each_scene_once():
    grouped = [s for g in GROUPS.values() for s in g]
    assert sorted(grouped) == sorted(SCENES)
    assert GROUPS["hospital_approx"] == ("CrowdedIndoor", "Restaurant", "Elevator", "Cafe")


def test_manifest_roundtrip(tmp_path):
    clips = [parse_member("CochlScene/Train/Cafe/Cafe_user0002_15508228_000.wav"),
             parse_member("CochlScene/Val/Elevator/Elevator_user0139_14983290_009.wav")]
    assert read_manifest(write_manifest(clips, tmp_path / "m.csv")) == clips
