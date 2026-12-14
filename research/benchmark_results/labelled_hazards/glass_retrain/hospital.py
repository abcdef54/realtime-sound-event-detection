"""Evaluate the matched scene and annotation experiments with the original glass protocol."""
import json

import numpy as np

from evaluate import SITES, evaluate, fire, recordings
from fit import HERE, KEY
from fit_hospital import SCENES, SEEDS, WORK
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.detector.head import LinearHead
from rsed.detector.sources import sigmoid


def main():
    det = Detector.load(bundle_path("strix_3.6"))
    heads = {"A": det.heads["glass"], "B": LinearHead.load(HERE / "heads/B.npz")}
    comparisons = []
    training = {}
    for scenes in SCENES:
        training[scenes] = json.loads((WORK / f"{scenes}.json").read_text())
        for seed in SEEDS:
            for arm in "AB":
                tag = f"{arm}_{scenes}_{seed}"
                heads[tag] = LinearHead.load(WORK / f"{tag}.npz")
                assert heads[tag].meta == training[scenes][arm]
            comparisons.append((f"B_{scenes}_{seed}", f"A_{scenes}_{seed}"))
    for arm in "AB":
        assert training["four"][arm] == training["full"][arm]
        comparisons.extend((f"{arm}_four_{s}", f"{arm}_full_{s}") for s in SEEDS)

    report = evaluate(det, heads, training, comparisons)
    old = json.loads((HERE / "results.json").read_text())
    assert report["events_per_source"] == old["events_per_source"]
    x, row, events, _ = recordings(det)
    for site in SITES:
        for tag, settings in report[site]["arms"].items():
            if tag in ("A", "B"):
                assert settings == old[site]["arms"][tag]
            det.heads["glass"] = heads[tag]
            raw = det.logits(Features(det.layout, x, row), site)
            col = det.keys.index(KEY)
            for budget in ("1", "2"):
                m = settings[budget]
                assert m["calibration"] == int(budget)
                # Isolated trials with a pre-insertion alert receive no credit.
                assert m["isolated"]["control"] == 0
                z = raw.copy()
                z[:, col] += np.float32(m["shift"])
                full = det.decide(sigmoid(z), row, site, logits=z).fired[:, col]
                assert np.array_equal(full, fire(det, site, heads[tag].logits(x)[:, 0], row, m))
                assert sum(full[idx].any() for _, idx, _ in events) == m["real"]["hits"]
            # Keep only the two full-rule matched budgets in the snapshot.
            report[site]["arms"][tag] = {b: settings[b] for b in ("1", "2")}
    (WORK / "hospital.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
