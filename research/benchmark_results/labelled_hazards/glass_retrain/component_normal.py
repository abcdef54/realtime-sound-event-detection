"""Extract the two extra 3.7 logits for the held-out ordinary intervals."""
import csv

import numpy as np

from extract import HERE, OUT, SR, segment, tile_starts, to_int16
from rsed.detector import Detector, bundle_path
from rsed.reallife.run import int8_stream


def main():
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    with (HERE / "segments.csv").open() as f:
        rows = list(csv.DictReader(f))
    with np.load(OUT / "normal.npz") as z:
        ids, original = z["row"], z["x"]
    assert len(np.unique(ids)) == 26
    blocks = []
    for i in np.unique(ids):
        assert rows[i]["split"] == "validation" and rows[i]["label"] == "normal"
        y = segment(rows[i])
        starts = tile_starts(len(y), 2 * SR, SR)
        x = quiet.features(*int8_stream(quiet, to_int16(y), starts)).x
        np.testing.assert_array_equal(x[:, :221], original[ids == i])
        blocks.append(x)
    x = np.vstack(blocks)
    np.testing.assert_array_equal(x[:, :221], original)
    np.savez(OUT / "component_normal.npz", x=x, row=ids)
    print("Verified ordinary windows", x.shape)


if __name__ == "__main__":
    main()
