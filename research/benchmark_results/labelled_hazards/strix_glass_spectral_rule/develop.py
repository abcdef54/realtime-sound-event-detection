"""Replay an optional glass spectral verifier on top of the locked three-rule PC policy."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import torch

from rsed.hazards.mixtures import EVENT_ROOTS, SR, EventAudio, HazardWindows, band_limit, render
from rsed.models.frontend import LogMelFrontend

from spectrum import CUES, signature

TEMPORAL_STUDY = Path(__file__).resolve().parents[1] / "strix_score_history"
sys.path.insert(0, str(TEMPORAL_STUDY))
import final_validation as baseline

audit = baseline.audit
old = baseline.old
GLASS = "glass_break"
BELOW_PRIMARY = 1.0  # logit units
ARMS = ("below", "all")


class Spectrograms:
    """Re-render only the rows whose existing scores open the gate."""

    def __init__(self):
        self.events = EventAudio(EVENT_ROOTS)
        self.frontend = LogMelFrontend().eval()

    @torch.inference_mode()
    def from_waveform(self, y, starts):
        out = np.full((len(starts), len(CUES)), np.nan, dtype=np.float32)
        if not len(starts):
            return out
        window_len = 2 * SR
        pad = max(0, int(starts[-1]) + window_len - len(y))
        if pad:
            y = np.pad(y, (0, pad))
        for offset in range(0, len(starts), 32):
            batch = starts[offset:offset + 32]
            wav = np.stack([y[start:start + window_len] for start in batch]).astype(np.float32)
            if y.dtype == np.int16:
                wav /= 32768.0
            for index, mel in enumerate(self.frontend(torch.from_numpy(wav)).numpy(), offset):
                x = signature(mel)
                if x is not None:
                    out[index] = x
        return out

    def cues(self, hw, windows):
        out = np.full((len(windows), len(CUES)), np.nan, dtype=np.float32)
        window_rows = hw.row[windows]
        for row_id in np.unique(window_rows):
            positions = np.flatnonzero(window_rows == row_id)
            y, onset, offset = render(hw.rows[row_id], self.events, limit_peak=hw.meta.get("limit_peak", True))
            if not np.allclose([onset, offset], [hw.onset[row_id], hw.offset[row_id]], equal_nan=True):
                raise ValueError(f"Rendered event does not match cached windows for {hw.rows[row_id].mix_id}")
            if hw.meta["bandwidth"] == "8k":
                y = band_limit(y)
            starts = np.rint(hw.start_s[windows[positions]] * SR).astype(int)
            out[positions] = self.from_waveform(y, starts)
        return out


@dataclass
class Replay:
    hw: HazardWindows
    glass: np.ndarray
    any_alert: np.ndarray
    windows: np.ndarray
    logits: np.ndarray
    below: np.ndarray
    cues: np.ndarray

    def gate(self, arm):
        return self.below if arm == "below" else np.ones(len(self.windows), dtype=bool)

    def with_alerts(self, values, arm, threshold):
        alerts = np.zeros(len(self.glass), bool)
        if threshold is not None:
            alerts[self.windows] = self.gate(arm) & (values > threshold)
        return alerts


def glass_candidates(logits, probs, glass, threshold):
    logit_threshold = np.log(threshold / (1 - threshold))
    windows = np.flatnonzero(~glass & (logits >= logit_threshold - BELOW_PRIMARY))
    return windows, probs[windows] < threshold


def replay(det, system, site, weights, draw, scored, spectra):
    hw = scored.hw
    if (hw.meta["window_seconds"], hw.meta["hop_seconds"]) != (2, 1):
        raise ValueError("The locked three-rule replay uses 2 s windows and 1 s hops")
    raw = old.logits(system, scored, site)
    frame, _ = audit.frames(det, site, raw, scored.row, weights, draw["limits"])
    p, f = audit.streams(det, frame, draw["arms"]["history"]["policy"])
    fired = p | f
    glass_index = det.keys.index(GLASS)
    glass = fired[:, glass_index]
    threshold = site.thresholds[GLASS][0]
    logits = raw[GLASS]
    eligible, below = glass_candidates(logits, frame.p[:, glass_index], glass, threshold)
    cues = spectra.cues(hw, eligible)
    return Replay(hw, glass, fired.any(axis=1), eligible, logits[eligible], below, cues)


def labelled_windows(replay, hazards):
    hw, w = replay.hw, replay.windows
    row = hw.row[w]
    touches = ((hw.start_s[w] < hw.offset[row]) &
               (hw.start_s[w] + hw.meta["window_seconds"] > hw.onset[row]))
    positive = (hazards[row] == GLASS) & touches
    # Treat windows away from the annotated glass in a positive clip as ambiguous.
    use = np.isfinite(replay.cues).all(axis=1) & (positive | (hazards[row] != GLASS))
    return replay.cues[use], positive[use]


def verifier_scores(replay, fit):
    values = np.full(len(replay.windows), -np.inf)
    valid = np.isfinite(replay.cues).all(axis=1)
    if valid.any():
        values[valid] = fit.decision_function(replay.cues[valid])
    return values


def ceiling(replay, values, arm):
    """Choose the lowest cutoff that adds zero glass alerts on calibration audio."""
    selected = values[replay.gate(arm) & np.isfinite(values)]
    return float(selected.max()) if len(selected) else None


def event_counts(replay, hazards, alerts):
    before = audit.strict_delay(replay.hw, replay.glass)
    after = audit.strict_delay(replay.hw, replay.glass | alerts)
    glass = hazards == GLASS
    timely = glass & (after <= 5)
    gained = timely & (before > 5)
    levels = np.array([row.ebr for row in replay.hw.rows], dtype=float)
    return dict(
        events=int(glass.sum()), hits_5s=int(timely.sum()), gained_5s=int(gained.sum()),
        accelerated_5s=int((timely & (before <= 5) & (after < before)).sum()),
        by_ebr={str(level): [int((timely & (levels == level)).sum()),
                             int((glass & (levels == level)).sum())] for level in np.unique(levels[glass])},
    )


def background_counts(replay, alerts):
    episode_starts = baseline.episode_starts
    bg = replay.any_alert | alerts
    starts = episode_starts(bg, replay.hw.row)
    ends = bg & ~np.r_[bg[1:] & (replay.hw.row[1:] == replay.hw.row[:-1]), False]
    # Track newly started episodes separately, even if net count masks mergers.
    hours = baseline.stream_hours(replay.hw)
    return dict(
        hours=hours, episodes=int(starts.sum()), episodes_per_hour=int(starts.sum()) / hours,
        standalone_new_episodes=sum(not replay.any_alert[a:b + 1].any()
                                    for a, b in zip(np.flatnonzero(starts), np.flatnonzero(ends))),
        glass_episodes=int(episode_starts(replay.glass | alerts, replay.hw.row).sum()),
        new_glass_windows=int(alerts.sum()),
    )


def run():
    locked_path = TEMPORAL_STUDY / "locked_policies.json"
    locked = json.loads(locked_path.read_text())
    det = baseline.Detector.load(baseline.bundle_path(old.STRIX_35.name))
    if baseline.sha256(det.bundle / "spec.json") != locked["detector"]:
        raise ValueError("Detector differs from the frozen three-rule baseline")
    system = baseline.System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    cache = baseline.data.FeatureCache(old.STRIX_35.features_key, det.layout, old.STRIX_35.window_features)
    ctx = baseline.BuildContext(system, cache, det.heads, det.heads)
    # Match the earlier development split. Other event classes provide hard negatives.
    scored = ctx.score(baseline.data.TRAIN_MIX)
    held = scored.select_rows(np.array([bool(r.hazard) and old.held(r.event_clip) for r in scored.hw.rows]))
    groups = ctx.events(held, set(det.keys))
    tune, check = (split[0] for split in audit.split_dev([groups]))
    spectra = Spectrograms()
    out = {"baseline_sha256": baseline.sha256(locked_path), "cues": CUES,
           "gate_below_primary_logit": BELOW_PRIMARY, "sites": {}}
    for profile in (baseline.HOME, baseline.HOSPITAL):
        name = profile.name
        entry = locked["sites"][name]
        draw = entry["draws"][entry["released_draw"]]
        cfg = draw["site"]
        site = baseline.Site.from_json(name, cfg | {"thresholds": {
            k: [np.inf if x is None else x for x in pair] for k, pair in cfg["thresholds"].items()}})
        weights = {int(n): {k: np.array(w, np.float32) for k, w in ws.items()}
                   for n, ws in entry["fit"]["history_coefficients"].items()}

        def prepare(scored):
            return replay(det, system, site, weights, draw, scored, spectra)

        training = prepare(tune.scored)
        x, y = labelled_windows(training, tune.hazard)
        fit = make_pipeline(StandardScaler(), LogisticRegression(C=1, class_weight="balanced"))
        fit.fit(x, y)
        scaler, head = fit.steps[0][1], fit.steps[1][1]
        cal = ctx.score(profile.calibration_part)
        if name == "hospital":
            cal = profile._draws(cal)[entry["released_draw"]]
        cal = prepare(cal)
        events = prepare(check.scored)
        bg = prepare(profile.without_hazards(ctx.score(profile.background_part)))
        result = {"fit_windows": {"glass": int(y.sum()), "negative": int((~y).sum())},
                  "fit": {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                          "weights": head.coef_[0].tolist(), "intercept": float(head.intercept_[0])},
                  "primary_probability": site.thresholds[GLASS][0], "arms": {}}
        spectral = [verifier_scores(item, fit) for item in (cal, events, bg)]
        controls = [item.logits for item in (cal, events, bg)]
        valid_tail = np.isfinite(events.cues).all(axis=1)
        result["candidate_upper_bound"] = {}
        for arm in ARMS:
            # Diagnostic only. Accept every in-band window with enough tail to compute its spectrum.
            all_candidates = events.with_alerts(valid_tail.astype(float), arm, 0)
            result["candidate_upper_bound"][arm] = event_counts(events, check.hazard, all_candidates)["gained_5s"]
            for mode, (cal_values, event_values, bg_values) in (("spectral", spectral), ("score_only", controls)):
                cutoff = ceiling(cal, cal_values, arm)
                cal_alerts = cal.with_alerts(cal_values, arm, cutoff)
                assert not cal_alerts.any()
                event_alerts = events.with_alerts(event_values, arm, cutoff)
                bg_alerts = bg.with_alerts(bg_values, arm, cutoff)
                result["arms"][f"{mode}_{arm}"] = dict(
                    cutoff=cutoff,
                    calibration_candidates=int(cal.gate(arm).sum()),
                    calibration_hours=baseline.stream_hours(cal.hw),
                    review_background_candidates=int(bg.gate(arm).sum()),
                    development_events=event_counts(events, check.hazard, event_alerts),
                    review_background=background_counts(bg, bg_alerts),
                )
        result["baseline"] = dict(development_events=event_counts(events, check.hazard, np.zeros_like(events.glass)),
                                  review_background=background_counts(bg, np.zeros_like(bg.glass)))
        out["sites"][name] = result
        print(name, {k: (v["development_events"]["hits_5s"], v["review_background"]["episodes"])
                     for k, v in result["arms"].items()}, flush=True)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    args.output.write_text(json.dumps(run(), indent=2, allow_nan=False) + "\n")
