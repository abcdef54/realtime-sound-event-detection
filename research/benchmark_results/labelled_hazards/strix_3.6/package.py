"""Freeze the compact 3.6 bundle from the selected-logit and three-rule studies."""
from dataclasses import replace
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "strix_full_audioset"
TEMPORAL = HERE.parent / "strix_score_history"
REPO = HERE.parents[3]
sys.path.insert(0, str(STUDY))

import selected
from extract_features import OUT, export
from rsed.detector import Detector, bundle_path
from rsed.detector.decision import EarlyAlert
from rsed.detector.head import LinearHead
from rsed.detector.sources import HeadOutput
from rsed.detector.spec import sha256

NAME = "strix_3.6"
ADDED = selected.GLASS_CUES + selected.KITCHEN


def pad(head, context):
    """Zero-weight the new AudioSet columns in the three unchanged heads."""
    dims = (context, -1)
    extra = ((0, 0), (0, len(ADDED)))
    mean = np.pad(head.mean.reshape(dims), extra).ravel()
    std = np.pad(head.std.reshape(dims), extra, constant_values=1).ravel()
    weight = np.pad(head.weight.reshape(context, -1, len(head.keys)), (*extra, (0, 0)))
    return replace(head, mean=mean, std=std, weight=weight.reshape(len(mean), -1))


def build():
    old = Detector.load(bundle_path("strix_3.5"))
    path = REPO / "src/rsed/metadata/detectors" / NAME
    lock_path = TEMPORAL / "locked_policies.json"
    measured_path = STUDY / "selected_early_results.json"
    lock = json.loads(lock_path.read_text())
    measured = json.loads(measured_path.read_text())
    assert measured["locked_sha256"] == sha256(lock_path)
    assert lock["detector"] == sha256(old.bundle / "spec.json")
    chosen = {"home": measured["profiles"]["home"]["home_release"],
              "hospital": measured["profiles"]["hospital"]["matched"]["calibration"]["glass6"]}
    model, metadata = path / old.spec.feature_model, path / old.spec.feature_metadata
    export(model, metadata, ADDED)
    layout = json.loads(metadata.read_text())
    layout["name"] = NAME
    layout["derived_from"] = old.spec.files_sha256[old.spec.feature_model]
    metadata.write_text(json.dumps(layout, indent=2) + "\n")
    heads = dict(old.spec.heads, glass="head_glass.npz")
    for name, head in old.heads.items():
        context = max(h.source.head_context() for h in old.spec.hazards if name in h.source.heads())
        pad(head, context).save(path / heads[name])
    fitted = OUT / "selected/glass_break_glass6.npz"
    assert sha256(fitted) == measured["head_sha256"]["glass6"]
    LinearHead.load(fitted).save(path / heads["glass"])

    sites = {}
    for name, site in old.spec.sites.items():
        entry = lock["sites"][name]
        draw = entry["draws"][entry["released_draw"]]
        assert draw["site"] == site.to_json()
        weights = entry["fit"]["history_coefficients"]
        early = {}
        for k, active in draw["arms"]["history"]["policy"].items():
            if active == "off":
                continue
            mode, margin = active.split("+")
            threshold = draw["limits"][mode][k] + float(margin)
            if mode == "current":
                early[k] = EarlyAlert(threshold)
            elif mode == "rise8":
                early[k] = EarlyAlert(threshold, 8, (0.5, 0.0, 0.0))
            else:
                assert mode in ("learned2", "learned8")
                windows = int(mode[-1])
                early[k] = EarlyAlert(threshold, windows, tuple(weights[str(windows)][k]))
        primary, fallback, early_limit = chosen[name]["thresholds"]
        early[selected.GLASS] = replace(early[selected.GLASS], threshold=early_limit)
        sites[name] = replace(site, thresholds={**site.thresholds, selected.GLASS: (primary, fallback)},
                              early_alerts=early)
    hazards = tuple(replace(h, source=HeadOutput("glass", h.key)) if h.key == selected.GLASS else h
                    for h in old.spec.hazards)
    spec = replace(old.spec, name="Strix 3.6", heads=heads, hazards=hazards, sites=sites, info={
        "description": "MN04 INT8 with three alert rules and six additional AudioSet inputs for the shared glass head",
        "parent": "strix_3.5", "early_policy_sha256": sha256(lock_path),
        "development_results_sha256": sha256(measured_path), "glass_selection": "thresholds selected on calibration audio",
    })
    spec.save(path)
    print(path)


if __name__ == "__main__":
    build()
