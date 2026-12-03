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

    def window(self, pcm: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """int16 samples of one window -> (main, extra) int8 outputs."""
        with self._torch.inference_mode():
            mel = self.frontend(self._torch.from_numpy(pcm.astype(np.float32) / 32768.0)[None]).numpy()[0]
        q = np.round(mel / np.float32(self.layout.input_scale)) + self.layout.input_zero_point
        self.interp.set_input(np.clip(q, -128, 127).astype(np.int8)[None, ..., None], 0)
        self.interp.invoke()
        out = [self.interp.get_output(k).ravel() for k in self.main_idx + self.extra_idx]
        n = len(self.main_idx)
        return np.concatenate(out[:n]), (np.concatenate(out[n:]) if out[n:] else np.zeros(0, np.int8))

    def stream(self, pcm: np.ndarray, starts: list[int], win: int, progress=None) -> tuple[np.ndarray, np.ndarray]:
        """(W, D) main and (W, E) extra int8 outputs of the windows pcm[s:s + win] (s in starts)."""
        main, extra = [], []
        for n, s in enumerate(starts):
            m, e = self.window(pcm[s:s + win])
            main.append(m)
            extra.append(e)
            if progress:
                progress(n + 1, len(starts))
        return np.stack(main), np.stack(extra)
