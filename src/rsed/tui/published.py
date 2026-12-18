"""Only compare archived aggregates with verifiable cohorts and compatible scoring rules."""
from dataclasses import asdict
from . import benchmark
from .services import REPORTS, read_json
from ..comparisons.engine import paired


def archives(store=None):
    if store is None:
        return {p.parent.name: read_json(p) for p in (REPORTS / "real_life_review").glob("*/results.json")}
    from ..recordings.benchmarks import shared
    return dict(shared(store))


def board_measurements(settings, ids):
    """Board replays are independent of label edits. Require the same actual workload."""
    names = (settings.left, settings.right)
    if not ids[0] or ids[0] != ids[1] or not all(k.endswith("_board") for k in names):
        return {}
    runs = [read_json(REPORTS / "esp32s3_detector" / f"replay_{k.removesuffix('_board')}.json") for k in names]
    try:
        counts = [{slug: record["comparison"]["windows"] for slug, record in run["recordings"].items()}
                  for run in runs]
        if counts[0] != counts[1] or set(counts[0]) != ids[0]:
            return {}
        totals = [run["total"] for run in runs]
        values = [{**{stage + "_ms": v for stage, v in total["ms_median"].items()},
                   "tensor_arena_bytes": int(total["board"]["arena"])} for total in totals]
        a, b = values
        return {key: dict(a=a[key], b=b[key], delta=b[key]-a[key], recordings=len(ids[0]))
                for key in sorted(a.keys() & b.keys())}
    except (KeyError, ValueError, TypeError, AttributeError):
        return {}


def published_pair(settings, reports):
    docs = [reports[k] for k in (settings.left, settings.right)]
    if any("benchmark_version" in doc for doc in docs):
        from ..recordings.benchmarks import compare_shared
        return compare_shared(settings, docs)
    profiles = [d["env"][settings.profile]["event_recall"] for d in docs]
    ids = [set(d.get("recording_slugs", [])) for d in docs]
    warnings = []
    if ids[0] != ids[1] or not ids[0] or any(len(x) != d["recordings"] for x, d in zip(ids, docs)):
        warnings.append("Different or unknown recording sets")
    labels = [sorted(p["per_hazard"]) for p in profiles]
    if labels[0] != labels[1] or any(profiles[0]["per_hazard"][k]["events"] != profiles[1]["per_hazard"][k]["events"]
                                   for k in labels[0]):
        warnings.append("Different label sets or mappings")
    if any(docs[0].get(k) != docs[1].get(k) for k in ("delays_s", "swap_pairs_both_high")):
        warnings.append("Evaluation rules differ")
    rows = benchmark.published(settings.metric)
    scores = []
    for key, profile, doc in zip((settings.left, settings.right), profiles, docs):
        row = next((s for s in rows if s.profile == settings.profile and
                    s.model + ("_board" if s.source == "ESP32" else "") == key), None)
        if not row or (row.hits, row.events, row.recordings) != (
                profile["all"].get(settings.metric), profile["all"]["events"], doc["recordings"]):
            raise ValueError("The imported scores do not cover this setting.")
        scores.append(row)
    if scores[0].inferred != scores[1].inferred:
        warnings.append("Different precision judgments")
    def values(s):
        return dict(hits=s.hits, events=s.events, recall=s.recall, precision=s.precision, f1=s.f1)
    classes = [{s.key: values(s) for s in row.breakdown} for row in scores]
    return dict(settings=asdict(settings), warnings=warnings, clips={}, rows=[],
                performance=board_measurements(settings, ids), excluded={},
                only_a=sorted(ids[0]-ids[1]), only_b=sorted(ids[1]-ids[0]), scored=sorted(ids[0] & ids[1]),
                rule="Published totals", identities=[dict(labels=x) for x in labels],
                metrics=paired(*map(values, scores), compatible=not warnings),
                classes={k: paired(classes[0][k], classes[1][k], not warnings)
                         for k in sorted(classes[0].keys() & classes[1].keys())})
