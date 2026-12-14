"""Exploratory Hospital early alerts on frozen Strix 3.8 weights. Never edit the release."""
import csv
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from rsed.build import data
from rsed.build.splits import HOSPITAL_DRAW, HOSPITAL_SCENES
from rsed.detector import Detector, bundle_path
from rsed.detector.decision import EarlyAlert
from rsed.detector.features import Features
from rsed.detector.spec import sha256
from rsed.reallife.evaluate import LAG_S
from rsed.reallife.run import features
from rsed.recordings import RecordingStore
from rsed.runtime import cdetector
from package import HERE, NAME, STUDY

sys.path.insert(0, str(STUDY))
from components import mix_stats, mixtures
from evaluate import background, paired
from fit import OUT, view
from quiet_transfer import ADDITIONS, real_inputs
from separate import counts, real_metrics

SITE = "hospital"


def variants(p):
    yield "release", p
    # A global shift also changes primary, fallback and relabelling scores.
    params = dict(p.params)
    params["scream"] = {"logit_shift": p.params["scream"]["logit_shift"] + .25}
    yield "shift", replace(p, params=params)
    for threshold in (5.6, 5.75, 6.0):
        early = {**p.early_alerts, "scream": replace(p.early_alerts["scream"], threshold=threshold)}
        yield f"scream_{threshold}", replace(p, early_alerts=early)
        both = {**early, "baby_cry": EarlyAlert(threshold)}
        yield f"both_{threshold}", replace(p, early_alerts=both)
    yield "baby_5.75", replace(p, early_alerts={**p.early_alerts, "baby_cry": EarlyAlert(5.75)})


def train_streams(cache, blocked):
    train = data.manifest(data.TRAIN_STREAM)
    draws = json.loads((OUT.parent / "zero_shot_listener/hospital_draws.json").read_text())
    used = set().union(*draws)
    with np.load(cache.file(data.TRAIN_STREAM)) as z:
        available = np.bincount(train.row[z["windows"]], minlength=len(train.rows)) == 9
    extra = {r.bg_key for r, ok in zip(train.rows, available)
             if ok and r.scene in HOSPITAL_SCENES and r.bg_key not in used and r.bg_key not in blocked}
    for i, keys in enumerate([*draws, extra]):
        keys = set(keys)
        idx = np.flatnonzero(np.array([r.bg_key in keys for r in train.rows])[train.row])
        assert len(idx) == len(keys) * 9
        yield f"draw_{i}" if i < len(draws) else "outside_draws", cache.windows(data.TRAIN_STREAM, idx), train.row[idx]


def check_c(det, site, expected, real):
    store = RecordingStore.named()
    arrays = [features(store, slug, det, NAME, extract=False) for slug in sorted(store.slugs())
              if store.labels_of(slug) is not None]
    main, extra = (np.vstack(xs) for xs in zip(*arrays))
    np.testing.assert_array_equal(det.features(main, extra, real.row).x, real.x)
    # Limit the temporary bundle lookup to this process and this one C comparison.
    with TemporaryDirectory() as folder:
        path = Path(folder)
        for filename in det.spec.files:
            shutil.copyfile(det.bundle / filename, path / filename)
        spec = replace(det.spec, sites={**det.spec.sites, SITE: site}, name="Strix 3.8 early alert experiment")
        spec.save(path)
        candidate = Detector.load(path)
        assert candidate.site("home") == det.site("home")
        with patch.object(cdetector, "bundle_path", return_value=path):
            result = cdetector.run("early_experiment", main, extra, real.row)
        for i, name in enumerate(result.sites):
            reference = expected if name == SITE else det.run(real, name)
            for field in ("primary", "fired", "onset"):
                np.testing.assert_array_equal(getattr(reference, field), getattr(result, field)[i])
            np.testing.assert_allclose(reference.scores, result.scores[i], atol=2e-6, rtol=0)
        return result.sites


def changed_events(files, outcome, hit, base_hit):
    changes = []
    indices = iter(range(len(hit)))
    for idx, starts, labels, group, _ in files:
        for event in labels:
            index = next(indices)
            if hit[index] == base_hit[index]:
                continue
            key = event["hazard"]
            exact = [float(t + 2) for w, t in zip(idx, starts)
                     if event["start"] < t + 2 <= event["start"] + 5 and t < event["end"] + LAG_S
                     and outcome.fired[w, outcome.keys.index(key)]]
            changes.append(dict(event=event["id"], hazard=key, gained=bool(hit[index]), source=group,
                                start=event["start"], end=event["end"], exact_window_ends=exact))
    return changes


def main():
    det = Detector.load(bundle_path(NAME))
    cache = view(Detector.load(bundle_path("strix_3.7_quiet")))
    profiles = dict(variants(det.site(SITE)))
    report = dict(release_sha256=sha256(det.bundle / "spec.json"), arms={}, backgrounds={})
    ref = json.loads((HERE / "verification.json").read_text())
    assert ref["spec_sha256"] == report["release_sha256"]

    def inputs(x, row):
        return Features(det.layout, np.ascontiguousarray(x[:, :det.layout.width]), row)

    rx, rr, files = real_inputs(det, cache)
    events = [(g, e["hazard"]) for _, _, labels, g, _ in files for e in labels]
    labels = [e for _, _, rows, _, _ in files for e in rows]
    legacy = np.array([e["id"] not in ADDITIONS for e in labels])
    assert (len(files), len(rr), len(events), legacy.sum()) == (98, 5909, 355, 353)
    real = inputs(rx, rr)
    val = data.manifest(data.VAL_STREAM).rows
    hw, mx, _ = mixtures(cache, det.keys, val)
    mix = inputs(mx[SITE], hw.row)
    clips = [(r.event_source + "/" + r.event_clip, r.hazard) for r in hw.rows]
    with np.load(OUT / "component_normal.npz") as z:
        normal = inputs(z["x"], z["row"])
    for arm, profile in profiles.items():
        outcome = det.run(real, profile)
        stats, hit = real_metrics(files, outcome, SITE, False)
        mixed, mhit = mix_stats(hw, det.run(mix, profile).fired, det.keys)
        ordinary = det.run(normal, profile)
        if arm == "release":
            base_hit, base_mix = hit, mhit
            previous = ref[SITE]["models"][det.spec.name]
            assert stats == previous["real"] and mixed == previous["mixtures"]
        changes = changed_events(files, outcome, hit, base_hit)
        result = dict(real=stats, legacy_hits=int(hit[legacy].sum()), mixtures=mixed,
                      ordinary_clips=len(np.unique(normal.row[ordinary.onset])), changes=changes,
                      real_delta=paired(events, hit, base_hit), mix_delta=paired(clips, mhit, base_mix))
        if arm in ("scream_5.75", "both_5.75", "both_5.6"):
            result["c_parity"] = check_c(det, profile, outcome, real)
        report["arms"][arm] = result
        print(arm, stats["hits"], mixed["levels"]["all"], result["real_delta"], flush=True)

    with data.BACKGROUND_REVIEW.open() as f:
        blocked = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}

    def replay(name, x, row):
        stream = inputs(x, row)
        results = {}
        for arm, profile in profiles.items():
            outcome = det.run(stream, profile)
            if arm == "release":
                base = outcome
            results[arm] = dict(episodes=int(outcome.onset.sum()),
                                changed_onsets=int((base.onset != outcome.onset).sum()),
                                changed_decisions=int((base.fired != outcome.fired).sum()))
            if arm == "release" and name == f"draw_{HOSPITAL_DRAW}":
                assert counts(outcome, row) == previous["calibration"]
        report["backgrounds"][name] = dict(hours=len(row) / 3240, arms=results)

    bx, br, _ = background(cache, SITE, False)
    clean = np.array([r.bg_key not in blocked for r in val])[br]
    replay("screened_val", bx[clean], br[clean])
    for name, x, row in train_streams(cache, blocked):
        replay(name, x, row)
    target = OUT / "hospital_early.json"
    target.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(target)


if __name__ == "__main__":
    main()
