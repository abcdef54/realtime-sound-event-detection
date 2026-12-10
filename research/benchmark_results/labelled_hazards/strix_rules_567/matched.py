"""Compare the frozen 5–7 arm to the original three rules at its observed episode budget."""
from dataclasses import dataclass
from pathlib import Path
import json

import numpy as np

import replay as exp

base, old, audit = exp.base, exp.old, exp.audit
ROOT = Path(__file__).resolve().parent
# Three ways to spend extra sensitivity. Include the original operating point.
FAMILIES = ("all", "primary", "fallback", "early")
STEPS = np.linspace(0, 2, 201)


@dataclass
class Stream:
    row: np.ndarray
    p: np.ndarray
    early: dict


def prepare(profile, raw, row):
    p = np.column_stack([audit.sigmoid(raw[k]) for k in profile.det.keys])
    early = {}
    for i, k in enumerate(profile.det.keys):
        mode = profile.draw["arms"]["history"]["policy"][k]
        if mode == "off":
            continue
        mode, margin = mode.split("+")
        z = raw[k]
        if mode == "current":
            val = z
        elif mode == "rise8":
            val = z + 0.5 * old.features(z, row, 8)[:, 1]
        elif mode in ("learned2", "learned8"):
            horizon = int(mode[-1])
            val = z + old.features(z, row, horizon)[:, 1:] @ profile.weights[horizon][k]
        else:
            raise ValueError(mode)
        early[i] = (val, profile.draw["limits"][mode][k] + float(margin))
    return Stream(row, p, early)


def decisions(profile, s, family, offset):
    main = np.empty_like(s.p, dtype=bool)
    fallback = np.empty_like(main)
    for i, k in enumerate(profile.det.keys):
        t, u = profile.site.thresholds[k]
        rule = profile.det.spec.rule(k)
        if offset and family in ("all", "primary"):
            t = audit.sigmoid(np.log(t / (1 - t)) - offset)
        if family in ("all", "fallback"):
            u -= rule.fallback.windows * offset
        main[:, i] = rule.primary(s.p[:, i] >= t, s.row)
        fallback[:, i] = rule.fallback.score(s.p[:, i], s.row, main[:, i]) >= u
        if i in s.early:
            val, limit = s.early[i]
            if family in ("all", "early"):
                limit -= offset
            main[:, i] |= (~fallback[:, i]) & (val > limit)
    for rule in profile.det.spec.relabelling:
        rule.apply(main, s.p, profile.det.keys)
        rule.apply(fallback, s.p, profile.det.keys)
    return main | fallback


def dataset(profile, ctx, g):
    return prepare(profile, old.logits(ctx.system, g, profile.site), g.row)


def mix_counts(profile, groups, family, offset):
    hit = np.zeros(len(profile.det.keys), int)
    total = np.zeros_like(hit)
    for g, stream in groups:
        active = decisions(profile, stream, family, offset)
        for i, k in enumerate(profile.det.keys):
            mask = g.hazard == k
            total[i] += mask.sum()
            hit[i] += (audit.strict_delay(g.scored.hw, active[:, i])[mask] <= 5).sum()
    return int(hit.sum()), float(np.mean(hit[total > 0] / total[total > 0])), dict(zip(profile.det.keys, hit.tolist()))


def real_hits(profile, recordings, family, offset):
    times = {k: [] for k in profile.det.keys}
    for starts, events, stream in recordings:
        active = decisions(profile, stream, family, offset)
        doc = dict(hazards=profile.det.keys, window_seconds=2, decisions={"site": {"fired": active}},
                   window_starts=starts, scores_by_set={"site": stream.p})
        for e in events:
            times[e["hazard"]].append(audit.detection_delays(doc, "site", e["hazard"], e["start"], e["end"])["aware"])
    hits = {k: int((np.array(v, dtype=float) <= 5).sum()) for k, v in times.items()}
    return sum(hits.values()), hits


def run():
    temporal = json.loads((exp.study.TEMPORAL_STUDY / "locked_policies.json").read_text())
    spectral = json.loads((exp.GLASS_STUDY / "results.json").read_text())
    comparison = json.loads((ROOT / "evaluation.json").read_text())
    det = base.Detector.load(base.bundle_path(old.STRIX_35.name))
    system = base.System(det.spec.hazards, det.spec.fallback, det.spec.budget_per_hour, det.spec.relabelling)
    cache = base.data.FeatureCache(old.STRIX_35.features_key, det.layout, old.STRIX_35.window_features)
    ctx = base.BuildContext(system, cache, det.heads, det.heads)
    _, dev = old.training_data(ctx)
    tune, _ = audit.split_dev(dev)
    recordings = list(old.real_recordings(det))
    out = {}
    for protocol in (base.HOME, base.HOSPITAL):
        name = protocol.name
        ref = comparison["sites"][name]
        profile = exp.Profile(det, name, temporal, spectral)
        def packs(groups):
            return [(g, dataset(profile, ctx, g.scored)) for g in groups]
        selection = packs(tune)
        tests = packs([exp.group(ctx, protocol.mixture_part, set(det.keys)), exp.group(ctx, "sins_test", {"adult_cry"})]
                      if name == "home" else [exp.group(ctx, old.COCHL_TEST_MIX, set(det.keys))])
        real = []
        for _, feats, starts, events in recordings:
            sc = base.ScoringContext(feats, det.heads)
            raw = {h.key: h.source.logits(sc, profile.site.params.get(h.key, {})) for h in det.spec.hazards}
            real.append((starts, events, prepare(profile, raw, feats.row)))
        bg = {"background": protocol.without_hazards(ctx.score(protocol.background_part))}
        if name == "hospital":
            bg["test_background"] = ctx.score(old.COCHL_TEST_STREAM)
        streams = {k: dataset(profile, ctx, v) for k, v in bg.items()}
        assert mix_counts(profile, tests, "all", 0)[0] == ref["test_mix"]["baseline"]["all"]["hits"]
        assert real_hits(profile, real, "all", 0)[0] == ref["real"]["baseline"]["metrics"]["all"]["hits_5s"]
        curve = []
        for family in FAMILIES:
            for offset in STEPS:
                counts = {k: exp.episodes(decisions(profile, s, family, offset), s.row) for k,s in streams.items()}
                if offset == 0:
                    assert all(v == ref[k]["baseline"]["episodes"] for k,v in counts.items())
                curve.append(dict(family=family, offset=float(offset), **counts))
        out[name] = {}
        # Select using background counts and development recall only. Test-event labels never rank offsets.
        cached = {}
        for split in streams:
            def per_class(active):
                return {k: int(exp.episode_starts(active[:, i], streams[split].row).sum())
                        for i, k in enumerate(det.keys)}
            scores = exp.dataset_scores(profile, ctx, exp.study.Spectrograms(), bg[split])
            frozen = json.loads((ROOT / "cutoffs.json").read_text())["sites"][name]["limits"]
            class_bg = {a: per_class(active) for a, active in profile.apply(scores, frozen)}
            out[name][split] = {}
            for arm in ("5", "6", "7", "567"):
                target = ref[split][arm]["episodes"]
                closest = max(x[split] for x in curve if x[split] <= target)
                eligible = [x for x in curve if x[split] == closest]
                for x in eligible:
                    key = x["family"], x["offset"]
                    if key not in cached:
                        cached[key] = mix_counts(profile, selection, *key)
                def rank(x):
                    hits, macro, _ = cached[x["family"], x["offset"]]
                    return macro, hits, -x["offset"]
                best = max(eligible, key=rank)
                key = best["family"], best["offset"]
                real_total, real_classes = real_hits(profile, real, *key)
                mix_total, _, mix_classes = mix_counts(profile, tests, *key)
                bg_classes = dict(class_bg, matched=per_class(decisions(profile, streams[split], *key)))
                result = dict(target=target, candidates=len(eligible), chosen=best,
                              development_hits=cached[key][0], mix_hits=mix_total, mix_classes=mix_classes,
                              real_hits=real_total, real_classes=real_classes, background_classes=bg_classes)
                out[name][split][arm] = result
                print(name, split, arm, closest, real_total, mix_total, flush=True)
    (ROOT / "matched.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    run()
