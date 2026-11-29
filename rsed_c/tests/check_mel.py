"""Compare the C mel front end (built with gcc on the laptop) with the Python front end.

    python3 rsed_c/tests/check_mel.py            # needs results/esp32_parity/testset.npz

Builds rsed_c/tests/mel_cli, runs it on every test-set window and compares with the Python mel
stored in the test set: float difference, and the int8 model input after quantising with each
deployed model's input scale (the number of mel values that land on a different int8 step).
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TESTSET = ROOT / "results/esp32_parity/testset.npz"


def quantize(x: np.ndarray, q: dict) -> np.ndarray:
    return np.clip(np.round(x / np.float32(q["scale"])) + q["zero_point"], -128, 127).astype(np.int8)


def main() -> None:
    exe = ROOT / "rsed_c/tests/mel_cli"
    subprocess.run(["gcc", "-O2", "-std=c99", "-Wall", "-Wextra", "-I", str(ROOT / "rsed_c/core"),
                    str(ROOT / "rsed_c/core/rsed_mel.c"), str(ROOT / "rsed_c/tests/mel_cli.c"), "-lm", "-o", str(exe)],
                   check=True)
    with np.load(TESTSET) as z:
        audio, ref = z["audio"], z["mel"]
    n = audio.shape[1]
    with tempfile.TemporaryDirectory() as d:
        pin, pout = Path(d) / "in.int16", Path(d) / "out.f32"
        audio.tofile(pin)
        r = subprocess.run([str(exe), str(pin), str(n), str(pout)], check=True, capture_output=True, text=True)
        mel = np.fromfile(pout, np.float32).reshape(ref.shape)
    print(r.stderr.strip())
    diff = np.abs(mel - ref)
    print(f"{len(ref)} windows: float |C - Python| max {diff.max():.2e}, mean {diff.mean():.2e} "
          f"(mel range {ref.min():.2f} .. {ref.max():.2f})")
    for name in ("tyto", "strix"):
        q = json.loads((ROOT / f"rsed_c/deployed/{name}.json").read_text())["int8"]["input"]
        a, b = quantize(mel, q), quantize(ref, q)
        d = np.abs(a.astype(int) - b.astype(int))
        print(f"{name} int8 input (scale {q['scale']:.5f}): {np.count_nonzero(d)} of {d.size} values differ "
              f"({np.count_nonzero(d) / d.size:.2e}), max {d.max()} step")


if __name__ == "__main__":
    main()
