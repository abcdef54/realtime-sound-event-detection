"""Test Hospital N1 unchanged and with quiet calibration against shipped Strix 3.7 Quiet."""
from collections import Counter
import hashlib
import json

import numpy as np

from evaluate import background, paired, recordings
from fit import HERE, WIDE, view
from normal_head import GLASS, WORK, adjust
from rsed.build import data
from rsed.detector import Detector, bundle_path
from rsed.detector.features import FeatureLayout, Features
from rsed.detector.head import LinearHead
from rsed.reallife.evaluate import LAG_S
from rsed.recordings import RecordingStore
from separate import counts, decide, real_files, real_metrics, shifts

EXTRA = WIDE.parent / "strix_adult_cry_logits" / "quiet"
GAIN = WORK / "gain" / "hospital"
# Two labels added since the release replay on the same recordings.
ADDITIONS = {"mxflmacwql02", "mxflrtygirmh"}


def real_inputs(det, cache):
    old, row, _, _ = recordings(det)
    store = RecordingStore.named()
    xs = []
    for slug in sorted(store.slugs()):
        if store.labels_of(slug) is None:
            continue
        with np.load(WIDE / "real" / f"{slug}.npz") as z:
            q = np.column_stack([z["main"], z["extra"]])[:, cache.columns]
        xs.append((q.astype(np.float32) - cache.layout.zero_point[cache.columns]) * cache.layout.scale[cache.columns])
    x = np.vstack(xs)
    np.testing.assert_array_equal(x[:, :221], old)
    return x, row, real_files(det, row)


def extra_background(quiet):
    layout = FeatureLayout.load(EXTRA / "features.json")
    w = quiet.layout.width
    for field in ("zero_point", "scale"):
        np.testing.assert_array_equal(getattr(layout, field)[:w], getattr(quiet.layout, field))
    meta = json.loads((EXTRA / "features.json").read_text())
    spec = json.loads((quiet.bundle / "features.json").read_text())
    ids = spec["additional_audioset_classes"]
    assert meta["additional_audioset_classes"][:len(ids)] == ids
    with np.load(EXTRA / "extra_background.npz") as z:
        assert str(z["model_sha256"]) == hashlib.sha256((EXTRA / "features.tflite").read_bytes()).hexdigest()
        row = z["row"]
        x = layout.dequantise(z["main"], z["extra"], row).x
        end = np.zeros(480)
        np.maximum.at(end, row, z["start_s"] + 2)
        assert np.all(end > 0)
        return np.ascontiguousarray(x[:, :w]), row, float(end.sum()/3600)


def test_mixtures(cache, replay, *, intervals=False):
    totals = Counter()
    hits = {}
    clips = {}
    events = []
    outcomes = {}
    for part in (data.SINS_PARTS["home_mix"], "sins_test"):
        hw = data._windows_of(part)
        decisions = replay(cache.windows(part), hw.row)
        keys = decisions["quiet37"].keys
        labels = np.array(["explosion" if r.hazard == "fireworks" else r.hazard for r in hw.rows])
        keep = np.isin(labels, keys)
        for i in np.flatnonzero(keep):
            r = hw.rows[i]
            totals[str(labels[i])] += 1
            group = clips.setdefault((r.event_source, r.event_clip), len(clips))
            events.append((group, labels[i]))
        delay = hw.start_s + 2 - hw.onset[hw.row]
        timely = (delay > 0) & (delay <= 5) & (hw.start_s < hw.offset[hw.row] + LAG_S)
        for name, decision in decisions.items():
            result = hits.setdefault(name, Counter())
            found = np.zeros(len(labels), dtype=bool)
            for j, key in enumerate(keys):
                rows = np.unique(hw.row[timely & decision.fired[:, j]])
                correct = rows[labels[rows] == key]
                result[key] += len(correct)
                found[correct] = True
            outcomes.setdefault(name, []).append(found[keep])
    assert sum(totals.values()) == 2275 and len(clips) == 460
    report = dict(events=dict(totals), clips=len(clips), arms={
        name: dict(hits=sum(scores.values()), by_class=dict(scores)) for name, scores in hits.items()})
    if intervals:
        # Resample the event clip together with all its levels and background variants.
        base = np.concatenate(outcomes["quiet37"])
        report["vs_quiet"] = {name: paired(events, np.concatenate(parts), base)
                              for name, parts in outcomes.items() if name != "quiet37"}
    return report


def compare(hospital, normal, reference, *, intervals=False):
    """Replay a frozen Hospital detector and its optional normal head against Quiet."""
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    assert hospital.keys == quiet.keys
    cache = view(quiet)
    np.testing.assert_array_equal(cache.columns[:221], view(hospital).columns)
    original = json.loads((HERE.parent / "strix_3.7_quiet/verification.json").read_text())
    locked = [reference["shifts"][k] for k in hospital.keys]

    def scores(x, row, site):
        x = np.ascontiguousarray(x[:, :221])
        raw = hospital.logits(Features(hospital.layout, x, row), site)
        return adjust(hospital, raw, x, normal)

    # Match Quiet's class counts using only SINS Tune. No weights are refitted.
    cx, cr, hours = background(cache, "home", True)
    z = scores(cx, cr, "home")
    target = original["background"]["calibration"]["classes"]
    tuned = [shifts(hospital, "home", k, z[:, j], cr)[str(target[k])] for j, k in enumerate(hospital.keys)]

    def replay(x, row):
        return dict(quiet37=quiet.run(Features(quiet.layout, x, row), "home"),
                    hospital=decide(hospital, scores(x, row, "hospital"), row, "hospital", locked),
                    recalibrated=decide(hospital, scores(x, row, "home"), row, "home", tuned))

    report = dict(quiet_shifts=dict(zip(hospital.keys, tuned)), hospital_shifts=reference["shifts"])
    for name, (x, r, h) in (("calibration", (cx, cr, hours)), ("sins_test", background(cache, "home", False)),
                            ("extra", extra_background(quiet))):
        arms = {a: counts(d, r) for a, d in replay(x, r).items()}
        report[name] = dict(hours=h, arms=arms)
        print(name, h, arms, flush=True)
        if name != "extra":
            assert arms["quiet37"]["by_class"] == original["background"][name]["classes"]
        else:
            assert arms["quiet37"]["episodes"] == 1
    assert report["calibration"]["arms"]["quiet37"] == report["calibration"]["arms"]["recalibrated"]
    x, r, files = real_inputs(hospital, cache)
    assert len(files) == original["recordings"] and len(r) == original["feature_parity_windows"]
    decisions = replay(x, r)
    legacy = [(idx, starts, [e for e in events if e["id"] not in ADDITIONS], group, saved)
              for idx, starts, events, group, saved in files]
    for name, subset in (("release", legacy), ("current", files)):
        events = [(group, e["hazard"]) for _, _, labels, group, _ in subset for e in labels]
        arms = {}
        for a, d in decisions.items():
            stats, found = real_metrics(subset, d, "hospital" if a == "hospital" else "home", False)
            if a == "quiet37":
                base = found
            arms[a] = dict(**stats, vs_quiet=paired(events, found, base))
        report[name] = dict(events=dict(Counter(k for _, k in events)), arms=arms)
        print(name, len(events), [(a, s["hits"], s["by_class"]) for a, s in arms.items()], flush=True)
    assert report["release"]["arms"]["quiet37"]["by_class"] == {
        k: v["hits_5s"] for k, v in original["real"]["classes"].items()}
    assert sum(report["release"]["events"].values()) == 353
    assert sum(report["current"]["events"].values()) == 355
    assert report["current"]["arms"]["hospital"]["by_class"] == reference["real"]["by_class"]
    report["mixtures"] = test_mixtures(cache, replay, intervals=intervals)
    print(report["mixtures"], flush=True)
    assert report["mixtures"]["arms"]["quiet37"]["by_class"]["adult_cry"] == 25
    return report


def main():
    hospital = Detector.load(bundle_path("strix_3.6"))
    hospital.heads["glass"] = LinearHead.load(HERE / "hospital_heads" / f"{GLASS}.npz")
    normal = LinearHead.load(GAIN / "N1_0_gain.npz")
    gain = json.loads((GAIN / "report.json").read_text())
    assert gain["glass"] == GLASS and normal.meta["fractions"] == gain["fractions"]["N1"]
    report = compare(hospital, normal, gain["arms"]["N1_0_gain"]["2"])
    (GAIN / "quiet_transfer.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
