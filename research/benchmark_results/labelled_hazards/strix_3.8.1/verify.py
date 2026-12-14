"""Check the release ZIP against the selected experiment, real recordings and C detector."""
import csv
import json
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from rsed.build import data
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.detector.spec import sha256
from rsed.reallife.run import features
from rsed.recordings import RecordingStore
from rsed.runtime import cdetector

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "strix_3.8"
sys.path.insert(0, str(PREVIOUS))
from hospital_early import background, mix_stats, mixtures, real_inputs, real_metrics, variants, view

NAME = "strix_3.8.1"


def verify(directory):
    path = directory / "src/rsed/metadata/detectors" / NAME
    det = Detector.load(path)
    parent = Detector.load(bundle_path("strix_3.8"))
    selected = dict(variants(parent.site("hospital")))["both_5.6"]
    assert det.spec == Detector.load(bundle_path(NAME)).spec
    assert det.site("hospital") == selected and det.site("home") == parent.site("home")
    assert det.spec.info["selection_sha256"] == sha256(PREVIOUS / "hospital_early.json")
    study = json.loads((PREVIOUS / "hospital_early.json").read_text())["arms"]["both_5.6"]
    baseline = json.loads((PREVIOUS / "verification.json").read_text())
    cache = view(Detector.load(bundle_path("strix_3.7_quiet")))
    rx, rr, files = real_inputs(parent, cache)
    store = RecordingStore.named()
    raw = [features(store, slug, det, NAME, extract=False) for slug in sorted(store.slugs())
           if store.labels_of(slug) is not None]
    main, extra = (np.vstack(xs) for xs in zip(*raw))
    assert len(raw) == 98 and len(rr) == 5909
    np.testing.assert_array_equal(rr, np.repeat(np.arange(len(raw)), [len(m) for m, _ in raw]))
    f = det.features(main, extra, rr)
    np.testing.assert_array_equal(f.x, rx[:, :det.layout.width])
    name, text = cdetector.header(NAME)
    assert (directory / "rsed_c/core/models" / name).read_bytes() == text.encode()
    c = cdetector.run(NAME, main, extra, rr)
    assert c.sites == ["home", "hospital"]
    val = data.manifest(data.VAL_STREAM).rows
    hw, mx, _ = mixtures(cache, det.keys, val)
    report = dict(recordings=len(raw), windows=len(rr), spec_sha256=sha256(path / "spec.json"),
                  c_parity_sites=c.sites)
    for i, site in enumerate(c.sites):
        previous = parent.run(f, selected if site == "hospital" else "home")
        result = det.run(f, site)
        for field in ("primary", "fired", "onset"):
            np.testing.assert_array_equal(getattr(result, field), getattr(previous, field))
            np.testing.assert_array_equal(getattr(result, field), getattr(c, field)[i])
        np.testing.assert_allclose(result.scores, c.scores[i], atol=2e-6, rtol=0)
        real, hits = real_metrics(files, result, site, False)
        mix = Features(det.layout, np.ascontiguousarray(mx[site][:, :det.layout.width]), hw.row)
        mixed, _ = mix_stats(hw, det.run(mix, site).fired, det.keys)
        expected = study if site == "hospital" else baseline[site]["models"]["Strix 3.8"]
        assert len(hits) == 355 and real == expected["real"] and mixed == expected["mixtures"]
        report[site] = dict(events=len(hits), real=real, mixtures=mixed)
        print(site, real["hits"], mixed["levels"]["all"])

    with data.BACKGROUND_REVIEW.open() as file:
        blocked = {r["bg_key"] for r in csv.DictReader(file) if r["result"] != "none"}
    for calibration, target in ((True, 15), (False, 4)):
        x, row, hours = background(cache, "hospital", calibration)
        if not calibration:
            keep = np.array([r.bg_key not in blocked for r in val])[row]
            x, row = x[keep], row[keep]
            hours = len(row) / 3240
        outcome = det.run(Features(det.layout, np.ascontiguousarray(x[:, :det.layout.width]), row), "hospital")
        assert outcome.onset.sum() == target
        report["hospital"]["calibration" if calibration else "screened_val"] = dict(hours=hours, episodes=target)
    return report


if __name__ == "__main__":
    archive = Path("exports") / f"{NAME}.zip"
    assert sha256(archive) == archive.with_suffix(".zip.sha256").read_text().split()[0]
    with TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as z:
        root = Path(tmp)
        assert z.testzip() is None
        bundle = bundle_path(NAME)
        files = {f"{NAME}/src/rsed/metadata/detectors/{NAME}/{f}": bundle / f
                 for f in ("spec.json", *Detector.load(bundle).spec.files)}
        files[f"{NAME}/rsed_c/core/models/strix_3_8_1.h"] = cdetector.OUT / "strix_3_8_1.h"
        directories = {f"{p.as_posix()}/" for f in files for p in Path(f).parents if p.parts}
        assert sorted(z.namelist()) == sorted(directories | files.keys())
        for member, source in files.items():
            assert z.read(member) == source.read_bytes(), member
        z.extractall(root)
        report = verify(root / NAME)
    (HERE / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
