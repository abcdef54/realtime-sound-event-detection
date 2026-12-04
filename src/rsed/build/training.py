"""Training of the linear heads, and the window labels they train on.

Labels: a window is positive for a hazard when it overlaps that hazard's event by at least `min_overlap` seconds;
windows that touch an event less than that, or an event of a hazard outside the head, are left out of training.
"""
from __future__ import annotations

import numpy as np

from ..detector.head import LinearHead
from ..hazards import canonical_key


def window_labels(hw, keys: list[str], min_overlap: float = 0.2) -> tuple[np.ndarray, np.ndarray]:
    """(Y (W, K) uint8, use (W,) bool). Stream windows and background-only rows are negatives."""
    win = float(hw.meta["window_seconds"])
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


def train_linear_head(x: np.ndarray, y: np.ndarray, keys: list[str], x_val: np.ndarray | None = None,
                      y_val: np.ndarray | None = None, weight_decays=(0.0, 1e-4, 1e-3, 1e-2), epochs: int = 20,
                      batch: int = 4096, min_steps: int = 3000, lr: float = 1e-2, seed: int = 0,
                      device: str = "auto", hidden: tuple[int, ...] = (), feature: str = "audioset_logits"
                      ) -> tuple[LinearHead, dict]:
    """Multi-label logistic head (BCE, positives up-weighted per hazard), with ReLU hidden layers of the given widths
    when `hidden` names any (learning rate / 3). With a validation set the weight decay with the best mean validation
    average precision is kept; the returned head is refit on train (+ val)."""
    import torch
    from sklearn.metrics import average_precision_score
    dev = torch.device("cuda" if device == "auto" and torch.cuda.is_available() else ("cpu" if device == "auto" else device))
    mean = x.astype(np.float64).mean(0).astype(np.float32)
    std = (x.astype(np.float64).std(0) + 1e-3).astype(np.float32)

    def fit(xa, ya, wd):
        xt = torch.from_numpy((xa.astype(np.float32) - mean) / std)
        yt = torch.from_numpy(ya.astype(np.float32))
        pos = yt.sum(0)
        pw = ((len(yt) - pos) / pos.clamp(min=1)).clamp(max=200.0).to(dev)
        torch.manual_seed(seed)
        widths = (xt.shape[1], *hidden)
        layers = [m for a, b in zip(widths, widths[1:]) for m in (torch.nn.Linear(a, b), torch.nn.ReLU())]
        lin = (torch.nn.Linear(xt.shape[1], len(keys)) if not hidden else
               torch.nn.Sequential(*layers, torch.nn.Linear(widths[-1], len(keys)))).to(dev)
        opt = torch.optim.AdamW(lin.parameters(), lr=lr if not hidden else lr / 3, weight_decay=wd)
        loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pw)
        g = torch.Generator().manual_seed(seed)
        n_epochs = max(epochs, -(-min_steps // max(1, -(-len(xt) // batch))))  # enough optimiser steps on small sets
        for _ in range(n_epochs):
            for idx in torch.randperm(len(xt), generator=g).split(batch):
                opt.zero_grad()
                loss_fn(lin(xt[idx].to(dev)), yt[idx].to(dev)).backward()
                opt.step()
        def arrays(m):
            return m.weight.detach().cpu().numpy().T.copy(), m.bias.detach().cpu().numpy().copy()
        last = lin if not hidden else lin[-1]
        return arrays(last), tuple(arrays(lin[2 * i]) for i in range(len(hidden)))

    def make(params, meta=None):
        (w, b), hid = params
        return LinearHead(list(keys), mean, std, w, b, feature, meta, hid)

    report = {"n_train": int(len(x)), "positives_train": {k: int(y[:, j].sum()) for j, k in enumerate(keys)},
              "feature": feature, "hidden": list(hidden) or 0}  # 0: a linear head (as written before layers were listed)
    best_wd = weight_decays[0]
    if x_val is not None:
        scores = {}
        for wd in weight_decays:
            z = make(fit(x, y, wd)).logits(x_val)
            aps = [average_precision_score(y_val[:, j], z[:, j]) for j in range(len(keys)) if y_val[:, j].any()]
            scores[wd] = float(np.mean(aps))
        best_wd = max(scores, key=scores.get)
        report.update({"val_mean_ap": scores, "weight_decay": best_wd, "n_val": int(len(x_val))})
        x, y = np.concatenate([x, x_val]), np.concatenate([y, y_val])
    report["weight_decay"] = best_wd
    head = make(fit(x, y, best_wd), report)
    report["n_params"] = head.n_params
    return head, report
