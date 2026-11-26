"""Is P(event | scene) estimated well enough to say "e is rare in scene c"? Held-out checks on normal,
scene-labelled audio; the matrix (and its scene-agnostic `pooled` rate) is built from the training
clips only, test windows overlapping annotated recording errors are dropped like training windows.

  false alarms    fraction of held-out normal windows with a detected event (p >= tau) that the true
                  scene's row calls rare:
                    unseen      zero training windows of that scene detected the event (the estimate is
                                then only the smoothing prior, ~pooled / n_c)
                    never_seen  zero training windows of any scene detected it
                    P<q         P(e | c) < q  (scene)   /  P(e) < q  (global, scene-agnostic)
                  Also per hour of audio (windows tile the audio every `hop` seconds).
  out_of_place    windows of scene a scored with the novelty score max_j p_j * -log P(e_j | c) under
                  their own row (c = a, negatives) vs another scene's row (c = b, positives): AUC per
                  (a, b). ~0.5 means rows a and b are interchangeable for that audio.
  loglik          held-out Bernoulli log-likelihood (nats / window, summed over the 527 events) of the
                  observations under P(. | true scene) vs under pooled P(.), for several alpha. A positive
                  gain means the scene rows generalise beyond the training recordings.
  reliability     matrix entries binned by predicted P(e | c); held-out occurrence rate per bin.
  learning_curve  (CV only) the summary numbers with matrices from 1, 2 or 3 training folds: if they
                  still move at 3 folds, more scene-labelled audio would help.
"""
from __future__ import annotations

import itertools

import numpy as np
from sklearn.metrics import roc_auc_score

from ..datasets.tut_asc2016 import AscClip
from .evaluate import error_free_windows
from .matrix import SceneEventMatrix
from .windows import WindowTable

FLAG_LEVELS = (1e-3, 1e-2, 5e-2)
ALPHAS = (0.1, 1.0, 10.0, 100.0)
BIN_EDGES = (0.0, 1e-3, 3e-3, 1e-2, 3e-2, 0.1, 0.3, 1.0)


def _novelty(probs: np.ndarray, mat: SceneEventMatrix) -> np.ndarray:
    """(W, C) -> (W, M): max_j p_j * -log P(e_j | c) for every scene row c."""
    return np.stack([(probs * -np.log(mat.prob[i])).max(1) for i in range(len(mat.scenes))], 1)


def _bernoulli_ll(x: np.ndarray, p: np.ndarray) -> np.ndarray:
    return (x * np.log(p) + (1.0 - x) * np.log1p(-p)).sum(1)


class _Windows:
    """Window probabilities with their scene index and error mask, shared by all splits."""

    def __init__(self, table: WindowTable, clips: list[AscClip], scenes: list[str], drop_error_windows: bool):
        self.table, self.scenes = table, scenes
        self.probs = table.probs()
        self.scene = np.array([scenes.index(clips[c].scene) for c in table.clip])
        self.ok = error_free_windows(table, clips) if drop_error_windows else np.ones(len(table.clip), bool)

    def select(self, clip_mask: np.ndarray) -> np.ndarray:
        return np.flatnonzero(clip_mask[self.table.clip] & self.ok)

    def fit(self, w: np.ndarray, **kwargs) -> SceneEventMatrix:
        return SceneEventMatrix.build(self.probs[w], self.scene[w], self.scenes, **kwargs)


def _score_split(win: _Windows, train: np.ndarray, test: np.ndarray, *, threshold: float, alpha: float,
                 estimator: str, alphas=ALPHAS) -> dict:
    """Per-window results on the test windows of one split (matrix fitted on the training clips)."""
    wtr, wte = win.select(train), win.select(test)
    mat = win.fit(wtr, estimator=estimator, threshold=threshold, alpha=alpha)
    p, s = win.probs[wte], win.scene[wte]
    det = p >= threshold
    count = np.rint(mat.occurrence * mat.n_windows[:, None])  # training windows of each scene detecting e
    unseen = det & (count[s] == 0)
    unseen_pairs = np.zeros_like(mat.prob)
    np.add.at(unseen_pairs, s, unseen)
    m = len(win.scenes)
    pos = np.zeros_like(mat.prob)
    np.add.at(pos, s, det)
    x = mat.observe(p)
    ll = {}
    for a in alphas:
        ma = mat if a == alpha else win.fit(wtr, estimator=estimator, threshold=threshold, alpha=a)
        ll[a] = (_bernoulli_ll(x, ma.prob[s]), _bernoulli_ll(x, np.broadcast_to(ma.pooled, x.shape)))
    return {"scene": s, "unseen": unseen.any(1), "never_seen": (det & (count.sum(0) == 0)).any(1),
            "flag": {q: (det & (mat.prob[s] < q)).any(1) for q in FLAG_LEVELS},
            "flag_global": {q: (det & (mat.pooled < q)).any(1) for q in FLAG_LEVELS},
            "unseen_pairs": unseen_pairs, "novelty": _novelty(p, mat), "ll": ll,
            "rel": (mat.prob.ravel(), (count == 0).ravel(), pos.ravel(),
                    np.repeat(np.bincount(s, minlength=m), mat.prob.shape[1]).astype(float)),
            "n_train_windows": len(wtr)}


def _rates(flags: np.ndarray, s: np.ndarray, scenes: list[str], per_hour: float, per_scene: bool) -> dict:
    out = {"rate": float(flags.mean()), "per_hour": float(flags.mean() * per_hour)}
    if per_scene:
        out["per_scene"] = {sc: float(flags[s == i].mean()) for i, sc in enumerate(scenes) if (s == i).any()}
    return out


def _summarize(parts: list[dict], scenes: list[str], hop_seconds: float, *, detail: bool = True) -> dict:
    cat = lambda f: np.concatenate([f(p) for p in parts])  # noqa: E731
    s = cat(lambda p: p["scene"])
    per_hour = 3600.0 / hop_seconds
    fa = {"unseen": _rates(cat(lambda p: p["unseen"]), s, scenes, per_hour, detail),
          "never_seen": _rates(cat(lambda p: p["never_seen"]), s, scenes, per_hour, False)}
    for q in FLAG_LEVELS:
        fa[f"scene_p<{q:g}"] = _rates(cat(lambda p: p["flag"][q]), s, scenes, per_hour, detail)
        fa[f"global_p<{q:g}"] = _rates(cat(lambda p: p["flag_global"][q]), s, scenes, per_hour, False)

    nov = cat(lambda p: p["novelty"])
    m = len(scenes)
    auc = np.full((m, m), np.nan)
    for a in range(m):
        neg = nov[s == a, a]
        if not len(neg):
            continue
        for b in range(m):
            if b != a:
                auc[a, b] = roc_auc_score(np.r_[np.zeros(len(neg)), np.ones(len(neg))], np.r_[neg, nov[s == a, b]])
    off = ~np.eye(m, dtype=bool)
    ooo = {"macro_auc": float(np.nanmean(auc[off]))}

    ll = {}
    for a in parts[0]["ll"]:
        sc, pooled = cat(lambda p: p["ll"][a][0]), cat(lambda p: p["ll"][a][1])
        ll[f"{a:g}"] = {"scene": float(sc.mean()), "pooled": float(pooled.mean()), "gain": float((sc - pooled).mean()),
                        "windows_better": float((sc > pooled).mean())}
    res = {"n_test_windows": int(len(s)), "hop_seconds": hop_seconds,
           "n_train_windows": float(np.mean([p["n_train_windows"] for p in parts])),
           "false_alarms": fa, "out_of_place": ooo, "loglik": ll}
    if not detail:
        return res

    ooo["per_true_scene"] = {sc: float(np.nanmean(auc[i][off[i]])) for i, sc in enumerate(scenes)}
    ooo["auc"] = [[None if np.isnan(v) else float(v) for v in row] for row in auc]
    pairs = sorted(((float(auc[a, b]), scenes[a], scenes[b]) for a in range(m) for b in range(m) if a != b
                    and not np.isnan(auc[a, b])))
    ooo["hardest"], ooo["easiest"] = pairs[:8], pairs[::-1][:8]

    up = sum(p["unseen_pairs"] for p in parts)
    top = np.argsort(-up, axis=None)[:15]
    fa["unseen"]["top_pairs"] = [{"scene": scenes[i // up.shape[1]], "event": int(i % up.shape[1]),
                                  "windows": int(up.flat[i])} for i in top if up.flat[i] > 0]

    pred, zero, pos, n = (np.concatenate([p["rel"][k] for p in parts]) for k in range(4))
    bins = []
    for name, sel in [("count 0", zero)] + [
            (f"[{lo:g}, {hi:g})", ~zero & (pred >= lo) & (pred < hi)) for lo, hi in zip(BIN_EDGES[:-1], BIN_EDGES[1:])]:
        if sel.any() and n[sel].sum():
            bins.append({"bin": name, "entries": int(sel.sum()), "mean_pred": float(pred[sel].mean()),
                         "heldout_rate": float(pos[sel].sum() / n[sel].sum()), "heldout_detections": int(pos[sel].sum())})
    res["reliability"] = bins
    return res


def _kw(kwargs: dict) -> tuple[dict, bool]:
    kw = dict(kwargs)
    drop = kw.pop("drop_error_windows", True)
    return {"threshold": kw.pop("threshold", 0.2), "alpha": kw.pop("alpha", 1.0),
            "estimator": kw.pop("estimator", "occurrence"), **kw}, drop


def quality_cv(table: WindowTable, clips: list[AscClip], scenes: list[str], *, learning_curve: bool = True,
               **kwargs) -> dict:
    """Official 4-fold CV on TUT ASC 2016 dev (folds never split a recording)."""
    kw, drop = _kw(kwargs)
    win = _Windows(table, clips, scenes, drop)
    folds = np.array([c.fold for c in clips])
    ks = sorted(set(folds) - {-1})
    hop = float(table.meta.get("hop_seconds") or table.window_seconds)
    res = _summarize([_score_split(win, (folds != k) & (folds != -1), folds == k, **kw) for k in ks], scenes, hop)
    res |= {"setup": f"TUT ASC 2016 dev, {len(ks)}-fold CV", **{k: v for k, v in kw.items()}}
    if learning_curve:
        curve = {}
        for r in range(1, len(ks)):
            parts = [_score_split(win, np.isin(folds, tr), folds == k, alphas=(kw["alpha"],), **kw)
                     for k in ks for tr in itertools.combinations([f for f in ks if f != k], r)]
            curve[r] = _summarize(parts, scenes, hop, detail=False)
        res["learning_curve"] = curve
    return res


def quality_holdout(train_table: WindowTable, train_clips: list[AscClip], test_table: WindowTable,
                    test_clips: list[AscClip], scenes: list[str], *, setup: str = "", **kwargs) -> dict:
    """Matrix from all of `train`, evaluated on `test` (e.g. TUT ASC 2016 dev -> eval)."""
    kw, drop = _kw(kwargs)
    table = WindowTable.concat([train_table, test_table])
    n = len(train_clips)
    is_train = np.arange(n + len(test_clips)) < n
    win = _Windows(table, list(train_clips) + list(test_clips), scenes, drop)
    hop = float(table.meta.get("hop_seconds") or table.window_seconds)
    return _summarize([_score_split(win, is_train, ~is_train, **kw)], scenes, hop) | {"setup": setup, **kw}
