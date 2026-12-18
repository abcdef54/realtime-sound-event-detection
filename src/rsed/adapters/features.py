"""Feature extraction and cache management for the built-in int8 adapter."""
from __future__ import annotations

import hashlib
import importlib.util
import math
import time
import zipfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..audio import tile_starts
from ..detector import Detector
from ..detector.spec import sha256
from ..recordings import SR, RecordingStore


SPOT_CHECK_SHARE = 0.01  # of every stream's windows (at least one) are run again under TFLite Micro


@lru_cache(maxsize=2)
def _models(tflite: Path, metadata: Path):
    """(fast feature model, TFLite Micro) of a bundle, built once per process."""
    from ..detector.features import FeatureLayout
    from ..runtime.tflm import FEATURE_MODELS
    layout = FeatureLayout.load(metadata)
    fast = FEATURE_MODELS["ref"](tflite, layout)
    micro = FEATURE_MODELS["tflm"](tflite, layout) if importlib.util.find_spec("tflite_micro") else None
    return fast, micro


def feature_models(det: Detector):
    """Load the cached interpreters before capture so startup cannot stall the microphone."""
    return _models(det.bundle / det.spec.feature_model, det.bundle / det.spec.feature_metadata)


def int8_stream(det: Detector, audio: np.ndarray, starts: list[int], progress=None) -> tuple[np.ndarray, np.ndarray]:
    """(main, extra) int8 outputs of the windows of int16 audio that begin at `starts`, from LiteRT's reference kernels
    or, with RSED_INT8_DELEGATE set, the host delegate. When TFLite Micro is installed, verify a sample of
    windows against it and fail on any difference."""
    if not starts:
        return (np.empty((0, det.layout.n_main), np.int8),
                np.empty((0, det.layout.width - det.layout.n_main), np.int8))
    fast, micro = feature_models(det)
    win = int(det.spec.window_seconds * SR)
    main, extra = fast.stream(audio, starts, win, progress)
    if micro is None:
        return main, extra
    n = math.ceil(SPOT_CHECK_SHARE * len(starts))
    pick = np.sort(np.random.default_rng(len(starts)).choice(len(starts), n, replace=False))
    m, e = micro.stream(audio, [starts[i] for i in pick], win)
    if not (np.array_equal(m, main[pick]) and np.array_equal(e, extra[pick])):
        raise RuntimeError(f"{det.spec.name}: the int8 features differ from TFLite Micro on the spot check")
    return main, extra


def feature_key(det: Detector, audio: np.ndarray) -> tuple[str, str]:
    """Identify a recording's feature cache for both file and live inference."""
    sha = sha256(det.bundle / det.spec.feature_model)
    win, hop = int(det.spec.window_seconds * SR), int(det.spec.hop_seconds * SR)
    key = hashlib.sha256(np.ascontiguousarray(audio)).hexdigest()
    return sha, f"c-mel-v1:{sha}:{sha256(det.bundle / det.spec.feature_metadata)}:{key}:{len(audio)}:{win}:{hop}"


def features(store: RecordingStore, slug: str, det: Detector, model: str, extract: bool = True,
             pcm: np.ndarray | None = None, *, progress=None) -> tuple[np.ndarray, np.ndarray]:
    """(main, extra) int8 outputs of the detector's feature model per window, cached in features_c_<model>.npz
    (recomputed when the audio, window/hop or feature model changed). `pcm` replaces the recording's audio
    (no cache)."""
    audio = store.pcm(slug) if pcm is None else pcm
    win, hop = int(det.spec.window_seconds * SR), int(det.spec.hop_seconds * SR)
    starts = tile_starts(len(audio), win, hop)
    if pcm is not None:
        if not extract:
            raise FileNotFoundError("uncached audio requires extraction")
        return int8_stream(det, audio, starts, progress)
    return FeatureCache(store, slug, model, extract).read(det, audio, starts, progress)


@dataclass
class FeatureCache:
    store: RecordingStore
    slug: str
    model: str
    extract: bool = True
    hit: bool = False

    @property
    def path(self):
        return self.store.features_file(self.slug, self.model)

    def read(self, det: Detector, audio: np.ndarray, starts: list[int], progress=None):
        path = self.path
        if not self.extract and not path.exists():
            path = self.store.cache(self.slug) / f"features_{self.model}.npz"
        win = int(det.spec.window_seconds * SR)
        sha, key = feature_key(det, audio)
        if path.exists():
            fits = False
            try:
                with np.load(path) as z:
                    main, extra = z["main"], z["extra"]
                    old_key = str(z["cache_key"]) if "cache_key" in z.files else None
                    # Offline replay may read old Torch features. Never relabel them as native.
                    legacy = old_key == key.removeprefix("c-mel-v1:") or (old_key is None and len(audio) >= win)
                    fits = (str(z["feature_model_sha256"]) == sha and (old_key == key or (not self.extract and legacy))
                            and main.shape == (len(starts), det.layout.n_main)
                            and extra.shape == (len(starts), det.layout.width - det.layout.n_main))
            except (KeyError, OSError, ValueError, EOFError, zipfile.BadZipFile):
                pass  # a corrupt cache is recomputed below
            if fits:
                self.hit = True
                if progress is not None:
                    progress(len(starts), len(starts))
                return main, extra
        if not self.extract:
            raise FileNotFoundError(f"{path}: no features of this audio and feature model (run without --no-extract)")
        t0 = time.time()

        def print_progress(n, total):
            if n % 320 == 0 or n == total:
                el = time.time() - t0
                print(f"  {n}/{total} windows, {el:.0f} s (about {el / n * total / 60:.1f} min in all)", flush=True)
        main, extra = int8_stream(det, audio, starts, progress if progress is not None else print_progress)
        save_features(path, main, extra, sha, key)
        return main, extra


def save_features(path: Path, main: np.ndarray, extra: np.ndarray, sha: str, key: str) -> None:
    """Atomic write: an interrupted run leaves no truncated cache behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez(tmp, main=main, extra=extra, feature_model_sha256=np.array(sha), cache_key=np.array(key))
    tmp.replace(path)
