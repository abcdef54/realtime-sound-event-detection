"""Strix 3.5 with three changed evidence-accumulation (fallback) formulas, each alone, using cached INT8 features.

Every arm keeps the released heads, score sources and offsets, primary k-of-n rules and thresholds, relabelling,
the fallback's eligibility (after two consecutive primary misses) and its segment reset (new recording or primary
hit). Only the fallback score changes, and its threshold is recalibrated with the recipe's rule on the same
calibration background and budget.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import json
from math import lcm
from pathlib import Path

import numpy as np

from rsed.build import data
from rsed.build.evaluate import LEVELS, collect
from rsed.build.recipe import STRIX_35
from rsed.build.sites import BuildContext, HOME, HOSPITAL, held_out_events
from rsed.build.splits import is_calibration_user, user_of
from rsed.build.system import System, stream_hours
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.calibration import fallback_threshold
from rsed.detector.decision import LOGIT_CLIP, EvidenceFallback, row_starts
from rsed.detector.spec import Site, sha256
from rsed.reallife.evaluate import detection_delays, labelled_events
from rsed.recordings import RecordingStore

ROOT = Path(__file__).resolve().parents[4]
COCHL_TEST_MIX = "cochl_full_test_mix_w2_h1_hospital"
COCHL_TEST_STREAM = "cochl_full_test_stream_w2_h1_hospital"
# Nominal n alarms per hazard per day is (n + 0.5) / 24 per hour, as in the recipe: 1/day is the released budget.
BUDGETS = {"1_per_day": None, "2_per_day": 2.5 / 24}
REFERENCE = "strix_3.5"


# ----------------------------------------------------------------------------------------- the three formulas
def logits(s: np.ndarray) -> np.ndarray:
    c = np.clip(s, LOGIT_CLIP, 1 - LOGIT_CLIP)
    return np.log(c / (1 - c)).astype(c.dtype).astype(np.float64)  # as the released fallback computes them


def segments(row: np.ndarray, primary: np.ndarray) -> np.ndarray:
    return np.cumsum(row_starts(row) | primary)


def eligible(primary: np.ndarray, row: np.ndarray) -> np.ndarray:
    """As the released fallback: not a primary window, and the previous window of the recording was no primary."""
    if not len(primary):
        return np.empty(0, bool)
    return ~primary & np.r_[False, (~primary[:-1]) & (row[1:] == row[:-1])]


def last_three(v: np.ndarray, seg: np.ndarray) -> np.ndarray:
    z = v.copy()
    for lag in (1, 2):
        z[lag:] += v[:-lag] * (seg[lag:] == seg[:-lag])
    return z


@dataclass(frozen=True)
class Released(EvidenceFallback):
    """The released formula itself, at another length or weighting."""

    def label(self):
        return f"{self.windows} windows, {self.weights}, {self.values}"


@dataclass(frozen=True)
class FlooredLogit(EvidenceFallback):
    """Variant 1: the released 3-window equal-weight logit sum, each window's log-odds floored at `floor`."""
    floor: float = 0.0

    def label(self):
        return f"floor {self.floor:g}"

    def score(self, s, row, primary):
        seg = segments(row, primary)
        v = np.where(primary, 0.0, np.maximum(logits(s), self.floor))
        return np.where(eligible(primary, row), last_three(v, seg), -np.inf)


@dataclass(frozen=True)
class LeakyCusum(EvidenceFallback):
    """Variant 2: S_t = max(0, gamma * S_(t-1) + (z_t - mu)), z = log-odds; S starts at 0 in each segment and is
    0 at a primary window."""
    gamma: float = 0.75
    mu: float = 0.0

    def label(self):
        return f"gamma {self.gamma:g}, mu {self.mu:g}"

    def score(self, s, row, primary):
        z = (logits(s) - self.mu).tolist()
        seg, prim = segments(row, primary).tolist(), primary.tolist()
        out, acc, last = [0.0] * len(z), 0.0, None
        for i, x in enumerate(z):
            if seg[i] != last:
                acc, last = 0.0, seg[i]
            acc = 0.0 if prim[i] else max(0.0, self.gamma * acc + x)
            out[i] = acc
        return np.where(eligible(primary, row), np.asarray(out), -np.inf)


@dataclass(frozen=True)
class LocalContrast(EvidenceFallback):
    """Variant 3: each window's log-odds minus the mean log-odds of the up to `k` earlier non-primary windows of its
    segment (0 when there is none), summed over the last 3 windows; eligible only when the current log-odds are at
    least `z_min`."""
    k: int = 5
    z_min: float = 0.0

    def label(self):
        return f"K {self.k}, z_min {self.z_min:g}"

    def score(self, s, row, primary):
        z = logits(s)
        seg = segments(row, primary)
        base = np.where(primary, 0.0, z)
        total, count = np.zeros(len(z)), np.zeros(len(z))
        for lag in range(1, self.k + 1):
            same = (seg[lag:] == seg[:-lag]) & ~primary[:-lag]
            total[lag:] += base[:-lag] * same
            count[lag:] += same
        dz = np.where(primary | (count == 0), 0.0, z - total / np.maximum(count, 1))
        ok = eligible(primary, row) & (z >= self.z_min)
        return np.where(ok, last_three(dz, seg), -np.inf)


FAMILIES = {
    # Variant 1 and the gamma values of variant 2 are the ones given in the shared design; mu, K and z_min are this
    # experiment's choice (no values were given).
    "floored_logit": [FlooredLogit(floor=f) for f in (-2.0, -1.0, 0.0)],
    "leaky_cusum": [LeakyCusum(gamma=g, mu=m) for g in (0.6, 0.75) for m in (-1.0, 0.0, 1.0, 2.0)],
    "local_contrast": [LocalContrast(k=k, z_min=z) for k in (3, 5, 8) for z in (-1.0, 0.0, 1.0)],
}

# The released formula over more windows: every point is frozen and evaluated (one per family).
LENGTHS = {f"{w} windows, {weights}": [Released(windows=w, weights=weights, values="logit")]
           for weights in ("equal", "decay0.7") for w in (3, 5, 8, 12)}


# ----------------------------------------------------------------------------------------------- calibration
def refit(system: System, bg, base: Site, budget: float) -> Site:
    """`base` with each hazard's fallback threshold recalibrated for `system.fallback` (primary unchanged)."""
    hours, row = stream_hours(bg.hw), bg.row
    thresholds = {}
    for k in system.keys:
        s, rule = system.probs(bg, base, k), system.rule(k)
        t = base.thresholds[k][0]
        primary = rule.primary(s >= t, row)
        thresholds[k] = (t, fallback_threshold(rule.fallback.score(s, row, primary), row, hours, budget))
    return replace(base, thresholds=thresholds)


def class_weights(groups, keys):
    counts = {k: int(sum((g.hazard == k).sum() for g in groups)) for k in keys}
    scale = lcm(*counts.values())
    return {k: scale // n for k, n in counts.items()}


def development(system, groups, site, weights):
    records = collect(system, groups, site, True)
    hits = {k: sum(r["hazard"] == k and r["aware"] <= 5 for r in records) for k in weights}
    return sum(hits[k] * weights[k] for k in hits), sum(hits.values()), records


def lead_in(groups):
    """Per counted event: whole background windows of its row before the event starts."""
    out = {}
    for g in groups:
        hw = g.scored.hw
        win = float(hw.meta["window_seconds"])
        before = np.bincount(hw.row, weights=(hw.start_s + win <= hw.onset[hw.row]), minlength=len(hw.rows))
        for n in before[g.hazard != ""].astype(int).tolist():
            out[n] = out.get(n, 0) + 1
    return dict(sorted(out.items()))


# ------------------------------------------------------------------------------------------------ evaluation
def metrics(keys, records, baseline=None):
    report = {}
    groups = [("all", lambda r: True)] + [(k, lambda r, k=k: r["hazard"] == k) for k in keys]
    if "level" in records[0]:
        groups += [(f"level_{name}", lambda r, b=b: r["level"] in b) for name, b in LEVELS.items()]
    for key, keep in groups:
        picked = [i for i, r in enumerate(records) if keep(r)]
        if not picked:
            continue
        aware = np.array([records[i]["aware"] for i in picked], dtype=float)
        found = aware <= 5
        info = dict(events=len(picked), class_hits_5s=int(found.sum()), class_hits_any_time=int(np.isfinite(aware).sum()),
                    median_delay_s_within_5s=float(np.median(aware[found])) if found.any() else None)
        if baseline is not None:
            before = np.array([baseline[i]["aware"] for i in picked], dtype=float) <= 5
            info.update(gained_5s=int((~before & found).sum()), lost_5s=int((before & ~found).sum()))
        report[key] = info
    return report


def background(system, bg, site):
    alerts = system.fired(bg, site)
    count = int(episode_starts(alerts.any(axis=1), bg.row).sum())
    hours = stream_hours(bg.hw)
    return dict(hours=hours, episodes=count, episodes_per_hour=count / hours,
                by_hazard=dict(zip(system.keys, [int(episode_starts(v, bg.row).sum()) for v in alerts.T])))


def real_recordings(det):
    # Labels from this checkout, so a run reproduces from the commit and not from edits in progress elsewhere.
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
                  "decisions": {site.name: {"fired": decision.fired}}, "scores_by_set": {site.name: decision.scores}}
        for e in events:
            times = detection_delays(review, site.name, e["hazard"], e["start"], e["end"])
            path = None
            if e["hazard"] in decision.keys:  # the class's log-odds from 4 s before the event to 5 s into it
                j = decision.keys.index(e["hazard"])
                pick = [i for i, st in enumerate(starts_s) if e["start"] - 4 <= st and st + 2 <= e["start"] + 5]
                path = [[round(starts_s[i] + 2 - e["start"], 2), round(float(logits(decision.scores[i, j:j + 1])[0]), 2),
                         bool(decision.primary[i, j]), bool(decision.fired[i, j])] for i in pick]
            records.append(dict(slug=slug, hazard=e["hazard"], start=e["start"], **times, path=path))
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


def real_changes(records, baseline):
    """Events one arm detects within 5 s and the reference does not (gained), or the reverse (lost)."""
    hit = lambda r: r["aware"] is not None and r["aware"] <= 5  # noqa: E731
    keep = ("slug", "hazard", "start", "aware")
    return dict(gained=[{**{k: r[k] for k in keep}, "reference_aware": b["aware"], "path": r["path"]}
                        for r, b in zip(records, baseline) if hit(r) and not hit(b)],
                lost=[{**{k: r[k] for k in keep}, "reference_aware": b["aware"], "path": b["path"]}
                      for r, b in zip(records, baseline) if hit(b) and not hit(r)])


# ------------------------------------------------------------------------------------------------- the run
def calibration_backgrounds(ctx):
    home_cal = ctx.score(HOME.calibration_part)
    part = ctx.cache.part(HOSPITAL.calibration_part)
    part = part.select_rows(np.array([r.scene in HOSPITAL.scenes and is_calibration_user(user_of(r))
                                      for r in part.rows]))
    return {HOME.name: [home_cal], HOSPITAL.name: HOSPITAL._draws(ctx.system.score(part, ctx.final))}


def fit(ctx, det, output):
    system = ctx.system
    print("Loading development mixtures and calibration backgrounds", flush=True)
    groups = held_out_events(ctx, STRIX_35.held_out_parts)
    weights = class_weights(groups, system.keys)
    backgrounds = calibration_backgrounds(ctx)
    frozen = dict(lead_in_development=lead_in(groups), class_weights=weights, selection={}, arms={},
                  calibration_hours={p: [stream_hours(bg.hw) for bg in d] for p, d in backgrounds.items()})
    for protocol in (HOME, HOSPITAL):
        draws, device = backgrounds[protocol.name], protocol.device_index
        bases = {}
        for budget_name, budget in BUDGETS.items():
            if budget is None:
                bases[budget_name] = [det.site(protocol.name) if i == device
                                      else system.calibrate(bg, protocol.name, protocol.description)
                                      for i, bg in enumerate(draws)]
            else:
                at = replace(system, budget_per_hour=budget)
                bases[budget_name] = [at.calibrate(bg, protocol.name, protocol.description) for bg in draws]
        # The released fallback formula must give back the released thresholds.
        released = det.site(protocol.name)
        again = refit(system, draws[device], released, system.budget_per_hour)
        assert again.thresholds == released.thresholds, protocol.name

        # Select each formula's parameters on the released draw and budget, development mixtures only.
        bg, base = draws[device], bases["1_per_day"][device]
        ref_weighted, ref_hits, ref_records = development(system, groups, base, weights)
        grid_report = {REFERENCE: dict(dev_weighted=ref_weighted, dev_hits=ref_hits,
                                       calibration_episodes=system.false_alarms(bg, base),
                                       development=metrics(system.keys, ref_records))}
        chosen = {}
        for family, variants in FAMILIES.items():
            rows = []
            for v in variants:
                sys_v = replace(system, fallback=v)
                site = refit(sys_v, bg, base, system.budget_per_hour)
                weighted, hits, records = development(sys_v, groups, site, weights)
                episodes = sys_v.false_alarms(bg, site)
                rows.append(dict(params=v.label(), dev_weighted=weighted, dev_hits=hits, calibration_episodes=episodes,
                                 development=metrics(system.keys, records, ref_records),
                                 fallback_thresholds={k: site.thresholds[k][1] if np.isfinite(site.thresholds[k][1]) else None
                                                     for k in system.keys}))
                print(protocol.name, family, v.label(), "dev", hits, "cal episodes", episodes, flush=True)
            best = max(range(len(rows)), key=lambda i: (rows[i]["dev_weighted"], rows[i]["dev_hits"],
                                                         -rows[i]["calibration_episodes"]))
            chosen[family] = variants[best]
            grid_report[family] = dict(grid=rows, selected=rows[best]["params"])
        frozen["selection"][protocol.name] = grid_report

        # Freeze every arm on every draw and budget before loading any test data.
        arms = {}
        for budget_name, budget in BUDGETS.items():
            b = system.budget_per_hour if budget is None else budget
            arms[budget_name] = []
            for i, bg in enumerate(draws):
                base = bases[budget_name][i]
                per = {REFERENCE: (system.fallback, base)}
                for family, v in chosen.items():
                    per[family] = (v, refit(replace(system, fallback=v), bg, base, b))
                arms[budget_name].append(per)
        frozen["arms"][protocol.name] = {
            budget_name: [{name: dict(params=getattr(fb, "label", lambda: "released")(),
                                      thresholds={k: [x if np.isfinite(x) else None for x in pair]
                                                  for k, pair in site.thresholds.items()},
                                      calibration_episodes=replace(system, fallback=fb).false_alarms(draws[i], site))
                           for name, (fb, site) in per.items()} for i, per in enumerate(draw_arms)]
            for budget_name, draw_arms in arms.items()}
        ctx_arms = frozen.setdefault("_arms", {})
        ctx_arms[protocol.name] = arms
    live = frozen.pop("_arms")
    (output / "calibration.json").write_text(json.dumps(frozen, indent=1, allow_nan=False) + "\n")
    return live, frozen


def evaluate(ctx, det, arms, frozen):
    system, keys = ctx.system, ctx.system.keys
    print("Thresholds frozen. Loading test datasets and real recordings", flush=True)
    home_g = [ctx.events(ctx.score(HOME.mixture_part), set(keys)), ctx.events(ctx.score("sins_test"), {"adult_cry"})]
    hospital_g = [ctx.events(ctx.score(COCHL_TEST_MIX), set(keys))]
    home_bg = ctx.score(HOME.background_part)
    hospital_bg = HOSPITAL.without_hazards(ctx.score(HOSPITAL.background_part))
    real = list(real_recordings(det))
    assert len(real) == 98 and sum(len(events) for _, _, _, events in real) == 353
    result = dict(detector=STRIX_35.name, bundle_spec_sha256=sha256(det.bundle / "spec.json"),
                  real_recordings=len(real), real_events=353, lead_in_test=dict(home=lead_in(home_g),
                                                                                  hospital=lead_in(hospital_g)),
                  by_site={})
    for protocol, groups, bg in [(HOME, home_g, home_bg), (HOSPITAL, hospital_g, hospital_bg)]:
        site_out = result["by_site"][protocol.name] = dict(released_draw=protocol.device_index, budgets={})
        for budget_name, draw_arms in arms[protocol.name].items():
            draws_out = []
            for draw, per in enumerate(draw_arms):
                by_arm = {}
                ref_fb, ref_site = per[REFERENCE]
                mix_base = collect(system, groups, ref_site, True)
                real_base, _ = real_observations(det, ref_site, real)
                for name, (fb, site) in per.items():
                    sys_v = replace(system, fallback=fb)
                    det_v = Detector(replace(det.spec, fallback=fb), det.layout, det.heads, det.bundle)
                    assert det_v.spec.rule(keys[0]).fallback is fb
                    mix = collect(sys_v, groups, site, True)
                    records, episodes = real_observations(det_v, site, real)
                    entry = dict(params=frozen["arms"][protocol.name][budget_name][draw][name]["params"],
                                 background=background(sys_v, bg, site), mixtures=metrics(keys, mix, mix_base),
                                 real=metrics(keys, records, real_base), real_alert_episodes=episodes)
                    if name != REFERENCE:
                        entry["real_paired_bootstrap"] = paired_interval(records, real_base)
                        if draw == protocol.device_index:
                            entry["real_changes"] = real_changes(records, real_base)
                    by_arm[name] = entry
                ref = by_arm[REFERENCE]
                if budget_name == "1_per_day" and draw == protocol.device_index:
                    expected = ((5, 1142, 267) if protocol is HOME else (8, 1330, 227))
                    got = (ref["background"]["episodes"], ref["mixtures"]["all"]["class_hits_5s"],
                           ref["real"]["all"]["class_hits_5s"])
                    assert got == expected, (protocol.name, got, expected)
                draws_out.append(by_arm)
                print(protocol.name, budget_name, "draw", draw, {n: (v["background"]["episodes"],
                      v["mixtures"]["all"]["class_hits_5s"], v["real"]["all"]["class_hits_5s"])
                      for n, v in by_arm.items()}, flush=True)
            site_out["budgets"][budget_name] = draws_out
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for the frozen calibration and evaluation JSON")
    parser.add_argument("--smoke", action="store_true", help="one parameter per formula, released budget only")
    parser.add_argument("--sweep", choices=("formulas", "length"), default="formulas",
                        help="the three changed formulas, or the released formula over 3 to 12 windows")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.sweep == "length":
        FAMILIES.clear()
        FAMILIES.update(LENGTHS)
    if args.smoke:
        global BUDGETS
        BUDGETS = {"1_per_day": None}
        for family in FAMILIES:
            FAMILIES[family] = FAMILIES[family][:1]
    det = Detector.load(bundle_path(STRIX_35.name))
    system = System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    cache = data.FeatureCache(STRIX_35.features_key, det.layout, STRIX_35.window_features)
    ctx = BuildContext(system, cache, det.heads, det.heads)
    arms, frozen = fit(ctx, det, args.output)
    result = evaluate(ctx, det, arms, frozen)
    result["calibration"] = frozen
    (args.output / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
