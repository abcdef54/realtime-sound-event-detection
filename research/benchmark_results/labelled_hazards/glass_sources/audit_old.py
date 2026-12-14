"""Reconcile actual glass supervision with human review, then replay the original WAVs."""
import csv
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf

from replay import HERE
from rsed.audio import tile_starts, to_int16
from rsed.build import data
from rsed.build.recipe import STRIX_35
from rsed.build.training import window_labels
from rsed.detector import Detector, bundle_path
from rsed.hazards.mixtures import EventAudio, HazardWindows
from rsed.reallife.run import int8_stream
from rsed.recordings import SR
from rsed.review.training_clips import FSD, review_csv

WAV = Path("data/glass_review/fsd50k_train")


def main():
    hw = HazardWindows.load(data.window_table(data.TRAIN_MIX))
    keys = list(STRIX_35.head("main").outputs)
    y, use = window_labels(hw, keys)
    positives = Counter(hw.rows[i].event_ref for i in hw.row[use & (y[:, keys.index("glass_break")] == 1)])
    refs = {r.event_clip.split("/")[1]: r.event_ref for r in hw.rows if r.hazard == "glass_break"}
    with review_csv("glass_break").open() as f:
        labels = {r["fname"]: r["label"] for r in csv.DictReader(f)}
    assert refs.keys() == labels.keys()
    det = Detector.load(bundle_path("strix_3.6"))
    events = EventAudio({"fsd50k": FSD})
    WAV.mkdir(exist_ok=True, parents=True)
    rows = []
    for name, ref in refs.items():
        audio = events.load("fsd50k", ref)
        sf.write(WAV / f"{name}.wav", audio, SR, subtype="FLOAT")
        starts = tile_starts(len(audio), 2 * SR, SR)
        features = det.features(*int8_stream(det, to_int16(audio), starts))
        row = dict(fname=name, label=labels[name], positive_windows=positives[ref])
        for site in ("home", "hospital"):
            d = det.run(features, site)
            fired = np.flatnonzero(d.fired[:, d.keys.index("glass_break")])
            row[site + "_glass_ends"] = " ".join(str(starts[i] / SR + 2) for i in fired)
        rows.append(row)
    with (HERE / "fsd50k_audit.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
