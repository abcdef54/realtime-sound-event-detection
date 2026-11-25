"""Embedding backends (Strategy pattern): how the backbone runs on a batch of log-mel windows.

The device-style clip pipeline is the same for every backend (`anomaly.windowed`):
    audio -> windows -> log-mel front-end (fp32) -> BACKBONE -> [mel_avgs | b5 | b11 | b13 | b15]
Only the BACKBONE call differs:
    torch   fp32 PyTorch (reference / control)
    litert  the exported int8 .tflite model through LiteRT - what the device runs (dequantized outputs)
A new runtime (e.g. ESP-DL, or an on-device C runner) is one more registered subclass.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar

import numpy as np
import torch
from torch import Tensor

from .models.extractor import EfficientATExtractor
from .registry import Registry


class EmbeddingBackend(ABC):
    name: ClassVar[str]
    precision: ClassVar[str]  # tag used in cache / result names: fp32 | int8

    def __init__(self, model: EfficientATExtractor):
        self.model = model

    @classmethod
    def from_options(cls, model: EfficientATExtractor, *, window_seconds: float, tflite: str | None = None,
                     threads: int = 4) -> "EmbeddingBackend":
        """Build from the CLI options; backends ignore the options they do not use."""
        return cls(model)

    def check_window(self, n_frames: int) -> None:
        """Raise if this backend cannot process windows of `n_frames` log-mel frames."""

    @abstractmethod
    def __call__(self, mel: Tensor) -> tuple[np.ndarray, np.ndarray]:
        """(B, n_mels, n_frames) fp32 log-mel -> (pooled block features (B, sum of block dims),
        pooled final features (B, pooled_dim)), as float32 numpy arrays."""

    def meta(self) -> dict:
        """Diagnostics stored in the embedding cache metadata."""
        return {}


BACKENDS: Registry[type[EmbeddingBackend]] = Registry("embedding backend")


@BACKENDS.register("torch")
class TorchBackend(EmbeddingBackend):
    name = "torch"
    precision = "fp32"

    @torch.inference_mode()
    def __call__(self, mel: Tensor) -> tuple[np.ndarray, np.ndarray]:
        _, feats = self.model.net(mel.unsqueeze(1))
        blocks = torch.cat(feats["block_features"], dim=1).cpu().numpy()
        pooled = feats["classifier_features"][0].cpu().numpy()
        return blocks, pooled


@BACKENDS.register("litert")
class LiteRTBackend(EmbeddingBackend):
    name = "litert"
    precision = "int8"

    def __init__(self, model: EfficientATExtractor, tflite_path: str | Path, num_threads: int = 4):
        super().__init__(model)
        from .runtime.litert import LiteRTRunner
        self.runner = LiteRTRunner(tflite_path, num_threads=num_threads)

    @staticmethod
    def default_path(model_name: str, window_seconds: float) -> str:
        return f"exports/{model_name}_w{window_seconds:g}s_backbone_int8.tflite"

    @classmethod
    def from_options(cls, model, *, window_seconds, tflite=None, threads=4):
        return cls(model, tflite or cls.default_path(model.spec.name, window_seconds), num_threads=threads)

    def check_window(self, n_frames: int) -> None:
        if self.runner.n_frames != n_frames:
            raise ValueError(f"front-end gives {n_frames} frames per window, TFLite model expects "
                             f"{self.runner.n_frames}")

    def __call__(self, mel: Tensor) -> tuple[np.ndarray, np.ndarray]:
        outs = [self.runner(m) for m in mel.cpu().numpy()]
        collect = self.model.net.collect_component_ids
        blocks = np.stack([np.concatenate([o[f"b{c}"] for c in collect]) for o in outs])
        pooled = np.stack([o["pooled"] for o in outs])
        return blocks, pooled

    def meta(self) -> dict:
        return {"tflite": str(self.runner.path), **self.runner.saturation()}
