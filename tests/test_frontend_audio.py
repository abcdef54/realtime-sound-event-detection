import numpy as np
import pytest
import soundfile as sf
import torch

from rsed.audio import load_audio, pad_or_truncate
from rsed.config import FrontendConfig
from rsed.models.frontend import LogMelFrontend, kaldi_mel_banks


def test_mel_banks_match_torchaudio_kaldi():
    kaldi = pytest.importorskip("torchaudio.compliance.kaldi")
    cfg = FrontendConfig()
    ref, _ = kaldi.get_mel_banks(cfg.n_mels, cfg.n_fft, cfg.sample_rate, cfg.fmin, cfg.fmax,
                                 vtln_low=100.0, vtln_high=-500.0, vtln_warp_factor=1.0)
    ours = kaldi_mel_banks(cfg.n_mels, cfg.n_fft, cfg.sample_rate, cfg.fmin, cfg.fmax)
    assert torch.equal(ref, ours)


def test_frontend_shape_and_frames():
    fe = LogMelFrontend()
    x = torch.randn(2, 32000 * 5) * 0.1
    m = fe(x)
    assert m.shape == (2, 128, fe.num_frames(x.shape[1])) == (2, 128, 500)
    assert m.dtype == torch.float32 and torch.isfinite(m).all()


def test_load_audio_matches_librosa(tmp_path):
    librosa = pytest.importorskip("librosa")
    rng = np.random.default_rng(0)
    stereo = (rng.standard_normal((44100 * 2, 2)) * 0.1).astype(np.float32)
    p = tmp_path / "x.wav"
    sf.write(p, stereo, 44100, subtype="FLOAT")
    ref, _ = librosa.load(p, sr=32000, mono=True)
    ours = load_audio(p, 32000)
    assert ours.dtype == np.float32 and ours.shape == ref.shape
    np.testing.assert_allclose(ours, ref, atol=1e-6)


def test_pad_or_truncate():
    x = np.ones(10, np.float32)
    assert pad_or_truncate(x, 4).shape == (4,)
    y = pad_or_truncate(x, 15)
    assert y.shape == (15,) and y[10:].sum() == 0
