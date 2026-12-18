"""Immutable measurements, with separate progress and guarded corrections."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import uuid4

from .. import __version__
from ..recordings import write_json
from ..recordings.results import read_result
from ..reallife.evaluate import review_key
from .engine import digest


def save(store, report):
    now = datetime.now(timezone.utc)
    folder = store.root / ".comparisons" / (now.strftime("%Y%m%d-%H%M%S-") + uuid4().hex[:8])
    folder.mkdir(parents=True)
    report.update(created=now.isoformat(timespec="seconds"), version=__version__, store=store.name)
    write_json(folder / "snapshot.json", report, indent=None)
    write_json(folder / "index.json", dict(created=report["created"], **report["settings"]))
    return folder


def history(store):
    for path in sorted((store.root / ".comparisons").glob("*/index.json"), reverse=True):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            yield path.parent, f"{doc['created'][:16].replace('T', ' ')} UTC   {doc['left']} → {doc['right']}"
        except (OSError, KeyError, TypeError, ValueError):
            continue


def load(folder):
    report = json.loads((folder / "snapshot.json").read_text(encoding="utf-8"))
    if not isinstance(report.get("rows"), list) or not isinstance(report.get("settings"), dict):
        raise ValueError("Invalid comparison")
    path = folder / "progress.json"
    return report, json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def review(store, folder, report, progress, index, decision, *, label=None):
    row = report["rows"][index]
    slug = row["slug"]
    clip = report["clips"][slug]
    settings = report["settings"]
    state = dict(progress)
    if decision in ("ok", "bad", "other_class", "edit"):
        recording = store.path(slug)
        if decision != "edit":
            source = recording / clip["paths"][1]
            if (source.parent != recording or source.is_symlink() or not source.is_file() or
                    digest(read_result(source, slug, clip["duration"], legacy=True)) != clip["hashes"][1]):
                raise ValueError("Candidate changed. Compare again before reviewing.")
        labels = store.labels_of(slug)
        key = "hash:" + slug
        if not labels or digest(labels) != state.get(key, clip["labels_hash"]):
            raise ValueError("Annotations changed. Compare again before editing.")
        # Keep a complete, recoverable copy before changing annotations.
        path = store.labels / (slug + ".json")
        backup = folder / "original" / path.name
        if not backup.exists():
            write_json(backup, labels)
        if decision == "edit":
            if label not in report["identities"][0]["labels"]:
                raise ValueError("Choose a sound from the detector labels.")
            target = clip["original"][row["event"]]
            labels["events"][target]["hazard"] = label
        else:
            if row["kind"] != "Needs judgment":
                raise ValueError("Choose an unreviewed alert.")
            alert = clip["b"][row["right"]]
            episode = dict(t_on=alert["time"], span=[alert["start"], alert["end"]], hazards=alert["labels"])
            votes = labels.setdefault("run_verdicts", {}).setdefault(settings["right"], {})
            votes[review_key(settings["profile"], episode)] = decision
        write_json(path, labels)
        state[key] = digest(labels)
    if decision != "done" or str(index) not in state:
        state[str(index)] = dict(decision=decision, label=label)
    write_json(folder / "progress.json", state)
    return state


def export(folder, report, progress):
    """Export both tables and a standalone JSON copy. Preserve previous exports."""
    target = folder / ("export-" + uuid4().hex[:8])
    target.mkdir()
    write_json(target / "comparison.json", dict(report, progress=progress))

    def cell(x):
        return "'" + x if isinstance(x, str) and x.lstrip().startswith(("=", "-", "+", "@")) else x

    def table(name, header, data):
        with (target / name).open("x", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows([cell(v) for v in row] for row in data)

    def metrics():
        for sound, pair in [("", report["metrics"]), *report["classes"].items()]:
            for name in pair.get("a", {}):
                yield sound, name, pair["a"][name], pair["b"].get(name), pair["delta"].get(name)
        for name, item in report["performance"].items():
            yield "", name, item["a"], item["b"], item["delta"]

    table("metrics.csv", ("class", "metric", "a", "b", "change"), metrics())
    fields = ("slug", "kind", "label", "time", "a", "b")
    table("events.csv", (*fields, "review", "corrected_label"),
          ((*[r.get(k) for k in fields], progress.get(str(i), {}).get("decision"),
            progress.get(str(i), {}).get("label")) for i, r in enumerate(report["rows"])))
    return target
