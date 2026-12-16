"""Per-window decisions of one hazard: a k-of-n primary rule plus an evidence-accumulation fallback.

All functions take a stream of windows in time order and `row` (W,) ids: windows of different rows never share a
rule window or a fallback history (a row is one clip or one continuous recording).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

LOGIT_CLIP = 1e-6  # log-odds are clipped at +-log((1 - 1e-6) / 1e-6) = +-13.8


def row_starts(row: np.ndarray) -> np.ndarray:
    """(W,) bool: the window starts a new row."""
    row = np.asarray(row)
    return np.r_[True, row[1:] != row[:-1]] if len(row) else np.empty(0, bool)


def episode_starts(alert: np.ndarray, row: np.ndarray) -> np.ndarray:
    """(W,) bool: the window starts an alert episode (alerting, and the previous window of the row is not)."""
    prev = np.r_[False, alert[:-1]] & ~row_starts(row)
    return alert & ~prev


@dataclass(frozen=True)
class KofN:
    """Fires when at least k of the last n windows of the row are at or above the threshold."""
    k: int
    n: int

    def __post_init__(self):
        if not 1 <= self.k <= self.n:
            raise ValueError(f"invalid k-of-n rule {self.k} of {self.n}")

    @property
    def span(self) -> int:
        """Windows from the first window of the rule to its decision."""
        return self.n - 1

    def __call__(self, above: np.ndarray, row: np.ndarray) -> np.ndarray:
        if (self.k, self.n) == (1, 1):
            return above
        cs = np.r_[0, np.cumsum(above, dtype=np.int64)]
        idx = np.arange(len(above))
        first = np.maximum.accumulate(np.where(row_starts(row), idx, 0))
        lo = np.maximum(idx - self.n + 1, first)
        return (cs[idx + 1] - cs[lo]) >= self.k


@dataclass(frozen=True)
class EvidenceFallback:
    """After two consecutive primary misses, the weighted sum of the last `windows` scores of the current segment.

    A segment starts at a new row and after every primary hit (the history is cleared). weights: "equal" or
    "decay0.7" (1, 0.7, 0.49, ...), newest first. values: "prob" (the scores) or "logit" (their log-odds, clipped).
    Windows that cannot fire get -inf.
    """
    windows: int = 3
    weights: str = "equal"
    values: str = "logit"

    def __post_init__(self):
        if self.weights not in ("equal", "decay0.7") or self.values not in ("prob", "logit") or self.windows < 1:
            raise ValueError(f"invalid fallback {self}")

    def score(self, s: np.ndarray, row: np.ndarray, primary: np.ndarray) -> np.ndarray:
        w = [1.0] * self.windows if self.weights == "equal" else [0.7 ** k for k in range(self.windows)]
        segment = np.cumsum(row_starts(row) | primary)
        if self.values == "logit":
            c = np.clip(s, LOGIT_CLIP, 1 - LOGIT_CLIP)
            s = np.log(c / (1 - c)).astype(c.dtype)
        v = np.where(primary, 0, s)
        z = v.copy()
        for lag in range(1, self.windows):
            z[lag:] += w[lag] * v[:-lag] * (segment[lag:] == segment[:-lag])
        eligible = ~primary & (np.r_[False, (~primary[:-1]) & (row[1:] == row[:-1])]
                               if len(primary) else np.empty(0, bool))
        return np.where(eligible, z, -np.inf)


@dataclass(frozen=True)
class EarlyAlert:
    """An auxiliary threshold on raw logit plus a linear correction from past windows."""
    threshold: float
    windows: int = 0
    weights: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __post_init__(self):
        if (not np.isfinite(self.threshold) or not 0 <= self.windows <= 8
                or len(self.weights) != 3 or not np.isfinite(self.weights).all()):
            raise ValueError(f"invalid early alert: {self}")

    def fires(self, z: np.ndarray, row: np.ndarray) -> np.ndarray:
        return self.score(z, row) > self.threshold

    def score(self, z: np.ndarray, row: np.ndarray) -> np.ndarray:
        if not self.windows or not len(z):
            return z
        past = np.full((self.windows, len(z)), -np.inf, dtype=np.float32)
        for lag in range(1, min(len(z), self.windows + 1)):
            past[lag - 1, lag:] = np.where(row[lag:] == row[:-lag], z[:-lag], -np.inf)
        valid = np.isfinite(past)
        n = valid.sum(axis=0)
        divisor = np.maximum(n, 1)
        mean = np.where(valid, past, 0).sum(axis=0) / divisor
        features = np.column_stack((np.where(n, z - mean, 0), np.where(n, past.max(axis=0) - z, 0),
                                    (past >= 0).sum(axis=0) / divisor)).astype(np.float32)
        return z + features @ np.asarray(self.weights, np.float32)


@dataclass(frozen=True)
class Relabel:
    """A window where `rename` fires and the score of `to` is at least `theta` is reported as `to` only
    (e.g. a dog bark that the crying head also scores high is adult crying)."""
    rename: str
    to: str
    theta: float

    def apply(self, fired: np.ndarray, scores: np.ndarray, keys: list[str]) -> np.ndarray:
        """Moves the matching windows in place; returns the (W,) mask of moved windows."""
        i, j = keys.index(self.rename), keys.index(self.to)
        moved = fired[:, i] & (scores[:, j] >= self.theta)
        fired[moved, i] = False
        fired[moved, j] = True
        return moved


@dataclass(frozen=True)
class HazardRule:
    """Primary k-of-n rule and fallback of one hazard; fires when either fires."""
    primary: KofN
    fallback: EvidenceFallback

    def decide(self, s: np.ndarray, row: np.ndarray, primary_threshold: float, fallback_threshold: float
               ) -> tuple[np.ndarray, np.ndarray]:
        """(primary, fired) per window."""
        p = self.primary(s >= primary_threshold, row)
        return p, p | (self.fallback.score(s, row, p) >= fallback_threshold)
