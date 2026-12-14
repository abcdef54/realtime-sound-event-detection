"""Compare each normal recipe with and without level augmentation on the same splits."""
import argparse
import csv
import json

import numpy as np
from sklearn.metrics import roc_auc_score

from evaluate import SITES, recordings
from fit import HERE, OUT
from normal_head import GLASS, WORK, evaluate_site, fit_one
from rsed.detector import Detector, bundle_path
from separate import real_files

# Fractions of synthetic quiet, site background and labelled ordinary sound.
RECIPES = {"N0": (0., 1., 0.), "N1": (.05, .85, .10), "N2": (.05, .75, .20),
           "N3": (.05, .65, .30), "N4": (.05, .45, .50), "N5": (0., .80, .20),
           "labels": (0., 0., 1.)}


def independent(det, heads):
    """Rank held-out ordinary windows above real events, with equal mass per interval."""
    with np.load(OUT / "normal.npz") as z:
        nx, nr = z["x"], z["row"]
    _, ids, counts = np.unique(nr, return_inverse=True, return_counts=True)
    rx, rr, _, _ = recordings(det)
    event_ids = []
    for idx, starts, events, _, _ in real_files(det, rr):
        t = np.asarray(starts)
        for e in events:
            overlap = np.minimum(t + 2, e["end"]) - np.maximum(t, e["start"])
            assert overlap.max() > 0
            event_ids.append(idx[overlap.argmax()])
    assert len(event_ids) == 355 and len(counts) == 26
    x = np.vstack([nx, rx[event_ids]])
    y = np.r_[np.ones(len(nx)), np.zeros(len(event_ids))]
    weights = np.r_[1 / counts[ids], np.ones(len(event_ids))]
    return {name: round(float(roc_auc_score(y, h.logits(x)[:, 0], sample_weight=weights)), 5)
            for name, h in heads.items() if h is not None}


def summary(report, directory):
    with (directory / "gain.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["site", "budget", "arm", "reference", "calibration", "real", "glass",
                         "screened_background", "normal_clips", "isolated_glass", "hard_false",
                         "normal_auc", "gained", "lost", "lower_pp", "upper_pp"])
        for name, settings in report["arms"].items():
            for mode, m in settings.items():
                assert all(count == (1 if k == "explosion" else int(mode))
                           for k, count in m["calibration"]["by_class"].items())
                ref = report["references"].get(name, "off")
                delta = m["paired"]
                assert m["real"]["hits"] - report["arms"][ref][mode]["real"]["hits"] == (
                    delta["gained"] - delta["lost"])
                writer.writerow([report["site"], mode, name, ref, m["calibration"]["episodes"],
                                 m["real"]["hits"], m["real"]["by_class"]["glass_break"],
                                 m["screened_background_episodes"], m["normal_clips"],
                                 m["glass_trials"]["glass"], m["glass_trials"]["negative"],
                                 report["normal_auc"].get(name), delta["gained"], delta["lost"], *delta["ci95"]])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("site", choices=SITES)
    site = parser.parse_args().site
    det = Detector.load(bundle_path("strix_3.6"))
    with np.load(WORK / "gain.npz") as z:
        manual, noise, pairs = z["labels"], z["noise"], z["pairs"]
        levels = json.loads(str(z["levels"]))
    directory = WORK / "gain" / site
    directory.mkdir(exist_ok=True, parents=True)
    ambient = pairs[:, 2 if site == "hospital" else 0]
    negative = np.vstack([pairs[:, 1], pairs[:, 3]])
    assert len(negative) == len(manual) == 1502
    heads, refs = {"off": None}, {}
    for recipe, fractions in RECIPES.items():
        for seed in range(len(noise) if fractions[0] else 1):
            tag = f"{recipe}_{seed}"
            for gain in (False, True):
                name = tag + "_gain" if gain else tag
                if gain:
                    refs[name] = tag
                sources = [noise[seed], ambient, manual, negative]
                parts = [x.reshape(-1, 221) if gain else x[:, 1] for x in sources]
                heads[name] = fit_one(det, parts[:3], parts[3], fractions, directory / f"{name}.npz", len(negative))
    auc = independent(det, heads)
    result = evaluate_site(site, heads, references=refs)
    old = json.loads((HERE / "normal.json").read_text())[site]["arms"]
    for name, original in (("off", "off"), ("N0_0", "cochl" if site == "hospital" else "sins"),
                           ("labels_0", "labels")):
        assert result["arms"][name] == old[original]
    report = dict(site=site, glass=GLASS if site == "hospital" else "A", levels=levels, fractions=RECIPES,
                  references=refs, normal_auc=auc, **result)
    (directory / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    summary(report, directory)


if __name__ == "__main__":
    main()
