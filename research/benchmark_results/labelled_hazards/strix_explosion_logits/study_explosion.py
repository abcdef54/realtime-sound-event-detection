"""Compare four, five and six AudioSet inputs for the Strix explosion output."""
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
sys.path.insert(0, str(HERE.parent / "strix_adult_cry_logits"))

import study
from extract_features import COCHL_TEST_MIX, COCHL_TEST_STREAM, recipe
from selected import TrainingView
from rsed.audio import tile_starts
from rsed.build import data
from rsed.build.sites import HOME, HOSPITAL
from rsed.build.training import train_linear_head
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.calibration import calibrate
from rsed.detector.features import FeatureLayout, Features
from rsed.detector.head import LinearHead
from rsed.detector.sources import ScoringContext, sigmoid
from rsed.hazards.mixtures import EVENT_ROOTS, EventAudio
from rsed.runtime.tflm import TFLMFeatureModel

KEY = "explosion"
STOCK = "released"
BASES = ("strix_3.6", "strix_3.7_quiet")
CORE = (426, 436, 432, 433)
ADDED = (434, 466)
CUES = {"refit": (), "burst": (434,), "bang": (466,), "burst_bang": ADDED}
WORK = Path("results/strix_explosion_logits")


def cache():
    r = recipe()
    return data.FeatureCache(r.features_key, FeatureLayout.load(r.feature_metadata), r.window_features)


def optional_columns(meta, ids):
    wide = meta["additional_audioset_classes"]
    return np.array([215 + wide.index(k) for k in ids], dtype=int)


def input_columns(layout, meta, extras):
    return np.r_[[layout.direct_column(k) for k in CORE], optional_columns(meta, extras)]


def fit():
    torch.set_num_threads(2)
    wide = cache()
    meta = json.loads(recipe().feature_metadata.read_text())
    columns = np.r_[np.arange(215), optional_columns(meta, ADDED)]
    main = study.bench.STRIX_35.head("main")
    trained = main.training.build(TrainingView(wide, columns), main, None)
    include = ~trained.val
    target_cols = [main.outputs.index(k) for k in (KEY, "fireworks")]
    y = trained.y[include][:, target_cols].max(axis=1, keepdims=True)
    x = trained.x[include]
    del trained
    core = [wide.layout.direct_column(k) for k in CORE]
    report = {}
    WORK.mkdir(parents=True, exist_ok=True)
    for arm, cues in CUES.items():
        pos = core + [215 + ADDED.index(k) for k in cues]
        head, stats = train_linear_head(x[:, pos], y, [KEY], device="cpu",
                                         weight_decays=main.weight_decays, feature=f"AudioSet {CORE + cues}")
        stats["audioset_ids"] = list(CORE + cues)
        head.save(WORK / f"{arm}.npz")
        report[arm] = stats
        print(arm, len(x), int(y.sum()), flush=True)
    study.save(WORK / "training.json", report)


def confusers(layout):
    """Predominant FSD50K Eval thunder and door slams with no labelled explosion."""
    root = Path(EVENT_ROOTS["fsd50k"])
    ratings = json.loads((root / "FSD50K.metadata/pp_pnp_ratings_FSD50K.json").read_text())
    with (root / "FSD50K.ground_truth/eval.csv").open() as f:
        rows = list(csv.DictReader(f))
    model = TFLMFeatureModel(recipe().feature_model, layout)
    audio = EventAudio(EVENT_ROOTS)
    groups = {}
    for label, audioset, required in (("thunder", "/m/0ngt1", {"Thunder"}),
                                     ("door_slam", "/m/07rjzl8", {"Slam", "Door"})):
        clips = {}
        for r in rows:
            ident = r["fname"]
            labels = set(r["labels"].split(","))
            votes = ratings.get(ident, {}).get(audioset, [])
            if (not required <= labels or labels & {"Explosion", "Boom", "Fireworks", "Gunshot_and_gunfire"}
                    or not votes or any(v != 1.0 for v in votes)):
                continue
            x = audio.load("fsd50k", f"FSD50K.eval_audio/{ident}.wav")
            x = np.pad(x, (0, max(0, 64000 - len(x))))
            starts = tile_starts(len(x), 64000, 32000)
            main, extra = model.segments(np.stack([x[s:s + 64000] for s in starts]))
            clips[ident] = layout.dequantise(main, extra)
        groups[label] = clips
    return groups


class ExplosionStudy(study.Study):
    def __init__(self, det, fits, meta, layout):
        self.det = det
        self.fits = fits
        own = json.loads((det.bundle / det.spec.feature_metadata).read_text())
        self.cols = np.r_[np.arange(215), optional_columns(meta, own["additional_audioset_classes"])]
        assert len(self.cols) == det.layout.width
        self.inputs = {arm: input_columns(layout, meta, CUES[arm]) for arm in fits}
        self.target = det.keys.index(KEY)
        self.rule = det.spec.rule(KEY)
        assert all(KEY not in (r.rename, r.to) for r in det.spec.relabelling)

    def raw(self, wide):
        common = Features(self.det.layout, np.ascontiguousarray(wide.x[:, self.cols]), wide.row)
        context = ScoringContext(common, self.det.heads)
        return {**{h.key: h.source.raw(context) for h in self.det.spec.hazards},
                **{arm: fit.logits(wide.x[:, self.inputs[arm]]) for arm, fit in self.fits.items()}}

    def decide(self, raw, row, site, arm, limits):
        logits = self.logits(raw, site)
        if arm != STOCK:
            logits[:, self.target] = raw[arm][:, 0]
        current = replace(site, thresholds={**site.thresholds, KEY: limits})
        return self.det.decide(sigmoid(logits), row, current, logits=logits)

    def scores_for(self, g, site, arm):
        if arm == STOCK:
            hazard = self.det.spec.hazards[self.target]
            logits = hazard.source.combine(g.raw[KEY], site.params.get(KEY, {}))
        else:
            logits = g.raw[arm][:, 0]
        return sigmoid(np.asarray(logits, np.float32))

    def centre(self, g, scores):
        return calibrate(scores, g.row, study.stream_hours(g.hw), self.det.spec.budget_per_hour, self.rule)

    def options(self, bg, dev, site, centres, cap=None):
        assert KEY not in site.early_alerts
        original = site.thresholds[KEY]
        if cap is None:
            observed = self.background(bg, site, STOCK, original)
            cap = observed["episodes"], observed["classes"][KEY]
        any_other = self.decide(bg.raw, bg.row, site, STOCK, (np.inf, np.inf)).fired.any(1)
        feasible = {}
        for arm, initial in centres.items():
            p = self.scores_for(bg, site, arm)
            pd = self.scores_for(dev, site, arm)
            candidates = [(np.inf, np.inf)]
            for t, u in (initial, self.centre(bg, p)):
                candidates.append((t, u))
                logit = np.log(t / (1 - t)) if 0 < t < 1 else (np.inf if t else -np.inf)
                for delta in np.linspace(-3, 3, 121):
                    v = float(sigmoid(np.float32(logit + delta)))
                    w = float(u + self.rule.fallback.windows * delta)
                    candidates.extend(((v, u), (t, w), (v, w)))
            if arm == STOCK:
                candidates.append(original)
            best = {}
            ordered = sorted(enumerate(dict.fromkeys(candidates)), key=lambda item: item[1][0])
            for t, group in groupby(ordered, key=lambda item: item[1][0]):
                primary = self.rule.primary(p >= t, bg.row)
                fb = self.rule.fallback.score(p, bg.row, primary)
                primary_dev = self.rule.primary(pd >= t, dev.row)
                fb_dev = self.rule.fallback.score(pd, dev.row, primary_dev)
                for order, (_, u) in group:
                    active = primary | (fb >= u)
                    counts = (int(episode_starts(active | any_other, bg.row).sum()),
                              int(episode_starts(active, bg.row).sum()))
                    if counts[0] > cap[0] or counts[1] > cap[1]:
                        continue
                    timely = study.bench.event_delays(dev.hw, primary_dev | (fb_dev >= u))
                    timely = timely[timely <= 5]
                    distance = sum(abs(a - b) for a, b in zip((t, u), initial, strict=True) if a != b)
                    rank = (len(timely), -float(timely.sum()), -distance, -order)
                    if counts not in best or rank > best[counts][0]:
                        best[counts] = (rank, (t, u))
            feasible[arm] = best
        common = set.intersection(*(set(v) for v in feasible.values()))
        if not common:
            raise ValueError(f"No common episode counts within {cap}")
        return cap, {pair: {arm: v[pair][1] for arm, v in feasible.items()} for pair in common}

    def pick(self, bg, site, options, pair):
        cap, by_counts = options
        thresholds = by_counts[pair]
        for arm, limits in thresholds.items():
            stats = self.background(bg, site, arm, limits)
            assert (stats["episodes"], stats["classes"][KEY]) == pair
        return dict(cap=cap, matched=pair, thresholds=thresholds)

    def subgroups(self, scored, site, arm, limits):
        decision = self.decide(scored.raw, scored.row, site, arm, limits)
        delays = study.bench.event_delays(scored.hw, decision.fired[:, self.target])
        rows = scored.hw.rows
        groups = (KEY, "fireworks")
        levels = sorted({r.ebr for r in rows if r.hazard in groups})
        return {
            "by_label": {k: study.bench.metrics([d for r, d in zip(rows, delays, strict=True) if r.hazard == k])
                         for k in groups},
            "by_level": {str(level): study.bench.metrics([d for r, d in zip(rows, delays, strict=True)
                                                         if r.hazard in groups and r.ebr == level])
                         for level in levels},
        }

    def challenge(self, clips, site, arm, limits):
        return {k: dict(clips=len(items), explosion_alert_clips=[
            clip for clip, (raw, row) in items.items()
            if self.decide(raw, row, site, arm, limits).fired[:, self.target].any()])
            for k, items in clips.items()}


def evaluate():
    torch.set_num_threads(2)
    wide = cache()
    meta = json.loads(recipe().feature_metadata.read_text())
    graph_hash = hashlib.sha256(recipe().feature_model.read_bytes()).hexdigest()
    previous = json.loads((study.HERE / "results.json").read_text())
    quiet = json.loads((HERE.parent / "strix_3.7_quiet/verification.json").read_text())
    assert graph_hash == previous["graph_sha256"]
    training = json.loads((WORK / "training.json").read_text())
    fits = {a: LinearHead.load(WORK / f"{a}.npz") for a in CUES}
    assert all(fits[a].meta == training[a] for a in CUES)
    older = Detector.load(bundle_path(BASES[0]))
    adult = previous["policies"]["hospital"]["calibration"]["thresholds"]["speech_laughter"]
    hospital_quiet = older.site("hospital")
    hospital_quiet = replace(hospital_quiet, thresholds={**hospital_quiet.thresholds, "adult_cry": tuple(adult)})
    audits = {
        ("strix_3.6", "home"): previous["profiles"]["home"]["released"][STOCK]["real"],
        ("strix_3.6", "hospital"): previous["profiles"]["hospital"]["released"][STOCK]["real"],
        ("strix_3.7_quiet", "home"): quiet["real"],
        ("strix_3.7_quiet", "hospital"): previous["profiles"]["hospital"]["calibration"]["speech_laughter"]["real"],
    }

    train = wide.part(data.TRAIN_MIX)
    keep = np.array([r.hazard in (KEY, "fireworks") and study.bench.held(r.event_clip) for r in train.rows])
    development = train.select_rows(keep)
    del train
    report = dict(graph_sha256=graph_hash, training=training, bases={},
                  development_events=len(development.rows),
                  development_source_clips=len({r.event_clip for r in development.rows}))
    models, sites, background, choices, policies = {}, {}, {}, {}, {}

    for name in BASES:
        det = Detector.load(bundle_path(name))
        runner = models[name] = ExplosionStudy(det, fits, meta, wide.layout)
        dev = runner.part(development)
        sites[name], background[name], choices[name], policies[name] = {}, {}, {}, {}
        for profile in (HOME, HOSPITAL):
            name_of_site = profile.name
            site = sites[name][name_of_site] = (hospital_quiet if profile is HOSPITAL and name == BASES[1]
                                                else det.site(name_of_site))
            cal = runner.part(wide.part(profile.calibration_part))
            bg = {"reviewed": profile.without_hazards(runner.part(wide.part(profile.background_part)))}
            if profile is HOSPITAL:
                cal = profile._draws(cal)[profile.device_index]
                bg["test"] = runner.part(wide.part(COCHL_TEST_STREAM))
            bg = background[name][name_of_site] = {"calibration": cal, **bg}
            centres = {STOCK: site.thresholds[KEY], **{
                arm: runner.centre(cal, runner.scores_for(cal, site, arm)) for arm in CUES}}
            options = choices[name][name_of_site] = {k: runner.options(g, dev, site, centres) for k, g in bg.items()}
            locked = policies[name][name_of_site] = {
                k: runner.pick(bg[k], site, v, max(v[1])) for k, v in options.items()}
            print(name, name_of_site, {k: p["matched"] for k, p in locked.items()}, flush=True)

    report["shared_test_budget"] = {}
    for profile, part in (("home", "reviewed"), ("hospital", "test")):
        common = set.intersection(*(set(choices[n][profile][part][1]) for n in BASES))
        shared = max(common) if common else None
        report["shared_test_budget"][profile] = shared
        print("shared", profile, shared, flush=True)
        if shared is not None:
            for n in BASES:
                policies[n][profile]["shared_test"] = models[n].pick(
                    background[n][profile][part], sites[n][profile], choices[n][profile][part], shared)

    # Real recordings, challenge audio and test mixture event labels enter after the policies are locked.
    report["policies"] = study.finite(policies)
    study.save(WORK / "policies.json", report["policies"])
    negatives = confusers(wide.layout)
    mixes = {"home": wide.part(HOME.mixture_part), "hospital": wide.part(COCHL_TEST_MIX)}
    adult_sins = wide.part("sins_test")
    for name, runner in models.items():
        recordings = study.real(runner, wide.layout)
        negative_scores = {k: {clip: (runner.raw(f), f.row) for clip, f in clips.items()}
                           for k, clips in negatives.items()}
        report["bases"][name] = {}
        for profile, site in sites[name].items():
            main = runner.part(mixes[profile])
            groups = [(main, set(runner.det.keys))]
            if profile == "home":
                groups.append((runner.part(adult_sins), {"adult_cry"}))
            stages = {STOCK: {STOCK: site.thresholds[KEY]}, **{
                phase: p["thresholds"] for phase, p in policies[name][profile].items()}}
            compared = report["bases"][name][profile] = {}
            for stage, arms in stages.items():
                samples = compared[stage] = {}
                for arm, limits in arms.items():
                    summary = runner.real_stats(recordings, site, arm, limits)
                    if stage == STOCK:
                        ref = audits[name, profile]
                        assert summary["overall"] == ref["overall"] and summary["classes"] == ref["classes"]
                    samples[arm] = dict(real=summary, background={
                        k: runner.background(g, site, arm, limits) for k, g in background[name][profile].items()},
                        mixtures=runner.dataset_stats(groups, site, arm, limits),
                        explosion_mixtures=runner.subgroups(main, site, arm, limits),
                        challenge=runner.challenge(negative_scores, site, arm, limits))
    study.save(HERE / "results.json", report)


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("fit", "evaluate"))
    (fit if parser.parse_args().phase == "fit" else evaluate)()
