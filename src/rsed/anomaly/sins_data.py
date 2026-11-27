"""Plan chronological SINS Node 1 windows and cache frozen EfficientAT features."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime
from functools import partial
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import torch
from tqdm import tqdm

from ..audio import load_audio
from ..config import get_spec
from ..memguard import start_memory_guard
from ..models import EfficientATExtractor

US = 1_000_000
DAY_US = 86_400 * US
EPOCH = datetime(1970, 1, 1)
WINDOW_US = US
HOP_US = US // 2
MAX_SEAM_GAP_US = 750_000
CACHE_VERSION = b"sins-node1-mono-blocks-fp32-v1"


@dataclass(frozen=True)
class Interval:
    label: str
    start: int
    stop: int


@dataclass(frozen=True)
class ClipWindows:
    path: Path
    native_frames: int
    offsets: np.ndarray


@dataclass(frozen=True)
class DayWindows:
    day: date
    clips: list[ClipWindows]
    starts: np.ndarray

    @property
    def stops(self) -> np.ndarray:
        return self.starts + WINDOW_US

    @property
    def connections(self) -> np.ndarray:
        """Whether a window can continue an alert from its predecessor."""
        return np.r_[False, self.starts[1:] - self.stops[:-1] <= MAX_SEAM_GAP_US]

    @property
    def coverage(self) -> tuple[np.ndarray, np.ndarray]:
        stops = self.stops
        left = np.r_[self.starts[:1], np.maximum(self.starts[1:], stops[:-1])]
        return left, stops

    @property
    def hours(self) -> float:
        left, right = self.coverage
        return float((right - left).sum()) / (3600 * US)


def timestamp(value: datetime) -> int:
    delta = value - EPOCH
    return (delta.days * 86_400 + delta.seconds) * US + delta.microseconds


def read_labels(root: Path) -> list[Interval]:
    with (root / "labels.csv").open(newline="") as handle:
        labels = [Interval(row["Class"].strip().lower(), timestamp(datetime.fromisoformat(row["Start time"])),
                           timestamp(datetime.fromisoformat(row["Stop time"])))
                  for row in csv.DictReader(handle, delimiter=";")]
    if not labels or any(row.stop <= row.start for row in labels):
        raise ValueError(f"Invalid or empty activity intervals in {root / 'labels.csv'}")
    return labels


def plan_days(root: Path, labels: list[Interval]) -> dict[date, DayWindows]:
    audio = []
    for part in sorted(root.glob("part_*.json")):
        for row in json.loads(part.read_text())["clips"]:
            name = row["file"]
            start = datetime.strptime("_".join(name.split("_")[1:4]), "%Y%m%d_%H%M%S_%f")
            audio.append((timestamp(start), root / "audio" / name, row["frames"], row["sample_rate"]))
    if not audio or len({item[1] for item in audio}) != len(audio):
        raise ValueError(f"SINS audio manifest is empty or has duplicates in {root}")

    invalid = [label for label in labels if label.label == "dont use"]
    day_clips = defaultdict(list)
    day_starts = defaultdict(list)
    prior_stop = 0
    for start, path, frames, rate in sorted(audio):
        if rate != 16000 or not path.is_file():
            raise ValueError(f"Missing or unexpected 16 kHz clip: {path}")
        stop = start + frames * US // rate
        offsets = np.arange(0, stop - start - WINDOW_US + 1, HOP_US, dtype=np.int64)
        begins, ends = start + offsets, start + offsets + WINDOW_US
        # Score complete windows within one date and assign duplicated time to
        # the earlier file. Remove every window touching a dont-use interval.
        eligible = (begins >= prior_stop) & (begins // DAY_US == (ends - 1) // DAY_US)
        for row in invalid:
            eligible &= (ends <= row.start) | (begins >= row.stop)
        for day_number in np.unique(begins[eligible] // DAY_US):
            indices = eligible & (begins // DAY_US == day_number)
            day = date.fromordinal(EPOCH.date().toordinal() + int(day_number))
            day_clips[day].append(ClipWindows(path, frames, offsets[indices]))
            day_starts[day].append(begins[indices])
        prior_stop = max(prior_stop, stop)
    return {day: DayWindows(day, day_clips[day], np.concatenate(chunks)) for day, chunks in day_starts.items()}


def cache_path(cache_dir: Path, model: str, day: DayWindows) -> Path:
    fingerprint = hashlib.sha256(CACHE_VERSION)
    fingerprint.update(get_spec(model).sha256.encode())
    fingerprint.update(day.starts.tobytes())
    for clip in day.clips:
        status = clip.path.stat()
        fingerprint.update(f"{clip.path.name}:{clip.native_frames}:{status.st_size}:{status.st_mtime_ns}\n".encode())
    return cache_dir / f"{model}_{day.day}_{fingerprint.hexdigest()[:16]}.npy"


def _clip_windows(clip: ClipWindows, rate: int) -> torch.Tensor:
    audio = torch.from_numpy(load_audio(clip.path, sample_rate=rate))
    return audio.unfold(0, rate * WINDOW_US // US, rate * HOP_US // US)[torch.from_numpy(clip.offsets // HOP_US)]


def extract_days(days: dict[date, DayWindows], names: list[str], cache_dir: Path,
                 checkpoint_dir: Path, device: str, batch_size: int, readers: int) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    models = {}
    for day in days.values():
        paths = {name: cache_path(cache_dir, name, day) for name in names}
        missing = {name: path for name, path in paths.items() if not path.exists()}
        if not missing:
            continue
        for name in missing:
            if name not in models:
                models[name] = EfficientATExtractor.from_pretrained(name, device=device, checkpoint_dir=checkpoint_dir)
        rate = next(iter(models.values())).sample_rate
        temporary, output = {}, {}
        try:
            for name in missing:
                with NamedTemporaryFile(dir=cache_dir, suffix=".npy", delete=False) as handle:
                    temporary[name] = Path(handle.name)
                model = models[name]
                dims = model.embedding_dim - model.spec.frontend.n_mels
                output[name] = np.lib.format.open_memmap(temporary[name], mode="w+", dtype=np.float32,
                                                        shape=(len(day.starts), dims))

            read = partial(_clip_windows, rate=rate)
            offset = 0
            with ThreadPoolExecutor(max_workers=readers) as pool, tqdm(
                total=len(day.starts), desc=f"{day.day} {','.join(missing)}", unit="win", mininterval=10,
            ) as progress:
                for first in range(0, len(day.clips), readers):
                    windows = torch.cat(list(pool.map(read, day.clips[first:first + readers])))
                    for batch in windows.split(batch_size):
                        for name, output_file in output.items():
                            model = models[name]
                            features = model(batch)["embedding"][:, model.spec.frontend.n_mels:]
                            output_file[offset:offset + len(batch)] = features.cpu().numpy()
                        offset += len(batch)
                        progress.update(len(batch))
            if offset != len(day.starts):
                raise RuntimeError(f"Window count mismatch on {day.day}")
            for name, output_file in output.items():
                output_file.flush()
                temporary[name].replace(missing[name])
        finally:
            for path in temporary.values():
                path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "cache-dir", "checkpoint-dir"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--models", nargs="+", choices=("mn02", "mn04"), default=["mn02", "mn04"])
    parser.add_argument("--device", default="auto")
    parser.add_argument("--batch-size", type=int, default=96)
    parser.add_argument("--readers", type=int, default=1)
    parser.add_argument("--max-rss-mb", type=int, default=2200)
    args = parser.parse_args()
    if min(args.batch_size, args.readers, args.max_rss_mb) < 1:
        parser.error("batch size, readers and RSS limit must be positive")
    start_memory_guard(args.max_rss_mb)
    torch.set_num_threads(2)
    days = plan_days(args.root, read_labels(args.root))
    extract_days(days, args.models, args.cache_dir, args.checkpoint_dir, args.device, args.batch_size, args.readers)


if __name__ == "__main__":
    main()
