"""Compare temporal evidence accumulation and calibration duration on paired SINS home events."""
from dataclasses import replace
from pathlib import Path

import numpy as np

from rsed.context.alerts import episode_starts
from rsed.hazard_eval import (choose_threshold_rule, event_hits, keep_hazards, kofn, scores,
                              stream_hours, tune_detector)
from rsed.hazard_head import LinearHead, apply_hybrid, hybrid_hazards
from rsed.hazard_mix import HazardWindows
from rsed.hazards import canonical_key, enabled_hazards
from rsed.memguard import start_memory_guard

CONTINUOUS = ("alarm", "baby_cry", "siren")
HEADS = {
    "mn02": "src/rsed/metadata/hazard_models/strix_mn02_head_blocks_logits_w2s.npz",
    "mn04": "src/rsed/metadata/hazard_models/strix_head_blocks_logits_w2s.npz",
}


def accumulated(values, rows):
    """Causal three-window discounted sum, reset at every clip boundary."""
    result = values.copy()
    for lag, weight in ((1, 0.7), (2, 0.49)):
        result[lag:] += weight * values[:-lag] * (rows[lag:] == rows[:-lag])
    return result


def evaluate(model):
    head = LinearHead.load(HEADS[model])
    hazards = hybrid_hazards(enabled_hazards(), head, {k: {"source": "head"} for k in ("glass_break", "scream", "fire")})

    def load(name):
        hw = HazardWindows.load(f"cache/v6/hazards_{model}_{name}.npz")
        if hw.meta["errors"] or hw.meta["render_version"] != 4:
            raise ValueError(f"Invalid input cache {name}")
        return apply_hybrid(hw, head)

    budget = 0.5 / len(hazards)
    tune = keep_hazards(load("asc_8k_tune_mix_w2_h1"), [h.key for h in hazards])
    stream = load("asc_8k_tune_stream_w2_h1")
    detectors = {h.key: tune_detector(h, tune, stream, budget, "n-shots") for h in hazards}
    del tune, stream
    cal = load("sins_8k_tune_stream_w2_h1_first48h")
    day1 = load("sins_8k_tune_stream_w2_h1_first24h")
    test = load("sins_8k_test_mix_w2_h1")
    bg = load("sins_8k_test_stream_w2_h1")
    assert day1.rows == cal.rows[:len(day1.rows)]
    assert len(day1.rows) == 1440 and len(cal.rows) == 2880
    count = len(day1.row)
    np.testing.assert_array_equal(cal.row[:count], day1.row)
    np.testing.assert_array_equal(cal.start_s[:count], day1.start_s)
    # Preserve the exact cached first-day scores used in the published 24-hour reference.
    cal.logits[:count] = day1.logits
    assert max(r.bg_key for r in cal.rows) < min(r.bg_key for r in test.rows + bg.rows)
    hours = stream_hours(bg).sum()
    keys = np.array([canonical_key(r.hazard) for r in test.rows])
    levels = np.array([r.ebr if r.ebr is not None else np.nan for r in test.rows])
    scored = np.isin(keys, [h.key for h in hazards if h.recall_scored])
    system, details = [], []
    for duration, evidence in ((24, False), (24, True), (48, False), (48, True)):
        label = "accumulation" if evidence else "N-shots"
        site = day1 if duration == 24 else cal
        calibration_hours = float(stream_hours(site).sum())
        alerts = np.zeros(len(bg.row), bool)
        delays = np.full(len(test.rows), np.nan)
        for key, detector in detectors.items():
            rule = tuple(detector["rule"])
            classes = detector["classes"]
            site_s, test_s, bg_s = (scores(hw, classes) for hw in (site, test, bg))
            match = test
            if evidence and key in CONTINUOUS:
                site_s, test_s, bg_s = (accumulated(s, hw.row) for s, hw in
                                         ((site_s, site), (test_s, test), (bg_s, bg)))
                # Hold the original event-credit interval fixed across decision rules.
                match = replace(test, offset=test.offset + (rule[1] - 1) * test.meta["hop_seconds"])
                rule = (1, 1)
            thr = choose_threshold_rule(site_s, site.row, calibration_hours, budget, rule)
            active = kofn(bg_s >= thr, bg.row, rule)
            alerts |= active
            _, delay = event_hits(test_s, thr, match, rule)
            own = keys == key
            delays[own] = delay[own]
            if key in CONTINUOUS:
                mid = own & np.isin(levels, [6, 10])
                hits = delay[mid & np.isfinite(delay)]
                latency = f"{np.median(hits):.2f}" if hits.size else "—"
                details.append(f"| {model.upper()} | {duration} | {label} | {key} | {len(hits)}/{mid.sum()} "
                               f"({len(hits)/mid.sum():.1%}) | {(hits <= 3).sum()/mid.sum():.1%} | {latency} | "
                               f"{episode_starts(active, bg.row).sum()} |")
        recalls = [np.isfinite(delays[scored & np.isin(levels, group)]).mean() for group in ([20, 30], [6, 10, 12], [0])]
        count = episode_starts(alerts, bg.row).sum()
        system.append(f"| {model.upper()} | {duration} | {label} | " + " | ".join(f"{x:.1%}" for x in recalls)
                      + f" | {count} | {count/hours:.2f} |")
    return system, details


if __name__ == "__main__":
    start_memory_guard(6000)
    results = [evaluate(model) for model in HEADS]
    print("| Backbone | Calibration (h) | Rule | Near | Mid | 0 dB | False alarms | FA/h |")
    print("|---|---:|---|---:|---:|---:|---:|---:|")
    for system, _ in results:
        print(*system, sep="\n")
    print("\n## Mid-level results for sustained hazards\n")
    print("| Backbone | Calibration (h) | Rule | Hazard | Detected / events | Detected within 3 s | Median delay of hits (s) | False alarms |")
    print("|---|---:|---|---|---:|---:|---:|---:|")
    for _, details in results:
        print(*details, sep="\n")
