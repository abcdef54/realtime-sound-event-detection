"""Prepared real-world recordings and their labels.

A store is a set of folders, relative to the working directory:
    results/<name>/<slug>/          pcm.npy (int16, 32 kHz: what the model hears), meta.json, part_XX.{mp3,png},
                                    features_c_<model>.npz (int8 feature-model outputs), model_<model>.json (detector
                                    output for the review app), video.mp4 (optional)
    results/<name>/.labels/<slug>.json      user labels and alert verdicts
    results/<name>/.benchmarks/             evaluation and replay summaries
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..audio import load_audio, tile_starts, to_int16
from .spectrogram import spectrogram_png

SR = 32000
SLUG = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def slug_of(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", path.stem)[:80]


def write_json(path: Path, doc, indent: int | None = 1, sort_keys: bool = False) -> None:
    """Atomic JSON write (the review app may read the file at any time)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, suffix=".tmp", delete=False, encoding="utf-8") as f:
        json.dump(doc, f, indent=indent, ensure_ascii=False, sort_keys=sort_keys)
        f.write("\n")
    os.replace(f.name, path)


@dataclass(frozen=True)
class RecordingStore:
    name: str
    root: Path
    labels: Path

    @classmethod
    def named(cls, name: str = "real_life") -> "RecordingStore":
        root = Path("results") / name
        return cls(name, root, root / ".labels")

    @property
    def benchmarks(self) -> Path:
        return self.root / ".benchmarks"

    # ------------------------------------------------------------------------------------------- recordings
    def slugs(self) -> list[str]:
        return sorted(p.parent.name for p in self.root.glob("*/meta.json") if SLUG.fullmatch(p.parent.name))

    def path(self, slug: str) -> Path:
        if not SLUG.match(slug):
            raise ValueError(f"invalid recording name {slug!r}")
        return self.root / slug

    def meta(self, slug: str) -> dict:
        return json.loads((self.path(slug) / "meta.json").read_text(encoding="utf-8"))

    def pcm(self, slug: str) -> np.ndarray:
        return np.load(self.path(slug) / "pcm.npy")

    def labels_of(self, slug: str) -> dict | None:
        f = self.labels / f"{slug}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None

    def model_file(self, slug: str, model: str) -> Path:
        return self.path(slug) / f"model_{model}.json"

    def features_file(self, slug: str, model: str) -> Path:
        return self.path(slug) / f"features_c_{model}.npz"

    def models(self, slug: str) -> list[str]:
        """Available outputs, with the default detector first for the review app."""
        from ..detector import DEFAULT_BUNDLE
        names = (p.stem[len("model_"):] for p in self.path(slug).glob("model_*.json"))
        return sorted(names, key=lambda name: (name != DEFAULT_BUNDLE, name))

    def window_starts(self, slug: str, window_s: float, hop_s: float) -> list[float]:
        n = len(np.load(self.path(slug) / "pcm.npy", mmap_mode="r"))
        return [s / SR for s in tile_starts(n, int(window_s * SR), int(hop_s * SR))]

    # -------------------------------------------------------------------------------------------------- prepare
    def prepare(self, src: Path, parts: int = 10, slug: str | None = None, title: str | None = None) -> str:
        """Decodes `src` as the model hears it (channel mean, 32 kHz, int16) and writes pcm.npy, meta.json and per
        display part one MP3 (one gain for the whole file) and one log-mel image."""
        import soundfile as sf
        from ..runtime.mel import log_mel
        src = Path(src)
        slug = slug or slug_of(src)
        out = self.path(slug)
        out.mkdir(parents=True, exist_ok=True)
        pcm = to_int16(load_audio(src, SR))
        if not pcm.size:
            raise ValueError("empty audio file")
        parts = min(parts, len(pcm))
        np.save(out / "pcm.npy", pcm)
        dur = len(pcm) / SR
        edges = np.linspace(0.0, dur, parts + 1)
        listen = pcm.astype(np.float32) / 32768.0
        gain = 0.89 / max(float(np.abs(listen).max()), 1e-6)
        meta_parts = []
        for i in range(parts):
            a, b = int(round(edges[i] * SR)), int(round(edges[i + 1] * SR))
            seg = listen[a:b]
            sf.write(out / f"part_{i + 1:02d}.mp3", seg * gain, SR, format="MP3")
            mel = log_mel(pcm[a:b])
            spectrogram_png(out / f"part_{i + 1:02d}.png", mel)
            meta_parts.append({"index": i + 1, "start": a / SR, "end": b / SR, "audio": f"part_{i + 1:02d}.mp3",
                               "image": f"part_{i + 1:02d}.png"})
        source = src.resolve()
        here = Path.cwd().resolve()
        meta = {"slug": slug, "source_file": str(source.relative_to(here)) if source.is_relative_to(here) else str(source),
                "title": title or src.stem, "duration": dur, "sample_rate": SR,
                "listening_gain": gain, "parts": meta_parts}
        write_json(out / "meta.json", meta)
        return slug
