"""HEAR-style embedding extractor + AudioSet tagger in one forward pass.

Port of EfficientAT_HEAR/hear_mn/hear_wrapper.py (`MNHearWrapper`) for the `*_all_b_mel_avgs`
configs. A single forward pass returns:
  * `embedding`  - HEAR embedding: [mel_avgs (128) | b5 | b11 | b13 | b15]  (184-d for mn01)
  * `logits`     - the original AudioSet classifier logits (527), untouched
  * `clf1`       - globally pooled final conv features (input of the classifier MLP)

Scene-level behaviour matches the original: clips up to 10 s are processed in one pass; longer
clips are cut into 10 s windows with 2.5 s hop (reflect-padded by 5 s) and the per-window
embeddings are averaged. The original does not define scene-level logits for long clips; here the
per-window logits are averaged the same way (documented choice). Windows are processed in batches
instead of one by one (identical results: BatchNorm is in eval mode).
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from ..checkpoints import ensure_checkpoint, load_state_dict
from ..config import DEFAULT_MODEL, ModelSpec, get_spec
from .frontend import LogMelFrontend
from .mobilenetv3 import MobileNetV3

OUTPUT_KEYS = ("embedding", "logits", "clf1")


def resolve_device(device: str | torch.device | None = "auto") -> torch.device:
    if device is None or str(device) == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dev = torch.device(device)
    if dev.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but torch.cuda.is_available() is False")
    return dev


@dataclass(frozen=True)
class EmbeddingSlice:
    name: str
    start: int
    stop: int


class EfficientATExtractor(nn.Module):
    def __init__(self, spec: ModelSpec, precision: str = "fp32"):
        super().__init__()
        if precision not in ("fp32", "fp16"):
            raise ValueError("precision must be 'fp32' or 'fp16'")
        self.spec = spec
        self.precision = precision
        self.frontend = LogMelFrontend(spec.frontend)
        self.net = MobileNetV3(spec.width_mult, collect_component_ids=spec.hear.collect_component_ids)
        sr = spec.frontend.sample_rate
        self.sample_rate = sr
        self.max_model_window = int(spec.hear.max_model_window_ms * sr / 1000)
        self.scene_hop = int(spec.hear.scene_hop_ms * sr / 1000)
        self.timestamp_window = int(spec.hear.timestamp_window_ms * sr / 1000)
        self.timestamp_hop = int(spec.hear.timestamp_hop_ms * sr / 1000)
        self.layout = self._build_layout()
        self.embedding_dim = self.layout[-1].stop
        if self.embedding_dim != spec.embedding_dim:
            raise AssertionError(f"{spec.name}: embedding dim {self.embedding_dim} != official "
                                 f"{spec.embedding_dim} ({spec.hear_config_name})")
        self.eval()

    # ------------------------------------------------------------------ construction
    @classmethod
    def from_pretrained(cls, name: str = DEFAULT_MODEL, device: str | torch.device | None = "auto",
                        checkpoint_dir=None, precision: str = "fp32") -> "EfficientATExtractor":
        spec = get_spec(name)
        model = cls(spec, precision=precision)
        state = load_state_dict(ensure_checkpoint(spec, checkpoint_dir))
        model.net.load_state_dict(state, strict=True)  # every official key must match
        return model.to(resolve_device(device)).eval()

    def _build_layout(self) -> list[EmbeddingSlice]:
        """Concatenation order of MNHearWrapper.forward: mel_avgs, then b5, b11, b13, b15."""
        mode = self.spec.hear.mode
        parts: list[tuple[str, int]] = []
        if "mel_avgs" in mode:
            parts.append(("mel_avgs", self.spec.frontend.n_mels))
        for cid, dim in zip(self.net.collect_component_ids, self.net.block_feature_dims):
            if f"b{cid}" in mode:
                parts.append((f"b{cid}", dim))
        layout, start = [], 0
        for name, dim in parts:
            layout.append(EmbeddingSlice(name, start, start + dim))
            start += dim
        return layout

    @property
    def device(self) -> torch.device:
        return self.frontend.mel_basis.device

    def _use_fp16(self) -> bool:
        # fp16 = the official CUDA inference setting (autocast). Default fp32: device-independent
        # embeddings (CPU == CUDA to ~1e-5), measured equal ESC-50 metrics and, for these small
        # models, no speed benefit from fp16. fp16 is only applied on CUDA (as in the original).
        return self.device.type == "cuda" and self.precision == "fp16"

    # ------------------------------------------------------------------ core forward
    @torch.inference_mode()
    def forward(self, waveform: Tensor) -> dict[str, Tensor]:
        """(B, n_samples) mono 32 kHz waveform -> dict(embedding, logits, clf1, blocks), float32 on device."""
        waveform = waveform.to(self.device, non_blocking=True)
        specs = self.frontend(waveform)  # (B, n_mels, T), fp32
        mel_avgs = specs.mean(dim=2)
        # The released models were trained in fp16; the official inference runs CUDA under autocast.
        # precision='fp32' means true fp32: cuDNN TF32 convolutions (PyTorch default on Ampere+)
        # are disabled, so CUDA fp32 matches CPU.
        use_fp16 = self._use_fp16()
        with torch.backends.cudnn.flags(enabled=True, allow_tf32=use_fp16), \
                torch.autocast(device_type=self.device.type, dtype=torch.float16, enabled=use_fp16):
            logits, feats = self.net(specs.unsqueeze(1))
        mode = self.spec.hear.mode
        parts = [mel_avgs] if "mel_avgs" in mode else []
        for cid, f in zip(self.net.collect_component_ids, feats["block_features"]):
            if f"b{cid}" in mode:
                parts.append(f.float())
        return {
            "embedding": torch.cat(parts, dim=1).float(),
            "logits": logits.float(),
            "clf1": feats["classifier_features"][0].float(),
            "blocks": torch.cat([f.float() for f in feats["block_features"]], dim=1),
        }

    def _windowed(self, audio: Tensor, window: int, hop: int, pad: int,
                  max_windows_per_batch: int = 64) -> dict[str, Tensor]:
        """Reflect-pad, frame into windows and run every window -> dict of (B, n_windows, D)."""
        n_sounds, n_samples = audio.shape
        if n_samples <= pad:
            raise ValueError(f"audio too short ({n_samples} samples) for reflect padding of {pad}")
        padded = F.pad(audio.float().unsqueeze(1), (pad, pad), mode="reflect").squeeze(1)
        segments = padded.unfold(-1, window, hop)  # (B, n_windows, window)
        n_windows = segments.shape[1]
        flat = segments.reshape(n_sounds * n_windows, window)
        outs = [self.forward(flat[i:i + max_windows_per_batch])
                for i in range(0, flat.shape[0], max_windows_per_batch)]
        return {k: torch.cat([o[k] for o in outs]).reshape(n_sounds, n_windows, -1) for k in OUTPUT_KEYS}

    # ------------------------------------------------------------------ HEAR API
    @torch.inference_mode()
    def scene(self, audio: Tensor) -> dict[str, Tensor]:
        """Clip-level outputs (B, D) - `get_scene_embeddings` semantics, plus logits/clf1."""
        if audio.dim() == 1:
            audio = audio.unsqueeze(0)
        if audio.shape[1] <= self.max_model_window:
            return self.forward(audio)
        out = self._windowed(audio, self.max_model_window, self.scene_hop, self.max_model_window // 2)
        return {k: v.mean(dim=1) for k, v in out.items()}

    @torch.inference_mode()
    def timestamps(self, audio: Tensor) -> tuple[dict[str, Tensor], Tensor]:
        """Frame-level outputs (B, T, D) on 160 ms windows / 50 ms hop + timestamps (B, T) in ms."""
        if audio.dim() == 1:
            audio = audio.unsqueeze(0)
        out = self._windowed(audio, self.timestamp_window, self.timestamp_hop, self.timestamp_window // 2)
        n_windows = out["embedding"].shape[1]
        ts = torch.arange(n_windows, dtype=torch.float32) * self.timestamp_hop * 1000.0 / self.sample_rate
        return out, ts.unsqueeze(0).expand(audio.shape[0], -1)

    # HEAR-compatible aliases
    def get_scene_embeddings(self, audio: Tensor) -> Tensor:
        return self.scene(audio)["embedding"]

    def get_timestamp_embeddings(self, audio: Tensor) -> tuple[Tensor, Tensor]:
        out, ts = self.timestamps(audio)
        return out["embedding"], ts
