"""Device-style clip embeddings from sliding windows, with an fp32 (PyTorch) or int8 (LiteRT) backbone.

For every clip: pad/truncate to `clip_seconds`, cut ~50 %-overlapping `window_seconds` windows
(`embeddings.window_starts`), and for each window compute
    [mel_avgs (float, from the log-mel front-end - C code on the device) | b5 | b11 | b13 | b15]
plus the pooled final features. The clip embedding is the mean over windows. With backend="litert"
the block / pooled features come from the exported int8 TFLite model (dequantized), exactly what
the device would see; backend="torch" is the fp32 control on identical windows.
"""
from __future__ import annotations

import numpy as np
import torch
from torch.utils.data import DataLoader
from tqdm import tqdm

from ..embeddings import AudioItem, EmbeddingTable, _AudioDataset, _collate, window_starts
from ..models.extractor import EfficientATExtractor


@torch.inference_mode()
def windowed_clip_embeddings(model: EfficientATExtractor, items: list[AudioItem], *, clip_seconds: float,
                             window_seconds: float, backend: str = "torch", runner=None, batch_size: int = 16,
                             num_workers: int = 4, progress: bool = True, label_names=None,
                             extra_meta: dict | None = None) -> EmbeddingTable:
    if backend not in ("torch", "litert"):
        raise ValueError("backend must be torch | litert")
    sr = model.sample_rate
    total, win = int(round(clip_seconds * sr)), int(round(window_seconds * sr))
    starts = window_starts(total, win)
    n_frames = model.frontend.num_frames(win)
    if backend == "litert" and runner.n_frames != n_frames:
        raise ValueError(f"front-end gives {n_frames} frames per window, TFLite model expects {runner.n_frames}")
    collect = model.net.collect_component_ids
    loader = DataLoader(_AudioDataset(items, sr, total), batch_size=batch_size, shuffle=False,
                        num_workers=num_workers, collate_fn=_collate)
    emb = np.zeros((len(items), model.embedding_dim), np.float32)
    pooled = np.zeros((len(items), model.net.pooled_dim), np.float32)
    errors = {}
    for idx, wav, errs in tqdm(loader, total=len(loader), disable=not progress, unit="batch",
                               desc=f"{backend}[{model.spec.name} {window_seconds:g}s]"):
        w = torch.stack([wav[:, s:s + win] for s in starts], dim=1)  # (B, k, win)
        b, k, _ = w.shape
        mel = model.frontend(w.reshape(b * k, win).to(model.device))  # (B*k, n_mels, n_frames), fp32
        mel_avgs = mel.mean(dim=2).cpu().numpy()
        if backend == "torch":
            _, feats = model.net(mel.unsqueeze(1))
            blocks = torch.cat(feats["block_features"], dim=1).cpu().numpy()
            pool = feats["classifier_features"][0].cpu().numpy()
        else:
            outs = [runner(m) for m in mel.cpu().numpy()]
            blocks = np.stack([np.concatenate([o[f"b{c}"] for c in collect]) for o in outs])
            pool = np.stack([o["pooled"] for o in outs])
        e = np.concatenate([mel_avgs, blocks], axis=1).reshape(b, k, -1).mean(axis=1)
        emb[idx] = e
        pooled[idx] = pool.reshape(b, k, -1).mean(axis=1)
        for i, err in zip(idx, errs):
            if err:
                errors[str(items[i].path)] = err
    meta = {"model": model.spec.name, "backend": backend, "window_seconds": window_seconds,
            "clip_seconds": clip_seconds, "n_windows": len(starts), "aggregation": "mean over windows",
            "load_errors": errors, **(extra_meta or {})}
    if backend == "litert":
        meta |= {"tflite": str(runner.path), **runner.saturation()}
    return EmbeddingTable(emb, np.zeros((len(items), 0), np.float32), pooled,
                          np.array([it.key or str(it.path) for it in items]),
                          np.array([it.label for it in items], dtype=np.int64),
                          np.array([it.fold for it in items], dtype=np.int64), list(label_names or []), meta)
