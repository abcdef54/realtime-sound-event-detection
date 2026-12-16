"""Portable ESP32 log-mel frontend for file and live inference."""
import numpy as np

from . import _mel


def log_mel(pcm: np.ndarray) -> np.ndarray:
    """Return 128 x frames log-mel values for mono int16 audio at 32 kHz."""
    if pcm.ndim != 1 or pcm.dtype != np.int16 or not pcm.size:
        raise ValueError("expected non-empty mono int16 PCM")
    frames = 1 + (len(pcm) - 1) // 320
    if len(pcm) < 514:  # allow reflection around a full half-FFT for very short previews
        pcm = np.pad(pcm, (0, 514 - len(pcm)))
    data = _mel.compute(np.require(pcm, requirements=["C", "A"]))
    return np.frombuffer(data, dtype=np.float32).reshape(128, -1)[:, :frames]
