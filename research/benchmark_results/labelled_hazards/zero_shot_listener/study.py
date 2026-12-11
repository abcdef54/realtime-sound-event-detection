"""Zero-shot AudioSet taggers as hazard detectors: does a stronger listener separate our hazards better?

No training. Each tagger's own AudioSet logits score the eight Strix hazards through a fixed class mapping (the
primary AudioSet classes of rsed.hazards.classes; explosion merges fireworks as in Strix). Every tagger gets the same
decision layer: one threshold per hazard under a false-alarm budget plus a k-of-n rule, without the evidence
fallback, early alerts or relabelling.

    extract   render the windows of every part once and cache the FP32 logits of all taggers
    real      the same for the real recordings
    analyse   choose rules on development data, calibrate, test, and write results.json

Data: development on CochlScene Train and SINS tune; tests on CochlScene Val and Test, SINS Test and the real
recordings (the most important test).
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from rsed.build import data
from rsed.build.sites import HOSPITAL
from rsed.build.system import Scored
from rsed.hazards.mixtures import EVENT_ROOTS, HazardWindows, MixRow

HERE = Path(__file__).resolve().parent
WORK = Path("results/zero_shot_listener")
TAGGERS = ("mn01", "mn04", "mn10", "dymn20")
KEYS = ("explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "dog_bark", "adult_cry")
LABEL_MAP = {"fireworks": "explosion"}
COCHL_TEST_MIX = "cochl_full_test_mix_w2_h1_hospital"
COCHL_TEST_STREAM = "cochl_full_test_stream_w2_h1_hospital"

# name: (kind, source part). kind "table": a rendered dataset part in cache/v6; "crying": results/adult_cry.
PARTS = {
    "home_cal": ("table", data.SINS_PARTS["home_cal"]),
    "home_bg": ("table", data.SINS_PARTS["home_bg"]),
    "home_mix": ("table", data.SINS_PARTS["home_mix"]),
    "home_cry": ("crying", "sins_test"),
    "hosp_cal": ("table", data.TRAIN_STREAM),
    "hosp_val": ("table", data.VAL_STREAM),
    "dev_mix": ("table", data.TRAIN_MIX),
    "dev_baby": ("crying", "baby_train"),
    "dev_cry": ("crying", "train"),
    "test_bg": ("table", COCHL_TEST_STREAM),
    "test_mix": ("table", COCHL_TEST_MIX),
    "test_cry": ("crying", "cochl_test"),
}


def save_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1, allow_nan=False) + "\n")


# ---------------------------------------------------------------------------------------------- source windows
def source_windows(name: str) -> tuple[HazardWindows, bool]:
    """The window table of a part, without logits, and whether it is band-limited to 8 kHz."""
    kind, part = PARTS[name]
    if kind == "crying":
        rows = json.loads((data.CRYING / f"{part}_rows.json").read_text())
        with np.load(data.CRYING / f"{part}.npz") as z:
            row, start, onset, offset = (z[k] for k in ("row", "start_s", "onset", "offset"))
        hw = HazardWindows(np.zeros((len(row), 0), np.float16), row, start, onset, offset,
                           [MixRow(**r) for r in rows], {"window_seconds": 2.0, "hop_seconds": 1.0, "part": part})
        return hw, part in data.EIGHT_K_PARTS
    with np.load(data.window_table(part), allow_pickle=False) as z:
        meta = json.loads(str(z["meta_json"]))
        hw = HazardWindows(np.zeros((len(z["row"]), 0), np.float16), z["row"], z["start_s"], z["onset"], z["offset"],
                           [MixRow(**r) for r in json.loads(str(z["rows_json"]))], {**meta, "part": part})
    return hw, meta["bandwidth"] == "8k"


def hazard_of(row: MixRow) -> str:
    return LABEL_MAP.get(row.hazard, row.hazard)


def hospital_draws() -> list[list[str]]:
    """The background keys of the five 24 h hospital-like calibration draws, drawn exactly as the build does."""
    hw, _ = source_windows("hosp_cal")
    from rsed.build.splits import is_calibration_user, user_of
    keep = np.array([r.scene in HOSPITAL.scenes and is_calibration_user(user_of(r)) for r in hw.rows])
    draws = HOSPITAL._draws(Scored(hw.select_rows(keep), {}))
    return [[r.bg_key for r in d.hw.rows] for d in draws]


def selected_rows(name: str, hw: HazardWindows) -> np.ndarray:
    """(N,) bool: the rows of a part this study reads."""
    if name == "hosp_cal":
        path = WORK / "hospital_draws.json"
        if not path.exists():
            save_json(path, hospital_draws())
        wanted = {k for d in json.loads(path.read_text()) for k in d}
        return np.array([r.bg_key in wanted for r in hw.rows])
    if name == "hosp_val":
        bad = data.background_hazard_clips(data.BACKGROUND_REVIEW)
        return np.array([r.scene in HOSPITAL.scenes and r.bg_key not in bad for r in hw.rows])
    if name in ("home_mix", "dev_mix", "test_mix", "home_cry", "dev_baby", "dev_cry", "test_cry"):
        return np.array([hazard_of(r) in KEYS for r in hw.rows])
    return np.ones(len(hw.rows), bool)


# ---------------------------------------------------------------------------------------------- extraction
def tagger_file(tagger: str, name: str) -> Path:
    return WORK / tagger / f"{name}.npz"


def load_taggers(names=TAGGERS):
    from rsed.taggers import load_tagger
    return [load_tagger(n, "cuda", None, "fp32") for n in names]


def extract_part(name: str, taggers: list, workers: int, limit: int | None = None) -> dict:
    """Renders the part's selected rows once, runs every tagger and checks the windows against the part's table."""
    from rsed.hazards.mixtures import extract
    hw, eight_k = source_windows(name)
    keep = selected_rows(name, hw)
    if limit is not None:
        keep &= np.cumsum(keep) <= limit
    ref = hw.select_rows(keep)
    t0 = time.time()
    bw = "8k" if eight_k else "full"
    out = extract(taggers, ref.rows, EVENT_ROOTS, bandwidths=[bw], window_seconds=2.0, hop_seconds=1.0,
                  batch_size=8, max_windows=256, num_workers=workers, progress=True,
                  extra_meta={"part": hw.meta["part"], "study_part": name})
    seconds = time.time() - t0
    report = dict(rows=len(ref.rows), windows=len(ref.row), seconds=round(seconds, 1))
    for t in taggers:
        got = out[(t.name, bw)]
        if got.meta["errors"]:
            raise RuntimeError(f"{name}: {len(got.meta['errors'])} rows failed to render: "
                               f"{list(got.meta['errors'].items())[:3]}")
        np.testing.assert_array_equal(got.row, ref.row, err_msg=f"{name}: window rows differ from the table")
        np.testing.assert_array_equal(got.start_s, ref.start_s, err_msg=f"{name}: window starts differ")
        np.testing.assert_allclose(got.onset, ref.onset, atol=2e-5, equal_nan=True, err_msg=f"{name}: onsets")
        np.testing.assert_allclose(got.offset, ref.offset, atol=2e-5, equal_nan=True, err_msg=f"{name}: offsets")
        if limit is None:
            got.save(tagger_file(t.name, name))
    if limit is None:
        report["mn04_parity"] = mn04_parity(name, keep, out.get(("mn04", bw)))
    return report


def mn04_parity(name: str, keep: np.ndarray, got: HazardWindows | None) -> dict | None:
    """Fresh MN04 logits against the MN04 FP32 logits cached when the part was first rendered."""
    if got is None:
        return None
    kind, part = PARTS[name]
    if kind == "crying":
        with np.load(data.CRYING / f"{part}.npz") as z:
            if z["audioset_fp32"].shape[1] != 527:
                return {"cached": f"audioset_fp32 has {z['audioset_fp32'].shape[1]} columns"}
            cached, row = z["audioset_fp32"], z["row"]
    else:
        with np.load(data.window_table(part), allow_pickle=False) as z:
            cached, row = z["logits"], z["row"]
    cached = cached[keep[row]].astype(np.float32)
    diff = np.abs(cached - got.logits.astype(np.float32))
    return dict(max_abs=float(diff.max()), mean_abs=float(diff.mean()),
                windows_over_0p05=int((diff.max(1) > 0.05).sum()))


def extract_real(taggers: list) -> dict:
    """FP32 logits of every 2 s window (hop 1 s) of the real recordings, int16 audio / 32768 as the detector reads it."""
    import torch
    from rsed.audio import tile_starts
    from rsed.recordings import RecordingStore
    store = RecordingStore.named()
    slugs = [s for s in store.slugs() if store.labels_of(s) is not None]
    logits = {t.name: [] for t in taggers}
    index = {}
    n = 0
    t0 = time.time()
    with torch.inference_mode():
        for slug in slugs:
            pcm = store.pcm(slug)
            starts = tile_starts(len(pcm), 64000, 32000)
            assert [s / 32000 for s in starts] == store.window_starts(slug, 2, 1)
            segs = np.zeros((len(starts), 64000), np.float32)
            for i, s in enumerate(starts):
                part = pcm[s:s + 64000]
                segs[i, :len(part)] = part.astype(np.float32) / 32768.0
            x = torch.from_numpy(segs).cuda()
            for t in taggers:
                logits[t.name].append(torch.cat([t.logits(x[k:k + 128]) for k in range(0, len(x), 128)])
                                      .float().cpu().numpy().astype(np.float16))
            index[slug] = [n, n + len(starts)]
            n += len(starts)
    for t in taggers:
        path = tagger_file(t.name, "real")
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, logits=np.concatenate(logits[t.name]), index=json.dumps(index))
    return dict(recordings=len(slugs), windows=n, seconds=round(time.time() - t0, 1))


def run_extract(parts: list[str], workers: int, limit: int | None) -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(4500)
    taggers = load_taggers()
    log_path = WORK / "extract_log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() and limit is None else {}
    for name in parts:
        if limit is None and all(tagger_file(t, name).exists() for t in TAGGERS):
            print(f"cached: {name}", flush=True)
            continue
        report = extract_part(name, taggers, workers, limit)
        print(name, report, flush=True)
        if limit is None:
            log[name] = report
            save_json(log_path, log)
        else:
            print(f"smoke {name}: {report['windows'] / report['seconds']:.1f} windows/s", flush=True)


def plan() -> None:
    """Rows and windows each part will extract."""
    total = 0
    for name in PARTS:
        hw, eight_k = source_windows(name)
        keep = selected_rows(name, hw)
        w = int(keep[hw.row].sum())
        total += w
        print(f"{name:10s} {PARTS[name][1]:40s} {'8k' if eight_k else 'full':4s} rows {int(keep.sum()):6d} "
              f"windows {w:7d}", flush=True)
    print(f"total windows {total}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=("plan", "extract", "real", "analyse"))
    p.add_argument("--parts", nargs="+", default=list(PARTS), choices=list(PARTS))
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--limit", type=int, default=None, help="smoke test: only the first n selected rows, nothing saved")
    args = p.parse_args()
    if args.phase == "plan":
        plan()
    elif args.phase == "extract":
        run_extract(args.parts, args.workers, args.limit)
    elif args.phase == "real":
        log_path = WORK / "extract_log.json"
        log = json.loads(log_path.read_text()) if log_path.exists() else {}
        log["real"] = extract_real(load_taggers())
        print(log["real"], flush=True)
        save_json(log_path, log)
    else:
        from analyse import analyse
        analyse()


if __name__ == "__main__":
    main()
