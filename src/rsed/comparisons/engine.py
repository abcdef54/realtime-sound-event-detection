"""Join runs by recording ID and score each shared annotation once per side."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import hashlib
import json
from statistics import median

from ..recordings.results import read_result, saved_results
from ..reallife.evaluate import detection_delays, labelled_events, recording_votes
from ..reallife.verdicts import inferred, sound_verdicts


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@dataclass(frozen=True)
class Settings:
    left: str
    right: str
    profile: str | None = "hospital"
    aware: bool = True
    deadline: int | None = None
    published: bool = False
    recordings: tuple[str, ...] | None = None  # None: every recording that both runs share

    @property
    def metric(self):
        return ("class_aware" if self.aware else "class_agnostic") + ("_at_5s" if self.deadline else "_any")


def inventory(store):
    """Keep revisions separate even after an external package has been removed."""
    paths, skipped = defaultdict(dict), []
    for slug in store.slugs():
        for path in saved_results(store, slug):
            if path.is_symlink() or path.parent.is_symlink():
                continue
            if path.name.startswith("model_"):
                name = path.stem[6:]
            else:
                try:
                    doc = read_result(path, slug, store.meta(slug)["duration"])
                    det = doc["detector"]
                    name = f"{det['id']} {det['version']} · {det['fingerprint'][:12]}"
                except (ValueError, OSError, KeyError, TypeError, OverflowError):
                    skipped.append(str(path))
                    continue
            if not path.name.startswith("model_") and doc.get("hardware") not in ("CPU", "PC"):
                name += " · " + doc["hardware"]
            paths[name].setdefault(slug, []).append(path)
    return dict(paths), skipped


def profiles(store, files):
    for slug, paths in files.items():
        try:
            doc = read_result(paths[0], slug, store.meta(slug)["duration"], legacy=True)
            return doc.get("profiles") or [None]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return []


def _summary(counts):
    hits, total, correct, alerts = (counts[key] for key in ("hits", "events", "correct", "alerts"))
    r = hits / total if total else None
    p = correct / alerts if alerts else None
    f = None if None in (p, r) else (2 * p * r / (p + r) if p + r else 0.)
    return dict(hits=hits, events=total, correct=correct, alerts=alerts, recall=r, precision=p, f1=f)


def paired(left, right, compatible=True):
    delta = {}
    if compatible:
        for key in left.keys() & right.keys():
            if left[key] is not None and right[key] is not None:
                delta[key] = right[key] - left[key]
    return {"a": left, "b": right, "delta": delta}


def _alerts(doc, site, native):
    if native:
        return [dict(start=e["span"][0], end=e["span"][1], time=e["t_on"], labels=e["hazards"])
                for e in doc["episodes"][site]]
    return [dict(start=e["start_s"], end=e["end_s"],
                 time=e["alert_s"] if e.get("alert_s") is not None else e["start_s"], labels=[e["label"]])
            for e in doc["events"] if e.get("profile") == site]


def _portable(alerts, events, settings):
    """Earliest-ending interval first. Reserve an alert for at most one matching annotation."""
    times = [None] * len(events)
    for alert in sorted(alerts, key=lambda a: a["end"]):
        candidates = [(e["end"], i) for i, e in enumerate(events)
                      if times[i] is None and alert["start"] < e["end"] and e["start"] < alert["end"]
                      and (not settings.aware or e["hazard"] in alert["labels"])]
        alert["outcome"] = "ok" if candidates else "bad"
        if candidates:
            times[min(candidates)[1]] = alert["time"]
    return times


def _native(doc, labels, events, settings, alerts, model):
    site = settings.profile
    episodes = doc["episodes"][site]
    votes = recording_votes(labels, model, site, doc)
    for alert, episode, vote in zip(alerts, episodes, votes):
        alert["reviewed"] = vote in ("ok", "bad", "other_class")
        alert["outcome"] = vote if alert["reviewed"] else inferred(episode, events)
        alert["sounds"] = dict(sound_verdicts(episode, vote, events))
    times = []
    for e in events:
        delay = detection_delays(doc, site, e["hazard"], e["start"], e["end"])["aware" if settings.aware else "any"]
        times.append(None if delay is None else e["start"] + delay)
    return times


def _score(doc, labels, events, alerts, settings, native, counts, model):
    times = (_native(doc, labels, events, settings, alerts, model) if native
             else _portable(alerts, events, settings))
    hits = []
    for event, t in zip(events, times):
        hit = t is not None and (settings.deadline is None or t - event["start"] <= settings.deadline)
        hits.append(hit)
        for key in (None, event["hazard"]):
            counts[key].update(events=1, hits=int(hit))
    for alert in alerts:
        outcomes = alert.get("sounds", {k: alert["outcome"] for k in alert["labels"]})
        for key, outcome in [(None, alert["outcome"]), *outcomes.items()]:
            correct = outcome == "ok" or (not settings.aware and outcome == "other_class")
            counts[key].update(alerts=1, correct=int(correct))
    return times, hits


def count_recording(doc, labels, settings, native, counts):
    """Apply the paired comparison rules to one annotated file in a dataset."""
    events = labelled_events(labels, doc)
    unknown = {e["hazard"] for e in events}.difference(doc["classes"])
    if unknown:
        raise ValueError("Unknown annotation class · " + ", ".join(sorted(unknown)))
    alerts = _alerts(doc, settings.profile, native)
    _score(doc, labels, events, alerts, settings, native, counts, settings.left)


def _pair_alerts(left, right):
    """Match the closest overlapping alert of the same classes, without reusing rows."""
    used = set()
    for i, a in enumerate(left):
        candidates = [(abs(a["time"] - b["time"]), j) for j, b in enumerate(right)
                      if j not in used and set(a["labels"]) == set(b["labels"])
                      and a["start"] < b["end"] and b["start"] < a["end"]]
        j = min(candidates)[1] if candidates else None
        if j is not None:
            used.add(j)
        yield i, j
    for j in range(len(right)):
        if j not in used:
            yield None, j


def changes(slug, events, left, right, scores, device):
    rows = []

    def add(kind, label, when, a=None, b=None, **extra):
        rows.append(dict(kind=kind, slug=slug, label=label, time=when, a=a, b=b, **extra))

    if scores:
        (at, ah), (bt, bh) = scores
        for i, e in enumerate(events):
            a, b = at[i], bt[i]
            if ah[i] != bh[i]:
                kind = "Gained" if bh[i] else "Lost"
            elif not bh[i]:
                kind = "Missed by both"
            elif abs(a - b) > 1e-6:
                kind = "Earlier" if b < a else "Later"
            else:
                kind = "Both detected"
            add(kind, e["hazard"], e["start"], a, b, event=i)
    for i, j in _pair_alerts(left, right):
        a = left[i] if i is not None else {}
        b = right[j] if j is not None else {}
        alert = b or a
        args = (", ".join(alert["labels"]), alert["time"], a.get("time"), b.get("time"))
        if not scores:
            add("Alert", *args, left=i, right=j)
        if device and any(a.get(k) != b.get(k) for k in ("time", "start", "end", "labels")):
            add("Device mismatch", *args, left=i, right=j)
        if scores:
            bad_a, bad_b = a.get("outcome") == "bad", b.get("outcome") == "bad"
            if bad_a != bad_b:
                add("New false alert" if bad_b else "Resolved false alert", *args, left=i, right=j)
            if b.get("reviewed") is False:
                add("Needs judgment", *args, left=i, right=j)
    return rows


def _identity(doc):
    d = doc["detector"]
    return dict(id=d["id"], version=d["version"], fingerprint=d["fingerprint"],
                labels=sorted(doc.get("classes", doc.get("hazards", []))), mapping=doc.get("label_map", {}))


def _perf(doc):
    return doc.get("performance") or {k + "_ms": v for k, v in doc.get("board", {}).get("ms_median", {}).items()}


def compare(store, settings, *, files=None, progress=None):
    """Score only identical label spaces on the shared labeled cohort. Preserve all rows for review."""
    if settings.left == settings.right:
        raise ValueError("Choose two different runs.")
    if files is None:
        files, _ = inventory(store)
    left, right = (files.get(name, {}) for name in (settings.left, settings.right))
    if settings.recordings is not None:
        left, right = ({k: v for k, v in side.items() if k in settings.recordings} for side in (left, right))
    shared = sorted(left.keys() & right.keys())
    if not shared:
        raise ValueError("No shared recordings. Run both detectors on the same audio first.")
    report = dict(settings=asdict(settings), only_a=sorted(left.keys()-right.keys()),
                  only_b=sorted(right.keys()-left.keys()), clips={}, rows=[], excluded={}, scored=[],
                  identities={}, warnings=[], performance={}, classes={}, metrics={})
    counts = [defaultdict(Counter), defaultdict(Counter)]
    measures = defaultdict(list)
    timings = [[], []]
    for n, slug in enumerate(shared):
        if progress:
            progress(n, len(shared))
        try:
            duration = store.meta(slug)["duration"]
            paths = [side[slug] for side in (left, right)]
            if any(len(p) != 1 for p in paths):
                raise ValueError("Duplicate runs for one revision")
            paths = [p[0] for p in paths]
            docs = [read_result(p, slug, duration, legacy=p.name.startswith("model_")) for p in paths]
            identities = [_identity(d) for d in docs]
            if any(settings.profile not in (d.get("profiles") or [None]) for d in docs):
                raise ValueError("Profile unavailable")
            native = all("decisions" in d and p.name.startswith("model_") for d, p in zip(docs, paths))
            rule = "Window decisions" if native else "Interval overlap"
            alerts = [_alerts(d, settings.profile, native) for d in docs]
            lab = store.labels_of(slug)
            events = labelled_events(lab, docs[0]) if lab else []
            original = [i for i, e in enumerate(lab["events"]) if e["hazard"] != "other"] if lab else []
            if any(not 0 <= e["start"] < e["end"] for e in events):
                raise ValueError("Invalid annotations")
            if report["identities"] and report["identities"] != identities:
                raise ValueError("Detector revision changed")
            if report.get("rule", rule) != rule:
                raise ValueError("Evaluation rules differ")
            report.update(identities=identities, rule=rule)
            reason = None
            if identities[0]["labels"] != identities[1]["labels"] or identities[0]["mapping"] != identities[1]["mapping"]:
                reason = "Different label sets or mappings"
            elif not lab or (not native and not events):
                reason = "No compatible annotations"
            elif any(e["hazard"] not in identities[0]["labels"] for e in events):
                reason = "Unknown annotation class"
            scores = []
            if reason:
                report["excluded"][slug] = reason
            else:
                local = [defaultdict(Counter), defaultdict(Counter)]
                scores = [_score(d, lab, events, a, settings, native, c, name)
                          for d, a, c, name in zip(docs, alerts, local, (settings.left, settings.right))]
            devices = [("ESP32" if p.stem.endswith("_board") or d.get("hardware", "").startswith("ESP32")
                        else "PC" if p.name.startswith("model_") or d.get("hardware") in ("CPU", "PC")
                        else d.get("hardware", "?")) for d, p in zip(docs, paths)]
            report["devices"] = devices
            rows = changes(slug, events, *alerts, scores, set(devices) == {"PC", "ESP32"})
            report["clips"][slug] = dict(duration=duration, events=events, original=original,
                                         a=alerts[0], b=alerts[1], labels_hash=digest(lab),
                                         paths=[p.name for p in paths], hashes=[digest(d) for d in docs])
            report["rows"].extend(rows)
            if scores:
                for bucket, additions in zip(counts, local):
                    for key, value in additions.items():
                        bucket[key].update(value)
                report["scored"].append(slug)
            a, b = map(_perf, docs)
            for values, perf in zip(timings, (a, b)):
                values.append(perf)
            mixed_cache = a.get("cache_hit", 0) != b.get("cache_hit", 0)
            if mixed_cache and "elapsed_ms" in a and "elapsed_ms" in b:
                message = "Different cache use. Timing and memory changes are unavailable."
                if message not in report["warnings"]:
                    report["warnings"].append(message)
                continue
            for key in a.keys() & b.keys():
                if (key.endswith(("_ms", "_bytes")) or key == "real_time_factor") and all(isinstance(v, (float, int)) for v in (a[key], b[key])):
                    measures[key].append((a[key], b[key]))
        except (KeyError, OSError, TypeError, ValueError, IndexError, AttributeError, OverflowError) as exc:
            report["excluded"][slug] = str(exc)
    if progress:
        progress(len(shared), len(shared))
    if timings[0]:
        from ..recordings.benchmarks import aggregate
        report["device_performance"] = [aggregate(side) for side in timings]
    if report["scored"]:
        report["metrics"] = paired(*(_summary(side[None]) for side in counts))
        for key in report["identities"][0]["labels"]:
            report["classes"][key] = paired(*(_summary(side[key]) for side in counts))
    for key, values in measures.items():
        a, b = (median(v) for v in zip(*values))
        report["performance"][key] = dict(a=a, b=b, delta=b-a, recordings=len(values))
    report["rows"].sort(key=lambda x: (x["slug"], x["time"], x["kind"]))
    return report
