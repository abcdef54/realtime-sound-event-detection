"""Log-mel images for the review apps (PNG written with the standard library only)."""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

import numpy as np

# Sequential single-hue ramp (dataviz reference blue), surface -> dark.
RAMP = np.array([[0xfa, 0xfb, 0xf9], [0xb6, 0xd5, 0xf8], [0x6a, 0xab, 0xf1], [0x25, 0x7d, 0xe0],
                 [0x17, 0x57, 0xac], [0x0e, 0x3d, 0x7e]], float)
MEL_RANGE = (-1.2, 2.0)  # front-end output values mapped to the ends of the ramp


def write_png(path: Path, rgb: np.ndarray) -> None:
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def spectrogram_png(path: Path, mel: np.ndarray) -> None:
    """(n_mels, frames) log-mel -> PNG, low frequencies at the bottom, two pixel rows per mel band."""
    lo, hi = MEL_RANGE
    v = np.clip((mel - lo) / (hi - lo), 0, 1)[::-1]
    pos = v * (len(RAMP) - 1)
    i = np.minimum(pos.astype(int), len(RAMP) - 2)
    f = (pos - i)[..., None]
    rgb = (RAMP[i] * (1 - f) + RAMP[i + 1] * f).round().astype(np.uint8)
    write_png(path, np.repeat(rgb, 2, axis=0))
