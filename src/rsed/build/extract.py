"""The int8 feature model over the windows a build reads, cached. It runs under TensorFlow Lite's reference kernels,
which give the bytes TFLite Micro (and the board) gives, 1.7x faster; 1 % of the rows of every extraction are re-run
under TFLM and must match, and `check` compares under TFLM only.

Each mixture row is rendered (rsed.hazards.mixtures.render; 8 kHz parts band-limited as the model heard them), cut into
its windows and run through the model; the outputs go to <recipe.window_features>/feat_<part>.npz: the main outputs under
the backbone's key, the extra outputs under "cry4", the window indices, one content key per window and the hash of the
rendered part. Rendered dataset parts come from `rsed hazards extract` (cache/v6); for the rows-JSON parts (crying /
laughter / baby crying mixtures, and the augmented parts of rsed.build.augmented) the window table (row, start_s, event
onset / offset) is written here too, next to their rows (build.data.rows_dir). CochlScene Test is never extracted.

Only what is missing is computed:
  - which windows: the union of what the recipe's training sets and sites declare they read (rsed.build.selection);
  - what is cached: windows already in the part's file are reused, by index when the part is unchanged, and by content
    key when rows were added to or removed from the part (a window's key hashes its row, start and bandwidth and the
    render version, so a reused window was rendered exactly as it would be now).
The file is rewritten only when something new was extracted.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ..audio import tile_starts
from ..detector.features import FeatureLayout
from ..hazards.mixtures import RENDER_VERSION, MixRow, row_dict
from . import data
from .recipe import Recipe
from .selection import AllWindows, WindowSelection, union

SR = 32000
SPOT_CHECK_SHARE = 0.01  # share of the newly extracted rows re-run under TFLM after every extraction
EIGHT_K_CRYING = {"sins_test"}  # crying parts on the SINS home background: band-limited like the SINS mixtures
_WORKER: dict = {}  # per-process state of the extraction workers


def _init(tflite: str, metadata: str, win: int, hop: int, interpreter: str) -> None:
    import torch

    from ..hazards.mixtures import EVENT_ROOTS, EventAudio
    from ..memguard import start_memory_guard
    from ..runtime.tflm import FEATURE_MODELS
    start_memory_guard(1200)
    torch.set_num_threads(1)
    _WORKER.update(model=FEATURE_MODELS[interpreter](tflite, FeatureLayout.load(metadata)), events=EventAudio(EVENT_ROOTS),
                   win=win,
                   hop=hop)


def _render(row: dict, eight_k: bool):
    from ..hazards.mixtures import MixRow, band_limit, render
    r = MixRow(**row)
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


# ---------------------------------------------------------------------------- what a recipe reads
def dataset_parts(recipe: Recipe) -> dict[str, WindowSelection]:
    """The rendered dataset parts a recipe reads and the windows of each: what its training sets, its held-out
    evaluation and its sites declare (crying-style parts are listed apart, in data.CRYING_PARTS)."""
    wants: dict[str, list[WindowSelection]] = {}
    declared = [h.training.parts() for h in recipe.heads] + [site.parts() for site in recipe.sites]
    declared.append({p: AllWindows() for p, _ in recipe.held_out_parts if p not in data.ROW_PARTS})
    for d in declared:
        for part, sel in d.items():
            wants.setdefault(part, []).append(sel)
    return {part: union(*sels) for part, sels in wants.items()}


@dataclass
class Table:
    """The windows of a part: rows (as rendered), window -> row, window starts, manifest hash, bandwidth."""
    rows: list[MixRow]
    row_dicts: list[dict]
    row: np.ndarray
    start_s: np.ndarray
    sha: str  # manifest hash of a dataset part ("" for a crying-style part)
    eight_k: bool

    def keys(self) -> np.ndarray:
        """(W,) 16-byte content key of every window: its row, start sample, bandwidth and the render version."""
        rk = [hashlib.blake2b(json.dumps([d, self.eight_k, RENDER_VERSION], sort_keys=True).encode(),
                              digest_size=16).digest() for d in self.row_dicts]
        starts = np.round(self.start_s.astype(np.float64) * SR).astype(np.int64)
        return np.array([hashlib.blake2b(rk[r] + int(s).to_bytes(8, "little", signed=True), digest_size=16).digest()
                         for r, s in zip(self.row, starts)], dtype="S16")


def table_of(part: str) -> Table | None:
    """The part's window table; None for a crying-style part not rendered yet (its windows tile each mixture)."""
    if part in data.ROW_PARTS:
        dicts = json.loads((data.rows_dir(part) / f"{part}_rows.json").read_text())
        path = data.rows_dir(part) / f"{part}.npz"
        if not path.exists():
            return None
        with np.load(path) as z:
            row, start = z["row"], z["start_s"]
        return Table([MixRow(**d) for d in dicts], dicts, row, start, "", part in EIGHT_K_CRYING)
    m = data.manifest(part)
    return Table(m.rows, [row_dict(r) for r in m.rows], m.row, m.start_s, m.meta["manifest_sha256"],
                 m.meta.get("bandwidth") == "8k")


def feature_file(recipe: Recipe, part: str) -> Path:
    return Path(recipe.window_features) / f"feat_{part.replace('/', '__')}.npz"


def _model_sha(recipe: Recipe) -> str:
    return hashlib.sha256(Path(recipe.feature_model).read_bytes()).hexdigest()


def cached(recipe: Recipe, part: str, t: Table, keys: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(window indices into t, main, extra) of the part's cached windows that are still valid."""
    empty = (np.zeros(0, np.int64), None, None)
    path = feature_file(recipe, part)
    if not path.exists():
        return empty
    with np.load(path) as z:
        if "model_sha256" in z.files and str(z["model_sha256"]) != _model_sha(recipe):
            print(f"{part}: cached features are from another feature model, not reused", flush=True)
            return empty
        main, extra, windows = z[recipe.features_key], z["cry4"], z["windows"]
        if "window_keys" in z.files:
            pos = {k: i for i, k in enumerate(z["window_keys"])}
            hit = np.array([pos.get(k, -1) for k in keys], np.int64)
            idx = np.flatnonzero(hit >= 0)
            return idx, main[hit[idx]], extra[hit[idx]]
        if str(z["manifest_sha256"]) == t.sha and windows.max(initial=-1) < len(t.row):  # older file: same rendering
            return windows, main, extra
    print(f"{part}: the cached file predates content keys and the part changed since, not reused", flush=True)
    return empty


def extract_part(recipe: Recipe, part: str, selection: WindowSelection, workers: int) -> None:
    """Extracts the windows of `selection` the cache lacks, merges them into the part's file."""
    path = feature_file(recipe, part)
    t = table_of(part)
    if t is None:  # a new crying-style part: render every mixture, write its window table
        r = run(recipe, part, None, workers)
        np.savez(data.rows_dir(part) / f"{part}.npz", row=r["row"], start_s=r["start_s"], onset=r["onset"],
                 offset=r["offset"])
        t = table_of(part)
        spot_check(recipe, part, t, r, workers)
        _save(recipe, path, t, t.keys(), r["windows"], r["main"], r["extra"])
        print(f"{part}: {len(r['windows'])} windows in {r['seconds'] / 60:.1f} min", flush=True)
        return
    keys = t.keys()
    have, main, extra = cached(recipe, part, t, keys)
    need = np.flatnonzero(selection.mask(SimpleNamespace(rows=t.rows, row=t.row)))
    missing = np.setdiff1d(need, have)
    if not len(missing):
        print(f"{part}: cached ({len(need)} windows needed, {len(have)} cached)", flush=True)
        return
    print(f"{part}: {len(missing)} of {len(need)} needed windows to extract ({len(have)} cached)", flush=True)
    r = run(recipe, part, missing, workers, table=t)
    spot_check(recipe, part, t, r, workers)
    windows = np.concatenate([have, r["windows"]])
    order = np.argsort(windows, kind="stable")
    main = r["main"] if main is None else np.concatenate([main, r["main"]])
    extra = r["extra"] if extra is None else np.concatenate([extra, r["extra"]])
    _save(recipe, path, t, keys, windows[order], main[order], extra[order])
    print(f"{part}: {len(r['windows'])} windows in {r['seconds'] / 60:.1f} min", flush=True)


def spot_check(recipe: Recipe, part: str, t: Table, r: dict, workers: int, share: float = SPOT_CHECK_SHARE) -> None:
    """Re-runs a random share of the rows just extracted under TFLM (bit-exact with the board) and requires the same
    bytes; nothing is saved otherwise."""
    rows = np.unique(t.row[r["windows"]])
    pick = np.random.default_rng(len(r["windows"])).choice(rows, max(1, min(len(rows), round(share * len(rows)))),
                                                         replace=False)
    sel = np.flatnonzero(np.isin(t.row[r["windows"]], pick))
    ref = run(recipe, part, r["windows"][sel], min(workers, len(pick)), table=t, interpreter="tflm")
    if not (np.array_equal(ref["main"], r["main"][sel]) and np.array_equal(ref["extra"], r["extra"][sel])):
        raise RuntimeError(f"{part}: the reference-kernel features differ from TFLM on the spot check; nothing saved")
    print(f"{part}: spot check of {len(sel)} windows ({len(pick)} rows) under TFLM: byte-identical", flush=True)


def _save(recipe: Recipe, path: Path, t: Table, keys: np.ndarray, windows, main, extra) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez(tmp, **{recipe.features_key: main}, cry4=extra, windows=windows, window_keys=keys[windows],
             manifest_sha256=t.sha, model_sha256=_model_sha(recipe))
    tmp.replace(path)


def run(recipe: Recipe, part: str, windows: np.ndarray | None, workers: int, table: Table | None = None,
        interpreter: str = "ref") -> dict:
    """Renders and runs the given windows of a part (None: a new crying-style part, every window of every mixture)
    under `interpreter` (rsed.runtime.tflm.FEATURE_MODELS); returns their outputs (main, extra, window indices) and,
    per row of the part, the event onset / offset."""
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    t = table or table_of(part)
    if t is None:
        dicts = json.loads((data.rows_dir(part) / f"{part}_rows.json").read_text())
        tasks, rows_of_task = [(d, None, part in EIGHT_K_CRYING) for d in dicts], np.arange(len(dicts))
    else:
        w = np.asarray(windows)
        bounds = np.r_[0, np.flatnonzero(np.diff(t.row[w])) + 1, len(w)]
        rows_of_task = t.row[w[bounds[:-1]]]
        tasks = [(t.row_dicts[t.row[w[a]]], [int(round(float(s) * SR)) for s in t.start_s[w[a:b]]], t.eight_k)
                 for a, b in zip(bounds[:-1], bounds[1:])]
    win, hop = int(recipe.window_seconds * SR), int(recipe.hop_seconds * SR)
    acc = {"main": [], "extra": [], "row": [], "start_s": []}
    n_rows = len(t.row_dicts) if t is not None else len(tasks)
    onset, offset = np.full(n_rows, np.nan), np.full(n_rows, np.nan)
    t0, n = time.time(), 0
    # ProcessPoolExecutor, not Pool: a worker that dies (e.g. its memory guard) raises here instead of hanging
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=_init,
                             initargs=(str(recipe.feature_model), str(recipe.feature_metadata), win, hop,
                                       interpreter)) as pool:
        for i, (res, err) in enumerate(pool.map(_work, tasks, chunksize=8)):
            if err:  # stop now: without cancelling, leaving the pool would wait for every queued row
                pool.shutdown(wait=False, cancel_futures=True)
                raise RuntimeError(f"{part}, row {rows_of_task[i]}: {err}")
            main, extra, starts, on, off = res
            acc["main"].append(main)
            acc["extra"].append(extra)
            acc["row"].append(np.full(len(starts), rows_of_task[i], np.int64))
            acc["start_s"].append(np.array(starts, np.float32) / SR)
            onset[rows_of_task[i]], offset[rows_of_task[i]] = on, off
            n += len(starts)
            if (i + 1) % 5000 == 0:
                print(f"  {part}: {i + 1}/{len(tasks)} rows, {n} windows, {(time.time() - t0) / 60:.1f} min", flush=True)
    out = {k: np.concatenate(v) for k, v in acc.items()}
    out.update(onset=onset, offset=offset, seconds=time.time() - t0,
               windows=np.asarray(windows) if t is not None else np.arange(n))
    return out


def extract(recipe: Recipe, parts: list[str] | None = None, workers: int = 12) -> None:
    """Extracts what the recipe reads and the cache lacks (`parts`: only these parts)."""
    wants = {**dataset_parts(recipe), **{p: AllWindows() for p in data.CRYING_PARTS}}
    for part in parts or list(wants):
        extract_part(recipe, part, wants.get(part, AllWindows()), workers)


def check(recipe: Recipe, rows: int = 40, workers: int = 8) -> bool:
    """Re-extracts the cached windows of the first `rows` cached rows of every part under TFLM (bit-exact with the
    board) and compares them byte for byte."""
    ok = True
    for part in [*dataset_parts(recipe), *(p for p in data.CRYING_PARTS if p not in dataset_parts(recipe))]:
        f = feature_file(recipe, part)
        t = table_of(part)
        if not f.exists() or t is None:
            continue
        with np.load(f) as z:
            w, main, extra = z["windows"], z[recipe.features_key], z["cry4"]
            keys_ok = "window_keys" not in z.files or np.array_equal(z["window_keys"], t.keys()[w])
        first = np.unique(t.row[w])[:rows]
        pos = np.flatnonzero(np.isin(t.row[w], first))
        r = run(recipe, part, w[pos], workers, table=t, interpreter="tflm")
        same = keys_ok and np.array_equal(main[pos], r["main"]) and np.array_equal(extra[pos], r["extra"])
        if part in data.ROW_PARTS:
            with np.load(data.rows_dir(part) / f"{part}.npz") as z:
                same &= (np.array_equal(z["onset"][first], r["onset"][first])
                         and np.array_equal(z["offset"][first], r["offset"][first])
                         and np.array_equal(z["start_s"][w[pos]], r["start_s"]))
        ok &= same
        print(f"{part}: {len(pos)} windows of {len(first)} rows, byte-identical to the cache: {same}", flush=True)
    return ok
