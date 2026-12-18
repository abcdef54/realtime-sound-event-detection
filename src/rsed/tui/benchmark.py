"""Read benchmark archives and compute scores from existing local runs."""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path

from ..recordings.metrics import Metrics, Score, SoundScore, breakdown, local_results, package_scores, scores
from .services import REPORTS, read_json


@dataclass(frozen=True)
class ImportedScore(Score):
    key: str
    rule: str
    performance: dict = field(default_factory=dict, kw_only=True, compare=False)


def imported(store, metric):
    from ..recordings.benchmarks import shared, unpack
    for name, doc in shared(store):
        for row in unpack(doc).get(metric, {}).values():
            fields = dict(vars(row), source="Imported " + doc["device"])
            yield ImportedScore(**fields, key=name.rsplit(" · ", 1)[-1], rule=doc["rule"], performance=doc["performance"])


def attach_breakdowns(indexed: dict, path: Path, metric: str) -> None:
    """Only attach archived class scores to the matching evaluation."""
    if not path.is_file():
        return
    groups = defaultdict(dict)
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            key = row["model"], row["profile"], row["source"]
            groups[key][row["sound"]] = {k: int(row[k]) for k in ("events", metric, "ok", "bad", "other_class")}
    for key, classes in groups.items():
        score = indexed.get(key)
        if (score and sum(r["events"] for r in classes.values()) == score.events
                and sum(r[metric] for r in classes.values()) == score.hits):
            indexed[key] = replace(score, breakdown=breakdown(classes, metric, classes))


def published(metric: str, root: Path = REPORTS) -> list[Score]:
    rows = []
    for path in sorted((root / "real_life_review").glob("*/results.json"), reverse=True):
        key = path.parent.name
        model = key.removesuffix("_board")
        board = key.endswith("_board")
        verdicts = read_json(root / "esp32s3_detector" / model / "verdicts.json")
        try:
            rows.extend(scores(model, "ESP32" if board else "PC", read_json(path),
                               verdicts.get("board" if board else "pc", {}), metric))
        except (KeyError, TypeError, AttributeError, ValueError):
            continue  # A malformed local report should not hide other reports.
    indexed = {(s.model, s.profile, s.source): s for s in rows}
    attach_breakdowns(indexed, root / "real_life_review/by_sound.csv", metric)
    return list(indexed.values())


@dataclass(frozen=True)
class PackageScore(Score):
    performance: dict = field(compare=False)
    rule: str = "overlap"


def package_results(store, package):
    from ..recordings.benchmarks import aggregate
    rows = []
    for board in (False, True):
        timings = []
        for row in package_scores(store, package, board=board, timings=timings, allow_empty=True):
            rows.append(PackageScore(**vars(row), performance=aggregate(timings)))
    if not rows:
        raise ValueError("Run this detector on recordings with matching class labels first.")
    return rows
