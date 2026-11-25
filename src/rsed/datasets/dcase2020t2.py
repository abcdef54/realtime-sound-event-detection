"""DCASE 2020 Challenge Task 2 development dataset (anomalous sound detection, machine condition monitoring).

https://zenodo.org/records/3678171 - CC-BY-NC-SA-4.0 (non-commercial). Expected layout after extraction:

    <root>/extracted/<machine_type>/train/normal_id_XX_NNNNNNNN.wav     (normal only)
    <root>/extracted/<machine_type>/test/{normal,anomaly}_id_XX_NNNNNNNN.wav

16 kHz mono; ToyCar clips are 11 s, all others 10 s. The task is unsupervised: training data contains
normal sounds only; test labels (normal/anomaly) are used for evaluation only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import soundfile as sf

from ..embeddings import AudioItem
from .base import DATASETS, AnomalyDataset

ZENODO_URL = "https://zenodo.org/records/3678171"
MACHINE_TYPES = ("ToyCar", "ToyConveyor", "fan", "pump", "slider", "valve")
_NAME = re.compile(r"^(normal|anomaly)_id_(\d+)_(\d+)\.wav$")


@dataclass(frozen=True)
class DcaseClip:
    path: Path
    machine_type: str
    machine_id: str  # e.g. "00"
    split: str  # "train" | "test"
    anomaly: int  # 0 = normal, 1 = anomaly

    @property
    def key(self) -> str:
        return f"{self.machine_type}/{self.split}/{self.path.name}"


def load_clips(root: str | Path = "data/dcase2020_task2", machine_type: str = "fan",
               splits: tuple[str, ...] = ("train", "test")) -> list[DcaseClip]:
    if machine_type not in MACHINE_TYPES:
        raise ValueError(f"machine_type must be one of {MACHINE_TYPES}")
    base = Path(root) / "extracted" / machine_type
    if not base.exists():
        raise FileNotFoundError(f"{base} not found - download and extract {ZENODO_URL}")
    clips = []
    for split in splits:
        for p in sorted((base / split).glob("*.wav")):
            m = _NAME.match(p.name)
            if not m:
                raise ValueError(f"unexpected file name {p}")
            clips.append(DcaseClip(p, machine_type, m.group(2), split, int(m.group(1) == "anomaly")))
    if any(c.split == "train" and c.anomaly for c in clips):
        raise ValueError("anomalous clip found in the training split - dataset layout is not as expected")
    return clips


def native_seconds(clips: list[DcaseClip]) -> float:
    """Clip duration of a machine type (all files of a type have the same length); checks a few files."""
    durs = {round(sf.info(str(c.path)).duration, 3) for c in clips[:: max(1, len(clips) // 20)]}
    if len(durs) != 1:
        raise ValueError(f"mixed clip durations {durs}")
    return durs.pop()


def to_items(clips: list[DcaseClip]) -> list[AudioItem]:
    """label = 0 normal / 1 anomaly; fold = integer machine ID; split is encoded in the key."""
    return [AudioItem(c.path, label=c.anomaly, fold=int(c.machine_id), key=c.key) for c in clips]


@DATASETS.register("dcase2020t2")
class DCASE2020T2Dataset(AnomalyDataset):
    """Development set; groups = machine types, unit id = machine ID (one normal bank each)."""

    name = "dcase2020t2"
    title = "DCASE2020-T2-dev"
    group_label = "machine type"
    groups = MACHINE_TYPES

    def __init__(self, root: str | Path = "data/dcase2020_task2"):
        self.root = root

    def load_group(self, group: str) -> list[DcaseClip]:
        return load_clips(self.root, group)

    def to_items(self, clips: list[DcaseClip]) -> list[AudioItem]:
        return to_items(clips)

    def clip_seconds(self, clips: list[DcaseClip]) -> float:
        return native_seconds(clips)
