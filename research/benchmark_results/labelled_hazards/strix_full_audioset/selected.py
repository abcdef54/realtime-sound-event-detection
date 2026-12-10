"""Replace one Strix 3.5 head output with a fit using selected AudioSet logits."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from rsed.build.data import FeatureCache, Part, TRAIN_MIX
from rsed.build.splits import held
from rsed.build.training import train_linear_head
from rsed.detector.calibration import calibrate
from rsed.detector.features import Features

import compare as bench

GLASS = "glass_break"
ALARM = "alarm"
GLASS_CUES = (442, 441, 470, 443)
KITCHEN = (364, 365)
ARMS = {
    GLASS: {"base": (), "refit23": (), "glass4": GLASS_CUES, "glass6": GLASS_CUES + KITCHEN},
    ALARM: {"base": (), "refit23": (), "alarm2": (398, 388)},
}
STAGES = (
    ("calibration", "calibration_matched"),
    ("reviewed", "reviewed_matched"),
    ("test", "test_matched"),
)
DIR = Path(__file__).resolve().parent


class TrainingView(FeatureCache):
    """Read the prefix and the eight selected scores from each cached training row."""

    def __init__(self, cache, columns):
        super().__init__(cache.key, cache.layout, cache.directory)
        self.columns = columns

    def windows(self, part, windows=None):
        with np.load(self.file(part)) as z:
            indices = z["windows"]
            if windows is None:
                assert np.array_equal(indices, np.arange(len(indices)))
                pos = slice(None)
            else:
                pos = np.searchsorted(indices, windows)
                assert np.array_equal(indices[pos], windows)
            # The first 211 columns are blocks and the original 19 direct logits.
            main = z[self.key][pos]
            other = z["cry4"]
            extra = other[pos, :4]
            selected = other[pos][:, self.columns[215:] - 211]
        q = np.column_stack([main, extra, selected]).astype(np.float32)
        return (q - self.layout.zero_point[self.columns]) * self.layout.scale[self.columns]


@dataclass
class Readout:
    columns: np.ndarray
    head: bench.LinearHead

    def scores(self, features):
        return self.head.logits(features.x[:, self.columns])


def fit_heads(cache, meta, destination):
    h = bench.STRIX_35.head("main")
    selected = tuple(dict.fromkeys(GLASS_CUES + KITCHEN + ARMS[ALARM]["alarm2"]))
    prefix = np.arange(215)
    wide = meta["additional_audioset_classes"]
    all_cols = np.r_[prefix, [215 + wide.index(k) for k in selected]]
    train = h.training.build(TrainingView(cache, all_cols), h, None)
    readouts, reports = {}, {}
    for target, arms in ARMS.items():
        y = train.y[:, [h.outputs.index(target)]]
        for arm, ids in arms.items():
            if arm == "base":
                continue
            pos = np.r_[prefix, np.array([215 + selected.index(k) for k in ids], dtype=int)]
            head, report = train_linear_head(train.x[:, pos], y, [target], weight_decays=h.weight_decays,
                                             device="cpu", feature=f"Strix_23+{','.join(map(str, ids))}")
            key = f"{target}/{arm}"
            head.save(destination / f"{target}_{arm}.npz")
            readouts[key] = Readout(all_cols[pos], head)
            reports[key] = {**report, "added_audioset_ids": ids}
            print(f"fit {key} on {len(y)} windows", flush=True)
    return readouts, reports


def precompute(cache, detector, system, heads, readouts, part):
    wide = cache.part(part)
    common = Features(detector.layout, wide.features.x[:, :215].copy(order="C"), wide.features.row)
    out = system.score(Part(wide.hw, common), heads)
    out.raw.update({name: value.scores(wide.features) for name, value in readouts.items()})
    return out


def other_site(profile, ref, policy):
    data = ref[profile][policy]
    return bench.Site(profile, "", {k: tuple(np.inf if x is None else x for x in pair)
                                    for k, pair in data["thresholds"].items()}, data["source_params"])


def arm_probs(system, scored, site, target, arm):
    p = bench.probabilities(system, scored, site)
    if arm != "base":
        p[:, system.keys.index(target)] = bench.sigmoid(scored.raw[f"{target}/{arm}"][:, 0])
    return p


def replace_threshold(site, target, thresholds):
    return bench.Site(site.name, site.description, {**site.thresholds, target: thresholds}, site.params)


def exact_match(system, site, target, g, p, tune, budget, cap):
    """Count the union of target and frozen other-class alerts during threshold selection."""
    col = system.keys.index(target)
    other = bench.fire(system, p, g.row, site)
    other[:, col] = False
    other_any = other.any(axis=1)
    rule = system.rule(target)
    settings = [site.thresholds[target]]
    for family in ("both", "primary", "fallback"):
        # Test a symmetric range around the independently calibrated class cutoff.
        single = bench.Site(site.name, "", {target: site.thresholds[target]}, site.params)
        settings.extend(bench.shifted(single, system, family, float(delta)).thresholds[target]
                        for delta in np.linspace(-3, 3, 301) if delta)
    settings.append((np.inf, np.inf))
    tested = []
    for t, u in dict.fromkeys(settings):
        active = rule.decide(p[:, col], g.row, t, u)[1]
        total = int(bench.episode_starts(active | other_any, g.row).sum())
        within_class = int(bench.episode_starts(active, g.row).sum())
        if total <= budget and (cap is None or within_class <= cap):
            tested.append((total, within_class, t, u))
    if not tested:
        raise ValueError(f"No feasible threshold for {target} at budget {budget}")
    count = max(x[0] for x in tested)
    t0, u0 = site.thresholds[target]

    def rank(x):
        _, within, t, u = x
        hw, v = tune
        delay = bench.event_delays(hw, rule.decide(v[:, col], hw.row, t, u)[1])
        good = delay <= 5
        # No test event labels participate in this choice.
        return int(good.sum()), -float(delay[good].sum()), -within, -abs(t - t0) - abs(u - u0)

    _, within, t, u = max((x for x in tested if x[0] == count), key=rank)
    return replace_threshold(site, target, (t, u)), dict(target_episodes=budget, attained=count,
                                                         target_class_cap=cap, class_episodes=within)


def real_inputs(system, detector, base_heads, cache, readouts, transform=bench.sigmoid):
    store = bench.RecordingStore.named()
    rows = []
    for slug in store.slugs():
        label = bench.LABELS / f"{slug}.json"
        if not label.exists():
            continue
        with np.load(bench.OUT / "real" / f"{slug}.npz") as z:
            wide = cache.layout.dequantise(z["main"], z["extra"])
        common = Features(detector.layout, wide.x[:, :215].copy(order="C"), wide.row)
        x = bench.ScoringContext(common, base_heads)
        base = {h.key: h.source.raw(x) for h in system.hazards}
        extras = {name: transform(head.scores(wide)[:, 0]) for name, head in readouts.items()}
        events = bench.labelled_events(json.loads(label.read_text()), {"label_map": detector.spec.label_map()})
        starts = store.window_starts(slug, 2, 1)
        assert len(starts) == len(wide)
        rows.append((base, extras, starts, events))
    assert len(rows) == 98 and sum(len(x[3]) for x in rows) == 353
    return rows


def real_scores(system, rows, site, target, arm):
    result = []
    for raw, extra, starts, events in rows:
        probs = np.column_stack([bench.sigmoid(np.asarray(h.source.combine(raw[h.key], site.params.get(h.key, {})),
                                                          dtype=np.float32)) for h in system.hazards])
        if arm != "base":
            probs[:, system.keys.index(target)] = extra[f"{target}/{arm}"]
        result.append((probs, starts, events))
    return result


def run():
    torch.set_num_threads(3)
    dest = bench.OUT / "selected"
    dest.mkdir(exist_ok=True)
    detector = bench.Detector.load(bench.bundle_path(bench.STRIX_35.name))
    cache = bench.cache_for(527, detector)
    meta = json.loads(bench.recipe().feature_metadata.read_text())
    previous = json.loads((bench.OUT / "comparison_23.json").read_text())
    report = json.loads((DIR / "results.json").read_text())
    assert report["graph_sha256"] == hashlib.sha256(bench.recipe().feature_model.read_bytes()).hexdigest()
    assert previous == report["variants"]["23"]
    heads = {h.name: bench.LinearHead.load(bench.OUT / "23" / h.file) for h in bench.STRIX_35.heads}
    system = bench.System(detector.spec.hazards, detector.spec.fallback, detector.spec.budget_per_hour,
                          detector.spec.relabelling)
    ctx = bench.BuildContext(system, cache, heads, heads)
    readouts, training = fit_heads(cache, meta, dest)
    recordings = real_inputs(system, detector, heads, cache, readouts)

    def part(name):
        return precompute(cache, detector, system, heads, readouts, name)

    development = part(TRAIN_MIX)
    out = {"graph_sha256": report["graph_sha256"], "training": training, "profiles": {}}
    for profile in (bench.HOME, bench.HOSPITAL):
        name = profile.name
        cal = part(profile.calibration_part)
        pools = {"calibration": cal, "reviewed": profile.without_hazards(part(profile.background_part))}
        if profile is bench.HOSPITAL:
            cal = profile._draws(cal)[profile.device_index]
            pools.update(calibration=cal, test=part(bench.COCHL_TEST_STREAM))
        mix = part(profile.mixture_part if profile is bench.HOME else bench.COCHL_TEST_MIX)
        groups = [ctx.events(mix, set(system.keys))]
        if profile is bench.HOME:
            groups.append(ctx.events(part("sins_test"), {"adult_cry"}))
        out["profiles"][name] = {}
        for target, options in ARMS.items():
            tune = development.select_rows(np.array([r.hazard == target and held(r.event_clip)
                                                       for r in development.hw.rows]))
            col = system.keys.index(target)
            row = out["profiles"][name][target] = {}
            for split, policy in STAGES:
                if split not in pools:
                    continue
                fixed = other_site(name, previous, policy)
                ref = previous[name][policy]["calibration"] if split == "calibration" else (
                    previous[name][policy]["background"][split])
                by_mode = row[split] = {}
                for arm in options:
                    cal_p = arm_probs(system, cal, fixed, target, arm)
                    initial = calibrate(cal_p[:, col], cal.row, bench.stream_hours(cal.hw),
                                        system.budget_per_hour, system.rule(target))
                    center = replace_threshold(fixed, target, initial)
                    current = pools[split]
                    current_p = arm_probs(system, current, fixed, target, arm)
                    test = [(g, arm_probs(system, g.scored, fixed, target, arm)) for g in groups]
                    real = real_scores(system, recordings, fixed, target, arm)
                    dev = tune.hw, arm_probs(system, tune, fixed, target, arm)
                    by_mode[arm] = {}
                    for condition, cap in (("total", None), ("total_and_class", ref["classes"][target])):
                        chosen, selection = exact_match(system, center, target, current, current_p, dev,
                                                        ref["episodes"], cap)
                        stats = {k: bench.bg_stats(system, g, arm_probs(system, g, fixed, target, arm), chosen)
                                 for k, g in pools.items()}
                        by_mode[arm][condition] = dict(selection=selection, background=stats,
                            target_thresholds=[float(x) if np.isfinite(x) else None for x in chosen.thresholds[target]],
                            mixtures=bench.mixture_stats(system, test, chosen),
                            real=bench.real_stats(system, real, chosen))
                    first = by_mode[arm]["total"]
                    print(name, target, split, arm, first["selection"],
                          first["real"]["classes"][target]["hits_5s"], first["mixtures"]["classes"][target]["hits_5s"],
                          flush=True)
    (DIR / "selected_results.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    run()
