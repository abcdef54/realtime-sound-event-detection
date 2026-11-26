"""ESC-50 download + metadata (https://github.com/karolpiczak/ESC-50).

The official five folds from meta/esc50.csv are preserved as-is (column `fold`, 1..5). Clips are
5 s at 44.1 kHz; like EfficientAT's datasets/esc50.py they are resampled to 32 kHz and padded /
truncated to exactly 5 s.
"""
from __future__ import annotations

import csv
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

from ..checkpoints import download_file
from ..embeddings import AudioItem
from .base import DATASETS, TaggingDataset

ESC50_URL = "https://github.com/karolpiczak/ESC-50/archive/refs/heads/master.zip"
ESC50_DIRNAME = "ESC-50-master"
CLIP_SECONDS = 5.0
NUM_CLASSES = 50
FOLDS = (1, 2, 3, 4, 5)


@dataclass(frozen=True)
class ESC50Clip:
    filename: str
    fold: int
    target: int
    category: str
    esc10: bool
    src_file: str
    take: str


def dataset_dir(root: str | Path) -> Path:
    return Path(root) / ESC50_DIRNAME


def is_prepared(root: str | Path) -> bool:
    d = dataset_dir(root)
    return (d / "meta" / "esc50.csv").exists() and len(list((d / "audio").glob("*.wav"))) == 2000


def _safe_extract(zf: zipfile.ZipFile, dest: Path) -> None:
    dest = dest.resolve()
    for member in zf.infolist():
        target = (dest / member.filename).resolve()
        if not target.is_relative_to(dest):
            raise RuntimeError(f"unsafe path in archive: {member.filename}")
    zf.extractall(dest)


def download(root: str | Path = "data", keep_zip: bool = False) -> Path:
    """Download (~650 MB) and extract ESC-50 into `<root>/ESC-50-master`. Idempotent."""
    root = Path(root)
    if is_prepared(root):
        print(f"ESC-50 already prepared at {dataset_dir(root)}")
        return dataset_dir(root)
    root.mkdir(parents=True, exist_ok=True)
    zip_path = root / "ESC-50-master.zip"
    if not zip_path.exists():
        download_file(ESC50_URL, zip_path, desc="ESC-50")
    print(f"Extracting {zip_path} ...")
    if dataset_dir(root).exists():
        shutil.rmtree(dataset_dir(root))  # remove a partial previous extraction
    with zipfile.ZipFile(zip_path) as zf:
        _safe_extract(zf, root)
    if not is_prepared(root):
        raise RuntimeError(f"ESC-50 extraction incomplete in {dataset_dir(root)}")
    if not keep_zip:
        zip_path.unlink()
    print(f"ESC-50 ready at {dataset_dir(root)}")
    return dataset_dir(root)


def load_meta(root: str | Path = "data") -> list[ESC50Clip]:
    path = dataset_dir(root) / "meta" / "esc50.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found - run `rsed esc50 download --root {root}` first")
    with open(path, newline="") as f:
        clips = [ESC50Clip(r["filename"], int(r["fold"]), int(r["target"]), r["category"],
                           r["esc10"] == "True", r["src_file"], r["take"]) for r in csv.DictReader(f)]
    assert len(clips) == 2000, len(clips)
    return clips


def class_names(clips: list[ESC50Clip]) -> list[str]:
    names = {c.target: c.category for c in clips}
    assert sorted(names) == list(range(NUM_CLASSES))
    return [names[i] for i in range(NUM_CLASSES)]


def select(clips: list[ESC50Clip], folds: list[int] | None = None,
           per_class: int | None = None) -> list[ESC50Clip]:
    """Deterministic subset: keep `folds`, then the first `per_class` clips (by filename) per class
    *within each fold*, so the fold structure is preserved."""
    folds = list(folds or FOLDS)
    sel = sorted((c for c in clips if c.fold in folds), key=lambda c: (c.fold, c.target, c.filename))
    if per_class is None:
        return sel
    out, counts = [], {}
    for c in sel:
        k = (c.fold, c.target)
        if counts.get(k, 0) < per_class:
            out.append(c)
            counts[k] = counts.get(k, 0) + 1
    return out


def to_items(clips: list[ESC50Clip], root: str | Path = "data") -> list[AudioItem]:
    audio_dir = dataset_dir(root) / "audio"
    return [AudioItem(audio_dir / c.filename, label=c.target, fold=c.fold, key=c.filename) for c in clips]


@DATASETS.register("esc50")
class ESC50Dataset(TaggingDataset):
    """ESC-50 (optionally a subset of folds / first N clips per class per fold)."""

    name = "esc50"
    title = "ESC-50"
    clip_seconds = CLIP_SECONDS

    def __init__(self, root: str | Path = "data", folds: list[int] | None = None, per_class: int | None = None):
        self.root, self.folds, self.per_class = root, folds, per_class
        self._meta: list[ESC50Clip] | None = None

    def meta(self) -> list[ESC50Clip]:
        if self._meta is None:
            self._meta = load_meta(self.root)
        return self._meta

    @property
    def label_names(self) -> list[str]:
        return class_names(self.meta())

    def clips(self) -> list[ESC50Clip]:
        return select(self.meta(), folds=self.folds, per_class=self.per_class)

    def items(self) -> list[AudioItem]:
        return to_items(self.clips(), self.root)

    def default_cache(self, model: str) -> Path:
        folds = "".join(map(str, sorted(self.folds or FOLDS)))
        pc = f"_pc{self.per_class}" if self.per_class else ""
        return Path("cache") / f"esc50_{model}_f{folds}{pc}.npz"
