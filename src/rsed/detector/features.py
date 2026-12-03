"""The int8 feature model's outputs per window and their dequantisation.

The feature model (TFLite, int8) has named outputs. The detector reads two groups of them:
  main   the pooled backbone blocks (`block_order`), then the `direct` AudioSet logits (`direct_audioset_classes`)
  extra  further one-value AudioSet outputs (`extra_outputs`, e.g. crying / whimper / wail / groan)
Both are stored per window as int8, in that column order, and dequantised as (q - zero_point) * scale in float32.
The model's input, the log-mel image, is quantised by `quantise_input` (the board's C code does the same).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class FeatureLayout:
    """Column layout and int8 quantisation of the feature model's outputs (from its metadata JSON)."""
    block_order: tuple[str, ...]
    direct_classes: tuple[int, ...]
    extra_outputs: tuple[str, ...]
    output_order: tuple[str, ...]  # order of the model's output tensors
    main_scale: np.ndarray = field(repr=False)  # (D,) float32
    main_zero_point: np.ndarray = field(repr=False)
    extra_scale: np.ndarray = field(repr=False)  # (E,) float32
    extra_zero_point: np.ndarray = field(repr=False)
    input_scale: float = 1.0
    input_zero_point: int = 0

    @classmethod
    def from_metadata(cls, meta: dict) -> "FeatureLayout":
        q = meta["int8"]["outputs"]

        def quant(names):
            scale, zp = [], []
            for n in names:
                k = int(np.prod(q[n]["shape"]))
                scale += [q[n]["scale"]] * k
                zp += [q[n]["zero_point"]] * k
            return np.asarray(scale, np.float32), np.asarray(zp, np.float32)
        main, extra = list(meta["block_order"]) + ["direct"], list(meta.get("extra_outputs", []))
        ms, mz = quant(main)
        es, ez = quant(extra)
        inp = meta["int8"]["input"]
        return cls(tuple(meta["block_order"]), tuple(meta["direct_audioset_classes"]), tuple(extra),
                   tuple(meta["int8"]["output_order"]), ms, mz, es, ez, float(inp["scale"]), int(inp["zero_point"]))

    @classmethod
    def load(cls, path: str | Path) -> "FeatureLayout":
        return cls.from_metadata(json.loads(Path(path).read_text()))

    def quantise_input(self, mel: np.ndarray) -> np.ndarray:
        """The model's int8 input of a float32 log-mel image: round(mel / scale) + zero_point, saturated. (Not
        round(mel / scale + zero_point): with a non-integer quotient the two can differ by one step.)"""
        q = np.round(np.asarray(mel, np.float32) / np.float32(self.input_scale)) + self.input_zero_point
        return np.clip(q, -128, 127).astype(np.int8)

    @property
    def main_outputs(self) -> tuple[str, ...]:
        return self.block_order + ("direct",)

    def direct_column(self, audioset_class: int) -> int:
        """Column of an AudioSet class in the main features (the direct logits are the last columns)."""
        return len(self.main_scale) - len(self.direct_classes) + self.direct_classes.index(audioset_class)

    def dequantise_extra(self, extra: np.ndarray) -> np.ndarray:
        return (extra.astype(np.float32) - self.extra_zero_point) * self.extra_scale

    def dequantise(self, main: np.ndarray, extra: np.ndarray | None = None, row: np.ndarray | None = None) -> "Features":
        x = (main.astype(np.float32) - self.main_zero_point) * self.main_scale
        e = np.zeros((len(x), 0), np.float32) if extra is None else self.dequantise_extra(extra)
        return Features(self, x, e, np.zeros(len(x), np.int64) if row is None else np.asarray(row, np.int64))


@dataclass
class Features:
    """Dequantised features of W windows: main (W, D), extra (W, E), row (W,) stream ids (windows in time order)."""
    layout: FeatureLayout
    main: np.ndarray
    extra: np.ndarray
    row: np.ndarray

    def __len__(self) -> int:
        return len(self.main)

    def direct(self, classes) -> np.ndarray:
        """(W, len(classes)) direct AudioSet logits of the given classes."""
        return self.main[:, [self.layout.direct_column(int(c)) for c in classes]]
