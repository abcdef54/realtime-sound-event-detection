"""Re-render B's event rows on Train backgrounds outside Hospital calibration."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from extract import OUT, features
from rsed.build import data
from rsed.build.splits import HOSPITAL_SCENES, is_calibration_user, user_of
from rsed.hazards.mixtures import EVENT_ROOTS, EventAudio, render

WORK = OUT / "hospital"
EVENTS = EventAudio(EVENT_ROOTS)  # split ZIP opened lazily in each worker


def run(job):
    row, bg, start, end = job
    mix = replace(row, bg_key=bg.bg_key, bg_path=bg.bg_path, scene=bg.scene)
    y, a, b = render(mix, EVENTS)
    assert abs(a - start) < .001 and abs(b - end) < .001
    return features(y)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    stream = data.manifest(data.TRAIN_STREAM)
    inserts = [(r, hw.onset[i], hw.offset[i]) for part in (data.TRAIN_MIX, "train")
               for hw in [data._windows_of(part)] for i, r in enumerate(hw.rows) if r.hazard]
    assert len(inserts) == 4488
    clean = [i for i, r in enumerate(stream.rows) if not is_calibration_user(user_of(r))]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for name in ("four", "full"):
            choices = [i for i in clean if name == "full" or stream.rows[i].scene in HOSPITAL_SCENES]
            bg = np.random.default_rng(3614).choice(choices, size=len(inserts), replace=False)
            jobs = [(r, stream.rows[j], a, b) for (r, a, b), j in zip(inserts, bg)]
            xs = []
            for x in pool.map(run, jobs, chunksize=3):
                xs.append(x)
                if len(xs) % 250 == 0:
                    print(name, len(xs), flush=True)
            assert np.stack(xs).shape == (4488, 9, 221)
            np.savez(WORK / f"events_{name}.npz", x=np.vstack(xs), ids=[r.mix_id for r, _, _ in inserts], bg=bg)
            print(name, "done", flush=True)


if __name__ == "__main__":
    main()
