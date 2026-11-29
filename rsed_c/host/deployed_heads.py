"""The deployed Generation 1 heads as one linear form (no TensorFlow needed).

  tyto  = Tyto 1 Refit   (MN02 backbone, refitted reduced head)
  strix = Strix 1 Folded (MN04 backbone, original head folded into the AudioSet projection)

Both reduce to  direct = h Wd^T + bd  and  supervised = h A + blocks B + c,
with h = hardswish(fc1(pooled)) and blocks = the pooled block features (b5, b11, b13, b15).
`reference` computes the outputs with the original formulas (LinearHead on [blocks, logits]).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from rsed.hazard_head import LinearHead
from rsed.models import EfficientATExtractor

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json"
REFIT_DIR = ROOT / "research/benchmark_results/labelled_hazards/strix_compact_heads"
DEPLOYED = {"tyto": ("mn02", "refit"), "strix": ("mn04", "folded")}


def deployed_head(model: str, method: str) -> dict:
    spec = json.loads(CONFIG.read_text())["models"][model]
    rules = spec["hazards"]
    tags = sorted({i for d in rules.values() for i in d["classes"] if i < 527})
    weak = [k for k, d in rules.items() if d["classes"][0] >= 527]
    full = LinearHead.load(CONFIG.parent / spec["head_file"])
    net = EfficientATExtractor.from_pretrained(model, device="cpu").net.eval()
    fc2 = net.classifier[5]
    W, b = fc2.weight.detach().double().numpy(), fc2.bias.detach().double().numpy()
    dim = len(full.mean) - 527
    cols = [list(full.keys).index(k) for k in weak]
    Wd, bd = W[tags], b[tags]
    head = {"net": net, "rules": rules, "tags": tags, "weak": weak, "dim": dim, "Wd": Wd, "bd": bd,
            "method": method, "full": full, "cols": cols}
    if method == "folded":
        coeff = full.weight[:, cols].astype(np.float64) / full.std[:, None].astype(np.float64)
        head |= {"A": W.T @ coeff[dim:], "B": coeff[:dim],
                 "c": full.bias[cols] - full.mean.astype(np.float64) @ coeff + b @ coeff[dim:]}
    else:
        tr = LinearHead.load(REFIT_DIR / f"{model}.npz")
        assert tr.meta["audioset_columns"] == tags and list(tr.keys) == list(full.keys) and tr.hidden_weight is None
        coeff = tr.weight[:, cols].astype(np.float64) / tr.std[:, None].astype(np.float64)
        head |= {"A": Wd.T @ coeff[dim:], "B": coeff[:dim],
                 "c": tr.bias[cols] - tr.mean.astype(np.float64) @ coeff + bd @ coeff[dim:], "refit": tr}
    return head


@torch.inference_mode()
def reference(head: dict, mels: np.ndarray) -> dict[str, np.ndarray]:
    """Original formulas in float32: the AudioSet logits and the stored LinearHead on [blocks, logits]."""
    net, tags, cols = head["net"], head["tags"], head["cols"]
    direct, sup = [], []
    for i in range(0, len(mels), 64):
        logits, feats = net(torch.from_numpy(mels[i:i + 64]).unsqueeze(1))
        logits = logits.numpy()
        blocks = torch.cat(feats["block_features"], 1).numpy()
        if head["method"] == "folded":
            s = head["full"].logits(np.column_stack([blocks, logits]))[:, cols]
        else:
            s = head["refit"].logits(np.column_stack([blocks, logits[:, tags]]))[:, cols]
        direct.append(logits[:, tags])
        sup.append(s)
    return {"direct": np.concatenate(direct), "supervised": np.concatenate(sup)}
