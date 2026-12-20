"""Both profiles of Strix 4.0 on int16 audio, as the app and the board receive it. Run from the repository root.

The rows, the rendering and the counting are those of measure.py. Only the input changes: the rendered audio is rounded
to int16 and goes through `int8_stream`, the function that the app uses, with the spectrum in C. Before the run, a few
rows of each set are extracted as measure.py had them and must give its cached features, so the rendering is the same.
Those features used the PyTorch spectrum on float audio, or on int16 audio for the CochlScene Val mixtures.
"""
import csv
import json
import multiprocessing
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from measure import HAZARDS, HERE, REVIEW, recall  # noqa: F401  (HAZARDS also sets the import path)
from components import mixtures
from evaluate import HOSPITAL_DRAW
from fit import view
from quiet_transfer import EXTRA, extra_background

from rsed.adapters.features import feature_models, int8_stream
from rsed.audio import tile_starts, to_int16
from rsed.build import data
from rsed.build.splits import HOSPITAL_SCENES
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.hazards.mixtures import EVENT_ROOTS, EventAudio, MixRow, band_limit, render

SR = 32000
OUT = Path("results/strix_4.0_int16")
WORKERS = int(sys.argv[1]) if len(sys.argv) > 1 else 6
STATE = {}


def setup():
    import torch
    torch.set_num_threads(1)
    STATE.update(det=Detector.load(bundle_path("strix_4.0")), events=EventAudio(EVENT_ROOTS))


def work(job):
    """(main, extra, onset, offset) of one row as the app sees it, or with the PyTorch spectrum for the check."""
    row, eight_k, check = job
    y, onset, offset = render(row, STATE["events"])
    y = band_limit(y) if eight_k else y
    starts = tile_starts(len(y), 2 * SR, SR)
    if check:
        y = to_int16(y).astype(np.float32) / 32768 if check == "int16" else y
        main, extra = feature_models(STATE["det"])[0].segments(np.stack([y[s:s + 2 * SR] for s in starts]))
    else:
        main, extra = int8_stream(STATE["det"], to_int16(y), starts)
    return main, extra, onset, offset


def extract(pool, det, name, rows, eight_k, reference, reference_audio="float", unfiltered=False):
    """Features of every row, kept in OUT. `reference` holds the features that measure.py used."""
    path = OUT / f"{name}.npz"
    count = len(reference) // len(rows)
    pick = np.linspace(0, len(rows) - 1, 6, dtype=int)
    for i, (m, e, _, _) in zip(pick, pool.map(work, [(rows[i], eight_k, reference_audio) for i in pick])):
        np.testing.assert_array_equal(det.features(m, e).x, reference[i * count:(i + 1) * count], err_msg=f"{name} {i}")
    if not path.exists():
        main, extra, onset, offset = zip(*pool.map(work, [(r, eight_k and not unfiltered, None) for r in rows], chunksize=4))
        assert {len(m) for m in main} == {count}
        np.savez(path, main=np.concatenate(main), extra=np.concatenate(extra), onset=onset, offset=offset,
                 bg=[r.bg_key for r in rows])
    with np.load(path) as z:
        assert z["bg"].tolist() == [r.bg_key for r in rows]
        row = np.repeat(np.arange(len(rows)), count)
        x = det.features(z["main"], z["extra"], row).x
        windows = SimpleNamespace(rows=rows, row=row, start_s=np.tile(np.arange(count), len(rows)),
                                  onset=z["onset"], offset=z["offset"])
    print(f"{name}: {len(rows)} rows, {len(row)} windows, {np.mean(x == reference):.1%} of the values unchanged",
          flush=True)
    return x, windows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    det = Detector.load(bundle_path("strix_4.0"))
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    cache = view(quiet)
    with REVIEW.open(encoding="utf-8") as f:
        unclear = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}
    val = data.manifest(data.VAL_STREAM).rows
    windows, mixed, idx = mixtures(cache, det.keys, val)

    def part(name, keep=lambda r: True):
        m = data.manifest(name)
        use = np.array([keep(r) for r in m.rows])
        x = cache.windows(name)[:, :221] if use.all() else cache.windows(name, np.flatnonzero(use[m.row]))[:, :221]
        return [r for r, k in zip(m.rows, use) if k], x

    draw = set(json.loads(Path("results/zero_shot_listener/hospital_draws.json").read_text())[HOSPITAL_DRAW])
    with np.load(EXTRA / "extra_background.npz") as z:
        extra_rows = [MixRow(**r) for r in json.loads(str(z["rows_json"]))]
    test_mix = "cochl_full_test_mix_w2_h1_hospital"
    merged = set(det.keys) | {"fireworks"}
    backgrounds = {
        "sins_test": (*part(data.SINS_PARTS["home_bg"]), True),
        "sins_extra": (extra_rows, extra_background(quiet)[0][:, :221], True),
        "cochlscene_val_screened": (*part(data.VAL_STREAM, lambda r: r.scene in HOSPITAL_SCENES
                                          and r.bg_key not in unclear), False),
        "cochlscene_test": (*part("cochl_full_test_stream_w2_h1_hospital"), False),
        "calibration_home": (*part(data.SINS_PARTS["home_cal"]), True),
        "calibration_hospital": (*part(data.TRAIN_STREAM, lambda r: r.bg_key in draw), False)}
    val_rows = [replace(r, bg_key=val[i].bg_key, bg_path=val[i].bg_path, bg_offset=0., scene=val[i].scene,
                        condition="cochl", split="val") for i, r in zip(idx, windows.rows)]
    hw = data._windows_of(test_mix)
    use = np.array([r.hazard in merged for r in hw.rows])
    test_rows = [r for r, k in zip(hw.rows, use) if k]
    events = {"sins_test": (windows.rows, mixed["home"][:, :221], True),
              "cochlscene_val": (val_rows, mixed["hospital"][:, :221], False),
              "cochlscene_test": (test_rows, cache.windows(test_mix)[use[hw.row]][:, :221], False)}

    before = json.loads((HERE / "results.json").read_text())
    result = {site: {"background": {}, "mixtures": {}} for site in ("home", "hospital")}
    with ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("spawn"), initializer=setup) as pool:
        for name, (rows, reference, eight_k) in events.items():
            x, w = extract(pool, det, f"mix_{name}", rows, eight_k, reference,
                           "int16" if name == "cochlscene_val" else "float")
            for site in result:
                result[site]["mixtures"][name] = recall(det, w, det.run(Features(det.layout, x, w.row), site).fired)
        for name, (rows, reference, eight_k) in backgrounds.items():
            x, w = extract(pool, det, f"background_{name}", rows, eight_k, reference)
            for site in result:
                hours = before[site]["background"][name]["hours"]  # the same recordings
                alerts = int(det.run(Features(det.layout, x, w.row), site).onset.sum())
                result[site]["background"][name] = {"hours": hours, "alerts": alerts,
                                                    "per_hour": round(alerts / hours, 2)}
        # SINS is 16 kHz audio. measure.py still passes it through the 8 kHz filter of the mixtures, the app does not.
        for name in ("sins_test", "sins_extra"):
            rows, reference, eight_k = backgrounds[name]
            x, w = extract(pool, det, f"background_{name}_unfiltered", rows, eight_k, reference, unfiltered=True)
            for site in result:
                hours = before[site]["background"][name]["hours"]
                alerts = int(det.run(Features(det.layout, x, w.row), site).onset.sum())
                result[site]["background"][f"{name}_unfiltered"] = {"hours": hours, "alerts": alerts,
                                                                    "per_hour": round(alerts / hours, 2)}
    (HERE / "results_int16.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
