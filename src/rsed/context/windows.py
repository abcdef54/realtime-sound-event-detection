"""Per-window AudioSet logits for whole datasets, cached as .npz.

A scene-event matrix estimates P(event occurs in a segment of length W | scene), so the tagger is
run on fixed windows that tile each clip without padding (`tile_starts`), and every window's
logits are kept: averaging over a clip (as `EfficientATExtractor.scene` does for long clips, with
5 s reflect padding) would erase *whether* an event occurred in a segment and duplicate edge audio.
The window length is part of the cache key: P(e | c) depends on it, so a matrix used with an
on-device tagger must be built with that tagger's window length.
"""
from __future__ import annotations

import hashlib
import json
import platform
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader
from tqdm import tqdm

from ..embeddings import AudioItem, _AudioDataset, _collate
from ..taggers import AudioSetTagger


def tile_starts(total: int, win: int, hop: int) -> list[int]:
    """Window starts (samples) covering [0, total): every `hop`, plus one window ending exactly at
    `total` if the hops leave a remainder. A clip shorter than one window gives [0] (zero-padded)."""
    if win >= total:
        return [0]
    starts = list(range(0, total - win + 1, hop))
    if starts[-1] + win < total:
        starts.append(total - win)
    return starts


@dataclass
class WindowTable:
    logits: np.ndarray  # (W, 527) float32, one row per window
    clip: np.ndarray  # (W,) int64 index into the clip arrays
    start_s: np.ndarray  # (W,) float32 window start in seconds
    keys: np.ndarray  # (N,) str clip keys
    labels: np.ndarray  # (N,) int64 clip label (dataset-specific)
    folds: np.ndarray  # (N,) int64
    meta: dict = field(default_factory=dict)

    @property
    def window_seconds(self) -> float:
        return float(self.meta["window_seconds"])

    @classmethod
    def concat(cls, tables: list["WindowTable"]) -> "WindowTable":
        """Stack tables of different clip sets (same tagger / window settings); clip indices are shifted."""
        if len(tables) == 1:
            return tables[0]
        same = ("tagger", "checkpoint_sha256", "window_seconds", "hop_seconds", "precision")
        if any({k: t.meta.get(k) for k in same} != {k: tables[0].meta.get(k) for k in same} for t in tables):
            raise ValueError("cannot concatenate window tables with different tagger / window settings")
        offsets = np.cumsum([0] + [len(t.keys) for t in tables[:-1]])
        return cls(np.concatenate([t.logits for t in tables]),
                   np.concatenate([t.clip + o for t, o in zip(tables, offsets)]),
                   np.concatenate([t.start_s for t in tables]), np.concatenate([t.keys for t in tables]),
                   np.concatenate([t.labels for t in tables]), np.concatenate([t.folds for t in tables]),
                   {k: tables[0].meta.get(k) for k in same} | {"sets": [t.meta.get("set") for t in tables]})

    def probs(self) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-self.logits.astype(np.float64)))

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.stem + ".tmp.npz")
        np.savez_compressed(tmp, logits=self.logits, clip=self.clip, start_s=self.start_s,
                            keys=self.keys.astype(str), labels=self.labels, folds=self.folds,
                            meta_json=np.array(json.dumps(self.meta)))
        tmp.replace(path)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "WindowTable":
        with np.load(path, allow_pickle=False) as z:
            return cls(z["logits"], z["clip"], z["start_s"], z["keys"], z["labels"], z["folds"],
                       json.loads(str(z["meta_json"])))


def cache_key(tagger_name: str, checkpoint_sha256: str, precision: str, items: list[AudioItem], *,
              clip_seconds: float, window_seconds: float, hop_seconds: float) -> dict:
    digest = hashlib.sha256("\n".join(f"{it.key or it.path}|{it.label}|{it.fold}" for it in items).encode())
    return {"tagger": tagger_name, "checkpoint_sha256": checkpoint_sha256, "precision": precision,
            "clip_seconds": clip_seconds, "window_seconds": window_seconds, "hop_seconds": hop_seconds,
            "files_sha256": digest.hexdigest(), "n_items": len(items)}


@torch.inference_mode()
def extract_windows(tagger: AudioSetTagger, items: list[AudioItem], *, clip_seconds: float, window_seconds: float,
                    hop_seconds: float, batch_size: int = 4, max_windows: int = 16, num_workers: int = 2,
                    progress: bool = True, extra_meta: dict | None = None) -> WindowTable:
    """Pad/cut every clip to `clip_seconds`, tile it with `window_seconds` windows every `hop_seconds`
    and keep the logits of every window. `batch_size` clips are decoded at a time; at most
    `max_windows` windows go through the network in one forward pass (GPU memory)."""
    sr = tagger.sample_rate
    total, win, hop = (int(round(s * sr)) for s in (clip_seconds, window_seconds, hop_seconds))
    starts = tile_starts(total, win, hop)
    k = len(starts)
    loader = DataLoader(_AudioDataset(items, sr, max(total, win)), batch_size=batch_size, shuffle=False,
                        num_workers=num_workers, collate_fn=_collate, pin_memory=tagger.device.type == "cuda")
    logits = np.zeros((len(items) * k, 527), np.float32)
    errors: dict[str, str] = {}
    t0 = time.time()
    for idx, wav, errs in tqdm(loader, total=len(loader), desc=f"windows[{tagger.name} {window_seconds:g}s]",
                               disable=not progress, unit="batch"):
        w = torch.stack([wav[:, s:s + win] for s in starts], dim=1).reshape(-1, win)  # (B*k, win)
        out = torch.cat([tagger.logits(w[i:i + max_windows]) for i in range(0, len(w), max_windows)])
        rows = (np.asarray(idx)[:, None] * k + np.arange(k)[None, :]).reshape(-1)
        logits[rows] = out.cpu().numpy()
        for i, e in zip(idx, errs):
            if e:
                errors[str(items[i].path)] = e
    if errors:
        tqdm.write(f"WARNING: {len(errors)} file(s) failed to load (embedded as silence), see meta['load_errors']")
    meta = {**cache_key(tagger.name, tagger.checkpoint_sha256, tagger.precision_tag, items,
                        clip_seconds=clip_seconds, window_seconds=window_seconds, hop_seconds=hop_seconds),
            "sample_rate": sr, "windows_per_clip": k, "audioset_map": tagger.audioset_map,
            "device": str(tagger.device), "torch": torch.__version__, "python": platform.python_version(),
            "created_unix": time.time(), "extract_seconds": round(time.time() - t0, 2), "load_errors": errors,
            **(extra_meta or {})}
    return WindowTable(logits=logits, clip=np.repeat(np.arange(len(items)), k),
                       start_s=np.tile(np.asarray(starts, np.float32) / sr, len(items)),
                       keys=np.array([it.key or str(it.path) for it in items], dtype=str),
                       labels=np.array([it.label for it in items], np.int64),
                       folds=np.array([it.fold for it in items], np.int64), meta=meta)


def extract_windows_cached(tagger_factory, items: list[AudioItem], cache_path: str | Path, *, overwrite: bool = False,
                           tagger_name: str, checkpoint_sha256: str, precision: str, **kwargs) -> WindowTable:
    """Reuse `cache_path` when its key matches; the tagger is only built (`tagger_factory()`) on a miss.
    `precision` is the tag the tagger will report ('fp32' or 'fp16-autocast')."""
    cache_path = Path(cache_path)
    if cache_path.exists() and not overwrite:
        table = WindowTable.load(cache_path)
        want = cache_key(tagger_name, checkpoint_sha256, precision, items, clip_seconds=kwargs["clip_seconds"],
                         window_seconds=kwargs["window_seconds"], hop_seconds=kwargs["hop_seconds"])
        have = {k: table.meta.get(k) for k in want}
        if have == want:
            print(f"Loaded cached windows: {cache_path} ({len(table.keys)} clips, {len(table.clip)} windows)")
            return table
        diff = {k: (have[k], want[k]) for k in want if have[k] != want[k]}
        raise SystemExit(f"{cache_path} was built with different settings {diff}; use --overwrite")
    table = extract_windows(tagger_factory(), items, **kwargs)
    table.save(cache_path)
    print(f"Saved {len(table.clip)} windows of {len(table.keys)} clips -> {cache_path}")
    return table
