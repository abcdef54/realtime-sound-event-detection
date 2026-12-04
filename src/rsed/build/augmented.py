"""Mixture lists of the augmented parts (rows only; rendering happens at feature extraction, like the crying parts).

  aug_train         every hazard event of the head-training mixtures (data.TRAIN_MIX) once per augmentation kind
                    (rsed.hazards.augment.KINDS; pitch only for PITCH_HAZARDS) over a new CochlScene Train background,
                    plus one background-only row with the same augmentation for each event row whose augmentation
                    reaches the background (overlay, mic, all): what the augmentation adds to the hazards it adds to
                    the negatives too, so it cannot become a cue for "hazard"
  glass_like_train  glass, dishes, cutlery and clinking without breaking (FSD50K dev, GLASS_LIKE labels without any
                    hazard label or music), once per augmentation kind: hard negatives for glass breaking

Every random choice (background, onset, level, augmentation spec) is hashed from the row's identity, so a part is the
same whenever it is rebuilt, and a row's augmentation is stored in the row (MixRow.aug). The spec has its own random
generator, so changing what a spec draws never moves a row's background. What the specs draw from (the room impulse
responses of a bank under rsed.hazards.augment.RIR_ROOT, and the overlay clips) is frozen in POOLS_FILE when the parts
are first written: a new review file or a new impulse response does not reshuffle the rows (`--new-pools` redraws).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from ..datasets import cochlscene
from ..hazards import by_key
from ..hazards import augment as A
from ..hazards.mixtures import MixRow, _offset, _rng, cochl_backgrounds, row_dict
from . import data

FSD50K = Path("data/fsd50k")
METADATA = Path(__file__).resolve().parents[1] / "metadata"
AUG_PARTS = data.AUG_PARTS
GLASS_LIKE = ("Chink_and_clink", "Cutlery_and_silverware", "Dishes_and_pots_and_pans", "Glass")
GLASS_LIKE_TAG = "glass_like"  # MixRow.hazard of the glass-like negatives (not a hazard: rendered like glass breaking)
# FSD50K labels of the hazards: no overlay and no negative carries one
HAZARD_LABELS = frozenset({"Alarm", "Bark", "Boom", "Explosion", "Fireworks", "Gunshot_and_gunfire", "Shatter",
                           "Screaming", "Shout", "Yell", "Crying_and_sobbing", "Siren", "Fire"})
SPEECH = frozenset({"Speech", "Male_speech_and_man_speaking", "Female_speech_and_woman_speaking",
                    "Child_speech_and_kid_speaking", "Conversation", "Chatter"})
MUSIC = frozenset({"Music", "Musical_instrument"})
# kinds with one background-only row per event row: those whose augmentation reaches the background, and the remix
# control, so that every arm adds the same mixtures
BACKGROUND_KINDS = ("remix", "overlay", "mic", "all")
POOLS_FILE = METADATA / "augment_pools.json"
# Verdicts on the glass-like clips most likely to hold unlabelled breaking (rsed review training --set glass_like):
# glass_break and drop take a clip out of the negatives
GLASS_LIKE_REVIEW = METADATA / "fsd50k_glass_like_review.csv"


def kind_of(mix_id: str) -> str:
    """The augmentation kind of an augmented part's row ("remix": none)."""
    return mix_id.split("/")[3]


def _dev_clips() -> list[tuple[str, set[str]]]:
    with open(FSD50K / "FSD50K.ground_truth/dev.csv") as f:
        return [(r["fname"], set(r["labels"].split(","))) for r in csv.DictReader(f)]


def _taken() -> set[str]:
    """FSD50K dev clips that are hazard events or in a hazard review, whatever their verdict."""
    out = {r.event_clip.split("/", 1)[1] for r in data.manifest(data.TRAIN_MIX).rows
           if r.hazard and r.event_source == "fsd50k" and r.event_clip.startswith("dev/")}
    for f in METADATA.glob("fsd50k_*_review.csv"):
        if f == GLASS_LIKE_REVIEW:  # verdicts on the negatives themselves (glass_like_clips)
            continue
        with open(f) as fh:
            out |= {r["fname"] for r in csv.DictReader(fh)}
    return out


def _ref(fname: str) -> str:
    return f"FSD50K.dev_audio/{fname}.wav"


def overlay_pool() -> tuple[str, ...]:
    """Speech clips and as many music clips (a hashed draw), FSD50K dev, without a hazard label or a taken clip."""
    taken = _taken()
    speech, music = [], []
    for fname, labels in _dev_clips():
        if labels & HAZARD_LABELS or fname in taken:
            continue
        if labels & SPEECH:
            speech.append(fname)
        elif labels & MUSIC:
            music.append(fname)
    music = sorted(music, key=lambda f: _rng("overlay", f).random())[:len(speech)]
    return tuple(f"fsd50k:{_ref(f)}" for f in sorted(speech) + sorted(music))


def glass_like_clips(apply_review: bool = True) -> list[tuple[str, tuple[str, ...]]]:
    """(fname, its GLASS_LIKE labels) of the glass-like negatives; `apply_review`: without the clips heard as breaking
    or unusable (GLASS_LIKE_REVIEW)."""
    taken = _taken()
    if apply_review and GLASS_LIKE_REVIEW.exists():
        with open(GLASS_LIKE_REVIEW) as f:
            taken |= {r["fname"] for r in csv.DictReader(f) if r["label"] in ("glass_break", "drop")}
    return [(f, tuple(sorted(labels & set(GLASS_LIKE)))) for f, labels in _dev_clips()
            if labels & set(GLASS_LIKE) and not labels & (HAZARD_LABELS | MUSIC) and f not in taken]


def rir_pool(banks: tuple[str, ...], root: Path | None = None) -> tuple[str, ...]:
    """Every impulse response of the banks, as "<bank>/<path without .wav>"."""
    root, out = root or A.RIR_ROOT, []
    for bank in banks:
        files = sorted((root / bank).rglob("*.wav"))
        if not files:
            raise FileNotFoundError(f"no room impulse responses under {root / bank}")
        out += [str(p.relative_to(root).with_suffix("")) for p in files]
    return tuple(out)


def _row(mix_id: str, bgs, rng, hazard: str, ev: dict | None, ebr: float | None, spec: str) -> MixRow:
    bg = bgs[int(rng.integers(len(bgs)))]
    ev = ev or {}
    return MixRow(mix_id, "tune", "cochl", "", bg.key, bg.path, _offset(bg, rng), bg.scene, hazard,
                  ev.get("source", ""), ev.get("clip", ""), ev.get("ref", ""), ev.get("start"), ev.get("end"),
                  float(rng.random()) if hazard else 0.0, ebr, spec)


def aug_rows(pools: A.Pools, bgs) -> list[MixRow]:
    seen, events = set(), []
    for r in data.manifest(data.TRAIN_MIX).rows:
        if r.hazard and (r.hazard, r.event_ref) not in seen:
            seen.add((r.hazard, r.event_ref))
            events.append({"hazard": r.hazard, "source": r.event_source, "clip": r.event_clip, "ref": r.event_ref,
                           "start": r.event_start, "end": r.event_end})
    hz, rows = by_key(), []
    for kind in A.KINDS:
        for e in events:
            pitch_ok = e["hazard"] in A.PITCH_HAZARDS
            if kind == "pitch" and not pitch_ok:
                continue
            ident = ("cochl", "tune", "aug", kind, e["hazard"], e["source"], e["clip"])
            rng = _rng(*ident)
            ebr = float(rng.choice(hz[e["hazard"]].ebrs))
            spec = A.draw(kind, _rng(*ident, "aug"), pools, event=True, pitch_ok=pitch_ok)
            rows.append(_row("/".join(ident), bgs, rng, e["hazard"], e, ebr, spec))
            if kind in BACKGROUND_KINDS:
                spec = A.draw(kind, _rng(*ident, "background", "aug"), pools, event=False, pitch_ok=False)
                rows.append(_row("/".join(ident) + "/background", bgs, _rng(*ident, "background"), "", None, None,
                                 spec))
    return rows


def glass_like_rows(pools: A.Pools, bgs) -> list[MixRow]:
    levels, rows = by_key()["glass_break"].ebrs, []
    for kind in A.KINDS:
        for fname, labels in glass_like_clips():
            ident = ("cochl", "tune", GLASS_LIKE_TAG, kind, "fsd50k", f"dev/{fname}")
            rng = _rng(*ident)
            ebr = float(rng.choice(levels))
            spec = A.draw(kind, _rng(*ident, "aug"), pools, event=True, pitch_ok=True)
            ev = {"source": "fsd50k", "clip": f"dev/{fname}", "ref": _ref(fname)}
            rows.append(_row("/".join(ident), bgs, rng, GLASS_LIKE_TAG, ev, ebr, spec))
    return rows


def pools(rir_banks: tuple[str, ...], new: bool = False, file: Path | None = None) -> A.Pools:
    """The frozen pools (POOLS_FILE), written from the current data the first time, when the bank changes or `new`."""
    file = file or POOLS_FILE
    if file.exists() and not new:
        doc = json.loads(file.read_text())
        if doc["rir_banks"] == list(rir_banks):
            return A.Pools(tuple(doc["rirs"]), tuple(doc["overlays"]))
    p = A.Pools(rir_pool(rir_banks), overlay_pool())
    doc = {"rir_banks": list(rir_banks), "rirs": list(p.rirs), "overlays": list(p.overlays)}
    file.write_text(json.dumps(doc, indent=0)
                    + "\n")
    return p


def write(rir_banks: tuple[str, ...], parts=AUG_PARTS, cochl_root: str = cochlscene.ROOT, out_dir: Path | None = None,
          new_pools: bool = False) -> None:
    pools_ = pools(tuple(rir_banks), new_pools)
    bgs = cochl_backgrounds(cochl_root, "tune", "all")
    out_dir = out_dir or data.AUGMENTED
    out_dir.mkdir(parents=True, exist_ok=True)
    for part in parts:
        rows = {"aug_train": aug_rows, "glass_like_train": glass_like_rows}[part](pools_, bgs)
        (out_dir / f"{part}_rows.json").write_text(json.dumps([row_dict(r) for r in rows]) + "\n")
        kinds = {k: sum(kind_of(r.mix_id) == k for r in rows) for k in A.KINDS}
        print(f"{part}: {len(rows)} mixtures ({sum(bool(r.hazard) for r in rows)} with an event) by kind {kinds}",
              flush=True)


__all__ = ["AUG_PARTS", "GLASS_LIKE", "GLASS_LIKE_REVIEW", "GLASS_LIKE_TAG", "POOLS_FILE", "aug_rows",
           "glass_like_clips", "glass_like_rows", "kind_of", "overlay_pool", "pools", "rir_pool", "write"]
