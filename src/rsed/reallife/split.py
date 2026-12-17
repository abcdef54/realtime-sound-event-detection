"""Each labelled event of a long compilation recording run as its own stream (user request 2026-12-02).

In the normal run a compilation (e.g. many dog-bark videos back to back) is one stream, so the k-of-n history, the
fallback and the windows that straddle a cut carry sound of the previous video into the next one. Here every
labelled event [start, end] is cut from the recording's audio and run alone: the model starts fresh at the event
start and hears nothing outside the label (an event shorter than one window is padded with silence). The same
events are also scored on the full-stream run. Same rules as the evaluation (evaluate.detection_delays).
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import zipfile
from pathlib import Path

import numpy as np

from ..adapters import BuiltinDetector
from ..audio import tile_starts
from ..detector import Detector
from ..detector.spec import sha256
from .evaluate import DELAYS, detection_delays, labelled_events, recorded_sites
from ..recordings import SR, RecordingStore, write_json
from .run import int8_stream

OUT = Path("results/real_life_split")


def split_events(store: RecordingStore, slug: str, det: Detector, model: str) -> dict:
    full = json.loads(store.model_file(slug, model).read_text(encoding="utf-8"))
    sites = tuple(site for site in recorded_sites(full) if site in det.spec.sites)
    events = sorted(labelled_events(store.labels_of(slug), full), key=lambda e: e["start"])
    pcm = store.pcm(slug)
    win, hop = int(det.spec.window_seconds * SR), int(det.spec.hop_seconds * SR)
    cache = OUT / model / slug
    cache.mkdir(parents=True, exist_ok=True)
    with closing(BuiltinDetector(det)) as adapter:
        for n, e in enumerate(events, 1):
            seg = pcm[int(round(e["start"] * SR)):int(round(e["end"] * SR))]
            if len(seg) < win:
                seg = np.concatenate([seg, np.zeros(win - len(seg), np.int16)])
            starts = tile_starts(len(seg), win, hop)
            f_npz = cache / f"e{n:02d}.npz"
            # The file name is only the event's position: validate it against the segment and feature model,
            # so edited labels/audio or a rebuilt bundle cannot silently reuse another event's features.
            key = (f"{sha256(det.bundle / det.spec.feature_model)}:"
                   f"{sha256(det.bundle / det.spec.feature_metadata)}:"
                   f"{hashlib.sha256(np.ascontiguousarray(seg).tobytes()).hexdigest()}:{len(seg)}:{win}:{hop}")
            main = extra = None
            if f_npz.exists():
                try:
                    with np.load(f_npz) as z:
                        if (str(z["cache_key"]) == key
                                and z["main"].shape == (len(starts), det.layout.n_main)
                                and z["extra"].shape == (len(starts), det.layout.width - det.layout.n_main)):
                            main, extra = z["main"], z["extra"]
                except (KeyError, OSError, ValueError, EOFError, zipfile.BadZipFile):
                    pass
            if main is None:
                main, extra = int8_stream(det, seg, starts)
                tmp = f_npz.with_suffix(".tmp.npz")  # atomic: an interrupted run leaves no truncated cache behind
                np.savez(tmp, main=main, extra=extra, cache_key=np.array(key))
                tmp.replace(f_npz)
            doc = adapter.from_features(starts, main, extra).native
            dur = e["end"] - e["start"]
            rows.append({"event": n, "hazard": e["hazard"], "start": e["start"], "end": e["end"],
                         "split": {env: detection_delays(doc, env, e["hazard"], 0.0, dur) for env in sites},
                         "full": {env: detection_delays(full, env, e["hazard"], e["start"], e["end"]) for env in sites}})
    summary = {"slug": slug, "model": model, "events": len(rows), "recall": {}}
    for run in ("split", "full"):
        for env in sites:
            for case in ("aware", "any"):
                for lim in DELAYS:
                    hits = sum(r[run][env][case] is not None and r[run][env][case] <= lim for r in rows)
                    summary["recall"][f"{run}/{env}/{case}@{lim:.0f}s"] = hits
    summary["rows"] = rows
    write_json(cache.with_suffix(".json"), summary)
    return summary
