"""The heads of a detector, trained on the int8 features (as the board computes them), as the recipe declares them.

Each head (recipe.HeadRecipe) is trained twice: "final" (the frozen one) and "held" (without the hold-out: for the
held-out recall and the relabelling choice). What it trains on is its training set (rsed.build.training_sets), how its
weight decay is set is its fit mode. Training is deterministic (seeded, the same data order). The heads are cached in
<work_dir>/heads and reused only while the recipe's heads and every file their training sets read are unchanged.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import MISSING, asdict, fields
from pathlib import Path

import numpy as np

from ..detector.head import LinearHead
from . import data
from .recipe import HeadRecipe, Recipe
from .training import train_linear_head
from .training_sets import TrainingData

FEATURE = "blocks+selected_logits"
VARIANTS = ("final", "held")


def fit(head: HeadRecipe, d: TrainingData) -> tuple[dict[str, LinearHead], dict]:
    """{"final": head, "held": head} and a report, by the head's fit mode."""
    x, y, val, keys = d.x, d.y, d.val, list(head.outputs)
    if head.fit == "fixed":
        wd = head.weight_decays[0]
        out = {v: train_linear_head(x[keep], y[keep], keys, weight_decays=(wd,), feature=FEATURE, hidden=head.hidden,
                                    seed=head.seed)[0]
               for v, keep in (("final", np.ones(len(x), bool)), ("held", ~val))}
        return out, {"weight_decay": wd, "windows": int(len(x)), "n_params": out["final"].n_params}
    from sklearn.metrics import average_precision_score as ap
    final, rep = train_linear_head(x[~val], y[~val], keys, x[val], y[val], weight_decays=head.weight_decays,
                                   feature=FEATURE, hidden=head.hidden, seed=head.seed)
    wd = rep["weight_decay"]
    held_head, _ = train_linear_head(x[~val], y[~val], keys, weight_decays=(wd,), feature=FEATURE, hidden=head.hidden,
                                     seed=head.seed)
    z = held_head.logits(x[val])
    hold_out_ap = float(np.mean([ap(y[val, j], z[:, j]) for j in range(len(keys)) if y[val, j].any()]))
    return {"final": final, "held": held_head}, {"weight_decay": wd, "hold_out_ap": hold_out_ap, "windows": int(len(x)),
                                                 "val_mean_ap": rep["val_mean_ap"], "n_params": final.n_params}


def _training_key(t) -> str | list:
    """A training set in the cache key: its class and the options that differ from their defaults (required fields
    are not in the key, as before options existed: a set with default options keeps its key and its cached heads)."""
    params = {f.name: getattr(t, f.name) for f in fields(t)
              if f.default is not MISSING and getattr(t, f.name) != f.default}
    return [type(t).__name__, params] if params else type(t).__name__


def _head_fields(h: HeadRecipe) -> dict:
    """A head recipe in the cache key; options added later are left out at their default, so heads trained before
    the option existed keep their key."""
    d = asdict(h)
    for name, default in (("context_stride", 1), ("hidden", ()), ("seed", 0)):
        if getattr(h, name) == default:
            del d[name]
    return d


def _inputs_key(recipe: Recipe, cache: data.FeatureCache) -> str:
    """Changes when the recipe's heads or any file their training sets read change (a stale cache is never reused)."""
    files = sorted({Path(recipe.feature_metadata), *(f for h in recipe.heads for f in h.training.inputs(cache))})
    doc = {"features_key": recipe.features_key, "heads": [{**_head_fields(h), "training": _training_key(h.training)}
                                                         for h in recipe.heads],
           "files": [[str(f), f.stat().st_size, f.stat().st_mtime_ns] for f in files]}
    return hashlib.sha256(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()


def train(recipe: Recipe, cache: data.FeatureCache) -> tuple[dict, dict]:
    """Trains every head in recipe order. A training set read by a later head is kept until that head is trained."""
    built: dict[str, TrainingData] = {}

    def of(name: str) -> TrainingData:
        if name not in built:
            h = recipe.head(name)
            built[name] = h.training.build(cache, h, of)
        return built[name]
    out, report = {v: {} for v in VARIANTS}, {}
    for i, h in enumerate(recipe.heads):
        heads_v, report[h.name] = fit(h, of(h.name))
        for v in VARIANTS:
            out[v][h.name] = heads_v[v]
        later = {u for g in recipe.heads[i + 1:] for u in g.training.uses()}
        for name in set(built) - later:
            del built[name]
    return out, report


def heads(recipe: Recipe, cache: data.FeatureCache, retrain: bool = False) -> tuple[dict, dict]:
    """{variant: {name: LinearHead}} and the training report, from the cache when it is up to date."""
    d = recipe.work_dir / "heads"
    key = _inputs_key(recipe, cache)
    report_file = d / "report.json"
    if not retrain and report_file.exists() and json.loads(report_file.read_text()).get("inputs_key") == key:
        return ({v: {h.name: LinearHead.load(d / f"{h.name}_{v}.npz") for h in recipe.heads} for v in VARIANTS},
                json.loads(report_file.read_text()))
    out, rep = train(recipe, cache)
    d.mkdir(parents=True, exist_ok=True)
    for v in VARIANTS:
        for n, h in out[v].items():
            h.meta = {**(h.meta or {}), "recipe": recipe.name, "variant": v}
            h.save(d / f"{n}_{v}.npz")
    report = {"inputs_key": key, **rep}
    report_file.write_text(json.dumps(report, indent=1) + "\n")
    return out, report
