"""Recipe -> frozen detector bundle: heads, site calibration, relabelling thresholds, dataset evaluation.

    bundle = freeze(STRIX_32)     # src/rsed/metadata/detectors/strix_3.2/ + research/.../labelled_hazards/strix_3.2/
"""
from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

from ..detector import BUNDLES, DetectorSpec, HazardSpec, Site
from ..detector.features import FeatureLayout
from ..detector.sources import CalibratedOr, ContextHeadOutput, HeadOutput
from . import data, relabel
from .evaluate import Events, LEVELS, evaluate
from .heads import heads as train_heads
from .recipe import MERGED_EXPLOSION, SITES, Recipe
from .splits import HOSPITAL_DRAW, HOSPITAL_SCENES, N_DRAWS, DRAW_WINDOWS_PER_SCENE, calibration_clip, held, \
    is_calibration_user, user_of
from .system import Scored, System, stream_hours

RESULTS = Path("research/benchmark_results/labelled_hazards")
HEAD_FILES = {"main": "head_main.npz", "baby_cry": "head_baby_cry.npz", "adult_cry": "head_adult_cry.npz"}


def hazard_specs(recipe: Recipe) -> tuple[HazardSpec, ...]:
    def source(k):
        if k == "explosion":
            return CalibratedOr(tuple(n for n, _ in MERGED_EXPLOSION), tuple(c for _, c in MERGED_EXPLOSION))
        if k == "baby_cry":
            return HeadOutput("baby_cry", "baby_cry")
        if k == "adult_cry":
            return ContextHeadOutput("adult_cry", recipe.crying_context_windows, True)
        return HeadOutput("main", k)
    return tuple(HazardSpec(k, source(k), recipe.rule(k)) for k in recipe.hazards)


def calibration_draws(scored: Scored) -> list[Scored]:
    """Five 24 h hospital-like draws from the calibration users (6 h per scene, or all of a scene if fewer)."""
    scene = np.array([r.scene for r in scored.hw.rows])
    cal = np.array([calibration_clip(r) for r in scored.hw.rows])
    draws = []
    for seed in range(N_DRAWS):
        rng = np.random.default_rng(seed)
        rows = np.concatenate([rng.permutation(np.flatnonzero((scene == s) & cal))[:DRAW_WINDOWS_PER_SCENE]
                               for s in HOSPITAL_SCENES])
        keep = np.zeros(len(scored.hw.rows), bool)
        keep[rows] = True
        draws.append(scored.select_rows(keep))
    return draws


@dataclass
class Data:
    home_cal: Scored
    home_cal_held: Scored
    home_bg: Scored
    home_groups: list[Events]
    val: Scored
    cal_final: list[Scored]
    cal_held: list[Scored]
    held_groups: list[Events]  # TRAIN_MIX, baby_train, train: held-out event mixtures (held heads)


def load(recipe: Recipe, system: System, cache: data.FeatureCache, hd: dict) -> Data:
    fin, hld = hd["final"], hd["held"]
    merged = {name: "explosion" for name, _ in MERGED_EXPLOSION}
    as_hazard = lambda h: merged.get(h, h)  # noqa: E731  (events of a merged class count as the hazard)

    def events(scored, hazards):
        own = np.array([as_hazard(r.hazard) if as_hazard(r.hazard) in hazards else "" for r in scored.hw.rows], dtype=object)
        return Events(scored, own.astype(str), np.array([r.ebr for r in scored.hw.rows]))
    p = cache.part(data.SINS_PARTS["home_cal"])
    home_cal, home_cal_held = system.score(p, fin), system.score(p, hld)
    home_bg = system.score(cache.part(data.SINS_PARTS["home_bg"]), fin)
    mix = system.score(cache.part(data.SINS_PARTS["home_mix"]), fin)
    cry = system.score(cache.part("sins_test"), fin)
    home_groups = [events(mix, set(recipe.hazards)),
                   Events(cry, np.full(len(cry.hw.rows), "adult_cry"), np.array([r.ebr for r in cry.hw.rows]))]
    val = system.score(cache.part(data.VAL_STREAM), fin)
    cal = cache.part(data.TRAIN_STREAM)
    cal = cal.select_rows(np.array([r.scene in HOSPITAL_SCENES and is_calibration_user(user_of(r)) for r in cal.rows]))
    cal_final, cal_held = calibration_draws(system.score(cal, fin)), calibration_draws(system.score(cal, hld))
    del cal
    held_groups = []
    for pn, ks in ((data.TRAIN_MIX, set(recipe.hazards) - {"baby_cry", "adult_cry"}), ("baby_train", {"baby_cry"}),
                   ("train", {"adult_cry"})):
        q = cache.part(pn)
        q = q.select_rows(np.array([bool(r.hazard) and (held(user_of(r)) or held(r.event_clip)) for r in q.rows]))
        held_groups.append(events(system.score(q, hld), ks))
    return Data(home_cal, home_cal_held, home_bg, home_groups, val, cal_final, cal_held, held_groups)


def choose_relabelling(recipe: Recipe, system: System, d: Data) -> dict:
    """Theta of every relabelling rule on the held-out mixtures, with the held-out heads' thresholds."""
    sites = {"home": [system.calibrate(d.home_cal_held)], "hospital": [system.calibrate(c) for c in d.cal_held]}
    by_hazard = {}
    for g in d.held_groups:
        for k in set(g.hazard) - {""}:
            by_hazard[k] = g.scored.select_rows(np.array([r.hazard == k for r in g.scored.hw.rows]))
    return {f"{p.rename}_to_{p.to}": relabel.choose(system, p, by_hazard[p.rename], by_hazard[p.to], sites)
            for p in recipe.relabelling}


def freeze(recipe: Recipe, retrain: bool = False, bundle_root: Path = BUNDLES,
           results_root: Path = RESULTS, frozen: str | None = None) -> Path:
    from ..memguard import start_memory_guard
    start_memory_guard(8000)
    layout = FeatureLayout.load(recipe.feature_metadata)
    cache = data.FeatureCache(recipe.features_key, layout, recipe.window_features)
    hd, head_report = train_heads(recipe, cache, retrain)
    system = System(hazard_specs(recipe), recipe.fallback, recipe.budget_per_hour)
    d = load(recipe, system, cache, hd)
    chosen = choose_relabelling(recipe, system, d)
    system = System(system.hazards, system.fallback, system.budget_per_hour, relabel.rules(chosen, recipe.relabelling))
    home = system.calibrate(d.home_cal, "home", SITES["home"])
    val_draws = [system.calibrate(c, "hospital", SITES["hospital"]) for c in d.cal_final]
    held_draws = [system.calibrate(c) for c in d.cal_held]
    res = evaluate(system, home, d.home_groups, d.home_bg, held_draws, d.held_groups, val_draws, d.val,
                   recipe.relabel_in_evaluation)
    res["relabelling"] = chosen
    res["relabelling_in_evaluation"] = recipe.relabel_in_evaluation
    res["threshold_transfer"] = threshold_transfer(system, {"home": home, "hospital": val_draws[HOSPITAL_DRAW]}, d)
    # bundle
    out = bundle_root / recipe.name
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(recipe.feature_model, out / "features_int8.tflite")
    shutil.copyfile(recipe.feature_metadata, out / "features.json")
    for name, f in HEAD_FILES.items():
        hd["final"][name].save(out / f)
    n = len(recipe.hazards)
    spec = DetectorSpec(recipe.title, recipe.backbone, recipe.window_seconds, recipe.hop_seconds, "features_int8.tflite",
                        "features.json", HEAD_FILES, system.hazards, recipe.fallback, system.relabelling,
                        {"home": home, "hospital": val_draws[HOSPITAL_DRAW]}, recipe.budget_per_hour,
                        {"frozen": frozen or date.today().isoformat(), "recipe": recipe.name, "description": recipe.description,
                         "deployed": "PC only (not on the ESP32 yet)"})
    spec.save(out)
    fa = {"home": res["home_sins_test"][f"false_alarms_{n}_per_hour"],
          "hospital": res["hospital_like"][f"cochlscene_val_false_alarms_{n}_per_hour"]}
    (out / "evaluation.json").write_text(json.dumps({"false_alarms_per_hour": fa, "datasets": res, "heads": head_report},
                                                     indent=1, default=float) + "\n")
    rdir = results_root / recipe.name
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "results.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    (rdir / "README.md").write_text(readme(recipe, res, spec))
    return out


def threshold_transfer(system: System, sites: dict[str, Site], d: Data) -> dict:
    """False alarms of each site's thresholds on each background: what a quiet place's thresholds cost in a crowded
    one, and the other way round."""
    out = {}
    for name, site in sites.items():
        for bg, key in ((d.home_bg, "sins_test"), (d.val, "cochlscene_val_hospital_like")):
            n, h = system.false_alarms(bg, site), stream_hours(bg.hw)
            out.setdefault(f"{name}_thresholds", {})[key] = {"false_alarms": n, "hours": h, "per_hour": n / h}
    return out


def readme(recipe: Recipe, r: dict, spec: DetectorSpec) -> str:
    h, c = r["home_sins_test"], r["hospital_like"]
    n = len(spec.keys)
    p = lambda x: "-" if x is None else f"{x:.1%}"  # noqa: E731
    rel = ", ".join(f"{x.rename} -> {x.to} at {x.theta}" for x in spec.relabelling) or "none"
    dropped = [k for k, v in r["relabelling"].items() if v["theta"] is None]
    lines = [f"# {recipe.title}", "", f"Produced by `rsed build freeze --recipe {recipe.name}` ({spec.info['frozen']}). "
             f"{recipe.description[:1].upper() + recipe.description[1:]}. Bundle: `src/rsed/metadata/detectors/{recipe.name}/`. "
             f"Relabelling: {rel}" + (f" (not applied, no threshold passes: {', '.join(dropped)})" if dropped else "") + ". "
             + ("Decisions are counted after relabelling. " if r["relabelling_in_evaluation"] else
                "Decisions are counted before relabelling. ") + "CochlScene Test is not used.", "",
             "| | Quiet hospital (SINS test) | Crowded hospital (CochlScene held-out / Val) |", "|---|---|---|",
             f"| {n} classes, loud / mid / 0 dB | {' / '.join(p(h[f'pooled{n}']['aware'][l]['any']) for l in LEVELS)} | "
             f"{' / '.join(p(c[f'pooled{n}']['aware'][l]['any']) for l in LEVELS)} |",
             f"| False alarms ({n} classes) | {h[f'false_alarms_{n}']} in {h['hours']:.1f} h "
             f"({h[f'false_alarms_{n}_per_hour']:.2f} / h) | "
             f"{c[f'cochlscene_val_false_alarms_{n}']:.0f} in {c['val_hours']:.1f} h "
             f"({c[f'cochlscene_val_false_alarms_{n}_per_hour']:.2f} / h; "
             f"draws {c['false_alarm_draws']}) |", "",
             f"Recall at the loud level with a delay limit (pooled over the {n} classes):", "",
             "| | class-aware @5s / @10s / @any (median, max delay) | class-agnostic @5s / @10s / @any (median, max delay) |",
             "|---|---|---|"]
    for name, x in (("Quiet (SINS)", h), ("Crowded (CochlScene)", c)):
        cell = lambda q: (f"{p(q['5s'])} / {p(q['10s'])} / {p(q['any'])} "  # noqa: E731
                          f"({q['median_delay_s']:.1f} s, {q['max_delay_s']:.1f} s)")
        lines.append(f"| {name} | {cell(x[f'pooled{n}']['aware']['loud'])} | {cell(x[f'pooled{n}']['any']['loud'])} |")
    lines += ["", "Per class, loud / mid / 0 dB (no delay limit):", "", "| Class | Quiet | Crowded |", "|---|---|---|"]
    for k in spec.keys:
        lines.append(f"| {k} | {' / '.join(p(v) for v in h['per_hazard_loud_mid_0db'][k])} | "
                     f"{' / '.join(p(v) for v in c['per_hazard_loud_mid_0db'][k])} |")
    tt = r["threshold_transfer"]
    lines += ["", "False alarms per hour of each site's thresholds on each background:", "",
              "| Thresholds | SINS test (quiet) | CochlScene Val hospital-like (crowded) |", "|---|---|---|"]
    for name, row in tt.items():
        lines.append(f"| {name.replace('_thresholds', '')} | {row['sins_test']['per_hour']:.2f} | "
                     f"{row['cochlscene_val_hospital_like']['per_hour']:.2f} |")
    return "\n".join(lines) + "\n"
