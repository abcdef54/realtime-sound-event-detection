"""Strix's own head recipe on dymn20 embeddings, with MN04 under the same recipe as the control.

The trained network of teacher.py lost to Strix's linear heads on the same MN04 backbone, so its dymn20 result mixes
the listener with the head recipe. Here both backbones get the generation 3 recipe (rsed.build.recipe.
generation_3_heads / generation_3_hazards) on their FP32 feature vectors:
    mn04_linear    [MN04 pooled blocks b5 b11 b13 b15 | MN04's 29 Strix 3.6 logits]  (Strix's vector in FP32)
    dymn20_linear  [dymn20 pooled embedding | dymn20's 29 logits at the same AudioSet classes]
    main head      7 outputs (explosion, glass_break, scream, alarm, siren, fireworks, dog_bark), weight decay 0.1:
                   hazard mixtures + background windows + adult crying mixtures as negatives
    baby head      the main head's windows as negatives + baby crying mixtures, weight decay 0.1
    adult crying   [x_t, mean of the last 2 windows]: adult crying mixtures, laughter, hazard mixtures (minus those of
                   a reviewed crying clip), hospital-like background; weight decay by hold-out average precision
    explosion      calibrated OR of the backbone's own AudioSet logits (426, 436) and (432, 433), as Strix
Linear training as rsed.build.training.train_linear_head (standardised inputs, BCE with positives up-weighted up to
200x, AdamW lr 1e-2, batch 4096, >= 20 epochs and >= 3000 steps, seed 0), with the inputs kept in float16 on the GPU.
Each head is fitted twice: "held" without the hold-out (chooses the k-of-n rules on the held-out development
mixtures) and "final" on everything (the evaluated detector). The background is the study's background clips
(teacher.py: no calibration-draw clips), where Strix sampled windows of every CochlScene Train clip.
"""
from __future__ import annotations

import json
import time

import numpy as np

import teacher as T
from rsed.build import data
from rsed.build.splits import HOSPITAL_SCENES, held_row
from rsed.build.training import window_labels

MAIN = ("explosion", "glass_break", "scream", "alarm", "siren", "fireworks", "dog_bark")
ARMS = {"mn04_linear": "mn04", "dymn20_linear": "dymn20"}
VARIANTS = ("final", "held")
EXPLOSION_PARTS = ((426, 436), (432, 433))


def vectors(tagger: str, name: str):
    """(windows or None, (W, D) float16): the backbone's embedding followed by its 29 logits at Strix 3.6's classes."""
    if name == "real":
        z = np.load(T.tagger_file(tagger, "real"))
        emb, logits, hw = z["embedding"], z["logits"], None
    else:
        from rsed.hazards.mixtures import HazardWindows
        hw = HazardWindows.load(T.tagger_file(tagger, name))
        emb, logits = hw.extra.pop("embedding"), hw.logits
        hw.logits = np.zeros((len(hw.row), 1), np.float16)
    return hw, np.ascontiguousarray(np.hstack([emb, logits[:, T.strix_logit_columns()]]), dtype=np.float16)


def score_name(arm: str, variant: str) -> str:
    return arm if variant == "final" else f"{arm}_held"


class Linear:
    """Standardised logistic head: logits = ((x - mean) / std) @ w + b, x optionally with its 2-window context."""

    def __init__(self, mean, std, w, b, context: int):
        self.mean, self.std, self.w, self.b, self.context = mean, std, w, b, context

    def logits(self, x: np.ndarray, row: np.ndarray) -> np.ndarray:
        import torch
        xg = torch.from_numpy(x).cuda()
        prev = torch.from_numpy(previous_index(row)).cuda()
        m, s = (torch.from_numpy(v).cuda() for v in (self.mean, self.std))
        w, b = torch.from_numpy(self.w).cuda(), torch.from_numpy(self.b).cuda()
        out = []
        with torch.inference_mode():
            for a in range(0, len(x), 8192):
                idx = torch.arange(a, min(a + 8192, len(x)), device="cuda")
                out.append((((inputs(xg, prev, idx, self.context) - m) / s) @ w + b).cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, len(self.b)), np.float32)


def previous_index(row: np.ndarray) -> np.ndarray:
    """Index of the window before each window in its row (the window itself at the row's start)."""
    idx = np.arange(len(row))
    first = np.r_[True, row[1:] != row[:-1]] if len(row) else np.zeros(0, bool)
    return np.where(first, idx, idx - 1)


def inputs(xg, prev, idx, context: int):
    x = xg[idx].float()
    if context == 1:
        return x
    return torch_cat([x, (x + xg[prev[idx]].float()) / 2])


def torch_cat(parts):
    import torch
    return torch.cat(parts, 1)


def fit(x: np.ndarray, row: np.ndarray, sel: np.ndarray, y: np.ndarray, context: int, weight_decay: float,
        epochs: int = 20, batch: int = 4096, min_steps: int = 3000, lr: float = 1e-2, seed: int = 0) -> Linear:
    """train_linear_head on the windows `sel` of x (with context), the inputs staying float16 on the GPU."""
    import torch
    xg = torch.from_numpy(x).cuda()
    prev = torch.from_numpy(previous_index(row)).cuda()
    sel_t = torch.from_numpy(sel).cuda()
    d = x.shape[1] * context
    s1 = torch.zeros(d, dtype=torch.float64, device="cuda")
    s2 = torch.zeros(d, dtype=torch.float64, device="cuda")
    for a in range(0, len(sel), 16384):
        v = inputs(xg, prev, sel_t[a:a + 16384], context).double()
        s1 += v.sum(0)
        s2 += (v * v).sum(0)
    mean = s1 / len(sel)
    std = (torch.sqrt(torch.clamp(s2 / len(sel) - mean * mean, min=0)) + 1e-3).float()
    mean = mean.float()
    yt = torch.from_numpy(y.astype(np.float32)).cuda()
    pos = yt.sum(0)
    pw = ((len(yt) - pos) / pos.clamp(min=1)).clamp(max=200.0)
    torch.manual_seed(seed)
    lin = torch.nn.Linear(d, y.shape[1]).cuda()
    opt = torch.optim.AdamW(lin.parameters(), lr=lr, weight_decay=weight_decay)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pw)
    g = torch.Generator().manual_seed(seed)
    n_epochs = max(epochs, -(-min_steps // max(1, -(-len(sel) // batch))))
    for _ in range(n_epochs):
        for b in torch.randperm(len(sel), generator=g).split(batch):
            b = b.cuda()
            opt.zero_grad()
            loss_fn(lin((inputs(xg, prev, sel_t[b], context) - mean) / std), yt[b]).backward()
            opt.step()
    return Linear(mean.cpu().numpy(), std.cpu().numpy(), lin.weight.detach().T.contiguous().cpu().numpy(),
                  lin.bias.detach().cpu().numpy(), context)


def mean_ap(z: np.ndarray, y: np.ndarray) -> float:
    from sklearn.metrics import average_precision_score
    return float(np.mean([average_precision_score(y[:, j], z[:, j]) for j in range(y.shape[1]) if y[:, j].any()]))


def crying(name: str, hw) -> tuple[np.ndarray, np.ndarray]:
    """(y, use) of a crying-style part: overlap >= 0.2 s positive, touching by less ambiguous."""
    w = dict(row=hw.row, start_s=hw.start_s, onset=hw.onset, offset=hw.offset)
    return data.crying_labels(w)


def train_backbone(tagger: str) -> tuple[dict, dict]:
    """{variant: {head: Linear}} and a report, Strix's recipe on one backbone's feature vectors."""
    parts = {n: vectors(tagger, n) for n in ("train_mix", "train_bg", "dev_cry", "dev_laugh", "dev_baby")}
    base, offset = {}, 0
    for n, (hw, x) in parts.items():
        base[n] = offset
        offset += len(x)
    x = np.concatenate([parts[n][1] for n in parts])
    row = np.concatenate([parts[n][0].row.astype(np.int64) + 10 ** 6 * i for i, n in enumerate(parts)])
    held = np.concatenate([np.array([held_row(r) for r in parts[n][0].rows])[parts[n][0].row] for n in parts])

    def at(n, local):
        return base[n] + np.flatnonzero(local) if local.dtype == bool else base[n] + local

    # main head: hazard mixtures (window_labels), background windows, adult crying mixtures as negatives
    hw_mix = parts["train_mix"][0]
    y_mix, use = window_labels(hw_mix, list(MAIN))
    n_bg, n_cry = len(parts["train_bg"][1]), len(parts["dev_cry"][1])
    main_sel = np.r_[at("train_mix", use), at("train_bg", np.ones(n_bg, bool)), at("dev_cry", np.ones(n_cry, bool))]
    main_y = np.concatenate([y_mix[use], np.zeros((n_bg + n_cry, len(MAIN)), np.uint8)])
    # baby crying head: the main head's windows as negatives, baby crying mixtures as positives
    yb, ub = crying("dev_baby", parts["dev_baby"][0])
    baby_sel = np.r_[main_sel, at("dev_baby", ub)]
    baby_y = np.r_[np.zeros(len(main_sel), np.uint8), yb[ub]][:, None]
    # adult crying head (2-window context): crying, laughter, hazard mixtures minus reviewed crying clips,
    # hospital-like background
    yc, uc = crying("dev_cry", parts["dev_cry"][0])
    review = data.reviewed_crying_clips()
    keep_mix = np.array([not (r.hazard and r.event_clip in review) for r in hw_mix.rows])[hw_mix.row]
    hosp = np.array([r.scene in HOSPITAL_SCENES for r in parts["train_bg"][0].rows])[parts["train_bg"][0].row]
    n_laugh = len(parts["dev_laugh"][1])
    cry_sel = np.r_[at("dev_cry", uc), at("dev_laugh", np.ones(n_laugh, bool)), at("train_mix", keep_mix),
                    at("train_bg", hosp)]
    cry_y = np.r_[yc[uc], np.zeros(len(cry_sel) - int(uc.sum()), np.uint8)][:, None]
    heads = {v: {} for v in VARIANTS}
    report = {}
    for name, sel, y, ctx, wds in (("main", main_sel, main_y, 1, (0.1,)), ("baby_cry", baby_sel, baby_y, 1, (0.1,)),
                                   ("adult_cry", cry_sel, cry_y, 2, (0.0, 1e-4, 1e-3, 1e-2))):
        t0 = time.time()
        h = held[sel]
        wd, scores = wds[0], {}
        if len(wds) > 1:  # hold_out_ap: the weight decay with the best hold-out average precision
            for c in wds:
                head = fit(x, row, sel[~h], y[~h], ctx, c)
                scores[c] = mean_ap(head.logits(x[sel[h]], row[sel[h]]) if ctx == 1 else
                                    _context_logits(head, x, row, sel[h]), y[h])
            wd = max(scores, key=scores.get)
        heads["held"][name] = fit(x, row, sel[~h], y[~h], ctx, wd)
        heads["final"][name] = fit(x, row, sel, y, ctx, wd)
        report[name] = dict(windows=int(len(sel)), held=int(h.sum()), weight_decay=wd,
                            hold_out_mean_ap_by_weight_decay={str(k): v for k, v in scores.items()},
                            positives={k: int(y[:, j].sum()) for j, k in enumerate(MAIN if name == "main" else (name,))},
                            seconds=round(time.time() - t0, 1))
        print(tagger, name, report[name], flush=True)
    return heads, report


def _context_logits(head: Linear, x, row, sel) -> np.ndarray:
    """A context head's logits on selected windows, their context taken from the full arrays."""
    import torch
    xg = torch.from_numpy(x).cuda()
    prev = torch.from_numpy(previous_index(row)).cuda()
    m, s = torch.from_numpy(head.mean).cuda(), torch.from_numpy(head.std).cuda()
    w, b = torch.from_numpy(head.w).cuda(), torch.from_numpy(head.b).cuda()
    idx = torch.from_numpy(sel).cuda()
    out = []
    with torch.inference_mode():
        for a in range(0, len(sel), 8192):
            out.append((((inputs(xg, prev, idx[a:a + 8192], 2) - m) / s) @ w + b).cpu().numpy())
    return np.concatenate(out)


def raw_scores(heads: dict, tagger: str, x: np.ndarray, row: np.ndarray) -> np.ndarray:
    """(W, 9) raw sources in the Strix layout: explosion's two AudioSet parts, then each other hazard's logit."""
    cols = T.strix_logit_columns()
    blocks = T.EMBEDDING_DIMS[tagger]
    logit = {c: x[:, blocks + cols.index(c)].astype(np.float32) for c in (426, 436, 432, 433)}
    main = heads["main"].logits(x, row)
    out = [np.maximum(logit[426], logit[436]), np.maximum(logit[432], logit[433])]
    for k in T.KEYS[1:]:
        if k in MAIN:
            out.append(main[:, MAIN.index(k)])
        elif k == "baby_cry":
            out.append(heads["baby_cry"].logits(x, row)[:, 0])
        else:
            out.append(heads["adult_cry"].logits(x, row)[:, 0])
    return np.column_stack(out).astype(np.float32)


def run() -> None:
    import torch
    from rsed.memguard import start_memory_guard
    start_memory_guard(7000)
    log = {}
    for arm, tagger in ARMS.items():
        heads, log[arm] = train_backbone(tagger)
        torch.cuda.empty_cache()
        for name in T.SCORED_PARTS:
            if name == "real_reset10":
                continue
            hw, x = vectors(tagger, name)
            if name == "real":
                with np.load(T.tagger_file(tagger, "real")) as z:
                    index = json.loads(str(z["index"]))
                row = np.zeros(len(x), np.int64)
                for i, slug in enumerate(sorted(index)):
                    a, b = index[slug]
                    row[a:b] = i
            else:
                row = hw.row
            for variant in VARIANTS:
                path = T.score_file(score_name(arm, variant), name)
                path.parent.mkdir(parents=True, exist_ok=True)
                extra = {"index": json.dumps(index)} if name == "real" else {}
                np.savez(path, raw=raw_scores(heads[variant], tagger, x, row), row=row, **extra)
            print(f"scored {name} for {arm}", flush=True)
        torch.cuda.empty_cache()
    T.save_json(T.WORK / "linear_log.json", log)
