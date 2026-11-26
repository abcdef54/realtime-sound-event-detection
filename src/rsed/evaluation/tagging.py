"""Zero-shot evaluation of the AudioSet head on a closed-set tagging dataset (ESC-50, Dataset-AOB, ...).

AudioSet probabilities are mapped to the dataset classes (`dataset.mapping`), then per-class AP,
closed-set top-1 / precision / recall / F1 and a confusion matrix (`esc50_eval.evaluate`). An optional
breakdown re-runs the evaluation on named clip subsets (`dataset.subsets`).
"""
from __future__ import annotations

import numpy as np

from ..embeddings import EmbeddingTable
from .esc50_eval import evaluate


class TaggingEvaluator:
    def __init__(self, label_names: list[str], mapping=None):
        self.label_names, self.mapping = list(label_names), mapping

    @classmethod
    def for_dataset(cls, dataset) -> "TaggingEvaluator":
        return cls(dataset.label_names, dataset.mapping)

    def evaluate(self, table: EmbeddingTable, mask: np.ndarray | None = None) -> dict:
        m = np.ones(len(table), bool) if mask is None else mask
        return evaluate(table.logits[m], table.labels[m], table.folds[m], self.label_names, mapping=self.mapping)

    def breakdown(self, table: EmbeddingTable, subsets: dict[str, np.ndarray]) -> dict:
        """mAP / top-1 / macro-F1 on each non-empty subset."""
        out = {}
        for name, m in subsets.items():
            if m.sum() == 0:
                continue
            a = self.evaluate(table, m)["aggregate"]["all_supported"]
            out[name] = {"n_clips": int(m.sum()), "mAP": a["mAP"], "top1_acc": a["top1_acc"],
                         "macro_f1": a["macro_f1"]}
        return out

    def run(self, table: EmbeddingTable, subsets: dict[str, np.ndarray] | None = None) -> dict:
        res = self.evaluate(table)
        if subsets is not None:
            res["breakdown"] = self.breakdown(table, subsets)
        return res
