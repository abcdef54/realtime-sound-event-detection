"""The hazard event classes of the data: where their example clips come from and how they are mixed.

This registry decides the training and test events (rsed.hazards.events) and the mixtures (rsed.hazards.mixtures): which
datasets and labels give a hazard's clips, its mixing levels (`ebrs`) and its `kind` (continuous events are cropped
to a longer span). A frozen detector's classes, score sources and rules come from its recipe (rsed.build.recipe):
e.g. Strix 3.2 merges fireworks into explosion and trains its adult crying head on separate crying mixtures, while
both stay separate event classes here.

Each hazard also lists the AudioSet classes that name it (`audioset`, plus `audioset_optional` candidates and
`context_gated` classes that are ordinary in some scenes), as documentation and for `rsed hazards list`.
Rules (enforced by `validate_hazards`): every AudioSet class is given by index AND exact display name; no AudioSet
class belongs to two hazards; keys are unique. `enabled=False` leaves a hazard's events out of the generated mixtures.
Tier 1 = always a hazard; tier 2 = depends on where the device is.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..labels import audioset_classes

AS = tuple[tuple[int, str], ...]


@dataclass(frozen=True)
class Hazard:
    key: str
    name: str
    tier: int
    audioset: AS
    audioset_optional: AS = ()
    context_gated: tuple[int, ...] = ()
    fsd50k: tuple[str, ...] = ()  # FSD50K labels: clips where the label is rated present-and-predominant
    fsd50k_exclude: tuple[str, ...] = ()  # drop clips that also carry one of these labels
    fsd50k_review: tuple[str, ...] = ()  # labels of the manual review (metadata/fsd50k_alarm_review.csv)
    esc50: tuple[str, ...] = ()
    aob: tuple[str, ...] = ()  # Dataset-AOB eval classes (only those that are not mixed with other sounds)
    tut_rare: str | None = None  # TUT Rare Sound Events 2017 class (mixtures, evaluated separately)
    kind: str = "continuous"  # "impulsive": happens once (one-shot or two overlapping windows); "continuous": N-shots
    enabled: bool = True
    absorbs: tuple[str, ...] = ()  # former hazard keys merged into this one (events labelled with them count here)
    # event-to-background ratios (dB) at which its examples are mixed, and the lowest one at which an alert is
    # required: lower levels are reported for reference only ("very far": missing them is acceptable)
    ebrs: tuple[float, ...] = (0.0, 6.0, 10.0, 20.0, 30.0)
    alert_min_ebr: float = 6.0
    # False: the detector runs (its false alarms count) but its recall is not scored, because the test examples
    # are not trustworthy (e.g. fire: most clips are ambiguous by ear)
    recall_scored: bool = True
    note: str = ""

    @property
    def indices(self) -> tuple[int, ...]:
        return tuple(i for i, _ in self.audioset)

    @property
    def optional_indices(self) -> tuple[int, ...]:
        return tuple(i for i, _ in self.audioset_optional)


# Mixing levels, decided by ear on 2026-11-27 (research/listening_reviews/hazard_loudness_review.csv, far_near_ladder_review.csv):
# -6 dB sounded like "a dog several houses away" (dropped), 0 dB like "the neighbour's dog" (no alert needed,
# except baby cry), +6 dB "a dog in the back yard while watching TV" (alert), +20 / +30 dB "4-5 m away".

# labels that make an FSD50K example unusable for every hazard (the sound sits inside music)
FSD50K_EXCLUDE_ALWAYS = ("Music", "Musical_instrument")

HAZARDS: tuple[Hazard, ...] = (
    # ------------------------------------------------------------------ tier 1
    Hazard("gunshot", "Gunshot", 1,
           ((427, "Gunshot, gunfire"), (428, "Machine gun"), (429, "Fusillade"), (430, "Artillery fire")),
           audioset_optional=((431, "Cap gun"), (434, "Burst, pop")),
           fsd50k=("Gunshot_and_gunfire",), fsd50k_exclude=("Fireworks",),
           aob=("gun_shot",), tut_rare="gunshot", kind="impulsive", enabled=False,
           note="disabled on 2026-11-27: the system targets Viet Nam, where gunshots are rare, and in a home the "
                "gunshot classes fire on kitchen impacts (dishes, pots), so its 24 h site threshold ends far above "
                "real gunshots. Merging it into explosion made explosion use the gunshot classes too (explosion at "
                "home 53 % -> 4 %), so it stays a separate hazard that can be switched back on"),
    Hazard("explosion", "Explosion", 1, ((426, "Explosion"), (436, "Boom")),
           audioset_optional=((466, "Bang"),),
           fsd50k=("Boom",), fsd50k_exclude=("Gunshot_and_gunfire", "Fireworks", "Thunder", "Thunderstorm"), kind="impulsive",
           note="FSD50K 'Explosion' is a parent label (gunshot, fireworks...); only 'Boom' clips are used. Some of them "
                "sound like thunder (review 2026-11-27)"),
    Hazard("glass_break", "Glass breaking", 1,
           ((443, "Shatter"), (470, "Breaking"), (469, "Smash, crash")),
           audioset_optional=((441, "Glass"), (442, "Chink, clink")), context_gated=(441, 442),
           fsd50k=("Shatter",), esc50=("glass_breaking",), aob=("glass_breaking",), tut_rare="glassbreak", kind="impulsive",
           note="Glass / Chink, clink are what the tagger uses most for breaking glass, but they are ordinary "
                "in kitchens and cafes"),
    Hazard("scream", "Scream", 1, ((14, "Screaming"),), audioset_optional=((12, "Battle cry"),),
           fsd50k=("Screaming",), fsd50k_exclude=("Singing",), aob=("screams",), ebrs=(6.0, 10.0, 12.0, 20.0, 30.0),
           note="mixed at +6 dB and above: at -6 / 0 dB most screams sounded too quiet (review 2026-11-27)"),
    Hazard("alarm", "Alarm (smoke / fire / security / car)", 1,
           ((399, "Smoke detector, smoke alarm"), (400, "Fire alarm"), (310, "Car alarm")),
           audioset_optional=((388, "Alarm"), (398, "Buzzer"), (481, "Beep, bleep")),
           fsd50k_review=("smoke_fire_alarm", "security_alarm", "car_alarm"),
           note="smoke, fire and security alarms are often indistinguishable by ear (manual review 2026-11-26), "
                "so they form one hazard; FSD50K only has the mixed parent label 'Alarm'"),
    Hazard("baby_cry", "Baby crying", 1, ((23, "Baby cry, infant cry"),),
           esc50=("crying_baby",), tut_rare="babycry", ebrs=(0.0, 6.0, 10.0, 20.0), alert_min_ebr=0.0,
           note="the tagger often calls it Cat / Meow; FSD50K has no baby-cry label (its baby cries sit under "
                "Crying_and_sobbing: 96 of them were found by ear on 2026-11-30, review label 'baby_cry' in "
                "metadata/fsd50k_crying_review.csv, kept for a future baby-cry head). 'Crying, sobbing' and "
                "'Whimper' were optional candidates here until 2026-11-30 (never chosen: the deployed models use "
                "class 23 only) and now belong to adult_cry"),
    Hazard("adult_cry", "Adult crying", 1, ((22, "Crying, sobbing"),),
           audioset_optional=((24, "Whimper"), (25, "Wail, moan")),
           fsd50k_review=("adult_cry",), enabled=False,
           note="added 2026-11-30 after a real recording (VTV news clip) where a woman crying was called scream / dog "
                "bark. Data: by-ear review of every FSD50K Crying_and_sobbing clip (metadata/fsd50k_crying_review.csv; "
                "crying while speaking counts, emotional speech without crying does not). The raw AudioSet "
                "outputs do not rank it (fp32 MN04 on the VTV clip: AP 0.42 for 'Crying, sobbing'), so it needs a "
                "trained head. enabled=False keeps the frozen 8-hazard Strix 2 pipeline (orders, false-alarm budget "
                "split) unchanged: the add-on variant selects it explicitly and gets its own budget share "
                "(user decision 2026-11-30)"),
    # ------------------------------------------------------------------ tier 2
    Hazard("siren", "Siren", 2,
           ((396, "Siren"), (397, "Civil defense siren"), (322, "Emergency vehicle"), (323, "Police car (siren)"),
            (324, "Ambulance (siren)"), (325, "Fire engine, fire truck (siren)")),
           fsd50k=("Siren",), fsd50k_review=("siren",), esc50=("siren",),
           note="AOB 'alarm_siren' mixes sirens with car horns, so it is not used"),
    Hazard("shout_yell", "Shout / yell", 2, ((8, "Shout"), (11, "Yell")),
           audioset_optional=((13, "Children shouting"),),
           fsd50k=("Shout", "Yell"), fsd50k_exclude=("Singing",), enabled=False,
           note="disabled on 2026-11-27: 12 of 20 reviewed clips were ordinary speech, yodeling or a sneeze (the "
                "AudioSet head correctly hears Speech), and real shouting was 'not a hazard'; calls for help are "
                "covered by scream (research/listening_reviews/fire_shout_review.csv)"),
    Hazard("fire", "Fire", 2, ((298, "Fire"), (299, "Crackle")),
           fsd50k=("Fire",), esc50=("crackling_fire",),
           recall_scored=False, enabled=False,
           note="fireplaces and frying are ordinary; easily confused with rain. Recall not scored (2026-11-27): 17 of "
                "20 reviewed fire clips were ambiguous by ear and the AudioSet head heard vehicle / rumble in them; "
                "the one clearly real room fire scored Fire 0.73. Disabled 2026-11-29 (user decision): it detected "
                "0-4% of loud fire events in FP32 and int8 and only added to the false-alarm count"),
    Hazard("fireworks", "Fireworks", 2, ((432, "Fireworks"), (433, "Firecracker")),
           fsd50k=("Fireworks",), fsd50k_exclude=("Gunshot_and_gunfire",), esc50=("fireworks",), kind="impulsive",
           note="kept separate from explosion/gunshot: fireworks are common in Viet Nam (Tet, festivals)"),
    Hazard("dog_bark", "Dog barking", 2, ((75, "Bark"), (79, "Growling"), (77, "Howl")),
           audioset_optional=((74, "Dog"),), fsd50k=("Bark",), esc50=("dog",), aob=("dog_bark",)),
)


def validate_hazards(hazards: tuple[Hazard, ...] = HAZARDS) -> None:
    classes = audioset_classes()
    seen: dict[int, str] = {}
    keys = [h.key for h in hazards]
    if len(set(keys)) != len(keys):
        raise ValueError("hazard keys must be unique")
    absorbed = [k for h in hazards for k in h.absorbs]
    if len(set(absorbed)) != len(absorbed) or set(absorbed) & set(keys):
        raise ValueError("an absorbed hazard key must be absorbed once and must not be a current key")
    for h in hazards:
        if h.tier not in (1, 2) or not h.audioset:
            raise ValueError(f"{h.key}: tier must be 1 or 2 and audioset must not be empty")
        for idx, name in h.audioset + h.audioset_optional:
            if classes[idx].name != name:
                raise ValueError(f"{h.key}: AudioSet index {idx} is '{classes[idx].name}', not '{name}'")
            if idx in seen:
                raise ValueError(f"AudioSet '{name}' is used by both '{seen[idx]}' and '{h.key}'")
            seen[idx] = h.key
        if not h.ebrs:
            raise ValueError(f"{h.key}: ebrs must not be empty")
        if not any(e >= h.alert_min_ebr for e in h.ebrs):
            raise ValueError(f"{h.key}: no mixing level reaches alert_min_ebr")
        if h.kind not in ("impulsive", "continuous"):
            raise ValueError(f"{h.key}: kind must be 'impulsive' or 'continuous'")
        if not set(h.context_gated) <= set(h.indices + h.optional_indices):
            raise ValueError(f"{h.key}: context_gated classes must be among its audioset classes")


def enabled_hazards(hazards: tuple[Hazard, ...] = HAZARDS) -> tuple[Hazard, ...]:
    return tuple(h for h in hazards if h.enabled)


def by_key(hazards: tuple[Hazard, ...] = HAZARDS) -> dict[str, Hazard]:
    return {h.key: h for h in hazards}


def canonical_key(key: str, hazards: tuple[Hazard, ...] = HAZARDS) -> str:
    """Hazard key an event label belongs to now ('gunshot' -> 'explosion'); unknown / empty keys unchanged."""
    for h in hazards:
        if key in h.absorbs:
            return h.key
    return key


validate_hazards()
