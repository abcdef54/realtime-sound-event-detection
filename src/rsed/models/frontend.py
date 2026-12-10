"""Log-mel front-end matching EfficientAT's `AugmentMelSTFT` in eval mode.

Original: EfficientAT_HEAR/hear_mn/models/preprocess.py (identical in EfficientAT/models/preprocess.py).
Pipeline: pre-emphasis (y[n] = x[n+1] - 0.97 x[n]) -> STFT (n_fft=1024, win=800 Hann (symmetric),
hop=320, center=True, reflect pad) -> power -> Kaldi-style mel banks (fmin=0, fmax=15000, 128 bins)
-> log(x + 1e-5) -> (x + 4.5) / 5.

Deviations, all numerically equivalent in eval mode:
  * Kaldi mel banks are computed by a local copy of `torchaudio.compliance.kaldi.get_mel_banks`
    (vtln_warp_factor=1.0, so the VTLN branch is a no-op). The matrix is a constant buffer computed
    once instead of on every forward call; this removes the torchaudio runtime dependency and makes
    the front-end trivially exportable (constant matrix) for TFLite Micro. Equality against
    torchaudio is checked in tests/test_frontend_audio.py.
  * `torch.stft(return_complex=False)` + sum of squares is replaced by the complex STFT's
    real^2 + imag^2 (same values; return_complex=False is deprecated).
  * Train-time augmentation (random fmin/fmax jitter, SpecAugment masking) is omitted: this
    pipeline only runs the frozen pretrained model.
  * The front-end always runs in float32 (autocast disabled). In the original HEAR wrapper the
    pre-emphasis conv runs under CUDA autocast (fp16); computing it in fp32 makes CPU and CUDA
    features consistent.
"""
from __future__ import annotations

import math

import torch
from torch import Tensor, nn

from ..config import FrontendConfig


def _mel_scale_scalar(freq: float) -> float:
    return 1127.0 * math.log(1.0 + freq / 700.0)


def _mel_scale(freq: Tensor) -> Tensor:
    return 1127.0 * (1.0 + freq / 700.0).log()


def kaldi_mel_banks(num_bins: int, window_length_padded: int, sample_freq: float,
                    low_freq: float, high_freq: float) -> Tensor:
    """Copy of torchaudio.compliance.kaldi.get_mel_banks for vtln_warp_factor == 1.0.

    Returns (num_bins, window_length_padded // 2) in float32.
    """
    assert num_bins > 3, "Must have at least 3 mel bins"
    assert window_length_padded % 2 == 0
    num_fft_bins = window_length_padded / 2
    nyquist = 0.5 * sample_freq
    if high_freq <= 0.0:
        high_freq += nyquist
    assert 0.0 <= low_freq < nyquist and 0.0 < high_freq <= nyquist and low_freq < high_freq
    fft_bin_width = sample_freq / window_length_padded
    mel_low = _mel_scale_scalar(low_freq)
    mel_high = _mel_scale_scalar(high_freq)
    mel_delta = (mel_high - mel_low) / (num_bins + 1)

    b = torch.arange(num_bins).unsqueeze(1)
    left_mel = mel_low + b * mel_delta
    center_mel = mel_low + (b + 1.0) * mel_delta
    right_mel = mel_low + (b + 2.0) * mel_delta
    mel = _mel_scale(fft_bin_width * torch.arange(num_fft_bins)).unsqueeze(0)
    up_slope = (mel - left_mel) / (center_mel - left_mel)
    down_slope = (right_mel - mel) / (right_mel - center_mel)
    return torch.max(torch.zeros(1), torch.min(up_slope, down_slope))


class LogMelFrontend(nn.Module):
    def __init__(self, cfg: FrontendConfig = FrontendConfig()):
        super().__init__()
        self.cfg = cfg
        self.sample_rate = cfg.sample_rate
        self.hop_size = cfg.hop_size
        self.register_buffer("window", torch.hann_window(cfg.win_length, periodic=False), persistent=False)
        self.register_buffer("preemphasis_coefficient",
                             torch.tensor([[[-cfg.preemphasis, 1.0]]]), persistent=False)
        banks = kaldi_mel_banks(cfg.n_mels, cfg.n_fft, cfg.sample_rate, cfg.fmin, cfg.fmax)
        # the original pads one zero column for the Nyquist bin -> (n_mels, n_fft // 2 + 1)
        banks = nn.functional.pad(banks, (0, 1), mode="constant", value=0.0)
        self.register_buffer("mel_basis", banks, persistent=False)

    def forward(self, waveform: Tensor) -> Tensor:
        """(B, n_samples) float waveform in [-1, 1] at 32 kHz -> (B, n_mels, n_frames)."""
        with torch.autocast(device_type=waveform.device.type, enabled=False):
            x = waveform.float()
            x = nn.functional.conv1d(x.unsqueeze(1), self.preemphasis_coefficient).squeeze(1)
            spec = torch.stft(x, self.cfg.n_fft, hop_length=self.cfg.hop_size,
                              win_length=self.cfg.win_length, window=self.window, center=True,
                              normalized=False, return_complex=True)
            power = spec.real ** 2 + spec.imag ** 2
            melspec = torch.matmul(self.mel_basis, power)
            melspec = (melspec + 0.00001).log()
            return (melspec + 4.5) / 5.0

    def num_frames(self, n_samples: int) -> int:
        # pre-emphasis removes one sample; center=True stft -> 1 + len // hop
        return 1 + (n_samples - 1) // self.cfg.hop_size
