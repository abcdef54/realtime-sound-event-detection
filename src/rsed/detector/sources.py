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

import math
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, fields
from typing import Mapping

import numpy as np

from .head import LinearHead
from ..registry import Registry
from .features import Features

SOURCES: Registry[type["ScoreSource"]] = Registry("score source")


def sigmoid(z: np.ndarray) -> np.ndarray:
    """Logistic function in the dtype of z (float32 throughout the detector)."""
    return 1.0 / (1.0 + np.exp(-z))


def with_context(x: np.ndarray, row: np.ndarray, k: int, stride: int = 1) -> np.ndarray:
    """[x_t, mean of x over k windows of the same row: t, t - stride, ..., t - (k - 1) stride]; at the start of a row
    the mean is over the windows there are. Rows contiguous and in time order."""
    if k == 1:
        return x
    idx = np.arange(len(x))
    first = np.r_[0, np.flatnonzero(row[1:] != row[:-1]) + 1]
    start_of = np.repeat(first, np.diff(np.r_[first, len(x)]))
    if stride == 1:
        c = np.cumsum(np.vstack([np.zeros((1, x.shape[1]), np.float64), x.astype(np.float64)]), 0)
        lo = np.maximum(idx - k + 1, start_of)
        mean = (c[idx + 1] - c[lo]) / (idx + 1 - lo)[:, None]
    else:
        total, n = x.astype(np.float64), np.ones(len(x))
        for j in range(1, k):
            ok = idx - j * stride >= start_of
            total[ok] += x[idx[ok] - j * stride]
            n[ok] += 1
        mean = total / n[:, None]
    return np.hstack([x, mean.astype(np.float32)])


class ScoringContext:
    """The features of one run plus the loaded heads; head outputs are computed once per head and input."""

    def __init__(self, features: Features, heads: Mapping[str, LinearHead]):
        self.features = features
        self.heads = heads
        self._cache: dict[tuple, np.ndarray] = {}

    def head_logits(self, head: str, context_windows: int = 1, stride: int = 1) -> np.ndarray:
        """(W, K) logits of a head on the feature vectors, with `context_windows` of context `stride` apart."""
        key = (head, context_windows, stride)
        if key not in self._cache:
            f = self.features
            self._cache[key] = self.heads[head].logits(with_context(f.x, f.row, context_windows, stride))
        return self._cache[key]


class ScoreSource(ABC):
    """One hazard's logit per window, in two steps: site-independent raw logits (W, k) from the features, then a
    combination with the site's calibrated parameters. Subclasses are frozen dataclasses of their spec parameters."""

    type: str  # set by `register_source`

    @abstractmethod
    def raw(self, ctx: ScoringContext) -> np.ndarray:
        """(W, k) float32 logits that do not depend on the site."""

    def combine(self, raw: np.ndarray, params: Mapping) -> np.ndarray:
        """(W,) the hazard's logits from the raw logits and the site's parameters of this source."""
        return raw[:, 0]

    def site_params(self, raw: np.ndarray, row: np.ndarray, hours: float, budget: float) -> dict:
        """The site's parameters of this source, calibrated on the raw logits of its background recording."""
        return {}

    def logits(self, ctx: ScoringContext, params: Mapping) -> np.ndarray:
        return self.combine(self.raw(ctx), params)

    def heads(self) -> tuple[str, ...]:
        """Names of the heads this source reads."""
        return ()

    def head_context(self) -> tuple[int, int]:
        """(windows, stride) of the context the heads it reads get ((1, 1): the window's feature vector only)."""
        return 1, 1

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
    """One output of a linear head on the window's feature vector."""
    head: str
    output: str

    def heads(self):
        return (self.head,)

    def raw(self, ctx):
        j = list(ctx.heads[self.head].keys).index(self.output)
        return ctx.head_logits(self.head)[:, j:j + 1]


@register_source("context_head")
@dataclass(frozen=True)
class ContextHeadOutput(ScoreSource):
    """A one-output head on [x_t, mean of the feature vector over `context_windows` windows `stride` apart, the
    window itself included]."""
    head: str
    context_windows: int
    stride: int = 1

    def heads(self):
        return (self.head,)

    def head_context(self):
        return self.context_windows, self.stride

    def raw(self, ctx):
        return ctx.head_logits(self.head, self.context_windows, self.stride)[:, :1]

    def to_json(self) -> dict:
        d = super().to_json()
        if self.stride == 1:  # consecutive windows: written as before the option existed
            del d["stride"]
        return d


@register_source("calibrated_or")
@dataclass(frozen=True)
class CalibratedOr(ScoreSource):
    """Several parts merged into one class: max over parts of (max of the part's direct AudioSet logits - offset).

    The offsets (one per part, in `part_names` order) are site parameters: each is the logit of the threshold the
    part alone would get as a one-window rule on the site's background under the same budget, so every part is
    measured from its own threshold.
    """
    part_names: tuple[str, ...]
    part_classes: tuple[tuple[int, ...], ...]

    def merged_classes(self):
        return self.part_names

    def raw(self, ctx):
        return np.column_stack([ctx.features.direct(c).max(1) for c in self.part_classes])

    def combine(self, raw, params):
        off = params["offsets"]
        if len(off) != raw.shape[1]:
            raise ValueError(f"{raw.shape[1]} parts but {len(off)} offsets")
        return np.maximum.reduce([raw[:, i] - o for i, o in enumerate(off)])

    def site_params(self, raw, row, hours, budget):
        from .calibration import one_window_threshold
        offsets = []
        for i in range(raw.shape[1]):
            t = one_window_threshold(sigmoid(raw[:, i]), row, hours, budget)
            offsets.append(math.log(t / (1 - t)))
        return {"offsets": offsets}
