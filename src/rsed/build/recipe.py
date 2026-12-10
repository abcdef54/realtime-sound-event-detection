"""Recipes: everything that decides a frozen detector, as data. Tyto, Strix and Bubo are the same recipe on three
backbones.

A recipe names its inputs (the int8 feature model and the cached feature files of that model), its heads (outputs,
training set, weight decay, context), the hazards (each with its score source and k-of-n rule, as the runtime's HazardSpec), the fallback, the
false-alarm budget, the sites it is calibrated for (rsed.build.sites) and the relabelling rules with the protocol that
chooses their thresholds. `rsed build` turns a recipe into a detector bundle (rsed.detector) plus its dataset
evaluation. A new hazard, score source, head or site is a change of recipe data, not of the build code.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from ..detector import EvidenceFallback, HazardSpec, KofN
from ..detector.sources import CalibratedOr, ContextHeadOutput, HeadOutput
from ..registry import Registry
from . import data
from .sites import SITES, SiteProtocol
from .training_sets import AdultCrying, ExtraPositives, HazardMixtures, TrainingSet

RECIPES: Registry["Recipe"] = Registry("recipe")

FIT_MODES = ("fixed", "hold_out_ap")


@dataclass(frozen=True)
class HeadRecipe:
    """One linear head: its outputs, what it trains on and how its weight decay is set.

    fit "fixed": one weight decay; the frozen ("final") head trains on everything, the "held" head without the hold-out.
    fit "hold_out_ap": the weight decay with the best hold-out average precision; the final head then refits on
    train + hold-out, the held head trains without the hold-out.
    The head reads the window's feature vector, with its mean over the last `context_windows` windows appended when
    that is more than 1."""
    name: str
    outputs: tuple[str, ...]
    training: TrainingSet
    weight_decays: tuple[float, ...]
    fit: str = "fixed"
    context_windows: int = 1

    def __post_init__(self):
        if self.fit not in FIT_MODES:
            raise ValueError(f"head {self.name}: fit must be one of {FIT_MODES}")
        if self.fit == "fixed" and len(self.weight_decays) != 1:
            raise ValueError(f"head {self.name}: a fixed fit takes one weight decay")

    @property
    def file(self) -> str:
        """The head's file in a bundle."""
        return f"head_{self.name}.npz"


def generation_3_heads(weight_decay: float = 0.1, crying_context_windows: int = 2) -> tuple[HeadRecipe, ...]:
    """The three heads of the generation 3.5 detectors, all on the feature vector: 7 hazard outputs (explosion and
    fireworks still apart: the detector merges them by a calibrated OR of their AudioSet logits), baby crying, adult
    crying with context. `weight_decay`: the main and baby crying heads (0.1: research/benchmark_results/
    head_weight_decay); the adult crying head chooses its own by hold-out average precision."""
    main = ("explosion", "glass_break", "scream", "alarm", "siren", "fireworks", "dog_bark")
    return (HeadRecipe("main", main, HazardMixtures(), (weight_decay,)),
            HeadRecipe("baby_cry", ("baby_cry",), ExtraPositives("baby_train", negatives_of="main"), (weight_decay,)),
            HeadRecipe("adult_cry", ("adult_cry",), AdultCrying(), (0.0, 1e-4, 1e-3, 1e-2), fit="hold_out_ap",
                       context_windows=crying_context_windows))


def generation_3_hazards(crying_context_windows: int = 2) -> tuple[HazardSpec, ...]:
    """The 8 hazards of the generation 3.5 detectors. Explosion and fireworks are one class: a calibrated OR of their
    direct AudioSet logits; baby crying and adult crying have heads of their own (adult crying with context)."""
    def main(k: str, rule: KofN) -> HazardSpec:
        return HazardSpec(k, HeadOutput("main", k), rule)
    return (HazardSpec("explosion", CalibratedOr(("explosion", "fireworks"), ((426, 436), (432, 433))), KofN(1, 1)),
            main("glass_break", KofN(2, 3)), main("scream", KofN(2, 3)), main("alarm", KofN(3, 4)),
            HazardSpec("baby_cry", HeadOutput("baby_cry", "baby_cry"), KofN(2, 3)),
            main("siren", KofN(1, 1)), main("dog_bark", KofN(3, 4)),
            HazardSpec("adult_cry", ContextHeadOutput("adult_cry", crying_context_windows), KofN(2, 2)))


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
class BlockProjection:
    """Retain selected pooled blocks and all logits of a released INT8 feature model."""

    source_bundle: str
    blocks: tuple[str, ...]


@dataclass(frozen=True)
class Recipe:
    name: str  # bundle name, e.g. "strix_3.5"
    title: str  # e.g. "Strix 3.5"
    backbone: str  # EfficientAT model (mn02 = Tyto, mn04 = Strix, mn05 = Bubo)
    features_key: str  # key of this backbone's int8 outputs in the cached feature files
    feature_model: Path  # the int8 TFLite feature model (blocks, direct logits, extra outputs; rsed build export)
    feature_metadata: Path  # its metadata (quantisation, output layout)
    direct_classes: tuple[int, ...]  # AudioSet classes whose logits the feature model outputs ("direct")
    window_features: Path  # cached int8 outputs of every window, see build.data
    heads: tuple[HeadRecipe, ...]  # trained in this order (a head may train on an earlier head's set)
    extra_classes: tuple[int, ...] = (22, 24, 25, 38)  # one-value outputs: crying, whimper, wail / moan, groan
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
    block_projection: BlockProjection | None = None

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
        heads = {}
        for h in self.heads:
            missing = [u for u in h.training.uses() if u not in heads]
            if h.name in heads or missing:
                raise ValueError(f"{self.name}: head {h.name} is listed twice or trains on a later / unknown head {missing}")
            heads[h.name] = h
        for hz in self.hazards:
            for name in hz.source.heads():
                head = heads.get(name)
                if head is None:
                    raise ValueError(f"{self.name}: {hz.key} reads head {name}, which the recipe does not train")
                if isinstance(hz.source, HeadOutput) and hz.source.output not in head.outputs:
                    raise ValueError(f"{self.name}: {hz.key} reads output {hz.source.output} that head {name} lacks")
                if hz.source.head_context() != head.context_windows:
                    raise ValueError(f"{self.name}: {hz.key} reads head {name} with {hz.source.head_context()} context "
                                     f"windows, the head is trained with {head.context_windows}")

    def head(self, name: str) -> HeadRecipe:
        return next(h for h in self.heads if h.name == name)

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


STRIX_35 = register(Recipe(
    "strix_3.5", "Strix 3.5", "mn04", "strix", Path("exports/features/strix_w2s_int8_cry4.tflite"),
    Path("exports/features/strix_w2s_int8_cry4.json"),
    (23, 74, 75, 77, 79, 310, 322, 323, 324, 325, 396, 397, 399, 400, 426, 432, 433, 436, 481),
    Path("results/gen3"), generation_3_heads(),
    description="MN04 int8 features (blocks, direct logits, 4 crying-like AudioSet outputs: 215 values) read by every "
                "head: 7-output linear head (adult crying mixtures as negatives), baby cry head, adult crying head "
                "with 2-window context; explosion and fireworks merged by a calibrated OR"))
TYTO_35 = register(Recipe(
    "tyto_3.5", "Tyto 3.5", "mn02", "tyto", Path("exports/features/tyto_w2s_int8_cry4.tflite"),
    Path("exports/features/tyto_w2s_int8_cry4.json"),
    (23, 75, 77, 79, 310, 322, 323, 324, 325, 396, 397, 398, 399, 400, 426, 432, 433, 436),
    Path("results/gen3_tyto"), generation_3_heads(),
    description="the Strix 3.5 recipe on the MN02 backbone (118 feature values)"))
BUBO_35 = register(Recipe(
    "bubo_3.5", "Bubo 3.5", "mn05", "mn05", Path("exports/features/mn05_w2s_int8_cry4.tflite"),
    Path("exports/features/mn05_w2s_int8_cry4.json"), STRIX_35.direct_classes,
    Path("results/gen3_mn05"), generation_3_heads(),
    description="the Strix 3.5 recipe on the MN05 backbone (263 feature values)"))


TYTO_36 = register(replace(
    TYTO_35,
    name="tyto_3.6",
    title="Tyto 3.6",
    feature_model=Path("exports/features/tyto_3.6_int8.tflite"),
    feature_metadata=Path("exports/features/tyto_3.6.json"),
    window_features=Path("results/gen3_tyto_36"),
    budget_per_hour=2.5 / 24,
    block_projection=BlockProjection("tyto_3.5", ("b5", "b11")),
    description="MN02 INT8 b5 and b11 plus 22 AudioSet logits (54 values), calibrated for both sites at 2/day",
))
