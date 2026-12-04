"""CochlScene (Jeong & Park 2022, https://zenodo.org/records/7080122, CC BY-SA 3.0): 76,115 crowdsourced 10 s
clips (44.1 kHz mono) of 13 acoustic scenes from 831 users, with an official Train / Val / Test split in which no
user and no recording occurs in two splits.

The split ZIP volumes are kept as downloaded (CochlScene.z01..z05 + CochlScene.zip, e.g. on an external drive)
and members are read directly (scripts/anomaly_datasets/split_zip.py); nothing is extracted.
Member names: CochlScene/<Train|Val|Test>/<Scene>/<Scene>_user<id>_<recording>_<segment>.wav

Scene groups (decided after listening to 8 Train clips per scene, research/listening_reviews/cochlscene_scene_review.csv):
    hospital_approx  CrowdedIndoor, Restaurant (like a hospital canteen), Elevator, Cafe
    home_approx      Kitchen (one person cooking: low diversity), Restroom
    outdoor          Park, ResidentialArea (outdoor), Street
    hard_negative    Bus, Subway, SubwayStation, Car (noisy; sounds confusable with sirens/alarms)
The Test split is the project's final test set: use Train/Val for tuning.
"""
from __future__ import annotations

import csv
import io
import os
import re
from dataclasses import dataclass, fields
from pathlib import Path

SCENES = ("Bus", "Cafe", "Car", "CrowdedIndoor", "Elevator", "Kitchen", "Park", "ResidentialArea", "Restaurant",
          "Restroom", "Street", "Subway", "SubwayStation")
SPLITS = ("Train", "Val", "Test")
GROUPS = {
    "hospital_approx": ("CrowdedIndoor", "Restaurant", "Elevator", "Cafe"),
    "home_approx": ("Kitchen", "Restroom"),
    "outdoor": ("Park", "ResidentialArea", "Street"),
    "hard_negative": ("Bus", "Subway", "SubwayStation", "Car"),
}
SAMPLE_RATE = 44100
# Where the split ZIP volumes are. The rendered mixture parts record this folder in their rows (and so in their
# hashes), so it stays the default for every machine; RSED_COCHLSCENE reads the volumes from another folder.
ROOT = "/mnt/e/datasets/cochlscene"


def volumes_root(recorded: str | Path = ROOT) -> Path:
    """The folder to read the volumes from: RSED_COCHLSCENE if set, else the recorded folder."""
    return Path(os.environ.get("RSED_COCHLSCENE") or recorded)
_NAME = re.compile(r"^CochlScene/(Train|Val|Test)/([A-Za-z]+)/\2_user(\d+)_(\d+)_(\d+)\.wav$")


@dataclass(frozen=True)
class CochlClip:
    split: str
    scene: str
    user: str
    recording: str
    segment: int
    member: str  # path inside the ZIP

    @property
    def key(self) -> str:
        return f"cochlscene/{self.split}/{self.member.rsplit('/', 1)[-1]}"


def parse_member(member: str) -> CochlClip | None:
    m = _NAME.match(member)
    if not m:
        return None
    split, scene, user, rec, seg = m.groups()
    return CochlClip(split, scene, user, rec, int(seg), member)


def volumes(root: str | Path) -> list[Path]:
    root = Path(root)
    vols = sorted(root.glob("CochlScene.z[0-9][0-9]")) + [root / "CochlScene.zip"]
    missing = [v for v in vols if not v.exists()]
    if missing or len(vols) < 2:
        raise FileNotFoundError(f"CochlScene volumes missing under {root}: {missing or 'CochlScene.z01..'}")
    return vols


def _split_zip():
    from .zipvolumes import SplitZip, VolumeReader
    return SplitZip, VolumeReader


def list_clips(root: str | Path, splits=SPLITS, scenes=SCENES) -> list[CochlClip]:
    """Clips of the given splits and scenes, read from the ZIP directory (no audio is touched). `root` is the recorded
    folder; the volumes are read where volumes_root says (RSED_COCHLSCENE)."""
    SplitZip, VolumeReader = _split_zip()
    with VolumeReader(volumes(volumes_root(root))) as joined, SplitZip(joined) as z:
        clips = [c for c in map(parse_member, z.namelist()) if c and c.split in splits and c.scene in scenes]
    return sorted(clips, key=lambda c: (SPLITS.index(c.split), c.scene, c.user, c.recording, c.segment))


class CochlAudio:
    """Reads clip audio from the split ZIPs; open one per process (DataLoader workers)."""

    def __init__(self, root: str | Path):
        self.root, self._zip = volumes_root(root), None

    def read(self, clip: CochlClip, sample_rate: int = 32000):
        import numpy as np
        import soundfile as sf
        import soxr
        if self._zip is None:
            SplitZip, VolumeReader = _split_zip()
            self._zip = SplitZip(VolumeReader(volumes(self.root)))
        data, sr = sf.read(io.BytesIO(self._zip.read(clip.member)), dtype="float32", always_2d=True)
        y = data.mean(axis=1)
        return (soxr.resample(y, sr, sample_rate, quality="HQ") if sr != sample_rate else y).astype(np.float32)


def write_manifest(clips: list[CochlClip], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([fl.name for fl in fields(CochlClip)])
        for c in clips:
            w.writerow([c.split, c.scene, c.user, c.recording, c.segment, c.member])
    return path


def read_manifest(path: str | Path) -> list[CochlClip]:
    with open(path, newline="") as f:
        return [CochlClip(r["split"], r["scene"], r["user"], r["recording"], int(r["segment"]), r["member"])
                for r in csv.DictReader(f)]
