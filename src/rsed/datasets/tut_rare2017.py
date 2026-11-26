"""TUT Rare Sound Events 2017 (DCASE 2017 Task 2), the synthesized 30 s mixtures.

Development https://zenodo.org/records/401395, evaluation https://zenodo.org/records/1160455.
Each mixture is a TUT Acoustic Scenes 2016 background (one of the 15 scenes) with, in about half
of the files, one event of the target class (babycry / glassbreak / gunshot) at an event-to-
background ratio (EBR) of -6, 0 or +6 dB. Layout after extraction into <root> (data/tut_rare2017):

    <root>/TUT-rare-sound-events-2017-development/data/mixture_data/{devtrain,devtest}/<hash>/{audio,meta}
    <root>/TUT-rare-sound-events-2017-evaluation/data/mixture_data/evaltest/<hash>/{audio,meta}

meta/event_list_<split>_<class>.csv lists the valid mixtures (file<TAB>onset<TAB>offset<TAB>class, or
just the file when no event is present) and is the source of truth: in the development set, a few
babycry mixtures were withdrawn by the organisers (renamed *_old_dontuse) but are still in the
recipes. meta/mixture_recipes_<split>_<class>.yaml adds the background scene / file and the EBR;
it is parsed with a small reader for this fixed format (no PyYAML dependency), and onsets/offsets are
cross-checked against the csv.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from ..embeddings import AudioItem
from .base import DATASETS, AudioDataset

CLASSES = ("babycry", "glassbreak", "gunshot")
SPLITS = {"devtrain": "TUT-rare-sound-events-2017-development", "devtest": "TUT-rare-sound-events-2017-development",
          "evaltest": "TUT-rare-sound-events-2017-evaluation"}
CLIP_SECONDS = 30.0
_KV = re.compile(r"^(?:- |  )([a-z_]+): (.*)$")


@dataclass(frozen=True)
class Mixture:
    path: Path
    split: str
    target_class: str  # the class of the file set (babycry / glassbreak / gunshot)
    event_present: bool
    onset: float  # seconds, nan without an event
    offset: float
    ebr: float  # dB, -inf without an event
    bg_scene: str  # TUT ASC 2016 scene label of the background (as in `tut_asc2016.SCENES`)
    bg_file: str  # background file inside the ASC split, e.g. 'audio/a016_150_180.wav'

    @property
    def key(self) -> str:
        return f"{self.split}/{self.path.name}"

    @property
    def bg_recording(self) -> str:
        """Background recording id in the `tut_asc2016.AscClip.recording` format, from the file name alone:
        exact for development backgrounds ('dev/a016'); for evaluation backgrounds ('audio/10.wav') it
        is only the clip ('eval/10') - use `context.background_recordings` for the original recording."""
        from .tut_asc2016 import recording_id
        return f"{'eval' if self.split == 'evaltest' else 'dev'}/{recording_id(Path(self.bg_file).name)}"


def parse_recipes(text: str) -> list[dict[str, str]]:
    """Top-level `key: value` pairs of every list entry; quoted multi-line values are ignored."""
    entries: list[dict[str, str]] = []
    for line in text.splitlines():
        if line.startswith("- "):
            entries.append({})
        m = _KV.match(line)
        if m and entries:
            entries[-1][m.group(1)] = m.group(2).strip().strip('"')
    return entries


_YAML_FLOATS = {"-.inf": -math.inf, ".inf": math.inf, ".nan": math.nan}
# the recipes name the ASC 2016 scene 'cafe/restaurant' just 'cafe'
_SCENE_ALIASES = {"cafe": "cafe/restaurant"}


def _float(s: str) -> float:
    return _YAML_FLOATS[s] if s in _YAML_FLOATS else float(s)


def _scene(s: str) -> str:
    from .tut_asc2016 import SCENES
    s = _SCENE_ALIASES.get(s, s)
    if s not in SCENES:
        raise ValueError(f"unknown background scene '{s}'")
    return s


def _split_dir(root: Path, split: str) -> Path:
    if split not in SPLITS:
        raise ValueError(f"split must be one of {tuple(SPLITS)}")
    base = root / SPLITS[split] / "data" / "mixture_data" / split
    dirs = [d for d in base.glob("*") if d.is_dir()] if base.exists() else []
    if len(dirs) != 1:
        raise FileNotFoundError(f"expected one <hash> directory in {base} - download and extract TUT Rare Sound "
                                f"Events 2017 into {root}")
    return dirs[0]


def load_mixtures(root: str | Path = "data/tut_rare2017", split: str = "evaltest",
                  classes: tuple[str, ...] = CLASSES, check_audio: bool = True) -> list[Mixture]:
    d = _split_dir(Path(root), split)
    out: list[Mixture] = []
    for cls in classes:
        rows = [line.split("\t") for line in (d / "meta" / f"event_list_{split}_{cls}.csv").read_text().splitlines()
                if line.strip()]
        recipes = {e["mixture_audio_filename"]: e
                   for e in parse_recipes((d / "meta" / f"mixture_recipes_{split}_{cls}.yaml").read_text())}
        for r in rows:
            name = r[0].strip()
            e = recipes.get(name)
            if e is None:
                raise ValueError(f"{name} is listed in the event list but not in the recipes")
            present = e.get("event_present") == "true"
            if present != (len(r) >= 4):
                raise ValueError(f"{name}: event presence differs between csv and recipe")
            onset, offset = (float(r[1]), float(r[2])) if present else (math.nan, math.nan)
            if present:
                if r[3].strip() != cls or e.get("event_class") != cls:
                    raise ValueError(f"{name}: event class is not '{cls}'")
                if abs(onset - float(e["event_start_in_mixture_seconds"])) > 1e-3:
                    raise ValueError(f"{name}: onset differs between csv and recipe")
            out.append(Mixture(d / "audio" / name, split, cls, present, onset, offset,
                               _float(e["ebr"]) if present else -math.inf, _scene(e["bg_classname"]), e["bg_path"]))
    if check_audio:
        missing = [m.path for m in out if not m.path.exists()]
        if missing:
            raise FileNotFoundError(f"{len(missing)} mixtures are missing, e.g. {missing[0]}")
    return out


@DATASETS.register("tut_rare2017")
class TUTRare2017Dataset(AudioDataset):
    name = "tut_rare2017"
    title = "TUT-Rare-Sound-Events-2017"
    classes = CLASSES
    clip_seconds = CLIP_SECONDS

    def __init__(self, root: str | Path = "data/tut_rare2017"):
        self.root = root

    def load(self, split: str) -> list[Mixture]:
        return load_mixtures(self.root, split)

    @staticmethod
    def to_items(mixtures: list[Mixture]) -> list[AudioItem]:
        """label = 1 if an event is present; fold = index of the target class."""
        return [AudioItem(m.path, label=int(m.event_present), fold=CLASSES.index(m.target_class), key=m.key)
                for m in mixtures]
