"""The document the review app and the evaluation read for one detector run over one recording (model_<model>.json):
the detector's scores and decisions at every site, and its alert episodes."""
from __future__ import annotations

import numpy as np

from ..detector import Decisions, Detector


def episodes(d: Decisions, starts: list[float], window_s: float) -> list[dict]:
    """Alert episodes: from an onset while some hazard fires. t_on = end of the onset window (when the alert is
    raised), span = [start of the first window, end of the last firing window]."""
    out, cur = [], None
    for i, st in enumerate(starts):
        fired = d.fired[i]
        if d.onset[i]:
            cur = {"i0": i, "i1": i, "hazards": set()}
            out.append(cur)
        if cur is not None and fired.any():
            cur["i1"] = i
            cur["hazards"] |= {d.keys[j] for j in np.flatnonzero(fired)}
        if not fired.any():
            cur = None
    return [{"i0": e["i0"], "i1": e["i1"], "t_on": starts[e["i0"]] + window_s,
             "span": [starts[e["i0"]], starts[e["i1"]] + window_s], "hazards": sorted(e["hazards"])} for e in out]


def model_document(det: Detector, starts: list[float], by_site: dict[str, Decisions], source: str) -> dict:
    spec = det.spec
    rnd = lambda m: [[round(float(v), 6) for v in r] for r in m]  # noqa: E731
    return {"model": f"{spec.name} (int8)", "source": source, "hazards": spec.keys,
            "rules": {h.key: [h.rule.k, h.rule.n] for h in spec.hazards},
            "thresholds": {n: {k: list(v) for k, v in s.thresholds.items()} for n, s in spec.sites.items()},
            "label_map": spec.label_map(), "window_seconds": spec.window_seconds, "hop_seconds": spec.hop_seconds,
            "window_starts": starts,
            "scores_by_set": {n: rnd(d.scores) for n, d in by_site.items()},
            "decisions": {n: {"fired": d.fired.astype(int).tolist(), "onset": d.onset.astype(int).tolist()}
                          for n, d in by_site.items()},
            "episodes": {n: episodes(d, starts, spec.window_seconds) for n, d in by_site.items()}}



