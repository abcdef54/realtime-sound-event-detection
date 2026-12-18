"""The kinds of place a detector is calibrated for, and how each is measured (Strategy).

A recipe lists its sites. Each site protocol loads the scored windows it needs, calibrates the site (the thresholds a
device there would use; one of them is frozen into the bundle), gives the calibrations with the held-out heads (the
relabelling thresholds are chosen on those), and evaluates the detector there: event recall and false alarms per
hour. A new kind of place is a new protocol class, or an existing one on other parts; freeze needs no new branch.

  RecordedSite     a place with its own long recording (SINS Node1): thresholds from its first 24 h; recall on test
                   mixtures over its test background (loud / mid / 0 dB); false alarms on that test background
  CochlSceneSite   a kind of place given by CochlScene scenes (hospital-like): thresholds from 24 h draws of the
                   calibration users' clips; recall on the held-out mixtures with the held-out heads' thresholds of
                   every draw (mean); false alarms on CochlScene Val in the same scenes (median over the draws).
                   CochlScene labels only the scene, so the clips in which a listener heard a real hazard
                   (results/reviews/background_review.csv) are taken out of the draws and of Val: they are no false alarms.
                   CochlScene Test is never used.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from ..detector import Site
from ..detector.head import LinearHead
from . import data
from .evaluate import Events, collect, mean_dicts, summarise
from .selection import AllWindows, Scenes, WindowSelection
from .splits import DRAW_WINDOWS_PER_SCENE, HOSPITAL_DRAW, HOSPITAL_SCENES, N_DRAWS, calibration_clip, held, \
    is_calibration_user, user_of
from .system import Scored, System, stream_hours


@dataclass
class BuildContext:
    """What every site loads its data with: the system being built, the cached features and both head variants."""
    system: System
    cache: data.FeatureCache
    final: Mapping[str, LinearHead]
    held: Mapping[str, LinearHead]

    def score(self, part: str, heads: str = "final") -> Scored:
        return self.system.score(self.cache.part(part), self.final if heads == "final" else self.held)

    def events(self, scored: Scored, hazards: set[str]) -> Events:
        """The rows' events counted as the given hazards (a merged class counts as the hazard that absorbed it)."""
        merged = {c: h.key for h in self.system.hazards for c in h.source.merged_classes()}
        own = [merged.get(r.hazard, r.hazard) for r in scored.hw.rows]
        own = np.array([h if h in hazards else "" for h in own], dtype=object)
        return Events(scored, own.astype(str), np.array([r.ebr for r in scored.hw.rows]))


def held_out_events(ctx: BuildContext, parts: tuple[tuple[str, tuple[str, ...] | None], ...]) -> list[Events]:
    """The held-out event mixtures (user or event clip held out), scored with the held-out heads. parts: (part,
    hazards counted there); None = every hazard of the system that no other part lists."""
    listed = {k for _, ks in parts if ks for k in ks}
    out = []
    for part, ks in parts:
        hazards = set(ks) if ks else set(ctx.system.keys) - listed
        q = ctx.cache.part(part)
        q = q.select_rows(np.array([bool(r.hazard) and (held(user_of(r)) or held(r.event_clip))
                                    for r in q.rows]))
        out.append(ctx.events(ctx.system.score(q, ctx.held), hazards & set(ctx.system.keys)))
    return out


class SiteProtocol(ABC):
    """One kind of place: its data, calibrations and evaluation. Subclasses are frozen dataclasses."""
    name: str  # the site's name in the bundle, e.g. "home"
    description: str
    result_key: str  # its results in results.json
    background_key: str  # its false-alarm background in the threshold transfer table
    review_tag: str  # name prefix of its false alarms in the listening app
    review_title: str  # their title there ({scene} is filled in)
    device_index: int  # which of `calibrate`'s calibrations is frozen into the bundle

    def without_hazards(self, scored: Scored) -> Scored:
        """The background without the recordings known to hold a real hazard (default: as recorded)."""
        return scored

    @abstractmethod
    def parts(self) -> dict[str, WindowSelection]:
        """The dataset parts this site reads and the windows it reads of each."""

    @abstractmethod
    def load(self, ctx: BuildContext) -> Any:
        """The scored windows this site needs."""

    @abstractmethod
    def calibrate(self, system: System, d: Any) -> list[Site]:
        """The site's calibrations with the final heads."""

    @abstractmethod
    def held_out(self, system: System, d: Any) -> list[Site]:
        """The site's calibrations with the held-out heads."""

    @abstractmethod
    def background(self, d: Any) -> Scored:
        """The background on which this site's false alarms are counted."""

    @abstractmethod
    def evaluate(self, system: System, d: Any, cals: list[Site], held_cals: list[Site], held_events: list[Events],
                 relabel: bool) -> dict:
        """Recall and false alarms at this site."""

    @abstractmethod
    def false_alarms_per_hour(self, result: dict, n: int) -> float:
        """The headline false-alarm rate (n hazards) of `evaluate`'s result."""


def _offsets(site: Site) -> dict:
    return {f"{k}_offsets": dict(v).get("offsets") for k, v in site.params.items()}


@dataclass
class _Recorded:
    cal: Scored
    cal_held: Scored
    background: Scored
    groups: list[Events]


@dataclass(frozen=True)
class RecordedSite(SiteProtocol):
    name: str
    description: str
    calibration_part: str  # the first 24 h of the place's recording
    background_part: str  # its test background (false alarms)
    mixture_part: str  # test mixtures of every hazard over that background
    single_hazard_parts: tuple[tuple[str, str], ...] = ()  # (part, hazard): test mixtures of one hazard
    result_key: str = ""
    background_key: str = ""
    review_tag: str = ""
    review_title: str = ""
    device_index: int = 0

    def parts(self):
        return {p: AllWindows() for p in (self.calibration_part, self.background_part, self.mixture_part)}

    def load(self, ctx):
        p = ctx.cache.part(self.calibration_part)
        cal, cal_held = ctx.system.score(p, ctx.final), ctx.system.score(p, ctx.held)
        del p
        bg = ctx.score(self.background_part)
        groups = [ctx.events(ctx.score(self.mixture_part), set(ctx.system.keys))]
        for part, hazard in self.single_hazard_parts:
            s = ctx.score(part)
            groups.append(Events(s, np.full(len(s.hw.rows), hazard), np.array([r.ebr for r in s.hw.rows])))
        return _Recorded(cal, cal_held, bg, groups)

    def calibrate(self, system, d):
        return [system.calibrate(d.cal, self.name, self.description)]

    def held_out(self, system, d):
        return [system.calibrate(d.cal_held)]

    def background(self, d):
        return d.background

    def evaluate(self, system, d, cals, held_cals, held_events, relabel):
        site, n = cals[self.device_index], len(system.keys)
        fa, hours = system.false_alarms(d.background, site), stream_hours(d.background.hw)
        return {**summarise(collect(system, d.groups, site, relabel), system.keys),
                f"false_alarms_{n}": fa, "hours": hours, f"false_alarms_{n}_per_hour": fa / hours,
                "thresholds": {k: list(v) for k, v in site.thresholds.items()}, **_offsets(site)}

    def false_alarms_per_hour(self, result, n):
        return result[f"false_alarms_{n}_per_hour"]


@dataclass
class _Scenes:
    cal: list[Scored]
    cal_held: list[Scored]
    val: Scored


@dataclass(frozen=True)
class CochlSceneSite(SiteProtocol):
    name: str
    description: str
    scenes: tuple[str, ...] = HOSPITAL_SCENES
    calibration_part: str = data.TRAIN_STREAM  # CochlScene Train: the calibration users' clips of the scenes
    background_part: str = data.VAL_STREAM  # CochlScene Val: false alarms in the same scenes
    draws: int = N_DRAWS
    windows_per_scene: int = DRAW_WINDOWS_PER_SCENE  # 10 s clips per scene in one 24 h draw
    device_index: int = HOSPITAL_DRAW
    result_key: str = ""
    background_key: str = ""
    review_tag: str = ""
    review_title: str = ""
    background_review: Path | None = data.BACKGROUND_REVIEW  # listening verdicts; None = every clip as recorded

    def without_hazards(self, scored):
        if self.background_review is None:
            return scored
        bad = data.background_hazard_clips(self.background_review)
        return scored.select_rows(np.array([r.bg_key not in bad for r in scored.hw.rows]))

    def parts(self):
        return {self.calibration_part: Scenes(self.scenes), self.background_part: Scenes(self.scenes)}

    def _draws(self, scored: Scored) -> list[Scored]:
        """24 h draws from the calibration users (windows_per_scene clips per scene, or all of a scene if fewer). Clips
        with a real hazard leave a draw after it is drawn and are not replaced: the rest of the draw stays the same."""
        scene = np.array([r.scene for r in scored.hw.rows])
        cal = np.array([calibration_clip(r) for r in scored.hw.rows])
        out = []
        for seed in range(self.draws):
            rng = np.random.default_rng(seed)
            rows = np.concatenate([rng.permutation(np.flatnonzero((scene == s) & cal))[:self.windows_per_scene]
                                   for s in self.scenes])
            keep = np.zeros(len(scored.hw.rows), bool)
            keep[rows] = True
            out.append(self.without_hazards(scored.select_rows(keep)))
        return out

    def load(self, ctx):
        val = self.without_hazards(ctx.score(self.background_part))
        cal = ctx.cache.part(self.calibration_part)
        cal = cal.select_rows(np.array([r.scene in self.scenes and is_calibration_user(user_of(r)) for r in cal.rows]))
        d = _Scenes(self._draws(ctx.system.score(cal, ctx.final)), self._draws(ctx.system.score(cal, ctx.held)), val)
        del cal
        return d

    def calibrate(self, system, d):
        return [system.calibrate(c, self.name, self.description) for c in d.cal]

    def held_out(self, system, d):
        return [system.calibrate(c) for c in d.cal_held]

    def background(self, d):
        return d.val

    def evaluate(self, system, d, cals, held_cals, held_events, relabel):
        n = len(system.keys)
        recall = mean_dicts([summarise(collect(system, held_events, s, relabel), system.keys) for s in held_cals])
        vf = [system.false_alarms(d.val, s) for s in cals]
        hours = stream_hours(d.val.hw)
        return {**recall, "note": f"held-out recall: mean over the {self.draws} calibration-user draws",
                f"cochlscene_val_false_alarms_{n}": float(np.median(vf)), "false_alarm_draws": vf,
                "val_hours": hours, f"cochlscene_val_false_alarms_{n}_per_hour": float(np.median(vf)) / hours,
                "thresholds_draws": [{k: list(v) for k, v in s.thresholds.items()} for s in cals],
                **{f"{k}_draws": [_offsets(s)[k] for s in cals] for k in _offsets(cals[0])}}

    def false_alarms_per_hour(self, result, n):
        return result[f"cochlscene_val_false_alarms_{n}_per_hour"]


HOME = RecordedSite(
    "home", "Quiet place (home, quiet hospital ward): SINS Node1, first 24 h of the site's recording",
    data.SINS_PARTS["home_cal"], data.SINS_PARTS["home_bg"], data.SINS_PARTS["home_mix"],
    single_hazard_parts=(("sins_test", "adult_cry"),), result_key="home_sins_test", background_key="sins_test",
    review_tag="sins_test", review_title="SINS test · ngưỡng nhà yên tĩnh")
HOSPITAL = CochlSceneSite(
    "hospital", "Crowded hospital-like place: CochlScene Train scenes Cafe, CrowdedIndoor, Elevator and Restaurant, "
                "calibration users, 24 h draw 2 of 5, without the clips in which a listener heard a hazard",
    result_key="hospital_like", background_key="cochlscene_val_hospital_like", review_tag="cochl_val",
    review_title="CochlScene Val, {scene} · ngưỡng bệnh viện đông người")
SITES = (HOME, HOSPITAL)


@dataclass
class SiteRun:
    """One site through a freeze: its data, calibrations (final and held-out heads)."""
    protocol: SiteProtocol
    data: Any
    cals: list[Site] = field(default_factory=list)
    held_cals: list[Site] = field(default_factory=list)

    @property
    def device(self) -> Site:
        return self.cals[self.protocol.device_index]
