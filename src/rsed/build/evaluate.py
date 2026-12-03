"""Event-level recall of a detector being built (each site's protocol in rsed.build.sites uses these).

Events are counted at three event-to-background levels (loud / mid / 0 dB). An event counts as detected, class-aware, when an alert episode of its hazard starts in a window that overlaps the
event (up to n - 1 hops after it, the k-of-n confirmation), from the primary rule or from the fallback. Delay = end
of that window minus the event onset. Class-agnostic: an episode of any hazard. Decisions are those of the runtime
detector; with `relabel` its relabelling rules move decisions between hazards before events are counted.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..detector import Site, episode_starts
from .system import Scored, System

LEVELS = {"loud": (20, 30), "mid": (6, 10, 12), "zero": (0,)}  # event-to-background ratios (dB) per level
LIMITS = {"5s": 5.0, "10s": 10.0, "any": math.inf}


@dataclass
class Events:
    """Scored windows of a part and, per row, the hazard whose event it holds ("" = not counted) and its level."""
    scored: Scored
    hazard: np.ndarray  # (rows,) str
    level: np.ndarray  # (rows,) int


def streams(system: System, scored: Scored, site: Site, relabel: bool) -> tuple[np.ndarray, np.ndarray]:
    """(primary, fallback) decision windows (W, H) per hazard. Relabelling moves both streams of a moved window
    from the renamed hazard to the other one, as the runtime moves the decision."""
    probs = np.column_stack([system.probs(scored, site, k) for k in system.keys])
    prim, fb = np.zeros(probs.shape, bool), np.zeros(probs.shape, bool)
    for i, k in enumerate(system.keys):
        rule, (t, u) = system.rule(k), site.thresholds[k]
        prim[:, i] = rule.primary(probs[:, i] >= t, scored.row)
        fb[:, i] = rule.fallback.score(probs[:, i], scored.row, prim[:, i]) >= u
    if relabel:
        for r in system.relabelling:
            i, j = system.keys.index(r.rename), system.keys.index(r.to)
            moved = (prim[:, i] | fb[:, i]) & (probs[:, j] >= r.theta)
            prim[moved, j] |= prim[moved, i]
            fb[moved, j] |= fb[moved, i]
            prim[moved, i] = fb[moved, i] = False
    return prim, fb


def event_hits(alert: np.ndarray, scored: Scored, lag_s: float) -> tuple[np.ndarray, np.ndarray]:
    """Per row: (detected, delay s) of an episode of `alert` starting in a window that overlaps the row's event
    (window start before the event end + lag_s)."""
    hw = scored.hw
    st = episode_starts(alert, hw.row)
    win = float(hw.meta["window_seconds"])
    on, off = hw.onset[hw.row], hw.offset[hw.row]
    hit = st & (hw.start_s < off + lag_s) & (hw.start_s + win > on)
    det = np.zeros(len(hw.rows), bool)
    delay = np.full(len(hw.rows), np.nan)
    for w in np.flatnonzero(hit)[::-1]:  # keep the earliest window per row
        det[hw.row[w]] = True
        delay[hw.row[w]] = hw.start_s[w] + win - hw.onset[hw.row[w]]
    return det, delay


def delays(system: System, scored: Scored, site: Site, relabel: bool) -> dict[str, np.ndarray]:
    """Per hazard: per row delay of its detection (NaN = none)."""
    prim, fb = streams(system, scored, site, relabel)
    hop = float(scored.hw.meta["hop_seconds"])
    out = {}
    for i, k in enumerate(system.keys):
        lag = system.rule(k).primary.span * hop
        d1, t1 = event_hits(prim[:, i], scored, lag)
        d2, t2 = event_hits(fb[:, i], scored, lag)
        out[k] = np.where(d1 | d2, np.fmin(t1, t2), np.nan)
    return out


def collect(system: System, groups: list[Events], site: Site, relabel: bool) -> list[dict]:
    """One record per counted event: hazard, level, class-aware and class-agnostic delay."""
    recs = []
    for g in groups:
        per = delays(system, g.scored, site, relabel)
        anyd = np.fmin.reduce([per[k] for k in system.keys])
        for i in np.flatnonzero(g.hazard != ""):
            recs.append({"hazard": g.hazard[i], "level": int(g.level[i]), "aware": float(per[g.hazard[i]][i]),
                         "any": float(anyd[i])})
    return recs


def _at_level(r: dict, levels: tuple) -> bool:
    return r["level"] in levels


def _recall_with_delays(rs: list[dict], c: str) -> dict:
    """Recall within each delay limit, median / max delay and the event count of records `rs` (c: aware or any)."""
    got = [r[c] for r in rs if not math.isnan(r[c])]
    return {**{lim: float(np.mean([r[c] <= x for r in rs])) for lim, x in LIMITS.items()},
            "median_delay_s": float(np.median(got)) if got else None,
            "max_delay_s": float(np.max(got)) if got else None, "events": len(rs)}


def summarise(recs: list[dict], keys: list[str]) -> dict:
    """Per hazard: recall (class-aware, no delay limit) and event count per level; pooled over the hazards (and
    over all but adult crying): class-aware and class-agnostic recall per level and delay limit."""
    out = {"per_hazard_loud_mid_0db": {}, "events_loud_mid_0db": {}}
    for k in keys:
        rs = [r for r in recs if r["hazard"] == k]
        out["per_hazard_loud_mid_0db"][k] = [
            float(np.mean([not math.isnan(r["aware"]) for r in rs if _at_level(r, b)]))
            if any(_at_level(r, b) for r in rs) else None for b in LEVELS.values()]
        out["events_loud_mid_0db"][k] = [sum(_at_level(r, b) for r in rs) for b in LEVELS.values()]
    pools = ((f"pooled{len(keys)}", keys),
             (f"pooled{len(keys) - 1}_without_adult_cry", [k for k in keys if k != "adult_cry"]))
    for name, ks in pools:
        out[name] = {c: {ln: _recall_with_delays([r for r in recs if r["hazard"] in ks and _at_level(r, b)], c)
                         for ln, b in LEVELS.items()} for c in ("aware", "any")}
    return out


def mean_dicts(ds: list):
    if isinstance(ds[0], dict):
        return {k: mean_dicts([d[k] for d in ds]) for k in ds[0]}
    if isinstance(ds[0], list):
        return [mean_dicts([d[i] for d in ds]) for i in range(len(ds[0]))]
    if ds[0] is None or isinstance(ds[0], int):
        return ds[0]
    return float(np.mean(ds))
