"""Dataset evaluation of a detector being built, in the two kinds of place it is calibrated for.

  quiet (home)        SINS Node1: thresholds from the first 24 h; recall on the SINS test mixtures and the adult crying
                      test clips (loud / mid / 0 dB event-to-background levels); false alarms on the SINS test
                      background
  crowded (hospital)  CochlScene: recall on the held-out mixtures (heads refitted without the hold-out) with the
                      thresholds of each of the 5 calibration-user draws (mean); false alarms on Val hospital-like
                      (final heads, median over the draws). CochlScene Test is never used.

An event counts as detected, class-aware, when an alert episode of its hazard starts in a window that overlaps the
event (up to n - 1 hops after it, the k-of-n confirmation), from the primary rule or from the fallback. Delay = end
of that window minus the event onset. Class-agnostic: an episode of any hazard. Decisions are those of the runtime
detector; with `relabel` its relabelling rules move decisions between hazards before events are counted.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..detector import Site, episode_starts
from .system import Scored, System, stream_hours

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


def summarise(recs: list[dict], keys: list[str]) -> dict:
    lv = lambda r, b: r["level"] in b  # noqa: E731
    out = {"per_hazard_loud_mid_0db": {}, "events_loud_mid_0db": {}}
    for k in keys:
        rs = [r for r in recs if r["hazard"] == k]
        out["per_hazard_loud_mid_0db"][k] = [float(np.mean([not math.isnan(r["aware"]) for r in rs if lv(r, b)]))
                                             if any(lv(r, b) for r in rs) else None for b in LEVELS.values()]
        out["events_loud_mid_0db"][k] = [sum(lv(r, b) for r in rs) for b in LEVELS.values()]
    pools = ((f"pooled{len(keys)}", keys),
             (f"pooled{len(keys) - 1}_without_adult_cry", [k for k in keys if k != "adult_cry"]))
    for name, ks in pools:
        out[name] = {}
        for c in ("aware", "any"):
            out[name][c] = {}
            for ln, b in LEVELS.items():
                rs = [r for r in recs if r["hazard"] in ks and lv(r, b)]
                out[name][c][ln] = {lim: float(np.mean([r[c] <= x for r in rs])) for lim, x in LIMITS.items()}
                got = [r[c] for r in rs if not math.isnan(r[c])]
                out[name][c][ln]["median_delay_s"] = float(np.median(got)) if got else None
                out[name][c][ln]["max_delay_s"] = float(np.max(got)) if got else None
                out[name][c][ln]["events"] = len(rs)
    return out


def mean_dicts(ds: list):
    if isinstance(ds[0], dict):
        return {k: mean_dicts([d[k] for d in ds]) for k in ds[0]}
    if isinstance(ds[0], list):
        return [mean_dicts([d[i] for d in ds]) for i in range(len(ds[0]))]
    if ds[0] is None or isinstance(ds[0], int):
        return ds[0]
    return float(np.mean(ds))


def evaluate(system: System, home: Site, home_groups: list[Events], home_bg: Scored, held_draws: list[Site],
             held_groups: list[Events], val_draws: list[Site], val: Scored, relabel: bool) -> dict:
    """Dataset results of a detector (thresholds and source parameters given per site / draw)."""
    n = len(system.keys)
    res = {}
    fa = system.false_alarms(home_bg, home)
    hours = stream_hours(home_bg.hw)
    res["home_sins_test"] = {**summarise(collect(system, home_groups, home, relabel), system.keys),
                             f"false_alarms_{n}": fa, "hours": hours, f"false_alarms_{n}_per_hour": fa / hours,
                             "thresholds": {k: list(v) for k, v in home.thresholds.items()},
                             "explosion_offsets": home.params.get("explosion", {}).get("offsets")}
    hosp = mean_dicts([summarise(collect(system, held_groups, s, relabel), system.keys) for s in held_draws])
    vf = [system.false_alarms(val, s) for s in val_draws]
    hours = stream_hours(val.hw)
    res["hospital_like"] = {**hosp, "note": "held-out recall: mean over the 5 calibration-user draws",
                            f"cochlscene_val_false_alarms_{n}": float(np.median(vf)), "false_alarm_draws": vf,
                            "val_hours": hours, f"cochlscene_val_false_alarms_{n}_per_hour": float(np.median(vf)) / hours,
                            "thresholds_draws": [{k: list(v) for k, v in s.thresholds.items()} for s in val_draws],
                            "explosion_offsets_draws": [s.params.get("explosion", {}).get("offsets") for s in val_draws]}
    return res
