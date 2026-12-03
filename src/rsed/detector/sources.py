"""Score sources: how one hazard's per-window logit is computed from the features (Strategy + Registry).

A hazard's spec names its source by `type`; the class registered under that name computes the logit. A new kind of
score is a new class registered here: the detector, the spec format and the build pipeline need no new branch.

    @SOURCES.register("my_source")
    @dataclass(frozen=True)
    class MySource(ScoreSource):
        ...
        def logits(self, ctx, params): ...
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, fields
from typing import Mapping

import numpy as np

from ..hazard_head import LinearHead
from ..registry import Registry
from .features import Features

SOURCES: Registry[type["ScoreSource"]] = Registry("score source")


def sigmoid(z: np.ndarray) -> np.ndarray:
    """Logistic function in the dtype of z (float32 throughout the detector)."""
    return 1.0 / (1.0 + np.exp(-z))


def with_context(x: np.ndarray, row: np.ndarray, k: int) -> np.ndarray:
    """[x_t, mean of x over the last k windows of the same row]; at the start of a row the mean is over fewer
    windows. Rows contiguous and in time order."""
    if k == 1:
        return x
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1]), np.float64), x.astype(np.float64)]), 0)
    idx = np.arange(len(x))
    first = np.r_[0, np.flatnonzero(row[1:] != row[:-1]) + 1]
    start_of = np.repeat(first, np.diff(np.r_[first, len(x)]))
    lo = np.maximum(idx - k + 1, start_of)
    mean = (c[idx + 1] - c[lo]) / (idx + 1 - lo)[:, None]
    return np.hstack([x, mean.astype(np.float32)])


class ScoringContext:
    """The features of one run plus the loaded heads; head outputs are computed once per head and input."""

    def __init__(self, features: Features, heads: Mapping[str, LinearHead]):
        self.features = features
        self.heads = heads
        self._cache: dict[tuple, np.ndarray] = {}

    def head_logits(self, head: str, with_extra: bool = False, context_windows: int = 1) -> np.ndarray:
        """(W, K) logits of a head on [main(, extra)], with `context_windows` of context."""
        key = (head, with_extra, context_windows)
        if key not in self._cache:
            f = self.features
            x = np.hstack([f.main, f.extra]) if with_extra else f.main
            self._cache[key] = self.heads[head].logits(with_context(x, f.row, context_windows))
        return self._cache[key]


class ScoreSource(ABC):
    """One hazard's logit per window. Subclasses are frozen dataclasses of their spec parameters."""

    type: str  # set by `register_source`

    @abstractmethod
    def logits(self, ctx: ScoringContext, params: Mapping) -> np.ndarray:
        """(W,) float32 logits. `params`: the site's calibrated parameters of this source (may be empty)."""

    def heads(self) -> tuple[str, ...]:
        """Names of the heads this source reads."""
        return ()

    def merged_classes(self) -> tuple[str, ...]:
        """Classes this source merges into its hazard (their labelled events count as the hazard)."""
        return ()

    def to_json(self) -> dict:
        return {"type": self.type, **asdict(self)}

    @staticmethod
    def from_json(d: Mapping) -> "ScoreSource":
        cls = SOURCES.get(d["type"])
        names = {f.name for f in fields(cls)}
        unknown = set(d) - names - {"type"}
        if unknown:
            raise ValueError(f"unknown fields for source '{d['type']}': {sorted(unknown)}")
        return cls(**{k: _tuples(v) for k, v in d.items() if k != "type"})


def _tuples(v):
    """JSON lists back to (nested) tuples, so a source read from JSON equals the one written."""
    return tuple(_tuples(x) for x in v) if isinstance(v, list) else v


def register_source(name: str):
    def deco(cls):
        cls.type = name
        return SOURCES.add(name, cls)
    return deco


@register_source("head")
@dataclass(frozen=True)
class HeadOutput(ScoreSource):
    """One output of a linear head on the window's main features."""
    head: str
    output: str

    def heads(self):
        return (self.head,)

    def logits(self, ctx, params):
        return ctx.head_logits(self.head)[:, list(ctx.heads[self.head].keys).index(self.output)]


@register_source("context_head")
@dataclass(frozen=True)
class ContextHeadOutput(ScoreSource):
    """A one-output head on [features_t, mean of the features over the last `context_windows` windows]; with
    `with_extra` the features are the main features followed by the extra outputs."""
    head: str
    context_windows: int
    with_extra: bool = True

    def heads(self):
        return (self.head,)

    def logits(self, ctx, params):
        return ctx.head_logits(self.head, self.with_extra, self.context_windows)[:, 0]


@register_source("calibrated_or")
@dataclass(frozen=True)
class CalibratedOr(ScoreSource):
    """Several parts merged into one class: max over parts of (max of the part's direct AudioSet logits - offset).

    The offsets (one per part, in `part_names` order) are site parameters: each is the logit of the threshold the
    part alone would get on the site's calibration background, so every part is measured from its own threshold.
    """
    part_names: tuple[str, ...]
    part_classes: tuple[tuple[int, ...], ...]

    def merged_classes(self):
        return self.part_names

    def logits(self, ctx, params):
        off = params["offsets"]
        if len(off) != len(self.part_classes):
            raise ValueError(f"{len(self.part_classes)} parts but {len(off)} offsets")
        return np.maximum.reduce([ctx.features.direct(c).max(1) - o for c, o in zip(self.part_classes, off)])

    def part_logits(self, ctx) -> np.ndarray:
        """(W, parts) the uncalibrated part logits (to calibrate the offsets)."""
        return np.column_stack([ctx.features.direct(c).max(1) for c in self.part_classes])

