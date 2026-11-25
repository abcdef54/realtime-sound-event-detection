"""Dataset abstractions.

Every dataset turns its own clip records into `AudioItem`s (path, label, fold, key) for the embedding
pipeline. Two kinds, matching the two evaluators:

  TaggingDataset   closed-set labelled clips, scored zero-shot by the AudioSet head mapped to the
                   dataset classes (`evaluation.TaggingEvaluator`): ESC-50, Dataset-AOB
  AnomalyDataset   unsupervised anomaly detection: clips grouped (e.g. per machine type), each clip
                   has a split (train = normal only / test), a unit id (bank granularity) and an
                   anomaly label (`anomaly.AnomalyEvaluator`): DCASE 2020 Task 2

A new dataset = a subclass registered in `DATASETS`; the evaluators do not change.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar, Protocol

import numpy as np

from ..embeddings import AudioItem, EmbeddingTable
from ..registry import Registry


class AudioDataset(ABC):
    name: ClassVar[str]  # registry name
    title: ClassVar[str]  # human-readable name, stored as meta["dataset"] in embedding caches


DATASETS: Registry[type[AudioDataset]] = Registry("dataset")


class TaggingDataset(AudioDataset):
    """Clips with one class label each; `mapping` maps AudioSet labels to the dataset classes
    (None = the ESC-50 mapping)."""

    mapping: ClassVar[tuple | None] = None
    clip_seconds: float | None = None

    @property
    @abstractmethod
    def label_names(self) -> list[str]: ...

    @abstractmethod
    def items(self) -> list[AudioItem]: ...

    def subsets(self, table: EmbeddingTable) -> dict[str, np.ndarray]:
        """Named boolean masks over the clips for a per-subset breakdown (default: none)."""
        return {}


class AnomalyClip(Protocol):
    key: str
    split: str  # "train" (normal only) | "test"
    machine_id: str  # bank granularity: one normal bank per id
    anomaly: int  # 0 normal / 1 anomaly (test labels are only used for evaluation)


class AnomalyDataset(AudioDataset):
    group_label: ClassVar[str] = "group"  # what a group is, e.g. "machine type"

    @property
    @abstractmethod
    def groups(self) -> tuple[str, ...]: ...

    @abstractmethod
    def load_group(self, group: str) -> list[AnomalyClip]: ...

    @abstractmethod
    def to_items(self, clips: list[AnomalyClip]) -> list[AudioItem]: ...

    @abstractmethod
    def clip_seconds(self, clips: list[AnomalyClip]) -> float:
        """Length every clip of the group is padded / truncated to."""
