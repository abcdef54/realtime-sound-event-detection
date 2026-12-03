"""Recipes: everything that decides a frozen detector, as data. Strix and Tyto are the same recipe on two backbones.

A recipe names its inputs (the int8 feature model and the cached feature files of that model), its heads and how they
are trained, the hazards (each with its score source and k-of-n rule, as the runtime's HazardSpec), the fallback, the
false-alarm budget, the sites it is calibrated for (rsed.build.sites) and the relabelling rules with the protocol that
chooses their thresholds. `rsed build` turns a recipe into a detector bundle (rsed.detector) plus its dataset
evaluation. A new hazard, score source or site is a change of recipe data, not of the build code.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..detector import EvidenceFallback, HazardSpec, KofN
from ..detector.sources import CalibratedOr, ContextHeadOutput, HeadOutput
from ..registry import Registry
from . import data
from .sites import SITES, SiteProtocol

RECIPES: Registry["Recipe"] = Registry("recipe")

HEAD_CLASSES = ("explosion", "glass_break", "scream", "alarm", "siren", "fireworks", "dog_bark")  # main head outputs


def generation_3_hazards(crying_context_windows: int = 2) -> tuple[HazardSpec, ...]:
    """The 8 hazards of the generation 3.2 detectors. Explosion and fireworks are one class: a calibrated OR of their
    direct AudioSet logits; baby crying and adult crying have heads of their own (adult crying with context)."""
    def main(k: str, rule: KofN) -> HazardSpec:
        return HazardSpec(k, HeadOutput("main", k), rule)
    return (HazardSpec("explosion", CalibratedOr(("explosion", "fireworks"), ((426, 436), (432, 433))), KofN(1, 1)),
            main("glass_break", KofN(2, 3)), main("scream", KofN(2, 3)), main("alarm", KofN(3, 4)),
            HazardSpec("baby_cry", HeadOutput("baby_cry", "baby_cry"), KofN(2, 3)),
            main("siren", KofN(1, 1)), main("dog_bark", KofN(3, 4)),
            HazardSpec("adult_cry", ContextHeadOutput("adult_cry", crying_context_windows, True), KofN(2, 2)))


@dataclass(frozen=True)
class RelabelProtocol:
    """How the threshold of a relabelling rule (`rename` reported as `to`) is chosen on held-out mixtures.

    For each candidate theta (ascending) and each site's held-out thresholds: the share of detected `rename` events
    whose label is moved away (lost) and the share of detected `to` events that `rename` would also have claimed
    (gained). Candidates losing more than `max_lost` at any site are out. choice "smallest": the smallest remaining
    theta; "most_gain": the one moving most `to` labels back, then losing least, then the smallest. No remaining
    theta: the rule is not applied. `lag_s`: a `rename` window counts on its event up to this long after the event.
    """
    rename: str
    to: str
    choice: str
    lag_s: float
    thetas: tuple[float, ...] = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99)
    max_lost: float = 0.02


@dataclass(frozen=True)
class Recipe:
    name: str  # bundle name, e.g. "strix_3.2"
    title: str  # e.g. "Strix 3.2"
    backbone: str  # EfficientAT model (mn04 = Strix, mn02 = Tyto)
    features_key: str  # key of this backbone's int8 outputs in the cached feature files
    feature_model: Path  # the int8 TFLite feature model (blocks, direct logits, extra outputs; rsed build export)
    feature_metadata: Path  # its metadata (quantisation, output layout)
    direct_classes: tuple[int, ...]  # AudioSet classes whose logits the feature model outputs ("direct")
    window_features: Path  # cached int8 outputs of every window (main + extra), see build.data
    head_weight_decay: float  # main and baby cry heads (chosen with the generation 2 heads)
    extra_classes: tuple[int, ...] = (22, 24, 25, 38)  # one-value outputs: crying, whimper, wail / moan, groan
    crying_weight_decays: tuple[float, ...] = (0.0, 1e-4, 1e-3, 1e-2)  # chosen on the hold-out by average precision
    crying_context_windows: int = 2
    hazards: tuple[HazardSpec, ...] = field(default_factory=generation_3_hazards)
    fallback: EvidenceFallback = EvidenceFallback(3, "equal", "logit")
    budget_per_hour: float = 0.5 / 8  # per hazard, for the primary rule and for the fallback each
    relabelling: tuple[RelabelProtocol, ...] = (
        RelabelProtocol("dog_bark", "adult_cry", "most_gain", lag_s=3.0),
        RelabelProtocol("scream", "baby_cry", "smallest", lag_s=2.0))
    relabel_in_evaluation: bool = True  # dataset recall counts decisions after relabelling, as the detector reports
    sites: tuple[SiteProtocol, ...] = SITES  # the places it is calibrated for, each frozen into the bundle
    held_out_parts: tuple[tuple[str, tuple[str, ...] | None], ...] = data.HELD_OUT_PARTS
    window_seconds: float = 2.0
    hop_seconds: float = 1.0
    description: str = ""

    def __post_init__(self):
        keys = self.keys
        if len(set(keys)) != len(keys):
            raise ValueError(f"{self.name}: a hazard is listed twice: {keys}")
        for r in self.relabelling:
            if r.rename not in keys or r.to not in keys:
                raise ValueError(f"{self.name}: relabelling {r.rename} -> {r.to} names a hazard the recipe lacks")
        names = [s.name for s in self.sites]
        if not names or len(set(names)) != len(names):
            raise ValueError(f"{self.name}: sites must be listed once each: {names}")
        for h in self.hazards:
            if isinstance(h.source, ContextHeadOutput) and h.source.context_windows != self.crying_context_windows:
                raise ValueError(f"{self.name}: {h.key} reads {h.source.context_windows} context windows, its head "
                                 f"is trained with {self.crying_context_windows}")

    @property
    def keys(self) -> list[str]:
        return [h.key for h in self.hazards]

    def hazard(self, key: str) -> HazardSpec:
        return next(h for h in self.hazards if h.key == key)

    def rule(self, key: str) -> KofN:
        return self.hazard(key).rule

    @property
    def work_dir(self) -> Path:
        """Trained heads and intermediate results of this recipe."""
        return Path("results/build") / self.name


def register(recipe: Recipe) -> Recipe:
    return RECIPES.add(recipe.name, recipe)


STRIX_32 = register(Recipe(
    "strix_3.2", "Strix 3.2", "mn04", "strix", Path("exports/features/strix_w2s_int8_cry4.tflite"),
    Path("exports/features/strix_w2s_int8_cry4.json"),
    (23, 74, 75, 77, 79, 310, 322, 323, 324, 325, 396, 397, 399, 400, 426, 432, 433, 436, 481),
    Path("results/gen3"), head_weight_decay=0.01,
    description="MN04 int8 features; 7-output linear head (adult crying mixtures as negatives), baby cry head, adult "
                "crying head on [features, 4 crying-like AudioSet outputs] with 2-window context; explosion and "
                "fireworks merged by a calibrated OR"))
TYTO_32 = register(Recipe(
    "tyto_3.2", "Tyto 3.2", "mn02", "tyto", Path("exports/features/tyto_w2s_int8_cry4.tflite"),
    Path("exports/features/tyto_w2s_int8_cry4.json"),
    (23, 75, 77, 79, 310, 322, 323, 324, 325, 396, 397, 398, 399, 400, 426, 432, 433, 436),
    Path("results/gen3_tyto"), head_weight_decay=0.001,
    description="the Strix 3.2 recipe on the MN02 backbone"))
