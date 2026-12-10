"""Replay the locked early-alert policy with the selected glass output fits."""
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

import selected as experiment

bench = experiment.bench
ROOT = Path(__file__).resolve().parent
TEMPORAL = ROOT.parent / "strix_score_history"
sys.path.insert(0, str(TEMPORAL))
import recheck as audit

KEY = experiment.GLASS
ARMS = experiment.ARMS[KEY]


@dataclass
class Glass:
    p: np.ndarray
    score: np.ndarray

    def original(self, rule, row, t, u):
        return rule.decide(self.p, row, t, u)[1]

    def fire(self, rule, row, limits):
        t, u, early = limits
        return self.original(rule, row, t, u) | (self.score > early)


@dataclass
class Frames:
    row: np.ndarray
    other: np.ndarray
    probabilities: np.ndarray
    glass: dict[str, Glass]


def score_frames(detector, site, policy, draw, coeff, logits, row, variants):
    original, _ = audit.frames(detector, site, logits, row, coeff, draw["limits"])
    primary, fallback = audit.streams(detector, original, policy)
    other = primary | fallback
    col = detector.keys.index(KEY)
    other[:, col] = False
    assert not any(KEY in (r.rename, r.to) for r in detector.spec.relabelling)
    mode = policy[KEY].split("+")[0]
    glass = {}
    for name, z in {"base": logits[KEY], **variants}.items():
        if mode == "current":
            early = z
        elif mode == "learned8":
            early = z + audit.old.features(z, row, 8)[:, 1:] @ coeff[8][KEY]
        else:
            raise ValueError(f"Unexpected locked glass early-alert mode {mode}")
        glass[name] = Glass(bench.sigmoid(z), early)
    return Frames(row, other, original.p, glass)


def matrix(detector, f, name, limits):
    col = detector.keys.index(KEY)
    active = f.other.copy()
    active[:, col] = f.glass[name].fire(detector.spec.rule(KEY), f.row, limits)
    return active


def centre(detector, g, f, arm, margin):
    rule = detector.spec.rule(KEY)
    glass = f.glass[arm]
    t, u = experiment.calibrate(glass.p, f.row, bench.stream_hours(g.hw),
                                detector.spec.budget_per_hour, rule)
    eligible = ~glass.original(rule, f.row, t, u)
    ceiling = np.max(glass.score[eligible], initial=-np.inf)
    return t, u, float(ceiling) + margin


def select(detector, current, development, arm, initial, locked, goal, class_cap):
    """Optimize the three glass thresholds within both predeclared background ceilings."""
    rule = detector.spec.rule(KEY)
    t, u, e = initial
    logit = np.log(t / (1 - t)) if 0 < t < 1 else (-np.inf if t == 0 else np.inf)
    candidates = [initial]
    if arm == "base":
        candidates.append(locked)
    for d in np.linspace(-3, 3, 301):
        moved = float(bench.sigmoid(np.float32(logit - d)))
        update = float(u - rule.fallback.windows * d)
        candidates.extend(((moved, u, e), (t, update, e), (moved, update, e),
                           (t, u, e - d), (moved, update, e - d)))
    candidates.append((np.inf, np.inf, np.inf))
    other = current.other.any(axis=1)
    scores = current.glass[arm]
    feasible = []
    for limits in dict.fromkeys(candidates):
        glass = scores.fire(rule, current.row, limits)
        total = int(bench.episode_starts(other | glass, current.row).sum())
        by_class = int(bench.episode_starts(glass, current.row).sum())
        if total <= goal and by_class <= class_cap:
            feasible.append((total, by_class, limits))
    if not feasible:
        raise ValueError(f"No feasible policy at {goal} total / {class_cap} glass episodes")
    count = max(x[0] for x in feasible)
    hw, dev = development

    def rank(x):
        _, by_class, limits = x
        fired = dev.glass[arm].fire(rule, dev.row, limits)
        delay = bench.event_delays(hw, fired)
        good = delay <= 5
        movement = sum(abs(a - b) for a, b in zip(limits, initial) if a != b)
        return int(good.sum()), -float(delay[good].sum()), -by_class, -movement

    return max((x for x in feasible if x[0] == count), key=rank)[2]


def background(detector, g, f, arm, limits):
    active = matrix(detector, f, arm, limits)
    return dict(hours=bench.stream_hours(g.hw), episodes=bench.episode_count(active, f.row),
                classes={k: int(bench.episode_starts(active[:, i], f.row).sum())
                         for i, k in enumerate(detector.keys)})


def evaluate(detector, groups, recs, arm, limits):
    mix, real = defaultdict(list), defaultdict(list)
    for group, f in groups:
        active = matrix(detector, f, arm, limits)
        for i, k in enumerate(detector.keys):
            mix[k].extend(bench.event_delays(group.scored.hw, active[:, i])[group.hazard == k].tolist())
    for f, starts, events in recs:
        active = matrix(detector, f, arm, limits)
        p = f.probabilities.copy()
        p[:, detector.keys.index(KEY)] = f.glass[arm].p
        doc = dict(hazards=detector.keys, window_seconds=2, decisions={"x": {"fired": active}},
                   window_starts=starts, scores_by_set={"x": p})
        for e in events:
            k = e["hazard"]
            real[k].append(bench.detection_delays(doc, "x", k, e["start"], e["end"])["aware"])

    def metrics(rows):
        return dict(overall=bench.metrics([t for a in rows.values() for t in a]),
                    classes={k: bench.metrics(rows[k]) for k in detector.keys})

    return dict(mixtures=metrics(mix), real=metrics(real))


def run():
    locked_file = TEMPORAL / "locked_policies.json"
    locked = json.loads(locked_file.read_text())
    expected = json.loads((TEMPORAL / "final_evaluation.json").read_text())
    stocks = json.loads((ROOT / "selected_results.json").read_text())
    full_graph = bench.recipe().feature_model
    assert hashlib.sha256(full_graph.read_bytes()).hexdigest() == stocks["graph_sha256"]
    detector = bench.Detector.load(bench.bundle_path(bench.STRIX_35.name))
    assert hashlib.sha256((detector.bundle / "spec.json").read_bytes()).hexdigest() == locked["detector"]
    system = bench.System(detector.spec.hazards, detector.spec.fallback, detector.spec.budget_per_hour,
                          detector.spec.relabelling)
    cache = bench.cache_for(527, detector)
    ctx = bench.BuildContext(system, cache, detector.heads, detector.heads)
    meta = json.loads(bench.recipe().feature_metadata.read_text())
    extras = meta["additional_audioset_classes"]
    readouts = {name: experiment.Readout(
        np.r_[np.arange(215), np.array([215 + extras.index(i) for i in ids], int)],
        bench.LinearHead.load(bench.OUT / "selected" / f"{KEY}_{name}.npz"))
        for name, ids in ARMS.items() if name != "base"}
    for name, fit in readouts.items():
        assert fit.head.keys == [KEY] and len(fit.head.mean) == len(fit.columns)

    def part(name):
        return experiment.precompute(cache, detector, system, detector.heads, readouts, name)

    real = experiment.real_inputs(system, detector, detector.heads, cache, readouts, transform=lambda z: z)
    all_dev = part(bench.data.TRAIN_MIX)
    dev = all_dev.select_rows(np.array([r.hazard == KEY and bench.held(r.event_clip) for r in all_dev.hw.rows]))
    digest = hashlib.sha256(locked_file.read_bytes()).hexdigest()
    assert digest == expected["locked_sha256"]
    output = dict(locked_sha256=digest, head_sha256={
        k: hashlib.sha256((bench.OUT / "selected" / f"{KEY}_{k}.npz").read_bytes()).hexdigest()
        for k in readouts}, profiles={})

    for profile in (bench.HOME, bench.HOSPITAL):
        name = profile.name
        entry = locked["sites"][name]
        draw = entry["draws"][entry["released_draw"]]
        site = detector.site(name)
        assert site.to_json() == draw["site"]
        policy = draw["arms"]["history"]["policy"]
        mode, margin = policy[KEY].split("+")
        margin = float(margin)
        lock = (*site.thresholds[KEY], draw["limits"][mode][KEY] + margin)
        coeff = {int(n): {k: np.array(v, np.float32) for k, v in a.items()}
                 for n, a in entry["fit"]["history_coefficients"].items()}

        def frames(g):
            raw = audit.old.logits(system, g, site)
            return score_frames(detector, site, policy, draw, coeff, raw, g.row,
                                {k: g.raw[k][:, 0] for k in readouts})

        cal = part(profile.calibration_part)
        if profile is bench.HOSPITAL:
            cal = profile._draws(cal)[profile.device_index]
        background_parts = {"calibration": cal, "reviewed": profile.without_hazards(part(profile.background_part))}
        if profile is bench.HOSPITAL:
            background_parts["test"] = part(bench.COCHL_TEST_STREAM)
        background_frames = {k: frames(g) for k, g in background_parts.items()}
        development = dev.hw, frames(dev)
        parts = [(profile.mixture_part, set(system.keys)), ("sins_test", {"adult_cry"})] if profile is bench.HOME else [
            (bench.COCHL_TEST_MIX, set(system.keys))]
        test = []
        for part_name, classes in parts:
            g = ctx.events(part(part_name), classes)
            test.append((g, frames(g.scored)))
        replay = []
        for original, variants, starts, events in real:
            raw = {h.key: np.asarray(h.source.combine(original[h.key], site.params.get(h.key, {})), np.float32)
                   for h in system.hazards}
            f = score_frames(detector, site, policy, draw, coeff, raw, np.zeros(len(starts), int), variants)
            replay.append((f, starts, events))

        def summarize(arm, limits):
            report = evaluate(detector, test, replay, arm, limits)
            report["thresholds"] = [float(x) if np.isfinite(x) else None for x in limits]
            report["background"] = {k: background(detector, g, background_frames[k], arm, limits)
                                    for k, g in background_parts.items()}
            return report

        base = summarize("base", lock)
        ref = expected["sites"][name][entry["released_draw"]]["arms"]["history"]
        assert base["real"]["overall"]["hits_5s"] == ref["real"]["all"]["hits_5s"]
        assert base["mixtures"]["overall"]["hits_5s"] == ref["mixtures"]["all"]["strict"]
        assert base["background"]["reviewed"]["episodes"] == ref["reviewed_background"]["episodes"]
        if profile is bench.HOSPITAL:
            assert base["background"]["test"]["episodes"] == ref["unreviewed_background"]["episodes"]
        reports = output["profiles"][name] = {"locked_base": base, "matched": {}}
        initial = {arm: (lock if arm == "base" else centre(detector, cal, background_frames["calibration"], arm, margin))
                   for arm in ARMS}
        reports["recalibrated"] = {arm: summarize(arm, limits) for arm, limits in initial.items()}
        if profile is bench.HOME:
            # Reserve one glass episode on the 24-hour calibration stream for
            # the unified quiet-room release. Selection sees development events only.
            target = base["background"]["calibration"]
            chosen = select(detector, background_frames["calibration"], development, "glass6",
                            initial["glass6"], lock, target["episodes"] - 1, 1)
            reports["home_release"] = summarize("glass6", chosen)
            print(name, "home_release", reports["home_release"]["real"]["classes"][KEY]["hits_5s"],
                  reports["home_release"]["background"], flush=True)
        for split, current in background_frames.items():
            target = base["background"][split]
            cap = target["classes"][KEY]
            row = reports["matched"][split] = {}
            for arm, limits in initial.items():
                chosen = select(detector, current, development, arm, limits, lock, target["episodes"], cap)
                row[arm] = summarize(arm, chosen)
                print(name, split, arm, row[arm]["real"]["classes"][KEY]["hits_5s"],
                      row[arm]["mixtures"]["classes"][KEY]["hits_5s"],
                      row[arm]["background"][split], flush=True)
    (ROOT / "selected_early_results.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    bench.torch.set_num_threads(1)
    run()
