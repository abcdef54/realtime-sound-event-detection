"""Matched auxiliary-trigger controls for the Strix temporal score experiment."""
import argparse
from dataclasses import dataclass, replace
from pathlib import Path
import zlib

import numpy as np
import json

import experiment as old
from rsed.build import data
from rsed.build.evaluate import LEVELS, event_hits
from rsed.build.sites import HOME, HOSPITAL, BuildContext
from rsed.build.system import System, stream_hours
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.sources import ScoringContext, sigmoid
from rsed.reallife.evaluate import LAG_S, detection_delays

MARGINS = (0.5, 1, 2, 4)
MODES = ("current", "learned2", "learned8", "rise8", "persistent2")


@dataclass
class Frames:
    p: np.ndarray
    primary: np.ndarray
    fallback: np.ndarray
    extra: dict


def frames(det, site, raw, row, weights, limits=None):
    z = np.column_stack([raw[k] for k in det.keys])
    p = sigmoid(z)
    main, fb = np.zeros(p.shape, bool), np.zeros(p.shape, bool)
    extra = {m: np.zeros(p.shape, bool) for m in MODES}
    calibrating = limits is None
    if calibrating:
        limits = {m: {} for m in MODES}
    for i, key in enumerate(det.keys):
        rule = det.spec.rule(key)
        t, u = site.thresholds[key]
        main[:, i] = rule.primary(p[:, i] >= t, row)
        fb[:, i] = rule.fallback.score(p[:, i], row, main[:, i]) >= u
        idle = ~(main[:, i] | fb[:, i])
        h2, h8 = [old.features(z[:, i], row, n) for n in (2, 8)]
        # Fixed onset contrast and an equal-weight current/past mean complement the fitted heads.
        values = dict(current=z[:, i], learned2=z[:, i] + h2[:, 1:] @ weights[2][key],
                      learned8=z[:, i] + h8[:, 1:] @ weights[8][key],
                      rise8=z[:, i] + 0.5 * h8[:, 1], persistent2=z[:, i] - 0.5 * h2[:, 1])
        for m, v in values.items():
            if calibrating:
                limits[m][key] = float(np.max(v[idle]))
            extra[m][:, i] = idle & (v > limits[m][key])
            if calibrating:
                assert not extra[m][:, i].any()
            if not calibrating:
                for margin in MARGINS:
                    label = f"{m}+{margin}"
                    if label not in extra:
                        extra[label] = np.zeros(p.shape, bool)
                    extra[label][:, i] = idle & (v > limits[m][key] + margin)
    return Frames(p, main, fb, extra), limits


def streams(det, frame, policy):
    primary, fb = frame.primary.copy(), frame.fallback.copy()
    for i, key in enumerate(det.keys):
        mode = policy[key]
        if mode != "off":
            primary[:, i] |= frame.extra[mode][:, i]
    for rule in det.spec.relabelling:
        rule.apply(primary, frame.p, det.keys)
        rule.apply(fb, frame.p, det.keys)
    return primary, fb


def strict_delay(hw, active):
    row = hw.row
    delay = hw.start_s + hw.meta["window_seconds"] - hw.onset[row]
    eligible = active & (delay > 0) & (hw.start_s < hw.offset[row] + LAG_S)
    timestamps = np.full(len(hw.rows), np.inf)
    np.minimum.at(timestamps, row[eligible], delay[eligible])
    return timestamps


def mixture(det, groups, policy, full=False):
    records = []
    for g, frame in groups:
        hw = g.scored.hw
        p, f = streams(det, frame, policy)
        for i, key in enumerate(det.keys):
            idx = np.flatnonzero(g.hazard == key)
            if not len(idx):
                continue
            strict = strict_delay(hw, p[:, i] | f[:, i])
            if full:
                lag = det.spec.rule(key).primary.span * hw.meta["hop_seconds"]
                native = np.fmin(event_hits(p[:, i], g.scored, lag)[1], event_hits(f[:, i], g.scored, lag)[1])
                records.extend((key, int(g.level[j]), strict[j], native[j]) for j in idx)
            else:
                records.append((key, int((strict[idx] <= 5).sum()), len(idx)))
    return records


def choose(det, groups, modes):
    # Use exact post-relabel decisions. Keep the simpler choice on a tie.
    policy = dict.fromkeys(det.keys, "off")
    def quality(candidate):
        stats = mixture(det, groups, candidate)
        hits = {k: sum(v for h, v, _ in stats if h == k) for k in det.keys}
        counts = {k: sum(n for h, _, n in stats if h == k) for k in det.keys}
        return sum(hits[k] / n for k, n in counts.items() if n), sum(hits.values())
    rank = quality(policy)
    while True:
        previous = rank
        for key in det.keys:
            for mode in ("off", *modes):
                trial = policy | {key: mode}
                if trial != policy and (score := quality(trial)) > rank:
                    policy, rank = trial, score
        if rank == previous:
            return policy


def mix_stats(records):
    def counts(rows):
        a = np.array([r[2] for r in rows])
        b = np.array([r[3] for r in rows])
        return dict(events=len(rows), strict=int((a <= 5).sum()), native=int((b <= 5).sum()),
                    strict_median_s=float(np.median(a[a <= 5])) if (a <= 5).any() else None)
    return dict(all=counts(records), levels={k: counts([r for r in records if r[1] in lev])
                                            for k, lev in LEVELS.items()},
                classes={k: counts([r for r in records if r[0] == k]) for k in sorted({r[0] for r in records})})


def real_stats(det, real, policy):
    out = []
    for slug, frame, starts, events in real:
        p, f = streams(det, frame, policy)
        active = p | f
        doc = dict(hazards=det.keys, window_seconds=2, decisions={"site": {"fired": active}},
                   window_starts=starts, scores_by_set={"site": frame.p})
        for e in events:
            key = e["hazard"]
            delays = starts + 2 - e["start"]
            valid = (delays > 0) & (delays <= 5) & (starts < e["end"] + LAG_S)
            strict = bool(active[valid, det.keys.index(key)].any())
            out.append(dict(slug=slug, hazard=key, strict_5s=strict,
                            **detection_delays(doc, "site", key, e["start"], e["end"])))
    return out


def split_dev(ctx):
    _, dev = old.training_data(ctx)
    parts = [[], []]
    ids = [set(), set()]
    for g in dev:
        clips = np.array([r.event_clip for r in g.scored.hw.rows])
        bucket = np.array([zlib.crc32(("step2-audit/" + k).encode()) % 2 for k in clips])
        for i in (0, 1):
            keep = bucket == i
            parts[i].append(replace(g, scored=g.scored.select_rows(keep), hazard=g.hazard[keep], level=g.level[keep]))
            ids[i].update(clips[keep])
    assert not (ids[0] & ids[1])
    return parts


def main(output):
    output.mkdir(exist_ok=True, parents=True)
    prev = json.loads(Path(__file__).with_name("results.json").read_text())
    det = Detector.load(bundle_path(old.STRIX_35.name))
    system = System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    ctx = BuildContext(system, data.FeatureCache(old.STRIX_35.features_key, det.layout, old.STRIX_35.window_features),
                       det.heads, det.heads)
    tune, check = split_dev(ctx)
    profiles = [(HOME, [ctx.score(HOME.calibration_part)]),
                (HOSPITAL, HOSPITAL._draws(ctx.score(data.TRAIN_STREAM)))]
    frozen, runs = {}, []
    off = dict.fromkeys(det.keys, "off")
    for protocol, draws in profiles:
        name = protocol.name
        weights = {int(n): {k: np.array(w, np.float32) for k, w in ws.items()}
                   for n, ws in prev["sites"][name]["fit"]["history_coefficients"].items()}
        frozen[name] = []
        for i, bg in enumerate(draws):
            site = det.site(name) if i == protocol.device_index else system.calibrate(bg, name)
            _, limits = frames(det, site, old.logits(system, bg, site), bg.row, weights)
            def pack(g):
                return g, frames(det, site, old.logits(system, g.scored, site), g.scored.row, weights, limits)[0]
            sampled = list(map(pack, tune))
            arms = dict(released=off, current=choose(det, sampled, ("current",)),
                        context=choose(det, sampled, MODES))
            arms["same_classes_current"] = {k: "off" if mode == "off" else "current"
                                            for k, mode in arms["context"].items()}
            controls = list(map(pack, check))
            entry = dict(limits=limits, arms=arms, selection={}, validation={})
            for arm, policy in arms.items():
                entry["selection"][arm] = mix_stats(mixture(det, sampled, policy, True))
                entry["validation"][arm] = mix_stats(mixture(det, controls, policy, True))
            frozen[name].append(entry)
            runs.append((protocol, i, site, weights, entry))
            print(name, i, arms["context"], flush=True)
    old.dump(output / "audit_frozen.json", frozen)

    keys = set(det.keys)
    tests = {"home": ([ctx.events(ctx.score(HOME.mixture_part), keys), ctx.events(ctx.score("sins_test"), {"adult_cry"})],
                      ctx.score(HOME.background_part)),
             "hospital": ([ctx.events(ctx.score(old.COCHL_TEST_MIX), keys)], HOSPITAL.without_hazards(ctx.score(HOSPITAL.background_part)))}
    recordings = list(old.real_recordings(det))
    extra_bg = ctx.score(old.COCHL_TEST_STREAM)
    for protocol, i, site, weights, entry in runs:
        name = protocol.name
        groups, bg = tests[name]
        def dataset(sc):
            return frames(det, site, old.logits(system, sc, site), sc.row, weights, entry["limits"])[0]
        mixed = [(g, dataset(g.scored)) for g in groups]
        bg_frames = dataset(bg)
        extra_frames = dataset(extra_bg) if name == "hospital" else None
        # Audit the former full replacement under the same strict active-window metric as real replay.
        old_arm = prev["sites"][name]["draws"][i]["history_8"]
        old_site = replace(site, thresholds={k: [np.inf if t is None else t for t in pair]
                                              for k, pair in old_arm["thresholds"].items()})
        historical = []
        prehistory = []
        for g in groups:
            historical_probs = old.score_options(system, g.scored, site, weights)[8].raw
            historical_p = np.column_stack([historical_probs[k] for k in det.keys])
            blank = np.zeros_like(historical_p, dtype=bool)
            prim, fb = blank.copy(), blank.copy()
            for j, k in enumerate(det.keys):
                rule = det.spec.rule(k)
                threshold, evidence = old_site.thresholds[k]
                prim[:, j] = rule.primary(historical_p[:, j] >= threshold, g.scored.row)
                fb[:, j] = rule.fallback.score(historical_p[:, j], g.scored.row, prim[:, j]) >= evidence
            historical.append((g, Frames(historical_p, prim, fb, {})))
            hw = g.scored.hw
            before = hw.start_s + 2 <= hw.onset[hw.row]
            prehistory.extend(np.bincount(hw.row[before], minlength=len(hw.rows))[g.hazard != ""])
        entry["old_full_replacement"] = mix_stats(mixture(det, historical, off, True))
        assert entry["old_full_replacement"]["all"]["native"] == old_arm["test_mixtures"]["all"]["hits_5s"]
        entry["events_with_eight_completed_windows_before_onset"] = {
            "mixtures": int((np.array(prehistory) >= 8).sum()), "mixture_events": len(prehistory),
            "real": sum(int((np.asarray(starts) + 2 <= e["start"]).sum() >= 8)
                        for _, _, starts, events in recordings for e in events)}
        real = []
        for slug, f, st, events in recordings:
            c = ScoringContext(f, det.heads)
            raw = {h.key: h.source.logits(c, site.params.get(h.key, {})) for h in det.spec.hazards}
            real.append((slug, frames(det, site, raw, f.row, weights, entry["limits"])[0], np.array(st), events))
        entry["test"] = {}
        for arm, policy in entry["arms"].items():
            p, f = streams(det, bg_frames, policy)
            rows = real_stats(det, real, policy)
            if arm == "released":
                baseline = rows
            res = dict(mixtures=mix_stats(mixture(det, mixed, policy, True)),
                       background=int(episode_starts((p | f).any(1), bg.row).sum()), hours=stream_hours(bg.hw),
                       real=old.measures(det.keys, rows, baseline), ci95=old.paired_ci(rows, baseline))
            if extra_frames is not None:
                a, b = streams(det, extra_frames, policy)
                res["unreviewed_background_episodes"] = int(episode_starts((a | b).any(1), extra_bg.row).sum())
            entry["test"][arm] = res
            if arm == "released":
                ref = prev["sites"][name]["draws"][i]["released"]
                assert res["mixtures"]["all"]["native"] == ref["test_mixtures"]["all"]["hits_5s"]
                assert res["background"] == ref["test_background"]["episodes"]
                assert res["real"]["all"] == ref["real"]["all"]
        # Post-hoc sensitivity grid: one common logit margin for all classes, draws and sites.
        entry["sensitivity"] = {}
        for arm in ("context", "same_classes_current"):
            grid = {}
            for margin in MARGINS:
                policy = {k: (f"{m}+{margin}" if m != "off" else m) for k, m in entry["arms"][arm].items()}
                p, f = streams(det, bg_frames, policy)
                mix = mix_stats(mixture(det, mixed, policy, True))
                rows = real_stats(det, real, policy)
                grid[str(margin)] = dict(episodes=int(episode_starts((p | f).any(1), bg.row).sum()),
                                         mixture=mix["all"], levels=mix["levels"],
                                         real=old.measures(det.keys, rows, baseline)["all"])
            entry["sensitivity"][arm] = grid
        print(name, i, [(k, r["mixtures"]["all"]["native"], r["background"], r["real"]["all"]["hits_5s"])
                        for k, r in entry["test"].items()], flush=True)
    old.dump(output / "audit_results.json", frozen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
