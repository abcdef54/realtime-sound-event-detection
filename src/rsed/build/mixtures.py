"""Mixture lists of the crying-like parts (rows only; rendering happens at feature extraction, build.extract).

  train           adult crying events (reviewed FSD50K dev clips) over CochlScene Train, REPEATS per event
  sins_test       adult crying test events over the SINS test backgrounds of the SINS hazard mixtures (8 kHz)
  cochl_test      adult crying test events over the CochlScene Test hospital-like clips (full band)
  laughter_train  laughter (hard negatives) over CochlScene Train, NEG_REPEATS per event at a random crying level
  baby_train      baby crying events (reviewed FSD50K clips) over CochlScene Train, REPEATS per event
Every random choice is hashed from the row's identity (rsed.hazards.mixtures), so a part is the same whenever it is rebuilt.
"""
from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from ..datasets import cochlscene
from ..hazards.events import HazardEvent, select_events
from ..hazards.mixtures import MixRow, _offset, _rng, build_mixtures, cochl_backgrounds, row_dict, sins_backgrounds
from ..hazards import by_key
from . import data

SINS_ROOT = "data/sins"
FSD50K = Path("data/fsd50k")
REPEATS = 20  # mixtures per training event (the generation 2 hazards had 10x more clips and used 3)
NEG, NEG_LABELS, NEG_REPEATS = "laughter", ("Laughter", "Giggle", "Chuckle_and_chortle"), 2


def laughter_events() -> list[HazardEvent]:
    """FSD50K clips whose laughter label every rater rated present and predominant, without crying, music or a
    clip of the crying review. dev -> tune, eval -> test."""
    vocab = {r[1]: r[2] for r in csv.reader(open(FSD50K / "FSD50K.ground_truth/vocabulary.csv")) if r}
    pp = json.load(open(FSD50K / "FSD50K.metadata/pp_pnp_ratings_FSD50K.json"))
    reviewed = _all_reviewed()
    out = []
    for split, ours in (("dev", "tune"), ("eval", "test")):
        for r in csv.DictReader(open(FSD50K / f"FSD50K.ground_truth/{split}.csv")):
            labels = set(r["labels"].split(","))
            if labels & {"Crying_and_sobbing", "Music", "Musical_instrument"} or r["fname"] in reviewed:
                continue
            votes = pp.get(r["fname"], {})
            hit = [lab for lab in NEG_LABELS
                   if lab in labels and votes.get(vocab[lab]) and all(v == 1.0 for v in votes[vocab[lab]])]
            if hit:
                out.append(HazardEvent(NEG, "fsd50k", ours, f"{split}/{r['fname']}", f"FSD50K.{split}_audio/{r['fname']}.wav",
                                       freesound_id=r["fname"], origin="+".join(hit)))
    return out


def _all_reviewed() -> set[str]:
    """Every clip of the crying review, whatever its label."""
    with open(data.CRYING_REVIEW) as f:
        return {r["fname"] for r in csv.DictReader(f)}


def negative_rows(events, backgrounds, split: str, source: str) -> list[MixRow]:
    """build_mixtures for the laughter events (not a hazard): the crying levels, NEG_REPEATS per tune event at a
    random level, every level for test; random choices hashed from the row as there."""
    levels = by_key()["adult_cry"].ebrs
    rows = []
    for e in (e for e in events if e.split == split):
        reps = [(k, float(lv)) for k, lv in enumerate(levels)] if split == "test" else [
            (k, float(_rng(source, split, NEG, e.source, e.clip_id, k, "ebr").choice(levels))) for k in range(NEG_REPEATS)]
        for k, ebr in reps:
            rng = _rng(source, split, NEG, e.source, e.clip_id, k)
            bg = backgrounds[int(rng.integers(len(backgrounds)))]
            rows.append(MixRow(f"{source}/{split}/{NEG}/{e.source}/{e.clip_id}/{k}", split, source, "", bg.key, bg.path,
                               _offset(bg, rng), bg.scene, NEG, e.source, e.clip_id, e.ref, e.start, e.end,
                               float(rng.random()), ebr))
    return rows


def part_rows(part: str, cochl_root: str = cochlscene.ROOT) -> list[MixRow]:
    if part == "train":
        events = select_events(hazards=(by_key()["adult_cry"],))[0]
        return [r for r in build_mixtures(events, cochl_backgrounds(cochl_root, "tune", "all"), "tune", "cochl",
                                          repeats_tune=REPEATS) if r.hazard]
    if part == "sins_test":
        events = select_events(hazards=(by_key()["adult_cry"],))[0]
        bgs = sins_backgrounds(SINS_ROOT, "test", 6)
        with np.load(data.window_table(data.SINS_PARTS["home_mix"])) as z:
            used = {r["bg_key"] for r in json.loads(str(z["rows_json"]))}
        if not used <= {b.key for b in bgs}:
            raise ValueError("the SINS test backgrounds differ from those of the SINS hazard mixtures")
        return [r for r in build_mixtures(events, bgs, "test", "sins", repeats_tune=REPEATS) if r.hazard]
    if part == "cochl_test":
        events = select_events(hazards=(by_key()["adult_cry"],))[0]
        return [r for r in build_mixtures(events, cochl_backgrounds(cochl_root, "test", "hospital_approx"), "test",
                                          "cochl") if r.hazard]
    if part == "laughter_train":
        return negative_rows(laughter_events(), cochl_backgrounds(cochl_root, "tune", "all"), "tune", "cochl")
    if part == "baby_train":
        hz = replace(by_key()["baby_cry"], fsd50k_review=("baby_cry",))
        tune = [e for e in select_events(hazards=(hz,))[0] if e.split == "tune"]
        return [r for r in build_mixtures(tune, cochl_backgrounds(cochl_root, "tune", "all"), "tune", "cochl",
                                          repeats_tune=REPEATS) if r.hazard]
    raise ValueError(f"unknown crying part {part}")


def write(parts=data.CRYING_PARTS, cochl_root: str = cochlscene.ROOT, out_dir: Path = data.CRYING) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for part in parts:
        rows = part_rows(part, cochl_root)
        (out_dir / f"{part}_rows.json").write_text(json.dumps([row_dict(r) for r in rows]) + "\n")
        print(f"{part}: {len(rows)} mixtures over {len({r.event_clip for r in rows})} clips", flush=True)
