"""Read benchmark archives and compute scores from existing local runs."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..reallife import evaluate
from ..reallife.verdicts import compare
from ..recordings import RecordingStore
from .services import PROFILES, REPORTS, read_json


@dataclass(frozen=True)
class Score:
    model: str
    source: str
    profile: str
    recordings: int
    events: int
    hits: int
    precision: float | None
    inferred: bool
    breakdown: tuple[tuple[str, int, int], ...]

    @property
    def recall(self) -> float | None:
        return self.hits / self.events if self.events else None

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        if p is None or r is None:
            return None
        return 2 * p * r / (p + r) if p + r else 0.0


def breakdown(classes: dict, metric: str) -> tuple[tuple[str, int, int], ...]:
    return tuple((key, row[metric], row["events"]) for key, row in sorted(classes.items()) if metric in row)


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
        rows.append(Score(model, source, site, result["recordings"], counts["events"], counts[metric],
                          v[share] if inferred else precision, inferred,
                          breakdown(env["event_recall"].get("per_hazard", {}), metric)))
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
            indexed[key] = Score(model, "PC", profile, journal["recordings"], item["events"], item[metric],
                                 item["correct"] / item["alerts"] if known else None, bool(known),
                                 breakdown(item.get("classes", {}), metric))
    return list(indexed.values())


def local_results(store: RecordingStore, model: str) -> dict[str, tuple[dict, dict]]:
    """Score each platform on its labeled runs, keeping each denominator visible."""
    results = {}
    for source, key in (("Local PC", model), ("Local ESP32", model + "_board")):
        result = evaluate(store, key)
        if result["recordings"]:
            results[source] = result, next(iter(compare(store, [key]).values()))
    if not results:
        raise ValueError("No labeled results yet. Run a clip, then label it in rsed review real-life.")
    return results
