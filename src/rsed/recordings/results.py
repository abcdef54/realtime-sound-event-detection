"""Portable results v1. Imported documents never participate in native model discovery."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

from ..sdk import Detection, DetectorInfo, Prediction
from .store import SR, RecordingStore, write_json


def result_document(info: DetectorInfo, prediction: Prediction, slug: str, duration: float,
                    *, runtime: str, hardware: str) -> dict:
    """Encode a prediction. Keep score semantics, profile IDs and alert times separate."""
    doc = {
        "result_version": 1, "time_unit": "seconds",
        "detector": {"id": info.id, "version": info.version, "fingerprint": info.fingerprint},
        "recording": {"id": slug, "duration_s": duration},
        "classes": list(info.labels), "profiles": list(info.profiles), "score_kind": info.score_kind,
        "runtime": runtime, "hardware": hardware,
        "events": [dict(asdict(e), evidence=list(e.evidence)) for e in prediction.events],
    }
    if info.windowing:
        doc["windowing"] = {"sample_rate": info.audio.sample_rate, "channels": info.audio.channels,
                            "window_frames": info.windowing.window_frames, "hop_frames": info.windowing.hop_frames,
                            "tail": info.windowing.tail.value}
    if prediction.windows:
        doc["windows"] = [dict(asdict(w), values=list(w.values)) for w in prediction.windows]
    return doc


def episode_events(doc: dict) -> tuple[Detection, ...]:
    """A multi-label episode shares one span and one alert across its classes."""
    def seconds(t):
        # Adding a window length in seconds can overshoot the final frame by one ULP.
        return round(t * SR) / SR if isinstance(t, float) else t

    return tuple(Detection(label, *map(seconds, ep["span"]), profile=site, alert_s=seconds(ep["t_on"]))
                 for site, episodes in doc["episodes"].items() for ep in episodes for label in ep["hazards"])


def version_native(doc: dict, info: DetectorInfo, slug: str, duration: float,
                   *, runtime: str, hardware: str, events: tuple[Detection, ...] | None = None) -> dict:
    # Native documents already store compact window arrays and exact rule masks.
    board = doc.get("source") == "board"
    prediction = Prediction(episode_events(doc) if events is None else events)
    doc.update(result_document(info, prediction, slug, duration,
                               runtime=runtime, hardware=hardware))
    if board:
        doc["performance"] = {name + "_ms": value for name, value in doc["board"]["ms_median"].items()}
    return doc


def _text(value, field):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{field} must be nonempty printable text")
    return value


def _number(value, field):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    return value


def _names(names, field):
    if not isinstance(names, list) or (field == "classes" and not names):
        raise ValueError(f"expected a list of {field}")
    for name in names:
        _text(name, field)
    if len(names) != len(set(names)):
        raise ValueError(f"duplicate {field}")
    return names


def _object(value, name):
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value


def validate_result(doc: dict, slug: str, duration: float) -> None:
    """Validate the portable fields before storage or display. Keep additive fields intact."""
    from ..sdk import TailPolicy, Windowing

    _object(doc, "result")
    version = doc.get("result_version")
    if type(version) is not int or version != 1:
        raise ValueError(f"unsupported result_version {version!r}, expected 1")
    if doc.get("time_unit") != "seconds":
        raise ValueError("time_unit must be seconds from recording start")
    recording = _object(doc.get("recording"), "recording")
    if recording.get("id") != slug:
        raise ValueError(f"recording.id must match {slug!r}")
    if abs(_number(recording.get("duration_s"), "recording.duration_s") - duration) > 0.0001:
        raise ValueError(f"recording.duration_s must match {duration:g} seconds")
    for field in ("id", "version", "fingerprint"):
        _text(_object(doc.get("detector"), "detector").get(field), "detector." + field)
    for field in ("runtime", "hardware", "score_kind"):
        _text(doc.get(field), field)
    classes = _names(doc.get("classes"), "classes")
    profiles = _names(doc.get("profiles", []), "profiles")
    limit = duration
    if "windowing" in doc:
        w = _object(doc["windowing"], "windowing")
        for key in ("sample_rate", "channels"):
            if type(w.get(key)) is not int or w[key] < 1:
                raise ValueError(f"windowing.{key} must be a positive integer")
        plan = Windowing(w.get("window_frames"), w.get("hop_frames"), TailPolicy(w.get("tail")))
        rate = w["sample_rate"]
        limit = plan.processed_frames(max(1, round(duration * rate))) / rate

    def score(value, field):
        _number(value, field)
        if doc["score_kind"] == "probability" and not 0 <= value <= 1:
            raise ValueError(f"{field} probability must be in [0, 1]")

    for field in ("events", "windows"):
        items = doc.get(field, [] if field == "windows" else None)
        if not isinstance(items, list):
            raise ValueError(f"{field} must be a list")
        for i, item in enumerate(items):
            path = f"{field}[{i}]"
            _object(item, path)
            if item.get("profile") not in (profiles or [None]):
                raise ValueError(f"{path} unknown profile {item.get('profile')!r}")
            start = _number(item.get("start_s"), path + ".start_s")
            end = _number(item.get("end_s"), path + ".end_s")
            if not 0 <= start < end <= limit:
                raise ValueError(f"{path} requires 0 <= start_s < end_s <= {limit:g} seconds")
            if field == "windows":
                values = item.get("values")
                if not isinstance(values, (list, tuple)) or len(values) != len(classes):
                    raise ValueError(f"{path}.values needs one score per class")
                for value in values:
                    score(value, path)
                continue
            if item.get("label") not in classes:
                raise ValueError(f"{path} unknown class {item.get('label')!r}")
            if item.get("alert_s") is not None and not 0 <= _number(item["alert_s"], path + ".alert_s") <= limit:
                raise ValueError(f"{path}.alert_s outside processed audio")
            if item.get("score") is not None:
                score(item["score"], path + ".score")
            if not isinstance(item.get("evidence", []), (list, tuple)):
                raise ValueError(f"{path}.evidence must be a list")
            for reason in item.get("evidence", []):
                _text(reason, path + ".evidence")
    for name, value in _object(doc.get("performance", {}), "performance").items():
        _number(value, "performance." + name)
    json.dumps(doc, allow_nan=False)


def read_result(path: Path, slug: str, duration: float, *, legacy: bool = False) -> dict:
    doc = _object(json.loads(path.read_text(encoding="utf-8-sig")), "result")
    if legacy and "result_version" not in doc and "episodes" in doc:
        # Metadata missing from a historical file cannot be reconstructed from today's bundle.
        identity = {"id": doc.get("model", path.stem), "version": "", "fingerprint": ""}
        doc = dict(doc, profiles=list(doc["episodes"]), detector=identity,
                   events=[asdict(e) for e in episode_events(doc)], score_kind="probability",
                   recording={"id": slug, "duration_s": duration}, result_version=0)
    else:
        validate_result(doc, slug, duration)
    return doc


def import_result(store: RecordingStore, slug: str, path: Path) -> Path:
    doc = read_result(path, slug, store.meta(slug)["duration"])
    digest = hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()
    folder = store.portable(slug)
    if folder.is_symlink():
        raise ValueError("predictions directory cannot be a symbolic link")
    target = folder / (digest + ".json")
    if not target.exists():
        write_json(target, doc, indent=None)
    return target


def saved_results(store: RecordingStore, slug: str):
    yield from sorted(store.predictions(slug).glob("model_*.json"))
    yield from sorted(p for p in store.portable(slug).glob("*.json") if not p.name.startswith("model_"))


def export_result(doc: dict, path: Path) -> None:
    """Lossless event rows, including simultaneous detections. Never overwrite a prior export."""
    def cell(value):
        return "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value

    with path.open("x", encoding="utf-8-sig", newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(("recording", "detector", "version", "fingerprint", "profile", "label",
                         "start_s", "end_s", "alert_s", "score", "score_kind", "evidence"))
        identity = doc["detector"]
        for event in doc["events"]:
            row = (doc["recording"]["id"], identity["id"], identity["version"], identity["fingerprint"],
                   event.get("profile"), event["label"], event["start_s"], event["end_s"], event.get("alert_s"),
                   event.get("score"), doc["score_kind"], " | ".join(event.get("evidence", ())))
            writer.writerow(map(cell, row))


def overlap_counts(doc: dict, labels: dict, *, by_class=False) -> dict:
    """One-to-one, same-class interval matches. Independent of Strix's window and verdict metrics."""
    truth = [event for event in labels["events"] if event["hazard"] != "other"]
    classes = set(doc.get("classes", doc.get("hazards", [])))
    if not truth or any(event["hazard"] not in classes for event in truth):
        return {}
    counts = {}
    for profile in doc.get("profiles") or [None]:
        predictions = [e for e in doc["events"] if e.get("profile") == profile]
        # Process predictions by earliest end. Match the overlapping label that expires first.
        remaining = sorted(truth, key=lambda e: e["end"])
        for event in sorted(predictions, key=lambda e: e["end_s"]):
            for i, label in enumerate(remaining):
                if (event["label"] == label["hazard"] and event["start_s"] < label["end"]
                        and label["start"] < event["end_s"]):
                    remaining.pop(i)
                    break
        if by_class:
            from collections import Counter
            actual = Counter(e["hazard"] for e in truth)
            missed = Counter(e["hazard"] for e in remaining)
            alerts = Counter(e["label"] for e in predictions)
            counts[profile] = {key: (actual[key] - missed[key], actual[key], alerts[key]) for key in classes}
        else:
            counts[profile] = len(truth) - len(remaining), len(truth), len(predictions)
    return counts
