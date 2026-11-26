"""Scene-event matrix P(AudioSet event occurs in a window | acoustic scene), estimated from the tagger
outputs on scene-labelled audio (pseudo-labels; no training).

Two estimators of the per-window observation x_wj of event j:
  occurrence   x = 1[p_wj >= threshold]  -> P(e|c) = fraction of windows of scene c where e was detected
  mean         x = p_wj                  -> P(e|c) = mean tagger probability (sensitive to the
                                            tagger's calibration / false-positive floor)
Rare events get few or zero observations per scene, so the estimate is shrunk towards the
scene-agnostic rate (a Beta prior with mean `pooled` and strength `alpha` pseudo-windows):

    P(e|c) = (sum_w x_wj + alpha * pooled_j) / (n_c + alpha),   pooled_j = (sum_all x_wj + 0.5) / (N + 1)

which keeps every entry strictly inside (0, 1), so -log P is finite.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ESTIMATORS = ("occurrence", "mean")


def observations(probs: np.ndarray, estimator: str, threshold: float) -> np.ndarray:
    if estimator == "occurrence":
        return (probs >= threshold).astype(np.float64)
    if estimator == "mean":
        return probs.astype(np.float64)
    raise ValueError(f"estimator must be one of {ESTIMATORS}")


def _scene_sums(x: np.ndarray, scene_idx: np.ndarray, n_scenes: int) -> np.ndarray:
    onehot = np.zeros((n_scenes, len(scene_idx)))
    onehot[scene_idx, np.arange(len(scene_idx))] = 1.0
    return onehot @ x


@dataclass
class SceneEventMatrix:
    scenes: list[str]
    n_windows: np.ndarray  # (M,) windows per scene
    mean_prob: np.ndarray  # (M, C) raw mean tagger probability
    occurrence: np.ndarray  # (M, C) raw fraction of windows with p >= threshold
    prob: np.ndarray  # (M, C) smoothed P(e | c) of the chosen estimator, used for scoring
    pooled: np.ndarray  # (C,) smoothed scene-agnostic P(e)
    estimator: str
    threshold: float
    alpha: float
    meta: dict = field(default_factory=dict)

    @classmethod
    def build(cls, probs: np.ndarray, scene_idx: np.ndarray, scenes: list[str], *, estimator: str = "occurrence",
              threshold: float = 0.2, alpha: float = 1.0, meta: dict | None = None) -> "SceneEventMatrix":
        """probs (W, C) window probabilities, scene_idx (W,) scene index of each window."""
        if len(probs) != len(scene_idx):
            raise ValueError("probs and scene_idx differ in length")
        m = len(scenes)
        n = np.bincount(scene_idx, minlength=m).astype(np.float64)
        if (n == 0).any():
            raise ValueError(f"no windows for scene(s) {[s for s, k in zip(scenes, n) if k == 0]}")
        mean_prob = _scene_sums(probs.astype(np.float64), scene_idx, m) / n[:, None]
        occurrence = _scene_sums((probs >= threshold).astype(np.float64), scene_idx, m) / n[:, None]
        sums = _scene_sums(observations(probs, estimator, threshold), scene_idx, m)
        pooled = (sums.sum(0) + 0.5) / (n.sum() + 1.0)
        prob = (sums + alpha * pooled) / (n[:, None] + alpha)
        return cls(list(scenes), n.astype(np.int64), mean_prob, occurrence, prob, pooled, estimator,
                   float(threshold), float(alpha), dict(meta or {}))

    # ------------------------------------------------------------------ scoring
    def observe(self, probs: np.ndarray) -> np.ndarray:
        return observations(probs, self.estimator, self.threshold)

    def scene_loglik(self, probs: np.ndarray) -> np.ndarray:
        """(W, C) window probabilities -> (W, M) log-likelihood of each window's observations under each
        scene, treating events as independent Bernoullis (naive Bayes)."""
        x = self.observe(probs)
        return x @ np.log(self.prob).T + (1.0 - x) @ np.log1p(-self.prob).T

    def surprisal(self, scene: str | None = None) -> np.ndarray:
        """-log P(e | scene) (C,); scene=None -> scene-agnostic -log P(e)."""
        p = self.pooled if scene is None else self.prob[self.scenes.index(scene)]
        return -np.log(p)

    def mixture_surprisal(self, scene_posterior: np.ndarray) -> np.ndarray:
        """-log sum_c P(e|c) P(c|h) for a scene posterior (M,) -> (C,)."""
        return -np.log(scene_posterior @ self.prob)

    # ------------------------------------------------------------------ I/O
    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, scenes=np.array(self.scenes, dtype=str), n_windows=self.n_windows,
                            mean_prob=self.mean_prob, occurrence=self.occurrence, prob=self.prob, pooled=self.pooled,
                            config_json=np.array(json.dumps({"estimator": self.estimator, "threshold": self.threshold,
                                                             "alpha": self.alpha, "meta": self.meta})))
        return path

    @classmethod
    def load(cls, path: str | Path) -> "SceneEventMatrix":
        with np.load(path, allow_pickle=False) as z:
            cfg = json.loads(str(z["config_json"]))
            return cls([str(s) for s in z["scenes"]], z["n_windows"], z["mean_prob"], z["occurrence"], z["prob"],
                       z["pooled"], cfg["estimator"], cfg["threshold"], cfg["alpha"], cfg["meta"])

    def write_csv(self, path: str | Path, label_names: list[str], which: str = "prob") -> Path:
        """One row per AudioSet class, one column per scene (+ pooled for `prob`)."""
        values = getattr(self, which)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["index", "audioset_label", *self.scenes] + (["pooled"] if which == "prob" else []))
            for j, name in enumerate(label_names):
                row = [f"{v:.6g}" for v in values[:, j]] + ([f"{self.pooled[j]:.6g}"] if which == "prob" else [])
                w.writerow([j, name, *row])
        return path

    def top_events(self, label_names: list[str], k: int = 8, min_occurrence: float = 0.05) -> dict[str, list[dict]]:
        """Per scene: the events most typical of it (highest lift P(e|c) / P(e)) among those detected in at
        least `min_occurrence` of its windows."""
        out = {}
        for i, s in enumerate(self.scenes):
            cand = np.flatnonzero(self.occurrence[i] >= min_occurrence)
            lift = self.prob[i, cand] / self.pooled[cand]
            order = cand[np.argsort(-lift)][:k]
            out[s] = [{"label": label_names[j], "p": float(self.prob[i, j]), "lift": float(self.prob[i, j] /
                                                                                         self.pooled[j])}
                      for j in order]
        return out
