"""Isolate glass confusers and ordinary sounds, then test ordinary sounds across trainable outputs."""
import argparse
import csv
from dataclasses import replace

import numpy as np
import torch

from fit import HERE, KEY, OUT, STRIX_35, corrections, view
from rsed.build.training import train_linear_head
from rsed.detector import Detector, bundle_path
from rsed.detector.sources import with_context

WORK = OUT / "separate"


def fit(det, name, tag, x, y, validation=(None, None), *, directory=WORK):
    ref = det.heads[name]
    h, stats = train_linear_head(x, y, list(ref.keys), *validation, feature=ref.feature,
                                 weight_decays=(ref.meta["weight_decay"],), device="cpu")
    if name != "glass":
        # These heads in the 3.6 bundle ignore the last six features of each time step.
        idx = np.flatnonzero(np.arange(len(ref.mean)) % 221 < 215)
        assert len(idx) == len(h.mean)
        mean, std = np.zeros_like(ref.mean), np.ones_like(ref.std)
        weight = np.zeros_like(ref.weight)
        mean[idx], std[idx], weight[idx] = h.mean, h.std, h.weight
        h = replace(h, mean=mean, std=std, weight=weight)
    print(tag, stats, flush=True)
    h.save(directory / f"{tag}.npz")
    return h


def glass(det, base, rows, x, labels):
    recipe = STRIX_35.head("main")
    original = base.y[:, [recipe.outputs.index(KEY)]].copy()
    normal = labels == "normal"
    fit(det, "glass", "A_normal", np.asfortranarray(np.vstack([base.x, x[normal]])),
        np.vstack([original, np.zeros((normal.sum(), 1), original.dtype)]))
    keep, changes = corrections(rows, recipe, original)
    assert changes == dict(retained=1669, relabeled=425, masked=51)
    positive = labels == KEY
    cx = np.vstack([base.x[keep], x[positive]])
    cy = np.vstack([original[keep], np.ones((positive.sum(), 1), original.dtype)])
    for tag, select in (("H", labels == "negative"), ("N", normal)):
        fit(det, "glass", tag, np.asfortranarray(np.vstack([cx, x[select]])),
            np.vstack([cy, np.zeros((select.sum(), 1), cy.dtype)]))


def others(det, cache, base, x, ids, names):
    # Keep the shipped feature selection, fit order, weight decay and temporal boundaries.
    for name in names:
        spec = STRIX_35.head(name)
        batch = base if name == "main" else spec.training.build(cache, spec, lambda _: base)
        cols = np.arange(batch.x.shape[1]) % 221 < 215
        tx, ty = np.ascontiguousarray(batch.x[:, cols]), batch.y
        validation = (None, None)
        if spec.fit == "hold_out_ap":
            # The original recipe computes mean and std before the final train + validation refit.
            validation = tx[batch.val], ty[batch.val]
            tx, ty = tx[~batch.val], ty[~batch.val]
        baseline = fit(det, name, f"base_{name}", tx, ty, validation)
        ref = det.heads[name]
        print("baseline max delta", name, {k: float(abs(getattr(baseline, k) - getattr(ref, k)).max())
                                            for k in ("mean", "std", "weight", "bias")}, flush=True)
        for field in ("mean", "std", "weight", "bias"):
            np.testing.assert_allclose(getattr(baseline, field), getattr(ref, field), rtol=0, atol=1e-5)
        extra = with_context(x[:, :215], ids, spec.context_windows)
        fit(det, name, f"normal_{name}", np.vstack([tx, extra]),
            np.vstack([ty, np.zeros((len(extra), ty.shape[1]), ty.dtype)]), validation)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("part", choices=("glass", "others", "adult"))
    args = parser.parse_args()
    torch.set_num_threads(3)
    det = Detector.load(bundle_path("strix_3.6"))
    cache = view(det)
    recipe = STRIX_35.head("main")
    base = None if args.part == "adult" else recipe.training.build(cache, recipe, None)
    with (HERE / "segments.csv").open() as f:
        rows = list(csv.DictReader(f))
    with np.load(OUT / "extra.npz") as z:
        x, ids = z["x"], z["ids"]
    assert set(ids) == {i for i, r in enumerate(rows) if r["split"] == "train" and not r["fname"].startswith("FSD50K_")}
    labels = np.array([rows[i]["label"] for i in ids])
    normal = labels == "normal"
    assert len(set(ids[normal])) == 109 and normal.sum() == 1502
    if args.part == "glass":
        glass(det, base, rows, x, labels)
    else:
        names = ("adult_cry",) if args.part == "adult" else ("main", "baby_cry", "adult_cry")
        others(det, cache, base, x[normal], ids[normal], names)


if __name__ == "__main__":
    main()
