"""Portable aggregate scores. Audio, paths, notes, and individual labels stay local."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import math
import re
from statistics import median
from uuid import uuid4

from .store import write_json
from .metrics import Score, SoundScore, local_results, package_scores, scores

METRICS = ("class_aware_any", "class_aware_at_5s", "class_agnostic_any", "class_agnostic_at_5s")
UNITS = ("output_errors", "max_step_ms", "hop_ms", "internal_free_bytes", "psram_free_bytes", "elapsed_ms", "mean_window_ms", "real_time_factor", "process_peak_bytes", "process_growth_bytes",
         "mel_ms", "invoke_ms", "detector_ms", "tensor_arena_bytes", "usb_replay_ms", "cache_hit")


def aggregate(timings):
    """Preserve the worst deadline and least free memory across recordings."""
    def reducer(key):
        if key == "output_errors":
            return sum
        if key == "max_step_ms":
            return max
        return min if key.endswith("_free_bytes") else median
    return {k: reducer(k)(t[k] for t in timings) for k in UNITS if all(k in t for t in timings)}


def signature(store, slug):
    with (store.path(slug) / "pcm.npy").open("rb") as stream:
        audio = hashlib.sha256()
        while chunk := stream.read(1024 * 1024):
            audio.update(chunk)
    events = sorted((e["hazard"], float(e["start"]), float(e["end"]))
                    for e in store.labels_of(slug).get("events", []))
    audio.update(json.dumps(events).encode())
    return audio.hexdigest()


def collect(store, model, *, board=False):
    from ..packages import discover
    from ..adapters.external import output_path
    from .results import overlap_counts, read_result

    package = discover()[0].get(model)
    device = "ESP32" if board else "PC"
    key = model + ("_board" if board else "")
    if package:
        by_metric = {METRICS[0]: package_scores(store, package, board=board)}
        files = {}
        for slug in store.slugs():
            path = output_path(store, slug, package, "board" if board else "pc")
            labels = store.labels_of(slug)
            if path.is_file() and labels and labels.get("events"):
                doc = read_result(path, slug, store.meta(slug)["duration"])
                if overlap_counts(doc, labels, by_class=True).get(next(iter(package.get("profiles", [])), None)):
                    files[slug] = path
    else:
        result = local_results(store, model).get("Local " + device)
        if not result:
            raise ValueError("No labeled runs on this device.")
        report, judgments = result
        by_metric = {m: scores(model, device, report, judgments, m) for m in METRICS}
        files = {slug: store.model_file(slug, key) for slug in report["recording_slugs"]}
    cohort = hashlib.sha256("".join(sorted(signature(store, s) for s in files)).encode()).hexdigest()
    timings = []
    identities = set()
    for path in files.values():
        run = json.loads(path.read_text(encoding="utf-8"))
        identities.add(run.get("detector", {}).get("fingerprint", "legacy"))
        timings.append(run.get("performance", {}))
    if len(identities) != 1:
        raise ValueError("Run the same detector revision on every recording first.")
    perf = aggregate(timings)
    if len({t.get("cache_hit") for t in timings}) > 1:
        # A median flag cannot identify which individual recordings used cached features.
        perf = {}
    return dict(benchmark_version=1, model=model, device=device, cohort=cohort,
                rule="overlap" if package else "windows", revision=identities.pop(), performance=perf,
                scores={m: [asdict(r) for r in rows] for m, rows in by_metric.items()})


def _count(n):
    return type(n) is int and 0 <= n <= 10**12


def _text(value):
    return isinstance(value, str) and 0 < len(value) <= 200 and value.isprintable()


def _valid(metric):
    p = metric.precision
    return (_count(metric.events) and _count(metric.hits) and metric.hits <= metric.events
            and (p is None or type(p) in (int, float) and 0 <= p <= 1))


def unpack(data):
    """Validate the complete document before writing or displaying any row."""
    try:
        if (set(data) != {"benchmark_version", "model", "device", "cohort", "rule", "revision", "performance", "scores"}
                or type(data["benchmark_version"]) is not int or data["benchmark_version"] != 1
                or data["device"] not in ("PC", "ESP32") or data["rule"] not in ("windows", "overlap")
                or not _text(data["model"]) or not _text(data["revision"])
                or not re.fullmatch("[a-f0-9]{64}", data["cohort"])):
            raise ValueError
        for k, n in data["performance"].items():
            if k not in UNITS or type(n) not in (int, float) or not math.isfinite(n) or n < 0:
                raise ValueError
        expected = set(METRICS if data["rule"] == "windows" else METRICS[:1])
        if set(data["scores"]) != expected:
            raise ValueError
        rows = {}
        cohort = None
        for metric, entries in data["scores"].items():
            if not entries or not isinstance(entries, list):
                raise ValueError
            rows[metric] = {}
            for item in entries:
                sounds = tuple(SoundScore(**r) for r in item["breakdown"])
                row = Score(**{**item, "breakdown": sounds})
                if (not _valid(row) or row.model != data["model"] or not _text(row.profile)
                        or row.source not in (data["device"], "Same-class overlap")
                        or not _count(row.recordings) or not row.recordings or type(row.inferred) is not bool
                        or row.profile in rows[metric] or len({s.key for s in sounds}) != len(sounds)
                        or sum(s.events for s in sounds) != row.events or sum(s.hits for s in sounds) != row.hits
                        or any(not _valid(s) or not _text(s.key) or not _count(s.correct) or not _count(s.alerts)
                               or s.correct > s.alerts
                               or s.precision != (s.correct / s.alerts if s.alerts else None) for s in sounds)):
                    raise ValueError
                rows[metric][row.profile] = row
            counts = {p: (r.recordings, r.events) for p, r in rows[metric].items()}
            if cohort is not None and counts != cohort:
                raise ValueError
            cohort = counts
        return rows
    except (AttributeError, TypeError, ValueError, KeyError, OverflowError) as exc:
        raise ValueError("Invalid or unsupported RSED benchmark.") from exc


def export_scores(store, model, *, board=False, target=None):
    return export_document(store, collect(store, model, board=board), target=target)


def export_document(store, data, *, target=None):
    unpack(data)
    model = data["model"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", model):
        raise ValueError("Invalid detector ID")
    path = target or store.benchmarks / "exports" / f"{model}-{uuid4().hex[:8]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
    return path


def read_scores(path):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Benchmark exceeds 8 MiB.")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    unpack(data)
    return data


def import_scores(store, path):
    data = read_scores(path)
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    target = store.benchmarks / "imports" / (digest + ".json")
    if not target.exists():
        write_json(target, data)
    return target


def shared(store):
    for path in sorted((store.benchmarks / "imports").glob("*.json")):
        try:
            data = read_scores(path)
            key = f"{data['model']} · {data['device']} · {path.stem[:8]}"
            yield key, data
        except (OSError, ValueError, RecursionError):
            continue


def compare_shared(settings, docs):
    from ..comparisons.engine import paired
    if any("benchmark_version" not in d for d in docs):
        raise ValueError("Choose two imported benchmarks.")
    try:
        pair = [unpack(d)[settings.metric][settings.profile] for d in docs]
    except KeyError as exc:
        raise ValueError("The imported scores do not cover this setting.") from exc
    a, b = docs
    warnings = []
    if a["cohort"] != b["cohort"] or pair[0].recordings != pair[1].recordings:
        warnings.append("Different or unknown recording sets")
    if a["rule"] != b["rule"] or pair[0].events != pair[1].events or pair[0].inferred != pair[1].inferred:
        warnings.append("Evaluation rules differ")
    def values(row):
        return dict(hits=row.hits, events=row.events, recall=row.recall, precision=row.precision, f1=row.f1)
    classes = [{s.key: values(s) for s in r.breakdown} for r in pair]
    perf = {}
    first, second = a["performance"], b["performance"]
    if not warnings and first.get("cache_hit", 0) == second.get("cache_hit", 0):
        for k in sorted(first.keys() & second.keys() - {"cache_hit"}):
            perf[k] = dict(a=first[k], b=second[k], delta=second[k]-first[k], recordings=pair[0].recordings)
    return dict(devices=[d["device"] for d in docs], device_performance=[first, second],
                settings=asdict(settings), warnings=warnings, clips={}, rows=[], performance=perf, excluded={},
                only_a=[], only_b=[], scored=[], shared_count=pair[0].recordings if not warnings else 0,
                rule="Imported benchmarks", identities=[dict(labels=sorted(c)) for c in classes],
                metrics=paired(*map(values, pair), compatible=not warnings),
                classes={k: paired(classes[0][k], classes[1][k], not warnings)
                         for k in sorted(classes[0].keys() & classes[1].keys())})
