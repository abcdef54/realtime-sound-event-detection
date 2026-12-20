"""Run both profiles of Strix 4.0 on quiet and crowded audio. Run from the repository root."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
HAZARDS = HERE.parents[1]
REVIEW = HERE.parents[4] / "src/rsed/metadata/background_review.csv"
sys.path[:0] = [str(HAZARDS / name) for name in ("glass_retrain", "strix_full_audioset", "strix_3.8")]

from components import mixtures  # noqa: E402
from evaluate import background  # noqa: E402
from fit import view  # noqa: E402
from quiet_transfer import extra_background  # noqa: E402

from rsed.build import data  # noqa: E402
from rsed.detector import Detector, bundle_path  # noqa: E402
from rsed.detector.features import Features  # noqa: E402
from rsed.reallife.evaluate import LAG_S, MAX_DELAY_S  # noqa: E402

LEVELS = {"loud": (20, 30), "medium": (6, 10, 12), "0 dB": (0,)}


def features(det, x, row):
    return Features(det.layout, np.ascontiguousarray(x[:, :221]), row)


def recall(det, windows, fired):
    """Events found with the exact class or any class, within five seconds or at any time."""
    labels = np.array(["explosion" if r.hazard == "fireworks" else r.hazard for r in windows.rows])
    used = np.isin(labels, det.keys)
    own = np.array([det.keys.index(k) if k in det.keys else 0 for k in labels])[windows.row]
    delay = windows.start_s + 2 - windows.onset[windows.row]
    touch = (delay > 0) & (windows.start_s < windows.offset[windows.row] + LAG_S) & used[windows.row]
    level = np.array([r.ebr for r in windows.rows])
    out = {"events": int(used.sum())}
    masks = {"class_aware": fired[np.arange(len(fired)), own], "class_agnostic": fired.any(1)}
    for name, hit in masks.items():
        for limit, late in (("at_5s", MAX_DELAY_S), ("any", np.inf)):
            found = np.unique(windows.row[touch & hit & (delay <= late)])
            out[f"{name}_{limit}"] = len(found)
            if name == "class_aware" and limit == "at_5s":
                out["by_level"] = {k: {"events": int((used & np.isin(level, v)).sum()),
                                       "class_aware_at_5s": int(np.isin(level[found], v).sum())}
                                   for k, v in LEVELS.items()}
    return out


def main():
    with REVIEW.open(encoding="utf-8") as f:
        review = list(csv.DictReader(f))
    hazards = {r["bg_key"] for r in review if r["result"] == "hazard"}
    unclear = {r["bg_key"] for r in review if r["result"] != "none"}
    data.background_hazard_clips = lambda *_: hazards  # the list that the release used
    det = Detector.load(bundle_path("strix_4.0"))
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    cache = view(quiet)
    val = data.manifest(data.VAL_STREAM).rows
    windows, mixed, _ = mixtures(cache, det.keys, val)

    backgrounds = {"sins_test": background(cache, "home", False), "sins_extra": extra_background(quiet)}
    x, row, _ = background(cache, "hospital", False)
    keep = np.array([r.bg_key not in unclear for r in val])[row]
    backgrounds["cochlscene_val_screened"] = x[keep], row[keep], keep.sum() / 3240  # 10 s clips give 9 windows
    part = "cochl_full_test_stream_w2_h1_hospital"
    stream = data.manifest(part)
    end = np.zeros(len(stream.rows))
    np.maximum.at(end, stream.row, stream.start_s + 2)
    backgrounds["cochlscene_test"] = cache.windows(part), stream.row, end.sum() / 3600
    backgrounds["calibration_home"] = background(cache, "home", True)
    backgrounds["calibration_hospital"] = background(cache, "hospital", True)
    part = "cochl_full_test_mix_w2_h1_hospital"
    events = {"sins_test": (mixed["home"], windows), "cochlscene_val": (mixed["hospital"], windows),
              "cochlscene_test": (cache.windows(part), data._windows_of(part))}

    result = {}
    for site in ("home", "hospital"):
        result[site] = {"background": {}, "mixtures": {}}
        for name, (x, row, hours) in backgrounds.items():
            alerts = int(det.run(features(det, x, row), site).onset.sum())
            result[site]["background"][name] = {"hours": round(float(hours), 2), "alerts": alerts,
                                                "per_hour": round(alerts / float(hours), 2)}
        for name, (x, w) in events.items():
            result[site]["mixtures"][name] = recall(det, w, det.run(features(det, x, w.row), site).fired)
    (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
