"""Paired diagnostic with eight unrelated same-scene background scores before each test mixture."""

import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

import experiment as old
import recheck as audit
from rsed.build import data
from rsed.build.sites import HOME, HOSPITAL, BuildContext
from rsed.build.system import System
from rsed.detector import Detector, bundle_path


def prefix_indices(g, background, rng):
    hw = background.hw
    ids, starts, counts = np.unique(hw.row, return_index=True, return_counts=True)
    spans = {}
    for i, start, count in zip(ids, starts, counts):
        if count >= 8:
            r = hw.rows[i]
            spans.setdefault(r.scene, []).append((r.bg_key, start, count))
    if any(len({key for key, _, _ in spans[scene]}) < 2 for scene in {r.scene for r in g.scored.hw.rows}):
        raise ValueError('Each mixture scene requires at least two distinct background clips')
    prefix = []
    for r in g.scored.hw.rows:
        options = spans[r.scene]
        while True:
            key, start, count = options[rng.integers(len(options))]
            if key != r.bg_key:
                break
        pos = start + rng.integers(count - 7)
        prefix.append(np.arange(pos, pos + 8))
    return np.array(prefix)


def warm(det, system, bg, groups, site, weights, entry, original, seed):
    rng = np.random.default_rng(seed)
    bg_raw = old.logits(system, bg, site)
    totals = {}
    for g in groups:
        raw = old.logits(system, g.scored, site)
        prefix = prefix_indices(g, bg, rng)
        row = g.scored.row
        counts = np.bincount(row)
        full_row = np.repeat(np.arange(len(counts)), counts + 8)
        first = np.cumsum(counts + 8) - (counts + 8)
        keep = np.arange(len(full_row)) >= first[full_row] + 8
        extended = {}
        for k, z in raw.items():
            arr = np.empty(len(full_row), np.float32)
            arr[keep], arr[~keep] = z, bg_raw[k][prefix.ravel()]
            extended[k] = arr
        fr, _ = audit.frames(det, site, extended, full_row, weights, entry["limits"])
        p8 = old.probability_options(extended, full_row, weights)[8]
        pair = {k: tuple(np.inf if v is None else v for v in t) for k, t in original["thresholds"].items()}
        decision = det.decide(np.column_stack([p8[k] for k in det.keys]), full_row, replace(site, thresholds=pair))
        arms = {"old_full_replacement": decision.fired}
        for arm, policy in entry["arms"].items():
            p, f = audit.streams(det, fr, policy)
            arms[arm] = p | f
        for arm, fired in arms.items():
            for i, key in enumerate(det.keys):
                t = audit.strict_delay(g.scored.hw, fired[keep, i])
                rows = g.hazard == key
                totals[arm] = totals.get(arm, 0) + int((t[rows] <= 5).sum())
    return totals


def main(directory):
    results = json.loads((directory / "audit_results.json").read_text())
    prev = json.loads(Path(__file__).with_name("results.json").read_text())
    det = Detector.load(bundle_path(old.STRIX_35.name))
    system = System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    ctx = BuildContext(system, data.FeatureCache(old.STRIX_35.features_key, det.layout, old.STRIX_35.window_features),
                       det.heads, det.heads)
    out = {}
    for proto in (HOME, HOSPITAL):
        name, i = proto.name, proto.device_index
        entry = results[name][i]
        groups = [ctx.events(ctx.score(HOME.mixture_part if proto == HOME else old.COCHL_TEST_MIX), set(det.keys))]
        if proto == HOME:
            groups.append(ctx.events(ctx.score("sins_test"), {"adult_cry"}))
        bg = ctx.score(HOME.background_part if proto == HOME else old.COCHL_TEST_STREAM)
        weights = {int(n): {k: np.array(w, np.float32) for k, w in c.items()}
                   for n, c in prev["sites"][name]["fit"]["history_coefficients"].items()}
        original = prev["sites"][name]["draws"][i]["history_8"]
        out[name] = [warm(det, system, bg, groups, det.site(name), weights, entry, original, seed)
                     for seed in (17, 42, 101)]
        print(name, out[name], flush=True)
    old.dump(directory / "warm_start.json", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
