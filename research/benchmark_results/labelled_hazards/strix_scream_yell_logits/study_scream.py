"""Test Screaming and Yell as separate INT8 inputs to the Strix scream readout."""
import csv
from dataclasses import replace
import hashlib
from itertools import groupby
import json
from pathlib import Path
import sys

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
for sibling in ("strix_adult_cry_logits", "strix_score_history"):
    sys.path.insert(0, str(HERE.parent / sibling))

import study
from experiment import features as history_features
from extract_features import COCHL_TEST_MIX, COCHL_TEST_STREAM, recipe
from selected import TrainingView
from rsed.audio import tile_starts
from rsed.build import data
from rsed.build.sites import HOME, HOSPITAL
from rsed.build.training import train_linear_head
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.calibration import calibrate, one_window_threshold
from rsed.detector.features import FeatureLayout, Features
from rsed.detector.head import LinearHead
from rsed.detector.sources import ScoringContext, sigmoid
from rsed.hazards.mixtures import EVENT_ROOTS, EventAudio
from rsed.runtime.tflm import TFLMFeatureModel

KEY = "scream"
STOCK = "released"
BASES = ("strix_3.6", "strix_3.7_quiet")
ADDED = (14, 11)
CUES = {"refit": (), "screaming": (14,), "yell": (11,), "screaming_yell": ADDED}
ARMS = (STOCK, *CUES)
WORK = Path("results/strix_scream_yell_logits")
REVIEW = HERE.parents[2] / "listening_reviews/fire_shout_review.csv"
AUDITED = {
    "dev": ("254334", "33689", "33649", "234041", "76662", "195089"),
    "eval": ("221670", "123747", "395828", "428668", "353104", "353138"),
}


def open_cache():
    r = recipe()
    wide = FeatureLayout.load(r.feature_metadata)
    return data.FeatureCache(r.features_key, wide, r.window_features)


def columns(det, meta):
    own = json.loads((det.bundle / det.spec.feature_metadata).read_text())
    wide_ids = meta["additional_audioset_classes"]
    tail = [215 + wide_ids.index(k) for k in (*own["additional_audioset_classes"], *ADDED)]
    cols = np.r_[np.arange(215), tail]
    assert len(cols) == det.layout.width + len(ADDED)
    return cols


def positions(det, arm):
    return np.r_[np.arange(det.layout.width),
                 np.array([det.layout.width + ADDED.index(k) for k in CUES[arm]], int)]


def hard_negatives(split, layout):
    """Use only the listened clips with speech or clearly non-distress calls."""
    ids = AUDITED[split]
    with REVIEW.open() as f:
        entries = list(csv.DictReader(f))
    split_tag = "tune" if split == "dev" else "test"
    available = {r["id"].rsplit("_", 1)[-1] for r in entries
                 if r["id"].startswith(f"shout_yell_fsd50k_{split_tag}_")}
    available |= {Path(r["event"]).stem for r in entries if r["event"].startswith(f"FSD50K.{split}_audio/")}
    assert set(ids) <= available
    model = TFLMFeatureModel(recipe().feature_model, layout)
    events = EventAudio(EVENT_ROOTS)
    result = {}
    for clip in ids:
        x = events.load("fsd50k", f"FSD50K.{split}_audio/{clip}.wav")
        x = np.pad(x, (0, max(0, 64000 - len(x))))
        starts = tile_starts(len(x), 64000, 32000)
        a, b = model.segments(np.stack([x[s:s + 64000] for s in starts]))
        result[clip] = layout.dequantise(a, b)
    return result


def fit_base(name, cache, hard):
    det = Detector.load(bundle_path(name))
    cols = columns(det, json.loads(recipe().feature_metadata.read_text()))
    main = study.bench.STRIX_35.head("main")
    train = main.training.build(TrainingView(cache, cols), main, None)
    hard_neg = np.vstack([f.x[:, cols] for f in hard.values()])
    x = np.concatenate((train.x[~train.val], hard_neg))
    positive = train.y[~train.val, main.outputs.index(KEY)]
    y = np.r_[positive, np.zeros(len(hard_neg), np.uint8)][:, None]
    dest = WORK / name
    dest.mkdir(parents=True, exist_ok=True)
    report = {}
    for arm, cues in CUES.items():
        head, stats = train_linear_head(x[:, positions(det, arm)], y, [KEY],
                                         weight_decays=main.weight_decays, device="cpu",
                                         feature=f"{name}/{arm}")
        stats["added_audioset_ids"] = list(cues)
        stats["hard_negative_clips"] = list(hard)
        stats["hard_negative_windows"] = len(hard_neg)
        head.save(dest / f"{arm}.npz")
        report[arm] = stats
        print(name, arm, len(x), int(y.sum()), flush=True)
    study.save(dest / "training.json", report)


def fit_all(names):
    torch.set_num_threads(2)
    cache = open_cache()
    hard = hard_negatives("dev", cache.layout)
    for name in names:
        fit_base(name, cache, hard)


class ScreamStudy(study.Study):
    def __init__(self, det, fits, cols):
        self.det = det
        self.fits = fits
        self.cols = cols
        self.target = det.keys.index(KEY)
        self.baby = det.keys.index("baby_cry")
        self.rule = det.spec.rule(KEY)
        relabel, = (r for r in det.spec.relabelling if r.rename == KEY)
        assert relabel.to == "baby_cry"
        self.baby_threshold = relabel.theta

    def raw(self, wide):
        x = wide.x[:, self.cols]
        common = Features(self.det.layout, np.ascontiguousarray(x[:, :self.det.layout.width]), wide.row)
        context = ScoringContext(common, self.det.heads)
        return {**{h.key: h.source.raw(context) for h in self.det.spec.hazards},
                **{arm: fit.logits(x[:, positions(self.det, arm)]) for arm, fit in self.fits.items()}}

    def scores_for(self, g, site, arm):
        z = g.raw[KEY if arm == STOCK else arm][:, 0].astype(np.float32)
        early = site.early_alerts[KEY]
        h = history_features(z, g.row, early.windows)[:, 1:]
        return sigmoid(z), z + h @ np.asarray(early.weights, np.float32)

    def decide(self, raw, row, site, arm, limits):
        z = self.logits(raw, site)
        z[:, self.target] = raw[KEY if arm == STOCK else arm][:, 0]
        t, u, e = limits
        early = dict(site.early_alerts)
        if np.isfinite(e):
            early[KEY] = replace(early[KEY], threshold=e)
        else:
            del early[KEY]
        current = replace(site, thresholds={**site.thresholds, KEY: (t, u)}, early_alerts=early)
        return self.det.decide(sigmoid(z), row, current, logits=z)

    def fixed(self, g, site):
        z = self.logits(g.raw, site)
        off = replace(site, thresholds={**site.thresholds, KEY: (np.inf, np.inf)},
                      early_alerts={k: e for k, e in site.early_alerts.items() if k != KEY})
        scores = sigmoid(z)
        d = self.det.decide(scores, g.row, off, logits=z)
        return d.fired.any(1), scores[:, self.baby] >= self.baby_threshold

    def centre(self, g, scores):
        prob, early = scores
        hours = study.stream_hours(g.hw)
        budget = self.det.spec.budget_per_hour
        t, u = calibrate(prob, g.row, hours, budget, self.rule)
        fired = self.rule.decide(prob, g.row, t, u)[1]
        threshold = one_window_threshold(np.where(fired, -np.inf, early), g.row, hours, budget)
        return t, u, threshold

    def options(self, bg, dev, site, centres):
        original = released_limits(site)
        observed = self.background(bg, site, STOCK, original)
        cap = (observed["episodes"], observed["classes"][KEY])
        any_other, to_baby = self.fixed(bg, site)
        _, dev_to_baby = self.fixed(dev, site)
        feasible = {}
        for arm in ARMS:
            p, s = self.scores_for(bg, site, arm)
            pd, sd = self.scores_for(dev, site, arm)
            candidates = [(np.inf, np.inf, np.inf)]
            for t, u, e in (centres[arm], self.centre(bg, (p, s))):
                logit = np.log(t / (1 - t)) if 0 < t < 1 else (np.inf if t else -np.inf)
                for delta in np.linspace(-3, 3, 121):
                    v = float(sigmoid(np.float32(logit + delta)))
                    w = float(u + self.rule.fallback.windows * delta)
                    candidates.extend(((v, u, e), (t, w, e), (v, w, e),
                                       (t, u, e + delta), (v, w, e + delta)))
            if arm == STOCK:
                candidates.append(original)
            best = {}
            ordered = sorted(enumerate(dict.fromkeys(candidates)), key=lambda item: item[1][0])
            for t, group in groupby(ordered, key=lambda item: item[1][0]):
                primary = self.rule.primary(p >= t, bg.row)
                fallback = self.rule.fallback.score(p, bg.row, primary)
                primary_dev = self.rule.primary(pd >= t, dev.row)
                fallback_dev = self.rule.fallback.score(pd, dev.row, primary_dev)
                for order, (_, u, e) in group:
                    active = primary | (fallback >= u) | (s > e)
                    counts = (int(episode_starts(active | any_other, bg.row).sum()),
                              int(episode_starts(active & ~to_baby, bg.row).sum()))
                    if counts[0] > cap[0] or counts[1] > cap[1]:
                        continue
                    fired = (primary_dev | (fallback_dev >= u) | (sd > e)) & ~dev_to_baby
                    ds = study.bench.event_delays(dev.hw, fired)
                    timely = ds[ds <= 5]
                    distance = sum(abs(a - b) for a, b in zip((t, u, e), centres[arm], strict=True) if a != b)
                    rank = (len(timely), -float(timely.sum()), -distance, -order)
                    if counts not in best or rank > best[counts][0]:
                        best[counts] = (rank, (t, u, e))
            feasible[arm] = best
        common = set.intersection(*(set(f) for f in feasible.values()))
        if not common:
            raise ValueError(f"No common budget within {cap}")
        return cap, {pair: {a: v[pair][1] for a, v in feasible.items()} for pair in common}

    def pick(self, bg, site, options, pair):
        cap, by_counts = options
        thresholds = by_counts[pair]
        for arm, limits in thresholds.items():
            measured = self.background(bg, site, arm, limits)
            assert (measured["episodes"], measured["classes"][KEY]) == pair
        return dict(cap=cap, matched=pair, thresholds=thresholds)

    def challenge(self, clips, site, arm, limits):
        fired = []
        for ident, features in clips.items():
            d = self.decide(self.raw(features), features.row, site, arm, limits)
            if d.fired[:, self.target].any():
                fired.append(ident)
        return dict(clips=len(clips), scream_alert_clips=len(fired), clip_ids=fired)

    def scream_levels(self, scored, site, arm, limits):
        d = self.decide(scored.raw, scored.row, site, arm, limits)
        delays = study.bench.event_delays(scored.hw, d.fired[:, self.target])
        rows = scored.hw.rows
        levels = sorted({r.ebr for r in rows if r.hazard == KEY})
        return {str(level): study.bench.metrics([delay for r, delay in zip(rows, delays, strict=True)
                                               if r.hazard == KEY and r.ebr == level]) for level in levels}


def released_limits(site):
    return (*site.thresholds[KEY], site.early_alerts[KEY].threshold)


def hospital_for_quiet(old, results):
    source = old.site("hospital")
    adult = results["policies"]["hospital"]["calibration"]["thresholds"]["speech_laughter"]
    return replace(source, thresholds={**source.thresholds, "adult_cry": tuple(adult)})


def evaluate():
    torch.set_num_threads(2)
    cache = open_cache()
    meta = json.loads(recipe().feature_metadata.read_text())
    graph_hash = hashlib.sha256(recipe().feature_model.read_bytes()).hexdigest()
    previous = json.loads((study.HERE / "results.json").read_text())
    assert graph_hash == previous["graph_sha256"]
    older = Detector.load(bundle_path(BASES[0]))
    quiet = json.loads((HERE.parent / "strix_3.7_quiet/verification.json").read_text())
    audits = {
        ("strix_3.6", "home"): previous["profiles"]["home"]["released"][STOCK]["real"],
        ("strix_3.6", "hospital"): previous["profiles"]["hospital"]["released"][STOCK]["real"],
        ("strix_3.7_quiet", "home"): quiet["real"],
        ("strix_3.7_quiet", "hospital"): previous["profiles"]["hospital"]["calibration"]["speech_laughter"]["real"],
    }
    report = dict(graph_sha256=graph_hash, training={}, bases={})
    policies, options, models = {}, {}, {}

    for name in BASES:
        det = Detector.load(bundle_path(name))
        policy_dir = WORK / name
        stats = json.loads((policy_dir / "training.json").read_text())
        fits = {a: LinearHead.load(policy_dir / f"{a}.npz") for a in CUES}
        assert all(fits[a].meta == stats[a] for a in CUES)
        report["training"][name] = stats
        runner = ScreamStudy(det, fits, columns(det, meta))
        models[name] = runner
        train = cache.part(data.TRAIN_MIX)
        keep = np.array([r.hazard == KEY and study.bench.held(r.event_clip) for r in train.rows])
        dev = runner.part(train.select_rows(keep))
        del train
        policies[name] = {}
        options[name] = {}
        for profile in (HOME, HOSPITAL):
            site = (hospital_for_quiet(older, previous) if profile is HOSPITAL and name == BASES[1]
                    else det.site(profile.name))
            cal = runner.part(cache.part(profile.calibration_part))
            bg = {"reviewed": profile.without_hazards(runner.part(cache.part(profile.background_part)))}
            if profile is HOSPITAL:
                cal = profile._draws(cal)[profile.device_index]
                bg["test"] = runner.part(cache.part(COCHL_TEST_STREAM))
            bg = {"calibration": cal, **bg}
            centres = {STOCK: released_limits(site), **{
                arm: runner.centre(cal, runner.scores_for(cal, site, arm)) for arm in CUES}}
            possible = {k: runner.options(g, dev, site, centres) for k, g in bg.items()}
            locked = {k: runner.pick(bg[k], site, v, max(v[1])) for k, v in possible.items()}
            policies[name][site.name] = (site, bg, locked)
            options[name][site.name] = possible
            print(name, site.name, {k: v["matched"] for k, v in locked.items()}, flush=True)

    report["shared_test_budget"] = {}
    for profile, background in (("home", "reviewed"), ("hospital", "test")):
        common = set.intersection(*(set(options[n][profile][background][1]) for n in BASES))
        match = max(common) if common else None
        report["shared_test_budget"][profile] = match
        print("shared", profile, match, flush=True)
        if match is not None:
            for n in BASES:
                site, bg, locked = policies[n][profile]
                locked["shared_test"] = models[n].pick(bg[background], site, options[n][profile][background], match)

    # Test event labels and the listened Eval negatives are consulted only after every policy is locked.
    report["policies"] = study.finite({n: {s: parts[2] for s, parts in d.items()} for n, d in policies.items()})
    study.save(WORK / "policies.json", report["policies"])
    hard_eval = hard_negatives("eval", cache.layout)
    parts = {
        "home": (cache.part(HOME.mixture_part), cache.part("sins_test")),
        "hospital": (cache.part(COCHL_TEST_MIX),),
    }
    for name, runner in models.items():
        recordings = study.real(runner, cache.layout)
        report["bases"][name] = {}
        for profile, (site, bg, locked) in policies[name].items():
            groups = [(runner.part(p), set(runner.det.keys) if i == 0 else {"adult_cry"})
                      for i, p in enumerate(parts[profile])]
            phases = {STOCK: {STOCK: released_limits(site)},
                      **{phase: block["thresholds"] for phase, block in locked.items()}}
            comparisons = {}
            for stage, arms in phases.items():
                table = comparisons[stage] = {}
                for arm, limits in arms.items():
                    real = runner.real_stats(recordings, site, arm, limits)
                    if stage == STOCK:
                        # Verify every recall count against the prior independent release replay.
                        ref = audits[name, profile]
                        assert real["overall"] == ref["overall"] and real["classes"] == ref["classes"], (name, profile)
                    table[arm] = dict(
                        real=real, background={k: runner.background(g, site, arm, limits) for k, g in bg.items()},
                        mixtures=runner.dataset_stats(groups, site, arm, limits),
                        scream_mixture_levels=runner.scream_levels(groups[0][0], site, arm, limits),
                        listened_eval_negatives=runner.challenge(hard_eval, site, arm, limits))
            report["bases"][name][profile] = comparisons
    study.save(HERE / "results.json", report)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("fit", "evaluate"))
    parser.add_argument("--base", action="append", choices=BASES)
    args = parser.parse_args()
    if args.phase == "fit":
        fit_all(args.base or BASES)
    else:
        evaluate()
