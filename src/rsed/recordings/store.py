"""Workspace recordings and annotations, with explicit paths for temporary stores."""
from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..workspace import Project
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

    project: Project | None = None

    @classmethod
    def named(cls, name: str | Path = "real_life") -> "RecordingStore":
        return cls.from_project(Project.current(name))

    @classmethod
    def from_project(cls, project: Project) -> "RecordingStore":
        return cls(project.name, project.path / "recordings", project.path / "annotations", project)

    @property
    def benchmarks(self) -> Path:
        return self.project.path / "benchmarks" if self.project else self.root / ".benchmarks"

    @property
    def alert_log(self) -> Path:
        return self.project.path / "alerts.csv" if self.project else self.root / ".alerts.csv"

    @property
    def comparisons(self) -> Path:
        return self.project.path / "comparisons" if self.project else self.root / ".comparisons"

    def predictions(self, slug: str) -> Path:
        folder = self.path(slug)
        return self.project.path / "predictions" / slug if self.project else folder

    def portable(self, slug: str) -> Path:
        return self.predictions(slug) if self.project else self.path(slug) / "predictions"

    def reports(self, slug: str) -> Path:
        folder = self.path(slug)
        return self.project.path / "reports" / slug if self.project else folder

    def cache(self, slug: str) -> Path:
        folder = self.path(slug)
        return self.project.path / "cache" / slug if self.project else folder

    # ------------------------------------------------------------------------------------------- recordings
    def slugs(self) -> list[str]:
        return sorted(p.parent.name for p in self.root.glob("*/meta.json") if SLUG.fullmatch(p.parent.name))

    def path(self, slug: str) -> Path:
        if not SLUG.match(slug):
            raise ValueError(f"invalid recording name {slug!r}")
        path = self.root / slug
        if path.is_symlink():
            raise ValueError(f"Linked recording folder: {slug}")
        return path

    def meta(self, slug: str) -> dict:
        return json.loads((self.path(slug) / "meta.json").read_text(encoding="utf-8"))

    def pcm(self, slug: str) -> np.ndarray:
        return np.load(self.path(slug) / "pcm.npy")

    def labels_of(self, slug: str) -> dict | None:
        f = self.labels / f"{slug}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None

    def model_file(self, slug: str, model: str) -> Path:
        return self.predictions(slug) / f"model_{model}.json"

    def features_file(self, slug: str, model: str) -> Path:
        return self.cache(slug) / f"features_c_{model}.npz"

    def models(self, slug: str) -> list[str]:
        """Available outputs, with the default detector first for the review app."""
        from ..detector import DEFAULT_BUNDLE
        names = (p.stem[len("model_"):] for p in self.predictions(slug).glob("model_*.json"))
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
        info = sf.info(src)
        if (info.samplerate, info.channels, info.subtype) == (SR, 1, "PCM_16") and info.frames:
            # A microphone recording can last for hours. Its samples are copied without loading them all.
            pcm = np.lib.format.open_memmap(out / "pcm.npy", "w+", np.int16, (info.frames,))
            with sf.SoundFile(src) as f:
                for a in range(0, len(pcm), 60 * SR):
                    f.read(dtype="int16", out=pcm[a:a + 60 * SR])
            pcm.flush()
        else:
            pcm = to_int16(load_audio(src, SR))
            if not pcm.size:
                raise ValueError("empty audio file")
            np.save(out / "pcm.npy", pcm)
        parts = min(parts, len(pcm))
        dur = len(pcm) / SR
        edges = np.linspace(0.0, dur, parts + 1)
        edges = [int(round(edge * SR)) for edge in edges]
        peak = max(int(np.abs(pcm[a:b].astype(np.int32)).max(initial=0)) for a, b in zip(edges, edges[1:]))
        gain = 0.89 / max(peak / 32768.0, 1e-6)
        meta_parts = []
        for i in range(parts):
            a, b = edges[i], edges[i + 1]
            seg = pcm[a:b].astype(np.float32) / 32768.0
            sf.write(out / f"part_{i + 1:02d}.mp3", seg * gain, SR, format="MP3")
            mel = log_mel(pcm[a:b])
            spectrogram_png(out / f"part_{i + 1:02d}.png", mel)
            meta_parts.append({"index": i + 1, "start": a / SR, "end": b / SR, "audio": f"part_{i + 1:02d}.mp3",
                               "image": f"part_{i + 1:02d}.png"})
        source = src.resolve()
        meta = {"slug": slug, "source_file": str(source),
                "title": title or src.stem, "duration": dur, "sample_rate": SR,
                "listening_gain": gain, "parts": meta_parts}
        write_json(out / "meta.json", meta)
        return slug
