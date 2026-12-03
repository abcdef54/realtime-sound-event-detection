"""Thresholds under a false-alarm budget, chosen on a site's background recording (no hazard events in it).

The budget is in alert episodes per hour. The primary threshold is the lowest one whose k-of-n rule stays within
the budget; the fallback threshold is the lowest one whose fallback alone stays within the same budget (so a hazard
may raise up to twice its budget: primary and fallback each).
"""
from __future__ import annotations

import numpy as np

from .decision import HazardRule, KofN, episode_starts


def episode_counts(s: np.ndarray, row: np.ndarray, thresholds: np.ndarray) -> np.ndarray:
    """Alert episodes of a one-window rule for every threshold at once (exact):
    episodes(t) = #{windows with s >= t} - #{consecutive window pairs of one row with both s >= t}."""
    same = np.r_[False, row[1:] == row[:-1]]
    pair_min = np.minimum(s[1:], s[:-1])[same[1:]]
    a, b = np.sort(s), np.sort(pair_min)
    return (len(a) - np.searchsorted(a, thresholds, "left")) - (len(b) - np.searchsorted(b, thresholds, "left"))


def _candidates(s: np.ndarray) -> np.ndarray:
    return np.r_[np.unique(s), np.nextafter(np.float32(s.max()), np.float32(np.inf))]


def one_window_threshold(s: np.ndarray, row: np.ndarray, hours: float, budget: float) -> float:
    """Lowest threshold with <= budget episodes per hour. Episode counts are not monotone in the threshold, so every
    distinct score is a candidate."""
    cand = _candidates(s)
    ok = np.flatnonzero(episode_counts(s, row, cand) / hours <= budget)
    return float(cand[ok[0]])


def primary_threshold(s: np.ndarray, row: np.ndarray, hours: float, budget: float, rule: KofN) -> float:
    """Threshold of a k-of-n rule under the budget: bisection over the distinct scores (episode counts are nearly
    monotone), then the smallest feasible candidate in the 50 below the bisection point."""
    if (rule.k, rule.n) == (1, 1):
        return one_window_threshold(s, row, hours, budget)
    cand = _candidates(s)
    fits = lambda i: episode_starts(rule(s >= cand[i], row), row).sum() / hours <= budget  # noqa: E731
    lo, hi = 0, len(cand) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if fits(mid) else (mid + 1, hi)
    for j in range(max(0, lo - 50), lo):  # non-monotone neighbourhood
        if fits(j):
            return float(cand[j])
    return float(cand[lo])


def fallback_threshold(fallback_scores: np.ndarray, row: np.ndarray, hours: float, budget: float) -> float:
    """Lowest fallback threshold whose fallback alone stays within the budget (+inf if none does)."""
    candidates = np.r_[np.unique(fallback_scores[np.isfinite(fallback_scores)]), np.inf]
    counts = episode_counts(fallback_scores, row, candidates)
    return float(candidates[np.flatnonzero(counts <= hours * budget)[0]])


def calibrate(s: np.ndarray, row: np.ndarray, hours: float, budget: float, rule: HazardRule) -> tuple[float, float]:
    """(primary, fallback) thresholds of one hazard's score on a background recording of `hours` hours."""
    t = primary_threshold(s, row, hours, budget, rule.primary)
    p = rule.primary(s >= t, row)
    return t, fallback_threshold(rule.fallback.score(s, row, p), row, hours, budget)
