"""AudioSet 527-class label list (copied from EfficientAT/metadata/class_labels_indices.csv)."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources


@dataclass(frozen=True)
class AudioSetClass:
    index: int
    mid: str
    name: str


@lru_cache(maxsize=1)
def audioset_classes() -> tuple[AudioSetClass, ...]:
    text = resources.files("rsed").joinpath("metadata/audioset_class_labels_indices.csv").read_text("utf-8")
    rows = list(csv.DictReader(text.splitlines()))
    classes = tuple(AudioSetClass(int(r["index"]), r["mid"], r["display_name"]) for r in rows)
    assert len(classes) == 527 and all(c.index == i for i, c in enumerate(classes))
    return classes


def audioset_names() -> list[str]:
    return [c.name for c in audioset_classes()]
