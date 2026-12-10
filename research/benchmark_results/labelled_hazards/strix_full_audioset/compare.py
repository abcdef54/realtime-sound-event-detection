"""Refit the same Strix 3.5 linear-head recipes on 23 and 527 quantized logits."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from rsed.build import data
from rsed.build.recipe import STRIX_35
from rsed.build.sites import BuildContext, HOME, HOSPITAL
from rsed.build.splits import held
from rsed.build.system import System, stream_hours
from rsed.build.training import train_linear_head
from rsed.detector import Detector, Site, bundle_path, episode_starts
from rsed.detector.features import FeatureLayout
from rsed.detector.head import LinearHead
from rsed.detector.sources import ScoringContext, sigmoid
from rsed.recordings import RecordingStore
from rsed.reallife.evaluate import LAG_S, detection_delays, labelled_events

from extract_features import COCHL_TEST_MIX, COCHL_TEST_STREAM, OUT, recipe

LABELS = Path(__file__).resolve().parents[3] / "real_life_labels"


def cache_for(variant, detector):
    r = recipe()
    if variant == 23:
        return data.FeatureCache(r.features_key, detector.layout, OUT / "cache_23")
    return data.FeatureCache(r.features_key, FeatureLayout.load(r.feature_metadata), r.window_features)


def train(cache, variant):
    report = {}
    directory = OUT / str(variant)
    directory.mkdir(parents=True, exist_ok=True)
    for h in STRIX_35.heads:
        source = (lambda _: main_data) if h.training.uses() else None
        d = h.training.build(cache, h, source)
        validation = d.val if h.fit == "hold_out_ap" else None
        options = dict(weight_decays=h.weight_decays, feature=f"blocks+{variant}_logits", device="cpu")
        if validation is None:
            head, stats = train_linear_head(d.x, d.y, list(h.outputs), **options)
        else:
            head, stats = train_linear_head(d.x[~validation], d.y[~validation], list(h.outputs),
                                            d.x[validation], d.y[validation], **options)
        report[h.name] = stats
        head.save(directory / h.file)
        print(variant, h.name, stats["n_train"], stats["weight_decay"], flush=True)
        if h.name == "main":
            main_data = d
        elif h.name == "baby_cry":
            del main_data
        del d
    (directory / "training.json").write_text(json.dumps(report, indent=2) + "\n")


def probabilities(system, scored, site):
    return np.column_stack([system.probs(scored, site, k) for k in system.keys])


def shifted(site, system, family, delta):
    if delta == 0:
        return site
    thresholds = {}
    for k, (primary, fallback) in site.thresholds.items():
        if family in ("primary", "both"):
            z = np.log(primary / (1 - primary)) if 0 < primary < 1 else (np.inf if primary else -np.inf)
            primary = float(sigmoid(np.float32(z - delta)))
        if family in ("fallback", "both"):
            fallback -= system.rule(k).fallback.windows * delta
        thresholds[k] = primary, fallback
    return Site(site.name, site.description, thresholds, site.params)


def fire(system, probs, row, site, relabel=True):
    active = np.column_stack([system.rule(k).decide(probs[:, j], row, *site.thresholds[k])[1]
                              for j, k in enumerate(system.keys)])
    if relabel:
        for rule in system.relabelling:
            rule.apply(active, probs, system.keys)
    return active


def episode_count(active, row):
    return int(episode_starts(active.any(1), row).sum())


def bg_stats(system, g, p, site):
    active = fire(system, p, g.row, site)
    hours = stream_hours(g.hw)
    count = episode_count(active, g.row)
    return dict(hours=hours, episodes=count, episodes_per_hour=count / hours,
                classes={k: int(episode_starts(active[:, j], g.row).sum()) for j, k in enumerate(system.keys)})


def event_delays(hw, active):
    delta = hw.start_s + hw.meta["window_seconds"] - hw.onset[hw.row]
    eligible = active & (delta > 0) & (hw.start_s < hw.offset[hw.row] + LAG_S)
    delay = np.full(len(hw.rows), np.inf)
    np.minimum.at(delay, hw.row[eligible], delta[eligible])
    return delay


def metrics(delays):
    d = np.asarray(delays, dtype=float)
    timely = d[d <= 5]
    return dict(events=len(d), hits_5s=len(timely), hits_10s=int((d <= 10).sum()),
                hits_any=int(np.isfinite(d).sum()),
                latency_5s=dict(median=float(np.median(timely)), mean=float(timely.mean()),
                                min=float(timely.min()), max=float(timely.max())) if len(timely) else None)


def mixture_stats(system, groups, site):
    rows = []
    for group, probs in groups:
        g = group.scored
        active = fire(system, probs, g.row, site)
        for j, k in enumerate(system.keys):
            mask = group.hazard == k
            hits = event_delays(g.hw, active[:, j])[mask]
            rows.extend(zip([k] * len(hits), group.level[mask], hits))
    return dict(overall=metrics([r[2] for r in rows]), classes={
        k: metrics([r[2] for r in rows if r[0] == k]) for k in system.keys},
        ebr={str(s): metrics([r[2] for r in rows if r[1] == s]) for s in sorted({r[1] for r in rows})})


def real_data(system, heads, detector, layout, variant, params):
    store = RecordingStore.named()
    rows = []
    for slug in store.slugs():
        path = LABELS / f"{slug}.json"
        if not path.exists():
            continue
        with np.load(OUT / "real" / f"{slug}.npz") as cache:
            extra = cache["extra"] if variant == 527 else cache["extra"][:, :4]
            f = layout.dequantise(cache["main"], extra)
        ctx = ScoringContext(f, heads)
        p = np.column_stack([sigmoid(np.asarray(h.source.logits(ctx, params.get(h.key, {})), np.float32))
                             for h in system.hazards])
        starts = store.window_starts(slug, STRIX_35.window_seconds, STRIX_35.hop_seconds)
        assert len(starts) == len(p)
        events = labelled_events(json.loads(path.read_text()), {"label_map": detector.spec.label_map()})
        rows.append((p, starts, events))
    assert len(rows) == 98 and sum(len(r[2]) for r in rows) == 353
    return rows


def real_stats(system, rows, site):
    delays = {k: [] for k in system.keys}
    for p, starts, events in rows:
        active = fire(system, p, np.zeros(len(p), int), site)
        doc = dict(hazards=system.keys, window_seconds=2, decisions={"x": {"fired": active}},
                   window_starts=starts, scores_by_set={"x": p})
        for e in events:
            k = e["hazard"]
            delays[k].append(detection_delays(doc, "x", k, e["start"], e["end"])["aware"])
    return dict(overall=metrics([t for v in delays.values() for t in v]),
                classes={k: metrics(t) for k, t in delays.items()})


def development(ctx):
    merged = {part: h.key for h in ctx.system.hazards for part in h.source.merged_classes()}
    parts = ((data.TRAIN_MIX, set(ctx.system.keys) - {"baby_cry", "adult_cry"}),
             ("baby_train", {"baby_cry"}), ("train", {"adult_cry"}))
    groups = []
    for part, allowed in parts:
        g = ctx.score(part)
        keep = np.array([bool(r.hazard) and held(r.event_clip)
                         and merged.get(r.hazard, r.hazard) in allowed
                         and int(hashlib.sha256(r.event_clip.encode()).hexdigest(), 16) % 2 == 0
                         for r in g.hw.rows])
        groups.append(ctx.events(g.select_rows(keep), allowed))
    return groups


def match(system, site, g, p, tune, target):
    """Sweep threshold offsets, selecting on detector burden and development recall."""
    settings = [("both", 0.0, site)]
    for family in ("both", "primary", "fallback"):
        settings.extend((family, float(delta), shifted(site, system, family, delta))
                        for delta in np.linspace(-1.5, 1.5, 151) if delta)
    counts = [(episode_count(fire(system, p, g.row, s, relabel=False), g.row), f, d, s)
              for f, d, s in settings]
    feasible = [item for item in counts if item[0] <= target]
    attainable = max((x[0] for x in feasible), default=min(x[0] for x in counts))

    def rank(x):
        scores = mixture_stats(system, tune, x[3])
        selected = [a["hits_5s"] / a["events"] for a in scores["classes"].values() if a["events"]]
        return np.mean(selected), scores["overall"]["hits_5s"], -abs(x[2])

    count, family, delta, winner = max((x for x in counts if x[0] == attainable), key=rank)
    return dict(family=family, delta=delta, target=target, attained=count), winner


def evaluate(cache, variant, detector):
    heads = {h.name: LinearHead.load(OUT / str(variant) / h.file) for h in STRIX_35.heads}
    sys = System(detector.spec.hazards, detector.spec.fallback, detector.spec.budget_per_hour, detector.spec.relabelling)
    ctx = BuildContext(sys, cache, heads, heads)
    dev = development(ctx)
    output = {}
    for protocol in (HOME, HOSPITAL):
        name = protocol.name
        cal = ctx.score(protocol.calibration_part)
        if protocol is HOSPITAL:
            cal = protocol._draws(cal)[protocol.device_index]
        site = sys.calibrate(cal, name)
        p_cal = probabilities(sys, cal, site)
        bg = {"reviewed": protocol.without_hazards(ctx.score(protocol.background_part))}
        if protocol is HOSPITAL:
            bg["test"] = ctx.score(COCHL_TEST_STREAM)
        p_bg = {k: probabilities(sys, g, site) for k, g in bg.items()}
        tune = [(g, probabilities(sys, g.scored, site)) for g in dev]
        groups = [ctx.events(ctx.score(protocol.mixture_part if protocol is HOME else COCHL_TEST_MIX), set(sys.keys))]
        if protocol is HOME:
            g = ctx.score("sins_test")
            groups.append(ctx.events(g, {"adult_cry"}))
        test = [(g, probabilities(sys, g.scored, site)) for g in groups]
        recs = real_data(sys, heads, detector, cache.layout, variant, site.params)
        primary = {"stock_policy": ({}, site)}
        primary["calibration_matched"] = match(sys, site, cal, p_cal, tune, 14 if protocol is HOME else 15)
        primary["reviewed_matched"] = match(sys, site, bg["reviewed"], p_bg["reviewed"], tune,
                                             5 if protocol is HOME else 8)
        if protocol is HOSPITAL:
            primary["test_matched"] = match(sys, site, bg["test"], p_bg["test"], tune, 10)
        output[name] = {}
        for k, (setting, chosen) in primary.items():
            thresholds = {c: [float(x) if np.isfinite(x) else None for x in pair]
                          for c, pair in chosen.thresholds.items()}
            output[name][k] = dict(setting=setting, thresholds=thresholds, source_params=chosen.params,
                                   calibration=bg_stats(sys, cal, p_cal, chosen),
                                   background={i: bg_stats(sys, q, p_bg[i], chosen) for i, q in bg.items()},
                                   mixtures=mixture_stats(sys, test, chosen), real=real_stats(sys, recs, chosen))
        print(variant, name, {k: (v["mixtures"]["overall"]["hits_5s"], v["real"]["overall"]["hits_5s"],
                                [b["episodes"] for b in v["background"].values()])
                              for k, v in output[name].items()}, flush=True)
    (OUT / f"comparison_{variant}.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("train", "evaluate"))
    parser.add_argument("variant", type=int, choices=(23, 527))
    args = parser.parse_args()
    torch.set_num_threads(3)
    detector = Detector.load(bundle_path(STRIX_35.name))
    cache = cache_for(args.variant, detector)
    if args.phase == "train":
        train(cache, args.variant)
    else:
        evaluate(cache, args.variant, detector)
