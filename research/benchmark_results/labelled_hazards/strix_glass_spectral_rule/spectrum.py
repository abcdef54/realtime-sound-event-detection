"""Within-window glass cues from the standard Strix log-mel spectrogram."""

from __future__ import annotations

import numpy as np

from rsed.config import FrontendConfig

CONFIG = FrontendConfig()
# Use the same frequency range with either full-band audio or a 16 kHz microphone.
MEL_CENTRES = 700 * np.expm1(np.arange(1, CONFIG.n_mels + 1) / (CONFIG.n_mels + 1)
                            * np.log1p(CONFIG.fmax / 700))
MID = (MEL_CENTRES >= 500) & (MEL_CENTRES < 2000)
HIGH = (MEL_CENTRES >= 2000) & (MEL_CENTRES <= 7800)
CUES = ("onset_flux", "onset_band_fraction", "onset_high_to_mid", "tail_flux",
        "tail_bursts", "tail_high_decay", "tail_available")


def signature(mel: np.ndarray) -> np.ndarray | None:
    """Describe a dominant onset and its following tail in a 2 s window.

    The standard frontend has 200 frames spaced 10 ms apart. A window
    whose onset leaves less than 120 ms for confirmation abstains.
    """
    if mel.shape != (CONFIG.n_mels, 200):
        raise ValueError(f"Expected a 2 s Strix spectrogram, received {mel.shape}")
    # Undo the affine scaling so these cues use natural-log power.
    high = 5 * mel[HIGH] - 4.5
    rise = np.maximum(high[:, 3:] - high[:, :-3], 0)
    flux = rise.mean(axis=0)
    peak = int(np.argmax(flux))
    onset = peak + 3
    end = min(onset + 40, mel.shape[1] - 1)
    if end - onset < 12:
        return None
    post = flux[peak + 4:end - 3 + 1]
    # Count separate flux peaks after the initial impact, above a fraction
    # of the onset strength. The three-frame difference spans 30 ms.
    bursts = np.count_nonzero((post[1:-1] > post[:-2]) & (post[1:-1] >= post[2:])
                              & (post[1:-1] > max(0.2 * flux[peak], 0.25)))
    power = np.logaddexp.reduce(high, axis=0) - np.log(high.shape[0])
    mid = 5 * mel[MID, onset] - 4.5
    mid_power = np.logaddexp.reduce(mid) - np.log(len(mid))
    return np.array([
        flux[peak],
        (rise[:, peak] > 1).mean(),
        power[onset] - mid_power,
        post.mean(),
        bursts,
        power[onset:onset + 4].max() - power[end - 5:end + 1].mean(),
        (end - onset) / 40,
    ], dtype=np.float32)
