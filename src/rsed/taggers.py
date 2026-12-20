"""AudioSet taggers behind one interface: (B, n_samples) mono waveform -> (B, 527) logits.

The taggers mn01 ... mn10 (MobileNetV3, `EfficientATExtractor`, also used for embeddings) share the 527-class
AudioSet label space, so their outputs are interchangeable. `load_tagger(name)` loads one by name.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import torch
from torch import Tensor

from .config import MODEL_SPECS
from .models.extractor import EfficientATExtractor


def tagger_names() -> list[str]:
    return list(MODEL_SPECS)


class AudioSetTagger(ABC):
    name: str
    sample_rate: int
    checkpoint_sha256: str
    audioset_map: float

    @property
    @abstractmethod
    def device(self) -> torch.device: ...

    @property
    @abstractmethod
    def precision_tag(self) -> str: ...

    @abstractmethod
    def logits(self, waveform: Tensor) -> Tensor:
        """(B, n_samples) at `sample_rate` -> (B, 527) float32 logits on the tagger's device."""


class EfficientATTagger(AudioSetTagger):
    def __init__(self, extractor: EfficientATExtractor):
        self.extractor = extractor
        spec = extractor.spec
        self.name, self.sample_rate = spec.name, extractor.sample_rate
        self.checkpoint_sha256, self.audioset_map = spec.sha256, spec.audioset_map

    @property
    def device(self) -> torch.device:
        return self.extractor.device

    @property
    def precision_tag(self) -> str:
        return "fp16-autocast" if self.extractor._use_fp16() else "fp32"

    def logits(self, waveform: Tensor) -> Tensor:
        return self.extractor.forward(waveform)["logits"]

    def features(self, waveform: Tensor) -> dict[str, Tensor]:
        """logits plus the backbone embeddings: blocks (pooled block outputs, concatenated) and clf1."""
        out = self.extractor.forward(waveform)
        return {k: out[k] for k in ("logits", "blocks", "clf1")}


def load_tagger(name: str, device="auto", checkpoint_dir=None, precision: str = "fp32") -> AudioSetTagger:
    if name in MODEL_SPECS:
        return EfficientATTagger(EfficientATExtractor.from_pretrained(name, device, checkpoint_dir, precision))
    raise KeyError(f"unknown tagger '{name}' (available: {', '.join(tagger_names())})")
