"""Checks of a scene-event matrix.

asc_cross_validation   Does the matrix carry scene information at all? Naive-Bayes scene classification
                       of TUT ASC 2016 clips from their tagger outputs, official 4-fold setup (chance 1/15).
rare_context_eval      Does "rare in this scene" flag the TUT Rare 2017 events? AUC of event-present vs
                       background-only mixtures, per target class and per EBR, for:
                         target          max p of the mapped AudioSet classes (context-free reference)
                         target_x_ctx    target p x -log P(target | true background scene)
                         novelty_global  max_j p_j x -log P(e_j)              (scene-agnostic rarity)
                         novelty_scene   max_j p_j x -log P(e_j | true scene)  (contextual rarity)
                       Scores are maxed over the windows of a mixture. The background scene is the
                       ground truth from the recipes (oracle context); scene posteriors from audio are a
                       later step.

Leakage: TUT Rare backgrounds were cut from TUT ASC 2016 recordings (`Mixture.bg_recording`). The
matrix used for a TUT Rare split must not contain those recordings: `exclude_recordings` drops them.
"""
from __future__ import annotations

import math

import numpy as np
from sklearn.metrics import roc_auc_score

from ..datasets.tut_asc2016 import AscClip
from ..datasets.tut_rare2017 import CLASSES, Mixture
from .matrix import SceneEventMatrix
from .windows import WindowTable

# TUT Rare class -> AudioSet classes; same choices as the AOB / ESC-50 mappings (evaluation/*_mapping.py)
RARE_TO_AUDIOSET = {
    "babycry": (23,),  # Baby cry, infant cry
    "glassbreak": (443,),  # Shatter ("Glass" also covers clinking glasses)
    "gunshot": (427, 428, 429, 430, 431),  # Gunshot, gunfire / Machine gun / Fusillade / Artillery fire / Cap gun
}
RARE_SCORES = ("target", "target_x_ctx", "novelty_global", "novelty_scene")


def error_free_windows(table: WindowTable, clips: list[AscClip]) -> np.ndarray:
    """(W,) bool: False for windows overlapping an annotated error region of their clip."""
    win = table.window_seconds
    ok = np.ones(len(table.clip), bool)
    for w, (c, s) in enumerate(zip(table.clip, table.start_s)):
        ok[w] = not any(a < s + win and b > s for a, b in clips[c].errors)
    return ok


def exclude_recordings(clips: list[AscClip], recordings: set[str]) -> np.ndarray:
    """(N,) bool clip mask: True for clips whose recording is not in `recordings`."""
    return np.array([c.recording not in recordings for c in clips], bool)


def background_key(m: Mixture) -> str:
    """Key (`AscClip.key`) of the TUT ASC 2016 clip a mixture background was cut from."""
    return f"{'eval' if m.split == 'evaltest' else 'dev'}/{m.bg_file.split('/')[-1]}"


def check_background_scenes(mixtures: list[Mixture], asc_clips: list[AscClip]) -> dict:
    """Match every mixture background with the ASC clip it was cut from (same split, same file) and
    compare the scene labels. Verifies the file correspondence used for leakage exclusion."""
    by_key = {c.key: c.scene for c in asc_clips}
    checked = mismatched = 0
    examples = []
    for m in mixtures:
        key = background_key(m)
        if key in by_key:
            checked += 1
            if by_key[key] != m.bg_scene:
                mismatched += 1
                examples.append((m.key, m.bg_file, m.bg_scene, by_key[key]))
    return {"checked": checked, "mismatched": mismatched, "examples": examples[:5]}


def background_recordings(mixtures: list[Mixture], asc_clips: list[AscClip]) -> set[str]:
    """Recordings (`AscClip.recording`) the mixture backgrounds come from. Via the ASC clip when it is
    known (eval clips are renamed segments, so their recording is only in evaluate.txt); otherwise
    from the background file name (exact for development backgrounds)."""
    rec = {c.key: c.recording for c in asc_clips}
    return {rec.get(background_key(m), m.bg_recording) for m in mixtures}


def build_matrix(table: WindowTable, clips: list[AscClip], scenes: list[str], clip_mask: np.ndarray | None = None,
                 *, drop_error_windows: bool = True, **kwargs) -> SceneEventMatrix:
    keep = np.ones(len(table.clip), bool) if clip_mask is None else clip_mask[table.clip]
    n_err = 0
    if drop_error_windows:
        ok = error_free_windows(table, clips)
        n_err = int((keep & ~ok).sum())
        keep &= ok
    scene_idx = np.array([scenes.index(clips[c].scene) for c in table.clip[keep]])
    meta = {"tagger": table.meta.get("tagger"), "window_seconds": table.window_seconds,
            "hop_seconds": table.meta.get("hop_seconds"), "n_clips": int(len(np.unique(table.clip[keep]))),
            "n_windows": int(keep.sum()), "dropped_error_windows": n_err}
    return SceneEventMatrix.build(table.probs()[keep], scene_idx, scenes, meta=meta, **kwargs)


def asc_cross_validation(table: WindowTable, clips: list[AscClip], scenes: list[str], **kwargs) -> dict:
    """Official 4-fold CV on TUT ASC 2016 dev: matrix from the training folds, clip-level naive-Bayes
    scene decision (sum of window log-likelihoods) on the test fold."""
    folds = np.array([c.fold for c in clips])
    truth = np.array([scenes.index(c.scene) for c in clips])
    probs = table.probs()
    ok = error_free_windows(table, clips) if kwargs.get("drop_error_windows", True) else np.ones(len(table.clip), bool)
    pred = np.full(len(clips), -1)
    per_fold = {}
    for k in sorted(set(folds) - {-1}):
        mat = build_matrix(table, clips, scenes, folds != k, **kwargs)
        ll = mat.scene_loglik(probs)
        test = np.flatnonzero(folds == k)
        for c in test:
            mine = table.clip == c
            use = mine & ok if (mine & ok).any() else mine  # error windows are dropped from test clips too
            pred[c] = int(np.argmax(ll[use].sum(0)))
        per_fold[int(k)] = float(np.mean(pred[test] == truth[test]))
    done = pred >= 0
    conf = np.zeros((len(scenes), len(scenes)), int)
    np.add.at(conf, (truth[done], pred[done]), 1)
    per_scene = {s: float(conf[i, i] / max(conf[i].sum(), 1)) for i, s in enumerate(scenes)}
    return {"accuracy": float(np.mean(pred[done] == truth[done])), "per_fold": per_fold, "per_scene": per_scene,
            "confusion": conf.tolist(), "scenes": scenes, "chance": 1.0 / len(scenes)}


def rare_scores(matrix: SceneEventMatrix, table: WindowTable, mixtures: list[Mixture]) -> dict[str, np.ndarray]:
    """(N,) clip scores of every method in RARE_SCORES."""
    probs = table.probs()
    s_global = matrix.surprisal(None)
    s_scene = {s: matrix.surprisal(s) for s in matrix.scenes}
    out = {name: np.zeros(len(mixtures)) for name in RARE_SCORES}
    for i, m in enumerate(mixtures):
        p = probs[table.clip == i]  # (k, C)
        tgt = list(RARE_TO_AUDIOSET[m.target_class])
        ss = s_scene[m.bg_scene]
        out["target"][i] = p[:, tgt].max()
        out["target_x_ctx"][i] = (p[:, tgt] * ss[tgt]).max()
        out["novelty_global"][i] = (p * s_global).max()
        out["novelty_scene"][i] = (p * ss).max()
    return out


def _auc(y: np.ndarray, s: np.ndarray) -> float:
    return float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else math.nan


def rare_context_eval(matrix: SceneEventMatrix, table: WindowTable, mixtures: list[Mixture]) -> dict:
    if [m.key for m in mixtures] != table.keys.tolist():
        raise ValueError("window table does not match the mixture list")
    scores = rare_scores(matrix, table, mixtures)
    y = np.array([m.event_present for m in mixtures], int)
    cls = np.array([m.target_class for m in mixtures])
    ebr = np.array([m.ebr for m in mixtures])
    res: dict = {"n_mixtures": len(mixtures), "classes": {}}
    for c in CLASSES:
        sel = cls == c
        entry = {"n": int(sel.sum()), "n_event": int(y[sel].sum()), "auc": {}, "auc_by_ebr": {}}
        for name, s in scores.items():
            entry["auc"][name] = _auc(y[sel], s[sel])
            for e in sorted({v for v in ebr[sel & (y == 1)]}):
                m = sel & ((y == 0) | (ebr == e))
                entry["auc_by_ebr"].setdefault(f"{e:+g}dB", {})[name] = _auc(y[m], s[m])
        res["classes"][c] = entry
    res["mean_auc"] = {name: float(np.nanmean([res["classes"][c]["auc"][name] for c in CLASSES]))
                       for name in scores}
    return res
