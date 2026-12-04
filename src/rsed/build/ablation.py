"""Ablation studies: a recipe's detector rebuilt in several ways (arms), each calibrated over a range of false-alarm
budgets, and measured the way the frozen detectors are (`rsed build ablation --study augmentation --recipe strix_3.3`).

Study "augmentation": the main head's training set (every arm, the baseline included, is evaluated on the held-out
mixtures without the glass break clips heard as not breaking):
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

Study "adult_cry_context": how much audio the adult crying head hears (windows of 2 s, 1 s apart: a mean over k
consecutive windows spans k + 1 s; windows 2 s apart do not overlap). Only that head and its source change:
  2s                 no context (the window's feature vector)
  3s                 the recipe itself: the window and the mean of it and the window before (its heads are reused)
  4s, 5s, 6s         the mean over 3, 4, 5 consecutive windows
  4s_2win, 6s_3win   the mean over 2, 3 windows 2 s apart (t, t - 2 s, t - 4 s)

Study "head_architecture": every head (main, baby crying, adult crying) with ReLU hidden layers before its output
layer. Apart from "linear", every head's weight decay is chosen by hold-out average precision over TUNED_DECAYS, so a
layered head is not held to the decay chosen for the linear one:
  linear             the recipe itself (its heads are reused)
  linear_tuned       linear heads, weight decay chosen as for the layered heads
  h64, h256          one hidden layer of 64 / 256
  h128_32            two: 128, 32
  h256_64_16         three: 256, 64, 16
  <arm>_s1, _s2      the same with training seeds 1 and 2 (layered heads depend on their initialisation)

Study "head_weight_decay": the linear heads, one fixed weight decay each, set on the named heads (0.1 is the decay
the hold-out average precision chose for Tyto's linear heads in "head_architecture"):
  linear             the recipe itself (its heads are reused)
  main_wd0.1         the main head with weight decay 0.1
  baby_wd0.1         the baby crying head with weight decay 0.1
  both_wd<d>         both, at each decay d of DECAY_SWEEP (the recipe itself where it already uses d)

Budgets: false alarms per 24 h calibration day for each hazard (a calibration day admits whole false alarms only: a
budget of n per day allows n false alarms in the calibration day, see budget_per_hour). The default operating point of
the frozen detectors is 1.
Per arm and budget: the dataset evaluation of freeze (home: SINS test mixtures and false alarms; hospital-like:
held-out mixtures and CochlScene Val false alarms), each hazard's recall within the delay limits and its median delay
per level, the false-alarm episodes of each hazard on those backgrounds, how
often the crying-like decisions fire on baby crying, adult crying and scream events (before and after relabelling),
the SINS test glass break recall per event source (FSD50K eval clips have not been heard: about a third of them may not
be breaking), and the user's labelled real-life recordings (event recall within the delay limits; alert verdicts: the
user's where one matches, else inferred from the exhaustive labels, and inferred only, the same rule for every arm),
run from the cached features of the recipe's own feature model. Results: <study out>/<recipe>/results.json and one
table of the headline numbers of every recipe run (results.csv); every arm and budget is cached under <study work>/
(with per-recording real-life counts, for paired bootstraps) and reused.
A study with `cochl_test` is also measured on CochlScene Test (cochlscene_test; cached as <b>_cochl_test.json): its
hospital-like clips were never trained or calibrated on.
"""
from __future__ import annotations

import json
import math
import time
from collections import Counter
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Callable, Mapping

import numpy as np

from ..detector import HazardSpec, episode_starts
from ..detector.sources import ContextHeadOutput, HeadOutput
from ..hazards.augment import KINDS
from . import data
from .evaluate import LEVELS, Events, _recall_with_delays, collect, delays, mean_dicts, summarise
from .freeze import Prepared, calibrate, prepare, write_bundle
from .recipe import Recipe
from .sites import RecordedSite
from .system import System, stream_hours
from .training_sets import ExtraPositives, HazardMixtures

BUDGETS_PER_DAY = (1, 2, 4, 8, 16, 32)
ARMS: dict[str, HazardMixtures] = {
    "base": HazardMixtures(),
    "review": HazardMixtures(glass_review=True),
    "review_glass_like": HazardMixtures(glass_review=True, glass_like=("remix",)),
    **{k: HazardMixtures(glass_review=True, augmented=(k,), glass_like=(k,)) for k in KINDS},
    "every": HazardMixtures(glass_review=True, augmented=KINDS, glass_like=KINDS),
}
CRYING_EVENTS = ("baby_cry", "adult_cry", "scream")  # events whose labels the crying-like decisions compete for
CRYING_LIKE = ("scream", "baby_cry", "adult_cry", "dog_bark")


def budget_per_hour(per_day: int) -> float:
    """The recipe budget that admits `per_day` false alarms in a calibration day: half a false alarm more, since the
    home calibration day is 23.97 h long (per_day / 24 would admit one fewer there). 1 per day gives the frozen
    detectors' 0.0625 per hour."""
    return (per_day + 0.5) / 24


def arm_recipe(base: Recipe, arm: str) -> Recipe:
    """An augmentation arm: the main head trained on ARMS[arm]."""
    heads = []
    for h in base.heads:
        if isinstance(h.training, HazardMixtures):
            h = replace(h, training=ARMS[arm])
        elif isinstance(h.training, ExtraPositives):
            h = replace(h, training=replace(h.training, plain_negatives=True))
        heads.append(h)
    return replace(base, name=f"{base.name}_{arm}", title=f"{base.title} {arm}", heads=tuple(heads),
                   held_out_glass_review=True, description=f"augmentation ablation arm {arm} of {base.name}")


def crying_context(base: Recipe, windows: int, stride: int = 1, head: str = "adult_cry") -> Recipe:
    """The recipe with the given context for one head (and the hazard reading it); (2, 1) is the recipe's own."""
    h = replace(base.head(head), context_windows=windows, context_stride=stride)
    if (windows, stride) == (base.head(head).context_windows, base.head(head).context_stride):
        return base
    source = ContextHeadOutput(head, windows, stride) if windows > 1 else HeadOutput(head, h.outputs[0])
    span = base.window_seconds + (windows - 1) * stride * base.hop_seconds  # seconds of audio the head hears
    arm = f"{span:g}s" + (f"_{windows}win" if stride > 1 else "")
    return replace(base, name=f"{base.name}_{head}_{arm}", title=f"{base.title} {head} {arm}",
                   heads=tuple(h if g.name == head else g for g in base.heads),
                   hazards=tuple(HazardSpec(z.key, source, z.rule) if head in z.source.heads() else z
                                 for z in base.hazards),
                   description=f"{base.name} with {head} on a {arm} context")


TUNED_DECAYS = (0.0, 1e-4, 1e-3, 1e-2, 1e-1, 0.3, 1.0)  # up to 1: layered heads still gained at 0.1
LAYERS = {"linear_tuned": (), "h64": (64,), "h256": (256,), "h128_32": (128, 32), "h256_64_16": (256, 64, 16)}


def head_architecture(base: Recipe, arm: str, seed: int = 0) -> Recipe:
    """The recipe with every head of the arm's hidden layers (LAYERS), its weight decay chosen by hold-out average
    precision over TUNED_DECAYS; "linear" is the recipe itself."""
    if arm == "linear":
        return base
    tag = arm + (f"_s{seed}" if seed else "")
    heads = tuple(replace(h, hidden=LAYERS[arm], seed=seed, fit="hold_out_ap", weight_decays=TUNED_DECAYS)
                  for h in base.heads)
    return replace(base, name=f"{base.name}_heads_{tag}", title=f"{base.title} heads {tag}", heads=heads,
                   description=f"{base.name} with every head {LAYERS[arm] or 'linear'} (hidden widths), weight decay "
                               f"by hold-out average precision, seed {seed}")


def _architecture_arms() -> dict:
    arms = {"linear": partial(head_architecture, arm="linear")}
    arms.update({a: partial(head_architecture, arm=a) for a in LAYERS})
    arms.update({f"{a}_s{s}": partial(head_architecture, arm=a, seed=s) for a in LAYERS if a != "linear_tuned"
                 for s in (1, 2)})
    return arms


DECAY_SWEEP = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0)
DECAY_ARMS = {"linear": ((), 0.0), "main_wd0.1": (("main",), 0.1), "baby_wd0.1": (("baby_cry",), 0.1),
              **{f"both_wd{d:g}": (("main", "baby_cry"), d) for d in DECAY_SWEEP}}


def head_decay(base: Recipe, arm: str) -> Recipe:
    """The recipe with the arm's heads (DECAY_ARMS) trained at the arm's weight decay, fit mode unchanged."""
    named, decay = DECAY_ARMS[arm]
    heads = tuple(replace(h, weight_decays=(decay,)) if h.name in named else h for h in base.heads)
    if heads == base.heads:
        return base
    return replace(base, name=f"{base.name}_{arm}", title=f"{base.title} {arm}", heads=heads,
                   description=f"{base.name} with weight decay {decay:g} on {', '.join(named)}")


@dataclass(frozen=True)
class Study:
    """Arms (name -> the arm's recipe from the base recipe) and where their results go."""
    name: str
    arms: Mapping[str, Callable[[Recipe], Recipe]]
    out: Path  # final results: <recipe>/results.json and results.csv
    work: Path  # every arm and budget (cached, reused) and their bundles
    cochl_test: bool = False  # also measure every arm and budget on CochlScene Test (cochlscene_test)


STUDIES: dict[str, Study] = {s.name: s for s in (
    Study("augmentation", {a: partial(arm_recipe, arm=a) for a in ARMS},
          Path("research/benchmark_results/augmentation_ablation"), Path("results/ablation")),
    Study("adult_cry_context", {"2s": partial(crying_context, windows=1), "3s": partial(crying_context, windows=2),
                                "4s": partial(crying_context, windows=3), "5s": partial(crying_context, windows=4),
                                "6s": partial(crying_context, windows=5),
                                "4s_2win": partial(crying_context, windows=2, stride=2),
                                "6s_3win": partial(crying_context, windows=3, stride=2)},
          Path("research/benchmark_results/adult_cry_context"), Path("results/adult_cry_context")),
    Study("head_architecture", _architecture_arms(), Path("research/benchmark_results/head_architecture"),
          Path("results/head_architecture")),
    Study("head_weight_decay", {a: partial(head_decay, arm=a) for a in DECAY_ARMS},
          Path("research/benchmark_results/head_weight_decay"), Path("results/head_weight_decay"), cochl_test=True),
)}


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


def false_alarms_per_hazard(system: System, p: Prepared) -> dict:
    """Per site: the false-alarm episodes of each hazard on its false-alarm background, for each of its calibrations
    (home: the device's; hospital-like: every draw), before relabelling (each hazard's own decisions) and after (the
    hazard the alert reports). An alert of two hazards at once counts for both."""
    out = {}
    for run in p.runs:
        bg = run.protocol.background(run.data)
        out[run.protocol.name] = {}
        for relabel in (False, True):
            per_cal = []
            for site in run.cals:
                f = system.fired(bg, site, relabel)
                per_cal.append({k: int(episode_starts(f[:, i], bg.row).sum()) for i, k in enumerate(system.keys)})
            out[run.protocol.name]["after_relabelling" if relabel else "before_relabelling"] = per_cal
    return out


def _event_runs(p: Prepared):
    """Per site: (name, event groups, calibrations) the recall is measured with: home, the SINS test mixtures with
    the device thresholds; hospital-like, the held-out mixtures with every draw's held-out thresholds."""
    for run in p.runs:
        if isinstance(run.protocol, RecordedSite):
            yield run.protocol.name, run.data.groups, [run.device]
        else:
            yield run.protocol.name, p.held_events, run.held_cals


def _mean_ignoring_none(ds: list):
    if isinstance(ds[0], dict):
        return {k: _mean_ignoring_none([d[k] for d in ds]) for k in ds[0]}
    vals = [d for d in ds if d is not None]
    if not vals or isinstance(vals[0], int):
        return vals[0] if vals else None
    return float(np.mean(vals))


def hazard_delays(system: System, p: Prepared, relabel: bool) -> dict:
    """Per site, hazard and level: class-aware recall within 5 s, 10 s and with no limit, median / max delay and the
    events (hospital-like: mean over the draws, a draw without detections leaves its delays out; a level without
    events is left out)."""
    out = {}
    for site, groups, cals in _event_runs(p):
        per = []
        for c in cals:
            recs = collect(system, groups, c, relabel)
            per.append({k: {lv: _recall_with_delays(rs, "aware") for lv, b in LEVELS.items()
                            if (rs := [r for r in recs if r["hazard"] == k and r["level"] in b])}
                        for k in system.keys})
        out[site] = _mean_ignoring_none(per)
    return out


def crying_confusion(system: System, p: Prepared) -> dict:
    """Per site, before and after relabelling: for the baby crying, adult crying and scream events at the loud and mid
    levels, the events and how many of them each crying-like decision fires on (an episode starting in a window that
    overlaps the event, no delay limit). Home: SINS test mixtures with the device thresholds; hospital-like: the
    held-out mixtures with the held-out heads' thresholds, mean over the draws (as the recall)."""
    out = {}
    for name, groups, sites in _event_runs(p):
        res = {}
        for relabel in (False, True):
            tally = {ev: {lv: Counter() for lv in ("loud", "mid")} for ev in CRYING_EVENTS}
            for site in sites:
                for g in groups:
                    if not np.isin(g.hazard, CRYING_EVENTS).any():
                        continue
                    per = delays(system, g.scored, site, relabel)
                    for ev in CRYING_EVENTS:
                        for lv in ("loud", "mid"):
                            sel = (g.hazard == ev) & np.isin(g.level, LEVELS[lv])
                            tally[ev][lv]["events"] += int(sel.sum())
                            for k in CRYING_LIKE:
                                tally[ev][lv][k] += int((~np.isnan(per[k][sel])).sum())
            res["after_relabelling" if relabel else "before_relabelling"] = {
                ev: {lv: {k: c[k] / len(sites) for k in ("events", *CRYING_LIKE)} for lv, c in t.items()}
                for ev, t in tally.items()}
        out[name] = res
    return out


def _recording_counts(labels: dict, m: dict) -> dict:
    """Per real-life site: events per hazard, those found class-aware within 5 s, and the alert episodes by inferred
    verdict (all and per hazard)."""
    from ..reallife.evaluate import ENVS, detection_delays, labelled_events
    from ..reallife.verdicts import inferred
    events, out = labelled_events(labels, m), {}
    for env in ENVS:
        found, total = Counter(), Counter()
        for ev in events:
            d = detection_delays(m, env, ev["hazard"], ev["start"], ev["end"])
            total[ev["hazard"]] += 1
            found[ev["hazard"]] += d["aware"] is not None and d["aware"] <= 5.0
        verdicts: dict = {}
        for e in m["episodes"][env]:
            v = inferred(e, events)
            for h in ("all", *e["hazards"]):
                verdicts.setdefault(h, Counter())[v] += 1
        out[env] = {"found": dict(found), "total": dict(total), "inferred": {h: dict(c) for h, c in verdicts.items()}}
    return out


def alert_verdicts(store, model: str) -> dict:
    """Per site: alert episodes counted by verdict (all hazards and per hazard): the user's verdict where one matches
    the alert, else the one inferred from the exhaustive labels (rsed.reallife.verdicts: ok, other_class, bad)."""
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


def _inferred_totals(per_recording: dict) -> dict:
    """The inferred alert verdicts summed over the recordings, in alert_verdicts' layout."""
    out: dict = {}
    for rec in per_recording.values():
        for env, d in rec.items():
            o = out.setdefault(env, {"all": Counter(), "per_hazard": {}})
            for h, c in d["inferred"].items():
                (o["all"] if h == "all" else o["per_hazard"].setdefault(h, Counter())).update(c)
    return {env: {"all": dict(d["all"]), "per_hazard": {h: dict(c) for h, c in sorted(d["per_hazard"].items())}}
            for env, d in out.items()}


def cochlscene_test(system: System, p: Prepared, relabel: bool) -> dict:
    """CochlScene Test, hospital-like scenes, at the hospital thresholds (final heads; every calibration draw, as the
    hospital site): recall on the test hazard events and the adult crying test events mixed over its clips (mean over
    the draws) and false alarms on the clips themselves (median over the draws; per hazard for each draw, before
    relabelling, an alert of two hazards at once counting for both)."""
    run = next(r for r in p.runs if r.protocol.name == "hospital")
    ctx = p.ctx
    crying = ctx.score(data.TEST_CRYING)
    groups = [ctx.events(ctx.score(data.TEST_MIX), set(system.keys) - {"adult_cry"}),
              Events(crying, np.full(len(crying.hw.rows), "adult_cry"), np.array([r.ebr for r in crying.hw.rows]))]
    stream = ctx.score(data.TEST_STREAM)
    recall = mean_dicts([summarise(collect(system, groups, s, relabel), system.keys) for s in run.cals])
    fa, hours, n = [system.false_alarms(stream, s) for s in run.cals], stream_hours(stream.hw), len(system.keys)
    fired = [system.fired(stream, s, relabel=False) for s in run.cals]
    per_hazard = [{k: int(episode_starts(f[:, i], stream.row).sum()) for i, k in enumerate(system.keys)} for f in fired]
    return {**recall, "note": "recall: mean over the hospital calibration draws; false alarms: median",
            f"false_alarms_{n}": float(np.median(fa)), "false_alarm_draws": fa, "false_alarms_per_hazard": per_hazard,
            "hours": hours, f"false_alarms_{n}_per_hour": float(np.median(fa)) / hours}


def real_life(base: Recipe, bundle: Path, model: str) -> dict:
    """The labelled recordings through the bundle, from the base recipe's cached features (the arms share its
    feature model): event recall (rsed real-life eval), alert verdicts (user's else inferred; inferred only) and the
    counts per recording; the per-recording documents are removed after the evaluation."""
    from ..detector import Detector
    from ..reallife.evaluate import evaluate
    from ..reallife.run import features
    from ..recordings import RecordingStore, model_document, write_json
    store, det = RecordingStore.named("real_life"), Detector.load(bundle)
    written, per_recording = [], {}
    try:
        for slug in store.slugs():
            labels = store.labels_of(slug)
            if labels is None:
                continue
            main, extra = features(store, slug, det, base.name, extract=False)
            f = det.features(main, extra)
            starts = list(store.window_starts(slug, det.spec.window_seconds, det.spec.hop_seconds))
            doc = model_document(det, starts, {s: det.run(f, s) for s in det.spec.sites}, "pc")
            written.append(store.model_file(slug, model))
            write_json(written[-1], doc, indent=None)
            per_recording[slug] = _recording_counts(labels, json.loads(written[-1].read_text()))
        res = evaluate(store, model)
        verdicts = alert_verdicts(store, model)
    finally:  # the arms are not models of the review app
        for f in written:
            f.unlink(missing_ok=True)
    return {"event_recall": {env: e["event_recall"] for env, e in res["env"].items()}, "alert_verdicts": verdicts,
            "alert_verdicts_inferred": _inferred_totals(per_recording), "recordings": res["recordings"],
            "minutes": res["minutes"], "per_recording": per_recording}


def _missing(work: Path, b: int, cochl_test: bool) -> list[str]:
    """The cached documents of an arm and budget not written yet."""
    names = [f"{b}_per_day.json"] + ([f"{b}_cochl_test.json"] if cochl_test else [])
    return [f for f in names if not (work / f).exists()]


def _summary(work: Path, b: int, cochl_test: bool) -> dict:
    """An arm and budget's cached documents without the per-recording counts (results.json)."""
    doc = json.loads((work / f"{b}_per_day.json").read_text())
    out = {**doc, "real_life": {k: v for k, v in doc["real_life"].items() if k != "per_recording"}}
    if cochl_test:
        out["cochlscene_test"] = json.loads((work / f"{b}_cochl_test.json").read_text())
    return out


def run(study: Study, base: Recipe, arms: list[str], budgets: tuple[int, ...] = BUDGETS_PER_DAY,
        max_rss_mb: float = 9000) -> dict:
    from ..memguard import start_memory_guard
    unknown = sorted(set(arms) - set(study.arms))
    if unknown:
        raise ValueError(f"study {study.name} has no arms {unknown}; its arms: {list(study.arms)}")
    start_memory_guard(max_rss_mb)
    results = {}
    for arm in arms:
        recipe = study.arms[arm](base)
        work = study.work / recipe.name
        todo = [b for b in budgets if _missing(work, b, study.cochl_test)]
        if todo:
            t0 = time.time()
            p = prepare(recipe)
            print(f"{recipe.name}: heads and scores ready ({time.time() - t0:.0f} s)", flush=True)
            for b in todo:
                r = replace(recipe, budget_per_hour=budget_per_hour(b))
                system, res = calibrate(r, p)
                miss = _missing(work, b, study.cochl_test)
                work.mkdir(parents=True, exist_ok=True)
                if f"{b}_cochl_test.json" in miss:
                    test = cochlscene_test(system, p, r.relabel_in_evaluation)
                    (work / f"{b}_cochl_test.json").write_text(json.dumps(test, default=float, allow_nan=False) + "\n")
                if f"{b}_per_day.json" not in miss:
                    print(f"{recipe.name} at {b} per day: CochlScene Test done ({time.time() - t0:.0f} s)", flush=True)
                    continue
                model = f"ablation_{recipe.name}_{b}"
                bundle = write_bundle(replace(r, name=model), p, system, res, study.work / "bundles")
                doc = {"arm": arm, "budget_per_day_per_hazard": b, "datasets": res,
                       "hazard_delays": hazard_delays(system, p, r.relabel_in_evaluation),
                       "false_alarms_per_hazard": false_alarms_per_hazard(system, p),
                       "crying_confusion": crying_confusion(system, p),
                       "home_glass_break_by_source": glass_by_source(system, p, r.relabel_in_evaluation),
                       "real_life": real_life(base, bundle, model), "heads": p.head_report}
                (work / f"{b}_per_day.json").write_text(json.dumps(doc, default=float, allow_nan=False) + "\n")
                print(f"{recipe.name} at {b} per day: done ({time.time() - t0:.0f} s)", flush=True)
            del p
        results[arm] = {b: _summary(work, b, study.cochl_test) for b in budgets}
    out = study.out / base.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps({"study": study.name, "recipe": base.name,
                                                  "budgets_per_day_per_hazard": list(budgets), "arms": results},
                                                 indent=1, default=float) + "\n")
    write_table(study, sorted(p.name for p in study.out.iterdir() if (p / "results.json").exists()))
    return results


def _prf(rec: dict, verdicts: dict) -> tuple[float, float, float]:
    """(recall within 5 s class-aware, alert precision, F1) of a real-life site; unsure verdicts do not count."""
    r = rec["class_aware_at_5s"] / rec["events"] if rec["events"] else float("nan")
    n = sum(verdicts.get(k, 0) for k in ("ok", "other_class", "bad"))
    p = verdicts.get("ok", 0) / n if n else float("nan")
    return r, p, (2 * p * r / (p + r) if p + r > 0 else float("nan"))


def _glass_recall(by_source: dict, sources: tuple[str, ...], level: str) -> float:
    hits = sum(by_source[s][level][0] * by_source[s][level][1] for s in sources if s in by_source)
    n = sum(by_source[s][level][1] for s in sources if s in by_source)
    return hits / n if n else float("nan")


def table(study: Study, recipes: list[str]) -> list[dict]:
    """One row per recipe, arm and budget: the headline numbers of each results.json."""
    rows = []
    for name in recipes:
        doc = json.loads((study.out / name / "results.json").read_text())
        for arm, by_budget in doc["arms"].items():
            for b, d in by_budget.items():
                home, hosp = d["datasets"]["home_sins_test"], d["datasets"]["hospital_like"]
                n = len(home["per_hazard_loud_mid_0db"])
                row = {"model": name, "arm": arm, "fa_budget_per_day_per_hazard": int(b),
                       "home_fa_per_hour": home[f"false_alarms_{n}_per_hour"],
                       "hospital_val_fa_per_hour": hosp[f"cochlscene_val_false_alarms_{n}_per_hour"]}
                test = d.get("cochlscene_test")
                if test:
                    row["cochlscene_test_fa_per_hour"] = test[f"false_alarms_{n}_per_hour"]
                for key, res in (("sins", home), ("held_out", hosp)) + ((("cochlscene_test", test),) if test else ()):
                    for lv in ("loud", "mid", "zero"):
                        row[f"{key}_recall_{lv}_5s"] = res[f"pooled{n}"]["aware"][lv]["5s"]
                    for k, rec in res["per_hazard_loud_mid_0db"].items():
                        row[f"{key}_{k}_recall_loud"], row[f"{key}_{k}_recall_mid"] = rec[0], rec[1]
                site_of = {"sins": "home", "held_out": "hospital"}
                for key, site in site_of.items():
                    for when in ("before", "after"):
                        c = d.get("crying_confusion", {}).get(site, {}).get(f"{when}_relabelling")
                        if c:
                            for lv in ("loud", "mid"):
                                e = c["baby_cry"][lv]
                                row[f"{key}_scream_on_baby_{lv}_{when}_relabelling"] = (
                                    e["scream"] / e["events"] if e["events"] else float("nan"))
                g = d["home_glass_break_by_source"]
                for lv in ("loud", "mid"):
                    row[f"sins_glass_recall_{lv}_esc50_aob"] = _glass_recall(g, ("esc50", "aob"), lv)
                    row[f"sins_glass_recall_{lv}_fsd50k_eval"] = _glass_recall(g, ("fsd50k",), lv)
                rl = d["real_life"]
                for env in ("home", "hospital"):
                    rec, ver = rl["event_recall"][env], rl["alert_verdicts"][env]
                    r, p, f = _prf(rec["all"], ver["all"])
                    row |= {f"real_{env}_recall_5s": r, f"real_{env}_precision": p, f"real_{env}_f1": f,
                            f"real_{env}_bad_alerts": ver["all"].get("bad", 0)}
                    if "alert_verdicts_inferred" in rl:
                        _, p, f = _prf(rec["all"], rl["alert_verdicts_inferred"][env]["all"])
                        row |= {f"real_{env}_precision_inferred": p, f"real_{env}_f1_inferred": f}
                    for k, e in rec["per_hazard"].items():
                        row[f"real_{env}_{k}_recall_5s"] = e["class_aware_at_5s"] / e["events"] if e["events"] else None
                rows.append(row)
    return rows


def write_table(study: Study, recipes: list[str]) -> Path:
    import csv
    rows = table(study, recipes)
    path = study.out / "results.csv"
    with open(path, "w", newline="") as f:  # every column of any row (recipes run before a measure was added lack it)
        w = csv.DictWriter(f, list(dict.fromkeys(k for r in rows for k in r)), restval="")
        w.writeheader()
        w.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    return path


__all__ = ["ARMS", "BUDGETS_PER_DAY", "DECAY_ARMS", "DECAY_SWEEP", "STUDIES", "Study", "arm_recipe",
           "budget_per_hour", "cochlscene_test", "crying_confusion", "crying_context", "false_alarms_per_hazard",
           "glass_by_source", "hazard_delays", "head_architecture", "head_decay", "real_life", "run", "table",
           "write_table"]
