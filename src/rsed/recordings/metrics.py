"""Score detector runs on the labeled recordings in a workspace."""
from __future__ import annotations

from dataclasses import dataclass

from ..reallife import evaluate
from ..reallife.verdicts import compare
from .store import RecordingStore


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


def package_scores(store: RecordingStore, package: dict, *, board=False, timings=None, allow_empty=False) -> list[Score]:
    """Aggregate matching recordings for a single-profile waveform detector."""
    from ..adapters.external import output_path
    from ..recordings.results import overlap_counts, read_result

    profile = next(iter(package.get("profiles", [])), None)
    totals = {key: [0, 0, 0] for key in package["labels"]}
    recordings = 0
    for slug in store.slugs():
        path = output_path(store, slug, package, "board" if board else "pc")
        if not path.is_file():
            continue
        labels = store.labels_of(slug)
        if not labels or not labels.get("events"):
            continue
        doc = read_result(path, slug, store.meta(slug)["duration"])
        counts = overlap_counts(doc, labels, by_class=True).get(profile)
        if not counts:
            continue
        if timings is not None:
            timings.append(doc.get("performance", {}))
        recordings += 1
        for key, values in counts.items():
            for i, value in enumerate(values):
                totals[key][i] += value
    if not recordings and allow_empty:
        return []
    if not recordings:
        raise ValueError("Run this detector on recordings with matching class labels first.")
    rows = tuple(SoundScore(n, h, h / a if a else None, key, h, a) for key, (h, n, a) in totals.items())
    hits, events, alerts = map(sum, zip(*totals.values()))
    return [Score(events, hits, hits / alerts if alerts else None, package["id"],
                  "ESP32" if board else "Same-class overlap", profile or "—", recordings, False, rows)]
