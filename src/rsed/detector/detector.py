"""The detector: features -> hazard scores -> per-window decisions, alert onsets and relabelling."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .decision import episode_starts
from .features import FeatureLayout, Features
from .head import LinearHead
from .sources import ScoringContext, sigmoid
from .spec import DetectorSpec, Site


@dataclass
class Decisions:
    """Per window (W) and hazard (H, in `keys` order) of one site's thresholds."""
    keys: list[str]
    scores: np.ndarray  # (W, H) float32
    primary: np.ndarray  # (W, H) bool, k-of-n rule
    fired: np.ndarray  # (W, H) bool, primary or fallback, after relabelling
    onset: np.ndarray  # (W,) bool, an alert episode starts
    trace: dict[str, np.ndarray] | None = None  # optional pre-relabel rule masks for saved recordings


class Detector:
    def __init__(self, spec: DetectorSpec, layout: FeatureLayout, heads: dict[str, LinearHead],
                 bundle: Path | None = None):
        spec.validate()
        for h in spec.hazards:  # a head reads the feature vector, followed by its mean over the context if any
            width = layout.width * (2 if h.source.head_context() > 1 else 1)
            for name in h.source.heads():
                if len(heads[name].mean) != width:
                    raise ValueError(f"{spec.name}: head {name} takes {len(heads[name].mean)} inputs, hazard {h.key} "
                                     f"gives it {width}")
        self.spec, self.layout, self.heads, self.bundle = spec, layout, heads, bundle

    @classmethod
    def load(cls, bundle: str | Path) -> "Detector":
        bundle = Path(bundle)
        spec = DetectorSpec.load(bundle)
        return cls(spec, FeatureLayout.load(bundle / spec.feature_metadata),
                   {n: LinearHead.load(bundle / f) for n, f in spec.heads.items()}, bundle)

    @property
    def keys(self) -> list[str]:
        return self.spec.keys

    def site(self, name: str) -> Site:
        return self.spec.sites[name]

    def features(self, main: np.ndarray, extra: np.ndarray, row: np.ndarray | None = None) -> Features:
        """Feature vectors of int8 model outputs (main: blocks + direct logits, extra: one-value outputs)."""
        return self.layout.dequantise(main, extra, row)

    def logits(self, features: Features, site: str | Site) -> np.ndarray:
        """(W, H) float32 logits with the site's score-source parameters."""
        site = self.site(site) if isinstance(site, str) else site
        ctx = ScoringContext(features, self.heads)
        z = [h.source.logits(ctx, site.params.get(h.key, {})) for h in self.spec.hazards]
        return np.column_stack(z).astype(np.float32, copy=False)

    def scores(self, features: Features, site: str | Site) -> np.ndarray:
        """(W, H) float32 hazard probabilities at the given site."""
        return sigmoid(self.logits(features, site))

    def decide(self, scores: np.ndarray, row: np.ndarray, site: str | Site, *,
               logits: np.ndarray | None = None, trace: bool = False) -> Decisions:
        site = self.site(site) if isinstance(site, str) else site
        if site.early_alerts and (logits is None or logits.shape != scores.shape):
            raise ValueError("early alerts require the raw logits corresponding to scores")
        primary = np.zeros(scores.shape, bool)
        fired = np.zeros(scores.shape, bool)
        evidence = {"early": np.zeros_like(fired), "fallback": np.zeros_like(fired)} if trace else None
        for i, k in enumerate(self.keys):
            primary[:, i], fired[:, i] = self.spec.rule(k).decide(scores[:, i], row, *site.thresholds[k])
            if evidence is not None:
                evidence["fallback"][:, i] = fired[:, i] & ~primary[:, i]
            if k in site.early_alerts:
                rule = site.early_alerts[k]
                adjusted = rule.score(logits[:, i], row)
                early = adjusted > rule.threshold
                fired[:, i] |= early
                if evidence is not None:
                    evidence["early"][:, i] = early
                    evidence[f"adjusted:{k}"] = adjusted[early]
        onset = episode_starts(fired.any(1), row)  # relabelling moves a decision between hazards, never removes one
        for r in self.spec.relabelling:
            moved = r.apply(fired, scores, self.keys)
            if evidence is not None:
                evidence[f"{r.rename}>{r.to}"] = moved
        return Decisions(self.keys, scores, primary, fired, onset, evidence)

    def run(self, features: Features, site: str | Site, *, trace: bool = False) -> Decisions:
        z = self.logits(features, site)
        return self.decide(sigmoid(z), features.row, site, logits=z, trace=trace)
