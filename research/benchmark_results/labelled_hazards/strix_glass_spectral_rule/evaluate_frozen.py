"""Evaluate the frozen spectral rule on recorded events and CochlScene Test."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np
import torch

from rsed.recordings import RecordingStore
from rsed.reallife.evaluate import LAG_S, detection_delays

import develop as study

KEY = study.GLASS
DIRECTORY = Path(__file__).resolve().parent


def frozen_scores(cues, fit):
    values = np.full(len(cues), -np.inf)
    valid = np.isfinite(cues).all(axis=1)
    # The development scaler and logistic head both score float32 inputs in float32.
    scaled = cues[valid]
    scaled -= np.asarray(fit["mean"], dtype=scaled.dtype)
    scaled /= np.asarray(fit["scale"], dtype=scaled.dtype)
    weights = np.asarray(fit["weights"], dtype=scaled.dtype)
    values[valid] = scaled @ weights + scaled.dtype.type(fit["intercept"])
    return values


def firing_entries(config, cues, logits, below):
    scores = frozen_scores(cues, config["fit"])
    yield "baseline", np.zeros(len(logits), bool)
    for name, arm in config["arms"].items():
        values = scores if name.startswith("spectral_") else logits
        accepted = values > arm["cutoff"] if arm["cutoff"] is not None else np.zeros(len(logits), bool)
        if name.endswith("_below"):
            accepted &= below
        yield name, accepted


def glass_episodes(slug, fired, baseline, starts, events):
    """Counts and locations of new glass episodes relative to the three-rule replay."""
    annotated = [e for e in events if e["hazard"] == KEY]
    onsets = np.flatnonzero(fired & ~np.r_[False, fired[:-1]])
    ends = np.flatnonzero(fired & ~np.r_[fired[1:], False])
    added = []
    for lo, hi in zip(onsets, ends):
        if not baseline[lo:hi + 1].any():
            matched = any(starts[lo] < e["end"] + LAG_S and starts[hi] + 2 > e["start"] for e in annotated)
            added.append(dict(recording=slug, first_alert_s=float(starts[lo] + 2),
                              last_alert_s=float(starts[hi] + 2), matches_glass_label=matched))
    return len(onsets), added


def delays_summary(t):
    t = np.array(t, dtype=float)
    t = t[t <= 5]
    return dict(median_s=float(np.median(t)), mean_s=float(np.mean(t)),
                min_s=float(t.min()), max_s=float(t.max())) if len(t) else None


def real_replay(det, site, weights, draw, config, recordings, spectra, reference):
    index = det.keys.index(KEY)
    threshold = site.thresholds[KEY][0]
    store = RecordingStore.named()
    records, new_episodes, counts = defaultdict(list), defaultdict(list), defaultdict(int)
    for slug, f, starts, events in recordings:
        starts = np.array(starts)
        score_ctx = study.baseline.ScoringContext(f, det.heads)
        raw = {h.key: h.source.logits(score_ctx, site.params.get(h.key, {})) for h in det.spec.hazards}
        frame, _ = study.audit.frames(det, site, raw, f.row, weights, draw["limits"])
        p, evidence = study.audit.streams(det, frame, draw["arms"]["history"]["policy"])
        fired = p | evidence
        windows, below = study.glass_candidates(raw[KEY], frame.p[:, index], fired[:, index], threshold)
        pcm = np.load(store.path(slug) / "pcm.npy", mmap_mode="r")
        cues = spectra.from_waveform(pcm, np.rint(starts[windows] * study.SR).astype(int))
        for arm, accepted in firing_entries(config, cues, raw[KEY][windows], below):
            active = fired.copy()
            active[windows[accepted], index] = True
            count, added = glass_episodes(slug, active[:, index], fired[:, index], starts, events)
            counts[arm] += count
            new_episodes[arm].extend(added)
            doc = dict(hazards=det.keys, window_seconds=2, decisions={"site": {"fired": active}},
                       window_starts=starts, scores_by_set={"site": frame.p})
            for event in events:
                hazard = event["hazard"]
                dt = detection_delays(doc, "site", hazard, event["start"], event["end"])
                records[arm].append(dict(recording=slug, hazard=hazard, onset_s=event["start"], **dt))
    base = records["baseline"]
    out = {}
    for arm, events in records.items():
        report = study.old.measures(det.keys, events, base)
        glass = [e["aware"] for e in events if e["hazard"] == KEY]
        report["glass_delay_5s"] = delays_summary(glass)
        report["glass_episodes"] = counts[arm]
        report["new_glass_episodes"] = new_episodes[arm]
        report["changed_glass_events"] = [
            dict(recording=b["recording"], onset_s=b["onset_s"], before_s=a["aware"], after_s=b["aware"])
            for a, b in zip(base, events) if b["hazard"] == KEY and a["aware"] != b["aware"]
        ]
        out[arm] = report
    for key in (*det.keys, "all"):
        assert all(out["baseline"][key][metric] == reference[key][metric]
                   for metric in ("events", "hits_5s", "hits_10s", "hits_any_time"))
    return out


def cochl_test(ctx, det, site, weights, draw, config, spectra, reference):
    events = ctx.events(ctx.score(study.old.COCHL_TEST_MIX), set(det.keys))
    mix = study.replay(det, ctx.system, site, weights, draw, events.scored, spectra)
    bg = study.replay(det, ctx.system, site, weights, draw, ctx.score(study.old.COCHL_TEST_STREAM), spectra)

    def choices(r):
        for arm, accepted in firing_entries(config, r.cues, r.logits, r.below):
            alerts = np.zeros_like(r.glass)
            alerts[r.windows[accepted]] = True
            yield arm, alerts

    background = {k: study.background_counts(bg, a) for k, a in choices(bg)}
    results = {}
    for arm, alerts in choices(mix):
        glass = study.event_counts(mix, events.hazard, alerts)
        # Only glass decisions can change. Reuse the reference exact-class counts for the other seven classes.
        hits = reference["mixtures"]["all"]["strict"] + glass["gained_5s"]
        results[arm] = dict(glass=glass, all_classes_5s=hits, background=background[arm])
    assert len(events.hazard[events.hazard != ""]) == reference["mixtures"]["all"]["events"]
    assert results["baseline"]["glass"]["hits_5s"] == reference["mixtures"]["classes"][KEY]["strict"]
    assert results["baseline"]["background"]["episodes"] == reference["unreviewed_background"]["episodes"]
    return dict(all_classes_events=reference["mixtures"]["all"]["events"], arms=results)


def run():
    config_file = DIRECTORY / "results.json"
    config = json.loads(config_file.read_text())
    locked_file = study.TEMPORAL_STUDY / "locked_policies.json"
    locked = json.loads(locked_file.read_text())
    previous = json.loads((study.TEMPORAL_STUDY / "final_evaluation.json").read_text())
    sha = study.baseline.sha256
    assert config["baseline_sha256"] == sha(locked_file) == previous["locked_sha256"]
    assert tuple(config["cues"]) == study.CUES and config["gate_below_primary_logit"] == study.BELOW_PRIMARY
    det = study.baseline.Detector.load(study.baseline.bundle_path(study.old.STRIX_35.name))
    assert sha(det.bundle / "spec.json") == locked["detector"]
    recordings = list(study.old.real_recordings(det))
    assert len(recordings) == previous["recordings"] and sum(len(r[3]) for r in recordings) == previous["events"]
    system = study.baseline.System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    cache = study.baseline.data.FeatureCache(study.old.STRIX_35.features_key, det.layout,
                                            study.old.STRIX_35.window_features)
    ctx = study.baseline.BuildContext(system, cache, det.heads, det.heads)
    spectra = study.Spectrograms()
    result = dict(rule_sha256=sha(config_file), baseline_sha256=sha(locked_file),
                  recordings=len(recordings), events=previous["events"], real={})
    for name, site_result in config["sites"].items():
        site_lock = locked["sites"][name]
        index = site_lock["released_draw"]
        draw = site_lock["draws"][index]
        reference = previous["sites"][name][index]["arms"]["history"]
        site = det.site(name)
        assert site.to_json() == draw["site"] and site.thresholds[KEY][0] == site_result["primary_probability"]
        weights = {int(n): {k: np.array(w, np.float32) for k, w in ws.items()}
                   for n, ws in site_lock["fit"]["history_coefficients"].items()}
        result["real"][name] = real_replay(det, site, weights, draw, site_result, recordings, spectra, reference["real"])
        print(f"{name} recorded replay complete", flush=True)
        if name == "hospital":
            result["cochlscene_test"] = cochl_test(ctx, det, site, weights, draw, site_result, spectra, reference)
            print("CochlScene Test replay complete", flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    args.output.write_text(json.dumps(run(), indent=2, allow_nan=False) + "\n")
