"""Validate the four-input explosion refit under the quiet profile."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

import study_explosion as exp
import quiet
from rsed.build import data
from rsed.build.sites import HOME
from rsed.datasets.sins import SPLIT_DAYS
from rsed.detector import Detector, bundle_path
from rsed.detector.features import FeatureLayout
from rsed.detector.head import LinearHead
from rsed.hazards.events import HazardEvent
from rsed.hazards.mixtures import build_mixtures, sins_backgrounds

HERE = Path(__file__).resolve().parent
WORK = exp.WORK / "quiet_refit"
REFIT = "refit"
ALTERNATIVES = {"calibration_12_1": (12, 1), "calibration_11_0": (11, 0), "sins_test_6_0": (6, 0)}


def development_rows():
    """Same held-out event sources as the first study, mixed over quiet SINS tune audio."""
    rows = data.manifest(data.TRAIN_MIX).rows
    clips = {(r.hazard, r.event_source, r.event_clip): r for r in rows
             if r.hazard in (exp.KEY, "fireworks") and exp.study.bench.held(r.event_clip)}
    events = [HazardEvent(r.hazard, r.event_source, "test", r.event_clip, r.event_ref, r.event_start, r.event_end)
              for r in clips.values()]
    calibration = {r.bg_key for r in data.manifest(HOME.calibration_part).rows}
    bg = [b for b in sins_backgrounds("data/sins", "tune", 6)
          if b.key.split("/")[1][:8] in SPLIT_DAYS["tune"][1:] and b.key not in calibration]
    levels = (0, 6, 10, 20, 30)
    return [r for r in build_mixtures(events, bg, "test", "quiet-explosion-dev", ebrs=levels) if r.hazard]


def prepare(workers):
    WORK.mkdir(parents=True, exist_ok=True)
    if not quiet.MODEL.is_file() or not (quiet.WORK / "extra_background.npz").is_file():
        quiet.prepare(workers)
    quiet.extract_rows(development_rows(), WORK / "development.npz", workers)


def evaluate():
    exp.torch.set_num_threads(2)
    det = Detector.load(bundle_path("strix_3.7_quiet"))
    site = det.site(HOME.name)
    wide = exp.cache()
    wide_meta = json.loads(exp.recipe().feature_metadata.read_text())
    report = json.loads((HERE / "results.json").read_text())
    wide_sha = hashlib.sha256(exp.recipe().feature_model.read_bytes()).hexdigest()
    assert wide_sha == report["graph_sha256"]
    witness = exp.WORK / f"{REFIT}.npz"
    fit = LinearHead.load(witness)
    assert fit.meta == report["training"][REFIT]
    heads = {REFIT: fit}
    runner = exp.ExplosionStudy(det, heads, wide_meta, wide.layout)
    compact_meta = json.loads(quiet.METADATA.read_text())
    compact = FeatureLayout.load(quiet.METADATA)
    update = exp.ExplosionStudy(det, heads, compact_meta, compact)
    for whole, cut in zip(runner.cols, update.cols, strict=True):
        assert wide.layout.scale[whole] == compact.scale[cut]
        assert wide.layout.zero_point[whole] == compact.zero_point[cut]

    dev = update.part(quiet.extracted(WORK / "development.npz", compact))
    cal = runner.part(wide.part(HOME.calibration_part))
    test = runner.part(wide.part(HOME.background_part))
    backgrounds = {"calibration": cal, "sins_test": test}
    centre = {exp.STOCK: site.thresholds[exp.KEY],
              REFIT: runner.centre(cal, runner.scores_for(cal, site, REFIT))}
    policies = {}
    for name, cap in ALTERNATIVES.items():
        g = cal if name.startswith("calibration") else test
        options = runner.options(g, dev, site, centre, cap=cap)
        assert cap in options[1], (name, sorted(options[1]))
        policies[name] = runner.pick(g, site, options, cap)
    print("Thresholds locked", {k: v["matched"] for k, v in policies.items()}, flush=True)
    locked = exp.study.finite(policies)
    exp.study.save(WORK / "locked.json", locked)

    # Out-of-sample recordings and test mixtures are scored after all policies have been saved.
    recordings = exp.study.real(runner, wide.layout)
    extra = update.part(quiet.extracted(quiet.WORK / "extra_background.npz", compact))
    backgrounds["sins_extra"] = extra
    mix = runner.part(wide.part(HOME.mixture_part))
    adult = runner.part(wide.part("sins_test"))
    groups = [(mix, set(det.keys)), (adult, {"adult_cry"})]
    negatives = {k: {clip: (runner.raw(f), f.row) for clip, f in clips.items()}
                 for k, clips in exp.confusers(wide.layout).items()}
    original = site.thresholds[exp.KEY]
    phases = {"shipping": {exp.STOCK: original}, **{k: v["thresholds"] for k, v in policies.items()}}
    results = {}
    for stage, arms in phases.items():
        compared = results[stage] = {}
        for arm, limits in arms.items():
            compared[arm] = dict(
                background={k: runner.background(g, site, arm, limits) for k, g in backgrounds.items()},
                real=runner.real_stats(recordings, site, arm, limits),
                mixtures=runner.dataset_stats(groups, site, arm, limits),
                explosion_mixtures=runner.subgroups(mix, site, arm, limits),
                challenge=runner.challenge(negatives, site, arm, limits))
        if REFIT in arms:
            compared[REFIT]["paired_vs_shipping"] = quiet.bootstrap(
                runner, recordings, site, original, REFIT, arms[REFIT], target=exp.KEY)
            compared[REFIT]["paired_vs_matched_stock"] = quiet.bootstrap(
                runner, recordings, site, arms[exp.STOCK], REFIT, arms[REFIT], target=exp.KEY)

    old = report["bases"]["strix_3.7_quiet"]["home"]["released"][exp.STOCK]
    ship = results["shipping"][exp.STOCK]
    assert ship["real"] == old["real"] and ship["mixtures"] == old["mixtures"]
    assert ship["background"]["sins_test"] == old["background"]["reviewed"]
    assert len(extra.hw.rows) == 480
    exp.study.save(HERE / "quiet_refit_results.json", dict(
        development_sources=len({r.event_clip for r in dev.hw.rows}), development_mixtures=len(dev.hw.rows),
        extra_background_minutes=len(extra.hw.rows), wide_graph_sha256=wide_sha,
        compact_graph_sha256=hashlib.sha256(quiet.MODEL.read_bytes()).hexdigest(),
        refit_sha256=hashlib.sha256(witness.read_bytes()).hexdigest(), policies=locked, results=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "evaluate"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.phase == "prepare":
        prepare(args.workers)
    else:
        evaluate()
