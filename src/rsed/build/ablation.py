"""Augmentation ablation: a recipe's detector rebuilt with other training sets for its main head, each calibrated over a
range of false-alarm budgets, and measured the way the frozen detectors are (`rsed build ablation --recipe strix_3.2`).

Arms (the main head's training set; every arm, the baseline included, is evaluated on the held-out mixtures without the
glass break clips heard as not breaking):
  base               the recipe's own training set (no review, no augmentation)
  review             the glass break review applied: the 77 clips heard as not breaking become negatives
  review_glass_like  review + the glass-like hard negatives (remix kind: no augmentation)
  remix              review + one more plain mixture of every hazard event and glass-like clip (the control for
                     "more mixtures": each arm below adds the same number of rows, augmented)
  pitch, rir, overlay, mic, all
                     review + one mixture of every event and glass-like clip with that augmentation (pitch: only glass
                     break, scream, dog bark and the glass-like clips; compare it with remix on those hazards)
  every              review + every kind of augmented and glass-like mixture
The baby crying head keeps the main head's set as negatives without its augmented windows (its positives are not
augmented: augmented negatives alone would teach "a room, a television or another microphone means no baby").

Budgets: false alarms per 24 h calibration day for each hazard (a calibration day admits whole false alarms only, so a
budget of n per day allows n false alarms in 24 h). The default operating point of the frozen detectors is 1.
Per arm and budget: the dataset evaluation of freeze (home: SINS test mixtures and false alarms; hospital-like:
held-out mixtures and CochlScene Val false alarms), the SINS test glass break recall per event source (FSD50K eval
clips have not been heard: about a third of them may not be breaking), and the user's labelled real-life recordings
(event recall within the delay limits; alert verdicts: the user's where one matches, else inferred from the
exhaustive labels), run from the cached features of the recipe's own
feature model. Results: research/benchmark_results/augmentation_ablation/<recipe>/results.json; every arm and budget
is cached under results/ablation/ and reused.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from ..hazards.augment import KINDS
from . import data
from .evaluate import LEVELS, delays
from .freeze import calibrate, prepare, write_bundle
from .recipe import Recipe
from .training_sets import ExtraPositives, HazardMixtures

OUT = Path("research/benchmark_results/augmentation_ablation")
WORK = Path("results/ablation")
BUDGETS_PER_DAY = (1, 2, 4, 8, 16, 32)
ARMS: dict[str, HazardMixtures] = {
    "base": HazardMixtures(),
    "review": HazardMixtures(glass_review=True),
    "review_glass_like": HazardMixtures(glass_review=True, glass_like=("remix",)),
    **{k: HazardMixtures(glass_review=True, augmented=(k,), glass_like=(k,)) for k in KINDS},
    "every": HazardMixtures(glass_review=True, augmented=KINDS, glass_like=KINDS),
}


def arm_recipe(base: Recipe, arm: str) -> Recipe:
    heads = []
    for h in base.heads:
        if isinstance(h.training, HazardMixtures):
            h = replace(h, training=ARMS[arm])
        elif isinstance(h.training, ExtraPositives):
            h = replace(h, training=replace(h.training, plain_negatives=True))
        heads.append(h)
    return replace(base, name=f"{base.name}_{arm}", title=f"{base.title} {arm}", heads=tuple(heads),
                   held_out_glass_review=True, description=f"augmentation ablation arm {arm} of {base.name}")


def glass_by_source(system, p, relabel: bool) -> dict:
    """Home site (SINS test): glass break recall (class-aware, no delay limit) per event source and level."""
    run = next(r for r in p.runs if r.protocol.name == "home")
    site = run.cals[run.protocol.device_index]
    out: dict = {}
    for g in run.data.groups:
        rows = np.flatnonzero(g.hazard == "glass_break")
        if not len(rows):
            continue
        d = delays(system, g.scored, site, relabel)["glass_break"]
        for i in rows:
            src = g.scored.hw.rows[i].event_source
            lv = next(n for n, b in LEVELS.items() if int(g.level[i]) in b)
            out.setdefault(src, {}).setdefault(lv, []).append(not math.isnan(d[i]))
    return {s: {lv: [float(np.mean(v)), len(v)] for lv, v in d.items()} for s, d in out.items()}


def alert_verdicts(store, model: str) -> dict:
    """Per site: alert episodes counted by verdict (all hazards and per hazard): the user's verdict where one matches
    the alert, else the one inferred from the exhaustive labels (rsed.reallife.verdicts: ok, other_class, bad)."""
    from collections import Counter

    from ..reallife.evaluate import ENVS, labelled_events, match_verdicts
    from ..reallife.verdicts import inferred
    out = {env: {"all": Counter(), "per_hazard": {}} for env in ENVS}
    for slug in store.slugs():
        lab, mf = store.labels_of(slug), store.model_file(slug, model)
        if lab is None or not mf.exists():
            continue
        m = json.loads(mf.read_text())
        events = labelled_events(lab, m)
        for env in ENVS:
            eps = m["episodes"][env]
            for e, v in zip(eps, match_verdicts(env, eps, lab["verdicts"], m.get("label_map", {}))):
                v = v or inferred(e, events)
                out[env]["all"][v] += 1
                for h in e["hazards"]:
                    out[env]["per_hazard"].setdefault(h, Counter())[v] += 1
    return {env: {"all": dict(d["all"]), "per_hazard": {h: dict(c) for h, c in sorted(d["per_hazard"].items())}}
            for env, d in out.items()}


def real_life(base: Recipe, bundle: Path, model: str) -> dict:
    """The labelled recordings through the bundle, from the base recipe's cached features (the arms share its
    feature model): event recall (rsed real-life eval) and alert verdicts; the per-recording documents are removed
    after the evaluation."""
    from ..detector import Detector
    from ..reallife.evaluate import evaluate
    from ..reallife.run import features
    from ..recordings import RecordingStore, model_document, write_json
    store, det = RecordingStore.named("real_life"), Detector.load(bundle)
    written = []
    try:
        for slug in store.slugs():
            if store.labels_of(slug) is None:
                continue
            main, extra = features(store, slug, det, base.name, extract=False)
            f = det.features(main, extra)
            starts = list(store.window_starts(slug, det.spec.window_seconds, det.spec.hop_seconds))
            doc = model_document(det, starts, {s: det.run(f, s) for s in det.spec.sites}, "pc")
            written.append(store.model_file(slug, model))
            write_json(written[-1], doc, indent=None)
        res = evaluate(store, model)
        verdicts = alert_verdicts(store, model)
    finally:  # the arms are not models of the review app
        for f in written:
            f.unlink(missing_ok=True)
    return {"event_recall": {env: e["event_recall"] for env, e in res["env"].items()}, "alert_verdicts": verdicts,
            "recordings": res["recordings"], "minutes": res["minutes"]}


def run(base: Recipe, arms: list[str], budgets: tuple[int, ...] = BUDGETS_PER_DAY, max_rss_mb: float = 9000) -> dict:
    from ..memguard import start_memory_guard
    start_memory_guard(max_rss_mb)
    results = {}
    for arm in arms:
        recipe = arm_recipe(base, arm)
        todo = [b for b in budgets if not (WORK / recipe.name / f"{b}_per_day.json").exists()]
        if todo:
            t0 = time.time()
            p = prepare(recipe)
            print(f"{recipe.name}: heads and scores ready ({time.time() - t0:.0f} s)", flush=True)
            for b in todo:
                r = replace(recipe, budget_per_hour=b / 24)
                system, res = calibrate(r, p)
                model = f"ablation_{recipe.name}_{b}"
                bundle = write_bundle(replace(r, name=model), p, system, res, WORK / "bundles")
                doc = {"arm": arm, "budget_per_day_per_hazard": b, "datasets": res,
                       "home_glass_break_by_source": glass_by_source(system, p, r.relabel_in_evaluation),
                       "real_life": real_life(base, bundle, model), "heads": p.head_report}
                (WORK / recipe.name).mkdir(parents=True, exist_ok=True)
                (WORK / recipe.name / f"{b}_per_day.json").write_text(json.dumps(doc, default=float) + "\n")
                print(f"{recipe.name} at {b} per day: done ({time.time() - t0:.0f} s)", flush=True)
            del p
        results[arm] = {b: json.loads((WORK / recipe.name / f"{b}_per_day.json").read_text()) for b in budgets}
    out = OUT / base.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps({"recipe": base.name, "budgets_per_day_per_hazard": list(budgets),
                                                  "arms": results}, indent=1, default=float) + "\n")
    return results


__all__ = ["ARMS", "BUDGETS_PER_DAY", "arm_recipe", "glass_by_source", "real_life", "run"]
