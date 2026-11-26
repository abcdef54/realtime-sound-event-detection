"""Model registry for the official EfficientAT AudioSet checkpoints used by EfficientAT_HEAR.

Every value here is taken from the official repositories:
  * checkpoint URLs / names:  EfficientAT/models/mn/model.py (`pretrained_models`)
  * width multipliers:        EfficientAT_HEAR/hear_mn/helpers/utils.py (`NAME_TO_WIDTH`)
  * embedding sizes / mode:   EfficientAT_HEAR/hear_mn/mnXX_all_b_mel_avgs.py
  * mel front-end parameters: EfficientAT_HEAR/hear_mn/mnXX_all_b_mel_avgs.py (`get_basic_model`)
SHA-256 hashes were computed from the release assets (tag v0.0.1) and are verified after download.
"""
from __future__ import annotations

from dataclasses import dataclass, field

RELEASE_URL = "https://github.com/fschmid56/EfficientAT/releases/download/v0.0.1/"

SAMPLE_RATE = 32000
N_MELS = 128
NUM_AUDIOSET_CLASSES = 527


@dataclass(frozen=True)
class FrontendConfig:
    """Parameters of `AugmentMelSTFT` as instantiated by EfficientAT_HEAR (eval mode)."""

    sample_rate: int = SAMPLE_RATE
    n_mels: int = N_MELS
    win_length: int = 800  # 25 ms
    hop_size: int = 320  # 10 ms
    n_fft: int = 1024
    fmin: float = 0.0
    # Original: fmax=None -> sr // 2 - fmax_aug_range // 2 = 16000 - 1000 = 15000
    fmax: float = 15000.0
    preemphasis: float = 0.97


@dataclass(frozen=True)
class HearConfig:
    """Parameters of `MNHearWrapper` (EfficientAT_HEAR/hear_mn/hear_wrapper.py)."""

    mode: tuple[str, ...] = ("b5", "b11", "b13", "b15", "mel_avgs")
    # Block (component) indices at which features are collected (MobileNetV3.get_model default).
    collect_component_ids: tuple[int, ...] = (5, 11, 13, 15)
    max_model_window_ms: int = 10000
    timestamp_window_ms: int = 160
    timestamp_hop_ms: int = 50
    scene_hop_ms: int = 2500


@dataclass(frozen=True)
class ModelSpec:
    name: str  # short name, e.g. "mn01"
    pretrained_name: str  # name in EfficientAT's `pretrained_models`, e.g. "mn01_as"
    width_mult: float
    checkpoint_file: str
    sha256: str
    embedding_dim: int  # HEAR scene/timestamp embedding size of the *_all_b_mel_avgs config
    audioset_map: float  # mAP reported by the checkpoint name
    hear_config_name: str
    frontend: FrontendConfig = field(default_factory=FrontendConfig)
    hear: HearConfig = field(default_factory=HearConfig)

    @property
    def checkpoint_url(self) -> str:
        return RELEASE_URL + self.checkpoint_file


MODEL_SPECS: dict[str, ModelSpec] = {
    s.name: s
    for s in [
        ModelSpec("mn01", "mn01_as", 0.1, "mn01_as_mAP_298.pt",
                  "8b8ab9f4b2690be3b180be90c47274bce2676ed3928d47c80da0787a5b2a38d1",
                  184, 0.298, "mn01_all_b_mel_avgs"),
        ModelSpec("mn02", "mn02_as", 0.2, "mn02_as_mAP_378.pt",
                  "fffd3b222d8140a4f8d408b23625d2c414b130e075f1480e3da89c8de7bd5c0b",
                  224, 0.378, "mn02_all_b_mel_avgs"),
        ModelSpec("mn04", "mn04_as", 0.4, "mn04_as_mAP_432.pt",
                  "899a8c6217063f6941793102a2780b3dd788ab11fce468d9cf5f0577c453321c",
                  320, 0.432, "mn04_all_b_mel_avgs"),
        ModelSpec("mn05", "mn05_as", 0.5, "mn05_as_mAP_443.pt",
                  "97f00bb717ce957dbdf60c26d4de8b161dd7c2593fbe6424859fad7e5569fd7f",
                  368, 0.443, "mn05_all_b_mel_avgs"),
        ModelSpec("mn10", "mn10_as", 1.0, "mn10_as_mAP_471.pt",
                  "0bd7dc2443af498c289a2e739f02ebb515d6aa3fd3ab9db539c86123ae368a4e",
                  600, 0.471, "mn10_all_b_mel_avgs"),
    ]
}

DEFAULT_MODEL = "mn01"


@dataclass(frozen=True)
class DyMNSpec:
    """An offline *teacher* tagger (Dynamic MobileNet, EfficientAT/models/dymn/model.py).

    Kept out of `MODEL_SPECS` on purpose: those models feed the HEAR-embedding / anomaly / TFLite
    pipelines, while DyMN only provides AudioSet logits on the PC (`rsed.taggers`).
    """

    name: str
    pretrained_name: str
    width_mult: float
    checkpoint_file: str
    sha256: str
    audioset_map: float  # from the checkpoint file name (the EfficientAT README table lists 49.1 for dymn20_as)
    temperature: float = 1.0  # Dy-Conv temperature of the released AudioSet checkpoints (`pretrain_final_temp`)
    frontend: FrontendConfig = field(default_factory=FrontendConfig)

    @property
    def checkpoint_url(self) -> str:
        return RELEASE_URL + self.checkpoint_file


DYMN_SPECS: dict[str, DyMNSpec] = {
    s.name: s
    for s in [
        DyMNSpec("dymn20", "dymn20_as", 2.0, "dymn20_as_mAP_493.pt",
                 "bd95c4cd78bbb7281999d36a9d296a687dc7be3aa533df1e8beedd2f274c6324", 0.493),
    ]
}


def get_spec(name: str) -> ModelSpec:
    key = name.lower().removesuffix("_as")
    if key not in MODEL_SPECS:
        raise KeyError(f"Unknown model '{name}'. Available: {', '.join(MODEL_SPECS)}")
    return MODEL_SPECS[key]
