"""Read a user-selected audio collection without importing its files into Recordings."""
from __future__ import annotations

import io
import json
import math
import os
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from ..audio import AUDIO_EXTENSIONS, load_audio, to_int16
from ..sdk import check_cancelled
from .store import SR


@dataclass(frozen=True)
class Dataset:
    root: Path
    files: tuple[str, ...]
    annotations: dict[str, Path]
    split: str = ""

    @property
    def name(self):
        return f"CochlScene {self.split}" if self.split else self.root.name or str(self.root)

    def recordings(self, cancel):
        with _archive(self.root) if self.split else nullcontext() as archive:
            for name in self.files:
                check_cancelled(cancel)
                try:
                    if archive is None:
                        source = self.root / name
                    else:
                        # Official 10-second PCM files are under 1 MiB.
                        if archive.getinfo(name).file_size > 4 * 1024**2:
                            raise ValueError("Unexpected CochlScene member size")
                        source = io.BytesIO(archive.read(name))
                    pcm = to_int16(load_audio(source, SR))
                    if not len(pcm):
                        raise ValueError("Empty recording")
                    labels = _events(self.annotations.get(name), len(pcm) / SR)
                except (OSError, ValueError, RuntimeError, KeyError) as exc:
                    raise ValueError(f"{name} · {exc}") from exc
                yield pcm, labels


@contextmanager
def _archive(root):
    from ..datasets.zipvolumes import SplitZip, VolumeReader
    parts = sorted(root.glob("CochlScene.z[0-9][0-9]"))
    last = root / "CochlScene.zip"
    if parts:
        with VolumeReader([*parts, last]) as stream, SplitZip(stream) as archive:
            yield archive
    else:
        with ZipFile(last) as archive:
            yield archive


def scan(root: Path, cancel=None) -> list[Dataset]:
    """Return one folder or the available splits of an official CochlScene archive."""
    root = root.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose a dataset folder.")
    if (root / "CochlScene.zip").is_file():
        from ..datasets.cochlscene import SPLITS, parse_member
        grouped = {key: [] for key in SPLITS}
        with _archive(root) as archive:
            for name in archive.namelist():
                check_cancelled(cancel)
                if clip := parse_member(name):
                    grouped[clip.split].append(name)
        datasets = [Dataset(root, tuple(sorted(files)), {}, key) for key, files in grouped.items() if files]
        if datasets:
            return datasets
        raise ValueError("No CochlScene WAV files in the archive.")

    def failed(error):
        raise error

    names, annotations = [], {}
    for folder, dirs, files in os.walk(root, onerror=failed):
        dirs[:] = sorted(x for x in dirs if not x.startswith("."))
        for file in sorted(files):
            check_cancelled(cancel)
            audio = Path(folder) / file
            if file.startswith(".") or audio.suffix.lower() not in AUDIO_EXTENSIONS or audio.is_symlink():
                continue
            name = audio.relative_to(root).as_posix()
            names.append(name)
            label = audio.with_suffix(".json")
            if label.is_file() and not label.is_symlink():
                annotations[name] = label
    if not names:
        raise ValueError("No supported audio files in this folder.")
    if len(set(annotations.values())) != len(annotations):
        raise ValueError("Two audio files share a label file. Give each file a unique name.")
    return [Dataset(root, tuple(names), annotations)]


def _events(path, duration):
    if path is None:
        return None
    doc = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(doc, dict) or not isinstance(doc.get("events"), list):
        raise ValueError(f"{path.name} · expected an events list")
    events = []
    for row in doc["events"]:
        if not isinstance(row, dict):
            raise ValueError(f"{path.name} · invalid event")
        key, start, end = (row.get(k) for k in ("hazard", "start", "end"))
        if (not isinstance(key, str) or not key.strip() or not key.isprintable() or len(key) > 200
                or not all(type(t) in (int, float) and math.isfinite(t) for t in (start, end))
                or not 0 <= start < end <= duration + 0.001):
            raise ValueError(f"{path.name} · expected hazard and 0 ≤ start < end ≤ {duration:g} s")
        events.append(dict(hazard=key, start=float(start), end=float(end)))
    return {"events": events}
