"""Augmentation specs and their rendering (rsed.hazards.augment): deterministic specs, the operations, and that a row
without a spec renders and hashes as before."""
import json
from dataclasses import replace

import numpy as np
import pytest
import soundfile as sf

from rsed.hazards import augment as A
from rsed.hazards.mixtures import SR, MixRow, render, row_dict

POOLS = A.Pools(("bank/room1", "bank/room2"), ("fsd50k:speech.wav", "fsd50k:music.wav"))


def _rir(seconds=0.4, rt60=0.5, seed=0):
    """A synthetic impulse response (test only): an impulse and an exponentially decaying noise tail."""
    t = np.arange(int(seconds * SR)) / SR
    h = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-6.9 * t / rt60) * 0.3
    h[:20] = 0.0
    h[20] = 1.0
    return h.astype(np.float32)


def test_specs_are_deterministic_and_remix_is_empty():
    a = A.draw("all", np.random.default_rng(7), POOLS, event=True, pitch_ok=True)
    assert a == A.draw("all", np.random.default_rng(7), POOLS, event=True, pitch_ok=True)
    assert A.draw("remix", np.random.default_rng(7), POOLS, event=True, pitch_ok=True) == ""
    assert set(A.parse(A.draw("rir", np.random.default_rng(1), POOLS, event=True, pitch_ok=False))) == {"kind", "rir"}
    # no event: nothing that changes an event; no pitch where it is not allowed
    assert "rir" not in A.parse(A.draw("rir", np.random.default_rng(1), POOLS, event=False, pitch_ok=False))
    assert "pitch" not in A.parse(A.draw("pitch", np.random.default_rng(1), POOLS, event=True, pitch_ok=False))
    with pytest.raises(ValueError):
        A.draw("speed", np.random.default_rng(1), POOLS, event=True, pitch_ok=True)


def test_drr_is_set():
    h = A.set_drr(_rir(), 4.0)
    p = int(np.argmax(np.abs(h)))
    cut = p + int(A.DIRECT_S * SR)
    assert 10 * np.log10(np.sum(h[:cut] ** 2) / np.sum(h[cut:] ** 2)) == pytest.approx(4.0, abs=1e-3)


def test_operations():
    y = np.sin(2 * np.pi * 1000 * np.arange(SR) / SR).astype(np.float32)
    assert len(A.pitch_shift(y, 12.0)) == pytest.approx(SR / 2, abs=2)  # an octave up: half as long
    h, click = _rir(), np.zeros(100, np.float32)
    click[10] = 1.0
    out = A.reverberate(click, h)  # a click in the room: the response from its peak on, at the dry level
    assert len(out) > len(click) and np.allclose(out[10:10 + len(h) - 20], h[20:], atol=1e-6)
    assert np.abs(out[:10]).max() < 1e-6
    m = {"hp": 100.0, "lp": 6000.0, "bw16k": True, "peaks": [[1000.0, 0.0, 1.0], [3000.0, 0.0, 1.0]]}
    hi = np.sin(2 * np.pi * 9000 * np.arange(SR) / SR).astype(np.float32)
    assert np.std(A.microphone(hi, m)[SR // 2:]) < 0.01 * np.std(hi)  # 9 kHz removed by the low-pass
    assert np.std(A.microphone(y, m)[SR // 2:]) == pytest.approx(np.std(y), rel=0.05)  # 1 kHz passes
    assert len(A.overlay_signal(y[:1000], 5000, 0.3, tv=False)) == 5000


class _Events:
    def __init__(self, clips):
        self.clips = clips

    def load(self, source, ref):
        return self.clips[ref]


@pytest.fixture
def scene(tmp_path, monkeypatch):
    rng = np.random.default_rng(0)
    bg = tmp_path / "bg.wav"
    sf.write(bg, (0.01 * rng.standard_normal(10 * SR)).astype(np.float32), SR)
    (tmp_path / "bank").mkdir()
    sf.write(tmp_path / "bank/room1.wav", _rir(), SR)
    monkeypatch.setattr(A, "RIR_ROOT", tmp_path)
    monkeypatch.setattr(A, "_RIRS", {})
    burst = (np.random.default_rng(1).standard_normal(SR // 2) * np.hanning(SR // 2)).astype(np.float32)
    events = _Events({"glass.wav": burst, "speech.wav": (0.1 * rng.standard_normal(3 * SR)).astype(np.float32)})
    row = MixRow("m/1", "tune", "cochl", "", "bg", str(bg), 0.0, "Cafe", "glass_break", "fsd50k", "dev/1", "glass.wav",
                 onset_u=0.5, ebr=10.0)
    return row, events, tmp_path


def test_rows_without_a_spec_keep_their_dict(scene):
    row, _, _ = scene
    assert "aug" not in row_dict(row) and row_dict(replace(row, aug='{"kind":"mic"}'))["aug"]


def test_augmented_rendering(scene):
    row, events, _ = scene
    plain, on, off = render(row, events)
    spec = {"kind": "all", "rir": {"id": "bank/room1", "drr_db": 0.0},
            "overlay": {"ref": "fsd50k:speech.wav", "u": 0.0, "db": 0.0, "tv": True}}
    aug, on2, off2 = render(replace(row, aug=json.dumps(spec)), events)
    assert len(aug) == len(plain) == 10 * SR and not np.array_equal(aug, plain)
    assert on2 == pytest.approx(on) and off < off2 <= off + A.LABEL_TAIL_S + 1e-6  # the label keeps the dry onset
    # a spec with only a remix-like kind renders like the plain row
    same, _, _ = render(replace(row, aug=json.dumps({"kind": "pitch"})), events)
    assert np.allclose(same, plain, atol=1e-6)
    bg_only, on3, _ = render(replace(row, hazard="", aug=json.dumps(spec)), events)
    assert np.isnan(on3) and np.std(bg_only) > 0.01  # the overlay reaches a background-only row
