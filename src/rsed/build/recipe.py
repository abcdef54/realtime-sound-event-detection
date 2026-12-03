"""Recipes: everything that decides a frozen detector, as data. Strix and Tyto are the same recipe on two backbones.

A recipe names its inputs (the int8 feature model and the cached feature files of that model), its heads and how they
are trained, the hazards with their score sources and k-of-n rules, the fallback, the false-alarm budget, the sites
it is calibrated for and the relabelling rules with the protocol that chooses their thresholds. `rsed build` turns a
recipe into a detector bundle (rsed.detector) plus its dataset evaluation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..detector import EvidenceFallback, KofN
from ..registry import Registry

RECIPES: Registry["Recipe"] = Registry("recipe")

HEAD_CLASSES = ("explosion", "glass_break", "scream", "alarm", "siren", "fireworks", "dog_bark")  # main head outputs
HAZARDS = ("explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "dog_bark", "adult_cry")
RULES = {"explosion": (1, 1), "glass_break": (2, 3), "scream": (2, 3), "alarm": (3, 4), "baby_cry": (2, 3),
         "siren": (1, 1), "dog_bark": (3, 4), "adult_cry": (2, 2)}
MERGED_EXPLOSION = (("explosion", (426, 436)), ("fireworks", (432, 433)))  # parts of the calibrated-OR explosion
SITES = {"home": "Quiet place (home, quiet hospital ward): SINS Node1, first 24 h of the site's recording",
         "hospital": "Crowded hospital-like place: CochlScene Train scenes Cafe, CrowdedIndoor, Elevator and Restaurant, "
                     "calibration users, 24 h draw 2 of 5"}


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
    hazards: tuple[str, ...] = HAZARDS
    rules: dict = field(default_factory=lambda: dict(RULES))
    fallback: EvidenceFallback = EvidenceFallback(3, "equal", "logit")
    budget_per_hour: float = 0.5 / 8  # per hazard, for the primary rule and for the fallback each
    relabelling: tuple[RelabelProtocol, ...] = (
        RelabelProtocol("dog_bark", "adult_cry", "most_gain", lag_s=3.0),
        RelabelProtocol("scream", "baby_cry", "smallest", lag_s=2.0))
    relabel_in_evaluation: bool = True  # dataset recall counts decisions after relabelling, as the detector reports
    window_seconds: float = 2.0
    hop_seconds: float = 1.0
    description: str = ""

    def rule(self, key: str) -> KofN:
        return KofN(*self.rules[key])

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
