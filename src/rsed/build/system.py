"""A detector being built: the hazards' score sources and rules, scored on cached parts with a set of heads,
calibrated on a site's background and decided like the runtime detector (same sources, rules and relabelling)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..detector import EvidenceFallback, HazardRule, HazardSpec, Relabel, Site, episode_starts
from ..detector.calibration import calibrate
from ..detector.head import LinearHead
from ..detector.sources import ScoringContext, sigmoid
from ..hazards.mixtures import HazardWindows
from .data import Part


def stream_hours(hw: HazardWindows) -> float:
    """Duration of the background recording in hours (sum over rows of the last window end)."""
    end = np.zeros(len(hw.rows))
    np.maximum.at(end, hw.row, hw.start_s + float(hw.meta["window_seconds"]))
    return float((end / 3600.0).sum())


@dataclass
class Scored:
    """Site-independent raw logits of every hazard over the windows of one part."""
    hw: HazardWindows
    raw: dict[str, np.ndarray]  # hazard -> (W, k)

    def select_rows(self, keep_rows: np.ndarray) -> "Scored":
        w = np.asarray(keep_rows, bool)[self.hw.row]
        return Scored(self.hw.select_rows(keep_rows), {k: v[w] for k, v in self.raw.items()})

    @property
    def row(self) -> np.ndarray:
        return self.hw.row


@dataclass(frozen=True)
class System:
    hazards: tuple[HazardSpec, ...]
    fallback: EvidenceFallback
    budget_per_hour: float
    relabelling: tuple[Relabel, ...] = ()

    @property
    def keys(self) -> list[str]:
        return [h.key for h in self.hazards]

    def rule(self, key: str) -> HazardRule:
        return HazardRule(next(h.rule for h in self.hazards if h.key == key), self.fallback)

    def score(self, part: Part, heads: dict[str, LinearHead]) -> Scored:
        ctx = ScoringContext(part.features, heads)
        return Scored(part.hw, {h.key: np.asarray(h.source.raw(ctx), np.float32) for h in self.hazards})

    def probs(self, scored: Scored, site: Site, key: str) -> np.ndarray:
        h = next(h for h in self.hazards if h.key == key)
        return sigmoid(np.asarray(h.source.combine(scored.raw[key], site.params.get(key, {})), np.float32))

    def calibrate(self, background: Scored, name: str = "", description: str = "") -> Site:
        """Source parameters, then [primary, fallback] thresholds of every hazard, on a background recording."""
        hours, row = stream_hours(background.hw), background.row
        params = {}
        for h in self.hazards:
            p = h.source.site_params(background.raw[h.key], row, hours, self.budget_per_hour)
            if p:
                params[h.key] = p
        site = Site(name, description, {}, params)
        thresholds = {k: calibrate(self.probs(background, site, k), row, hours, self.budget_per_hour, self.rule(k))
                      for k in self.keys}
        return Site(name, description, thresholds, params)

    def fired(self, scored: Scored, site: Site, relabel: bool = True) -> np.ndarray:
        """(W, H) windows decided as each hazard (primary or fallback), relabelled like the runtime detector."""
        probs = np.column_stack([self.probs(scored, site, k) for k in self.keys])
        fired = np.column_stack([self.rule(k).decide(probs[:, i], scored.row, *site.thresholds[k])[1]
                                 for i, k in enumerate(self.keys)])
        if relabel:
            for r in self.relabelling:
                r.apply(fired, probs, self.keys)
        return fired

    def false_alarms(self, background: Scored, site: Site) -> int:
        """Alert episodes (any hazard) on a background recording."""
        return int(episode_starts(self.fired(background, site, relabel=False).any(1), background.row).sum())
