"""Hand-curated mapping AudioSet (527 classes) -> ESC-50 (50 classes) for zero-shot evaluation of
the *pretrained AudioSet head*.

Rules used to build the table (enforced by `validate_mapping`):
  1. Every AudioSet class is referenced by index AND exact display name from
     class_labels_indices.csv; a mismatch is an error (no fuzzy matching).
  2. An AudioSet class may be assigned to at most ONE ESC-50 class. Classes that would be shared
     (e.g. "Chicken, rooster" for both `rooster` and `hen`, "Door" for both door classes, "Clock"
     for both clock classes, "Aircraft" which contains "Helicopter") are excluded and listed in
     `rejected` with the reason.
  3. Only semantically valid matches are used. Look-alike names with a different meaning are
     rejected (e.g. AudioSet "Mouse" is the animal, not a computer mouse).
  4. ESC-50 classes without a valid AudioSet counterpart are marked UNSUPPORTED and excluded from
     closed-set metrics instead of being forced onto a wrong label.

Tiers:
  direct  - the AudioSet class(es) name the same sound source/event.
  related - the AudioSet class is broader/narrower or an onomatopoeic class (e.g. "Creak") that
            covers the ESC-50 class but is not specific to it. Reported separately.

Clip score for an ESC-50 class = max sigmoid probability over its mapped AudioSet classes
(the AudioSet head is multi-label; max-pooling over the mapped labels is the standard way to
merge sibling/child labels without re-training).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..labels import audioset_classes

DIRECT, RELATED, UNSUPPORTED = "direct", "related", "unsupported"


@dataclass(frozen=True)
class ClassMapping:
    esc50: str
    tier: str
    audioset: tuple[tuple[int, str], ...] = ()
    note: str = ""
    rejected: tuple[tuple[str, str], ...] = field(default=())  # (AudioSet name, reason)


def _m(esc, tier, pairs=(), note="", rejected=()):
    return ClassMapping(esc, tier, tuple(pairs), note, tuple(rejected))


ESC50_TO_AUDIOSET: tuple[ClassMapping, ...] = (
    # ---------------- Animals
    _m("dog", DIRECT, [(74, "Dog"), (75, "Bark"), (76, "Yip"), (77, "Howl"), (78, "Bow-wow"),
                       (79, "Growling"), (80, "Whimper (dog)")],
       rejected=[("Canidae, dogs, wolves", "wild-animal class, includes wolves")]),
    _m("rooster", DIRECT, [(101, "Crowing, cock-a-doodle-doo")],
       rejected=[("Chicken, rooster", "shared with ESC-50 'hen'")]),
    _m("pig", DIRECT, [(93, "Pig"), (94, "Oink")]),
    _m("cow", DIRECT, [(90, "Cattle, bovinae"), (91, "Moo")],
       rejected=[("Cowbell", "musical instrument, not a cow vocalisation")]),
    _m("frog", DIRECT, [(132, "Frog"), (133, "Croak")]),
    _m("cat", DIRECT, [(81, "Cat"), (82, "Purr"), (83, "Meow"), (85, "Caterwaul")],
       rejected=[("Hiss", "generic (snakes, steam, ...)")]),
    _m("hen", RELATED, [(100, "Cluck")], note="'Cluck' is the hen call; no hen-specific class",
       rejected=[("Chicken, rooster", "shared with ESC-50 'rooster'"), ("Fowl", "too broad")]),
    _m("insects", RELATED, [(126, "Insect"), (128, "Mosquito"), (129, "Fly, housefly"),
                            (131, "Bee, wasp, etc.")],
       note="AudioSet 'Insect' is the parent of 'Cricket' (ESC-50 'crickets')",
       rejected=[("Cricket", "assigned to ESC-50 'crickets'"), ("Buzz", "generic onomatopoeia")]),
    _m("sheep", DIRECT, [(97, "Sheep"), (96, "Bleat")]),
    _m("crow", DIRECT, [(117, "Crow"), (118, "Caw")]),
    # ---------------- Natural soundscapes & water
    _m("rain", DIRECT, [(289, "Rain"), (290, "Raindrop"), (291, "Rain on surface")]),
    _m("sea_waves", DIRECT, [(295, "Waves, surf"), (294, "Ocean")]),
    _m("crackling_fire", DIRECT, [(298, "Fire")],
       rejected=[("Crackle", "generic onomatopoeia (also fireworks, vinyl, ...)")]),
    _m("crickets", DIRECT, [(127, "Cricket")]),
    _m("chirping_birds", RELATED, [(112, "Bird vocalization, bird call, bird song"), (113, "Chirp, tweet")],
       note="bird vocalisation classes also cover crow / rooster / hen calls",
       rejected=[("Bird", "parent of 'Crow'")]),
    _m("water_drops", DIRECT, [(448, "Drip")]),
    _m("wind", DIRECT, [(283, "Wind"), (285, "Wind noise (microphone)")]),
    _m("pouring_water", DIRECT, [(449, "Pour"), (452, "Fill (with liquid)")]),
    _m("toilet_flush", DIRECT, [(374, "Toilet flush")]),
    _m("thunderstorm", DIRECT, [(286, "Thunderstorm"), (287, "Thunder")]),
    # ---------------- Human, non-speech
    _m("crying_baby", DIRECT, [(23, "Baby cry, infant cry")]),
    _m("sneezing", DIRECT, [(49, "Sneeze")]),
    _m("clapping", DIRECT, [(63, "Clapping"), (67, "Applause")]),
    _m("breathing", RELATED, [(41, "Breathing"), (42, "Wheeze"), (44, "Gasp"), (45, "Pant"), (46, "Snort")],
       note="AudioSet 'Breathing' is the parent of 'Snoring' (ESC-50 'snoring')",
       rejected=[("Snoring", "assigned to ESC-50 'snoring'")]),
    _m("coughing", DIRECT, [(47, "Cough")]),
    _m("footsteps", DIRECT, [(53, "Walk, footsteps")]),
    _m("laughing", DIRECT, [(16, "Laughter"), (17, "Baby laughter"), (18, "Giggle"), (19, "Snicker"),
                            (20, "Belly laugh"), (21, "Chuckle, chortle")]),
    _m("brushing_teeth", DIRECT, [(375, "Toothbrush"), (376, "Electric toothbrush")]),
    _m("snoring", DIRECT, [(43, "Snoring")]),
    _m("drinking_sipping", UNSUPPORTED,
       note="no drinking / sipping / slurping / swallowing class in the 527 AudioSet labels",
       rejected=[("Gargling", "different action"), ("Chewing, mastication", "eating, not drinking"),
                 ("Liquid", "generic liquid sounds (pour, splash, ...)")]),
    # ---------------- Interior / domestic
    _m("door_wood_knock", DIRECT, [(359, "Knock")],
       rejected=[("Door", "parent class shared with 'door_wood_creaks'")]),
    _m("mouse_click", UNSUPPORTED,
       note="no computer-mouse class in AudioSet",
       rejected=[("Mouse", "the animal - invalid mapping"),
                 ("Clicking", "generic onomatopoeia shared by keyboards / clocks / switches")]),
    _m("keyboard_typing", DIRECT, [(384, "Typing"), (386, "Computer keyboard")],
       rejected=[("Typewriter", "different device")]),
    _m("door_wood_creaks", RELATED, [(486, "Creak")], note="'Creak' is onomatopoeic, not door-specific",
       rejected=[("Door", "parent class shared with 'door_wood_knock'"), ("Squeak", "different sound")]),
    _m("can_opening", UNSUPPORTED,
       note="no can-opening / fizz class in AudioSet",
       rejected=[("Burst, pop", "generic onomatopoeia")]),
    _m("washing_machine", UNSUPPORTED,
       note="'Washing machine' exists in the AudioSet ontology but is NOT one of the 527 trained labels",
       rejected=[("Mechanisms", "too generic")]),
    _m("vacuum_cleaner", DIRECT, [(377, "Vacuum cleaner")]),
    _m("clock_alarm", DIRECT, [(395, "Alarm clock")],
       rejected=[("Alarm", "parent of sirens, car alarms, smoke alarms"),
                 ("Clock", "parent shared with 'clock_tick'")]),
    _m("clock_tick", DIRECT, [(407, "Tick"), (408, "Tick-tock")],
       rejected=[("Clock", "parent shared with 'clock_alarm'")]),
    _m("glass_breaking", DIRECT, [(443, "Shatter")],
       rejected=[("Glass", "also covers clinking glasses")]),
    # ---------------- Exterior / urban
    _m("helicopter", DIRECT, [(339, "Helicopter")]),
    _m("chainsaw", DIRECT, [(347, "Chainsaw")]),
    _m("siren", DIRECT, [(396, "Siren"), (397, "Civil defense siren"), (322, "Emergency vehicle"),
                         (323, "Police car (siren)"), (324, "Ambulance (siren)"),
                         (325, "Fire engine, fire truck (siren)")]),
    _m("car_horn", DIRECT, [(308, "Vehicle horn, car horn, honking"), (309, "Toot"),
                            (318, "Air horn, truck horn")],
       rejected=[("Car alarm", "alarm, not horn")]),
    _m("engine", DIRECT, [(343, "Engine"), (344, "Light engine (high frequency)"),
                          (348, "Medium engine (mid frequency)"), (349, "Heavy engine (low frequency)"),
                          (350, "Engine knocking"), (351, "Engine starting"), (352, "Idling"),
                          (353, "Accelerating, revving, vroom")]),
    _m("train", DIRECT, [(329, "Train"), (328, "Rail transport"), (332, "Railroad car, train wagon"),
                         (333, "Train wheels squealing"), (331, "Train horn"), (330, "Train whistle")]),
    _m("church_bells", DIRECT, [(201, "Church bell")], rejected=[("Bell", "parent of all bells")]),
    _m("airplane", DIRECT, [(340, "Fixed-wing aircraft, airplane"), (337, "Jet engine"),
                            (338, "Propeller, airscrew")],
       rejected=[("Aircraft", "parent of 'Helicopter'"), ("Aircraft engine", "also helicopters")]),
    _m("fireworks", DIRECT, [(432, "Fireworks"), (433, "Firecracker")]),
    _m("hand_saw", DIRECT, [(421, "Sawing")],
       rejected=[("Power tool", "covers drills etc."), ("Chainsaw", "assigned to ESC-50 'chainsaw'")]),
)


def validate_mapping(esc50_class_names: list[str] | None = None,
                     mapping: tuple[ClassMapping, ...] | None = None) -> None:
    """Raise if `mapping` (default: the ESC-50 table) violates any rule in the module docstring."""
    mapping = ESC50_TO_AUDIOSET if mapping is None else mapping
    classes = audioset_classes()
    seen: dict[int, str] = {}
    for m in mapping:
        assert m.tier in (DIRECT, RELATED, UNSUPPORTED), m
        assert (m.tier == UNSUPPORTED) == (len(m.audioset) == 0), f"{m.esc50}: tier/labels mismatch"
        for idx, name in m.audioset:
            if classes[idx].name != name:
                raise ValueError(f"{m.esc50}: AudioSet index {idx} is '{classes[idx].name}', not '{name}'")
            if idx in seen:
                raise ValueError(f"AudioSet '{name}' mapped to both '{seen[idx]}' and '{m.esc50}'")
            seen[idx] = m.esc50
    names = [m.esc50 for m in mapping]
    assert len(set(names)) == len(names), "each target class must appear exactly once"
    if mapping is ESC50_TO_AUDIOSET:
        assert len(names) == 50, "mapping must cover the 50 ESC-50 classes"
    if esc50_class_names is not None and set(esc50_class_names) != set(names):
        raise ValueError(f"mapping/ESC-50 class mismatch: {set(esc50_class_names) ^ set(names)}")


def mapping_by_name(mapping: tuple[ClassMapping, ...] | None = None) -> dict[str, ClassMapping]:
    """Target class name -> ClassMapping (the `esc50` field holds the target class name)."""
    return {m.esc50: m for m in (ESC50_TO_AUDIOSET if mapping is None else mapping)}


def esc50_scores(probs: np.ndarray, esc50_class_names: list[str],
                 mapping: tuple[ClassMapping, ...] | None = None) -> tuple[np.ndarray, list[int]]:
    """AudioSet probabilities (N, 527) -> ESC-50 scores (N, 50); unsupported columns are NaN.

    Returns the score matrix and the list of supported ESC-50 class indices.
    """
    validate_mapping(esc50_class_names, mapping)
    mp = mapping_by_name(mapping)
    scores = np.full((probs.shape[0], len(esc50_class_names)), np.nan, dtype=np.float32)
    supported = []
    for c, name in enumerate(esc50_class_names):
        idx = [i for i, _ in mp[name].audioset]
        if idx:
            scores[:, c] = probs[:, idx].max(axis=1)
            supported.append(c)
    return scores, supported
