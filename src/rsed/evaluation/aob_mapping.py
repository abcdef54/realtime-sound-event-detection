"""AudioSet (527) -> Dataset-AOB (10 classes) mapping for zero-shot evaluation of the AudioSet head.

Same rules as `esc50_mapping` (enforced by `validate_mapping(..., mapping=AOB_TO_AUDIOSET)`):
exact AudioSet index + display name, no AudioSet label shared by two AOB classes, rejected
candidates listed with a reason. Built from what each AOB source folder actually contains
(metadata_Dataset-AOB.csv), not just from the class names:

  alarm_siren      sirens (SESA, UrbanSound8K) + CAR HORNS (carhorn_URBAN, 125 of 334 dev clips)
                   + electronic alarms (NIGENS)       -> heterogeneous, tier "related"
  children_playing UrbanSound8K children_playing + LITIS kid games
  metro_train      LITIS metro / train / tube station, TUT metro, Freesound trains
"""
from __future__ import annotations

from .esc50_mapping import DIRECT, RELATED, ClassMapping, _m

AOB_TO_AUDIOSET: tuple[ClassMapping, ...] = (
    _m("alarm_siren", RELATED,
       [(396, "Siren"), (397, "Civil defense siren"), (322, "Emergency vehicle"), (323, "Police car (siren)"),
        (324, "Ambulance (siren)"), (325, "Fire engine, fire truck (siren)"),
        (308, "Vehicle horn, car horn, honking"), (309, "Toot"), (318, "Air horn, truck horn"),
        (388, "Alarm"), (310, "Car alarm"), (395, "Alarm clock"), (398, "Buzzer"),
        (399, "Smoke detector, smoke alarm"), (400, "Fire alarm")],
       note="AOB merges sirens, car horns (37% of dev clips) and electronic alarms into one class",
       rejected=[("Beep, bleep", "generic onomatopoeia (appliances, devices)"),
                 ("Telephone bell ringing", "phone, not an alarm")]),
    _m("children_playing", DIRECT, [(71, "Children playing"), (13, "Children shouting")],
       rejected=[("Child speech, kid speaking", "speech, also in non-play recordings")]),
    _m("dog_bark", DIRECT, [(74, "Dog"), (75, "Bark"), (76, "Yip"), (77, "Howl"), (78, "Bow-wow"),
                            (79, "Growling"), (80, "Whimper (dog)")],
       rejected=[("Canidae, dogs, wolves", "wild-animal class, includes wolves")]),
    _m("engine", DIRECT, [(343, "Engine"), (344, "Light engine (high frequency)"),
                          (348, "Medium engine (mid frequency)"), (349, "Heavy engine (low frequency)"),
                          (350, "Engine knocking"), (351, "Engine starting"), (352, "Idling"),
                          (353, "Accelerating, revving, vroom")]),
    _m("footsteps", DIRECT, [(53, "Walk, footsteps")]),
    _m("glass_breaking", DIRECT, [(443, "Shatter")],
       rejected=[("Glass", "also covers clinking glasses"), ("Breaking", "generic (wood, objects)"),
                 ("Smash, crash", "generic impact")]),
    _m("gun_shot", DIRECT, [(427, "Gunshot, gunfire"), (428, "Machine gun"), (429, "Fusillade"),
                            (430, "Artillery fire"), (431, "Cap gun")],
       rejected=[("Explosion", "parent of the gunshot family, also blasts"),
                 ("Fireworks", "typical gunshot confuser"), ("Firecracker", "typical gunshot confuser"),
                 ("Bang", "generic impulsive onomatopoeia"), ("Burst, pop", "generic impulsive onomatopoeia")]),
    _m("metro_train", DIRECT, [(329, "Train"), (328, "Rail transport"), (332, "Railroad car, train wagon"),
                               (333, "Train wheels squealing"), (334, "Subway, metro, underground"),
                               (331, "Train horn"), (330, "Train whistle")]),
    _m("rain", DIRECT, [(289, "Rain"), (290, "Raindrop"), (291, "Rain on surface")]),
    _m("screams", DIRECT, [(14, "Screaming")],
       rejected=[("Yell", "yelling words is speech-like, not screaming"), ("Shout", "speech-like"),
                 ("Children shouting", "assigned to children_playing"), ("Battle cry", "different event")]),
)

HAZARD_CLASSES = ("glass_breaking", "gun_shot", "screams", "alarm_siren")
