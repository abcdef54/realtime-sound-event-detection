"""AudioSet taggers behind one interface: (B, n_samples) mono waveform -> (B, 527) logits.

Two kinds share the 527-class AudioSet label space, so their outputs are interchangeable:

  mn01 ... mn10   on-device candidates (MobileNetV3, `EfficientATExtractor`, also used for embeddings)
  dymn20          offline teacher (Dynamic MobileNet, mAP .493); PC only, never exported

`load_tagger(name)` picks the implementation from the name.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import torch
from torch import Tensor, nn

from .checkpoints import ensure_checkpoint, load_state_dict
from .config import DYMN_SPECS, MODEL_SPECS, DyMNSpec
from .models.extractor import EfficientATExtractor, resolve_device
from .models.frontend import LogMelFrontend


def tagger_names() -> list[str]:
    return list(MODEL_SPECS) + list(DYMN_SPECS)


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


class DyMNTagger(nn.Module, AudioSetTagger):
    def __init__(self, spec: DyMNSpec, precision: str = "fp32"):
        super().__init__()
        from .models.dymn import DyMN
        if precision not in ("fp32", "fp16"):
            raise ValueError("precision must be 'fp32' or 'fp16'")
        self.spec, self.precision = spec, precision
        self.name, self.sample_rate = spec.name, spec.frontend.sample_rate
        self.checkpoint_sha256, self.audioset_map = spec.sha256, spec.audioset_map
        self.frontend = LogMelFrontend(spec.frontend)
        self.net = DyMN(spec.width_mult, temperature=spec.temperature)
        self.eval()

    @classmethod
    def from_pretrained(cls, name: str = "dymn20", device="auto", checkpoint_dir=None,
                        precision: str = "fp32") -> "DyMNTagger":
        spec = DYMN_SPECS[name]
        m = cls(spec, precision)
        m.net.load_state_dict(load_state_dict(ensure_checkpoint(spec, checkpoint_dir)), strict=True)
        return m.to(resolve_device(device)).eval()

    @property
    def device(self) -> torch.device:
        return self.frontend.mel_basis.device

    def _use_fp16(self) -> bool:
        return self.device.type == "cuda" and self.precision == "fp16"

    @property
    def precision_tag(self) -> str:
        return "fp16-autocast" if self._use_fp16() else "fp32"

    @torch.inference_mode()
    def forward(self, waveform: Tensor) -> tuple[Tensor, Tensor]:
        """(B, n_samples) -> logits (B, 527), pooled features (B, P), float32."""
        specs = self.frontend(waveform.to(self.device, non_blocking=True))
        fp16 = self._use_fp16()
        # same precision policy as EfficientATExtractor: true fp32 (TF32 off) unless fp16 is requested
        with torch.backends.cudnn.flags(enabled=True, allow_tf32=fp16), \
                torch.autocast(device_type=self.device.type, dtype=torch.float16, enabled=fp16):
            logits, pooled = self.net(specs.unsqueeze(1))
        return logits.float(), pooled.float()

    def logits(self, waveform: Tensor) -> Tensor:
        return self.forward(waveform)[0]


def load_tagger(name: str, device="auto", checkpoint_dir=None, precision: str = "fp32") -> AudioSetTagger:
    if name in DYMN_SPECS:
        return DyMNTagger.from_pretrained(name, device, checkpoint_dir, precision)
    if name in MODEL_SPECS:
        return EfficientATTagger(EfficientATExtractor.from_pretrained(name, device, checkpoint_dir, precision))
    raise KeyError(f"unknown tagger '{name}' (available: {', '.join(tagger_names())})")
