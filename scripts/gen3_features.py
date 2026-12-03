"""Generation 3 features: every window, extracted with the Strix int8 feature model that adds 4 AudioSet outputs.

Model: exports/features/strix_w2s_int8_cry4.tflite (rsed_c/host/export_features_cry4.py): the Generation 2 Strix
feature model (b5, b11, b13, b15, direct: 211 values, byte-identical) + as22 Crying, sobbing, as24 Whimper,
as25 Wail/moan, as38 Groan (one int8 tensor each). TFLite Micro reference kernels = bit-exact with the board;
board-style input rounding round(x/s) + zp. Stored per part: `strix` (W, 211) int8 in the Generation 2 column order
(block_order, then direct) and `cry4` (W, 4) int8, plus the window indices and the manifest hash.

Parts (every window; CochlScene Test / Val only hospital-like scenes):
  CochlScene Train streams, all 13 scenes (547,695 windows, contiguous: 3 s context can be pooled everywhere),
  the hazard training mixtures (r3), SINS 24 h, SINS test streams and mixtures, CochlScene Test hospital-like streams
  and mixtures, CochlScene Val hospital-like streams, the adult crying / laughter / baby cry mixtures, and every
  real-life recording of results/real_life.

    PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/gen3_features.py check     # bit-exact vs Generation 2
    PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/gen3_features.py extract [--workers 12]

Tyto (MN02, Tyto 3.2, 2026-12-03): GEN3_NAME=tyto uses exports/features/tyto_w2s_int8_cry4.tflite and writes
results/gen3_tyto/ with the features under the key `tyto` (W, 114); everything else is the same.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import os  # noqa: E402
NAME = os.environ.get("GEN3_NAME", "strix")  # strix (MN04) or tyto (MN02)
OUT = ROOT / ("results/gen3" if NAME == "strix" else f"results/gen3_{NAME}")
MODEL = ROOT / f"exports/features/{NAME}_w2s_int8_cry4.tflite"
META = ROOT / f"rsed_c/deployed/{NAME}_cry4_features.json"
WIDTH = {"strix": 211, "tyto": 114}[NAME]
SR, WIN, HOP = 32000, 64000, 32000
HOSPITAL = ("Cafe", "CrowdedIndoor", "Elevator", "Restaurant")
MANIFEST_PARTS = {  # part -> scenes kept (None = all)
    "cochl_full_tune_stream_w2_h1": None,
    "cochl_full_tune_mix_w2_h1_r3": None,
    "sins_8k_tune_stream_w2_h1_first24h": None,
    "sins_8k_test_stream_w2_h1": None,
    "sins_8k_test_mix_w2_h1": None,
    "cochl_full_test_stream_w2_h1": HOSPITAL,
    "cochl_full_test_mix_w2_h1": HOSPITAL,
    "cochl_full_val_stream_w2_h1": HOSPITAL,
}
CRY_PARTS = ["train", "sins_test", "cochl_test", "laughter_train", "laughter_test", "baby_train", "train_seg"]
PCM_CHUNK = 32
_W = {}


def columns(meta):
    old = meta["block_order"] + ["direct"]
    return old, meta["extra_outputs"]


def _init():
    import torch
    from tflite_micro import runtime
    from rsed.hazard_mix import EventAudio
    from rsed.memguard import start_memory_guard
    from rsed.models.frontend import LogMelFrontend
    start_memory_guard(1200)
    torch.set_num_threads(1)
    meta = json.loads(META.read_text())
    _W["fe"] = LogMelFrontend().eval()
    _W["events"] = EventAudio({k: str(ROOT / v) for k, v in {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master",
                                                               "aob": "data/aob"}.items()})
    _W["it"] = runtime.Interpreter.from_bytes(MODEL.read_bytes(), arena_size=4 * 1024 * 1024)
    order = meta["int8"]["output_order"]
    old, extra = columns(meta)
    _W["idx_old"] = [order.index(n) for n in old]
    _W["idx_extra"] = [order.index(n) for n in extra]
    _W["q"] = meta["int8"]["input"]


def _features(segs: np.ndarray):
    import torch
    with torch.inference_mode():
        mel = _W["fe"](torch.from_numpy(segs.astype(np.float32))).numpy()
    it, q = _W["it"], _W["q"]
    a, b = [], []
    for x in mel:
        it.set_input((np.clip(np.round(x / np.float32(q["scale"])) + q["zero_point"], -128, 127).astype(np.int8))[None, ..., None], 0)
        it.invoke()
        a.append(np.concatenate([it.get_output(k).ravel() for k in _W["idx_old"]]))
        b.append(np.concatenate([it.get_output(k).ravel() for k in _W["idx_extra"]]))
    return np.stack(a), np.stack(b)


def _work(task):
    """(kind, payload, starts, eight_k) -> (strix (n, 211), cry4 (n, 4)) or (None, error)."""
    from dataclasses import replace
    from rsed.hazard_mix import MixRow, band_limit, render
    kind, payload, starts, eight_k = task
    try:
        if kind == "pcm":
            y = np.load(payload).astype(np.float32) / 32768.0
        else:
            r = MixRow(**payload)
            if r.hazard == "laughter":  # not a hazard: rendered like the crying events (adult_cry_head)
                r = replace(r, hazard="adult_cry")
            y, _, _ = render(r, _W["events"])
            if eight_k:
                y = band_limit(y)
    except Exception as e:  # noqa: BLE001
        return None, repr(e)
    if len(y) < WIN:
        y = np.pad(y, (0, WIN - len(y)))
    segs = np.stack([y[s:s + WIN] if s + WIN <= len(y) else np.pad(y[s:], (0, WIN - len(y[s:]))) for s in starts])
    return _features(segs), ""


def tasks_of(part: str):
    """(tasks, window indices, manifest hash) of a part; tasks are grouped by clip, windows in manifest order."""
    from dataclasses import asdict
    if part in MANIFEST_PARTS:
        import hazard_heads_int8_experiment as E
        hw = E.manifest(part)
        scenes = MANIFEST_PARTS[part]
        keep_rows = np.array([r.scene in scenes for r in hw.rows]) if scenes else np.ones(len(hw.rows), bool)
        windows = np.flatnonzero(keep_rows[hw.row])
        eight_k = hw.meta.get("bandwidth") == "8k"
        bounds = np.r_[0, np.flatnonzero(np.diff(hw.row[windows])) + 1, len(windows)]
        tasks = []
        for a, b in zip(bounds[:-1], bounds[1:]):
            ws = windows[a:b]
            tasks.append(("row", asdict(hw.rows[hw.row[ws[0]]]), [int(round(float(s) * SR)) for s in hw.start_s[ws]], eight_k))
        return tasks, windows, hw.meta["manifest_sha256"]
    if part in CRY_PARTS:
        rows = json.loads((ROOT / f"results/adult_cry/{part}_rows.json").read_text())
        with np.load(ROOT / f"results/adult_cry/{part}.npz") as z:
            row, start = z["row"], z["start_s"]
        eight_k = part == "sins_test"
        tasks = [("row", rows[i], [int(round(float(s) * SR)) for s in start[row == i]], eight_k) for i in range(len(rows))]
        return tasks, np.arange(len(row)), ""
    slug = part.split("/", 1)[1]  # real_life/<slug>
    from rsed.context.windows import tile_starts
    pcm = ROOT / f"results/real_life/{slug}/pcm.npy"
    n = len(np.load(pcm, mmap_mode="r"))
    starts = tile_starts(n, WIN, HOP)
    # a long recording as one task once pushed a worker over its memory guard (10 min clip: 1.5 GB of mel
    # intermediates); chunks of PCM_CHUNK windows keep every task as small as a CochlScene clip
    tasks = [("pcm", str(pcm), starts[i:i + PCM_CHUNK], False) for i in range(0, len(starts), PCM_CHUNK)]
    return tasks, np.arange(len(starts)), ""


def run(part: str, workers: int, limit: int | None = None):
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    tasks, windows, sha = tasks_of(part)
    if limit:
        tasks = tasks[:limit]
    n = sum(len(t[2]) for t in tasks)
    strix, cry4 = np.zeros((n, WIDTH), np.int8), np.zeros((n, 4), np.int8)
    pos, t0, done = 0, time.time(), 0
    # ProcessPoolExecutor, not Pool: a worker that dies (e.g. its memory guard) raises BrokenProcessPool here
    # instead of leaving the parent waiting forever
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=_init) as pool:
        for i, (res, err) in enumerate(pool.map(_work, tasks, chunksize=8)):
            assert not err, (part, i, err)
            a, b = res
            strix[pos:pos + len(a)], cry4[pos:pos + len(a)] = a, b
            pos += len(a)
            if limit is None and (i + 1) % 5000 == 0:
                el = time.time() - t0
                print(f"  {part}: {pos}/{n} windows, {el / 60:.1f} min, ~{el / pos * (n - pos) / 60:.0f} min left", flush=True)
    assert pos == n
    return strix, cry4, windows[:n], sha, time.time() - t0


def check(workers: int) -> None:
    """The Generation 3 pipeline must reproduce the stored Generation 2 int8 features byte for byte."""
    import hazard_heads_int8_experiment as E
    cases = [("sins_8k_tune_stream_w2_h1_first24h", E.FEAT / "feat_sins_8k_tune_stream_w2_h1_first24h.npz", 40),
             ("cochl_full_tune_mix_w2_h1_r3", E.FEAT / "feat_cochl_full_tune_mix_w2_h1_r3.npz", 300),
             ("cochl_full_test_stream_w2_h1", E.FEAT / "feat_cochl_full_test_stream_w2_h1_hospital.npz", 300),
             ("train", ROOT / "results/adult_cry/train.npz", 100),
             ("laughter_test", ROOT / "results/adult_cry/laughter_test.npz", 100)]
    ok = True
    for part, ref, limit in cases:
        strix, cry4, windows, _, sec = run(part, workers, limit)
        with np.load(ref) as z:
            old = z[NAME]
            if "windows" in z.files:  # Generation 2 files store the window indices they cover
                lut = {int(w): i for i, w in enumerate(z["windows"])}
                old = old[[lut[int(w)] for w in windows]]
            else:
                old = old[:len(windows)]
        same = np.array_equal(old, strix)
        ok &= same
        print(f"{part}: {len(windows)} windows, byte-identical to Generation 2: {same} "
              f"(cry4 range {cry4.min()}..{cry4.max()}, {sec:.0f} s)", flush=True)
    print("ALL BYTE-IDENTICAL" if ok else "MISMATCH")
    if not ok:
        sys.exit(1)


def extract(workers: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = list(MANIFEST_PARTS) + CRY_PARTS + [f"real_life/{p.parent.name}" for p in sorted((ROOT / "results/real_life").glob("*/pcm.npy"))]
    if NAME != "strix":  # CochlScene Test is never used (Tyto 3.2 skips it)
        parts = [p for p in parts if not p.startswith("cochl_full_test") and p != "cochl_test"]
    t_all = time.time()
    for part in parts:
        path = OUT / f"feat_{part.replace('/', '__')}.npz"
        if path.exists():
            print(f"{part}: cached", flush=True)
            continue
        strix, cry4, windows, sha, sec = run(part, workers)
        tmp = path.with_suffix(".tmp.npz")
        np.savez(tmp, **{NAME: strix}, cry4=cry4, windows=windows, manifest_sha256=sha)
        tmp.replace(path)
        print(f"{part}: {len(windows)} windows in {sec / 60:.1f} min (total {(time.time() - t_all) / 60:.0f} min)", flush=True)
    meta = json.loads(META.read_text())
    (OUT / "README.json").write_text(json.dumps({"model": str(MODEL.relative_to(ROOT)), "columns_strix": columns(meta)[0],
                                                 "columns_cry4": columns(meta)[1], "parts": parts}, indent=1) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["check", "extract"])
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    import os
    os.chdir(ROOT)
    check(a.workers) if a.stage == "check" else extract(a.workers)


if __name__ == "__main__":
    main()
