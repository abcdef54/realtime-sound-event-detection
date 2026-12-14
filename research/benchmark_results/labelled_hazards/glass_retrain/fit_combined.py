"""Fit the Hospital hazard heads with disjoint backgrounds, with and without normal negatives."""
import argparse
import csv
import json

import numpy as np
import torch

from fit import HERE, KEY, OUT, STRIX_35, view
from fit_hospital import WORK as MIX, background_indices, training_data
from fit_separate import fit
from restore_pool import RESTORED, backgrounds
from rsed.build import data
from rsed.build.splits import HOSPITAL_SCENES, held, is_calibration_user, user_of
from rsed.build.training import window_labels
from rsed.detector import Detector, bundle_path
from rsed.detector.sources import with_context

WORK = OUT / "combined"


def load_mix(name, rows):
    with np.load(MIX / f"{name}.npz") as z:
        assert z["ids"].tolist() == [r.mix_id for r in rows]
        x, bg = z["x"], z["bg"]
    assert x.shape == (9 * len(rows), 221)
    return np.ascontiguousarray(x[:, :215]), bg


def main(restore=False):
    torch.set_num_threads(3)
    det = Detector.load(bundle_path("strix_3.6"))
    spec = STRIX_35.head("main")
    glass, report = training_data("full", det, spec)
    stream = data.manifest(data.TRAIN_STREAM)
    directory = RESTORED if restore else WORK
    shared = background_indices(stream, "full")
    if restore:
        full, added_shared, added_adult = backgrounds(stream, shared, report)
    with (HERE / "segments.csv").open() as f:
        rows = list(csv.DictReader(f))
    with np.load(OUT / "extra.npz") as z:
        x, ids = z["x"], z["ids"]
    assert all(rows[i]["split"] == "train" for i in ids)
    labels = np.array([rows[i]["label"] for i in ids])
    nx, ni = x[labels == "normal"], ids[labels == "normal"]
    assert len(nx) == 1502 and len(set(ni)) == 109
    assert not {rows[i]["recording"] for i in ni} & {r["recording"] for r in rows if r["split"] == "validation"}

    def train_pair(name, tx, ty, val=None):
        extra = with_context(nx[:, :215], ni, STRIX_35.head(name).context_windows)
        validation = (None, None)
        if val is not None:
            validation = tx[val], ty[val]
            tx, ty = tx[~val], ty[~val]
        for prefix, xx, yy in (("base", tx, ty), ("normal", np.vstack([tx, extra]),
                               np.vstack([ty, np.zeros((len(nx), ty.shape[1]), ty.dtype)]))):
            fit(det, name, f"{prefix}_{name}", xx, yy, validation, directory=directory)

    # The shared and baby heads use the same events and background sample as glass A.
    mix = data._windows_of(data.TRAIN_MIX)
    event = np.array([bool(r.hazard) for r in mix.rows])
    y, use = window_labels(mix, list(spec.outputs))
    tx, original = glass.pop("A")
    good = y[use & event[mix.row]]
    ty = np.zeros((len(tx), len(spec.outputs)), np.uint8)
    ty[:len(good)] = good
    assert np.array_equal(ty[:, [spec.outputs.index(KEY)]], original)
    tx = np.ascontiguousarray(tx[:, :215])
    if restore:
        old = tx[len(good):len(good)+len(shared)]
        np.testing.assert_array_equal(old, full.windows(data.TRAIN_STREAM, shared))
        tx = np.vstack([tx, full.windows(data.TRAIN_STREAM, added_shared)])
        ty = np.vstack([ty, np.zeros((len(added_shared), ty.shape[1]), ty.dtype)])
        shared = np.r_[shared, added_shared]
        assert len(tx) == 218419
    train_pair("main", tx, ty)

    baby = data._windows_of("baby_train")
    bx, baby_bg = load_mix("baby_train", baby.rows)
    by, keep = data.crying_labels(vars(baby))
    train_pair("baby_cry", np.vstack([tx, bx[keep]]),
               np.r_[np.zeros(len(tx), np.uint8), by[keep]][:, None])
    del tx, ty

    # Keep the selected B unchanged in the primary comparison. Also test giving
    # glass the same normal negatives, with and without N_all's extra shatters.
    if not restore:
        gx, gy = glass["B"]
        positives = x[labels == KEY]
        assert len(positives) == 720
        for tag, shatters in (("B_normal", positives[:0]), ("N_all", positives)):
            fit(det, "glass", tag, np.asfortranarray(np.vstack([gx, shatters, nx])),
                np.vstack([gy, np.ones((len(shatters), 1), np.uint8), np.zeros((len(nx), 1), np.uint8)]),
                directory=directory)
        del gx, gy
    del glass

    # The adult head standardizes on its internal training fold, then refits
    # including the internal hold-out. Assign folds using the new background users.
    cry, laugh = data._windows_of("train"), data._windows_of("laughter_train")
    events = [r for r in mix.rows if r.hazard]
    features, bg = load_mix("events_full", events + cry.rows)
    lx, laugh_bg = load_mix("laughter_train", laugh.rows)
    boundary = len(events)
    review = data.reviewed_crying_clips()
    clean = np.array([not is_calibration_user(user_of(r)) and r.scene in HOSPITAL_SCENES for r in stream.rows])
    pick = np.flatnonzero(clean[stream.row])
    bx = view(det).windows(data.TRAIN_STREAM, pick)[:, :215]
    if restore:
        np.testing.assert_array_equal(bx, full.windows(data.TRAIN_STREAM, pick))
        pick = np.r_[pick, added_adult]
        bx = np.vstack([bx, full.windows(data.TRAIN_STREAM, added_adult)])
    cy, ck = data.crying_labels(vars(cry))
    blocks = []

    def add(x, row, users, rows=None, y=None, keep=slice(None)):
        val = np.array([held(user_of(stream.rows[j])) or (rows is not None and held(rows[i].event_clip))
                        for i, j in enumerate(users)])
        if y is None:
            y = np.zeros(len(x), np.uint8)
        context = with_context(x, row, STRIX_35.head("adult_cry").context_windows)
        blocks.append((context[keep], y[keep], val[row[keep]]))

    add(features[9*boundary:], cry.row, bg[boundary:], cry.rows, cy, ck)
    add(lx, laugh.row, laugh_bg, laugh.rows)
    event_row = np.repeat(np.arange(boundary), 9)
    add(features[:9*boundary], event_row, bg[:boundary], events,
        keep=np.array([r.event_clip not in review for r in events])[event_row])
    add(bx, stream.row[pick], np.arange(len(stream.rows)))
    xx, yy, vv = [np.concatenate(arrays) for arrays in zip(*blocks)]
    assert yy.sum() == 4762 and vv.any()

    # Audit all CochlScene backgrounds used by the learned hazard heads and N1.
    inserts = np.r_[bg, baby_bg, laugh_bg]
    assert len(inserts) == len(set(inserts)) == 7070
    with np.load(OUT / "normal_head/pairs.npz") as z:
        normal_keys = set(z["cochl"])
    normal_bg = [i for i, r in enumerate(stream.rows) if r.bg_key in normal_keys]
    assert len(normal_bg) == 751
    all_bg = np.r_[inserts, stream.row[pick], stream.row[shared], normal_bg]
    users = {user_of(stream.rows[i]) for i in all_bg}
    assert not any(map(is_calibration_user, users))
    assert not users & {user_of(r) for r in data.manifest(data.VAL_STREAM).rows}
    report.update(train_users=len(users), baby_rows=len(baby_bg), laughter_rows=len(laugh_bg),
                  adult_background_windows=len(pick), normal_intervals=len(set(ni)), normal_windows=len(nx))
    print(report, flush=True)
    train_pair("adult_cry", xx, yy[:, None], vv)
    (directory / "split.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--restore", action="store_true", help="Restore pre-split training sizes with real backgrounds")
    main(parser.parse_args().restore)
