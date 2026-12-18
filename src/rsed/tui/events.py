"""Presentation-only grouping and evidence from the saved detector run."""
from __future__ import annotations

from dataclasses import dataclass

from .comparison import Alert, Sounds


@dataclass(frozen=True)
class Hit:
    row: int
    source: str
    profile: str
    event_index: int | None = None


@dataclass(frozen=True)
class Event:
    time: float
    sounds: Sounds
    hits: tuple[Hit, ...]


def group_events(alerts: list[Alert], view: str, differences: bool = False) -> list[Event]:
    """One point per exact onset and sound set. Keep the original comparison row references."""
    groups = {}
    for index, alert in enumerate(alerts):
        if view == "both" and differences and alert.verdict == "Match":
            continue
        for source in ("pc", "board") if view == "both" else (view,):
            sounds = getattr(alert, source)
            if sounds:
                groups.setdefault((alert.time, sounds), []).append(Hit(index, source, alert.profile, getattr(alert, source + "_index")))
    return [Event(time, sounds, tuple(hits)) for (time, sounds), hits in groups.items()]


@dataclass(frozen=True)
class Evidence:
    sound: str
    window: tuple[float, float]
    history: list[tuple[float, float]]
    rule: tuple[int, int]
    thresholds: tuple[float, float]
    primary: bool | None
    fallback: bool | None
    early: bool | None
    moved: list[dict]
    early_rule: dict
    fallback_windows: int | None


def evidence(doc: dict, profile: str, time: float, sound: str) -> Evidence | None:
    """Read the first firing window for this class, which may follow the episode onset."""
    try:
        episode = next(e for e in doc["episodes"][profile] if e["t_on"] == time)
        column = doc["hazards"].index(sound)
        fired = doc["decisions"][profile]["fired"]
        index = next(i for i in range(episode["i0"], episode["i1"] + 1) if fired[i][column])
        starts, length = doc["window_starts"], doc["window_seconds"]
        scores = doc["scores_by_set"][profile]
        k, n = doc["rules"][sound]
        history = [(starts[i] + length, scores[i][column]) for i in range(max(0, index - max(n, 4) + 1), index + 1)]
        trace = doc.get("rule_trace", {}).get(profile, {})

        def triggered(kind):
            indices = trace.get(kind, {}).get(sound)
            return None if indices is None else index in indices

        moved = [rule for rule in trace.get("moved", []) if rule["to"] == sound and index in rule["windows"]]
        early = trace.get("early_rules", {}).get(sound, {}).copy()
        if triggered("early") and "values" in early:
            early["value"] = early["values"][trace["early"][sound].index(index)]
        return Evidence(sound, (starts[index], starts[index] + length), history, (k, n),
                        tuple(doc["thresholds"][profile][sound]), triggered("primary"), triggered("fallback"),
                        triggered("early"), moved, early,
                        doc.get("fallback_windows"))
    except (KeyError, IndexError, ValueError, TypeError, StopIteration):
        return None  # Older or partial runs may contain episodes only.
