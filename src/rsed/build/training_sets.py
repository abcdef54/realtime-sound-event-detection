"""What each head trains on (Strategy): a head's recipe names a training set, the set builds (x, y, hold-out mask).

  HazardMixtures   one output per hazard: the hazard mixtures (TRAIN_MIX) + N_BACKGROUND CochlScene Train background
                   windows + the adult crying mixtures as negatives for every output; optionally the glass break review
                   applied (clips heard as not breaking become negatives, unusable ones are left out), augmented
                   mixtures of the chosen kinds (rsed.build.augmented: aug_train) and glass-like hard negatives of the
                   chosen kinds (glass_like_train)
  ExtraPositives   another head's whole training set as negatives, plus the windows of one crying-style part as
                   positives (the baby crying head: the main head's set + the baby crying mixtures)
  AdultCrying      adult crying mixtures (positives), laughter mixtures, the other hazard mixtures (minus events whose
                   clip is a reviewed crying clip) and the hospital-like background windows (negatives)

The hold-out is by background user and event clip (rsed.build.splits). A set also lists the files it reads, so the
heads are retrained whenever one of them changes.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Callable

import numpy as np

from ..detector.sources import with_context
from ..hazards.mixtures import HazardWindows, MixRow
from . import data
from .selection import AllWindows, BackgroundSample, Scenes, WindowSelection
from .augmented import kind_of
from .splits import held, held_row, user_of
from .training import window_labels

if TYPE_CHECKING:
    from .recipe import HeadRecipe


@dataclass
class TrainingData:
    x: np.ndarray  # (W, D) features (with context, when the head has context)
    y: np.ndarray  # (W, K) uint8 labels, one column per output
    val: np.ndarray  # (W,) bool: in the hold-out
    augmented: np.ndarray | None = None  # (W,) bool: from the augmented parts (None: none is)


def _held_mixture(r: dict) -> bool:
    """A crying / laughter / baby crying mixture whose user or event clip is held out."""
    return held(user_of(MixRow(**r))) or held(r["event_clip"])


def _crying_files(cache: data.FeatureCache, part: str) -> list[Path]:
    return [cache.file(part), data.rows_dir(part) / f"{part}.npz", data.rows_dir(part) / f"{part}_rows.json"]


class TrainingSet(ABC):
    """Builds a head's training data. Subclasses are frozen dataclasses of their parameters."""

    @abstractmethod
    def build(self, cache: data.FeatureCache, head: "HeadRecipe", of: Callable[[str], TrainingData]) -> TrainingData:
        """`of(name)` gives the training data of another head of the recipe (built once)."""

    @abstractmethod
    def inputs(self, cache: data.FeatureCache) -> list[Path]:
        """Every file the set reads."""

    def uses(self) -> tuple[str, ...]:
        """Other heads whose training data this set reads."""
        return ()

    def parts(self) -> dict[str, WindowSelection]:
        """The rendered dataset parts this set reads and the windows it reads of each (crying-style parts are always
        extracted whole and are not listed)."""
        return {}


def _apply_glass_review(hw, y: np.ndarray, use: np.ndarray, keys: list[str]) -> None:
    """In place: windows of glass break mixtures whose clip was heard as not breaking are negatives for every output
    (all of them, edges included); those of unusable clips are left out."""
    verdict = data.glass_verdicts()
    v = np.array([verdict.get(r.event_clip, "") if r.hazard == "glass_break" else "" for r in hw.rows])[hw.row]
    neg = (v != "") & (v != "glass_break")
    y[neg] = 0
    use[neg] = True
    use[v == "drop"] = False


def _no_context(head: "HeadRecipe") -> None:
    if head.context_windows != 1:
        raise ValueError(f"head {head.name}: this training set has no context windows")


def _inputs(x: np.ndarray, e: np.ndarray, head: "HeadRecipe") -> np.ndarray:
    """A head's input features: the main features, followed by the extra outputs if the head reads them."""
    return np.hstack([x, e]) if head.with_extra else x


@dataclass(frozen=True)
class HazardMixtures(TrainingSet):
    glass_review: bool = False  # apply the glass break review (data.GLASS_REVIEW)
    augmented: tuple[str, ...] = ()  # kinds of aug_train rows added (rsed.hazards.augment.KINDS)
    glass_like: tuple[str, ...] = ()  # kinds of glass_like_train rows added, as negatives for every output

    def build(self, cache, head, of):
        _no_context(head)
        keys = list(head.outputs)
        mix, stream = data.manifest(data.TRAIN_MIX), data.manifest(data.TRAIN_STREAM)
        hwm = HazardWindows.load(data.window_table(data.TRAIN_MIX))
        y, use = window_labels(replace(hwm, logits=hwm.logits[:, :1], extra={}), keys)
        if self.glass_review:
            _apply_glass_review(hwm, y, use, keys)
        del hwm
        pick = data.background_sample(len(stream.row))
        val = np.r_[[held_row(mix.rows[i]) for i in mix.row[use]], [held(user_of(stream.rows[i])) for i in stream.row[pick]]]
        labels = np.concatenate([y[use], np.zeros((len(pick), len(keys)), np.uint8)])
        x_mix = _inputs(*cache.windows(data.TRAIN_MIX), head)
        x_st = _inputs(*cache.windows(data.TRAIN_STREAM, pick), head)
        rows, w, xc = cache.crying_part("train", head.with_extra)  # adult crying: a negative for every output
        vc = np.array([_held_mixture(r) for r in rows])[w["row"]]
        xs, ys = [x_mix[use], x_st, xc], [labels, np.zeros((len(xc), len(keys)), np.uint8)]
        vs, aug = [val.astype(bool), vc], [np.zeros(len(val) + len(vc), bool)]
        for part, kinds in (("aug_train", self.augmented), ("glass_like_train", self.glass_like)):
            if not kinds:
                continue
            hw = data._windows_of(part)
            kind = np.array([kind_of(r.mix_id) for r in hw.rows])[hw.row]
            if part == "aug_train":
                y_a, use_a = window_labels(hw, keys)
                if self.glass_review:
                    _apply_glass_review(hw, y_a, use_a, keys)
            else:  # look-alikes: negatives for every output, every window
                y_a, use_a = np.zeros((len(hw.row), len(keys)), np.uint8), np.ones(len(hw.row), bool)
            sel = use_a & np.isin(kind, kinds)
            xs.append(_inputs(*cache.windows(part, np.flatnonzero(sel)), head))
            ys.append(y_a[sel])
            vs.append(np.array([held_row(r) for r in hw.rows])[hw.row][sel])
            aug.append(np.ones(int(sel.sum()), bool))
        return TrainingData(np.concatenate(xs), np.concatenate(ys), np.concatenate(vs), np.concatenate(aug))

    def inputs(self, cache):
        files = ([cache.file(p) for p in (data.TRAIN_MIX, data.TRAIN_STREAM)] + _crying_files(cache, "train")
                 + [data.window_table(p) for p in (data.TRAIN_MIX, data.TRAIN_STREAM)])
        if self.glass_review:
            files.append(data.GLASS_REVIEW)
        for part, kinds in (("aug_train", self.augmented), ("glass_like_train", self.glass_like)):
            if kinds:
                files += _crying_files(cache, part)
        return files

    def parts(self):
        out = {data.TRAIN_MIX: AllWindows(), data.TRAIN_STREAM: BackgroundSample()}
        added = (("aug_train", self.augmented), ("glass_like_train", self.glass_like))
        out.update({p: AllWindows() for p, kinds in added if kinds})
        return out


@dataclass(frozen=True)
class ExtraPositives(TrainingSet):
    part: str  # a crying-style part (rsed.build.data.CRYING_PARTS) whose event windows are the positives
    negatives_of: str  # the head whose whole training set is added as negatives (its files count via that head)
    # Leave out that set's augmented windows: this set's positives are not augmented, so augmented negatives alone would
    # teach "a room, a television or another microphone means no hazard"
    plain_negatives: bool = False

    def build(self, cache, head, of):
        base = of(self.negatives_of)
        if self.plain_negatives and base.augmented is not None:
            keep = ~base.augmented
            base = TrainingData(base.x[keep], base.y[keep], base.val[keep])
        _no_context(head)
        rows, w, x_new = cache.crying_part(self.part, head.with_extra)
        if x_new.shape[1] != base.x.shape[1]:
            raise ValueError(f"head {head.name}: its inputs ({x_new.shape[1]} values) differ from those of head "
                             f"{self.negatives_of} ({base.x.shape[1]}), whose training set it reuses")
        y, use = data.crying_labels(w)
        v = np.array([_held_mixture(r) for r in rows])[w["row"]]
        return TrainingData(np.concatenate([base.x, x_new[use]]),
                            np.concatenate([np.zeros(len(base.x), np.uint8), y[use]])[:, None],
                            np.concatenate([base.val, v[use]]))

    def inputs(self, cache):
        return _crying_files(cache, self.part)

    def uses(self):
        return (self.negatives_of,)


@dataclass(frozen=True)
class AdultCrying(TrainingSet):
    def build(self, cache, head, of):
        blocks = []
        rows, w, x = cache.crying_part("train")
        y, use = data.crying_labels(w)
        blocks.append((x, cache.windows("train")[1], y, np.array([_held_mixture(r) for r in rows])[w["row"]], w["row"], use))
        rows, w, x = cache.crying_part("laughter_train")
        n = len(w["row"])
        blocks.append((x, cache.windows("laughter_train")[1], np.zeros(n, np.uint8),
                       np.array([_held_mixture(r) for r in rows])[w["row"]], w["row"], np.ones(n, bool)))
        review = data.reviewed_crying_clips()  # other hazards: every mixture except those of a crying clip
        hw = data.manifest(data.TRAIN_MIX)
        x, e = cache.windows(data.TRAIN_MIX)
        r = [hw.rows[i] for i in hw.row]
        keep = np.array([not (q.hazard and q.event_clip in review) for q in r])
        blocks.append((x, e, np.zeros(len(r), np.uint8), np.array([held_row(q) for q in r]), hw.row, keep))
        hw = data.manifest(data.TRAIN_STREAM)  # hospital-like background
        win = np.flatnonzero(self.parts()[data.TRAIN_STREAM].mask(hw))
        x, e = cache.windows(data.TRAIN_STREAM, win)
        blocks.append((x, e, np.zeros(len(win), np.uint8), np.array([held(user_of(hw.rows[i])) for i in hw.row[win]]),
                       hw.row[win], np.ones(len(win), bool)))
        xs, ys, vs = [], [], []
        for x, e, y, val, row, use in blocks:
            xs.append(with_context(np.hstack([x, e]) if head.with_extra else x, row, head.context_windows)[use])
            ys.append(y[use])
            vs.append(val[use])
        return TrainingData(np.concatenate(xs), np.concatenate(ys)[:, None], np.concatenate(vs))

    def inputs(self, cache):
        return ([cache.file(p) for p in (data.TRAIN_MIX, data.TRAIN_STREAM)] + _crying_files(cache, "train")
                + _crying_files(cache, "laughter_train") + [data.window_table(p) for p in (data.TRAIN_MIX, data.TRAIN_STREAM)]
                + [data.CRYING_REVIEW])

    def parts(self):
        from .splits import HOSPITAL_SCENES
        return {data.TRAIN_MIX: AllWindows(), data.TRAIN_STREAM: Scenes(HOSPITAL_SCENES)}
