"""Isolated examples of each labelled hazard, gathered from FSD50K, ESC-50 and Dataset-AOB.

Split policy: FSD50K dev -> `tune` (choosing class groups / thresholds); FSD50K eval, ESC-50 and AOB eval ->
`test`. A Freesound clip can occur in several of these datasets, so
  * a tuning clip whose Freesound ID also occurs in a test source is dropped (no leakage), and
  * a Freesound ID occurring in several test sources is kept once (FSD50K eval > ESC-50 > AOB).

FSD50K selection: the hazard label must be rated present-and-predominant by every rater
(FSD50K.metadata/pp_pnp_ratings_FSD50K.json, all votes == 1.0); clips carrying an excluded label (per hazard
and `FSD50K_EXCLUDE_ALWAYS`) are dropped. FSD50K has no usable label for alarms, so the alarm hazard (and part
of the siren hazard) comes from the manual review in metadata/fsd50k_alarm_review.csv, with its segments; adult crying (and
the baby cries hidden under Crying_and_sobbing) from metadata/fsd50k_crying_review.csv.
TUT Rare Sound Events 2017 is not a source here: its events are only available already mixed.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass, fields
from importlib import resources
from pathlib import Path

from .hazards import FSD50K_EXCLUDE_ALWAYS, HAZARDS, Hazard, enabled_hazards

REVIEW_FILES = ("metadata/fsd50k_alarm_review.csv", "metadata/fsd50k_crying_review.csv")
TEST_PRIORITY = ("fsd50k", "esc50", "aob")


@dataclass(frozen=True)
class HazardEvent:
    hazard: str
    source: str  # fsd50k | esc50 | aob
    split: str  # tune | test
    clip_id: str  # unique within the source ("eval/123456", "1-100032-A-0.wav", "glass_FSD-test_eval/x.wav")
    ref: str  # FSD50K: zip member; ESC-50 / AOB: path relative to the dataset root
    start: float | None = None  # seconds; None = the whole clip
    end: float | None = None
    freesound_id: str = ""
    origin: str = ""  # how it was selected (label / review label / class)

    @staticmethod
    def header() -> list[str]:
        return [f.name for f in fields(HazardEvent)]


# ---------------------------------------------------------------------------- FSD50K
def _fsd50k_events(root: Path, hazards: tuple[Hazard, ...]) -> list[HazardEvent]:
    gt = root / "FSD50K.ground_truth"
    vocab = {r[1]: r[2] for r in csv.reader(open(gt / "vocabulary.csv")) if r}
    for h in hazards:
        unknown = set(h.fsd50k + h.fsd50k_exclude) - set(vocab)
        if unknown:
            raise ValueError(f"{h.key}: unknown FSD50K labels {sorted(unknown)}")
    pp = json.load(open(root / "FSD50K.metadata" / "pp_pnp_ratings_FSD50K.json"))
    events = []
    for split, our in (("dev", "tune"), ("eval", "test")):
        for r in csv.DictReader(open(gt / f"{split}.csv")):
            labels = set(r["labels"].split(","))
            ratings = pp.get(r["fname"], {})
            for h in hazards:
                if not h.fsd50k or labels & set(h.fsd50k_exclude + FSD50K_EXCLUDE_ALWAYS):
                    continue
                pp_labels = [lab for lab in h.fsd50k
                             if lab in labels and ratings.get(vocab[lab]) and all(v == 1.0 for v in ratings[vocab[lab]])]
                if pp_labels:
                    events.append(HazardEvent(h.key, "fsd50k", our, f"{split}/{r['fname']}",
                                              f"FSD50K.{split}_audio/{r['fname']}.wav", freesound_id=r["fname"],
                                              origin="+".join(pp_labels)))
    return events


def _review_events(hazards: tuple[Hazard, ...], review_file: Path | None = None) -> list[HazardEvent]:
    want = {lab: h.key for h in hazards for lab in h.fsd50k_review}
    if not want:
        return []
    texts = ([Path(review_file).read_text()] if review_file else
             [resources.files("rsed").joinpath(f).read_text("utf-8") for f in REVIEW_FILES])
    events = []
    for r in (r for text in texts for r in csv.DictReader(text.splitlines())):
        if r["label"] not in want:
            continue
        events.append(HazardEvent(want[r["label"]], "fsd50k", "tune" if r["split"] == "dev" else "test",
                                  f"{r['split']}/{r['fname']}", f"FSD50K.{r['split']}_audio/{r['fname']}.wav",
                                  float(r["start"]) if r["start"] else None, float(r["end"]) if r["end"] else None,
                                  r["fname"], f"review:{r['label']}"))
    return events


# ---------------------------------------------------------------------------- ESC-50 / AOB
def _esc50_events(root: Path, hazards: tuple[Hazard, ...]) -> list[HazardEvent]:
    want = {c: h.key for h in hazards for c in h.esc50}
    events = []
    for r in csv.DictReader(open(root / "meta" / "esc50.csv")):
        if r["category"] in want:
            events.append(HazardEvent(want[r["category"]], "esc50", "test", r["filename"], f"audio/{r['filename']}",
                                      freesound_id=r["src_file"], origin=r["category"]))
    return events


def aob_freesound_id(file_name: str) -> str:
    """Freesound ID in an AOB file name ('232176.wav', '274142_1.wav', '381957__user__title.wav'), or ''.
    Files of NIGENS, MIVIA, STILL and LITIS carry no ID."""
    m = re.match(r"^([1-9]\d{3,})(?:[_.]|$)", file_name)  # MIVIA names such as 0003.wav are not IDs
    return m.group(1) if m else ""


def _aob_events(root: Path, hazards: tuple[Hazard, ...]) -> list[HazardEvent]:
    want = {c: h.key for h in hazards for c in h.aob}
    events = []
    for r in csv.DictReader(open(root / "downloads" / "metadata_DatasetEVAL-AOB.csv")):
        if r["label"] in want:
            rel = f"extracted/EVALUATION_dataset_AOB/{r['folder']}/{r['file_name']}"
            events.append(HazardEvent(want[r["label"]], "aob", "test", f"{r['folder']}/{r['file_name']}", rel,
                                      freesound_id=aob_freesound_id(r["file_name"]), origin=r["label"]))
    return events


# ---------------------------------------------------------------------------- assembly
def deduplicate(events: list[HazardEvent]) -> tuple[list[HazardEvent], dict[str, int]]:
    """Drop tuning events whose Freesound ID occurs in a test source, and test events whose Freesound ID
    already occurs in a higher-priority test source (FSD50K eval > ESC-50 > AOB). Several clips of one
    recording inside the same source (ESC-50 takes A/B/C, AOB slices) are different segments and are kept;
    the same clip listed twice for one hazard (e.g. a manual review row and a label rule) is kept once."""
    test_ids = {e.freesound_id for e in events if e.split == "test" and e.freesound_id}
    rank = {s: i for i, s in enumerate(TEST_PRIORITY)}
    best_source: dict[str, int] = {}
    for e in events:
        if e.split == "test" and e.freesound_id:
            best_source[e.freesound_id] = min(best_source.get(e.freesound_id, 99), rank.get(e.source, 99))
    out, seen, dropped = [], set(), Counter()
    for e in events:
        if e.split == "tune" and e.freesound_id in test_ids:
            dropped["tune_id_also_in_test"] += 1
            continue
        if e.split == "test" and e.freesound_id and rank.get(e.source, 99) > best_source[e.freesound_id]:
            dropped[f"test_id_in_earlier_source:{e.source}"] += 1
            continue
        key = (e.hazard, e.source, e.clip_id)
        if key in seen:
            dropped["same_clip_twice"] += 1
            continue
        seen.add(key)
        out.append(e)
    return out, dict(dropped)


def select_events(fsd50k_root: str | Path | None = "data/fsd50k", esc50_root: str | Path | None = "data/ESC-50-master",
                  aob_root: str | Path | None = "data/aob", hazards: tuple[Hazard, ...] | None = None,
                  review_file: str | Path | None = None) -> tuple[list[HazardEvent], dict[str, int]]:
    hazards = enabled_hazards(HAZARDS) if hazards is None else hazards
    events: list[HazardEvent] = []
    if fsd50k_root is not None:
        events += _fsd50k_events(Path(fsd50k_root), hazards) + _review_events(hazards, review_file)
    if esc50_root is not None:
        events += _esc50_events(Path(esc50_root), hazards)
    if aob_root is not None:
        events += _aob_events(Path(aob_root), hazards)
    return deduplicate(events)


def write_events(events: list[HazardEvent], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HazardEvent.header())
        w.writeheader()
        for e in events:
            w.writerow({k: ("" if v is None else v) for k, v in asdict(e).items()})
    return path


def read_events(path: str | Path) -> list[HazardEvent]:
    out = []
    for r in csv.DictReader(open(path)):
        out.append(HazardEvent(r["hazard"], r["source"], r["split"], r["clip_id"], r["ref"],
                               float(r["start"]) if r["start"] else None, float(r["end"]) if r["end"] else None,
                               r["freesound_id"], r["origin"]))
    return out


def summary_table(events: list[HazardEvent], hazards: tuple[Hazard, ...] = HAZARDS) -> str:
    c = Counter((e.hazard, e.source, e.split) for e in events)
    cols = [("fsd50k", "tune"), ("fsd50k", "test"), ("esc50", "test"), ("aob", "test")]
    lines = ["| hazard | tier | FSD50K tune | FSD50K test | ESC-50 test | AOB test | test total | TUT Rare |",
             "|---|---|---|---|---|---|---|---|"]
    for h in hazards:
        if not h.enabled:
            continue
        test = sum(c[(h.key, s, "test")] for s in TEST_PRIORITY)
        lines.append(f"| {h.key} | {h.tier} | " + " | ".join(str(c[(h.key, s, sp)]) for s, sp in cols)
                     + f" | {test} | {h.tut_rare or ''} |")
    return "\n".join(lines)


# ---------------------------------------------------------------------------- exclusion list for branch B
# FSD50K labels that name or contain a hazard besides the selection labels: parents and close relatives.
FSD50K_HAZARD_RELATED = ("Explosion", "Alarm", "Glass", "Crying_and_sobbing", "Crackle", "Dog")


def hazard_fsd50k_labels(hazards: tuple[Hazard, ...] | None = None) -> list[str]:
    hazards = enabled_hazards(HAZARDS) if hazards is None else hazards
    return sorted({lab for h in hazards for lab in h.fsd50k} | set(FSD50K_HAZARD_RELATED))


def write_exclude_list(fsd50k_root: str | Path, out: str | Path, hazards: tuple[Hazard, ...] | None = None) -> dict:
    """Every FSD50K clip carrying a hazard-related label: a model that is evaluated on these hazards as
    *unknown* sounds (branch B) must not see them in training."""
    labels = set(hazard_fsd50k_labels(hazards))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["split", "fname", "hazard_labels", "all_labels"])
        for split in ("dev", "eval"):
            for r in csv.DictReader(open(Path(fsd50k_root) / "FSD50K.ground_truth" / f"{split}.csv")):
                hit = [lab for lab in r["labels"].split(",") if lab in labels]
                if hit:
                    w.writerow([split, r["fname"], ",".join(hit), r["labels"]])
                    counts[split] += 1
    return {"labels": sorted(labels), "clips": dict(counts)}
