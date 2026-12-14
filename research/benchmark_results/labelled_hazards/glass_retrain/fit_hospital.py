"""Cross original/reviewed glass labels with four/all scenes on disjoint recording users."""
import argparse
import csv
import json
from collections import Counter

import numpy as np
import torch

from fit import HERE, KEY, OUT, STRIX_35, corrections, view
from rsed.build import data
from rsed.build.splits import HOSPITAL_DRAW, HOSPITAL_SCENES, is_calibration_user, user_of
from rsed.build.training import train_linear_head, window_labels
from rsed.detector import Detector, bundle_path

WORK = OUT / "hospital"
SEEDS = (0, 1, 2)
SCENES = ("four", "full")


def background_indices(stream, name):
    # The wide cache contains the seed-0 sample across all scenes and every four-scene window.
    pick = data.background_sample(len(stream.row))
    allowed = np.array([not is_calibration_user(user_of(r)) for r in stream.rows])
    full = pick[allowed[stream.row[pick]]]
    if name == "full":
        return full
    allowed &= np.array([r.scene in HOSPITAL_SCENES for r in stream.rows])
    pool = np.flatnonzero(allowed[stream.row])
    return np.sort(np.random.default_rng(0).choice(pool, len(full), replace=False))


def audit(stream, bg, pick, name):
    draw = set(json.loads((OUT.parent / "zero_shot_listener/hospital_draws.json").read_text())[HOSPITAL_DRAW])
    calibration = {user_of(r) for r in stream.rows if r.bg_key in draw}
    validation = {user_of(r) for r in data.manifest(data.VAL_STREAM).rows}
    assert calibration and not calibration & validation
    sample = data.background_sample(len(stream.row))
    overlap = sum(stream.rows[i].bg_key in draw for i in stream.row[sample])
    assert overlap == 21283
    users = set()
    counts = {}
    for part, indices in (("inserts", bg), ("background_windows", stream.row[pick])):
        users.update(user_of(stream.rows[i]) for i in indices)
        scenes = Counter(stream.rows[i].scene for i in indices)
        assert set(scenes) == set(HOSPITAL_SCENES) if name == "four" else len(scenes) == 13
        counts[part] = dict(sorted(scenes.items()))
    assert not any(map(is_calibration_user, users))
    assert not users & (calibration | validation)
    return dict(original_background_overlap=overlap, train_users=len(users), calibration_users=len(calibration),
                val_users=len(validation), training_users_in_calibration=len(users & calibration),
                training_users_in_val=len(users & validation), **counts)


def training_data(name, det, recipe):
    stream = data.manifest(data.TRAIN_STREAM)
    hw, cry = data._windows_of(data.TRAIN_MIX), data._windows_of("train")
    event = np.array([bool(r.hazard) for r in hw.rows])
    for part in (hw, cry):
        assert np.array_equal(part.row, np.repeat(np.arange(len(part.rows)), 9))
        assert np.array_equal(part.start_s, np.tile(np.arange(9), len(part.rows)))
    with np.load(WORK / f"events_{name}.npz") as z:
        x, bg = z["x"], z["bg"]
        assert z["ids"].tolist() == [r.mix_id for r in hw.rows + cry.rows if r.hazard]
        assert len(x) == 9 * len(bg) == 9 * len(set(bg)) == 9 * (event.sum() + len(cry.rows))
    pick = background_indices(stream, name)
    report = audit(stream, bg, pick, name)
    # Correct B in the original window order, then drop old background-only rows in both arms.
    labels, use = window_labels(hw, list(recipe.outputs))
    original = labels[use][:, [recipe.outputs.index(KEY)]]
    reviewed = original.copy()
    with (HERE / "segments.csv").open() as f:
        keep, changes = corrections(list(csv.DictReader(f)), recipe, reviewed)
    assert changes == dict(retained=1669, relabeled=425, masked=51)
    insert = event[hw.row]
    n = int(insert.sum())
    selected = insert[use]
    background = view(det).windows(data.TRAIN_STREAM, pick)
    features = np.vstack([x[:n][use[insert]], background, x[n:]])
    negatives = np.zeros((len(background) + len(x) - n, 1), np.uint8)
    a = np.vstack([original[selected], negatives])
    b = np.vstack([reviewed[selected], negatives])
    mask = np.r_[keep[selected], np.ones(len(negatives), bool)]
    assert len(features) == len(a) and a.sum() == 2145 and b[mask].sum() == 1669
    return {"A": (features, a), "B": (features[mask], b[mask])}, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenes", choices=SCENES)
    name = parser.parse_args().scenes
    torch.set_num_threads(3)
    det = Detector.load(bundle_path("strix_3.6"))
    recipe = STRIX_35.head("main")
    arms, report = training_data(name, det, recipe)
    print(report, flush=True)
    for label, (x, y) in arms.items():
        for seed in SEEDS:
            tag = f"{label}_{name}_{seed}"
            head, stats = train_linear_head(np.asfortranarray(x), y, [KEY], feature=det.heads["glass"].feature,
                                            weight_decays=recipe.weight_decays, device="cpu", seed=seed)
            head.save(WORK / f"{tag}.npz")
            report[label] = stats
            print(tag, stats, flush=True)
    (WORK / f"{name}.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
