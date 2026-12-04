"""A head on per-window features: standardise, then optional ReLU hidden layers, then one linear layer per output.
Saved as .npz (keys, mean, std, weight, bias, feature, meta, hidden_weight_<i> / hidden_bias_<i> per hidden layer);
trained by rsed.build.training."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class LinearHead:
    keys: list[str]
    mean: np.ndarray  # (D,)
    std: np.ndarray  # (D,)
    weight: np.ndarray  # (D, K)
    bias: np.ndarray  # (K,)
    feature: str = "audioset_logits"  # "+"-joined inputs: audioset_logits, blocks, clf1
    meta: dict | None = None
    hidden: tuple[tuple[np.ndarray, np.ndarray], ...] = ()  # ReLU layers (weight (D_in, H), bias (H,)), in order

    def logits(self, x: np.ndarray, chunk: int = 65536) -> np.ndarray:
        out = np.empty((len(x), len(self.keys)), dtype=np.float32)
        for i in range(0, len(x), chunk):
            z = (x[i:i + chunk].astype(np.float32) - self.mean) / self.std
            for w, b in self.hidden:
                z = np.maximum(z @ w + b, 0.0)
            out[i:i + chunk] = z @ self.weight + self.bias
        return out

    @property
    def n_params(self) -> int:
        return self.weight.size + self.bias.size + sum(w.size + b.size for w, b in self.hidden)

    def save(self, path: str | Path) -> Path:
        import json
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        hid = {f"hidden_{part}_{i}": a for i, (w, b) in enumerate(self.hidden) for part, a in (("weight", w), ("bias", b))}
        np.savez(path, keys=np.array(self.keys), mean=self.mean, std=self.std, weight=self.weight, bias=self.bias,
                 feature=np.array(self.feature), meta_json=np.array(json.dumps(self.meta or {}, default=float)), **hid)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "LinearHead":
        import json
        with np.load(path, allow_pickle=False) as z:
            n = sum(f.startswith("hidden_weight_") for f in z.files)
            hid = tuple((z[f"hidden_weight_{i}"], z[f"hidden_bias_{i}"]) for i in range(n))
            return cls(list(z["keys"]), z["mean"], z["std"], z["weight"], z["bias"], str(z["feature"]),
                       json.loads(str(z["meta_json"])), hid)
