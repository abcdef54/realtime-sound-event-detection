"""Checks of a scene-event matrix.

asc_cross_validation   Does the matrix carry scene information at all? Naive-Bayes scene classification
                       of TUT ASC 2016 clips from their tagger outputs, official 4-fold setup (chance 1/15).
rare_context_eval      Does "rare in this scene" flag the TUT Rare 2017 events? AUC of event-present vs
                       background-only mixtures, per target class and per EBR, for:
                         target          max p of the mapped AudioSet classes (strict mapping)
                         target_x_ctx    target p x -log P(target | true background scene)
                         target_broad[_x_ctx]  the same with the broad mapping (related classes the
                                         tagger uses for these sounds, chosen from the AudioSet ontology)
                         novelty_global  max_j p_j x -log P(e_j)              (scene-agnostic rarity)
                         novelty_scene   max_j p_j x -log P(e_j | true scene)  (contextual rarity)
                       Scores are maxed over the windows of a mixture. The background scene is the
                       ground truth from the recipes (oracle context); scene posteriors from audio are a
                       later step.
                       Also tag hits: does the tagger actually tag the event? Fraction of event windows
                       (windows overlapping the annotated event) whose mapped p reaches a threshold, rank
                       of the mapped class, and how often background-only windows reach it.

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

# TUT Rare class -> AudioSet classes; strict = same choices as the AOB / ESC-50 mappings (evaluation/*_mapping.py)
RARE_TO_AUDIOSET = {
    "babycry": (23,),  # Baby cry, infant cry
    "glassbreak": (443,),  # Shatter
    "gunshot": (427, 428, 429, 430, 431),  # Gunshot, gunfire / Machine gun / Fusillade / Artillery fire / Cap gun
}
# broad = siblings in the AudioSet ontology that the tagger also uses for these sounds. "Chink, clink" and
# "Glass" are normal in cafe/restaurant, so the broad glass mapping relies on context to keep false alarms down.
RARE_TO_AUDIOSET_BROAD = {
    "babycry": (22, 23, 24),  # Crying, sobbing / Baby cry, infant cry / Whimper
    "glassbreak": (441, 442, 443, 469, 470),  # Glass / Chink, clink / Shatter / Smash, crash / Breaking
    # Explosion / gunshot classes 427-431 / Firecracker / Burst, pop / Boom / Bang
    "gunshot": (426, 427, 428, 429, 430, 431, 433, 434, 436, 466),
}
MAPPINGS = {"strict": RARE_TO_AUDIOSET, "broad": RARE_TO_AUDIOSET_BROAD}
RARE_SCORES = ("target", "target_x_ctx", "target_broad", "target_broad_x_ctx", "novelty_global", "novelty_scene")
TAG_THRESHOLDS = (0.1, 0.2, 0.5)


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
        ss = s_scene[m.bg_scene]
        for name, mapping in (("target", RARE_TO_AUDIOSET), ("target_broad", RARE_TO_AUDIOSET_BROAD)):
            tgt = list(mapping[m.target_class])
            out[name][i] = p[:, tgt].max()
            out[f"{name}_x_ctx"][i] = (p[:, tgt] * ss[tgt]).max()
        out["novelty_global"][i] = (p * s_global).max()
        out["novelty_scene"][i] = (p * ss).max()
    return out


def event_windows(table: WindowTable, i: int, m: Mixture) -> np.ndarray:
    """Indices of the windows of mixture `i` that overlap its annotated event."""
    w = np.flatnonzero(table.clip == i)
    s = table.start_s[w]
    return w[(s < m.offset) & (s + table.window_seconds > m.onset)]


def tag_hits(table: WindowTable, mixtures: list[Mixture], thresholds=TAG_THRESHOLDS, top_rising: int = 6) -> dict:
    """Does the tagger tag the event? Per class and mapping:
      hit@t        fraction of event mixtures whose mapped p reaches t in a window overlapping the event
      top1 / top5  ... where the best mapped class is ranked first / in the top 5 of all 527 classes
      bg_clip@t    fraction of background-only mixtures with any window reaching t
      bg_per_hour@t  background windows reaching t per hour of background audio
    plus the tags (p >= thresholds[1]) that rise most in event windows relative to background windows."""
    probs = table.probs()
    hop = float(table.meta.get("hop_seconds") or table.window_seconds)
    cls = np.array([m.target_class for m in mixtures])
    res = {"window_seconds": table.window_seconds, "thresholds": list(thresholds), "classes": {}}
    t_rise = thresholds[min(1, len(thresholds) - 1)]
    for c in CLASSES:
        idx = np.flatnonzero(cls == c)
        if not len(idx):
            continue
        pos = [(i, event_windows(table, i, mixtures[i])) for i in idx if mixtures[i].event_present]
        pos = [(i, w) for i, w in pos if len(w)]
        neg = [i for i in idx if not mixtures[i].event_present]
        neg_w = np.flatnonzero(np.isin(table.clip, neg))
        ebr = np.array([mixtures[i].ebr for i, _ in pos])
        entry = {"n_event": len(pos), "n_background": len(neg), "mappings": {}}
        for name, mapping in MAPPINGS.items():
            tgt = list(mapping[c])
            best, rank = np.zeros(len(pos)), np.zeros(len(pos), int)
            for k, (_, w) in enumerate(pos):
                pw = probs[w]
                j = int(np.argmax(pw[:, tgt].max(1)))
                best[k] = pw[j, tgt].max()
                rank[k] = int((pw[j] > best[k]).sum()) + 1
            neg_max = probs[neg_w][:, tgt].max(1)
            neg_clip = np.array([neg_max[table.clip[neg_w] == i].max() for i in neg]) if neg else np.zeros(0)
            bg_hours = len(neg_w) * hop / 3600
            entry["mappings"][name] = {
                "classes": tgt, "median_p": float(np.median(best)) if len(best) else math.nan,
                "top1": float(np.mean(rank == 1)), "top5": float(np.mean(rank <= 5)),
                "hit": {f"{t:g}": float(np.mean(best >= t)) for t in thresholds},
                "bg_clip": {f"{t:g}": float(np.mean(neg_clip >= t)) for t in thresholds},
                "bg_per_hour": {f"{t:g}": float((neg_max >= t).sum() / bg_hours) if bg_hours else math.nan
                                for t in thresholds},
                "hit_by_ebr": {f"{e:+g}dB": float(np.mean(best[ebr == e] >= t_rise)) for e in sorted(set(ebr))}}
        ev = np.array([probs[w].max(0) for _, w in pos])
        rise = (ev >= t_rise).mean(0) - (probs[neg_w] >= t_rise).mean(0)
        entry["rising_tags"] = [{"index": int(j), "event": float((ev[:, j] >= t_rise).mean()),
                                 "background": float((probs[neg_w, j] >= t_rise).mean())}
                                for j in np.argsort(-rise)[:top_rising]]
        res["classes"][c] = entry
    return res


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
    res["tag_hits"] = tag_hits(table, mixtures)
    return res


# ---------------------------------------------------------------------------- detection metrics
# Per class the mapping chosen on devtest: the broad mapping only helps glassbreak (AUC and tag hits);
# for babycry and gunshot it adds background false alarms and lowers AUC.
RARE_TO_AUDIOSET_SELECTED = {"babycry": RARE_TO_AUDIOSET["babycry"], "glassbreak": RARE_TO_AUDIOSET_BROAD["glassbreak"],
                             "gunshot": RARE_TO_AUDIOSET["gunshot"]}
DETECTION_SCORES = ("target", "target_x_ctx", "novelty_global", "novelty_scene")
FIXED_THRESHOLDS = (0.2, 0.5)


def window_scores(matrix: SceneEventMatrix, table: WindowTable, mixtures: list[Mixture]) -> dict[str, np.ndarray]:
    """(W,) per-window score of every DETECTION_SCORES method (target = selected mapping of the mixture's class)."""
    probs = table.probs()
    s_global = matrix.surprisal(None)
    s_scene = {s: matrix.surprisal(s) for s in matrix.scenes}
    out = {name: np.zeros(len(table.clip)) for name in DETECTION_SCORES}
    for i, m in enumerate(mixtures):
        w = np.flatnonzero(table.clip == i)
        p, ss = probs[w], s_scene[m.bg_scene]
        tgt = list(RARE_TO_AUDIOSET_SELECTED[m.target_class])
        out["target"][w] = p[:, tgt].max(1)
        out["target_x_ctx"][w] = (p[:, tgt] * ss[tgt]).max(1)
        out["novelty_global"][w] = (p * s_global).max(1)
        out["novelty_scene"][w] = (p * ss).max(1)
    return out


def _clip_event_scores(ws: np.ndarray, table: WindowTable, mixtures: list[Mixture], idx: np.ndarray):
    """For mixtures `idx`: (clip max, event-window max (-inf without event), background windows)."""
    clip = np.array([ws[table.clip == i].max() for i in idx])
    event = np.array([ws[event_windows(table, i, mixtures[i])].max() if mixtures[i].event_present
                      and len(event_windows(table, i, mixtures[i])) else -np.inf for i in idx])
    bg = ws[np.isin(table.clip, [i for i in idx if not mixtures[i].event_present])]
    return clip, event, bg


def detection_metrics(clip: np.ndarray, event: np.ndarray, y: np.ndarray, bg_windows: np.ndarray, thr: float,
                      bg_hours: float) -> dict:
    """Clip-level detection at threshold `thr`. An event mixture is a true positive only if a window
    overlapping the event reaches the threshold (an alarm elsewhere in the clip does not count); a
    background-only mixture is a false positive if any window reaches it."""
    tp = int((y & (event >= thr)).sum())
    fn = int(y.sum()) - tp
    fp = int((~y & (clip >= thr)).sum())
    tn = int((~y).sum()) - fp
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return {"threshold": float(thr), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "accuracy": (tp + tn) / len(y), "precision": prec, "recall": rec,
            "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
            "false_alarms_per_hour": float((bg_windows >= thr).sum() / bg_hours) if bg_hours else math.nan}


def _best_f1_threshold(clip, event, y, bg, bg_hours) -> float:
    cand = np.unique(np.concatenate([clip, event[np.isfinite(event)]]))
    if len(cand) > 2000:
        cand = np.unique(np.quantile(cand, np.linspace(0, 1, 2000)))
    f1 = [detection_metrics(clip, event, y, bg, t, bg_hours)["f1"] for t in cand]
    return float(cand[int(np.argmax(f1))])


def detection_eval(tune: tuple[SceneEventMatrix, WindowTable, list[Mixture]],
                   test: tuple[SceneEventMatrix, WindowTable, list[Mixture]],
                   fixed_thresholds=FIXED_THRESHOLDS) -> dict:
    """Accuracy / precision / recall / F1 / false alarms per hour on `test`, per class and score, with the
    threshold that maximises F1 on `tune` (e.g. devtest -> evaltest), plus fixed probability thresholds
    for the raw tagger score. Each set uses its own matrix (built without its backgrounds)."""
    sets = {}
    for key, (mat, table, mixtures) in (("tune", tune), ("test", test)):
        if [m.key for m in mixtures] != table.keys.tolist():
            raise ValueError(f"{key}: window table does not match the mixture list")
        hop = float(table.meta.get("hop_seconds") or table.window_seconds)
        sets[key] = (table, mixtures, window_scores(mat, table, mixtures), hop)
    res = {"window_seconds": test[1].window_seconds, "mapping": {c: list(v) for c, v in RARE_TO_AUDIOSET_SELECTED.items()},
           "classes": {}}
    for c in CLASSES:
        entry = {}
        for name in DETECTION_SCORES:
            per = {}
            for key, (table, mixtures, ws, hop) in sets.items():
                idx = np.array([i for i, m in enumerate(mixtures) if m.target_class == c])
                clip, event, bg = _clip_event_scores(ws[name], table, mixtures, idx)
                y = np.array([mixtures[i].event_present for i in idx])
                per[key] = (clip, event, y, bg, len(bg) * hop / 3600)
            thr = _best_f1_threshold(*per["tune"])
            entry[name] = {"dev_tuned": detection_metrics(*per["test"][:4], thr, per["test"][4])}
            if name == "target":
                for t in fixed_thresholds:
                    entry[name][f"p>={t:g}"] = detection_metrics(*per["test"][:4], t, per["test"][4])
        res["classes"][c] = entry
    keys = {(n, k) for e in res["classes"].values() for n, d in e.items() for k in d}
    res["macro"] = {n: {k: {m: float(np.mean([res["classes"][c][n][k][m] for c in res["classes"]]))
                            for m in ("accuracy", "precision", "recall", "f1", "false_alarms_per_hour")}
                        for kk, k in sorted(keys) if kk == n} for n in DETECTION_SCORES}
    return res
