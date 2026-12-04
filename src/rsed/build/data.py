"""The cached windows a detector is built from, and their int8 feature-model outputs.

Windows (2 s, hop 1 s) and what they contain come from two places:
  cache/v6/hazards_mn04_<part>.npz      rendered dataset parts (`rsed hazards extract`): rows (MixRow), row,
                                        start_s, event onset / offset per row
  results/adult_cry/<part>.npz (+ _rows.json)   the crying, laughter and baby crying mixtures
The int8 outputs of the feature model (TFLite Micro, as on the board) for those windows:
  <recipe.window_features>/feat_<part>.npz      main outputs (blocks + direct logits) under the backbone's key and
                                                the extra one-value outputs under "cry4", read as one feature vector
                                                (rsed.detector.features); `windows` = indices into the part (every
                                                window; CochlScene Val only its hospital-like scenes)
CochlScene Test (TEST_PARTS) is read only by the ablation studies' test evaluation (ablation.cochlscene_test): its
hospital-like clips, the test hazard events mixed over them and the adult crying test events mixed over them.
"""
from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ..detector.features import Features, FeatureLayout
from ..hazards.mixtures import RENDER_VERSION, HazardWindows, MixRow

CACHE = Path("cache/v6")
CRYING = Path("results/adult_cry")
SINS_PARTS = {"home_cal": "sins_8k_tune_stream_w2_h1_first24h", "home_bg": "sins_8k_test_stream_w2_h1",
              "home_mix": "sins_8k_test_mix_w2_h1"}
TRAIN_MIX, TRAIN_STREAM = "cochl_full_tune_mix_w2_h1_r3", "cochl_full_tune_stream_w2_h1"
VAL_STREAM = "cochl_full_val_stream_w2_h1"
CRYING_PARTS = ("train", "laughter_train", "baby_train", "sins_test")
AUGMENTED = Path("results/augmented")
AUG_PARTS = ("aug_train", "glass_like_train")  # rsed.build.augmented
# CochlScene Test, hospital-like scenes (`rsed hazards extract --conditions cochl_full --splits test --cochl-group
# hospital_approx --cache-suffix _hospital`, and the adult crying test mixtures over the same scenes)
TEST_MIX, TEST_STREAM, TEST_CRYING = ("cochl_full_test_mix_w2_h1_hospital", "cochl_full_test_stream_w2_h1_hospital",
                                      "cochl_test")
TEST_PARTS = (TEST_MIX, TEST_STREAM, TEST_CRYING)
ROW_PARTS = CRYING_PARTS + AUG_PARTS + (TEST_CRYING,)  # parts listed as rows JSON, whose windows tile each mixture
EIGHT_K_ROW_PARTS = frozenset({"sins_test"})  # on the SINS home background: band-limited like the SINS mixtures
TRAINING_PARTS = (TRAIN_MIX, TRAIN_STREAM)  # dataset parts the heads train on (besides the crying parts)
# Where the held-out events of each hazard are (part, hazards; None = every other hazard): the hold-out of the parts
# the heads train on.
HELD_OUT_PARTS = ((TRAIN_MIX, None), ("baby_train", ("baby_cry",)), ("train", ("adult_cry",)))
N_BACKGROUND = 150000  # background windows sampled (seed 0) from TRAIN_STREAM for head training
CRYING_REVIEW = Path(__file__).resolve().parents[1] / "metadata" / "fsd50k_crying_review.csv"
# The 232 FSD50K Shatter clips of the hazard mixtures, heard (rsed review training): glass_break, negative (glass or
# other objects that do not break) or drop
GLASS_REVIEW = Path(__file__).resolve().parents[1] / "metadata" / "fsd50k_glass_break_review.csv"
LABEL_OVERLAP_S = 0.2  # a window is positive when it overlaps the event by at least this much


@dataclass
class Part:
    """Windows of one part in time order within each row: hw (rows, row, start_s, onset, offset) and features."""
    hw: HazardWindows
    features: Features

    def select_rows(self, keep_rows: np.ndarray) -> "Part":
        w = np.asarray(keep_rows, bool)[self.hw.row]
        hw = self.hw.select_rows(keep_rows)
        f = self.features
        return Part(hw, Features(f.layout, f.x[w], hw.row))

    @property
    def rows(self) -> list:
        return self.hw.rows


def window_table(part: str) -> Path:
    """The window table of a rendered dataset part (`rsed hazards extract`): rows, windows, event onsets / offsets.
    Every backbone's recipe reads it: the "mn04" in its name is the FP32 MN04 AudioSet logits the same file holds
    for each window, which the build does not use."""
    return CACHE / f"hazards_mn04_{part}.npz"


def manifest(part: str) -> SimpleNamespace:
    """Rows, window rows, window starts and meta of a rendered part, without its (large) feature arrays."""
    with np.load(window_table(part), allow_pickle=False) as z:
        return SimpleNamespace(rows=[MixRow(**r) for r in json.loads(str(z["rows_json"]))], row=z["row"],
                               start_s=z["start_s"], meta=json.loads(str(z["meta_json"])))


def row_keys(dicts: list[dict], eight_k: bool) -> list[bytes]:
    """16-byte key of each row as rendered: its dict, bandwidth and the render version."""
    return [hashlib.blake2b(json.dumps([d, eight_k, RENDER_VERSION], sort_keys=True).encode(), digest_size=16).digest()
            for d in dicts]


def _check_table(part: str, rows: list[dict], z) -> None:
    """A rows-JSON part's window table must be the one of its current rows (written with row keys)."""
    keys = np.array(row_keys(rows, part in EIGHT_K_ROW_PARTS), "S16")
    if "row_keys" in z.files and not np.array_equal(z["row_keys"], keys):
        raise ValueError(f"{part}: the window table is from other rows; `rsed build features` renders it again")


def rows_dir(part: str) -> Path:
    """The folder of a rows-JSON part: <part>_rows.json and, once extracted, its window table <part>.npz."""
    return AUGMENTED if part in AUG_PARTS else CRYING


def _windows_of(part: str) -> HazardWindows:
    """The window table of a part (no features: logits are a placeholder column)."""
    if part in ROW_PARTS:
        rows = json.loads((rows_dir(part) / f"{part}_rows.json").read_text())
        with np.load(rows_dir(part) / f"{part}.npz") as z:
            _check_table(part, rows, z)
            return HazardWindows(np.zeros((len(z["row"]), 1), np.float32), z["row"], z["start_s"], z["onset"], z["offset"],
                                 [MixRow(**r) for r in rows], {"window_seconds": 2.0, "hop_seconds": 1.0})
    with np.load(window_table(part), allow_pickle=False) as z:
        meta = json.loads(str(z["meta_json"]))
        return HazardWindows(np.zeros((len(z["row"]), 1), np.float32), z["row"], z["start_s"], z["onset"], z["offset"],
                             [MixRow(**r) for r in json.loads(str(z["rows_json"]))], meta)


class FeatureCache:
    """The cached int8 outputs of one feature model (a backbone) over the parts."""

    def __init__(self, key: str, layout: FeatureLayout, directory: Path):
        self.key, self.layout, self.directory = key, layout, Path(directory)

    def file(self, part: str) -> Path:
        return self.directory / f"feat_{part.replace('/', '__')}.npz"

    def part(self, part: str) -> Part:
        """The rows of a part whose windows were all extracted, with main and extra features (rows of which only some
        windows were extracted, e.g. by the background sample, are left out: the decision rules need every window)."""
        with np.load(self.file(part)) as z:
            main, extra, windows, sha = z[self.key], z["cry4"], z["windows"], str(z["manifest_sha256"])
        hw = _windows_of(part)
        if part not in ROW_PARTS:
            if hw.meta["manifest_sha256"] != sha:
                raise ValueError(f"{part}: features extracted from another rendering of the part")
            n_all = np.bincount(hw.row, minlength=len(hw.rows))
            keep = (np.bincount(hw.row[windows], minlength=len(hw.rows)) == n_all) & (n_all > 0)
            pos = np.flatnonzero(keep[hw.row[windows]])
            main, extra = main[pos], extra[pos]
            hw = hw.select_rows(keep)
        if len(hw.row) != len(main):
            raise ValueError(f"{part}: {len(hw.row)} windows but {len(main)} feature rows")
        return Part(hw, self.layout.dequantise(main, extra, hw.row))

    def windows(self, part: str, windows: np.ndarray | None = None) -> np.ndarray:
        """Feature vectors of the given window indices of a part (all if None)."""
        with np.load(self.file(part)) as z:
            main, extra, w3 = z[self.key], z["cry4"], z["windows"]
        if windows is None:
            if not np.array_equal(w3, np.arange(len(w3))):
                raise ValueError(f"{part}: not every window was extracted")
            pos = slice(None)
        else:
            pos = np.searchsorted(w3, windows)
            if not np.array_equal(w3[np.minimum(pos, len(w3) - 1)], windows):
                raise ValueError(f"{part}: windows without extracted features")
        return self.layout.dequantise(main[pos], extra[pos]).x

    def crying_part(self, part: str) -> tuple[list[dict], dict, np.ndarray]:
        """(rows, window table, feature vectors) of a crying / laughter / baby crying part."""
        rows = json.loads((rows_dir(part) / f"{part}_rows.json").read_text())
        with np.load(rows_dir(part) / f"{part}.npz") as z:
            _check_table(part, rows, z)
            w = {k: z[k] for k in ("row", "start_s", "onset", "offset")}
        return rows, w, self.windows(part)


def crying_labels(w: dict) -> tuple[np.ndarray, np.ndarray]:
    """(y, use): y = the window overlaps the event by >= 0.2 s; windows touching it by less are ambiguous."""
    on, off = w["onset"][w["row"]], w["offset"][w["row"]]
    ov = np.minimum(w["start_s"] + 2.0, off) - np.maximum(w["start_s"], on)
    return (ov >= LABEL_OVERLAP_S).astype(np.uint8), ~((ov > 0) & (ov < LABEL_OVERLAP_S))


def glass_verdicts() -> dict[str, str]:
    """{event clip ("dev/<fname>"): verdict} of the glass break review."""
    with open(GLASS_REVIEW) as f:
        return {f"dev/{r['fname']}": r["label"] for r in csv.DictReader(f) if r["label"]}


def not_glass_clips() -> set[str]:
    """Event clips of the glass break hazard heard as not breaking (negative) or unusable (drop)."""
    return {c for c, v in glass_verdicts().items() if v != "glass_break"}


def reviewed_crying_clips() -> set[str]:
    """FSD50K dev clips reviewed as adult crying (the crying training events)."""
    with open(CRYING_REVIEW) as f:
        return {f"dev/{r['fname']}" for r in csv.DictReader(f) if r["label"] == "adult_cry"}


def background_sample(n_windows: int) -> np.ndarray:
    """The fixed N_BACKGROUND windows of TRAIN_STREAM used for head training (sorted)."""
    return np.sort(np.random.default_rng(0).choice(n_windows, N_BACKGROUND, replace=False))
