"""Supervised hazard head on per-window features (branch A).

The head replaces only the score source: "max sigmoid of the hazard's AudioSet classes" becomes "sigmoid of the head's
output for that hazard". Thresholds, k-of-n rules, site calibration and the benchmark stay as they are: `apply_head`
turns cached windows into windows whose "logits" are the head's outputs (one column per hazard) and `head_hazards`
points every hazard at its column, so the evaluation in hazard_eval runs unchanged.

Features: the 527 AudioSet logits of the window (already in every cache). Labels: a window is positive for a hazard
when it overlaps that hazard's event by at least `min_overlap` seconds; windows that touch an event less than that,
or an event of a hazard outside the head, are left out of training.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .hazard_eval import window_seconds
from .hazards import Hazard, canonical_key


@dataclass
class LinearHead:
    keys: list[str]
    mean: np.ndarray  # (D,)
    std: np.ndarray  # (D,)
    weight: np.ndarray  # (D, K)
    bias: np.ndarray  # (K,)
    feature: str = "audioset_logits"
    meta: dict | None = None

    def logits(self, x: np.ndarray, chunk: int = 65536) -> np.ndarray:
        out = np.empty((len(x), len(self.keys)), dtype=np.float32)
        for i in range(0, len(x), chunk):
            z = (x[i:i + chunk].astype(np.float32) - self.mean) / self.std
            out[i:i + chunk] = z @ self.weight + self.bias
        return out

    def save(self, path: str | Path) -> Path:
        import json
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, keys=np.array(self.keys), mean=self.mean, std=self.std, weight=self.weight, bias=self.bias,
                 feature=np.array(self.feature), meta_json=np.array(json.dumps(self.meta or {}, default=float)))
        return path

    @classmethod
    def load(cls, path: str | Path) -> "LinearHead":
        import json
        with np.load(path, allow_pickle=False) as z:
            return cls(list(z["keys"]), z["mean"], z["std"], z["weight"], z["bias"], str(z["feature"]),
                       json.loads(str(z["meta_json"])))


def window_labels(hw, keys: list[str], min_overlap: float = 0.2) -> tuple[np.ndarray, np.ndarray]:
    """(Y (W, K) uint8, use (W,) bool). Stream windows and background-only rows are negatives."""
    win = window_seconds(hw)
    col = {k: j for j, k in enumerate(keys)}
    y = np.zeros((len(hw.row), len(keys)), dtype=np.uint8)
    use = np.ones(len(hw.row), dtype=bool)
    key = np.array([canonical_key(r.hazard) if r.hazard else "" for r in hw.rows])[hw.row]
    on, off = hw.onset[hw.row], hw.offset[hw.row]
    has_event = key != ""
    ov = np.where(has_event, np.minimum(hw.start_s + win, off) - np.maximum(hw.start_s, on), -np.inf)
    for k, j in col.items():
        y[(key == k) & (ov >= min_overlap), j] = 1
    use[has_event & (ov > 0) & (ov < min_overlap)] = False  # touches the event: ambiguous
    use[has_event & (ov > 0) & ~np.isin(key, list(col))] = False  # an event of a hazard outside the head
    return y, use


def apply_head(hw, head: LinearHead):
    """Windows whose 'logits' are the head's outputs (column j = head.keys[j])."""
    return dataclasses.replace(hw, logits=head.logits(hw.logits).astype(np.float16))


def head_hazards(hazards: tuple[Hazard, ...], head: LinearHead) -> tuple[Hazard, ...]:
    """The hazards with their AudioSet classes replaced by their column of the head's output."""
    col = {k: j for j, k in enumerate(head.keys)}
    return tuple(dataclasses.replace(h, audioset=((col[h.key], h.key),), audioset_optional=(), context_gated=())
                 for h in hazards)


def train_linear_head(x: np.ndarray, y: np.ndarray, keys: list[str], x_val: np.ndarray | None = None,
                      y_val: np.ndarray | None = None, weight_decays=(0.0, 1e-4, 1e-3, 1e-2), epochs: int = 20,
                      batch: int = 4096, min_steps: int = 3000, lr: float = 1e-2, seed: int = 0,
                      device: str = "auto") -> tuple[LinearHead, dict]:
    """Multi-label logistic head (BCE, positives up-weighted per hazard). With a validation set the weight decay
    with the best mean validation average precision is kept; the returned head is refit on train (+ val)."""
    import torch
    from sklearn.metrics import average_precision_score
    dev = torch.device("cuda" if device == "auto" and torch.cuda.is_available() else ("cpu" if device == "auto" else device))
    mean = x.astype(np.float64).mean(0).astype(np.float32)
    std = (x.astype(np.float64).std(0) + 1e-3).astype(np.float32)

    def fit(xa, ya, wd):
        torch.manual_seed(seed)
        xt = torch.from_numpy((xa.astype(np.float32) - mean) / std)
        yt = torch.from_numpy(ya.astype(np.float32))
        pos = yt.sum(0)
        pw = ((len(yt) - pos) / pos.clamp(min=1)).clamp(max=200.0).to(dev)
        lin = torch.nn.Linear(xt.shape[1], len(keys)).to(dev)
        opt = torch.optim.AdamW(lin.parameters(), lr=lr, weight_decay=wd)
        loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pw)
        g = torch.Generator().manual_seed(seed)
        n_epochs = max(epochs, -(-min_steps // max(1, -(-len(xt) // batch))))  # enough optimiser steps on small sets
        for _ in range(n_epochs):
            for idx in torch.randperm(len(xt), generator=g).split(batch):
                opt.zero_grad()
                loss_fn(lin(xt[idx].to(dev)), yt[idx].to(dev)).backward()
                opt.step()
        return (lin.weight.detach().cpu().numpy().T.copy(), lin.bias.detach().cpu().numpy().copy())

    report = {"n_train": int(len(x)), "positives_train": {k: int(y[:, j].sum()) for j, k in enumerate(keys)}}
    best_wd = weight_decays[0]
    if x_val is not None:
        scores = {}
        for wd in weight_decays:
            w, b = fit(x, y, wd)
            z = ((x_val.astype(np.float32) - mean) / std) @ w + b
            aps = [average_precision_score(y_val[:, j], z[:, j]) for j in range(len(keys)) if y_val[:, j].any()]
            scores[wd] = float(np.mean(aps))
        best_wd = max(scores, key=scores.get)
        report.update({"val_mean_ap": scores, "weight_decay": best_wd, "n_val": int(len(x_val))})
        x, y = np.concatenate([x, x_val]), np.concatenate([y, y_val])
    w, b = fit(x, y, best_wd)
    report["weight_decay"] = best_wd
    return LinearHead(list(keys), mean, std, w, b, meta=report), report


def choose_sources(head: LinearHead, hazards: tuple[Hazard, ...], x_val: np.ndarray, y_val: np.ndarray) -> dict:
    """Per hazard, the score source with the higher validation average precision: "head" or "audioset" (max of the
    hazard's fixed AudioSet classes). A hazard without validation positives keeps "audioset"."""
    from sklearn.metrics import average_precision_score
    z = head.logits(x_val)
    out = {}
    for j, k in enumerate(head.keys):
        h = next(x for x in hazards if x.key == k)
        if not y_val[:, j].any():
            out[k] = {"source": "audioset", "ap_head": None, "ap_audioset": None}
            continue
        ap_h = float(average_precision_score(y_val[:, j], z[:, j]))
        ap_a = float(average_precision_score(y_val[:, j], x_val[:, list(h.indices)].max(1)))
        out[k] = {"source": "head" if ap_h > ap_a else "audioset", "ap_head": ap_h, "ap_audioset": ap_a}
    return out


def apply_hybrid(hw, head: LinearHead):
    """Windows with the 527 AudioSet logits followed by the head's outputs (columns 527 + j)."""
    return dataclasses.replace(hw, logits=np.concatenate([hw.logits, head.logits(hw.logits).astype(np.float16)], 1))


def hybrid_hazards(hazards: tuple[Hazard, ...], head: LinearHead, sources: dict) -> tuple[Hazard, ...]:
    """Hazards whose source is the head point at column 527 + j; the others keep their AudioSet classes."""
    col = {k: j for j, k in enumerate(head.keys)}
    return tuple(dataclasses.replace(h, audioset=((527 + col[h.key], h.key),), audioset_optional=(), context_gated=())
                 if sources.get(h.key, {}).get("source") == "head" else h for h in hazards)
