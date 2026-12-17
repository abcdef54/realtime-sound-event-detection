"""File inference through the detector SDK. Preserve historical feature helpers for research scripts."""
from __future__ import annotations

import platform
from pathlib import Path

import numpy as np

from ..adapters import BuiltinDetector, load_builtin
from ..adapters.builtin import BuiltinPrediction
from ..adapters.features import FeatureCache, _models, feature_key, feature_models, features, int8_stream, save_features
from ..audio import tile_starts
from ..detector import Detector
from ..recordings import SR, RecordingStore, write_json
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
    if model is None:
        model = det if isinstance(det, str) else det.bundle.name
    cache = None
    if pcm is None:
        pcm = store.pcm(slug)
        cache = FeatureCache(store, slug, model, extract)
    elif not extract:
        raise FileNotFoundError("uncached audio requires extraction")
    doc = _predict(det, pcm, slug, cancel, cache, progress)
    write_json(out or store.model_file(slug, model), doc, indent=None)
    return doc


def detect(det: Detector | str, pcm: np.ndarray, *, slug: str = "memory", cancel=None) -> dict:
    """Analyse one in-memory recording without writing any files."""
    return _predict(det, pcm, slug, cancel)
