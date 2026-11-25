"""Minimal LiteRT (TFLite) runner for the exported int8 backbones - no TensorFlow dependency.

Uses the `ai-edge-litert` interpreter (pip install ai-edge-litert). Input: float log-mel window
(n_mels, n_frames); it is quantized exactly like the device would (round(x / scale) + zero_point,
saturated to the integer range). Outputs are dequantized and returned by signature name.
Saturation counters (input clipped, outputs at the integer limits) are accumulated for diagnostics.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np


class LiteRTRunner:
    def __init__(self, model_path: str | Path, num_threads: int = 4):
        from ai_edge_litert.interpreter import Interpreter
        self.path = Path(model_path)
        self.interp = Interpreter(model_path=str(model_path), num_threads=num_threads)
        self.runner = self.interp.get_signature_runner()
        (self.inp_name, self.inp), = self.runner.get_input_details().items()
        self.outs = self.runner.get_output_details()
        self.input_shape = tuple(int(v) for v in self.inp["shape"])  # (1, n_mels, n_frames, 1)
        self.stats = {"windows": 0, "input_values": 0, "input_clipped": 0, "output_values": 0, "output_saturated": 0}

    @property
    def n_frames(self) -> int:
        return self.input_shape[2]

    def quantize_input(self, mel: np.ndarray) -> np.ndarray:
        x = mel[None, ..., None].astype(np.float32)
        dt = self.inp["dtype"]
        if dt in (np.int8, np.int16):
            s, z = self.inp["quantization"]
            info = np.iinfo(dt)
            q = np.round(x / s + z)
            self.stats["input_clipped"] += int(((q < info.min) | (q > info.max)).sum())
            self.stats["input_values"] += q.size
            x = np.clip(q, info.min, info.max).astype(dt)
        return x

    def __call__(self, mel: np.ndarray) -> dict[str, np.ndarray]:
        if mel.shape != self.input_shape[1:3]:
            raise ValueError(f"mel window {mel.shape} does not match model input {self.input_shape}")
        raw = self.runner(**{self.inp_name: self.quantize_input(mel)})
        self.stats["windows"] += 1
        res = {}
        for name, y in raw.items():
            d = self.outs[name]
            if d["dtype"] in (np.int8, np.int16):
                info = np.iinfo(d["dtype"])
                self.stats["output_saturated"] += int(((y == info.min) | (y == info.max)).sum())
                self.stats["output_values"] += y.size
                s, z = d["quantization"]
                y = (y.astype(np.float32) - z) * s
            res[name] = y.reshape(-1).astype(np.float32)
        return res

    def saturation(self) -> dict:
        st = self.stats
        return {"windows": st["windows"],
                "input_clipped_frac": st["input_clipped"] / max(1, st["input_values"]),
                "output_saturated_frac": st["output_saturated"] / max(1, st["output_values"])}
