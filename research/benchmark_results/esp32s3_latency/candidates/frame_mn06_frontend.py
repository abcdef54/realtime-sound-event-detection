"""Native 16 kHz frontend for the PretrainedSED frame_mn06 checkpoint."""

from functools import lru_cache

import torch
from torch.nn import functional as F
import soxr

from rsed.models.frontend import kaldi_mel_banks


MELS, FRAMES = 128, 200


@lru_cache(maxsize=1)
def mel_tables():
    window = torch.hann_window(400, periodic=False)
    mel_banks = F.pad(kaldi_mel_banks(MELS, 512, 16000, 0., 7000.), (0, 1))
    return window, mel_banks


def frame_mel(waveforms):
    return frame_mel_16k(soxr.resample(waveforms.T, 32000, 16000, quality="HQ").T)


def frame_mel_16k(waveforms):
    """PretrainedSED evaluation frontend on 16 kHz audio."""
    x = torch.from_numpy(waveforms)
    x = x[:, 1:] - .97 * x[:, :-1]
    window, mel_banks = mel_tables()
    stft = torch.stft(x, n_fft=512, hop_length=160, win_length=400, center=True,
                      window=window, return_complex=True)
    mel = (mel_banks @ stft.abs().square()).clamp_min(1e-7).log()
    return ((mel + 4.5) / 5).numpy()
