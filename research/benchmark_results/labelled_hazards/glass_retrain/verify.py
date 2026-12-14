"""Cross-check the saved study and replay every isolated stream with independent detector state."""
import csv
import json

import numpy as np

from evaluate import SITES, distinct_hits, fire
from fit import HERE, KEY, OUT
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.detector.head import LinearHead


def main():
    with np.load(OUT / "validation.npz") as z:
        xs = z["x"]
        trials = json.loads(str(z["trials"]))
    result = json.loads((OUT / "results.json").read_text())
    assert result == json.loads((HERE / "results.json").read_text())
    with (HERE / "segments.csv").open() as f:
        segments = list(csv.DictReader(f))
    with np.load(OUT / "extra.npz") as z:
        assert set(z["ids"]) == {i for i, r in enumerate(segments)
                                 if r["split"] == "train" and not r["fname"].startswith("FSD50K_")}
    with np.load(OUT / "normal.npz") as z:
        normal = set(z["row"])
    assert all(segments[i]["label"] == "normal" for i in normal)
    assert {t["id"] for t in trials} | normal == {i for i, r in enumerate(segments) if r["split"] == "validation"}
    assert all(segments[t["id"]]["label"] == t["label"] for t in trials)
    assert len({(t["id"], t["level"], t["site"]) for t in trials}) == len(trials) == 570
    assert distinct_hits(np.array([True]), [("a", [], np.array([0]))] * 2).sum() == 1
    det = Detector.load(bundle_path("strix_3.6"))
    shipped = det.heads["glass"]
    n = 0
    for site in SITES:
        x = xs[[i for i, t in enumerate(trials) if t["site"] == site]].reshape(-1, 29, 221)
        for arm, settings in result[site]["arms"].items():
            head = shipped if arm == "A" else LinearHead.load(HERE / "heads" / f"{arm}.npz")
            fitted = LinearHead.load(OUT / f"{arm}.npz")
            for field in ("mean", "std", "weight", "bias"):
                assert np.array_equal(getattr(head, field), getattr(fitted, field))
            det.heads["glass"] = head
            row = np.repeat(np.arange(len(x)), 29)
            reference = np.stack([det.run(Features(det.layout, w, np.zeros(29, int)), site).fired[:, det.keys.index(KEY)]
                                  for w in x])
            logits = head.logits(x.reshape(-1, 221))[:, 0]
            assert np.array_equal(reference.ravel(), fire(det, site, logits, row, settings["fixed"]))
            n += len(x)
            for name, m in settings.items():
                if name != "fixed":
                    assert m["calibration"] == int(name[-1])
                assert m["isolated"]["prior"] == m["isolated"]["control"] == 0
    print(f"Verified {n} independent stream replays, fitted heads, split coverage, calibration and controls.")


if __name__ == "__main__":
    main()
