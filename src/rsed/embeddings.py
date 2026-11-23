"""Batch embedding/logit extraction with `.npz` caching.

The cache stores, per clip: HEAR embedding, AudioSet logits, pooled classifier features (`clf1`),
file path, integer label (-1 = none), fold (-1 = none) and a JSON metadata blob (model, checkpoint
hash, front-end config, embedding layout, clip length, precision, library versions). A cache is
reused only if the stored "cache key" (model + checkpoint + clip length + precision + file list)
matches the request, so stale caches are never silently mixed in.
"""
from __future__ import annotations

import hashlib
import json
import platform
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm

from .audio import load_audio, pad_or_truncate
from .models.extractor import EfficientATExtractor


@dataclass
class AudioItem:
    path: Path
    label: int = -1
    fold: int = -1
    key: str = ""  # stable identifier stored in the cache (defaults to the path)


@dataclass
class EmbeddingTable:
    """In-memory view of a cache file; the input for downstream heads and evaluation."""

    embeddings: np.ndarray  # (N, D) float32
    logits: np.ndarray  # (N, 527) float32
    clf1: np.ndarray  # (N, P) float32
    keys: np.ndarray  # (N,) str
    labels: np.ndarray  # (N,) int64, -1 = unlabeled
    folds: np.ndarray  # (N,) int64, -1 = none
    label_names: list[str] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.keys)

    def subset(self, mask: np.ndarray) -> "EmbeddingTable":
        return EmbeddingTable(self.embeddings[mask], self.logits[mask], self.clf1[mask], self.keys[mask],
                              self.labels[mask], self.folds[mask], self.label_names, self.meta)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.stem + ".tmp.npz")
        np.savez_compressed(tmp, embeddings=self.embeddings, logits=self.logits, clf1=self.clf1,
                            keys=self.keys.astype(str), labels=self.labels, folds=self.folds,
                            label_names=np.array(self.label_names, dtype=str),
                            meta_json=np.array(json.dumps(self.meta)))
        tmp.replace(path)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "EmbeddingTable":
        with np.load(path, allow_pickle=False) as z:
            return cls(z["embeddings"], z["logits"], z["clf1"], z["keys"], z["labels"], z["folds"],
                       [str(s) for s in z["label_names"]], json.loads(str(z["meta_json"])))


class _AudioDataset(Dataset):
    def __init__(self, items: list[AudioItem], sample_rate: int, clip_samples: int | None):
        self.items, self.sample_rate, self.clip_samples = items, sample_rate, clip_samples

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, i: int):
        try:
            wav = load_audio(self.items[i].path, self.sample_rate)
            err = ""
        except Exception as e:  # a corrupt file must not kill a long extraction run
            wav, err = np.zeros(self.clip_samples or self.sample_rate, dtype=np.float32), f"{type(e).__name__}: {e}"
        if self.clip_samples is not None:
            wav = pad_or_truncate(wav, self.clip_samples)
        return i, torch.from_numpy(wav), err


def _collate(batch):
    idx = [b[0] for b in batch]
    lengths = {b[1].shape[0] for b in batch}
    if len(lengths) != 1:
        raise RuntimeError("variable-length clips in one batch; set clip_seconds or batch_size=1")
    return idx, torch.stack([b[1] for b in batch]), [b[2] for b in batch]


def cache_key(model: EfficientATExtractor, items: list[AudioItem], clip_samples: int | None) -> dict:
    files_digest = hashlib.sha256("\n".join(f"{it.key or it.path}|{it.label}|{it.fold}"
                                            for it in items).encode()).hexdigest()
    return {
        "model": model.spec.name,
        "checkpoint_sha256": model.spec.sha256,
        "hear_config": model.spec.hear_config_name,
        "clip_samples": clip_samples,
        "precision": "fp16-autocast" if model._use_fp16() else "fp32",
        "files_sha256": files_digest,
        "n_items": len(items),
    }


def extract(model: EfficientATExtractor, items: list[AudioItem], *, batch_size: int = 32,
            num_workers: int = 2, clip_seconds: float | None = None, label_names: list[str] | None = None,
            progress: bool = True, extra_meta: dict | None = None) -> EmbeddingTable:
    """Run the model over `items`; clip-level ('scene') outputs for every file."""
    sr = model.sample_rate
    clip_samples = int(round(clip_seconds * sr)) if clip_seconds else None
    if clip_samples is None and batch_size != 1:
        # without a fixed clip length the files can have different lengths -> cannot be stacked
        batch_size = 1
    loader = DataLoader(_AudioDataset(items, sr, clip_samples), batch_size=batch_size, shuffle=False,
                        num_workers=num_workers, collate_fn=_collate,
                        pin_memory=model.device.type == "cuda", persistent_workers=False)
    n = len(items)
    emb = np.zeros((n, model.embedding_dim), np.float32)
    logits = np.zeros((n, model.net.num_classes), np.float32)
    clf1 = np.zeros((n, model.net.pooled_dim), np.float32)
    errors: dict[str, str] = {}
    t0 = time.time()
    for idx, wav, errs in tqdm(loader, total=len(loader), desc=f"extract[{model.spec.name}]",
                               disable=not progress, unit="batch"):
        out = model.scene(wav)
        emb[idx] = out["embedding"].cpu().numpy()
        logits[idx] = out["logits"].cpu().numpy()
        clf1[idx] = out["clf1"].cpu().numpy()
        for i, e in zip(idx, errs):
            if e:
                errors[str(items[i].path)] = e
    elapsed = time.time() - t0
    if errors:
        tqdm.write(f"WARNING: {len(errors)} file(s) failed to load and were embedded as silence; "
                   "see meta['load_errors'].")

    meta = {
        **cache_key(model, items, clip_samples),
        "sample_rate": sr,
        "embedding_dim": model.embedding_dim,
        "embedding_layout": [[s.name, s.start, s.stop] for s in model.layout],
        "frontend": asdict(model.spec.frontend),
        "device": str(model.device),
        "torch": torch.__version__,
        "python": platform.python_version(),
        "created_unix": time.time(),
        "extract_seconds": round(elapsed, 2),
        "load_errors": errors,
        **(extra_meta or {}),
    }
    return EmbeddingTable(
        embeddings=emb, logits=logits, clf1=clf1,
        keys=np.array([it.key or str(it.path) for it in items], dtype=str),
        labels=np.array([it.label for it in items], dtype=np.int64),
        folds=np.array([it.fold for it in items], dtype=np.int64),
        label_names=list(label_names or []), meta=meta,
    )


def extract_cached(model: EfficientATExtractor, items: list[AudioItem], cache_path: str | Path | None,
                   *, overwrite: bool = False, **kwargs) -> EmbeddingTable:
    """`extract`, but reuse `cache_path` if it was produced with the same model/files/settings."""
    if cache_path is not None and Path(cache_path).exists() and not overwrite:
        table = EmbeddingTable.load(cache_path)
        clip_seconds = kwargs.get("clip_seconds")
        clip_samples = int(round(clip_seconds * model.sample_rate)) if clip_seconds else None
        want = cache_key(model, items, clip_samples)
        have = {k: table.meta.get(k) for k in want}
        if have == want:
            print(f"Loaded cached embeddings: {cache_path} ({len(table)} clips)")
            return table
        diff = {k: (have[k], want[k]) for k in want if have[k] != want[k]}
        raise RuntimeError(f"Cache {cache_path} was built with different settings {diff}. "
                           "Use --overwrite or a different --out path.")
    table = extract(model, items, **kwargs)
    if cache_path is not None:
        table.save(cache_path)
        print(f"Saved {len(table)} embeddings -> {cache_path}")
    return table


def window_starts(total: int, win: int) -> list[int]:
    """Start samples of ~50 %-overlapping windows that tile [0, total) (last window ends at `total`)."""
    if win >= total:
        return [0]
    import math
    n = math.ceil((total - win) / (win / 2)) + 1
    return [int(round(x)) for x in np.linspace(0, total - win, n)]


@torch.inference_mode()
def extract_windowed_logits(model: EfficientATExtractor, items: list[AudioItem], *, clip_seconds: float,
                            window_seconds: float, batch_size: int = 32, num_workers: int = 2,
                            progress: bool = True) -> np.ndarray:
    """Per-clip AudioSet logits from sliding windows: every clip is padded/truncated to
    `clip_seconds`, cut into ~50 %-overlapping `window_seconds` windows, and the clip score is the
    max over windows of each class probability (returned in logit space)."""
    sr = model.sample_rate
    total, win = int(round(clip_seconds * sr)), int(round(window_seconds * sr))
    starts = window_starts(total, win)
    loader = DataLoader(_AudioDataset(items, sr, total), batch_size=batch_size, shuffle=False,
                        num_workers=num_workers, collate_fn=_collate)
    out = np.zeros((len(items), model.net.num_classes), np.float32)
    for idx, wav, _ in tqdm(loader, total=len(loader), desc=f"windows[{model.spec.name} {window_seconds:g}s]",
                            disable=not progress, unit="batch"):
        w = torch.stack([wav[:, s:s + win] for s in starts], dim=1)  # (B, k, win)
        b, k, _ = w.shape
        p = torch.sigmoid(model.forward(w.reshape(b * k, win))["logits"]).reshape(b, k, -1).amax(1)
        p = p.clamp(1e-7, 1 - 1e-7)
        out[idx] = torch.log(p / (1 - p)).cpu().numpy()
    return out
