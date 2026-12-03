"""A frozen detector over a prepared recording: int8 features (TFLite Micro, cached), then the detector's scores,
decisions and alert episodes at every site's thresholds, written for the review app and the evaluation.

The whole recording is one stream: the k-of-n rules and the fallback history carry across the display parts.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from ..audio import tile_starts
from ..detector import Decisions, Detector
from ..detector.spec import sha256
from .store import SR, RecordingStore, write_json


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


def features(store: RecordingStore, slug: str, det: Detector, model: str, extract: bool = True,
             pcm: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(main, extra) int8 outputs of the detector's feature model per window, cached in features_<model>.npz
    (recomputed when the feature model changed). `pcm` replaces the recording's audio (no cache)."""
    path = store.features_file(slug, model)
    tflite = det.bundle / det.spec.feature_model
    sha = sha256(tflite)
    if pcm is None and path.exists():
        with np.load(path) as z:
            if str(z["feature_model_sha256"]) == sha:
                return z["main"], z["extra"]
    if not extract:
        raise FileNotFoundError(f"{path}: no features of this feature model (run without --no-extract)")
    from ..runtime.tflm import TFLMFeatureModel
    audio = store.pcm(slug) if pcm is None else pcm
    win, hop = int(det.spec.window_seconds * SR), int(det.spec.hop_seconds * SR)
    starts = tile_starts(len(audio), win, hop)
    t0 = time.time()

    def progress(n, total):
        if n % 320 == 0 or n == total:
            el = time.time() - t0
            print(f"  {n}/{total} windows, {el:.0f} s (about {el / n * total / 60:.1f} min in all)", flush=True)
    main, extra = TFLMFeatureModel(tflite, det.layout).stream(audio, starts, win, progress)
    if pcm is None:
        np.savez(path, main=main, extra=extra, feature_model_sha256=np.array(sha))
    return main, extra


def run(store: RecordingStore, slug: str, det: Detector, model: str, extract: bool = True,
        out: Path | None = None, pcm: np.ndarray | None = None) -> dict:
    """Runs the detector at every site and writes model_<model>.json (or `out`); returns the document."""
    main, extra = features(store, slug, det, model, extract, pcm)
    f = det.features(main, extra)
    n = len(store.pcm(slug)) if pcm is None else len(pcm)
    win, hop = int(det.spec.window_seconds * SR), int(det.spec.hop_seconds * SR)
    starts = [s / SR for s in tile_starts(n, win, hop)]
    assert len(starts) == len(f), (slug, len(starts), len(f))
    by_site = {name: det.run(f, name) for name in det.spec.sites}
    doc = model_document(det, starts, by_site, "pc")
    write_json(out or store.model_file(slug, model), doc, indent=None)
    return doc
