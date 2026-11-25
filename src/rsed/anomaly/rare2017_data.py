"""Metadata and per-window embedding cache for the TUT Rare 2017 benchmark."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import torch
from tqdm import tqdm

from ..audio import load_audio, pad_or_truncate
from ..config import get_spec
from ..models import EfficientATExtractor

CLASSES = ("babycry", "glassbreak", "gunshot")
SPLITS = ("devtrain", "devtest", "evaltest")
CLIP_SECONDS = 30


@dataclass(frozen=True)
class Mixture:
    path: Path
    target: str
    recording: str
    background: str
    scene: str
    onset: float | None
    offset: float | None
    ebr: float | None

    @property
    def positive(self) -> bool:
        return self.onset is not None


def _recipes(path: Path) -> dict[str, dict[str, str]]:
    """Read the scalar fields from each entry in the published mixture recipes."""
    entries = []
    for line in path.read_text().splitlines():
        if line.startswith("- "):
            entries.append({})
        if line.startswith(("- ", "  ")) and entries:
            key, sep, value = line[2:].partition(": ")
            if sep and key.isidentifier():
                entries[-1][key] = value.strip().strip('"')
    return {entry["mixture_audio_filename"]: entry for entry in entries}


def load_split(root: Path, split: str) -> list[Mixture]:
    subset = "evaluation" if split == "evaltest" else "development"
    base = root / f"TUT-rare-sound-events-2017-{subset}" / "data" / "mixture_data" / split
    (folder,) = (p for p in base.iterdir() if p.is_dir())
    mixtures = []
    for target in CLASSES:
        meta = folder / "meta"
        recipes = _recipes(meta / f"mixture_recipes_{split}_{target}.yaml")
        for line in (meta / f"event_list_{split}_{target}.csv").read_text().splitlines():
            if not line.strip():
                continue
            file, *event = line.strip().split("\t")
            recipe = recipes[file]
            if bool(event) != (recipe["event_present"] == "true"):
                raise ValueError(f"Event presence differs between annotations for {file}")
            onset, offset, ebr = None, None, None
            if event:
                start, stop, label = event
                onset, offset, ebr = float(start), float(stop), float(recipe["ebr"])
                if label != target or not 0 <= onset < offset <= CLIP_SECONDS:
                    raise ValueError(f"Invalid event annotation for {file}: {event}")
            audio = folder / "audio" / file
            if not audio.is_file():
                raise FileNotFoundError(audio)
            background = recipe["bg_path"]
            original = Path(background).stem.split("_")[0]
            mixtures.append(Mixture(audio, target, f"{subset}/{original}", background,
                                    recipe["bg_classname"], onset, offset, ebr))
    return mixtures


def unique_backgrounds(clips: list[Mixture]) -> list[Mixture]:
    by_file = {}
    for clip in clips:
        if not clip.positive:
            by_file.setdefault(clip.background, clip)
    return list(by_file.values())


def _load_fixed_clip(clip: Mixture, sample_rate: int) -> np.ndarray:
    audio = load_audio(clip.path, sample_rate)
    length = CLIP_SECONDS * sample_rate
    if abs(len(audio) - length) > 1:
        raise ValueError(f"Expected about {CLIP_SECONDS} s of audio in {clip.path}")
    return pad_or_truncate(audio, length)


def embeddings(clips: list[Mixture], starts: np.ndarray, *, model_name: str, device: str,
               checkpoint_dir: Path, cache_dir: Path, window: float, batch_size: int) -> np.ndarray:
    """Return (clip, window, embedding) in manifest order, backed by a reusable on-disk cache."""
    spec = get_spec(model_name)
    cache_window = int(window) if float(window).is_integer() else window
    config = ["rare2017-window-hear-v1", model_name, spec.sha256, cache_window, starts.tolist()]
    fingerprint = hashlib.sha256(json.dumps(config).encode())
    for clip in clips:
        info = clip.path.stat()
        fingerprint.update(json.dumps([str(clip.path), info.st_size, info.st_mtime_ns]).encode())
    path = cache_dir / f"{model_name}_{fingerprint.hexdigest()[:20]}.npy"
    if path.exists():
        return np.load(path, mmap_mode="r")
    cache_dir.mkdir(parents=True, exist_ok=True)
    model = EfficientATExtractor.from_pretrained(model_name, device=device, checkpoint_dir=checkpoint_dir)
    sample_rate = model.sample_rate
    width = round(window * sample_rate)
    step = round((starts[1] - starts[0]) * sample_rate)
    if not np.array_equal(np.rint(starts * sample_rate), np.arange(len(starts)) * step):
        raise ValueError("The hop must be a whole number of samples at the model sample rate")
    with NamedTemporaryFile(dir=cache_dir, suffix=".npy", delete=False) as file:
        temporary = Path(file.name)
    try:
        output = np.lib.format.open_memmap(temporary, mode="w+", dtype=np.float32,
                                           shape=(len(clips), len(starts), model.embedding_dim))
        load = partial(_load_fixed_clip, sample_rate=sample_rate)
        # Bound outstanding audio buffers while overlapping reads/resampling with inference.
        with ThreadPoolExecutor(max_workers=4) as pool, tqdm(total=len(clips), desc=f"Embed {model_name}",
                                                           unit="clip", mininterval=1) as progress:
            for first in range(0, len(clips), 16):
                for index, audio in enumerate(pool.map(load, clips[first:first + 16]), start=first):
                    windows = torch.from_numpy(audio).unfold(0, width, step)[:len(starts)]
                    for start in range(0, len(starts), batch_size):
                        batch = windows[start:start + batch_size].contiguous()
                        output[index, start:start + len(batch)] = model(batch)["embedding"].cpu().numpy()
                    progress.update()
        output.flush()
        del output
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return np.load(path, mmap_mode="r")
