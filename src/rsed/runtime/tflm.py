"""The int8 feature model under TensorFlow Lite Micro, whose results the engine of the ESP32 firmware repeats, or under
TensorFlow Lite's reference kernels (LiteRT), which give the same bytes about 1.7x faster on the PC. Template Method: the
two share the front end, the input quantisation and the output split; only `_invoke` differs.

  TFLMFeatureModel        `tflite-micro` Python package: bit-exact with the board (the reference for every check)
  TFLiteRefFeatureModel   LiteRT (`ai-edge-litert`), OpResolverType.BUILTIN_REF, one thread: byte-identical to TFLM
                          on every window compared; feature extraction uses it and re-checks a share of its windows
                          under TFLM. RSED_INT8_DELEGATE enables the optional host convolution kernels.

Both run in the export environment (Python 3.12, `tflite-micro` and `ai-edge-litert`: the `export` extra). One window of
audio -> the PC log-mel front end -> int8 input (FeatureLayout.quantise_input) -> the model's int8 outputs, split into
the detector's main features (blocks + direct logits) and extra outputs.
"""
from __future__ import annotations

import os
from functools import cached_property
from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np

from ..detector.features import FeatureLayout

ARENA_BYTES = 4 << 20


class Int8FeatureModel(ABC):
    def __init__(self, layout: FeatureLayout):
        self.layout = layout
        order = list(layout.output_order)
        self.main_idx = [order.index(n) for n in layout.main_outputs]
        self.extra_idx = [order.index(n) for n in layout.extra_outputs]

    @abstractmethod
    def _invoke(self, q: np.ndarray) -> list[np.ndarray]:
        """One quantised input (1, mel, frames, 1) int8 -> the model's outputs in the model's output order."""

    @cached_property
    def frontend(self):
        # Float research mixtures retain the training frontend and precision.
        from ..models.frontend import LogMelFrontend
        return LogMelFrontend().eval()

    def segments(self, segs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(n, window) float audio in [-1, 1] -> (n, D) main and (n, E) extra int8 outputs."""
        segs = np.asarray(segs)
        if segs.ndim != 2:
            raise ValueError(f"segments must be a 2-D array, got shape {segs.shape}")
        if len(segs) == 0:
            return (np.empty((0, self.layout.n_main), np.int8),
                    np.empty((0, self.layout.width - self.layout.n_main), np.int8))
        import torch
        with torch.inference_mode():
            mel = self.frontend(torch.from_numpy(np.ascontiguousarray(segs, np.float32))).numpy()
        return self._outputs(mel)

    def _outputs(self, mel):
        main, extra = [], []
        for x in mel:
            out = self._invoke(self.layout.quantise_input(x)[None, ..., None])
            main.append(np.concatenate([out[k].ravel() for k in self.main_idx]))
            extra.append(np.concatenate([out[k].ravel() for k in self.extra_idx])
                         if self.extra_idx else np.zeros(0, np.int8))
        return np.stack(main), np.stack(extra)

    def stream(self, pcm: np.ndarray, starts: list[int], win: int, progress=None,
               chunk: int = 32) -> tuple[np.ndarray, np.ndarray]:
        """(W, D) main and (W, E) extra int8 outputs of the windows pcm[s:s + win] (s in starts) of int16 audio.
        A window running past the end of the audio is zero-padded (tile_starts' short-clip rule)."""
        from .mel import log_mel
        if chunk < 1:
            raise ValueError("chunk must be positive")
        if win < 1:
            raise ValueError("win must be positive")
        main, extra = [], []
        for i in range(0, len(starts), chunk):
            batch = []
            for s in starts[i:i + chunk]:
                if s < 0:
                    raise ValueError(f"window start must be non-negative, got {s}")
                seg = np.zeros(win, np.int16)
                part = pcm[s:s + win]
                seg[:len(part)] = part
                batch.append(seg)
            m, e = self._outputs(map(log_mel, batch))
            main.append(m)
            extra.append(e)
            if progress:
                progress(min(i + chunk, len(starts)), len(starts))
        if not main:
            return (np.empty((0, self.layout.n_main), np.int8),
                    np.empty((0, self.layout.width - self.layout.n_main), np.int8))
        return np.concatenate(main), np.concatenate(extra)


class TFLMFeatureModel(Int8FeatureModel):
    def __init__(self, tflite: str | Path, layout: FeatureLayout, arena_bytes: int = ARENA_BYTES):
        from tflite_micro import runtime
        super().__init__(layout)
        self.interp = runtime.Interpreter.from_bytes(Path(tflite).read_bytes(), arena_size=arena_bytes)
        self._n_out = len(layout.output_order)

    def _invoke(self, q):
        self.interp.set_input(q, 0)
        self.interp.invoke()
        return [self.interp.get_output(k) for k in range(self._n_out)]


class TFLiteRefFeatureModel(Int8FeatureModel):
    def __init__(self, tflite: str | Path, layout: FeatureLayout):
        import ai_edge_litert
        from ai_edge_litert.interpreter import Interpreter, OpResolverType, load_delegate
        super().__init__(layout)
        delegates = []
        library = os.environ.get("RSED_INT8_DELEGATE")
        if library:
            # The external delegate uses the classic LiteRT C structs, whose ABI is version-specific.
            if ai_edge_litert.__version__ != "2.4.0":
                raise RuntimeError("RSED_INT8_DELEGATE requires ai-edge-litert==2.4.0")
            delegates.append(load_delegate(str(Path(library).resolve(strict=True))))
        self.interp = Interpreter(model_content=Path(tflite).read_bytes(), num_threads=1,
                                  experimental_delegates=delegates,
                                  experimental_op_resolver_type=OpResolverType.BUILTIN_REF)
        self.interp.allocate_tensors()
        self._in = self.interp.get_input_details()[0]["index"]
        self._out = [d["index"] for d in self.interp.get_output_details()]
        if len(self._out) != len(layout.output_order):
            raise ValueError(f"{tflite}: {len(self._out)} outputs, the layout names {len(layout.output_order)}")

    def _invoke(self, q):
        self.interp.set_tensor(self._in, q)
        self.interp.invoke()
        return [self.interp.get_tensor(k) for k in self._out]


FEATURE_MODELS = {"tflm": TFLMFeatureModel, "ref": TFLiteRefFeatureModel}  # interpreter name -> class
