"""Choosing the threshold of a relabelling rule on held-out mixtures (see recipe.RelabelProtocol)."""
from __future__ import annotations

import numpy as np

from ..detector import Relabel, Site
from .recipe import RelabelProtocol
from .system import Scored, System


def label_kept(system: System, scored: Scored, site: Site, p: RelabelProtocol, theta: float) -> tuple[np.ndarray, np.ndarray]:
    """Per row: (`rename` fired on the row's event, and in a window where `to` scores below theta: the label stays)."""
    hw = scored.hw
    win = float(hw.meta["window_seconds"])
    inev = (hw.start_s < hw.offset[hw.row] + p.lag_s) & (hw.start_s + win > hw.onset[hw.row])
    s_rename, s_to = system.probs(scored, site, p.rename), system.probs(scored, site, p.to)
    f = system.rule(p.rename).decide(s_rename, hw.row, *site.thresholds[p.rename])[1] & inev
    det, keep = np.zeros(len(hw.rows), bool), np.zeros(len(hw.rows), bool)
    np.logical_or.at(det, hw.row, f)
    np.logical_or.at(keep, hw.row, f & (s_to < theta))
    return det, keep


def choose(system: System, p: RelabelProtocol, own: Scored, other: Scored, sites: dict[str, list[Site]]) -> dict:
    """own: held-out mixtures of `rename` events; other: of `to` events; sites: per site the held-out calibrations
    (thresholds of the held-out heads). Returns the chosen theta (None: the rule is not applied) and the table."""
    by = {}
    for theta in p.thetas:
        r = {}
        for env, cals in sites.items():
            lost, gain = [], []
            for site in cals:
                d, k = label_kept(system, own, site, p, theta)
                lost.append(float((d & ~k).sum() / max(d.sum(), 1)))
                d2, k2 = label_kept(system, other, site, p, theta)
                gain.append(float((d2 & ~k2).sum() / max(d2.sum(), 1)))
            r[f"{env}_{p.rename}_relabelled"] = float(np.median(lost))
            r[f"{env}_{p.to}_labels_taken_back"] = float(np.median(gain))
        by[str(theta)] = r
    ok = [t for t in p.thetas if all(by[str(t)][f"{env}_{p.rename}_relabelled"] <= p.max_lost for env in sites)]
    mean = lambda t, what: float(np.mean([by[str(t)][f"{env}_{what}"] for env in sites]))  # noqa: E731
    if not ok:
        theta = None
    elif p.choice == "smallest":
        theta = min(ok)
    elif p.choice == "most_gain":
        theta = min(ok, key=lambda t: (-mean(t, f"{p.to}_labels_taken_back"), mean(t, f"{p.rename}_relabelled"), t))
    else:
        raise ValueError(f"unknown relabelling choice {p.choice!r}")
    return {"theta": theta, "by_theta": by, "choice": p.choice, "max_lost": p.max_lost}


def rules(chosen: dict[str, dict], protocols: tuple[RelabelProtocol, ...]) -> tuple[Relabel, ...]:
    """The relabelling rules with a chosen theta (a rule with no passing theta is not applied)."""
    return tuple(Relabel(p.rename, p.to, chosen[f"{p.rename}_to_{p.to}"]["theta"]) for p in protocols
                 if chosen[f"{p.rename}_to_{p.to}"]["theta"] is not None)
