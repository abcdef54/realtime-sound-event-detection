"""Unsupervised anomaly-detection evaluation over a grid of configurations (DCASE protocol).

For every config (feature set, normalisation, k, bank scope) and every group (machine type):
  * fit one scorer per unit id (scope "id"), per group ("type") or one shared scorer ("all") on the
    train embeddings - normal clips only;
  * score the test clips of each unit id, AUC / pAUC / threshold metrics per id;
  * average over ids -> per group, then over groups -> config mean.

The scorer is pluggable (`SCORERS`): "knn" = `NormalBank` (kNN distance to a normal embedding bank).
Another method (autoencoder, GMM, ...) only has to implement `AnomalyScorer`.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

from ..embeddings import EmbeddingTable
from ..registry import Registry
from .base import AnomalyScorer
from .knn import NormalBank, detection_metrics

# ---------------------------------------------------------------- feature sets
FEATURES: Registry[Callable[[EmbeddingTable], np.ndarray]] = Registry("feature set")
FEATURES.add("hear", lambda t: t.embeddings)  # [mel_avgs | b5 | b11 | b13 | b15]
FEATURES.add("blocks", lambda t: t.embeddings[:, 128:])  # pooled backbone blocks only
FEATURES.add("mel", lambda t: t.embeddings[:, :128])  # mean log-mel spectrum only
FEATURES.add("clf1", lambda t: t.clf1)  # pooled final conv features
FEATURES.add("hear+clf1", lambda t: np.concatenate([t.embeddings, t.clf1], axis=1))

SCOPES = ("id", "type", "all")


# ---------------------------------------------------------------- scorers
@dataclass(frozen=True)
class AnomalyConfig:
    features: str = "hear"
    norm: str = "zscore_l2"
    k: int = 5
    scope: str = "id"


def knn_scorer(cfg: AnomalyConfig, threshold_percentile: float) -> AnomalyScorer:
    return NormalBank(k=cfg.k, normalization=cfg.norm, threshold_percentile=threshold_percentile)


SCORERS: Registry[Callable[[AnomalyConfig, float], AnomalyScorer]] = Registry("anomaly scorer")
SCORERS.add("knn", knn_scorer)


# ---------------------------------------------------------------- evaluation
@dataclass
class GroupData:
    """One group (machine type): its clips (with split / machine_id) and their embeddings, same order."""
    clips: list
    table: EmbeddingTable


@dataclass
class AnomalyResults:
    model: str
    summary: list[dict] = field(default_factory=list)  # one entry per config, grid order
    rows: list[dict] = field(default_factory=list)  # one row per (config, group, id)
    primary: dict = field(default_factory=dict)  # per-group detail of the first config

    def write(self, out_dir: str | Path) -> tuple[Path, Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        js = out_dir / "summary.json"
        js.write_text(json.dumps({"model": self.model, "grid_order": "first = primary",
                                  "configs": self.summary}, indent=2))
        cs = out_dir / "per_id.csv"
        with open(cs, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(self.rows[0]))
            w.writeheader()
            w.writerows(self.rows)
        return js, cs


ROW_METRICS = ("auc", "pauc", "precision", "recall", "f1", "false_alarm_rate", "n", "n_anomaly", "bank_size")
# called with (config index, group, unit id, fitted scorer) - e.g. to save the banks of the first config
OnScorer = Callable[[int, str, str, AnomalyScorer], None]


class AnomalyEvaluator:
    def __init__(self, data: dict[str, GroupData], *, threshold_percentile: float = 90.0,
                 scorer: str = "knn"):
        self.data = data
        self.threshold_percentile = threshold_percentile
        self.make_scorer = SCORERS.get(scorer)

    def _fit(self, cfg: AnomalyConfig, x: np.ndarray) -> AnomalyScorer:
        return self.make_scorer(cfg, self.threshold_percentile).fit(x)

    def evaluate(self, cfg: AnomalyConfig, ci: int = 0, on_scorer: OnScorer | None = None
                 ) -> tuple[dict, list[dict]]:
        """-> (per group {"auc", "pauc", "f1", "ids": {id: metrics}}, csv rows)."""
        if cfg.scope not in SCOPES:
            raise ValueError(f"scope must be one of {SCOPES}")
        feat = FEATURES.get(cfg.features)
        per_group, rows = {}, []
        shared = None
        if cfg.scope == "all":  # one shared scorer: train normals of every group and id
            xs = [feat(g.table)[np.array([c.split == "train" for c in g.clips])] for g in self.data.values()]
            shared = self._fit(cfg, np.concatenate(xs))
        for t, g in self.data.items():
            x = feat(g.table)
            split = np.array([c.split for c in g.clips])
            ids = np.array([c.machine_id for c in g.clips])
            y = g.table.labels
            group_scorer = shared
            if cfg.scope == "type":
                group_scorer = self._fit(cfg, x[split == "train"])
            id_res = {}
            for mid in sorted(set(ids)):
                tr, te = (split == "train") & (ids == mid), (split == "test") & (ids == mid)
                scorer = group_scorer if group_scorer is not None else self._fit(cfg, x[tr])
                m = detection_metrics(y[te], scorer.score(x[te]), scorer.threshold)
                m |= scorer.diagnostics()
                id_res[mid] = m
                rows.append({"features": cfg.features, "norm": cfg.norm, "k": cfg.k, "scope": cfg.scope,
                             "machine_type": t, "machine_id": mid, **{kk: m.get(kk) for kk in ROW_METRICS}})
                if on_scorer is not None:
                    on_scorer(ci, t, mid, scorer)
            per_group[t] = {"auc": float(np.mean([r["auc"] for r in id_res.values()])),
                            "pauc": float(np.mean([r["pauc"] for r in id_res.values()])),
                            "f1": float(np.mean([r["f1"] for r in id_res.values()])), "ids": id_res}
        return per_group, rows

    def run(self, grid: list[AnomalyConfig], model: str = "", on_scorer: OnScorer | None = None) -> AnomalyResults:
        res = AnomalyResults(model)
        for ci, cfg in enumerate(grid):
            per_group, rows = self.evaluate(cfg, ci, on_scorer)
            res.rows += rows
            avg = {kk: float(np.mean([v[kk] for v in per_group.values()])) for kk in ("auc", "pauc", "f1")}
            res.summary.append({"features": cfg.features, "norm": cfg.norm, "k": cfg.k, "scope": cfg.scope,
                                "mean": avg, "per_type": {t: {kk: v[kk] for kk in ("auc", "pauc", "f1")}
                                                          for t, v in per_group.items()}})
            if ci == 0:
                res.primary = per_group
        return res
