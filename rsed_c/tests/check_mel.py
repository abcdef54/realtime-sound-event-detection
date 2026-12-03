"""Compare the C mel front end (built with gcc on the laptop) with the Python front end.

    PYTHONPATH=src .venv/bin/python rsed_c/tests/check_mel.py

Builds rsed_c/tests/mel_cli and runs it on test windows of int16 audio: windows of the prepared real-life recordings
(results/real_life, when present) and synthetic ones (tones, noise bursts, silence, full-scale clipping). Reports the
float difference to the Python mel and, for each shipped detector bundle, the number of mel values that land on
another int8 step after quantising with the bundle's feature-model input scale.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import torch

from rsed.audio import tile_starts
from rsed.detector import Detector, bundle_names, bundle_path
from rsed.models.frontend import LogMelFrontend

ROOT = Path(__file__).resolve().parents[2]
SR, WIN = 32000, 64000


def test_audio(n_real: int = 300, n_synthetic: int = 60, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = []
    pcms = sorted((ROOT / "results/real_life").glob("*/pcm.npy"))
    for p in rng.permutation(pcms)[:30] if pcms else []:
        pcm = np.load(p)
        starts = tile_starts(len(pcm), WIN, WIN // 2)
        out += [pcm[s:s + WIN] for s in rng.choice(starts, min(len(starts), n_real // 30), replace=False)]
    t = np.arange(WIN) / SR
    for i in range(n_synthetic):
        kind = i % 4
        if kind == 0:  # tone
            y = 0.5 * np.sin(2 * np.pi * rng.uniform(50, 15000) * t)
        elif kind == 1:  # noise burst
            y = np.where((t > rng.uniform(0, 1)) & (t < rng.uniform(1, 2)), rng.normal(0, 0.3, WIN), 0.0)
        elif kind == 2:  # near silence
            y = rng.normal(0, 1e-4, WIN)
        else:  # clipped full scale
            y = np.clip(rng.normal(0, 2.0, WIN), -1, 1)
        out.append(np.clip(np.round(y * 32768), -32768, 32767).astype(np.int16))
    return np.stack([np.pad(a, (0, WIN - len(a))) for a in out]).astype(np.int16)


def quantize(x: np.ndarray, scale: float, zero_point: int) -> np.ndarray:
    return np.clip(np.round(x / np.float32(scale)) + zero_point, -128, 127).astype(np.int8)


def main() -> None:
    exe = ROOT / "rsed_c/tests/mel_cli"
    subprocess.run(["gcc", "-O2", "-std=c99", "-Wall", "-Wextra", "-I", str(ROOT / "rsed_c/core"),
                    str(ROOT / "rsed_c/core/rsed_mel.c"), str(ROOT / "rsed_c/tests/mel_cli.c"), "-lm", "-o", str(exe)],
                   check=True)
    audio = test_audio()
    fe = LogMelFrontend().eval()
    with torch.inference_mode():
        ref = np.concatenate([fe(torch.from_numpy(audio[i:i + 64].astype(np.float32) / 32768.0)).numpy()
                              for i in range(0, len(audio), 64)])
    with tempfile.TemporaryDirectory() as d:
        pin, pout = Path(d) / "in.int16", Path(d) / "out.f32"
        audio.tofile(pin)
        r = subprocess.run([str(exe), str(pin), str(WIN), str(pout)], check=True, capture_output=True, text=True)
        mel = np.fromfile(pout, np.float32).reshape(ref.shape)
    print(r.stderr.strip())
    diff = np.abs(mel - ref)
    print(f"{len(ref)} windows: float |C - Python| max {diff.max():.2e}, mean {diff.mean():.2e} "
          f"(mel range {ref.min():.2f} .. {ref.max():.2f})")
    for name in bundle_names():
        layout = Detector.load(bundle_path(name)).layout
        a, b = (quantize(x, layout.input_scale, layout.input_zero_point) for x in (mel, ref))
        n = int(np.count_nonzero(a != b))
        print(f"{name} int8 input (scale {layout.input_scale:.5f}): {n} of {a.size} values differ ({n / a.size:.2e}), "
              f"max {int(np.abs(a.astype(int) - b.astype(int)).max())} step")


if __name__ == "__main__":
    main()
