"""Who is held out, and which CochlScene users calibrate the hospital-like thresholds.

The hold-out is by recording user (CochlScene) or background file, and by event clip: a mixture is held out when its
background user or its event clip is. 1 in 5 users / clips, by a hash of the name (stable across runs and machines).
The hospital-like calibration users are half of the CochlScene Train users (another hash), in four scenes.
CochlScene Test is never read here: it is the project's final test set.
"""
from __future__ import annotations

import zlib

HOSPITAL_SCENES = ("Cafe", "CrowdedIndoor", "Elevator", "Restaurant")  # hospital-like CochlScene scenes
HOSPITAL_DRAW = 2  # the 24 h hospital-like draw a device is calibrated with (of 5)
DRAW_WINDOWS_PER_SCENE = 24 * 90  # 10 s clips per scene in one draw: 6 h per scene, 24 h in all
N_DRAWS = 5


def user_of(row) -> str:
    """The recording user of a mixture's background (CochlScene "..._user<id>_..."), else the background key."""
    k = row.bg_key
    return k.split("_user")[1].split("_")[0] if "_user" in k else k


def held(name: str) -> bool:
    """A user or an event clip in the hold-out."""
    return zlib.crc32(name.encode()) % 5 == 0


def held_row(row) -> bool:
    """A mixture whose background user or (for an event mixture) event clip is held out."""
    return held(user_of(row)) or (bool(row.hazard) and held(row.event_clip))


def is_calibration_user(user: str) -> bool:
    return zlib.crc32((user + "|calibration").encode()) % 2 == 0


def calibration_clip(row) -> bool:
    """A hospital-like CochlScene Train clip of a calibration user."""
    return (row is not None and row.scene in HOSPITAL_SCENES and row.bg_key.startswith("cochl/Train")
            and is_calibration_user(user_of(row)))
