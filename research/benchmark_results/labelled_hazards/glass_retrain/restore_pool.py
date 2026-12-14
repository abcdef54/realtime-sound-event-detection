"""Complete the matched training sets using the full 215-column CochlScene Train cache."""
from collections import Counter

import numpy as np

from fit import OUT, STRIX_35
from fit_hospital import WORK as MIX
from rsed.build import data
from rsed.build.splits import HOSPITAL_SCENES, is_calibration_user, user_of
from rsed.detector.features import FeatureLayout

RESTORED = OUT / "restored"


def backgrounds(stream, main, report):
    layout = FeatureLayout.load(STRIX_35.feature_metadata)
    cache = data.FeatureCache(STRIX_35.features_key, layout, STRIX_35.window_features)
    with np.load(cache.file(data.TRAIN_STREAM)) as z:
        assert str(z["manifest_sha256"]) == stream.meta["manifest_sha256"]
        assert np.array_equal(z["windows"], np.arange(len(stream.row)))
    assert layout.width == 215
    assert np.array_equal(stream.row, np.repeat(np.arange(len(stream.rows)), 9))
    blocked = data.background_hazard_clips()
    with np.load(OUT / "normal_head/pairs.npz") as z:
        blocked.update(z["cochl"])
    eligible = np.array([not is_calibration_user(user_of(r)) for r in stream.rows])
    report["eligible_windows"] = int(eligible[stream.row].sum())
    available = eligible & np.array([r.bg_key not in blocked for r in stream.rows])
    for part in ("events_full", "baby_train", "laughter_train"):
        with np.load(MIX / f"{part}.npz") as z:
            available[z["bg"]] = False

    rng = np.random.default_rng(3617)
    hospital = np.array([r.scene in HOSPITAL_SCENES for r in stream.rows])
    adult = np.flatnonzero((hospital & eligible)[stream.row])
    pool = np.ones(len(stream.row), bool)
    pool[main] = False
    # Original background-only rows (3,828 x 9) plus the 150k stream sample.
    shared_target = 3828 * 9 + data.N_BACKGROUND
    extra = np.sort(rng.choice(np.flatnonzero(available[stream.row] & pool), shared_target - len(main),
                               replace=False))
    # Preserve two-window adult context by adding whole 10 s clips in chronological order.
    count, remainder = divmod(3828 * 9 + int(hospital.sum()) * 9 - len(adult), 9)
    assert remainder == 0
    selected = rng.choice(np.flatnonzero(available & ~hospital), count, replace=False)
    more = np.flatnonzero(np.isin(stream.row, selected))
    for tag, old, new in (("shared", main, extra), ("adult", adult, more)):
        both = np.r_[old, new]
        assert len(np.unique(both)) == len(both)
        assert available[stream.row[new]].all()
        report[tag] = dict(original=len(old), added=len(new), total=len(both),
                           added_by_scene=dict(sorted(Counter(stream.rows[i].scene for i in stream.row[new]).items())))
    print("Background counts", report["shared"], report["adult"], flush=True)
    return cache, extra, more
