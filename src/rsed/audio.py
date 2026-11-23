"""Audio I/O matching the original EfficientAT loading: `librosa.load(path, sr=32000, mono=True)`.

librosa.load = soundfile decode -> float32 -> channel mean (mono) -> soxr resample with
quality 'soxr_hq'. The same steps are done here with soundfile + soxr directly (no numba/librosa
dependency); tests/test_audio.py checks equality against librosa when it is installed.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

AUDIO_EXTENSIONS = {".wav", ".flac", ".ogg", ".mp3", ".aiff", ".aif", ".opus"}


def load_audio(path: str | Path, sample_rate: int = 32000) -> np.ndarray:
    """Load any soundfile-readable file as mono float32 at `sample_rate`."""
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)  # (n_samples, n_channels)
    y = data.mean(axis=1) if data.shape[1] > 1 else data[:, 0]
    if sr != sample_rate:
        y = soxr.resample(y, sr, sample_rate, quality="HQ")
    return np.ascontiguousarray(y, dtype=np.float32)


def pad_or_truncate(x: np.ndarray, length: int) -> np.ndarray:
    """Zero-pad at the end or cut to `length` (same as EfficientAT datasets/esc50.py)."""
    if len(x) >= length:
        return x[:length]
    return np.concatenate([x, np.zeros(length - len(x), dtype=x.dtype)])


def find_audio_files(root: str | Path) -> list[Path]:
    root = Path(root)
    if root.is_file():
        return [root]
    return sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS)
