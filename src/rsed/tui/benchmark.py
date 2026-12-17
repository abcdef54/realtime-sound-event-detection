"""Read benchmark archives and compute scores from existing local runs."""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

from ..reallife import evaluate
from ..reallife.verdicts import compare
from ..recordings import RecordingStore
from .services import PROFILES, REPORTS, read_json


@dataclass(frozen=True)
class Metrics:
    events: int
    hits: int
    precision: float | None

    @property
    def recall(self) -> float | None:
        return self.hits / self.events if self.events else None

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        if p is None or r is None:
            return None
        return 2 * p * r / (p + r) if p + r else 0.0


@dataclass(frozen=True)
class SoundScore(Metrics):
    key: str
    correct: int
    alerts: int


@dataclass(frozen=True)
class Score(Metrics):
    model: str
    source: str
    profile: str
    recordings: int
    inferred: bool
    breakdown: tuple[SoundScore, ...]


def breakdown(classes: dict, metric: str, verdicts: dict) -> tuple[SoundScore, ...]:
    rows = []
    for key in sorted(classes.keys() | verdicts.keys()):
        events = classes.get(key, {})
        counts = verdicts.get(key, {})
        correct = counts.get("ok", 0)
        if metric.startswith("class_agnostic_"):
            correct += counts.get("other_class", 0)
        total = sum(counts.get(k, 0) for k in ("ok", "other_class", "bad"))
        rows.append(SoundScore(events.get("events", 0), events.get(metric, 0),
                               correct / total if total else None, key, correct, total))
    return tuple(rows)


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


def scores(model: str, source: str, result: dict, verdicts: dict, metric: str) -> list[Score]:
    rows = []
    aware = metric.startswith("class_aware_")
    share = "ok_share" if aware else "ok_or_other_share"
    for site, env in result.get("env", {}).items():
        counts = env["event_recall"]["all"]
        if metric not in counts:
            continue
        # Only attach inferred precision when its alert counts match the saved evaluation.
        manual = env["alert_verdicts"]["all"]
        judged = manual.get("ok", 0) + manual.get("bad", 0)
        precision = manual.get("ok", 0) / judged if aware and judged else None
        v = verdicts.get("precision", {}).get(site, {})
        inferred = (share in v and sum(manual.values()) > 0
                    and sum(v.get(k, 0) for k in ("ok", "bad", "other_class")) == sum(manual.values())
                    and all(v.get("user_" + k, 0) == manual.get(k, 0) for k in ("ok", "bad")))
        classes = env["event_recall"].get("per_hazard", {})
        sounds = verdicts.get("sounds", {}).get(site, {})
        rows.append(Score(counts["events"], counts[metric], v[share] if inferred else precision,
                          model, source, site, result["recordings"], inferred, breakdown(classes, metric, sounds)))
    return rows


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
    # The journal rescored older Strix versions on the same 355 events as Strix 4.0.
    # Keep board results and any newer standalone PC evaluations.
    journal = read_json(root.parent / "model_timeline/web-reports/2026-12-16/data.json")
    indexed = {(s.model, s.profile, s.source): s for s in rows}
    for entry in journal.get("series", []):
        version = entry["version"]
        model = {"MN04": "MN04", "3.7": "strix_3.7_quiet"}.get(version, f"strix_{version.lower()}")
        for profile in PROFILES:
            item = entry.get(profile)
            if not item or metric not in item:
                continue
            key = (model, profile, "PC")
            current = indexed.get(key)
            if current and (current.events > item["events"] or current.events == item["events"] and current.inferred):
                continue
            # The journal lacks counts of alerts that hit a different class.
            known = metric.startswith("class_aware_") and item.get("alerts")
            indexed[key] = Score(item["events"], item[metric], item["correct"] / item["alerts"] if known else None,
                                 model, "PC", profile, journal["recordings"], bool(known),
                                 breakdown(item.get("classes", {}), metric, {}))
    attach_breakdowns(indexed, root / "real_life_review/by_sound.csv", metric)
    return list(indexed.values())


def local_results(store: RecordingStore, model: str) -> dict[str, tuple[dict, dict]]:
    """Score each platform on its labeled runs, keeping each denominator visible."""
    results = {}
    for source, key in (("Local PC", model), ("Local ESP32", model + "_board")):
        result = evaluate(store, key)
        if result["recordings"]:
            results[source] = result, next(iter(compare(store, [key], by_sound=True).values()))
    if not results:
        raise ValueError("No labeled results yet. Run a clip, then label it in rsed review real-life.")
    return results


def package_scores(store: RecordingStore, package: dict) -> list[Score]:
    """Aggregate matching recordings for a single-profile waveform detector."""
    from ..adapters.external import output_path
    from ..recordings.results import overlap_counts, read_result

    profile = next(iter(package.get("profiles", [])), None)
    totals = {key: [0, 0, 0] for key in package["labels"]}
    recordings = 0
    for slug in store.slugs():
        path = output_path(store, slug, package)
        if not path.is_file():
            continue
        labels = store.labels_of(slug)
        if not labels or not labels.get("events"):
            continue
        doc = read_result(path, slug, store.meta(slug)["duration"])
        counts = overlap_counts(doc, labels, by_class=True).get(profile)
        if not counts:
            continue
        recordings += 1
        for key, values in counts.items():
            for i, value in enumerate(values):
                totals[key][i] += value
    if not recordings:
        raise ValueError("Run this detector on recordings with matching class labels first.")
    rows = tuple(SoundScore(n, h, h / a if a else None, key, h, a) for key, (h, n, a) in totals.items())
    hits, events, alerts = map(sum, zip(*totals.values()))
    return [Score(events, hits, hits / alerts if alerts else None, package["id"],
                  "Same-class overlap", profile or "—", recordings, False, rows)]
