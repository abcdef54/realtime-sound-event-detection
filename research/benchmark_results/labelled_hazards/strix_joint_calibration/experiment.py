"""Joint threshold calibration of the frozen Strix 3.5 rules, using cached INT8 features."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from functools import lru_cache
import json
from math import lcm
from pathlib import Path

import numpy as np

from rsed.build import data
from rsed.build.evaluate import collect
from rsed.build.recipe import STRIX_35
from rsed.build.sites import BuildContext, HOME, HOSPITAL, held_out_events
from rsed.build.splits import is_calibration_user, user_of
from rsed.build.system import System, stream_hours
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.calibration import episode_counts
from rsed.detector.decision import row_starts
from rsed.detector.spec import sha256
from rsed.reallife.evaluate import detection_delays, labelled_events
from rsed.recordings import RecordingStore

ROOT = Path(__file__).resolve().parents[4]
COCHL_TEST_MIX = "cochl_full_test_mix_w2_h1_hospital"
COCHL_TEST_STREAM = "cochl_full_test_stream_w2_h1_hospital"
OFF = (2.0, float("inf"))


def bitset(windows):
    return int.from_bytes(np.packbits(windows, bitorder="little").tobytes(), "little")


def starts(bits, resets):
    return bits & (~(bits << 1) | resets)


def thresholds_at_caps(scores, row, cap):
    """Lowest threshold at each episode ceiling. +inf disables finite scores."""
    candidates = np.r_[np.unique(scores[np.isfinite(scores)]), np.float32(np.inf)]
    counts = episode_counts(scores, row, candidates)
    return {float(candidates[valid[0]]) for n in range(cap + 1)
            if (valid := np.flatnonzero(counts <= n)).size}


def primary_activation(probs, row, rule):
    """The k-th highest score in the last n windows within the same recording."""
    history = np.full((rule.n, len(row)), -np.inf, dtype=probs.dtype)
    history[0] = probs
    for lag in range(1, rule.n):
        history[lag, lag:] = np.where(row[lag:] == row[:-lag], probs[:-lag], -np.inf)
    index = rule.n - rule.k
    return np.partition(history, index, axis=0)[index]


@dataclass(frozen=True)
class Option:
    pair: tuple[float, float]
    background: int
    alarms: int
    primary: int
    fallback: int


def options(rule, bg, row, dev, dev_row, reference, cap):
    p_grid = thresholds_at_caps(primary_activation(bg, row, rule.primary), row, cap)
    p_grid = {(OFF[0] if p == np.inf else p) for p in p_grid} | {reference[0], OFF[0]}
    resets = bitset(row_starts(row))
    out = []
    for p in sorted(p_grid):
        primary = rule.primary(bg >= p, row)
        bg_fb = rule.fallback.score(bg, row, primary)
        union_score = np.where(primary, np.inf, bg_fb)
        # Count the combined episodes, including those joined by adjacent primary and fallback windows.
        grid = thresholds_at_caps(union_score, row, cap) | {OFF[1]}
        if p == reference[0]:
            grid.add(reference[1])
        dev_primary = rule.primary(dev >= p, dev_row)
        dev_fb = rule.fallback.score(dev, dev_row, dev_primary)
        dev_bits = bitset(dev_primary)
        for f in sorted(grid):
            bits = bitset(primary | (bg_fb >= f))
            out.append(Option((p, f), bits, starts(bits, resets).bit_count(), dev_bits, bitset(dev_fb >= f)))
    return out


def calibration_objective(system, groups, site, choices, row, hazard):
    """Count development events with the published episode and relabelling rules."""
    resets = bitset(row_starts(row))
    scores = {k: np.concatenate([system.probs(g.scored, site, k) for g in groups]) for k in system.keys}
    # Strix 3.5 has disjoint relabelling pairs, so each target depends on at most one donor choice.
    renamed = [k for r in system.relabelling for k in (r.rename, r.to)]
    assert len(set(renamed)) == len(renamed)
    outgoing = {r.rename: bitset(scores[r.to] >= r.theta) for r in system.relabelling}
    incoming = {r.to: r.rename for r in system.relabelling}
    eligible = {}
    for key in system.keys:
        valid = []
        for g in groups:
            hw = g.scored.hw
            win, hop = float(hw.meta["window_seconds"]), float(hw.meta["hop_seconds"])
            lag = system.rule(key).primary.span * hop
            on, off = hw.onset[hw.row], hw.offset[hw.row]
            end = hw.start_s + win
            valid.append((g.hazard[hw.row] == key) & (hw.start_s < off + lag) & (end > on) & (end - on <= 5))
        eligible[key] = bitset(np.concatenate(valid))

    @lru_cache(maxsize=None)
    def hits(key, index, donor_index):
        opt = choices[key][index]
        keep = ~outgoing.get(key, 0)
        p, f = opt.primary & keep, opt.fallback & keep
        if donor_index is not None:
            donor = incoming[key]
            source = choices[donor][donor_index]
            mask = outgoing[donor]
            p, f = p | (source.primary & mask), f | (source.fallback & mask)
        bits = (starts(p, resets) | starts(f, resets)) & eligible[key]
        active = np.unpackbits(np.frombuffer(bits.to_bytes((len(row) + 7) // 8, "little"), np.uint8),
                               bitorder="little", count=len(row)).astype(bool)
        return len(np.unique(row[active]))

    counts = {k: int((hazard == k).sum()) for k in system.keys}
    scale = lcm(*counts.values())
    assert all(counts.values())
    weights = {k: scale // n for k, n in counts.items()}

    def objective(selection):
        by_key = {k: hits(k, selection[k], selection.get(incoming.get(k))) for k in system.keys}
        return sum(by_key[k] * weights[k] for k in by_key), sum(by_key.values())

    return objective


def select(keys, choices, objective, reset_bits, cap, limits, seeds):
    """Coordinate search from both the released and silent policies, in both class orders."""
    def score(selection):
        union = 0
        for k in keys:
            union |= choices[k][selection[k]].background
        alarms = starts(union, reset_bits).bit_count()
        # A tighter cap may take several moves from the reference. Violation takes priority until feasible.
        return (-max(0, alarms - cap), *objective(selection), -alarms)

    winner, best = None, (-1, 0, 0, 0)
    for initial in seeds:
        for order in (keys, keys[::-1]):
            current = initial.copy()
            old = None
            value = score(current)
            while old != value:
                old = value
                for key in order:
                    for i, option in enumerate(choices[key]):
                        if option.alarms <= limits[key]:
                            candidate = current | {key: i}
                            rank = score(candidate)
                            if rank > value:
                                current, value = candidate, rank
            if value > best:
                winner, best = current, value
    assert winner is not None
    return winner, best[2], -best[3]


def calibrate_draw(system, bg, groups, baseline):
    base_alert = system.fired(bg, baseline, relabel=False)
    caps = dict(zip(system.keys, [int(episode_starts(v, bg.row).sum()) for v in base_alert.T]))
    total = system.false_alarms(bg, baseline)
    # A single hazard can have more onsets than the system when other alerts bridge its gaps.
    grid_cap = max(total, *caps.values())
    offsets = np.cumsum([0, *[len(g.scored.hw.rows) for g in groups]])
    row = np.concatenate([g.scored.row + offset for g, offset in zip(groups, offsets)])
    hazard = np.concatenate([g.hazard for g in groups])
    choices = {}
    for key in system.keys:
        dev = np.concatenate([system.probs(g.scored, baseline, key) for g in groups])
        choices[key] = options(system.rule(key), system.probs(bg, baseline, key), bg.row, dev,
                               row, baseline.thresholds[key], grid_cap)
    objective = calibration_objective(system, groups, baseline, choices, row, hazard)
    reference = {k: next(i for i, o in enumerate(choices[k]) if o.pair == baseline.thresholds[k]) for k in system.keys}
    silent = {k: next(i for i, o in enumerate(choices[k]) if o.pair == OFF) for k in system.keys}
    unbounded = {k: max(o.alarms for o in choices[k]) for k in system.keys}
    reset_bits = bitset(row_starts(bg.row))
    arms = {"shipped": (baseline, total)}
    for name, alarm_cap, limits in (("joint_per_class", total, caps),
                                    ("joint_pooled", total, unbounded),
                                    ("joint_pooled_75pct", total * 3 // 4, unbounded)):
        pick, dev_hits, alarms = select(system.keys, choices, objective, reset_bits,
                                        alarm_cap, limits, [reference, silent])
        policy = replace(baseline, thresholds={k: choices[k][pick[k]].pair for k in system.keys})
        assert system.false_alarms(bg, policy) == alarms
        assert sum(r["aware"] <= 5 for r in collect(system, groups, policy, True)) == dev_hits
        arms[name] = policy, alarm_cap
    assert sum(r["aware"] <= 5 for r in collect(system, groups, baseline, True)) == objective(reference)[1]
    return arms


def metrics(keys, records, baseline=None):
    """Each record has a class and aware/agnostic time to first detection."""
    report = {}
    for key in ("all", *keys):
        picked = [i for i, r in enumerate(records) if key in ("all", r["hazard"])]
        aware = np.array([records[i]["aware"] for i in picked], dtype=float)
        any_delay = np.array([records[i]["any"] for i in picked], dtype=float)
        found = aware <= 5
        info = dict(events=len(picked), class_hits_5s=int(found.sum()), class_hits_10s=int((aware <= 10).sum()),
                    class_hits_any_time=int(np.isfinite(aware).sum()), any_hits_5s=int((any_delay <= 5).sum()),
                    median_delay_s_within_5s=float(np.median(aware[found])) if found.any() else None)
        if baseline is not None:
            initial = np.array([baseline[i]["aware"] for i in picked], dtype=float)
            before = initial <= 5
            shared = before & found
            info.update(gained_5s=int((~before & found).sum()), lost_5s=int((before & ~found).sum()),
                        both_hit_5s=int(shared.sum()),
                        median_paired_delay_change_s=float(np.median(aware[shared] - initial[shared]))
                        if shared.any() else None)
        report[key] = info
    report["macro_recall_5s"] = float(np.mean([r["class_hits_5s"] / r["events"]
                                              for k, r in report.items() if k != "all" and r["events"]]))
    return report


def background(system, bg, site):
    alerts = system.fired(bg, site)
    count = int(episode_starts(alerts.any(axis=1), bg.row).sum())
    per = [int(episode_starts(v, bg.row).sum()) for v in alerts.T]
    hours = stream_hours(bg.hw)
    return dict(hours=hours, episodes=count, episodes_per_hour=count / hours,
                by_hazard=dict(zip(system.keys, per)))


def real_recordings(det):
    store = replace(RecordingStore.named(), labels=ROOT / "research/real_life_labels")
    spec = det.spec
    for slug in store.slugs():
        labels = store.labels_of(slug)
        if labels is None:
            continue
        with np.load(store.features_file(slug, STRIX_35.name)) as z:
            assert str(z["feature_model_sha256"]) == spec.files_sha256[spec.feature_model], slug
            features = det.features(z["main"], z["extra"])
        starts_s = store.window_starts(slug, spec.window_seconds, spec.hop_seconds)
        assert len(starts_s) == len(features), slug
        yield slug, features, starts_s, labelled_events(labels, {"label_map": spec.label_map()})


def real_observations(det, site, recordings):
    records, episodes = [], 0
    for slug, features, starts_s, events in recordings:
        decision = det.run(features, site)
        episodes += int(decision.onset.sum())
        review = {"hazards": decision.keys, "window_seconds": det.spec.window_seconds, "window_starts": starts_s,
                  "decisions": {site.name: {"fired": decision.fired}},
                  "scores_by_set": {site.name: decision.scores}}
        for e in events:
            times = detection_delays(review, site.name, e["hazard"], e["start"], e["end"])
            records.append(dict(slug=slug, hazard=e["hazard"], **times))
    return records, episodes


def paired_interval(records, baseline, repetitions=10000):
    """Bootstrap the recall difference by source recording, keeping its events together."""
    _, group = np.unique([r["slug"].split("__", 1)[0].removeprefix("yt_") for r in records], return_inverse=True)
    change = [int(r["aware"] is not None and r["aware"] <= 5)
              - int(b["aware"] is not None and b["aware"] <= 5) for r, b in zip(records, baseline)]
    delta, total = np.bincount(group, weights=change), np.bincount(group)
    rng = np.random.default_rng(2026)
    samples = rng.integers(len(total), size=(repetitions, len(total)))
    interval = np.quantile(delta[samples].sum(axis=1) / total[samples].sum(axis=1), [0.025, 0.975])
    return dict(source_recordings=len(total), ci95_recall_difference=interval.tolist())


def fit(ctx, det, output):
    print("Loading development mixtures and calibration backgrounds", flush=True)
    groups = held_out_events(ctx, STRIX_35.held_out_parts)
    home_cal = ctx.score(HOME.calibration_part)
    part = ctx.cache.part(HOSPITAL.calibration_part)
    part = part.select_rows(np.array([r.scene in HOSPITAL.scenes and is_calibration_user(user_of(r))
                                      for r in part.rows]))
    hospital_cal = HOSPITAL._draws(ctx.system.score(part, ctx.final))
    del part
    policies, frozen = {}, {}
    for protocol, draws in [(HOME, [home_cal]), (HOSPITAL, hospital_cal)]:
        policies[protocol.name], frozen[protocol.name] = [], []
        for draw, bg in enumerate(draws):
            if draw == protocol.device_index:
                base = det.site(protocol.name)
            else:
                base = ctx.system.calibrate(bg, protocol.name, protocol.description)
            arms = calibrate_draw(ctx.system, bg, groups, base)
            policies[protocol.name].append(arms)
            entry = {}
            for name, (site, cap) in arms.items():
                entry[name] = dict(calibration_cap=cap, sample=background(ctx.system, bg, site),
                                   development=metrics(ctx.system.keys, collect(ctx.system, groups, site, True)),
                                   thresholds={k: [v if np.isfinite(v) else None for v in pair]
                                               for k, pair in site.thresholds.items()},
                                   source_params=site.params)
            frozen[protocol.name].append(entry)
            print(protocol.name, "draw", draw, {name: (e["sample"]["episodes"], e["development"]["all"]["class_hits_5s"])
                                                  for name, e in entry.items()}, flush=True)
    # Freeze the selection before even loading test features or real-life labels.
    (output / "calibration.json").write_text(json.dumps(frozen, indent=2, allow_nan=False) + "\n")
    return policies, frozen


def evaluate(ctx, det, policies, frozen):
    system, keys = ctx.system, ctx.system.keys
    print("Thresholds frozen. Loading test datasets and real recordings", flush=True)
    home_g = [ctx.events(ctx.score(HOME.mixture_part), set(keys)),
              ctx.events(ctx.score("sins_test"), {"adult_cry"})]
    hospital_g = [ctx.events(ctx.score(COCHL_TEST_MIX), set(keys))]
    home_bg = ctx.score(HOME.background_part)
    hospital_bg = HOSPITAL.without_hazards(ctx.score(HOSPITAL.background_part))
    coch_bg = ctx.score(COCHL_TEST_STREAM)
    real = list(real_recordings(det))
    result = dict(detector=STRIX_35.name, bundle_spec_sha256=sha256(det.bundle / "spec.json"),
                  real_recordings=len(real), by_site={})
    sets = [(HOME, home_g, home_bg), (HOSPITAL, hospital_g, hospital_bg)]
    for protocol, groups, bg in sets:
        result["by_site"][protocol.name] = dict(released_draw=protocol.device_index, draws=[])
        for draw, arms in enumerate(policies[protocol.name]):
            by_arm = {}
            reference = arms["shipped"][0]
            mix_base = collect(system, groups, reference, True)
            real_base, _ = real_observations(det, reference, real)
            for name, (site, _) in arms.items():
                mix = collect(system, groups, site, True)
                records, episodes = real_observations(det, site, real)
                by_arm[name] = dict(calibration=frozen[protocol.name][draw][name],
                                    background=background(system, bg, site),
                                    mixtures=metrics(keys, mix, mix_base),
                                    real=metrics(keys, records, real_base), real_alert_episodes=episodes)
                if protocol is HOSPITAL:
                    by_arm[name]["cochl_test_background_unreviewed"] = background(system, coch_bg, site)
                if name != "shipped":
                    by_arm[name]["real_paired_bootstrap"] = paired_interval(records, real_base)
            n = by_arm["shipped"]
            if draw == protocol.device_index:
                assert (n["background"]["episodes"], n["real"]["all"]["class_hits_5s"]) == (
                    (5, 267) if protocol is HOME else (8, 227))
            result["by_site"][protocol.name]["draws"].append(by_arm)
            print(protocol.name, "test draw", draw, {name: (v["background"]["episodes"],
                  v["mixtures"]["all"]["class_hits_5s"], v["real"]["all"]["class_hits_5s"])
                  for name, v in by_arm.items()}, flush=True)
    assert len(real) == 98 and sum(len(events) for _, _, _, events in real) == 353
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for the frozen calibration and evaluation JSON")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    det = Detector.load(bundle_path(STRIX_35.name))
    system = System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    cache = data.FeatureCache(STRIX_35.features_key, det.layout, STRIX_35.window_features)
    ctx = BuildContext(system, cache, det.heads, det.heads)
    policies, frozen = fit(ctx, det, args.output)
    result = evaluate(ctx, det, policies, frozen)
    (args.output / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
