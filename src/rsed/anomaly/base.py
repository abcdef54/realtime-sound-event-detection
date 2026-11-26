"""Interface of an unsupervised anomaly scorer (fitted on normal embeddings only)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np


class AnomalyScorer(ABC):
    """fit(normal) -> score(x): higher = more anomalous. `threshold` is a label-free decision
    threshold (None if the method has none); `meta` is stored with the saved scorer."""

    threshold: float | None
    meta: dict

    @abstractmethod
    def fit(self, normal: np.ndarray) -> "AnomalyScorer": ...

    @abstractmethod
    def score(self, x: np.ndarray) -> np.ndarray: ...

    @abstractmethod
    def save(self, path: str | Path) -> Path: ...

    def diagnostics(self) -> dict:
        """Extra per-fit numbers reported next to the metrics (e.g. bank size)."""
        return {}
