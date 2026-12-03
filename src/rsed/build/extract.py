"""The int8 feature model over every window of the build parts (TFLite Micro, bit-exact with the board).

Each mixture row is rendered (rsed.hazards.mixtures.render; 8 kHz parts band-limited as the model heard them), cut into its
windows and run through the model; the outputs go to <recipe.window_features>/feat_<part>.npz: the main outputs under
the backbone's key, the extra outputs under "cry4", the window indices and the hash of the rendered part. Rendered
dataset parts come from `rsed hazards extract` (cache/v6); for the crying / laughter / baby crying mixtures the window
table (row, start_s, event onset / offset) is written here too, next to their rows (build.data.CRYING).
CochlScene Test is never extracted.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from ..audio import tile_starts
from ..detector.features import FeatureLayout
from . import data
from .recipe import Recipe

SR = 32000
EIGHT_K_CRYING = {"sins_test"}  # crying parts on the SINS home background: band-limited like the SINS mixtures
EVENT_ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}
_WORKER: dict = {}  # per-process state of the extraction workers


def _init(tflite: str, metadata: str, win: int, hop: int) -> None:
    import torch

    from ..hazards.mixtures import EventAudio
    from ..memguard import start_memory_guard
    from ..runtime.tflm import TFLMFeatureModel
    start_memory_guard(1200)
    torch.set_num_threads(1)
    _WORKER.update(model=TFLMFeatureModel(tflite, FeatureLayout.load(metadata)), events=EventAudio(EVENT_ROOTS), win=win,
                   hop=hop)


def _render(row: dict, eight_k: bool):
    from ..hazards.mixtures import MixRow, band_limit, render
    r = MixRow(**row)
    if r.hazard == "laughter":  # not a hazard: rendered like the crying events (continuous, 8 s cap)
        r = replace(r, hazard="adult_cry")
    y, on, off = render(r, _WORKER["events"])
    return (band_limit(y) if eight_k else y), on, off


def _work(task):
    """(row, starts or None, eight_k) -> ((main, extra, starts, onset, offset), "") or (None, error)."""
    row, starts, eight_k = task
    win = _WORKER["win"]
    try:
        y, on, off = _render(row, eight_k)
    except Exception as e:  # noqa: BLE001
        return None, repr(e)
    if starts is None:  # a new crying part: its windows tile the rendered mixture
        starts = tile_starts(len(y), win, _WORKER["hop"])
    if len(y) < win:
        y = np.pad(y, (0, win - len(y)))
    segs = np.stack([y[s:s + win] if s + win <= len(y) else np.pad(y[s:], (0, win - len(y[s:]))) for s in starts])
    main, extra = _WORKER["model"].segments(segs)
    return (main, extra, starts, on, off), ""


def dataset_parts(recipe: Recipe) -> dict[str, tuple[str, ...] | None]:
    """The rendered dataset parts a recipe reads (part -> scenes whose windows are extracted; None = all): the heads'
    training parts and every site's parts."""
    out: dict[str, tuple[str, ...] | None] = {p: None for p in data.TRAINING_PARTS}
    for site in recipe.sites:
        for part, scenes in site.parts().items():
            if scenes is None or (part in out and out[part] is None):
                out[part] = None  # every window
            else:
                out[part] = tuple(sorted(set(out.get(part) or ()) | set(scenes)))
    return out


def tasks_of(part: str, parts: dict[str, tuple[str, ...] | None]) -> tuple[list, np.ndarray | None, str]:
    """(tasks, window indices, manifest hash); windows None for a crying part without a window table yet."""
    if part in parts:
        m = data.manifest(part)
        scenes = parts[part]
        keep_rows = np.array([r.scene in scenes for r in m.rows]) if scenes else np.ones(len(m.rows), bool)
        windows = np.flatnonzero(keep_rows[m.row])
        eight_k = m.meta.get("bandwidth") == "8k"
        bounds = np.r_[0, np.flatnonzero(np.diff(m.row[windows])) + 1, len(windows)]
        tasks = [(asdict(m.rows[m.row[windows[a]]]), [int(round(float(s) * SR)) for s in m.start_s[windows[a:b]]], eight_k)
                 for a, b in zip(bounds[:-1], bounds[1:])]
        return tasks, windows, m.meta["manifest_sha256"]
    if part not in data.CRYING_PARTS:
        raise ValueError(f"unknown part {part}")
    rows = json.loads((data.CRYING / f"{part}_rows.json").read_text())
    table = data.CRYING / f"{part}.npz"
    eight_k = part in EIGHT_K_CRYING
    if not table.exists():
        return [(r, None, eight_k) for r in rows], None, ""
    with np.load(table) as z:
        row, start = z["row"], z["start_s"]
    tasks = [(rows[i], [int(round(float(s) * SR)) for s in start[row == i]], eight_k) for i in range(len(rows))]
    return tasks, np.arange(len(row)), ""


def run(recipe: Recipe, part: str, workers: int, limit: int | None = None) -> dict:
    """Extracts a part (its first `limit` rows only, for a check); returns the arrays it would store."""
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    tasks, windows, sha = tasks_of(part, dataset_parts(recipe))
    tasks = tasks[:limit] if limit else tasks
    win, hop = int(recipe.window_seconds * SR), int(recipe.hop_seconds * SR)
    acc = {"main": [], "extra": [], "row": [], "start_s": []}
    onset, offset = np.full(len(tasks), np.nan), np.full(len(tasks), np.nan)
    t0, n = time.time(), 0
    # ProcessPoolExecutor, not Pool: a worker that dies (e.g. its memory guard) raises here instead of hanging
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=_init,
                             initargs=(str(recipe.feature_model), str(recipe.feature_metadata), win, hop)) as pool:
        for i, (res, err) in enumerate(pool.map(_work, tasks, chunksize=8)):
            if err:
                raise RuntimeError(f"{part}, row {i}: {err}")
            main, extra, starts, on, off = res
            acc["main"].append(main)
            acc["extra"].append(extra)
            acc["row"].append(np.full(len(starts), i, np.int64))
            acc["start_s"].append(np.array(starts, np.float32) / SR)
            onset[i], offset[i] = on, off
            n += len(starts)
            if limit is None and (i + 1) % 5000 == 0:
                print(f"  {part}: {i + 1}/{len(tasks)} rows, {n} windows, {(time.time() - t0) / 60:.1f} min", flush=True)
    out = {k: np.concatenate(v) for k, v in acc.items()}
    out.update(onset=onset, offset=offset, manifest_sha256=sha, seconds=time.time() - t0,
               windows=windows[:n] if windows is not None else np.arange(n))
    return out


def extract(recipe: Recipe, parts: list[str] | None = None, workers: int = 12) -> None:
    """Extracts every part not cached yet (and writes the window table of new crying parts)."""
    out_dir = Path(recipe.window_features)
    out_dir.mkdir(parents=True, exist_ok=True)
    for part in parts or [*dataset_parts(recipe), *data.CRYING_PARTS]:
        path = out_dir / f"feat_{part}.npz"
        if path.exists():
            print(f"{part}: cached", flush=True)
            continue
        new_table = part in data.CRYING_PARTS and not (data.CRYING / f"{part}.npz").exists()
        r = run(recipe, part, workers)
        if new_table:
            np.savez(data.CRYING / f"{part}.npz", row=r["row"], start_s=r["start_s"], onset=r["onset"], offset=r["offset"])
        tmp = path.with_suffix(".tmp.npz")
        np.savez(tmp, **{recipe.features_key: r["main"]}, cry4=r["extra"], windows=r["windows"],
                 manifest_sha256=r["manifest_sha256"])
        tmp.replace(path)
        print(f"{part}: {len(r['windows'])} windows in {r['seconds'] / 60:.1f} min", flush=True)


def check(recipe: Recipe, rows: int = 40, workers: int = 8) -> bool:
    """Re-extracts the first rows of every cached part and compares them byte for byte with the cache."""
    ok = True
    for part in [*dataset_parts(recipe), *data.CRYING_PARTS]:
        f = Path(recipe.window_features) / f"feat_{part}.npz"
        if not f.exists():
            continue
        r = run(recipe, part, workers, limit=rows)
        with np.load(f) as z:
            pos = np.searchsorted(z["windows"], r["windows"])
            same = (np.array_equal(z[recipe.features_key][pos], r["main"]) and np.array_equal(z["cry4"][pos], r["extra"]))
        if part in data.CRYING_PARTS:
            with np.load(data.CRYING / f"{part}.npz") as z:
                n = len(r["onset"])
                same &= (np.array_equal(z["onset"][:n], r["onset"]) and np.array_equal(z["offset"][:n], r["offset"])
                         and np.array_equal(z["start_s"][:len(r["start_s"])], r["start_s"]))
        ok &= same
        print(f"{part}: {len(r['windows'])} windows of {rows} rows, byte-identical to the cache: {same}", flush=True)
    return ok
