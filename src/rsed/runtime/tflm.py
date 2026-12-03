"""The int8 feature model under TensorFlow Lite Micro, the interpreter the ESP32 firmware runs.

Needs the `tflite-micro` Python package (the export environment, Python 3.12: see the README). One window of int16
audio -> the PC log-mel front end -> int8 input (round(mel / scale) + zero_point, saturated) -> the model's int8
outputs, split into the detector's main features (blocks + direct logits) and extra outputs.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..detector.features import FeatureLayout

ARENA_BYTES = 4 << 20


class TFLMFeatureModel:
    def __init__(self, tflite: str | Path, layout: FeatureLayout, arena_bytes: int = ARENA_BYTES):
        import torch
        from tflite_micro import runtime

        from ..models.frontend import LogMelFrontend
        self._torch = torch
        self.layout = layout
        self.interp = runtime.Interpreter.from_bytes(Path(tflite).read_bytes(), arena_size=arena_bytes)
        self.frontend = LogMelFrontend().eval()
        order = list(layout.output_order)
        self.main_idx = [order.index(n) for n in layout.main_outputs]
        self.extra_idx = [order.index(n) for n in layout.extra_outputs]

    def segments(self, segs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(n, window) float audio in [-1, 1] -> (n, D) main and (n, E) extra int8 outputs."""
        with self._torch.inference_mode():
            mel = self.frontend(self._torch.from_numpy(np.ascontiguousarray(segs, np.float32))).numpy()
        main, extra = [], []
        for x in mel:
            q = np.round(x / np.float32(self.layout.input_scale)) + self.layout.input_zero_point
            self.interp.set_input(np.clip(q, -128, 127).astype(np.int8)[None, ..., None], 0)
            self.interp.invoke()
            main.append(np.concatenate([self.interp.get_output(k).ravel() for k in self.main_idx]))
            extra.append(np.concatenate([self.interp.get_output(k).ravel() for k in self.extra_idx])
                         if self.extra_idx else np.zeros(0, np.int8))
        return np.stack(main), np.stack(extra)

    def stream(self, pcm: np.ndarray, starts: list[int], win: int, progress=None,
               chunk: int = 32) -> tuple[np.ndarray, np.ndarray]:
        """(W, D) main and (W, E) extra int8 outputs of the windows pcm[s:s + win] (s in starts) of int16 audio."""
        main, extra = [], []
        for i in range(0, len(starts), chunk):
            segs = np.stack([pcm[s:s + win] for s in starts[i:i + chunk]]).astype(np.float32) / 32768.0
            m, e = self.segments(segs)
            main.append(m)
            extra.append(e)
            if progress:
                progress(min(i + chunk, len(starts)), len(starts))
        return np.concatenate(main), np.concatenate(extra)
