"""Fit only glass on the original INT8 windows and the reviewed additions."""
import csv
import json
import sys
from collections import defaultdict, Counter
from pathlib import Path

import numpy as np
import torch

from rsed.audio import load_audio
from rsed.build import data
from rsed.build.recipe import STRIX_35
from rsed.build.training import window_labels, train_linear_head
from rsed.detector import Detector, bundle_path
from rsed.detector.features import FeatureLayout
from rsed.hazards.mixtures import event_bounds, SR

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "strix_full_audioset"))
from selected import TrainingView

OUT = Path("results/glass_retrain")
WIDE = Path("results/strix_full_audioset")
KEY = "glass_break"


def view(det):
    meta = json.loads((WIDE / "features.json").read_text())
    small = json.loads((det.bundle / "features.json").read_text())
    cols = np.r_[np.arange(215), [215 + meta["additional_audioset_classes"].index(k)
                                  for k in small["additional_audioset_classes"]]]
    layout = FeatureLayout.from_metadata(meta)
    assert np.array_equal(layout.scale[cols], det.layout.scale)
    assert np.array_equal(layout.zero_point[cols], det.layout.zero_point)
    return TrainingView(data.FeatureCache("strix", layout, WIDE/"cache"), cols)


def corrections(rows, recipe, y):
    """Map each positive window back through the original renderer crop to local WAV time."""
    hw = data._windows_of(data.TRAIN_MIX)
    labels, use = window_labels(hw, list(recipe.outputs))
    assert np.array_equal(labels[use, recipe.outputs.index(KEY)], y[:use.sum(), 0])
    spans = defaultdict(list)
    bounds = {}
    for r in rows:
        if r["fname"].startswith("FSD50K_"):
            assert r["split"] == "train"
            name = r["fname"][7:]
            spans[name].append((float(r["start"]), float(r["end"]), r["label"]))
            if name not in bounds:
                bounds[name] = event_bounds(load_audio(r["path"]))
    pos = np.flatnonzero(y[:, 0])
    assert len(pos) == 2145 and len(spans) == 232
    keep = np.ones(len(y), bool)
    changed = Counter()
    for i, j in zip(pos, np.flatnonzero(use)[pos]):
        k = hw.row[j]
        name = hw.rows[k].event_clip.split("/")[1]
        a, b = bounds[name]
        assert abs((b-a)/SR - (hw.offset[k]-hw.onset[k])) < .001
        start = float(hw.start_s[j])-float(hw.onset[k])+a/SR
        lo, hi = max(a/SR, start), min(b/SR, start+2)
        overlap = [(min(hi, end)-max(lo, begin), lab) for begin, end, lab in spans[name]]
        glass = max((v for v, lab in overlap if lab == KEY), default=0)
        if glass >= 0.2 - 1e-6:
            changed["retained"] += 1
        elif glass <= 1e-6 and max(v for v, _ in overlap) >= 0.2 - 1e-6:
            changed["relabeled"] += 1
            y[i] = 0
        else:
            # Unmarked portions and marginal glass overlaps are not confirmed negatives.
            changed["masked"] += 1
            keep[i] = False
    return keep, dict(changed)


def main():
    torch.set_num_threads(3)
    OUT.mkdir(parents=True, exist_ok=True)
    det = Detector.load(bundle_path("strix_3.6"))
    ref = det.heads["glass"]
    recipe = STRIX_35.head("main")
    base = recipe.training.build(view(det), recipe, None)
    x = np.asfortranarray(base.x)
    y = base.y[:, [recipe.outputs.index(KEY)]].copy()
    del base
    with (HERE/"segments.csv").open() as f:
        rows = list(csv.DictReader(f))
    report = {}

    def fit(arm, features, labels):
        h, stats = train_linear_head(np.asfortranarray(features), labels, [KEY], feature=ref.feature,
                                     weight_decays=recipe.weight_decays, device="cpu")
        h.save(OUT / f"{arm}.npz")
        report[arm] = stats
        print(arm, stats, flush=True)
        return h

    a = fit("A", x, y)
    diff = {k: float(np.max(np.abs(getattr(a, k)-getattr(ref, k)))) for k in ("mean", "std", "weight", "bias")}
    report["max_abs_delta"] = diff
    print(diff, flush=True)
    keep, report["corrections"] = corrections(rows, recipe, y)
    print(report["corrections"], flush=True)
    x, y = x[keep], y[keep]
    fit("B", x, y)
    with np.load(OUT/"extra.npz") as z:
        extra, ids = z["x"], z["ids"]
    assert all(rows[i]["split"] == "train" and not rows[i]["fname"].startswith("FSD50K_") for i in set(ids))
    print(Counter(rows[i]["label"] for i in ids))
    for arm, pos in (("C", True), ("D", False)):
        select = np.array([(rows[i]["label"] == KEY) == pos for i in ids])
        x = np.vstack([x, extra[select]])
        y = np.vstack([y, np.full((select.sum(), 1), int(pos), dtype=y.dtype)])
        fit(arm, x, y)
    (OUT/"training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
