"""Prepared real-world recordings and their labels.

A store is a set of folders, relative to the repository root:
    results/<name>/<slug>/          pcm.npy (int16, 32 kHz: what the model hears), meta.json, part_XX.{mp3,png},
                                    features_<model>.npz (int8 feature-model outputs), model_<model>.json (detector
                                    output for the review app), video.mp4 (optional)
    research/<name>_labels/<slug>.json      the user's labels and alert verdicts (review app)
    results/<name>_removed/<slug>/          recordings the user removed, with everything that belonged to them
    research/<name>_removed.json            why and when they were removed
"real_life" holds the YouTube recordings; "false_alarm_review_<bundle>" the false alarms of one detector, cut from the
dataset backgrounds.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from ..audio import load_audio, tile_starts, to_int16
from .spectrogram import spectrogram_png

SR = 32000
SLUG = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
VIDEO_LIST = Path("research/real_vids.txt")  # "url - name" lines (the user's list of YouTube videos)


def slug_of(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", path.stem)[:80]


def write_json(path: Path, doc, indent: int | None = 1, sort_keys: bool = False) -> None:
    """Atomic JSON write (the review app may read the file at any time)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, suffix=".tmp", delete=False, encoding="utf-8") as f:
        json.dump(doc, f, indent=indent, ensure_ascii=False, sort_keys=sort_keys)
        f.write("\n")
    os.replace(f.name, path)


def listed_videos() -> list[dict]:
    """research/real_vids.txt, one video per line: "url - name" (also "url = name"), or with clips to cut,
    "url - (m:ss - m:ss) (m:ss - m:ss) - file.mp4". ranges: [(start s, end s)]."""
    out = []
    for line in (VIDEO_LIST.read_text().splitlines() if VIDEO_LIST.exists() else []):
        if not line.startswith("http"):
            continue
        fields = [f.strip() for f in re.split(r"\s+[-=](?=\s)", line)]
        ranges = [(int(a) * 60 + int(b), int(c) * 60 + int(d))
                  for a, b, c, d in re.findall(r"\(\s*(\d+):(\d+)\s*[-:]\s*(\d+):(\d+)\s*\)", line)]
        vid = re.search(r"(?:v=|shorts/)([A-Za-z0-9_-]{11})", fields[0])
        out.append({"url": fields[0], "id": vid[1] if vid else None, "name": fields[-1] if len(fields) > 1 else "",
                    "ranges": ranges})
    return out


def youtube_url(stem: str) -> str | None:
    for v in listed_videos():
        name = v["name"]
        if name == stem or Path(name).stem == stem or name.startswith(stem + "."):
            return v["url"]
    return None


@dataclass(frozen=True)
class RecordingStore:
    name: str
    root: Path
    labels: Path
    removed: Path
    removed_log: Path

    @classmethod
    def named(cls, name: str = "real_life") -> "RecordingStore":
        return cls(name, Path("results") / name, Path("research") / f"{name}_labels", Path("results") / f"{name}_removed",
                   Path("research") / f"{name}_removed.json")

    # ------------------------------------------------------------------------------------------- recordings
    def slugs(self) -> list[str]:
        return sorted(p.parent.name for p in self.root.glob("*/meta.json"))

    def path(self, slug: str) -> Path:
        if not SLUG.match(slug):
            raise ValueError(f"invalid recording name {slug!r}")
        return self.root / slug

    def meta(self, slug: str) -> dict:
        return json.loads((self.path(slug) / "meta.json").read_text())

    def pcm(self, slug: str) -> np.ndarray:
        return np.load(self.path(slug) / "pcm.npy")

    def labels_of(self, slug: str) -> dict | None:
        f = self.labels / f"{slug}.json"
        return json.loads(f.read_text()) if f.exists() else None

    def model_file(self, slug: str, model: str) -> Path:
        return self.path(slug) / f"model_{model}.json"

    def features_file(self, slug: str, model: str) -> Path:
        return self.path(slug) / f"features_{model}.npz"

    def models(self, slug: str) -> list[str]:
        """Models with an output for this recording."""
        return sorted(p.stem[len("model_"):] for p in self.path(slug).glob("model_*.json"))

    def window_starts(self, slug: str, window_s: float, hop_s: float) -> list[float]:
        n = len(np.load(self.path(slug) / "pcm.npy", mmap_mode="r"))
        return [s / SR for s in tile_starts(n, int(window_s * SR), int(hop_s * SR))]

    # -------------------------------------------------------------------------------------------------- prepare
    def prepare(self, src: Path, parts: int = 10, slug: str | None = None, title: str | None = None) -> str:
        """Decodes `src` as the model hears it (channel mean, 32 kHz, int16) and writes pcm.npy, meta.json and per
        display part one MP3 (one gain for the whole file) and one log-mel image."""
        import soundfile as sf
        import torch

        from ..models.frontend import LogMelFrontend
        src = Path(src)
        slug = slug or slug_of(src)
        out = self.path(slug)
        out.mkdir(parents=True, exist_ok=True)
        pcm = to_int16(load_audio(src, SR))
        np.save(out / "pcm.npy", pcm)
        dur = len(pcm) / SR
        edges = np.linspace(0.0, dur, parts + 1)
        listen = pcm.astype(np.float32) / 32768.0
        gain = 0.89 / max(float(np.abs(listen).max()), 1e-6)
        fe = LogMelFrontend().eval()
        meta_parts = []
        for i in range(parts):
            a, b = int(round(edges[i] * SR)), int(round(edges[i + 1] * SR))
            seg = listen[a:b]
            sf.write(out / f"part_{i + 1:02d}.mp3", seg * gain, SR, format="MP3")
            with torch.inference_mode():
                mel = fe(torch.from_numpy(seg)[None]).numpy()[0]
            spectrogram_png(out / f"part_{i + 1:02d}.png", mel)
            meta_parts.append({"index": i + 1, "start": a / SR, "end": b / SR, "audio": f"part_{i + 1:02d}.mp3",
                               "image": f"part_{i + 1:02d}.png"})
        source = src.resolve()
        here = Path.cwd().resolve()
        meta = {"slug": slug, "source_file": str(source.relative_to(here)) if source.is_relative_to(here) else str(source),
                "title": title or src.stem, "youtube": youtube_url(src.stem), "duration": dur, "sample_rate": SR,
                "listening_gain": gain, "parts": meta_parts}
        write_json(out / "meta.json", meta)
        return slug

    # ----------------------------------------------------------------------------------------- remove / restore
    def _removed_entries(self) -> list:
        return json.loads(self.removed_log.read_text()) if self.removed_log.exists() else []

    def removed_list(self) -> list[dict]:
        return self._removed_entries()

    def _belongings(self, slug: str) -> list[tuple[Path, str]]:
        """(path, name inside <removed>/<slug>/) of everything that belongs to one recording."""
        out = [(self.path(slug), "results"), (self.labels / f"{slug}.json", "labels.json")]
        meta = self.path(slug) / "meta.json"
        if meta.exists():
            src = Path(json.loads(meta.read_text())["source_file"])
            out += [(src, "source/" + src.name),
                    (src.with_name(src.name + ":Zone.Identifier"), "source/" + src.name + ":Zone.Identifier")]
            if src.parent.name == "clips":  # a clip of a long video: its sidecar (source video, start, end)
                out.append((src.with_suffix(".json"), "source/" + src.with_suffix(".json").name))
        return out

    def remove(self, slug: str, reason: str) -> dict:
        """Moves the recording, its labels and its source audio out of the way (nothing is deleted)."""
        meta = self.meta(slug)
        dest = self.removed / slug
        if dest.exists():
            raise FileExistsError(f"{dest} already exists")
        moved = []
        for src, name in self._belongings(slug):
            if src.exists():
                (dest / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dest / name))
                moved.append({"from": str(src), "to": str(dest / name)})
        entry = {"slug": slug, "title": meta["title"], "youtube": meta.get("youtube"), "reason": reason,
                 "removed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "moved": moved}
        write_json(self.removed_log, [e for e in self._removed_entries() if e["slug"] != slug] + [entry])
        return entry

    def restore(self, slug: str) -> None:
        log = self._removed_entries()
        entry = next(e for e in log if e["slug"] == slug)
        for m in entry["moved"]:
            if Path(m["from"]).exists():
                raise FileExistsError(f"{m['from']} exists again; restore by hand")
        for m in entry["moved"]:
            Path(m["from"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(m["to"], m["from"])
        shutil.rmtree(self.removed / slug, ignore_errors=True)  # only empty folders are left
        write_json(self.removed_log, [e for e in log if e["slug"] != slug])
