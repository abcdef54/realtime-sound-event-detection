"""Rebuild by_sound.csv on the original 98 recordings from the repository root.

Requires the local detector runs and caches used by the 16 December report.
Use the original label set for each row and check every recall total before export.
"""
import csv
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from rsed.reallife.evaluate import detection_delays, labelled_events, match_verdicts, recall
from rsed.reallife.verdicts import sound_verdicts
from rsed.recordings import RecordingStore
from rsed.tui.benchmark import published

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "model_timeline/web-reports/2026-12-16"))
from generate import MODES, baseline, historical_runs  # noqa: E402

LABEL_REV = "6d7d816a4712371ef191b941db6cd723d73b0206"


def generate():
    store = RecordingStore.named()
    slugs = json.loads((HERE / "strix_4.0/results.json").read_text())["recording_slugs"]
    reports = {mode: {(s.model, s.source, s.profile): s for s in published(mode)} for mode in MODES}
    targets = reports["class_aware_any"]
    delays = defaultdict(lambda: defaultdict(list))
    counts = defaultdict(lambda: defaultdict(Counter))
    base, history = baseline(), historical_runs()
    for slug in slugs:
        labels = {355: store.labels_of(slug),
                  353: json.loads(subprocess.check_output(["git", "show", f"{LABEL_REV}:{store.labels}/{slug}.json"]))}
        starts = json.loads(store.model_file(slug, "strix_4.0").read_text())["window_starts"]
        runs = {("MN04", "PC"): base(slug, starts)}
        runs.update({(f"strix_{v.lower()}", "PC"): doc for v, doc in history(store, slug, starts).items()})
        for target, report in targets.items():
            model, source, site = target
            if (model, source) not in runs:
                key = model + ("_board" if source == "ESP32" else "")
                runs[model, source] = json.loads(store.model_file(slug, key).read_text())
            doc, lab = runs[model, source], labels[report.events]
            events = labelled_events(lab, doc)
            for event in events:
                key = event["hazard"]
                delays[target][key].append(detection_delays(doc, site, key, event["start"], event["end"]))
            eps = doc["episodes"][site]
            manual = match_verdicts(site, eps, lab["verdicts"], doc.get("label_map", {}))
            for episode, verdict in zip(eps, manual):
                for key, outcome in sound_verdicts(episode, verdict, events):
                    counts[target][key][outcome] += 1

    rows = []
    for target in sorted(targets):
        names = sorted(delays[target].keys() | counts[target].keys())
        totals = {k: recall(delays[target][k]) for k in names}
        assert sum(t["events"] for t in totals.values()) == targets[target].events, target
        for mode, table in reports.items():
            assert sum(t[mode] for t in totals.values()) == table[target].hits, (target, mode)
        for key in names:
            row, verdicts = totals[key], counts[target][key]
            rows.append([*target, key, row["events"], *(row[m] for m in MODES),
                         verdicts["ok"], verdicts["other_class"], verdicts["bad"]])
    with (HERE / "by_sound.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["model", "source", "profile", "sound", "events", *MODES, "ok", "other_class", "bad"])
        writer.writerows(rows)


if __name__ == "__main__":
    generate()
