"""Embedding sources (Strategy pattern): how a group of clips becomes an `EmbeddingTable`, with an .npz cache.

  ClipEmbeddings      whole clip in one pass (HEAR scene embedding, fp32): cache <prefix>_<model>_<group>.npz
  WindowedEmbeddings  device-style sliding windows through an `EmbeddingBackend` (fp32 torch / int8 LiteRT),
                      mean over windows: cache <prefix>_<model>_w<W>s_<fp32|int8>_<group>.npz

The network is loaded lazily (`LazyModel`), only when a cache is missing, so evaluations served
from caches never touch the GPU.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Callable

from .backends import BACKENDS, EmbeddingBackend
from .embeddings import AudioItem, EmbeddingTable


class LazyModel:
    """Calls `load()` on first use only and keeps the model."""

    def __init__(self, load: Callable):
        self._load, self._model = load, None

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def __call__(self):
        if self._model is None:
            self._model = self._load()
        return self._model


class EmbeddingSource(ABC):
    def __init__(self, model_name: str, model: LazyModel, cache_dir: str | Path = "cache", *, prefix: str,
                 batch_size: int = 32, num_workers: int = 2, progress: bool = True, overwrite: bool = False):
        self.model_name, self.model, self.cache_dir, self.prefix = model_name, model, Path(cache_dir), prefix
        self.batch_size, self.num_workers, self.progress, self.overwrite = batch_size, num_workers, progress, overwrite

    @abstractmethod
    def cache_path(self, group: str) -> Path: ...

    @abstractmethod
    def table(self, group: str, items: list[AudioItem], clip_seconds: float, *, label_names: list[str],
              extra_meta: dict) -> EmbeddingTable: ...

    @property
    def tag(self) -> str:
        """Suffix of result directory names ('' for the clip-level reference)."""
        return ""


class ClipEmbeddings(EmbeddingSource):
    def cache_path(self, group: str) -> Path:
        return self.cache_dir / f"{self.prefix}_{self.model_name}_{group}.npz"

    def table(self, group, items, clip_seconds, *, label_names, extra_meta):
        from .embeddings import extract_cached
        cache = self.cache_path(group)
        if cache.exists() and not self.overwrite and not self.model.loaded:
            # validate against the clip list without loading the network
            table = EmbeddingTable.load(cache)
            if table.keys.tolist() != [it.key for it in items] or table.meta.get("model") != self.model_name:
                raise SystemExit(f"{cache} does not match the current clip list / model; delete it to rebuild")
            return table
        return extract_cached(self.model(), items, cache, overwrite=self.overwrite,
                              batch_size=self.batch_size, num_workers=self.num_workers, clip_seconds=clip_seconds,
                              label_names=label_names, progress=self.progress, extra_meta=extra_meta)


class WindowedEmbeddings(EmbeddingSource):
    def __init__(self, model_name, model, cache_dir="cache", *, prefix: str, window_seconds: float, backend: str,
                 tflite: str | None = None, threads: int = 4, **kwargs):
        super().__init__(model_name, model, cache_dir, prefix=prefix, **kwargs)
        self.window_seconds, self.backend_cls = window_seconds, BACKENDS.get(backend)
        self.tflite, self.threads = tflite, threads

    @property
    def tag(self) -> str:
        return f"_w{self.window_seconds:g}s_{self.backend_cls.precision}"

    def cache_path(self, group: str) -> Path:
        return self.cache_dir / f"{self.prefix}_{self.model_name}{self.tag}_{group}.npz"

    def new_backend(self) -> EmbeddingBackend:
        """A fresh backend per group, so its diagnostics (e.g. int8 saturation) are per group."""
        return self.backend_cls.from_options(self.model(), window_seconds=self.window_seconds,
                                             tflite=self.tflite, threads=self.threads)

    def table(self, group, items, clip_seconds, *, label_names, extra_meta):
        from .anomaly.windowed import windowed_clip_embeddings
        cache = self.cache_path(group)
        if cache.exists() and not self.overwrite:
            table = EmbeddingTable.load(cache)
            if table.keys.tolist() != [it.key for it in items]:
                raise SystemExit(f"{cache} does not match the clip list; delete it to rebuild")
            return table
        backend = self.new_backend()
        table = windowed_clip_embeddings(backend, items, clip_seconds=clip_seconds,
                                         window_seconds=self.window_seconds, batch_size=self.batch_size,
                                         num_workers=self.num_workers, progress=self.progress,
                                         label_names=label_names, extra_meta=extra_meta)
        table.save(cache)
        sat = (f"  (input clipped {table.meta['input_clipped_frac']:.4%}, outputs saturated "
               f"{table.meta['output_saturated_frac']:.4%})" if "input_clipped_frac" in table.meta else "")
        print(f"saved {cache}{sat}")
        return table
