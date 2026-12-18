"""File inference through the detector SDK. Preserve historical feature helpers for research scripts."""
from __future__ import annotations

import platform
from contextlib import closing
from pathlib import Path

import numpy as np

from ..adapters import BuiltinDetector, load_builtin
from ..adapters.builtin import BuiltinPrediction
from ..adapters.features import FeatureCache, _models, feature_key, feature_models, features, int8_stream, save_features
from ..audio import tile_starts
from ..adapters.external import load_external, output_path
from ..detector import Detector, bundle_names
from ..recordings import SR, RecordingStore, write_json
from ..recordings.performance import Profile
from ..recordings.results import result_document, version_native
from ..sdk import Audio, Cancellation, Detector as DetectorAPI, predict_once


def predict_document(adapter: DetectorAPI, audio: Audio, slug: str, *, runtime: str, hardware: str,
                     cancel: Cancellation | None = None) -> dict:
    """Own an SDK detector for one recording. Keep extra trace data when supplied."""
    info = adapter.info
    prediction = predict_once(adapter, audio, cancel=cancel)
    if isinstance(prediction, BuiltinPrediction):
        return version_native(prediction.native, info, slug, audio.duration_s, events=prediction.events,
                              runtime=runtime, hardware=hardware)
    return result_document(info, prediction, slug, audio.duration_s, runtime=runtime, hardware=hardware)


def _predict(det: Detector | str, pcm: np.ndarray, slug: str, cancel: Cancellation | None,
             cache: FeatureCache | None = None, progress=None) -> dict:
    if not len(pcm):
        raise ValueError("empty audio file")
    audio = Audio(pcm, SR)
    adapter = (load_builtin(det, cache=cache, progress=progress) if isinstance(det, str)
               else BuiltinDetector(det, cache=cache, progress=progress))
    return predict_document(adapter, audio, slug, runtime="RSED int8", hardware=platform.machine() or "PC", cancel=cancel)


def run(store: RecordingStore, slug: str, det: Detector | str, model: str | None = None, extract: bool = True,
        out: Path | None = None, pcm: np.ndarray | None = None, *, progress=None, cancel=None) -> dict:
    """Run a prepared recording. In-memory overrides bypass the recording's feature cache."""
    if isinstance(det, str) and det not in bundle_names():
        if not extract:
            raise ValueError("External models require audio inference. Omit --no-extract.")
        with closing(load_external(det)) as adapter:
            return run_external(store, slug, adapter, pcm=pcm, out=out, progress=progress, cancel=cancel)
    if model is None:
        model = det if isinstance(det, str) else det.bundle.name
    cache = None
    if pcm is None:
        pcm = store.pcm(slug)
        cache = FeatureCache(store, slug, model, extract)
    elif not extract:
        raise FileNotFoundError("uncached audio requires extraction")
    with Profile() as profile:
        doc = _predict(det, pcm, slug, cancel, cache, progress)
    profile.attach(doc, len(pcm) / SR, cached=bool(cache and cache.hit))
    write_json(out or store.model_file(slug, model), doc, indent=None)
    return doc


def run_external(store, slug, adapter, *, pcm=None, out=None, progress=None, cancel=None):
    samples = store.pcm(slug) if pcm is None else pcm
    with Profile() as profile:
        doc = adapter.recording(samples, slug, progress=progress, cancel=cancel)
    profile.attach(doc, len(samples) / SR)
    path = out or output_path(store, slug, adapter.doc)
    if path.parent.is_symlink():
        raise ValueError("Invalid results directory")
    write_json(path, doc, indent=None)
    return doc


def detect(det: Detector | str, pcm: np.ndarray, *, slug: str = "memory", cancel=None) -> dict:
    """Analyse one in-memory recording without writing any files."""
    with Profile() as profile:
        if isinstance(det, str) and det not in bundle_names():
            with closing(load_external(det)) as adapter:
                doc = adapter.recording(pcm, slug, cancel=cancel)
        else:
            doc = _predict(det, pcm, slug, cancel)
    return profile.attach(doc, len(pcm) / SR)
