"""Replay the SINS evaluation events at their original levels on distinct CochlScene Val clips."""
import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache

import numpy as np

from extract import OUT, SR, to_int16
from rsed.build import data
from rsed.build.splits import HOSPITAL_SCENES
from rsed.detector import Detector, bundle_path
from rsed.hazards.mixtures import EVENT_ROOTS, EventAudio, render
from rsed.reallife.run import int8_stream


@lru_cache
def resources():
    return Detector.load(bundle_path("strix_3.7_quiet")), EventAudio(EVENT_ROOTS)


def extract(row):
    quiet, audio = resources()
    y, start, end = render(row, audio)
    assert len(y) == 10 * SR
    outputs = int8_stream(quiet, to_int16(y), list(range(0, 9 * SR, SR)))
    return quiet.features(*outputs).x, start, end


def main():
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    with data.BACKGROUND_REVIEW.open() as f:
        blocked = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}
    val = data.manifest(data.VAL_STREAM).rows
    pool = [i for i, r in enumerate(val) if r.scene in HOSPITAL_SCENES and r.bg_key not in blocked]
    events = [r for part in (data.SINS_PARTS["home_mix"], "sins_test")
              for r in data._windows_of(part).rows if r.hazard in quiet.keys or r.hazard == "fireworks"]
    assert len(events) == 2275
    ids = np.random.default_rng(3801).choice(pool, len(events), replace=False)
    jobs = [replace(r, bg_key=val[i].bg_key, bg_path=val[i].bg_path, bg_offset=0.,
                    scene=val[i].scene, condition="cochl", split="val") for i, r in zip(ids, events)]
    with ProcessPoolExecutor(max_workers=5) as pool:
        result = []
        for item in pool.map(extract, jobs, chunksize=4):
            result.append(item)
            if len(result) % 250 == 0:
                print("Rendered", len(result), flush=True)
    x, starts, ends = zip(*result)
    assert np.stack(x).shape == (2275, 9, 223)
    np.savez(OUT / "component_mix.npz", x=np.vstack(x), onset=starts, offset=ends, indices=ids,
             ids=[r.mix_id for r in events], background=[r.bg_key for r in jobs])
    print("Finished", len(result))


if __name__ == "__main__":
    main()
