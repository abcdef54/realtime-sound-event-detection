"""k-nearest-neighbour anomaly detection on frozen embeddings with a "normal embedding bank".

Unsupervised setting (DCASE-style): the bank contains embeddings of NORMAL clips only. The anomaly score
of a query is the mean distance to its k nearest neighbours in the bank - far from every normal example
means anomalous. Anomalous clips are never put in the bank or used for normalisation.

Normalisation (fitted on the bank only):
  none       raw embeddings, Euclidean distance
  zscore     per-dimension standardisation, Euclidean distance
  zscore_l2  standardisation then L2 normalisation, cosine distance (1 - cos)
The standard deviation is floored at `std_floor_rel` x median std: near-constant dimensions (e.g. mel
bins above 8 kHz for 16 kHz audio upsampled to 32 kHz) would otherwise turn numerical noise into
unit-variance features that dominate the distance.

Decision threshold (no anomaly labels needed): leave-one-out scores of the bank (each bank item scored
against all others), threshold = their `threshold_percentile`-th percentile.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from .base import AnomalyScorer

NORMALIZATIONS = ("none", "zscore", "zscore_l2")


@dataclass
class Normalizer:
    mode: str = "zscore_l2"
    mean: np.ndarray | None = None
    std: np.ndarray | None = None
    std_floor_rel: float = 0.01
    n_floored: int = 0

    def fit(self, x: np.ndarray) -> "Normalizer":
        if self.mode not in NORMALIZATIONS:
            raise ValueError(f"normalization must be one of {NORMALIZATIONS}")
        x = x.astype(np.float64)
        self.mean = x.mean(axis=0)
        std = x.std(axis=0)
        positive = std[std > 0]
        floor = self.std_floor_rel * (np.median(positive) if len(positive) else 1.0)
        self.n_floored = int((std < floor).sum())
        self.std = np.maximum(std, floor)
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        x = x.astype(np.float64)
        if self.mode != "none":
            x = (x - self.mean) / self.std
        if self.mode == "zscore_l2":
            x = x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
        return x.astype(np.float32)


@dataclass
class NormalBank(AnomalyScorer):
    k: int = 5
    normalization: str = "zscore_l2"
    threshold_percentile: float = 90.0
    normalizer: Normalizer = field(default_factory=Normalizer)
    bank: np.ndarray | None = None
    threshold: float | None = None
    meta: dict = field(default_factory=dict)

    @property
    def metric(self) -> str:
        return "cosine" if self.normalization == "zscore_l2" else "euclidean"

    def fit(self, normal_embeddings: np.ndarray) -> "NormalBank":
        if len(normal_embeddings) <= self.k:
            raise ValueError(f"bank needs more than k={self.k} normal embeddings")
        self.normalizer = Normalizer(self.normalization).fit(normal_embeddings)
        self.bank = self.normalizer.transform(normal_embeddings)
        self.threshold = float(np.percentile(self.loo_scores(), self.threshold_percentile))
        return self

    def _distances(self, q: np.ndarray) -> np.ndarray:
        # float64: the |q|^2 + |b|^2 - 2 q.b expansion cancels badly in float32 for near neighbours
        q, b = q.astype(np.float64), self.bank.astype(np.float64)
        if self.metric == "cosine":
            return np.clip(1.0 - q @ b.T, 0.0, 2.0)
        d2 = (q * q).sum(1, keepdims=True) + (b * b).sum(1)[None] - 2.0 * q @ b.T
        return np.sqrt(np.maximum(d2, 0.0))

    def _knn_mean(self, q: np.ndarray, exclude_index: np.ndarray | None = None, chunk: int = 1024) -> np.ndarray:
        out = np.empty(len(q), np.float64)
        for i in range(0, len(q), chunk):
            d = self._distances(q[i:i + chunk]).astype(np.float64)
            if exclude_index is not None:  # leave-one-out: drop each query's own bank entry
                d[np.arange(len(d)), exclude_index[i:i + chunk]] = np.inf
            out[i:i + chunk] = np.partition(d, self.k - 1, axis=1)[:, : self.k].mean(axis=1)
        return out

    def score(self, embeddings: np.ndarray) -> np.ndarray:
        """Anomaly score = mean distance to the k nearest normal embeddings (higher = more anomalous)."""
        return self._knn_mean(self.normalizer.transform(embeddings))

    def loo_scores(self) -> np.ndarray:
        return self._knn_mean(self.bank, exclude_index=np.arange(len(self.bank)))

    def diagnostics(self) -> dict:
        return {"bank_size": int(len(self.bank)), "n_floored_dims": self.normalizer.n_floored}

    def predict(self, embeddings: np.ndarray) -> np.ndarray:
        return (self.score(embeddings) > self.threshold).astype(int)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, bank=self.bank, mean=self.normalizer.mean, std=self.normalizer.std,
                            config=np.array(json.dumps({
                                "k": self.k, "normalization": self.normalization, "metric": self.metric,
                                "threshold": self.threshold, "threshold_percentile": self.threshold_percentile,
                                "std_floor_rel": self.normalizer.std_floor_rel, **self.meta})))
        return path

    @classmethod
    def load(cls, path: str | Path) -> "NormalBank":
        with np.load(path, allow_pickle=False) as z:
            cfg = json.loads(str(z["config"]))
            nb = cls(k=cfg["k"], normalization=cfg["normalization"], threshold_percentile=cfg["threshold_percentile"])
            nb.normalizer = Normalizer(cfg["normalization"], z["mean"], z["std"], cfg["std_floor_rel"])
            nb.bank, nb.threshold = z["bank"], cfg["threshold"]
            nb.meta = {k: v for k, v in cfg.items() if k not in ("k", "normalization", "metric", "threshold",
                                                                  "threshold_percentile", "std_floor_rel")}
        return nb


def detection_metrics(y_true: np.ndarray, scores: np.ndarray, threshold: float | None = None,
                      max_fpr: float = 0.1) -> dict:
    """AUC and pAUC exactly as the DCASE 2020 Task 2 baseline (sklearn roc_auc_score, max_fpr=0.1);
    plus precision / recall / F1 of the label-free threshold decision."""
    y_true = np.asarray(y_true).astype(int)
    out = {"n": int(len(y_true)), "n_anomaly": int(y_true.sum()),
           "auc": float(roc_auc_score(y_true, scores)),
           "pauc": float(roc_auc_score(y_true, scores, max_fpr=max_fpr))}
    if threshold is not None:
        pred = scores > threshold
        tp = int((pred & (y_true == 1)).sum())
        fp = int((pred & (y_true == 0)).sum())
        fn = int((~pred & (y_true == 1)).sum())
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        out |= {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0,
                "false_alarm_rate": fp / max(1, int((y_true == 0).sum()))}
    return out
