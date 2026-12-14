"""Supplement the disjoint 13-scene mixtures with baby crying and laughter."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from hospital_mix import WORK, run
from rsed.build import data
from rsed.build.splits import is_calibration_user, user_of


def main():
    stream = data.manifest(data.TRAIN_STREAM)
    with np.load(WORK / "events_full.npz") as z:
        used = set(z["bg"])
    pool = [i for i, r in enumerate(stream.rows) if i not in used and not is_calibration_user(user_of(r))]
    rng = np.random.default_rng(3616)
    rng.shuffle(pool)
    with ProcessPoolExecutor(max_workers=6) as workers:
        for name in ("baby_train", "laughter_train"):
            hw = data._windows_of(name)
            bg = [pool.pop() for r in hw.rows]
            jobs = [(r, stream.rows[j], hw.onset[i], hw.offset[i]) for i, (r, j) in enumerate(zip(hw.rows, bg))]
            xs = []
            for x in workers.map(run, jobs, chunksize=3):
                xs.append(x)
                if len(xs) % 250 == 0:
                    print(name, len(xs), flush=True)
            assert np.stack(xs).shape == (len(bg), 9, 221)
            np.savez(WORK / f"{name}.npz", x=np.vstack(xs), ids=[r.mix_id for r in hw.rows], bg=bg)
            print(name, "done", flush=True)


if __name__ == "__main__":
    main()
