"""Verify the packaged detector, then compare shipping profiles on the same recordings and mixes."""
import csv
import json
import sys

import numpy as np

from package import HERE, NAME, STUDY
from rsed.build import data
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.detector.spec import sha256
from rsed.recordings import RecordingStore
from rsed.reallife.run import features
from rsed.runtime import cdetector

sys.path.insert(0, str(STUDY))
from combined import detector
from components import mixtures, mix_stats
from evaluate import background, isolated, paired
from fit import OUT, view
from quiet_transfer import extra_background, real_inputs
from separate import counts, decide, real_metrics


def check_real(new, row, expected, evidence):
    store = RecordingStore.named()
    main, extra = [], []
    for slug in sorted(store.slugs()):
        if store.labels_of(slug) is None:
            continue
        a, b = features(store, slug, new, NAME, extract=False)
        main.append(a)
        extra.append(b)
    a, b = np.vstack(main), np.vstack(extra)
    assert len(main) == 98 and len(row) == 5909
    np.testing.assert_array_equal(row, np.repeat(np.arange(len(main)), list(map(len, main))))
    f = new.features(a, b, row)
    np.testing.assert_array_equal(f.x, expected[:, :new.layout.width])
    c = cdetector.run(NAME, a, b, row)
    reference = detector("legacy", "N")
    assert c.sites == ["home", "hospital"]
    for i, site in enumerate(c.sites):
        delta = evidence[site]["arms"]["base"]["shifts"]
        original = decide(reference, reference.logits(f, site), row, site, [delta[k] for k in new.keys])
        outcome = new.run(f, site)
        for field in ("primary", "fired", "onset"):
            np.testing.assert_array_equal(getattr(outcome, field), getattr(original, field))
            np.testing.assert_array_equal(getattr(outcome, field), getattr(c, field)[i])
        np.testing.assert_allclose(c.scores[i], outcome.scores, atol=2e-6, rtol=0)
    filename, generated = cdetector.header(NAME)
    assert (cdetector.OUT / filename).read_text() == generated


def challenge(det, site):
    with np.load(OUT / "validation.npz") as z:
        trials = json.loads(str(z["trials"]))
        keep = [i for i, t in enumerate(trials) if t["site"] == site]
        x = z["x"][keep].reshape(-1, 221)
    # Isolated glass trials have the original 221 columns. The 3.7 glass extension is zero.
    assert not det.heads["glass"].weight[221:].any()
    x = np.pad(x, ((0, 0), (0, det.layout.width - 221)))
    row = np.repeat(np.arange(2 * len(keep)), 29)
    z = det.logits(Features(det.layout, x, row), site)[:, det.keys.index("glass_break")]
    return isolated(det, site, z, row, [trials[i] for i in keep], dict(shift=0.))


def main():
    new = Detector.load(bundle_path(NAME))
    old = Detector.load(bundle_path("strix_3.6"))
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    evidence = json.loads((STUDY / "components.json").read_text())
    assert sha256(STUDY / "components.json") == new.spec.info["selection_sha256"]
    assert new.spec.files_sha256[new.spec.feature_model] == old.spec.files_sha256[old.spec.feature_model]
    cache = view(quiet)
    np.testing.assert_array_equal(cache.columns[:221], view(new).columns)
    rx, rr, files = real_inputs(old, cache)
    check_real(new, rr, rx, evidence)
    events = [(g, e["hazard"]) for _, _, rows, g, _ in files for e in rows]
    assert len(events) == 355
    val = data.manifest(data.VAL_STREAM).rows
    hw, mx, _ = mixtures(cache, new.keys, val)
    clips = [(r.event_source + "/" + r.event_clip, r.hazard) for r in hw.rows]
    with data.BACKGROUND_REVIEW.open() as f:
        blocked = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}
    with np.load(OUT / "component_normal.npz") as z:
        nx, nr = z["x"], z["row"]
    report = dict(recordings=len(files), windows=len(rr), real_events=evidence["real_events"],
                  mix_events=evidence["mix_events"], feature_bytes={d.spec.name: (d.bundle / d.spec.feature_model).stat().st_size
                  for d in (old, quiet, new)}, spec_sha256=sha256(new.bundle / "spec.json"),
                  c_parity_sites=list(new.spec.sites))
    for site in new.spec.sites:
        cx, cr, ch = background(cache, site, True)
        bx, br, bh = background(cache, site, False)
        if site == "home":
            ex, er, eh = extra_background(quiet)
            hours = bh + eh
        else:
            clean = np.array([r.bg_key not in blocked for r in val])[br]
            hours = float(clean.sum() / 3240)
        stats, hits, mixed = {}, {}, {}
        for d in ([new, quiet, old] if site == "home" else [new, old]):
            def run(x, row):
                return d.run(Features(d.layout, np.ascontiguousarray(x[:, :d.layout.width]), row), site)

            name = d.spec.name
            real, hits[name] = real_metrics(files, run(rx, rr), site, False)
            mix, mixed[name] = mix_stats(hw, run(mx[site], hw.row).fired, d.keys)
            bg = run(bx, br)
            ordinary = run(nx, nr)
            item = dict(real=real, mixtures=mix, calibration=counts(run(cx, cr), cr), background=counts(bg, br),
                        normal_clips=len(np.unique(nr[ordinary.onset])), glass_trials=challenge(d, site))
            if site == "home":
                item["extra"] = counts(run(ex, er), er)
                item["episodes"] = item["background"]["episodes"] + item["extra"]["episodes"]
            else:
                item["episodes"] = int(bg.onset[clean].sum())
            if d is not old:
                saved = evidence[site]["arms"]["base" if d is new else "quiet37"]
                for key, value in item.items():
                    assert value == saved[key], (name, site, key, value, saved[key])
            stats[name] = item
            print(site, name, real["hits"], mix["levels"]["all"], item["episodes"], flush=True)
        comparisons = {}
        for name in stats:
            if name == new.spec.name:
                continue
            comparisons[name] = dict(real=paired(events, hits[new.spec.name], hits[name]),
                                     mixtures=paired(clips, mixed[new.spec.name], mixed[name]))
        report[site] = dict(calibration_hours=ch, background_hours=hours, models=stats, vs_previous=comparisons)
    (HERE / "verification.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
