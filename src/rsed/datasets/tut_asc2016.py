"""TUT Acoustic Scenes 2016 (DCASE 2016 Task 1): 30 s segments of 15 acoustic scenes.

Development https://zenodo.org/records/45739, evaluation https://zenodo.org/records/165995.
Expected layout after extracting all zips into <root> (default data/tut_asc2016):

    <root>/TUT-acoustic-scenes-2016-development/meta.txt                   audio/a001_0_30.wav<TAB>residential_area
    <root>/TUT-acoustic-scenes-2016-development/evaluation_setup/fold{1..4}_evaluate.txt   (test clips of fold k)
    <root>/TUT-acoustic-scenes-2016-development/error.txt                  audio/a040_0_30.wav<TAB>1.83<TAB>5.89<TAB>error
    <root>/TUT-acoustic-scenes-2016-development/audio/*.wav
    <root>/TUT-acoustic-scenes-2016-evaluation/meta.txt                    audio/178.wav<TAB>bus   (CRLF)
    <root>/TUT-acoustic-scenes-2016-evaluation/evaluation_setup/evaluate.txt   audio/153.wav<TAB>forest_path<TAB>audio/a042_53_83.wav

Development file names are <recording>_<start>_<end>.wav (several 30 s segments per recording; the
official folds keep recordings together). Evaluation clips are renamed (N.wav); evaluate.txt gives
the original segment, i.e. 390 clips from 71 recordings whose ids do not occur in the development
set. Recording ids are prefixed with the split ("dev/a001", "eval/a042") and are used to keep TUT Rare
Sound Events 2017 backgrounds (cut from these clips) out of a matrix (`context.background_recordings`).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..embeddings import AudioItem
from .base import DATASETS, AudioDataset

SCENES = ("beach", "bus", "cafe/restaurant", "car", "city_center", "forest_path", "grocery_store", "home",
          "library", "metro_station", "office", "park", "residential_area", "train", "tram")
SPLIT_DIRS = {"dev": "TUT-acoustic-scenes-2016-development", "eval": "TUT-acoustic-scenes-2016-evaluation"}
CLIP_SECONDS = 30.0


@dataclass(frozen=True)
class AscClip:
    path: Path
    split: str  # "dev" | "eval"
    scene: str
    fold: int  # dev: official fold (1-4) in which the clip is a test clip; eval: -1
    errors: tuple[tuple[float, float], ...] = ()  # annotated error regions (s), dev only
    source: str = ""  # eval: original segment name ('audio/a042_53_83.wav', 3rd column of evaluate.txt)

    @property
    def key(self) -> str:
        return f"{self.split}/{self.path.name}"

    @property
    def recording(self) -> str:
        """'dev/a001'; eval clips map to their original recording ('eval/a042') when evaluate.txt names it."""
        return f"{self.split}/{recording_id(Path(self.source or self.path).name)}"


def recording_id(file_name: str) -> str:
    """'a001_0_30.wav' -> 'a001'; '17.wav' -> '17'."""
    return Path(file_name).stem.split("_")[0]


def _read_rows(path: Path) -> list[list[str]]:
    return [line.rstrip("\n").split("\t") for line in path.read_text().splitlines() if line.strip()]


def _scene_name(s: str) -> str:
    s = s.strip()
    if s not in SCENES:
        raise ValueError(f"unknown scene label '{s}'")
    return s


def load_clips(root: str | Path = "data/tut_asc2016", split: str = "dev", check_audio: bool = True) -> list[AscClip]:
    if split not in SPLIT_DIRS:
        raise ValueError(f"split must be one of {tuple(SPLIT_DIRS)}")
    base = Path(root) / SPLIT_DIRS[split]
    meta = base / "meta.txt"
    if not meta.exists() and (base / "evaluation_setup" / "evaluate.txt").exists():
        meta = base / "evaluation_setup" / "evaluate.txt"
    if not meta.exists():
        raise FileNotFoundError(f"{base}/meta.txt not found - download and extract TUT Acoustic Scenes 2016 "
                                f"({split}) into {root}")
    rows = _read_rows(meta)
    if any(len(r) < 2 for r in rows):
        raise ValueError(f"{meta}: expected '<file><TAB><scene>' on every line (no scene labels?)")
    scenes = {r[0]: _scene_name(r[1]) for r in rows}
    if len(scenes) != len(rows):
        raise ValueError(f"{meta}: duplicate file entries")

    folds: dict[str, int] = {}
    errors: dict[str, list[tuple[float, float]]] = {}
    if split == "dev":
        for k in (1, 2, 3, 4):
            for r in _read_rows(base / "evaluation_setup" / f"fold{k}_evaluate.txt"):
                if r[0] in folds:
                    raise ValueError(f"{r[0]} is a test clip of folds {folds[r[0]]} and {k}")
                if _scene_name(r[1]) != scenes[r[0]]:
                    raise ValueError(f"fold{k}: scene of {r[0]} differs from meta.txt")
                folds[r[0]] = k
        if set(folds) != set(scenes):
            raise ValueError("the four official test folds do not cover meta.txt exactly")
        if (base / "error.txt").exists():
            for r in _read_rows(base / "error.txt"):
                errors.setdefault(r[0], []).append((float(r[1]), float(r[2])))

    sources: dict[str, str] = {}
    if split == "eval" and (base / "evaluation_setup" / "evaluate.txt").exists():
        # eval clips are re-named 30 s segments of 71 recordings; the 3rd column names the original
        for r in _read_rows(base / "evaluation_setup" / "evaluate.txt"):
            if len(r) >= 3:
                if _scene_name(r[1]) != scenes.get(r[0]):
                    raise ValueError(f"evaluate.txt: scene of {r[0]} differs from meta.txt")
                sources[r[0]] = r[2].strip()

    clips = [AscClip(base / f, split, scene, folds.get(f, -1), tuple(sorted(errors.get(f, ()))), sources.get(f, ""))
             for f, scene in sorted(scenes.items())]
    if check_audio:
        missing = [c.path for c in clips if not c.path.exists()]
        if missing:
            raise FileNotFoundError(f"{len(missing)} audio files listed in {meta} are missing, e.g. {missing[0]}")
    if split == "dev":  # official folds never split a recording
        rec_fold: dict[str, int] = {}
        for c in clips:
            if rec_fold.setdefault(c.recording, c.fold) != c.fold:
                raise ValueError(f"recording {c.recording} appears in several folds")
    return clips


@DATASETS.register("tut_asc2016")
class TUTASC2016Dataset(AudioDataset):
    name = "tut_asc2016"
    title = "TUT-Acoustic-Scenes-2016"
    scenes = SCENES
    clip_seconds = CLIP_SECONDS

    def __init__(self, root: str | Path = "data/tut_asc2016"):
        self.root = root

    def load(self, split: str) -> list[AscClip]:
        return load_clips(self.root, split)

    @staticmethod
    def to_items(clips: list[AscClip]) -> list[AudioItem]:
        return [AudioItem(c.path, label=SCENES.index(c.scene), fold=c.fold, key=c.key) for c in clips]
