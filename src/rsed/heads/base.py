from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np
import torch
from torch import Tensor, nn
from torch.utils.data import Dataset

from ..embeddings import EmbeddingTable


class TaskType(str, Enum):
    TAGGING = "tagging"  # multi-label audio tagging
    SCENE = "scene"  # single-label acoustic scene classification
    ANOMALY = "anomaly"  # anomalous sound detection


@dataclass(frozen=True)
class TaskSpec:
    name: str
    task: TaskType
    n_outputs: int = 0  # classes for TAGGING/SCENE; unused for ANOMALY

    def loss(self) -> nn.Module:
        if self.task is TaskType.TAGGING:
            return nn.BCEWithLogitsLoss()
        if self.task is TaskType.SCENE:
            return nn.CrossEntropyLoss()
        return nn.MSELoss()  # autoencoder reconstruction


class MLPHead(nn.Module):
    """HEAR-style shallow MLP. Only Linear/ReLU/Dropout: maps directly to TFLite Micro
    FULLY_CONNECTED + RELU (dropout is removed at export)."""

    def __init__(self, in_dim: int, n_outputs: int, hidden: tuple[int, ...] = (256,), dropout: float = 0.1):
        super().__init__()
        layers: list[nn.Module] = []
        d = in_dim
        for h in hidden:
            layers += [nn.Linear(d, h), nn.ReLU(), nn.Dropout(dropout)]
            d = h
        layers.append(nn.Linear(d, n_outputs))
        self.net = nn.Sequential(*layers)

    def forward(self, x: Tensor) -> Tensor:
        return self.net(x)


class EmbeddingAutoencoderHead(nn.Module):
    """Dense autoencoder for ASD: train on normal clips only; score = per-clip reconstruction MSE."""

    def __init__(self, in_dim: int, hidden: tuple[int, ...] = (128, 32)):
        super().__init__()
        enc, d = [], in_dim
        for h in hidden:
            enc += [nn.Linear(d, h), nn.ReLU()]
            d = h
        dec = []
        for h in list(reversed(hidden[:-1])) + [in_dim]:
            dec += [nn.Linear(d, h), nn.ReLU()]
            d = h
        dec = dec[:-1]  # linear output
        self.encoder, self.decoder = nn.Sequential(*enc), nn.Sequential(*dec)

    def forward(self, x: Tensor) -> Tensor:
        return self.decoder(self.encoder(x))

    @torch.no_grad()
    def anomaly_score(self, x: Tensor) -> Tensor:
        return ((self(x) - x) ** 2).mean(dim=1)


def build_head(spec: TaskSpec, in_dim: int, **kwargs) -> nn.Module:
    if spec.task is TaskType.ANOMALY:
        return EmbeddingAutoencoderHead(in_dim, **kwargs)
    return MLPHead(in_dim, spec.n_outputs, **kwargs)


@dataclass
class Standardizer:
    """Per-dimension z-scoring fitted on training embeddings only (mel_avgs and block features have
    very different scales). Store mean/std with the head for deployment."""

    mean: np.ndarray
    std: np.ndarray

    @classmethod
    def fit(cls, x: np.ndarray, eps: float = 1e-6) -> "Standardizer":
        return cls(x.mean(axis=0), x.std(axis=0) + eps)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return ((x - self.mean) / self.std).astype(np.float32)


class EmbeddingDataset(Dataset):
    """Cached embeddings -> (x, y). y is an int class id (SCENE), a multi-hot vector (TAGGING) or
    absent (ANOMALY, returns x only)."""

    def __init__(self, x: np.ndarray, y: np.ndarray | None = None):
        self.x = torch.as_tensor(x, dtype=torch.float32)
        self.y = None if y is None else torch.as_tensor(y)

    def __len__(self) -> int:
        return len(self.x)

    def __getitem__(self, i: int):
        return self.x[i] if self.y is None else (self.x[i], self.y[i])


def fold_split(table: EmbeddingTable, test_fold: int) -> tuple[EmbeddingTable, EmbeddingTable]:
    """Official-fold split (e.g. ESC-50 5-fold CV): train = all other folds, test = `test_fold`."""
    if (table.folds < 0).all():
        raise ValueError("table has no fold information")
    test = table.folds == test_fold
    if not test.any():
        raise ValueError(f"no clips in fold {test_fold}")
    return table.subset(~test), table.subset(test)
