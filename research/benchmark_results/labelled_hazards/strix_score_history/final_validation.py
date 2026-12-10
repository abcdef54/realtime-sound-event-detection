"""Select early alerts on development data, then replay a frozen configuration."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import zlib

import numpy as np

import experiment as old
import recheck as audit
from rsed.build import data
from rsed.build.sites import HOME, HOSPITAL, BuildContext
from rsed.build.splits import user_of
from rsed.build.system import System, stream_hours
from rsed.detector import Detector, Site, bundle_path, episode_starts
from rsed.detector.decision import row_starts
from rsed.detector.sources import ScoringContext
from rsed.detector.spec import sha256

MARGINS = (0, *audit.MARGINS)
N_FOLDS = 5


def thresholds(name, margin):
    return name if margin == 0 else f"{name}+{margin}"


def pack(mask):
    return int.from_bytes(np.packbits(mask, bitorder="little").tobytes(), "little")


class Background:
    """Exact combined episode counts on the held-out calibration folds."""

    def __init__(self, keys, folds):
        self.keys = keys
        self.folds = [
            (pack(row_starts(bg.row)), pack((frame.primary | frame.fallback).any(1)),
             [{m: pack(mask[:, j]) for m, mask in frame.extra.items()} for j in range(len(keys))])
            for bg, frame in folds
        ]
        self.baseline = self.count(dict.fromkeys(keys, "off"))
        self.hours = [stream_hours(bg.hw) for bg, _ in folds]

    def count(self, policy):
        out = []
        for resets, base, classes in self.folds:
            fired = base
            for k, extra in zip(self.keys, classes):
                fired |= extra.get(policy[k], 0)
            out.append((fired & (resets | ~(fired << 1))).bit_count())
        return out


def frames(det, system, site, scored, weights, limits=None):
    return audit.frames(det, site, old.logits(system, scored, site), scored.row, weights, limits)


def fold_ids(bg, name):
    if name == "home":
        # Keep whole contiguous hours of SINS together.
        return np.arange(len(bg.hw.rows)) // 60 % N_FOLDS
    return np.array([zlib.crc32(user_of(r).encode()) % N_FOLDS for r in bg.hw.rows])


def develop_background(det, system, site, bg, weights):
    ids = fold_ids(bg, site.name)
    folds = []
    for i in sorted(set(ids)):
        test, train = bg.select_rows(ids == i), bg.select_rows(ids != i)
        _, limits = frames(det, system, site, train, weights)
        tested, _ = frames(det, system, site, test, weights, limits)
        baseline = det.decide(tested.p, test.row, site)
        p, f = audit.streams(det, tested, dict.fromkeys(det.keys, "off"))
        np.testing.assert_array_equal(baseline.fired, p | f)
        folds.append((test, tested))
    return Background(det.keys, folds)


def select_policy(det, trial, background, modes, allowed=None, required=False):
    """Choose modes and the common margin using development recall and OOF episode counts."""
    keys = det.keys
    allowed = set(keys) if allowed is None else allowed
    best = None

    def rank(policy, margin):
        counts = background.count(policy)
        if sum(counts) > sum(background.baseline):
            return None
        stats = audit.mixture(det, trial, policy)
        hits = {k: sum(v for h, v, _ in stats if h == k) for k in keys}
        sizes = {k: sum(n for h, _, n in stats if h == k) for k in keys}
        history = sum(v != "off" and not v.startswith("current") for v in policy.values())
        return (sum(hits[k] / n for k, n in sizes.items() if n), sum(hits.values()),
                -sum(counts), -history, -sum(v != "off" for v in policy.values()), margin)

    for margin in MARGINS:
        candidates = [thresholds(m, margin) for m in modes]
        policy = {k: candidates[0] if required and k in allowed else "off" for k in keys}
        score = rank(policy, margin)
        if score is None:
            continue
        while True:
            last = score
            for k in keys:
                if k not in allowed:
                    continue
                for mode in candidates if required else ("off", *candidates):
                    updated = policy | {k: mode}
                    if mode == policy[k]:
                        continue
                    quality = rank(updated, margin)
                    if quality is not None and quality > score:
                        policy, score = updated, quality
            if last == score:
                break
        if best is None or score > best[0]:
            best = score, policy, margin
    if best is None:
        return None
    return dict(policy=best[1], margin=best[2])


def select(det, ctx):
    train, dev = old.training_data(ctx)
    tune, check = audit.split_dev(dev)
    stream = ctx.score(data.TRAIN_STREAM)
    pool = HOSPITAL.without_hazards(stream)
    train.append(ctx.events(pool.select_rows(np.array(
        [not (old.held(user_of(r)) or old.in_calibration(r)) for r in pool.hw.rows])), set()))
    profiles = [(HOME, [ctx.score(HOME.calibration_part)]), (HOSPITAL, HOSPITAL._draws(stream))]
    del stream, pool
    out = {}
    off = dict.fromkeys(det.keys, "off")
    for profile, draws in profiles:
        name = profile.name
        weights, fit = old.fit_heads(ctx.system, train, det.site(name))
        results = []
        for i, bg in enumerate(draws):
            site = det.site(name) if i == profile.device_index else ctx.system.calibrate(bg, name)
            background = develop_background(det, ctx.system, site, bg, weights)
            _, limits = frames(det, ctx.system, site, bg, weights)

            def prepare(groups):
                return [(g, frames(det, ctx.system, site, g.scored, weights, limits)[0]) for g in groups]

            selection, validation = prepare(tune), prepare(check)
            current = select_policy(det, selection, background, ("current",))
            context = select_policy(det, selection, background, audit.MODES)
            enabled = {k for k, m in context["policy"].items() if m != "off"}
            matched = select_policy(det, selection, background, ("current",), enabled, required=True)
            arms = dict(released=dict(policy=off, margin=None), current=current, history=context)
            if matched is not None and matched["policy"] != current["policy"]:
                arms["same_classes_current"] = matched
            for arm in arms.values():
                policy = arm["policy"]
                arm["calibration_folds"] = background.count(policy)
                arm["selection"] = audit.mix_stats(audit.mixture(det, selection, policy, True))
                arm["validation"] = audit.mix_stats(audit.mixture(det, validation, policy, True))
            site_json = site.to_json()
            site_json["thresholds"] = {k: [x if np.isfinite(x) else None for x in pair]
                                       for k, pair in site.thresholds.items()}
            results.append(dict(site=site_json, fold_hours=background.hours, limits=limits, arms=arms))
            print(name, i, "development selection",
                  {k: (a["policy"], sum(a["calibration_folds"]), a["selection"]["all"]["strict"])
                   for k, a in arms.items()}, flush=True)
        out[name] = dict(released_draw=profile.device_index, fit=fit, draws=results)
    return out


def evaluate(det, ctx, selected):
    keys = set(det.keys)
    tests = {
        "home": ([ctx.events(ctx.score(HOME.mixture_part), keys),
                  ctx.events(ctx.score("sins_test"), {"adult_cry"})], ctx.score(HOME.background_part)),
        "hospital": ([ctx.events(ctx.score(old.COCHL_TEST_MIX), keys)],
                     HOSPITAL.without_hazards(ctx.score(HOSPITAL.background_part))),
    }
    recordings = list(old.real_recordings(det))
    assert len(recordings) == 98 and sum(len(events) for _, _, _, events in recordings) == 353
    extra_bg = ctx.score(old.COCHL_TEST_STREAM)
    out = {}
    for name, entry in selected.items():
        weights = {int(n): {k: np.array(w, np.float32) for k, w in rows.items()}
                   for n, rows in entry["fit"]["history_coefficients"].items()}
        groups, bg = tests[name]
        out[name] = []
        for i, draw in enumerate(entry["draws"]):
            params = draw["site"]
            site = Site.from_json(name, params | {"thresholds": {
                k: [np.inf if x is None else x for x in pair] for k, pair in params["thresholds"].items()}})
            limits = draw["limits"]
            mixed = [(g, frames(det, ctx.system, site, g.scored, weights, limits)[0]) for g in groups]
            background = frames(det, ctx.system, site, bg, weights, limits)[0]
            extra = frames(det, ctx.system, site, extra_bg, weights, limits)[0] if name == "hospital" else None
            real = []
            identities = []
            for slug, f, starts, events in recordings:
                score_ctx = ScoringContext(f, det.heads)
                raw = {h.key: h.source.logits(score_ctx, site.params.get(h.key, {})) for h in det.spec.hazards}
                frame, _ = audit.frames(det, site, raw, f.row, weights, limits)
                real.append((slug, frame, np.array(starts), events))
                identities.extend((slug, e["hazard"], e["start"], e["end"]) for e in events)

            def alarms(frame, scored, policy):
                p, f = audit.streams(det, frame, policy)
                total = int(episode_starts((p | f).any(1), scored.row).sum())
                hours = stream_hours(scored.hw)
                return dict(episodes=total, hours=hours, episodes_per_hour=total / hours)

            records = {arm: audit.real_stats(det, real, cfg["policy"]) for arm, cfg in draw["arms"].items()}
            base = records["released"]
            report = {}
            for arm, cfg in draw["arms"].items():
                policy, r = cfg["policy"], records[arm]
                report[arm] = dict(mixtures=audit.mix_stats(audit.mixture(det, mixed, policy, True)),
                                   reviewed_background=alarms(background, bg, policy),
                                   real=old.measures(det.keys, r, base), real_ci95=old.paired_ci(r, base))
                if extra is not None:
                    report[arm]["unreviewed_background"] = alarms(extra, extra_bg, policy)
            history = records["history"]
            comparisons = {}
            for reference, baseline in records.items():
                if reference == "history":
                    continue
                changes = []
                for (slug, hazard, start, end), a, b in zip(identities, baseline, history):
                    before, after = a["aware"], b["aware"]
                    if before != after:
                        changes.append(dict(recording=slug, hazard=hazard, start=start, end=end,
                                            before_s=before, after_s=after))
                comparisons[reference] = dict(summary=old.measures(det.keys, history, baseline),
                                              ci95=old.paired_ci(history, baseline), events=changes)
            if i == entry["released_draw"]:
                expected = (1142, 267, 5) if name == "home" else (1330, 227, 8)
                b = report["released"]
                assert (b["mixtures"]["all"]["native"], b["real"]["all"]["hits_5s"],
                        b["reviewed_background"]["episodes"]) == expected
            out[name].append(dict(arms=report, history_comparisons=comparisons))
            print(name, i, "test",
                  {k: (v["mixtures"]["all"]["native"], v["real"]["all"]["hits_5s"],
                       v["reviewed_background"]["episodes"]) for k, v in report.items()}, flush=True)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("select", "evaluate"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    detector = Detector.load(bundle_path(old.STRIX_35.name))
    spec = detector.bundle / "spec.json"
    system = System(detector.spec.hazards, detector.spec.fallback, detector.spec.budget_per_hour,
                    detector.spec.relabelling)
    cache = data.FeatureCache(old.STRIX_35.features_key, detector.layout, old.STRIX_35.window_features)
    ctx = BuildContext(system, cache, detector.heads, detector.heads)
    frozen = args.output / "locked_policies.json"
    if args.phase == "select":
        old.dump(frozen, dict(detector=sha256(spec), sites=select(detector, ctx)))
    else:
        selected = json.loads(frozen.read_text())
        if selected["detector"] != sha256(spec):
            raise ValueError("Detector does not match the locked policies")
        old.dump(args.output / "final_evaluation.json", dict(
            locked_sha256=sha256(frozen), recordings=98, events=353, sites=evaluate(detector, ctx, selected["sites"])))


if __name__ == "__main__":
    main()
