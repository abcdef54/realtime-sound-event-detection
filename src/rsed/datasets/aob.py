"""Dataset-AOB (Ospina 2020, https://zenodo.org/records/4319802, CC-BY-4.0).

10 urban sound classes, clips < ~4 s, mixed sample rates (8-96 kHz, mono/stereo). Expected layout
(as downloaded from Zenodo and extracted):

    <root>/downloads/metadata_Dataset-AOB.csv        dev: label -> source folders
    <root>/downloads/metadata_DatasetEVAL-AOB.csv    eval: folder, file_name, label (218 files)
    <root>/extracted/DATASET_AOB/<folder>/*.wav
    <root>/extracted/EVALUATION_dataset_AOB/<folder>/*.wav

The eval zip contains 20 extra files in alarm-siren_NIGENS_eval that are not listed in the eval
metadata; they are excluded (the official 218-file list is used).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from ..embeddings import AudioItem, EmbeddingTable
from ..evaluation.aob_mapping import AOB_TO_AUDIOSET, HAZARD_CLASSES
from .base import DATASETS, TaggingDataset

ZENODO_URL = "https://zenodo.org/records/4319802"
CLASSES = ("alarm_siren", "children_playing", "dog_bark", "engine", "footsteps", "glass_breaking",
           "gun_shot", "metro_train", "rain", "screams")
SPLIT_ID = {"dev": 1, "eval": 2}  # stored in the `fold` field of AudioItem / EmbeddingTable


@dataclass(frozen=True)
class AOBClip:
    path: Path
    label: str
    split: str  # "dev" | "eval"
    folder: str

    @property
    def key(self) -> str:
        return f"{self.split}/{self.folder}/{self.path.name}"


def _require(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found - download and extract Dataset-AOB from {ZENODO_URL}")
    return path


def load_clips(root: str | Path = "data/aob", split: str = "dev") -> list[AOBClip]:
    root = Path(root)
    clips: list[AOBClip] = []
    if split in ("dev", "all"):
        folder_label, label = {}, None
        with open(_require(root / "downloads" / "metadata_Dataset-AOB.csv"), newline="") as f:
            for row in csv.reader(f):
                if not row or row[0] in ("label", "Total Result") or row[0].startswith("("):
                    continue
                label = row[0].strip() or label  # label cell is blank on continuation rows
                if len(row) > 1 and row[1].strip():
                    folder_label[row[1].strip()] = label
        base = _require(root / "extracted" / "DATASET_AOB")
        for folder, lab in sorted(folder_label.items()):
            for p in sorted((base / folder).glob("*.wav")):
                clips.append(AOBClip(p, lab, "dev", folder))
    if split in ("eval", "all"):
        base = _require(root / "extracted" / "EVALUATION_dataset_AOB")
        with open(_require(root / "downloads" / "metadata_DatasetEVAL-AOB.csv"), newline="") as f:
            for row in csv.DictReader(f):
                clips.append(AOBClip(_require(base / row["folder"] / row["file_name"]), row["label"], "eval",
                                     row["folder"]))
    if split not in ("dev", "eval", "all"):
        raise ValueError("split must be dev | eval | all")
    unknown = {c.label for c in clips} - set(CLASSES)
    if unknown:
        raise ValueError(f"unexpected labels in metadata: {unknown}")
    return clips


def clip_info(clips: list[AOBClip]) -> list[dict]:
    """Original duration / sample rate / channels (header only, no audio decoding)."""
    out = []
    for c in clips:
        i = sf.info(str(c.path))
        out.append({"duration": i.duration, "sample_rate": i.samplerate, "channels": i.channels})
    return out


def to_items(clips: list[AOBClip]) -> list[AudioItem]:
    return [AudioItem(c.path, label=CLASSES.index(c.label), fold=SPLIT_ID[c.split], key=c.key) for c in clips]


@DATASETS.register("aob")
class AOBDataset(TaggingDataset):
    """Dataset-AOB, one split; every clip padded / truncated to `clip_seconds`."""

    name = "aob"
    title = "Dataset-AOB"
    mapping = AOB_TO_AUDIOSET
    hazard_classes = HAZARD_CLASSES

    def __init__(self, root: str | Path = "data/aob", split: str = "dev", clip_seconds: float = 4.0):
        self.root, self.split, self.clip_seconds = root, split, clip_seconds
        self._clips: list[AOBClip] | None = None

    @property
    def label_names(self) -> list[str]:
        return list(CLASSES)

    def clips(self) -> list[AOBClip]:
        if self._clips is None:
            self._clips = load_clips(self.root, self.split)
        return self._clips

    def items(self) -> list[AudioItem]:
        return to_items(self.clips())

    def subsets(self, table: EmbeddingTable) -> dict[str, np.ndarray]:
        """Breakdown by original duration / sample rate (and split for split=all)."""
        info = clip_info(self.clips())
        dur = np.array([i["duration"] for i in info])
        sr = np.array([i["sample_rate"] for i in info])
        subsets = {"orig_duration<1s": dur < 1.0, "orig_duration>=1s": dur >= 1.0,
                   "orig_sr<=16kHz": sr <= 16000, "orig_sr>16kHz": sr > 16000}
        if self.split == "all":
            subsets |= {f"split={s}": table.folds == i for s, i in SPLIT_ID.items()}
        return subsets
