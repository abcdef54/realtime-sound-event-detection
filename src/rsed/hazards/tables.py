"""Window tables of the rendered dataset parts (`rsed hazards extract`): event mixtures and background streams.

One table per tagger, condition (background dataset and bandwidth), split and kind (mix: an event over a background
segment; stream: the background alone, as a continuous recording), with the tagger's FP32 AudioSet logits for every
window. A table already in the cache for the same rows, tagger checkpoint, window and bandwidth is not rendered again.
The build reads these tables for their rows, windows and event onsets (rsed.build.data.window_table).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .mixtures import (CONDITIONS, EVENT_ROOTS, MixRow, build_mixtures, build_streams, cache_matches, cochl_backgrounds,
                       extract, sins_backgrounds)


@dataclass(frozen=True)
class TableJob:
    """What to render and where the data is."""
    events: str  # event list from `rsed hazards select`
    taggers: tuple[str, ...] = ("mn02", "mn04")
    conditions: tuple[str, ...] = tuple(CONDITIONS)
    splits: tuple[str, ...] = ("tune", "test")  # "val": CochlScene Val (CochlScene conditions only)
    kinds: tuple[str, ...] = ("mix", "stream")
    sins_root: str = "data/sins"
    sins_stride: int = 6  # every n-th SINS minute
    sins_first_hours: float | None = None  # only the first N contiguous hours of a SINS split
    cochl_root: str = ""
    cochl_group: str = "all"
    roots: dict | None = None  # event clip datasets (default EVENT_ROOTS)
    repeats_tune: int = 1  # mixtures per tune / val event
    window_seconds: float = 1.0
    hop_seconds: float = 0.5
    limit: int | None = None  # only the first n rows of each set (smoke test)
    cache_dir: str = "cache"
    cache_suffix: str = ""
    embeddings: bool = False  # also store the backbone embeddings of every window
    device: str = "auto"
    checkpoint_dir: str | None = None
    batch_size: int = 8
    max_windows: int = 256
    workers: int = min(8, os.cpu_count() or 1)
    overwrite: bool = False
    progress: bool = True

    def __post_init__(self):
        if self.limit is not None and self.limit < 1:
            raise ValueError("limit must be positive (or None for all rows)")


def _backgrounds(job: TableJob, source: str, split: str) -> list:
    if split == "val" and source != "cochl":
        raise ValueError("the val split exists for CochlScene conditions only")
    return (cochl_backgrounds(job.cochl_root, split, job.cochl_group) if source == "cochl"
            else sins_backgrounds(job.sins_root, split, job.sins_stride, job.sins_first_hours))


def _rows(job: TableJob, events: list, bgs: list, source: str, split: str, kind: str) -> list[MixRow]:
    rows = (build_mixtures(events, bgs, split, source, repeats_tune=job.repeats_tune) if kind == "mix"
            else build_streams(bgs, split, source))
    return rows[:job.limit] if job.limit is not None else rows


def _path(job: TableJob, tag: str, cond: str, split: str, kind: str) -> Path:
    suffix = (f"_n{job.limit}" if job.limit is not None else "") + job.cache_suffix
    return Path(job.cache_dir) / (f"hazards_{tag}_{cond}_{split}_{kind}_w{job.window_seconds:g}_h{job.hop_seconds:g}"
                                  f"{suffix}.npz")


def render_tables(job: TableJob) -> list[Path]:
    """Renders every missing table of the job; returns the tables written."""
    from ..config import MODEL_SPECS
    from ..taggers import load_tagger
    from .events import read_events
    events = read_events(job.events)
    by_source: dict[str, list[tuple[str, str]]] = {}  # source -> [(condition, bandwidth)]
    for cond in job.conditions:
        source, bw = CONDITIONS[cond]
        by_source.setdefault(source, []).append((cond, bw))
    checkpoints = {n: MODEL_SPECS[n].sha256 for n in job.taggers}
    loaded: dict = {}

    def tagger(name: str):
        if name not in loaded:
            loaded[name] = load_tagger(name, job.device, job.checkpoint_dir, "fp32")
        return loaded[name]
    written = []
    for source, conds in by_source.items():
        for split in job.splits:
            bgs = _backgrounds(job, source, split)
            for kind in job.kinds:
                rows = _rows(job, events, bgs, source, split, kind)
                written += _render(job, rows, conds, (source, split, kind), checkpoints, tagger)
    return written


def _render(job: TableJob, rows: list[MixRow], conds: list[tuple[str, str]], where: tuple[str, str, str],
            checkpoints: dict[str, str], tagger) -> list[Path]:
    """The tables of one (source, split, kind) whose cache is missing or stale; every condition shares the rendering."""
    source, split, kind = where
    paths = {(tag, bw): _path(job, tag, cond, split, kind) for tag in job.taggers for cond, bw in conds}
    todo = [(tag, bw) for tag in job.taggers for _, bw in conds
            if job.overwrite or not cache_matches(paths[(tag, bw)], tag, checkpoints[tag], rows,
                                                  job.window_seconds, job.hop_seconds, bw)]
    if not todo:
        print(f"cached: {source}/{split}/{kind}")
        return []
    hws = extract([tagger(n) for n in sorted({tag for tag, _ in todo})], rows, job.roots or EVENT_ROOTS,
                  bandwidths=[bw for _, bw in conds if any(b == bw for _, b in todo)],
                  window_seconds=job.window_seconds, hop_seconds=job.hop_seconds, batch_size=job.batch_size,
                  max_windows=job.max_windows, num_workers=job.workers, progress=job.progress,
                  extra_meta={"source": source, "split": split, "kind": kind}, embeddings=job.embeddings)
    written = []
    for (tag, bw), hw in hws.items():
        if (tag, bw) not in paths:
            continue
        hw.meta["condition"] = next(c for c, b in conds if b == bw)
        hw.save(paths[(tag, bw)])
        written.append(paths[(tag, bw)])
        print(f"Saved {len(hw.row)} windows of {len(rows)} rows -> {paths[(tag, bw)]} ({hw.meta['extract_seconds']} s)",
              flush=True)
    errs = next(iter(hws.values())).meta.get("errors")
    if errs:
        print(f"WARNING: {len(errs)} rows failed to render: {list(errs.items())[:3]}", flush=True)
    return written
