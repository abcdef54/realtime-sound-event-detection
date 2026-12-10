"""Causal score-history ablation on the frozen Strix 3.5 INT8 feature cache."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

from rsed.build import data
from rsed.build.evaluate import Events, collect
from rsed.build.recipe import STRIX_35
from rsed.build.sites import BuildContext, HOME, HOSPITAL
from rsed.build.splits import held, held_row, is_calibration_user, user_of
from rsed.build.system import Scored, System, stream_hours
from rsed.detector import Detector, Site, bundle_path, episode_starts
from rsed.detector.calibration import episode_counts, primary_threshold
from rsed.detector.sources import ScoringContext, sigmoid
from rsed.detector.spec import sha256
from rsed.reallife.evaluate import LAG_S, detection_delays, labelled_events
from rsed.recordings import RecordingStore

ROOT = Path(__file__).resolve().parents[4]
HISTORIES = (2, 8)
COCHL_TEST_MIX = "cochl_full_test_mix_w2_h1_hospital"
COCHL_TEST_STREAM = "cochl_full_test_stream_w2_h1_hospital"


class Replay(System):
    """Use precomputed probabilities with the repo's unchanged decision and mixture evaluators."""

    def probs(self, scored, site, key):
        return scored.raw[key]


def logits(system, scored, site):
    return {h.key: np.asarray(h.source.combine(scored.raw[h.key], site.params.get(h.key, {})), np.float32)
            for h in system.hazards}


def features(z, row, horizon):
    """Current logit, rise from past mean, past peak minus current, and fraction of past scores >= 0.5.

    The past excludes the current window and never crosses a recording boundary.
    All three history features are zero before the second window of a recording.
    """
    n = len(z)
    lagged = np.full((horizon, n), -np.inf, dtype=np.float32)
    for lag in range(1, min(n, horizon + 1)):
        lagged[lag - 1, lag:] = np.where(row[lag:] == row[:-lag], z[:-lag], -np.inf)
    valid = np.isfinite(lagged)
    count = valid.sum(axis=0)
    divisor = np.maximum(count, 1)
    mean = np.where(valid, lagged, 0).sum(axis=0) / divisor
    peak = lagged.max(axis=0)
    persistence = (lagged >= 0).sum(axis=0) / divisor
    return np.column_stack((z, np.where(count, z - mean, 0), np.where(count, peak - z, 0),
                            persistence)).astype(np.float32)


def labels(g, keys):
    hw = g.scored.hw
    overlap = np.minimum(hw.start_s + hw.meta["window_seconds"], hw.offset[hw.row]) - np.maximum(
        hw.start_s, hw.onset[hw.row])
    cls = g.hazard[hw.row]
    positive = (overlap >= data.LABEL_OVERLAP_S)[:, None] & (cls[:, None] == np.array(keys))
    ambiguous = (cls != "") & (overlap > 0) & (overlap < data.LABEL_OVERLAP_S)
    return positive, ~ambiguous


def in_calibration(row):
    return row.bg_key.startswith("cochl/Train/") and is_calibration_user(user_of(row))


def training_data(ctx):
    """Disjoint event-clip IDs for fitting and development, and no calibration-user background in fitting."""
    train, dev = [], []
    keys = set(ctx.system.keys)
    parts = ((data.TRAIN_MIX, keys - {"adult_cry", "baby_cry"}), ("baby_train", {"baby_cry"}),
             ("train", {"adult_cry"}), ("laughter_train", set()))
    merged = {c: h.key for h in ctx.system.hazards for c in h.source.merged_classes()}
    for part, allowed in parts:
        source = ctx.score(part)
        rows = source.hw.rows
        train_rows = np.array([not held_row(r) and not in_calibration(r)
                               and (not r.hazard or merged.get(r.hazard, r.hazard) in allowed
                                    or part == "laughter_train") for r in rows])
        dev_rows = np.array([bool(r.hazard) and held(r.event_clip)
                             and merged.get(r.hazard, r.hazard) in allowed for r in rows])
        train.append(ctx.events(source.select_rows(train_rows), allowed))
        if dev_rows.any():
            dev.append(ctx.events(source.select_rows(dev_rows), allowed))
    return train, dev


def fit_heads(system, train, site):
    raw = [logits(system, g.scored, site) for g in train]
    targets = [labels(g, system.keys) for g in train]
    y = np.concatenate([a[use] for a, use in targets])
    fitted = {}
    for n in HISTORIES:
        coeffs = {}
        for j, key in enumerate(system.keys):
            x = np.concatenate([features(z[key], g.scored.row, n)[use]
                                for z, g, (_, use) in zip(raw, train, targets)])
            scale = np.maximum(x.std(0), 1e-3)
            model = LogisticRegression(C=1.0, class_weight="balanced", solver="lbfgs", max_iter=250)
            model.fit(x / scale, y[:, j])
            coef = model.coef_[0] / scale
            if coef[0] <= 0:
                raise ValueError(f"{key}: fitted current-score coefficient must be positive")
            # Keep the original logit units for fallback and relabelling. Positive affine factors do not affect rank.
            coeffs[key] = np.asarray(coef[1:] / coef[0], dtype=np.float32)
        fitted[n] = coeffs
    coefficients = {str(n): {k: v.tolist() for k, v in w.items()} for n, w in fitted.items()}
    return fitted, dict(windows=len(y), positives=dict(zip(system.keys, y.sum(0).tolist())),
                        history_coefficients=coefficients)


def probability_options(raw, row, heads):
    out = {0: {k: sigmoid(z) for k, z in raw.items()}}
    for n, weights in heads.items():
        out[n] = {k: sigmoid(z + features(z, row, n)[:, 1:] @ weights[k]) for k, z in raw.items()}
    return out


def score_options(system, scored, site, heads):
    raw = logits(system, scored, site)
    return {n: Scored(scored.hw, p) for n, p in probability_options(raw, scored.row, heads).items()}


@dataclass(frozen=True)
class Policy:
    site: Site
    horizon: dict[str, int]


def for_policy(options, policy):
    return Scored(options[0].hw, {k: options[n].raw[k] for k, n in policy.horizon.items()})


def groups_for_policy(groups, options, policy):
    return [Events(for_policy(o, policy), g.hazard, g.level) for g, o in zip(groups, options)]


def measures(keys, records, baseline=None):
    out = {}
    for key in ("all", *keys):
        idx = [i for i, r in enumerate(records) if key in ("all", r["hazard"])]
        t = np.array([records[i]["aware"] for i in idx], dtype=float)
        any_t = np.array([records[i]["any"] for i in idx], dtype=float)
        hit = t <= 5
        result = dict(events=len(idx), hits_5s=int(hit.sum()), hits_10s=int((t <= 10).sum()),
                      hits_any_time=int(np.isfinite(t).sum()), any_class_hits_5s=int((any_t <= 5).sum()),
                      median_delay_5s=float(np.median(t[hit])) if hit.any() else None)
        if records and "strict_5s" in records[0]:
            result["strict_hits_5s"] = sum(records[i]["strict_5s"] for i in idx)
        if baseline is not None:
            before = np.array([baseline[i]["aware"] for i in idx], dtype=float)
            old_hit = before <= 5
            both = hit & old_hit
            difference = t[both] - before[both]
            result.update(gained_5s=int((hit & ~old_hit).sum()), lost_5s=int((old_hit & ~hit).sum()),
                          faster=int((difference < 0).sum()), slower=int((difference > 0).sum()),
                          median_paired_delay_change_s=float(np.median(difference)) if both.any() else None)
        out[key] = result
    out["macro_recall_5s"] = float(np.mean([r["hits_5s"] / r["events"]
                                           for k, r in out.items() if k != "all" and r["events"]]))
    return out


def window_ap(keys, groups):
    ys, ps = [], []
    for g in groups:
        y, use = labels(g, keys)
        ys.append(y[use])
        ps.append(np.column_stack([g.scored.raw[k] for k in keys])[use])
    y, p = np.concatenate(ys), np.concatenate(ps)
    by_class = {k: float(average_precision_score(y[:, i], p[:, i])) for i, k in enumerate(keys) if y[:, i].any()}
    return dict(by_class=by_class, macro=float(np.mean(list(by_class.values()))))


def matched_pair(rule, s, row, primary_limit, total_limit):
    """Match the primary count first and then cap the combined primary and fallback episodes."""
    p = primary_threshold(s, row, 1, min(primary_limit, total_limit), rule.primary)
    active = rule.primary(s >= p, row)
    evidence = np.where(active, np.inf, rule.fallback.score(s, row, active))
    thresholds = np.r_[np.unique(evidence[np.isfinite(evidence)]), np.float32(np.inf)]
    counts = episode_counts(evidence, row, thresholds)
    f = float(thresholds[np.flatnonzero(counts <= total_limit)[0]])
    return p, f


def alarm_summary(replay, scored, site):
    alert = replay.fired(scored, site)
    row = scored.row
    return dict(hours=stream_hours(scored.hw), episodes=int(episode_starts(alert.any(1), row).sum()),
                by_class={k: int(episode_starts(alert[:, i], row).sum()) for i, k in enumerate(replay.keys)})


def choose_policies(replay, bg, dev, cal_scores, dev_scores, site):
    keys = replay.keys
    release = Policy(site, dict.fromkeys(keys, 0))
    p_cap, class_cap = {}, {}
    for k in keys:
        p, combined = replay.rule(k).decide(cal_scores[0].raw[k], bg.row, *site.thresholds[k])
        p_cap[k], class_cap[k] = (int(episode_starts(v, bg.row).sum()) for v in (p, combined))
    total = replay.false_alarms(cal_scores[0], site)

    def quality(policy):
        rows = collect(replay, groups_for_policy(dev, dev_scores, policy), policy.site, relabel=True)
        stats = measures(keys, rows)
        return stats["macro_recall_5s"], stats["all"]["hits_5s"]

    def alarm_count(policy):
        return replay.false_alarms(for_policy(cal_scores, policy), policy.site)

    arms = {"released": release}
    for n, name in [(0, "current_recalibrated"), (2, "history_2"), (8, "history_8")]:
        horizon = dict.fromkeys(keys, n)
        pairs = {k: [matched_pair(replay.rule(k), cal_scores[n].raw[k], bg.row, p_cap[k], c)
                     for c in range(class_cap[k] + 1)] for k in keys}
        # Tightening a class may change where episodes overlap, so always check the union itself.
        cap = class_cap.copy()
        candidate = Policy(replace(site, thresholds={k: pairs[k][c] for k, c in cap.items()}), horizon)
        while alarm_count(candidate) > total:
            variants = []
            for k in keys:
                if cap[k] > 0:
                    pair = pairs[k][cap[k] - 1]
                    policy = replace(candidate, site=replace(site, thresholds=candidate.site.thresholds | {k: pair}))
                    variants.append((-alarm_count(policy), quality(policy), k, policy))
            _, _, key, candidate = max(variants, key=lambda entry: entry[:3])
            cap[key] -= 1
        arms[name] = candidate

    candidate = release
    best = quality(release)
    improved = True
    while improved:
        improved = False
        for k in keys:
            for name in ("released", "history_2", "history_8"):
                active = arms[name]
                policy = Policy(replace(site, thresholds=candidate.site.thresholds | {k: active.site.thresholds[k]}),
                                candidate.horizon | {k: active.horizon[k]})
                if alarm_count(policy) <= total and (q := quality(policy)) > best:
                    candidate, best, improved = policy, q, True
    arms["selective_history"] = candidate
    return arms


def real_recordings(det):
    store = replace(RecordingStore.named(), labels=ROOT / "research/real_life_labels")
    for slug in store.slugs():
        lab = store.labels_of(slug)
        if lab is None:
            continue
        with np.load(store.features_file(slug, STRIX_35.name)) as z:
            assert str(z["feature_model_sha256"]) == det.spec.files_sha256[det.spec.feature_model], slug
            f = det.features(z["main"], z["extra"])
        starts = store.window_starts(slug, det.spec.window_seconds, det.spec.hop_seconds)
        assert len(starts) == len(f), slug
        events = labelled_events(lab, {"label_map": det.spec.label_map()})
        yield slug, f, starts, events


def real_scores(det, site, heads, recordings):
    for slug, f, starts, events in recordings:
        ctx = ScoringContext(f, det.heads)
        raw = {h.key: np.asarray(h.source.logits(ctx, site.params.get(h.key, {})), np.float32)
               for h in det.spec.hazards}
        yield slug, starts, events, f.row, probability_options(raw, f.row, heads)


def real_replay(det, policy, scores):
    site = policy.site
    observations, episodes = [], 0
    for slug, starts, events, row, variants in scores:
        p = np.column_stack([variants[policy.horizon[k]][k] for k in det.keys])
        d = det.decide(p, row, site)
        episodes += int(d.onset.sum())
        doc = dict(hazards=d.keys, window_seconds=det.spec.window_seconds, window_starts=starts,
                   decisions={site.name: {"fired": d.fired}}, scores_by_set={site.name: d.scores})
        starts = np.asarray(starts)
        for e in events:
            key = e["hazard"]
            delay = starts + det.spec.window_seconds - e["start"]
            timely = (delay > 0) & (delay <= 5) & (starts < e["end"] + LAG_S)
            strict = bool((timely & d.fired[:, d.keys.index(key)]).any())
            observations.append(dict(slug=slug, hazard=key, strict_5s=strict,
                                     **detection_delays(doc, site.name, key, e["start"], e["end"])))
    return observations, episodes


def paired_ci(rows, base):
    _, index = np.unique([r["slug"].split("__", 1)[0].removeprefix("yt_") for r in rows], return_inverse=True)

    def hit(r):
        return int(r["aware"] is not None and r["aware"] <= 5)

    changes = np.bincount(index, weights=[hit(r) - hit(b) for r, b in zip(rows, base)])
    total = np.bincount(index)
    draws = np.random.default_rng(2026).integers(len(total), size=(10000, len(total)))
    return np.quantile(changes[draws].sum(1) / total[draws].sum(1), [0.025, 0.975]).tolist()


def dump(path, doc):
    path.write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    det = Detector.load(bundle_path(STRIX_35.name))
    rules = (det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    system, replay = System(*rules), Replay(*rules)
    cache = data.FeatureCache(STRIX_35.features_key, det.layout, STRIX_35.window_features)
    ctx = BuildContext(system, cache, det.heads, det.heads)
    print("Scoring training, development and calibration windows", flush=True)
    train, dev = training_data(ctx)
    stream = ctx.score(data.TRAIN_STREAM)
    hospital_cal = HOSPITAL._draws(stream)
    train_bg = HOSPITAL.without_hazards(stream)
    train_bg = train_bg.select_rows(np.array([not (held(user_of(r)) or in_calibration(r))
                                            for r in train_bg.hw.rows]))
    train.append(ctx.events(train_bg, set()))
    del stream, train_bg
    datasets = [(HOME, [ctx.score(HOME.calibration_part)]), (HOSPITAL, hospital_cal)]
    fitted, policies = {}, {}
    result = dict(detector=STRIX_35.name, spec_sha256=sha256(det.bundle / "spec.json"), sites={})
    for protocol, draws in datasets:
        name = protocol.name
        heads, fit = fit_heads(system, train, det.site(name))
        fitted[name], policies[name] = heads, []
        result["sites"][name] = dict(released_draw=protocol.device_index, fit=fit, draws=[])
        for i, bg in enumerate(draws):
            site = det.site(name) if i == protocol.device_index else system.calibrate(bg, name)
            cal_scores = score_options(system, bg, site, heads)
            dev_scores = [score_options(system, g.scored, site, heads) for g in dev]
            arms = choose_policies(replay, bg, dev, cal_scores, dev_scores, site)
            policies[name].append((site, arms))
            entry = {}
            for arm, policy in arms.items():
                calib = alarm_summary(replay, for_policy(cal_scores, policy), policy.site)
                groups = groups_for_policy(dev, dev_scores, policy)
                entry[arm] = dict(horizon=policy.horizon, calibration=calib, source_params=site.params,
                                  thresholds={k: [v if np.isfinite(v) else None for v in pair]
                                              for k, pair in policy.site.thresholds.items()},
                                  development=measures(det.keys, collect(replay, groups, policy.site, True)),
                                  development_ap=window_ap(det.keys, groups))
                assert calib["episodes"] <= entry["released"]["calibration"]["episodes"]
            result["sites"][name]["draws"].append(entry)
            print(name, i, "development hits", {a: x["development"]["all"]["hits_5s"] for a, x in entry.items()},
                  "selection", arms["selective_history"].horizon, flush=True)
    dump(args.output / "frozen.json", result)

    print("Testing frozen policies", flush=True)
    keys = set(det.keys)
    inputs = {
        "home": (ctx.score(HOME.background_part), [ctx.events(ctx.score(HOME.mixture_part), keys),
                                                  ctx.events(ctx.score("sins_test"), {"adult_cry"})]),
        "hospital": (HOSPITAL.without_hazards(ctx.score(HOSPITAL.background_part)),
                     [ctx.events(ctx.score(COCHL_TEST_MIX), keys)]),
    }
    coch_test_bg = ctx.score(COCHL_TEST_STREAM)
    recordings = list(real_recordings(det))
    assert len(recordings) == 98 and sum(len(r[-1]) for r in recordings) == 353
    result["real_recordings"] = len(recordings)
    for name, draws in policies.items():
        bg, groups = inputs[name]
        for i, (site, arms) in enumerate(draws):
            heads = fitted[name]
            bg_scores = score_options(system, bg, site, heads)
            mix_scores = [score_options(system, g.scored, site, heads) for g in groups]
            coch_scores = score_options(system, coch_test_bg, site, heads) if name == "hospital" else None
            real = list(real_scores(det, site, heads, recordings))
            entry = result["sites"][name]["draws"][i]
            for arm, policy in arms.items():
                mixes = groups_for_policy(groups, mix_scores, policy)
                records = collect(replay, mixes, policy.site, True)
                observations, episodes = real_replay(det, policy, real)
                if arm == "released":
                    mix_base, real_base = records, observations
                info = entry[arm]
                info.update(test_background=alarm_summary(replay, for_policy(bg_scores, policy), policy.site),
                            test_mixtures=measures(det.keys, records, mix_base),
                            test_window_ap=window_ap(det.keys, mixes),
                            real=measures(det.keys, observations, real_base), real_alert_episodes=episodes,
                            paired_ci95=paired_ci(observations, real_base))
                if coch_scores is not None:
                    info["cochl_test_background_unreviewed"] = alarm_summary(
                        replay, for_policy(coch_scores, policy), policy.site)
            ref = entry["released"]
            if i == result["sites"][name]["released_draw"]:
                assert (ref["test_background"]["episodes"], ref["real"]["all"]["hits_5s"]) == (
                    (5, 267) if name == "home" else (8, 227))
            print(name, i, "test alarms, mixture hits, real hits",
                  {a: (x["test_background"]["episodes"], x["test_mixtures"]["all"]["hits_5s"],
                       x["real"]["all"]["hits_5s"]) for a, x in entry.items()}, flush=True)
    dump(args.output / "results.json", result)


if __name__ == "__main__":
    main()
