"""Cross-check reviewed DataSED intervals in their original continuous recordings."""
import csv
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from rsed.audio import load_audio, tile_starts, to_int16
from rsed.detector import Detector, bundle_path
from rsed.reallife.run import int8_stream
from rsed.recordings import SR

from replay import HERE, ROOT, reviewed


def main():
    det = Detector.load(bundle_path("strix_3.6"))
    candidates = {name: label for name, label, _, _ in reviewed()}
    events = defaultdict(list)
    with (ROOT / "manifest.csv").open() as f:
        for r in csv.DictReader(f):
            path = Path(r["path"])
            if path.parent == Path("review/datased"):
                events[r["recording"]].append((f"DataSED_{path.stem}", float(r["start_s"]), float(r["end_s"])))
    rows = []
    archive, = Path("data/glass_sources").glob("DataSED*.zip")
    with zipfile.ZipFile(archive) as z:
        files = {Path(m).name: m for m in z.namelist() if m.endswith(".wav")}
        for recording, intervals in events.items():
            with tempfile.TemporaryDirectory() as tmp:
                wav = Path(tmp) / recording
                wav.write_bytes(z.read(files[recording]))
                pcm = to_int16(load_audio(wav, SR))
            starts = tile_starts(len(pcm), 2 * SR, SR)
            f = det.features(*int8_stream(det, pcm, starts))
            t = np.array(starts) / SR
            glass = det.keys.index("glass_break")
            fires = {s: det.run(f, s).fired[:, glass] for s in det.spec.sites}
            overlap = {name: (t < b) & (t + 2 > a) for name, a, b in intervals}
            unique = np.sum(list(overlap.values()), axis=0) == 1
            for name, a, b in intervals:
                row = dict(clip=name, label=candidates[name], start=a, end=b)
                # No post-event grace. Ignore windows shared with another reviewed interval.
                valid = overlap[name] & unique & (t + 2 <= a + 5)
                row["eligible_windows"] = int(valid.sum())
                for site, mask in fires.items():
                    onset = mask & ~np.r_[False, mask[:-1]]
                    row[site + "_new_starts"] = " ".join(f"{v:.5f}" for v in t[onset & valid])
                    row[site + "_window_starts"] = " ".join(f"{v:.5f}" for v in t[mask & overlap[name]])
                    row[site + "_matched_starts"] = " ".join(f"{v:.5f}" for v in t[mask & valid])
                rows.append(row)
            print(recording, len(starts), len(rows), flush=True)
    with (HERE / "strix_3.6_context.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
