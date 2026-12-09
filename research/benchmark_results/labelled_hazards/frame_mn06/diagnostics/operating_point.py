"""Separate score ranking, rare background scores and the explosion readout."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiment import (BUBO_35, CANDIDATE, ROOT, STRIX_35, labelled_store,
                        prepare_reference, real_scores, recording_scores)
from rsed.build import data, freeze
from rsed.build.evaluate import collect
from rsed.build.recipe import TYTO_35
from rsed.build.splits import held_row
from rsed.build.system import Scored
from rsed.detector import DetectorSpec, bundle_path, episode_starts
from rsed.detector.sources import ScoringContext
from rsed.memguard import start_memory_guard
from rsed.recordings import write_json

OUT = Path("results/frame_mn06_diagnostics")
LABELS = ROOT / "research/real_life_labels"
# Prior Bubo diagnostic, commit 65559b7. Use the same set for all models.
FOUR = frozenset(("Elevator_user0717_14893893_000", "CrowdedIndoor_user0103_14872273_003",
                  "Elevator_user0576_15363143_002", "Elevator_user0669_15311941_002"))


def combine(system, site, scored, key):
    h = next(h for h in system.hazards if h.key == key)
    return h.source.combine(scored.raw[key], site.params.get(key, {}))


def row_peaks(scores, row, n, use=slice(None)):
    peaks = np.full(n, -np.inf)
    np.maximum.at(peaks, row[use], scores[use])
    return peaks


def ranking(system, run, val_held, groups, recordings, labels):
    """Event peak ROC-AUC and sensitivity at the top 1% of benign clip peaks."""
    from sklearn.metrics import roc_auc_score

    final, held = run.device, run.held_cals[run.protocol.device_index]
    out = {}
    for h in system.keys:
        cases = {}
        for split, site, neg in (("mixtures", held, val_held), ("recordings", final, run.data.val)):
            negative = row_peaks(combine(system, site, neg, h), neg.row, len(neg.hw.rows))
            positives = []
            if split == "mixtures":
                for g in groups:
                    q = g.scored
                    hw = q.hw
                    on, off = hw.onset[q.row], hw.offset[q.row]
                    starts = hw.start_s
                    use = (starts < off + 2) & (starts + 2 > on) & (starts + 2 - on <= 5)
                    peaks = row_peaks(combine(system, site, q, h), q.row, len(hw.rows), use)
                    positives.extend(peaks[g.hazard == h])
            else:
                for (starts, q), events in zip(recordings, labels, strict=True):
                    peak = combine(system, site, q, h)
                    for key, start, end in events:
                        if key == h:
                            use = (starts < end + 2) & (starts + 2 > start) & (starts + 2 - start <= 5)
                            positives.append(peak[use].max(initial=-np.inf))
            positive = np.nan_to_num(np.asarray(positives, np.float64), neginf=-1e9)
            assert len(positive) and np.isfinite(negative).all()
            scores = np.r_[positive, negative]
            threshold = np.sort(negative)[-(len(negative)//100 + 1)]
            cases[split] = dict(events=len(positive), auc=float(roc_auc_score(np.arange(len(scores)) < len(positive), scores)),
                                above_99pct_background=float(np.mean(positive > threshold)),
                                background_exceedances=int((negative > threshold).sum()))
        out[h] = cases
    return out


def sensitivity(system, run, recordings, labels, baseline):
    cal = run.data.cal[run.protocol.device_index]
    keep = np.array([r.bg_key.split("/")[-1] not in FOUR for r in cal.hw.rows])
    pruned = system.calibrate(cal.select_rows(keep))
    keys = np.asarray([key for es in labels for key, _, _ in es])
    out = dict(removed=int((~keep).sum()))
    for name, thresholds in (("original", baseline), ("without_four", pruned)):
        hits, _ = real_scores(system, thresholds, recordings, labels)
        out[name] = {k: int(hits[(keys == k) | (k == "all"), 0].sum()) for k in ("all", *system.keys)}
        out[name]["val_false_alarms"] = system.false_alarms(run.data.val, thresholds)
        out[name]["thresholds"] = {k: [float(t) if np.isfinite(t) else None for t in thresholds.thresholds[k]]
                                   for k in ("scream", "adult_cry")}
    return out


def probe_head_or(system, prepared, store, slugs, labels):
    """Replace the two native AudioSet groups with the existing trained main head's two logits."""
    run = prepared.runs[1]
    idx = run.protocol.device_index
    hh = prepared.heads

    def raw_logits(features, heads):
        ctx = ScoringContext(features, heads)
        cols = [heads["main"].keys.index(k) for k in ("explosion", "fireworks")]
        return ctx.head_logits("main")[:, cols]

    def reroute(part, scored, heads):
        alt = raw_logits(part.features, heads)
        np.testing.assert_array_equal(part.hw.row, scored.row)
        return Scored(scored.hw, {**scored.raw, "explosion": alt})

    # The clinic calibration draw keeps only fully extracted hospital scenes and reviewed rows.
    train = prepared.cache.part(data.TRAIN_STREAM)
    wanted = {r.bg_key for r in run.data.cal[idx].hw.rows}
    keep = np.array([r.bg_key in wanted for r in train.hw.rows])
    cal = train.select_rows(keep)
    del train
    assert [r.bg_key for r in cal.hw.rows] == [r.bg_key for r in run.data.cal[idx].hw.rows]
    final_alt = system.calibrate(reroute(cal, run.data.cal[idx], hh["final"]))
    held_alt = system.calibrate(reroute(cal, run.data.cal_held[idx], hh["held"]))
    del cal

    val = prepared.cache.part(data.VAL_STREAM)
    wanted = {r.bg_key for r in run.data.val.hw.rows}
    val = val.select_rows(np.array([r.bg_key in wanted for r in val.hw.rows]))
    assert [r.bg_key for r in val.hw.rows] == [r.bg_key for r in run.data.val.hw.rows]
    val_alt = reroute(val, run.data.val, hh["final"])
    ds = prepared.held_events[0]
    mixture = prepared.cache.part(data.TRAIN_MIX)
    mixture = mixture.select_rows(np.array([bool(r.hazard) and held_row(r) for r in mixture.hw.rows]))
    np.testing.assert_array_equal(mixture.hw.start_s, ds.scored.hw.start_s)
    ds_alt = replace(ds, scored=reroute(mixture, ds.scored, hh["held"]))
    real = recording_scores(store, slugs, CANDIDATE, prepared)
    alt = []
    for slug, (starts, q) in zip(slugs, real, strict=True):
        with np.load(CANDIDATE.window_features.parent / "real" / f"{slug}.npz") as z:
            f = prepared.cache.layout.dequantise(z["main"], z["extra"])
        alt.append((starts, Scored(q.hw, {**q.raw, "explosion": raw_logits(f, hh["final"])})))
    i = system.keys.index("explosion")
    live = np.asarray([e[0] == "explosion" for events in labels for e in events])
    out = {}
    for name, final, held, v, d, recordings in (
        ("native_logits", run.cals[idx], run.held_cals[idx], run.data.val, ds, real),
        ("linear_head_logits", final_alt, held_alt, val_alt, ds_alt, alt),
    ):
        rows = [r for r in collect(system, [d], held, relabel=True) if r["hazard"] == "explosion"]
        hits, _ = real_scores(system, final, recordings, labels)
        fa = episode_starts(system.fired(v, final, relabel=False)[:, i], v.row).sum()
        out[name] = dict(mixture_events=len(rows), mixture_hits=int(sum(np.isfinite(r["aware"]) for r in rows)),
                         real_events=int(live.sum()), real_hits=int(hits[live, 0].sum()),
                         val_explosion_false_alarms=int(fa))
    return out


def main():
    start_memory_guard(4200)
    store = labelled_store(LABELS)
    slugs = [s for s in store.slugs() if store.labels_of(s) is not None]
    labels = [[("explosion" if e["hazard"] == "fireworks" else e["hazard"], e["start"], e["end"])
               for e in store.labels_of(s)["events"] if e["hazard"] != "other"] for s in slugs]
    results = {}
    for recipe in (TYTO_35, STRIX_35, BUBO_35, CANDIDATE):
        print("Preparing", recipe.name, flush=True)
        prepared = freeze.prepare(recipe) if recipe == CANDIDATE else prepare_reference(recipe)
        system, _ = freeze.calibrate(recipe, prepared)
        hosp = prepared.runs[1]
        recs = recording_scores(store, slugs, recipe, prepared)
        val_held = hosp.protocol.without_hazards(prepared.ctx.score(data.VAL_STREAM, "held"))
        result = dict(ranking=ranking(system, hosp, val_held, prepared.held_events, recs, labels))
        if recipe == CANDIDATE:
            site = hosp.device
        else:
            spec = DetectorSpec.load(bundle_path(recipe.name))
            system = replace(system, relabelling=spec.relabelling)
            site = spec.sites["hospital"]
        result["calibration_clips"] = sensitivity(system, hosp, recs, labels, site)
        if recipe == CANDIDATE:
            result["explosion_readout"] = {}
            for n in (1, 2):
                system, _ = freeze.calibrate(replace(recipe, budget_per_hour=(n+.5)/24), prepared)
                result["explosion_readout"][str(n)] = probe_head_or(system, prepared, store, slugs, labels)
        print(recipe.name, result["calibration_clips"], result.get("explosion_readout"), flush=True)
        results[recipe.name] = result
        del prepared, recs
    write_json(OUT / "operating_point.json", results)


if __name__ == "__main__":
    main()
