"""Recipe -> frozen detector bundle: heads, site calibration, relabelling thresholds, dataset evaluation.

    bundle = freeze(STRIX_32)     # src/rsed/metadata/detectors/strix_3.2/ + research/.../labelled_hazards/strix_3.2/results.json

The heads, hazards, sites and relabelling protocols all come from the recipe; every site is a strategy
(rsed.build.sites), every head's training set too (rsed.build.training_sets).
"""
from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

from ..detector import BUNDLES, DetectorSpec
from ..detector.features import FeatureLayout
from . import data, relabel
from .evaluate import Events
from .heads import heads as train_heads
from .recipe import Recipe
from .sites import BuildContext, SiteRun, held_out_events
from .system import System, stream_hours

RESULTS = Path("research/benchmark_results/labelled_hazards")


def system_of(recipe: Recipe, relabelling=()) -> System:
    return System(recipe.hazards, recipe.fallback, recipe.budget_per_hour, tuple(relabelling))


def choose_relabelling(recipe: Recipe, system: System, held_events: list[Events], runs: list[SiteRun]) -> dict:
    """Theta of every relabelling rule on the held-out mixtures, with every site's held-out calibrations."""
    sites = {r.protocol.name: r.held_cals for r in runs}
    by_hazard = {}
    for g in held_events:
        for k in set(g.hazard) - {""}:
            by_hazard[k] = g.scored.select_rows(np.array([r.hazard == k for r in g.scored.hw.rows]))
    return {f"{p.rename}_to_{p.to}": relabel.choose(system, p, by_hazard[p.rename], by_hazard[p.to], sites)
            for p in recipe.relabelling}


def threshold_transfer(system: System, runs: list[SiteRun]) -> dict:
    """False alarms of each site's thresholds on each site's background: what a quiet place's thresholds cost in a
    crowded one, and the other way round."""
    out = {}
    for r in runs:
        for b in runs:
            bg = b.protocol.background(b.data)
            n, h = system.false_alarms(bg, r.device), stream_hours(bg.hw)
            out.setdefault(f"{r.protocol.name}_thresholds", {})[b.protocol.background_key] = \
                {"false_alarms": n, "hours": h, "per_hour": n / h}
    return out


@dataclass
class Prepared:
    """What a recipe's calibration reads, independent of its false-alarm budget: trained heads and scored site data."""
    cache: data.FeatureCache
    heads: dict  # {variant: {head name: LinearHead}}
    head_report: dict
    ctx: BuildContext
    runs: list[SiteRun]
    held_events: list[Events]


def prepare(recipe: Recipe, retrain: bool = False) -> Prepared:
    """Trains (or loads) the heads and scores every site's data and the held-out mixtures."""
    cache = data.FeatureCache(recipe.features_key, FeatureLayout.load(recipe.feature_metadata), recipe.window_features)
    hd, head_report = train_heads(recipe, cache, retrain)
    system = system_of(recipe)
    ctx = BuildContext(system, cache, hd["final"], hd["held"])
    runs = [SiteRun(s, s.load(ctx)) for s in recipe.sites]
    not_events = frozenset(data.not_glass_clips()) if recipe.held_out_glass_review else frozenset()
    return Prepared(cache, hd, head_report, ctx, runs, held_out_events(ctx, recipe.held_out_parts, not_events))


def calibrate(recipe: Recipe, p: Prepared) -> tuple[System, dict]:
    """The site calibrations at the recipe's budget (p.runs keep them), the relabelling thresholds chosen with them,
    and the dataset evaluation: (system with its relabelling rules, results)."""
    system = system_of(recipe)
    for r in p.runs:  # calibration does not depend on relabelling
        r.held_cals = r.protocol.held_out(system, r.data)
    chosen = choose_relabelling(recipe, system, p.held_events, p.runs)
    system = system_of(recipe, relabel.rules(chosen, recipe.relabelling))
    for r in p.runs:
        r.cals = r.protocol.calibrate(system, r.data)
    res = {r.protocol.result_key: r.protocol.evaluate(system, r.data, r.cals, r.held_cals, p.held_events,
                                                      recipe.relabel_in_evaluation) for r in p.runs}
    res["relabelling"] = chosen
    res["relabelling_in_evaluation"] = recipe.relabel_in_evaluation
    res["threshold_transfer"] = threshold_transfer(system, p.runs)
    return system, res


def write_bundle(recipe: Recipe, p: Prepared, system: System, res: dict, bundle_root: Path = BUNDLES,
                 frozen: str | None = None) -> Path:
    out = bundle_root / recipe.name
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(recipe.feature_model, out / "features_int8.tflite")
    shutil.copyfile(recipe.feature_metadata, out / "features.json")
    head_files = {h.name: h.file for h in recipe.heads}
    for name, f in head_files.items():
        p.heads["final"][name].save(out / f)
    spec = DetectorSpec(recipe.title, recipe.backbone, recipe.window_seconds, recipe.hop_seconds, "features_int8.tflite",
                        "features.json", head_files, system.hazards, recipe.fallback, system.relabelling,
                        {r.protocol.name: r.device for r in p.runs}, recipe.budget_per_hour,
                        {"frozen": frozen or date.today().isoformat(), "recipe": recipe.name, "description": recipe.description})
    spec.save(out)
    n = len(recipe.hazards)
    fa = {r.protocol.name: r.protocol.false_alarms_per_hour(res[r.protocol.result_key], n) for r in p.runs}
    doc = {"false_alarms_per_hour": fa, "datasets": res, "heads": p.head_report}
    (out / "evaluation.json").write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return out


def freeze(recipe: Recipe, retrain: bool = False, bundle_root: Path = BUNDLES,
           results_root: Path = RESULTS, frozen: str | None = None) -> Path:
    from ..memguard import start_memory_guard
    start_memory_guard(8000)
    p = prepare(recipe, retrain)
    system, res = calibrate(recipe, p)
    out = write_bundle(recipe, p, system, res, bundle_root, frozen)
    rdir = results_root / recipe.name
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "results.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    return out
