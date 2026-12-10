"""Compare glass-event recall and false-alarm episodes with frozen Strix 3.5."""

from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from rsed.build import data, freeze
from rsed.build.evaluate import collect, event_hits
from rsed.build.recipe import STRIX_35
from rsed.build.sites import BuildContext, SiteRun, held_out_events
from rsed.build.system import Scored, stream_hours
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.calibration import calibrate, one_window_threshold
from rsed.detector.head import LinearHead
from rsed.reallife.evaluate import LAG_S, labelled_events
from rsed.recordings import RecordingStore, write_json

from score import ROOT, use_row

KEY = "glass_break"


def read_scores(path, part):
    hw = data._windows_of(part)
    hw = hw.select_rows(np.array([use_row(part, r) for r in hw.rows]))
    with np.load(path / f"{part}.npz") as z:
        expected = np.bincount(hw.row, minlength=len(hw.rows))
        np.testing.assert_array_equal(z["lengths"], expected[expected > 0])
        scores = z["scores"]
        assert len(scores) == len(hw.row) and np.all((scores >= 0) & (scores <= 1))
        return Scored(hw, {KEY: scores})


def hit_real(recordings, alerts):
    hits = 0
    by_source = {}
    for (slug, source, starts, events), fired in zip(recordings, alerts, strict=True):
        for event in events:
            t = starts + 2 - event["start"]
            hit = bool((fired & (t > 0) & (t <= 5) & (starts < event["end"] + LAG_S)).any())
            current = by_source.setdefault(source, [0, 0])
            current[0] += int(hit)
            current[1] += 1
            hits += int(hit)
    return dict(hits=hits, events=sum(x[1] for x in by_source.values()), by_source=by_source)


def hits_mixtures(mix, alert, fallback=None):
    _, delay = event_hits(alert, mix, LAG_S)
    if fallback is not None:
        _, delayed = event_hits(fallback, mix, LAG_S)
        delay = np.fmin(delay, delayed)
    positive = np.array([r.hazard == KEY for r in mix.hw.rows])
    detected = delay <= 5
    stats = dict(hits=int(detected[positive].sum()), events=int(positive.sum()))
    stats["by_ebr"] = {str(level): [int(detected[mask].sum()), int(mask.sum())]
                       for level in sorted({r.ebr for r in mix.hw.rows if r.hazard == KEY})
                       if np.any(mask := positive & np.array([r.ebr == level for r in mix.hw.rows]))}
    return stats


def alarm_count(alert, scored):
    return int(episode_starts(alert, scored.row).sum())


def confirmation_score(values, row):
    """Second-largest score of the last three windows in the same recording."""
    prev = np.r_[-1, np.where(row[1:] == row[:-1], values[:-1], -1)]
    earlier = np.r_[-1, -1, np.where(row[2:] == row[:-2], values[:-2], -1)][:len(row)]
    return np.maximum(np.minimum(values, prev), np.maximum(np.minimum(values, earlier), np.minimum(prev, earlier)))


def recordings_of(store, det, slugs):
    recordings = []
    data_rows = []
    for slug in slugs:
        labels = store.labels_of(slug)
        starts = np.asarray(store.window_starts(slug, 2, 1))
        source = slug.split("__")[0] if slug.startswith("yt_") else slug
        events = [e for e in labelled_events(labels, {"label_map": det.spec.label_map()}) if e["hazard"] == KEY]
        recordings.append((slug, source, starts, events))
        with np.load(store.features_file(slug, STRIX_35.name)) as z:
            assert str(z["feature_model_sha256"]) == det.spec.files_sha256[det.spec.feature_model]
            data_rows.append(det.features(z["main"], z["extra"]))
    return recordings, data_rows


def measure_strix(det, store, slugs):
    recordings, features = recordings_of(store, det, slugs)
    directory = STRIX_35.work_dir / "heads"
    held = {name: LinearHead.load(directory / f"{name}_held.npz") for name in det.heads}
    for name, head in det.heads.items():
        cached = LinearHead.load(directory / f"{name}_final.npz")
        for field in ("mean", "std", "weight", "bias"):
            np.testing.assert_array_equal(getattr(cached, field), getattr(head, field))
    cache = data.FeatureCache(STRIX_35.features_key, det.layout, STRIX_35.window_features)
    ctx = BuildContext(freeze.system_of(STRIX_35), cache, det.heads, held)
    runs = [SiteRun(protocol, protocol.load(ctx)) for protocol in STRIX_35.sites]
    prepared = freeze.Prepared(cache, {"final": det.heads, "held": held}, {}, ctx, runs,
                               held_out_events(ctx, STRIX_35.held_out_parts))
    system, _ = freeze.calibrate(STRIX_35, prepared)
    i = det.keys.index(KEY)
    out = {}
    for run in prepared.runs:
        protocol = run.protocol
        site = det.site(protocol.name)
        bg = protocol.background(run.data)
        glasses = system.fired(bg, site)[:, i]
        groups = run.data.groups if site.name == "home" else prepared.held_events
        draws = run.cals if site.name == "home" else run.held_cals
        mixtures = []
        for draw in draws:
            rows = [r for r in collect(system, groups, draw, relabel=True) if r["hazard"] == KEY]
            mixtures.append(dict(hits=sum(r["aware"] <= 5 for r in rows), events=len(rows)))
        real = hit_real(recordings, [det.run(f, site).fired[:, i] for f in features])
        out[site.name] = dict(background_hours=stream_hours(bg.hw), background_alarms=alarm_count(glasses, bg),
                              mixtures=mixtures, real=real)
    assert out["home"]["real"]["hits"] == 16 and out["hospital"]["real"]["hits"] == 7
    return recordings, out


def measure_candidate(path, recordings, baseline):
    with np.load(path / "real.npz") as z:
        assert z["slugs"].tolist() == [r[0] for r in recordings]
        np.testing.assert_array_equal(z["lengths"], np.array([len(r[2]) for r in recordings]))
        real = np.split(z["scores"], np.cumsum(z["lengths"])[:-1])
    out = {}
    rule = freeze.system_of(STRIX_35).rule(KEY)
    for protocol in STRIX_35.sites:
        name = protocol.name
        cal = read_scores(path, protocol.calibration_part)
        bg = read_scores(path, protocol.background_part)
        bg = protocol.without_hazards(bg)
        draws = protocol._draws(cal) if name == "hospital" else [cal]
        mix = read_scores(path, data.SINS_PARTS["home_mix"] if name == "home" else data.TRAIN_MIX)
        nominal = []
        for draw in draws:
            thresholds = calibrate(draw.raw[KEY], draw.row, stream_hours(draw.hw), STRIX_35.budget_per_hour, rule)
            _, bg_alert = rule.decide(bg.raw[KEY], bg.row, *thresholds)
            prim, mix_alert = rule.decide(mix.raw[KEY], mix.row, *thresholds)
            nominal.append(dict(thresholds=[v if np.isfinite(v) else None for v in thresholds],
                                background_alarms=alarm_count(bg_alert, bg),
                                mixtures=hits_mixtures(mix, prim, mix_alert & ~prim),
                                real=hit_real(recordings, [rule.decide(r, np.zeros(len(r)), *thresholds)[1]
                                                           for r in real])))
        hours = stream_hours(bg.hw)
        assert np.isclose(hours, baseline[name]["background_hours"])
        expected = baseline[name]["background_alarms"]
        confirmed = {}
        for mode in ("one_window", "two_of_three"):
            control, events, replay = bg.raw[KEY], mix.raw[KEY], real
            if mode == "two_of_three":
                control = confirmation_score(control, bg.row)
                events = confirmation_score(events, mix.row)
                replay = [confirmation_score(r, np.zeros(len(r))) for r in real]
            threshold = one_window_threshold(control, bg.row, hours, (expected + 0.25) / hours)
            matched = dict(threshold=threshold, background_alarms=alarm_count(control >= threshold, bg),
                           mixtures=hits_mixtures(mix, events >= threshold),
                           real=hit_real(recordings, [r >= threshold for r in replay]))
            assert matched["background_alarms"] <= expected
            assert matched["mixtures"]["events"] == baseline[name]["mixtures"][0]["events"]
            confirmed[mode] = matched
        ceiling = bg.raw[KEY] == bg.raw[KEY].max()
        out[name] = dict(matched=confirmed["one_window"], matched_two_of_three=confirmed["two_of_three"],
                         nominal_draws=nominal, device_index=protocol.device_index,
                         background_windows=len(bg.row), windows_at_maximum=int(ceiling.sum()),
                         alarms_at_maximum=alarm_count(ceiling, bg))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("results/pretrained_glass"))
    parser.add_argument("--models", nargs="+", default=["nxp", "edge_impulse", "infineon"])
    args = parser.parse_args()
    det = Detector.load(bundle_path(STRIX_35.name))
    store = replace(RecordingStore.named(), labels=ROOT / "research/real_life_labels")
    slugs = [s for s in store.slugs() if (store.labels / f"{s}.json").is_file()]
    recordings, baseline = measure_strix(det, store, slugs)
    out = {"recordings": len(recordings), "strix_3.5": baseline, "models": {}}
    for model in args.models:
        out[model] = measure_candidate(args.cache / model, recordings, baseline)
        out["models"][model] = json.loads((args.cache / model / "model.json").read_text())
    write_json(args.cache / "comparison.json", out)
    for name in ("strix_3.5", *args.models):
        for site, metrics in out[name].items():
            metrics = metrics.get("matched", metrics)
            print(name, site, metrics["background_alarms"], metrics["real"]["hits"],
                  metrics["mixtures"], flush=True)


if __name__ == "__main__":
    main()
