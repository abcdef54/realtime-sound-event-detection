"""Run the frozen Strix 3.6 on reviewed glass candidates, resetting history per clip."""
import csv
from collections import Counter
from pathlib import Path

import numpy as np

from rsed.audio import load_audio, tile_starts, to_int16
from rsed.detector import Detector, bundle_path
from rsed.reallife.run import int8_stream
from rsed.recordings import SR

HERE = Path(__file__).resolve().parent
ROOT = Path("data/glass_review")
REVIEWS = Path("src/rsed/metadata/glass_candidates_review.csv")
# The reviewer limited the normal verdict to an initial interval in these clips.
NORMAL_END = {"FSDKaggle2019_20cf9968": 10, "FSDKaggle2019_23c1e666": 11, "FSDKaggle2019_3056405a": 10}


def reviewed():
    # Reproduce the run without requiring the reviewer's private notes.
    if not REVIEWS.exists():
        with (HERE / "strix_3.6_clips.csv").open() as f:
            for row in csv.DictReader(f):
                name = row["clip"]
                source, stem = name.split("_", 1)
                folder = {"DataSED": "datased", "FSDKaggle2019": "train_noisy"}[source]
                yield name, row["label"], row["recording"], ROOT / "review" / folder / (stem + ".wav")
        return
    with REVIEWS.open() as f:
        rows = list(csv.DictReader(f))
    labels = {r["fname"]: r["label"] for r in rows}
    if len(labels) != len(rows) or Counter(labels.values()) != dict(glass_break=87, negative=63, normal=136, drop=134):
        raise ValueError("Expected the completed December glass review")
    with (ROOT / "manifest.csv").open() as f:
        for item in csv.DictReader(f):
            path = Path(item["path"])
            if path.parts[0] != "review":
                continue
            source = "DataSED" if path.parent.name == "datased" else "FSDKaggle2019"
            name = f"{source}_{path.stem}"
            label = labels.pop(name)
            if label != "drop":
                yield name, label, item["recording"], ROOT / path
    if labels:
        raise ValueError("Unmatched verdicts")


def evaluate(det, pcm):
    # Reuse identical windows across the file replay and two alignment checks.
    win, hop = 2 * SR, SR
    grids = {"file": tile_starts(len(pcm), win, hop),
             "padded": list(range(-hop, len(pcm), hop)),
             "shifted": list(range(-hop - hop // 2, len(pcm), hop))}
    starts = sorted(set().union(*grids.values()))
    main, extra = int8_stream(det, np.pad(pcm, (win, 0)), [s + win for s in starts])
    result = {}
    for grid, times in grids.items():
        idx = np.searchsorted(starts, times)
        features = det.features(main[idx], extra[idx])
        for site in det.spec.sites:
            d = det.run(features, site)
            fired = {key: [round((times[i] + win) / SR, 5) for i in np.flatnonzero(d.fired[:, j])]
                     for j, key in enumerate(d.keys) if d.fired[:, j].any()}
            glass = d.keys.index("glass_break")
            result[site, grid] = (fired, float(d.scores[:, glass].max()), bool(d.primary[:, glass].any()))
    return result, len(starts)


def main():
    det = Detector.load(bundle_path("strix_3.6"))
    out, count = [], 0
    for i, (name, label, recording, path) in enumerate(reviewed(), 1):
        pcm = to_int16(load_audio(path, SR))
        if name in NORMAL_END:
            pcm = pcm[:NORMAL_END[name] * SR]
        result, n = evaluate(det, pcm)
        count += n
        row = dict(clip=name, label=label, recording=recording, seconds=round(len(pcm) / SR, 5))
        for (site, grid), (fired, peak, primary) in result.items():
            key = f"{site}_{grid}"
            row[key] = " ".join(f"{k}@{v[0]}" for k, v in fired.items())
            if grid == "file":
                row[f"{site}_glass_ends"] = " ".join(map(str, fired.get("glass_break", [])))
                row[f"{site}_glass_primary"] = int(primary)
                row[f"{site}_glass_peak"] = round(peak, 7)
        out.append(row)
        if i % 25 == 0:
            print(i, count)
    print(len(out), count)
    with (HERE / "strix_3.6_clips.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)


if __name__ == "__main__":
    main()
