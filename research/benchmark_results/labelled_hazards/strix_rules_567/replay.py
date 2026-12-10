"""Causal peak, rising-score and intermittent-evidence add-ons for the locked Strix policy."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np
import torch

GLASS_STUDY = Path(__file__).resolve().parents[1] / "strix_glass_spectral_rule"
sys.path.insert(0, str(GLASS_STUDY))
from evaluate_frozen import frozen_scores, study
from rsed.detector import episode_starts
from rsed.reallife.evaluate import detection_delays
from rsed.recordings import RecordingStore

base = study.baseline
old = study.old
audit = study.audit
ARMS = ("baseline", "4", "5", "6", "7", "567", "4567", "rise_only")


def temporal_scores(z, row, active):
    """One-step rise and a pair of peaks separated by 1–3 quieter windows."""
    rise = np.full_like(z, -np.inf)
    paired = np.full_like(z, -np.inf)
    delta = z[1:] - z[:-1]
    valid = (row[1:] == row[:-1])[:, None] & ~active[:-1] & ~active[1:] & (delta >= 1)
    rise[1:] = np.where(valid, z[1:] + 0.5 * np.minimum(delta, 4), -np.inf)
    segment = np.cumsum(active, axis=0)
    for lag in (2, 3, 4):
        if len(z) <= lag:
            continue
        weaker = np.minimum(z[lag:], z[:-lag])
        valley = np.minimum.reduce([z[i:len(z) - lag + i] for i in range(1, lag)])
        valid = ((row[lag:] == row[:-lag])[:, None] & (segment[lag:] == segment[:-lag])
                 & ~active[:-lag] & (weaker - valley >= 1))
        paired[lag:] = np.maximum(paired[lag:], np.where(valid, weaker - 0.3 * (lag - 2), -np.inf))
    return rise, paired


class Profile:
    def __init__(self, det, name, temporal, spectral):
        self.det = det
        self.site = det.site(name)
        self.index = det.keys.index(study.GLASS)
        self.glass = spectral["sites"][name]
        entry = temporal["sites"][name]
        self.draw = entry["draws"][entry["released_draw"]]
        assert self.draw["site"] == self.site.to_json()
        self.weights = {int(n): {k: np.array(w, np.float32) for k, w in ws.items()}
                        for n, ws in entry["fit"]["history_coefficients"].items()}

    def scores(self, raw, row, get_cues):
        frame, _ = audit.frames(self.det, self.site, raw, row, self.weights, self.draw["limits"])
        p, f = audit.streams(self.det, frame, self.draw["arms"]["history"]["policy"])
        active = p | f
        z = np.column_stack([raw[k] for k in self.det.keys])
        rise, paired = temporal_scores(z, row, active)
        idx = self.index
        windows, below = study.glass_candidates(z[:, idx], frame.p[:, idx], active[:, idx],
                                                self.glass["primary_probability"])
        spectral = frozen_scores(get_cues(windows), self.glass["fit"])
        four, five = np.zeros_like(active), np.zeros_like(active)
        for target, gate, arm in ((four, below, "spectral_below"), (five, ~below, "spectral_all")):
            cutoff = self.glass["arms"][arm]["cutoff"]
            if cutoff is not None:
                target[windows, idx] = gate & (spectral > cutoff)
        six = rise.copy()
        six[:, idx] = -np.inf
        six[windows, idx] = rise[windows, idx] + spectral
        return active, frame.p, four, five, {"6": six, "7": paired, "rise_only": rise}

    def apply(self, scored, limits):
        active, probs, four, five, scores = scored
        added = {name: val > np.array([np.inf if t is None else t for t in limits[name]])
                 for name, val in scores.items()}
        masks = {"baseline": np.zeros_like(active), "4": four, "5": five, **added}
        masks["567"] = five | added["6"] | added["7"]
        masks["4567"] = masks["567"] | four
        for arm in ARMS:
            extra = masks[arm].copy()
            for rule in self.det.spec.relabelling:
                rule.apply(extra, probs, self.det.keys)
            yield arm, active | extra


def max_or_none(col):
    finite = col[np.isfinite(col)]
    return float(finite.max()) if finite.size else None


def dataset_scores(profile, ctx, spectra, g):
    return profile.scores(old.logits(ctx.system, g, profile.site), g.row,
                          lambda windows: spectra.cues(g.hw, windows))


def episodes(active, row):
    return int(episode_starts(active.any(axis=1), row).sum())


def background(profile, ctx, spectra, limits, g):
    hours = base.stream_hours(g.hw)
    scored = dataset_scores(profile, ctx, spectra, g)
    return {arm: dict(hours=hours, episodes=episodes(active, g.row),
                      added_windows=int((active & ~scored[0]).any(axis=1).sum()))
            for arm, active in profile.apply(scored, limits)}


def mixtures(profile, ctx, spectra, limits, groups):
    records = defaultdict(list)
    for group in groups:
        g = group.scored
        scores = dataset_scores(profile, ctx, spectra, g)
        for arm, active in profile.apply(scores, limits):
            for i, key in enumerate(profile.det.keys):
                keep = group.hazard == key
                if keep.any():
                    t = audit.strict_delay(g.hw, active[:, i])[keep]
                    records[arm].extend(zip([key] * len(t), group.level[keep], t))
    def count(rows, before):
        t = np.array([r[2] for r in rows])
        b = np.array([r[2] for r in before])
        return dict(events=len(t), hits=int((t <= 5).sum()), gained=int(((t <= 5) & (b > 5)).sum()),
                    earlier=int(((t < b) & (b <= 5)).sum()))
    out = {}
    for arm, rows in records.items():
        before = records["baseline"]
        def subset(pred):
            return count([r for r in rows if pred(r)], [r for r in before if pred(r)])
        out[arm] = dict(all=count(rows, before), classes={k: subset(lambda r: r[0] == k) for k in profile.det.keys},
                        ebr={str(s): subset(lambda r: r[1] == s) for s in sorted({r[1] for r in rows})})
    return out


def recordings(profile, spectra, limits, recs):
    records = defaultdict(list)
    counts = defaultdict(int)
    store = RecordingStore.named()
    for slug, feats, starts, events in recs:
        ctx = base.ScoringContext(feats, profile.det.heads)
        raw = {h.key: h.source.logits(ctx, profile.site.params.get(h.key, {})) for h in profile.det.spec.hazards}
        samples = np.rint(np.array(starts) * study.SR).astype(int)
        pcm = np.load(store.path(slug) / "pcm.npy", mmap_mode="r")
        scores = profile.scores(raw, feats.row, lambda w: spectra.from_waveform(pcm, samples[w]))
        for arm, active in profile.apply(scores, limits):
            counts[arm] += episodes(active, feats.row)
            doc = dict(hazards=profile.det.keys, window_seconds=2, decisions={"site": {"fired": active}},
                       window_starts=starts, scores_by_set={"site": scores[1]})
            for e in events:
                d = detection_delays(doc, "site", e["hazard"], e["start"], e["end"])
                records[arm].append(dict(slug=slug, hazard=e["hazard"], start=e["start"], **d))
    out = {}
    for arm, rows in records.items():
        ref = records["baseline"]
        metrics = old.measures(profile.det.keys, rows, ref)
        changes = [dict(slug=r["slug"], hazard=r["hazard"], start=r["start"], before=b["aware"], after=r["aware"])
                   for r, b in zip(rows, ref) if r["aware"] != b["aware"]]
        out[arm] = dict(metrics=metrics, episodes=counts[arm], changes=changes)
    return out


def group(ctx, part, keys):
    g = ctx.score(part)
    if "bandwidth" not in g.hw.meta:
        g.hw.meta["bandwidth"] = "8k" if part in base.data.EIGHT_K_PARTS else "full"
    return ctx.events(g, keys)


def run(phase, directory):
    temporal = study.TEMPORAL_STUDY / "locked_policies.json"
    spectral = GLASS_STUDY / "results.json"
    hashes = {p.name: base.sha256(p) for p in (temporal, spectral)}
    policies = json.loads(temporal.read_text())
    fit = json.loads(spectral.read_text())
    det = base.Detector.load(base.bundle_path(old.STRIX_35.name))
    assert fit["baseline_sha256"] == hashes[temporal.name] and base.sha256(det.bundle / "spec.json") == policies["detector"]
    system = base.System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    cache = base.data.FeatureCache(old.STRIX_35.features_key, det.layout, old.STRIX_35.window_features)
    ctx = base.BuildContext(system, cache, det.heads, det.heads)
    spectra = study.Spectrograms()
    lock = directory / "cutoffs.json"
    output = dict(hashes=hashes, keys=det.keys, sites={})
    if phase == "evaluate":
        config = json.loads(lock.read_text())
        assert config["hashes"] == hashes and config["keys"] == det.keys
        output["cutoffs_sha256"] = base.sha256(lock)
        recs = list(old.real_recordings(det))
        assert len(recs) == 98 and sum(len(r[3]) for r in recs) == 353
        _, dev = old.training_data(ctx)
        _, check = audit.split_dev(dev)
        for g in check:
            g.scored.hw.meta.setdefault("bandwidth", "full")
    for protocol in (base.HOME, base.HOSPITAL):
        name = protocol.name
        profile = Profile(det, name, policies, fit)
        if phase == "calibrate":
            cal = ctx.score(protocol.calibration_part)
            if name == "hospital":
                cal = protocol._draws(cal)[protocol.device_index]
            scores = dataset_scores(profile, ctx, spectra, cal)
            limits = {k: [max_or_none(col) for col in v.T] for k, v in scores[-1].items()}
            assert all(np.array_equal(active, scores[0]) for _, active in profile.apply(scores, limits))
            output["sites"][name] = dict(limits=limits, hours=base.stream_hours(cal.hw))
        else:
            limits = config["sites"][name]["limits"]
            groups = ([group(ctx, protocol.mixture_part, set(det.keys)), group(ctx, "sins_test", {"adult_cry"})]
                      if name == "home" else [group(ctx, old.COCHL_TEST_MIX, set(det.keys))])
            result = dict(development=mixtures(profile, ctx, spectra, limits, check),
                          test_mix=mixtures(profile, ctx, spectra, limits, groups),
                          real=recordings(profile, spectra, limits, recs))
            bg = protocol.without_hazards(ctx.score(protocol.background_part))
            result["background"] = background(profile, ctx, spectra, limits, bg)
            if name == "hospital":
                result["test_background"] = background(profile, ctx, spectra, limits, ctx.score(old.COCHL_TEST_STREAM))
            output["sites"][name] = result
        print(phase, name, flush=True)
    directory.mkdir(exist_ok=True, parents=True)
    path = lock if phase == "calibrate" else directory / "evaluation.json"
    path.write_text(json.dumps(output, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("calibrate", "evaluate"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    run(args.phase, args.directory)
