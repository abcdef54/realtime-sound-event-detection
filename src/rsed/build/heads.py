"""The three heads of a detector, trained on the int8 features (as the board computes them).

main      7 outputs (HEAD_CLASSES) on the generation 2 hazard mixtures + N_BACKGROUND CochlScene Train background
          windows + the adult crying mixtures as negatives for every output
baby_cry  1 output: the main training set (all negatives) + the baby crying mixtures
adult_cry 1 output on [features_t, extra_t] with the mean over the last `crying_context_windows` windows appended:
          adult crying mixtures (positives), laughter mixtures, the other hazard mixtures (minus events whose clip is
          a reviewed crying clip) and the hospital-like background windows (negatives); weight decay chosen on the
          hold-out by average precision
Each head is trained twice: on everything ("final", the frozen one) and without the hold-out ("held", for the
held-out recall and the relabelling choice). Training is deterministic (seeded, the same data order).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from ..detector.head import LinearHead
from ..detector.sources import with_context
from ..hazards.mixtures import HazardWindows, MixRow
from . import data
from .recipe import HEAD_CLASSES, Recipe
from .splits import held, held_row, user_of
from .training import train_linear_head, window_labels

FEATURE = "blocks+selected_logits"
NAMES = ("main", "baby_cry", "adult_cry")
VARIANTS = ("final", "held")


def _held_mixture(r: dict) -> bool:
    """A crying / laughter / baby crying mixture whose user or event clip is held out."""
    return held(user_of(MixRow(**r))) or held(r["event_clip"])


def main_training_set(cache: data.FeatureCache) -> dict:
    keys = list(HEAD_CLASSES)
    mix, stream = data.manifest(data.TRAIN_MIX), data.manifest(data.TRAIN_STREAM)
    hwm = HazardWindows.load(data.CACHE / f"hazards_mn04_{data.TRAIN_MIX}.npz")
    y, use = window_labels(replace(hwm, logits=hwm.logits[:, :1], extra={}), keys)
    del hwm
    pick = data.background_sample(len(stream.row))
    val = np.r_[[held_row(mix.rows[i]) for i in mix.row[use]], [held(user_of(stream.rows[i])) for i in stream.row[pick]]]
    labels = np.concatenate([y[use], np.zeros((len(pick), len(keys)), np.uint8)])
    x_mix, _ = cache.windows(data.TRAIN_MIX)
    x_st, _ = cache.windows(data.TRAIN_STREAM, pick)
    rows, w, xc = cache.crying_part("train")  # adult crying: every window is a negative for every output
    vc = np.array([_held_mixture(r) for r in rows])[w["row"]]
    return {"x": np.concatenate([x_mix[use], x_st, xc]),
            "labels": np.concatenate([labels, np.zeros((len(xc), len(keys)), np.uint8)]),
            "val": np.concatenate([val.astype(bool), vc]), "keys": keys}


def train_main_and_baby(recipe: Recipe, cache: data.FeatureCache) -> tuple[dict, dict]:
    """{variant: {"main": head, "baby_cry": head}}, report."""
    d = main_training_set(cache)
    x, y, val = d["x"], d["labels"], d["val"]
    wd = recipe.head_weight_decay
    out = {v: {} for v in VARIANTS}
    for v, keep in (("final", np.ones(len(x), bool)), ("held", ~val)):
        out[v]["main"], _ = train_linear_head(x[keep], y[keep], d["keys"], weight_decays=(wd,), feature=FEATURE)
    rows, w, xb_new = cache.crying_part("baby_train")
    yb, use = data.crying_labels(w)
    vb = np.array([_held_mixture(r) for r in rows])[w["row"]]
    xb = np.concatenate([x, xb_new[use]])
    yb = np.concatenate([np.zeros(len(x), np.uint8), yb[use]])[:, None]
    vbb = np.concatenate([val, vb[use]])
    for v, keep in (("final", np.ones(len(xb), bool)), ("held", ~vbb)):
        out[v]["baby_cry"], _ = train_linear_head(xb[keep], yb[keep], ["baby_cry"], weight_decays=(wd,), feature=FEATURE)
    return out, {"weight_decay": wd, "windows_main": int(len(x)), "windows_baby_cry": int(len(xb))}


def crying_training_set(recipe: Recipe, cache: data.FeatureCache) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(x with context, y (W, 1), val) of the adult crying head."""
    blocks = []
    rows, w, x = cache.crying_part("train")
    y, use = data.crying_labels(w)
    blocks.append((x, cache.windows("train")[1], y, np.array([_held_mixture(r) for r in rows])[w["row"]], w["row"], use))
    rows, w, x = cache.crying_part("laughter_train")
    n = len(w["row"])
    blocks.append((x, cache.windows("laughter_train")[1], np.zeros(n, np.uint8),
                   np.array([_held_mixture(r) for r in rows])[w["row"]], w["row"], np.ones(n, bool)))
    review = data.reviewed_crying_clips()  # other hazards: every mixture except those of a crying clip
    hw = data.manifest(data.TRAIN_MIX)
    x, e = cache.windows(data.TRAIN_MIX)
    r = [hw.rows[i] for i in hw.row]
    keep = np.array([not (q.hazard and q.event_clip in review) for q in r])
    blocks.append((x, e, np.zeros(len(r), np.uint8), np.array([held_row(q) for q in r]), hw.row, keep))
    hw = data.manifest(data.TRAIN_STREAM)  # hospital-like background
    win = data.hospital_windows(hw)
    x, e = cache.windows(data.TRAIN_STREAM, win)
    blocks.append((x, e, np.zeros(len(win), np.uint8), np.array([held(user_of(hw.rows[i])) for i in hw.row[win]]),
                   hw.row[win], np.ones(len(win), bool)))
    xs, ys, vs = [], [], []
    for x, e, y, val, row, use in blocks:
        xs.append(with_context(np.hstack([x, e]), row, recipe.crying_context_windows)[use])
        ys.append(y[use])
        vs.append(val[use])
    return np.concatenate(xs), np.concatenate(ys)[:, None], np.concatenate(vs)


def train_crying(recipe: Recipe, cache: data.FeatureCache) -> tuple[dict, dict]:
    from sklearn.metrics import average_precision_score as ap
    x, y, val = crying_training_set(recipe, cache)
    final, rep = train_linear_head(x[~val], y[~val], ["adult_cry"], x[val], y[val],
                                   weight_decays=recipe.crying_weight_decays, feature=FEATURE)
    wd = rep["weight_decay"]
    held_head, _ = train_linear_head(x[~val], y[~val], ["adult_cry"], weight_decays=(wd,), feature=FEATURE)
    hold_out_ap = float(ap(y[val, 0], held_head.logits(x[val])[:, 0]))
    return {"final": final, "held": held_head}, {"weight_decay": wd, "hold_out_ap": hold_out_ap, "windows": int(len(x))}


def _inputs_key(recipe: Recipe) -> str:
    """Changes when the recipe's training settings or any input file changes (a stale cache is never reused)."""
    files = sorted(set(Path(p) for p in (
        [recipe.feature_metadata] + [recipe.window_features / f"feat_{p}.npz"
                                     for p in ("train", "laughter_train", "baby_train", data.TRAIN_MIX, data.TRAIN_STREAM)]
        + [data.CRYING / f"{p}{s}" for p in ("train", "laughter_train", "baby_train") for s in (".npz", "_rows.json")]
        + [data.CACHE / f"hazards_mn04_{p}.npz" for p in (data.TRAIN_MIX, data.TRAIN_STREAM)] + [data.CRYING_REVIEW])))
    doc = {"recipe": {k: (str(v) if isinstance(v, Path) else v) for k, v in asdict(recipe).items()
                      if k in ("features_key", "head_weight_decay", "crying_weight_decays", "crying_context_windows")},
           "files": [[str(f), f.stat().st_size, f.stat().st_mtime_ns] for f in files]}
    return hashlib.sha256(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()


def heads(recipe: Recipe, cache: data.FeatureCache, retrain: bool = False) -> tuple[dict, dict]:
    """{variant: {name: LinearHead}} and the training report; cached in <work_dir>/heads (reused only when the
    recipe's training settings and every input file are unchanged)."""
    d = recipe.work_dir / "heads"
    key = _inputs_key(recipe)
    report_file = d / "report.json"
    if not retrain and report_file.exists() and json.loads(report_file.read_text()).get("inputs_key") == key:
        return {v: {n: LinearHead.load(d / f"{n}_{v}.npz") for n in NAMES} for v in VARIANTS}, json.loads(report_file.read_text())
    out, rep_mb = train_main_and_baby(recipe, cache)
    cry, rep_c = train_crying(recipe, cache)
    for v in VARIANTS:
        out[v]["adult_cry"] = cry[v]
    d.mkdir(parents=True, exist_ok=True)
    for v in VARIANTS:
        for n, h in out[v].items():
            h.meta = {**(h.meta or {}), "recipe": recipe.name, "variant": v}
            h.save(d / f"{n}_{v}.npz")
    report = {"inputs_key": key, "main_and_baby_cry": rep_mb, "adult_cry": rep_c}
    report_file.write_text(json.dumps(report, indent=1) + "\n")
    return out, report
