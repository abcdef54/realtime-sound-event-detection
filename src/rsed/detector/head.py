"""A linear head on per-window features: standardise, then one linear layer. Saved as .npz (keys, mean,
std, weight, bias, feature, meta); trained by rsed.build.training."""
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

    def logits(self, x: np.ndarray, chunk: int = 65536) -> np.ndarray:
        if chunk < 1:
            raise ValueError("chunk must be positive")
        out = np.empty((len(x), len(self.keys)), dtype=np.float32)
        for i in range(0, len(x), chunk):
            z = (x[i:i + chunk].astype(np.float32) - self.mean) / self.std
            out[i:i + chunk] = z @ self.weight + self.bias
        return out

    @property
    def n_params(self) -> int:
        return self.weight.size + self.bias.size

    def save(self, path: str | Path) -> Path:
        import json
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:  # a file object: np.savez(path) would append .npz to a suffixless path
            np.savez(f, keys=np.array(self.keys), mean=self.mean, std=self.std, weight=self.weight, bias=self.bias,
                     feature=np.array(self.feature), meta_json=np.array(json.dumps(self.meta or {}, default=float)))
        return path

    @classmethod
    def load(cls, path: str | Path) -> "LinearHead":
        import json
        with np.load(path, allow_pickle=False) as z:
            return cls(list(z["keys"]), z["mean"], z["std"], z["weight"], z["bias"], str(z["feature"]),
                       json.loads(str(z["meta_json"])))
