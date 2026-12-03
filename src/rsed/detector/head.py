"""A linear head on per-window features: standardise, then one linear layer (optionally a ReLU hidden layer) per
output. Saved as .npz (keys, mean, std, weight, bias, feature, meta); trained by rsed.build.training."""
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
    hidden_weight: np.ndarray | None = None  # (D, H): optional hidden layer (ReLU) -> weight is (H, K)
    hidden_bias: np.ndarray | None = None

    def logits(self, x: np.ndarray, chunk: int = 65536) -> np.ndarray:
        out = np.empty((len(x), len(self.keys)), dtype=np.float32)
        for i in range(0, len(x), chunk):
            z = (x[i:i + chunk].astype(np.float32) - self.mean) / self.std
            if self.hidden_weight is not None:
                z = np.maximum(z @ self.hidden_weight + self.hidden_bias, 0.0)
            out[i:i + chunk] = z @ self.weight + self.bias
        return out

    @property
    def n_params(self) -> int:
        n = self.weight.size + self.bias.size
        return n + (0 if self.hidden_weight is None else self.hidden_weight.size + self.hidden_bias.size)

    def save(self, path: str | Path) -> Path:
        import json
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        hid = {} if self.hidden_weight is None else {"hidden_weight": self.hidden_weight, "hidden_bias": self.hidden_bias}
        np.savez(path, keys=np.array(self.keys), mean=self.mean, std=self.std, weight=self.weight, bias=self.bias,
                 feature=np.array(self.feature), meta_json=np.array(json.dumps(self.meta or {}, default=float)), **hid)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "LinearHead":
        import json
        with np.load(path, allow_pickle=False) as z:
            hid = (z["hidden_weight"], z["hidden_bias"]) if "hidden_weight" in z.files else (None, None)
            return cls(list(z["keys"]), z["mean"], z["std"], z["weight"], z["bias"], str(z["feature"]),
                       json.loads(str(z["meta_json"])), *hid)
