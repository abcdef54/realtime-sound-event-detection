"""The int8 feature model's outputs per window and their dequantisation.

The feature model (TFLite, int8) has named outputs: the pooled backbone blocks (`block_order`), the `direct` AudioSet
logits (`direct_audioset_classes`) and one-value AudioSet outputs (`extra_outputs`, e.g. crying / whimper / wail /
groan). Dequantised as (q - zero_point) * scale in float32, they form one feature vector per window, in that column
order (blocks..., direct, extra...); every head reads that vector. The int8 outputs are kept as the model groups
them: the blocks and direct logits in one array ("main", `n_main` values), the one-value outputs in another ("extra").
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
    scale: np.ndarray = field(repr=False)  # (D,) float32, one per feature
    zero_point: np.ndarray = field(repr=False)  # (D,) float32
    n_blocks: int = 0  # block values: the direct logits follow them
    input_scale: float = 1.0
    input_zero_point: int = 0

    @classmethod
    def from_metadata(cls, meta: dict) -> "FeatureLayout":
        q = meta["int8"]["outputs"]
        blocks, extra = list(meta["block_order"]), list(meta.get("extra_outputs", []))
        scale, zp = [], []
        for n in blocks + ["direct"] + extra:
            k = int(np.prod(q[n]["shape"]))
            scale += [q[n]["scale"]] * k
            zp += [q[n]["zero_point"]] * k
        inp = meta["int8"]["input"]
        return cls(tuple(blocks), tuple(meta["direct_audioset_classes"]), tuple(extra), tuple(meta["int8"]["output_order"]),
                   np.asarray(scale, np.float32), np.asarray(zp, np.float32),
                   sum(int(np.prod(q[n]["shape"])) for n in blocks), float(inp["scale"]), int(inp["zero_point"]))

    @classmethod
    def load(cls, path: str | Path) -> "FeatureLayout":
        return cls.from_metadata(json.loads(Path(path).read_text(encoding="utf-8")))

    def quantise_input(self, mel: np.ndarray) -> np.ndarray:
        """The model's int8 input of a float32 log-mel image: round(mel / scale) + zero_point, saturated. (Not
        round(mel / scale + zero_point): with a non-integer quotient the two can differ by one step.)"""
        q = np.round(np.asarray(mel, np.float32) / np.float32(self.input_scale)) + self.input_zero_point
        return np.clip(q, -128, 127).astype(np.int8)

    @property
    def main_outputs(self) -> tuple[str, ...]:
        """The outputs of the "main" int8 array: the blocks, then the direct logits."""
        return self.block_order + ("direct",)

    @property
    def width(self) -> int:
        """Values in the feature vector."""
        return len(self.scale)

    @property
    def n_main(self) -> int:
        """Values in the "main" int8 array (the extra outputs follow them in the feature vector)."""
        return self.n_blocks + len(self.direct_classes)

    def direct_column(self, audioset_class: int) -> int:
        """Column of an AudioSet class's direct logit in the feature vector."""
        return self.n_blocks + self.direct_classes.index(audioset_class)

    def dequantise(self, main: np.ndarray, extra: np.ndarray, row: np.ndarray | None = None) -> "Features":
        """The feature vectors of the int8 outputs: main (W, n_main) and extra (W, width - n_main)."""
        q = np.hstack([main, extra]).astype(np.float32)
        if q.shape[1] != self.width:
            raise ValueError(f"{q.shape[1]} int8 values per window, the feature model has {self.width}")
        x = (q - self.zero_point) * self.scale
        return Features(self, x, np.zeros(len(x), np.int64) if row is None else np.asarray(row, np.int64))


@dataclass
class Features:
    """Dequantised features of W windows: x (W, D) feature vectors, row (W,) stream ids (windows in time order)."""
    layout: FeatureLayout
    x: np.ndarray
    row: np.ndarray

    def __len__(self) -> int:
        return len(self.x)

    def direct(self, classes) -> np.ndarray:
        """(W, len(classes)) direct AudioSet logits of the given classes."""
        return self.x[:, [self.layout.direct_column(int(c)) for c in classes]]
