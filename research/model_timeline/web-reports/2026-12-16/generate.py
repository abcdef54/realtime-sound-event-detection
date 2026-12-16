"""Rebuild the 16 Dec snapshot from the repo root with PYTHONPATH=src.

Needs the 98 real_life runs (including strix_3.7_quiet), 355 labels, MN04 checkpoint,
Git history at d6d961c, strix_full_audioset features
and the calibration caches used by glass_retrain. No training or network access.
"""
import json
import sys
from urllib.parse import parse_qs, urlparse
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf

from history import FILES, historical_runs
from rsed.build import data
from rsed.detector import Decisions, FeatureLayout, KofN, episode_starts
from rsed.detector.calibration import primary_threshold
from rsed.detector.sources import CalibratedOr, sigmoid
from rsed.reallife.evaluate import detection_delays, labelled_events, match_verdicts, recall
from rsed.reallife.verdicts import inferred
from rsed.recordings import RecordingStore, SR, episodes

HERE = Path(__file__).resolve().parent
STUDIES = Path("research/benchmark_results/labelled_hazards")
WIDE = Path("results/strix_full_audioset")
SITES = ("hospital", "home")
VERSIONS = ("3.2", "3.3", "3.4", "3.5", "3.6", "3.7", "3.8", "4.0")
MODES = {"class_aware_at_5s": ("aware", 5), "class_aware_any": ("aware", np.inf),
         "class_agnostic_at_5s": ("any", 5), "class_agnostic_any": ("any", np.inf)}


def baseline():
    """Apply the zero-shot MN04 mapping and 2/day rules to the full INT8 AudioSet outputs."""
    sys.path.insert(0, str(STUDIES / "glass_retrain"))
    from evaluate import background

    study = json.loads((STUDIES / "zero_shot_listener/results.json").read_text())
    meta = json.loads((WIDE / "features.json").read_text())
    cols = sum((meta[k + "_audioset_classes"] for k in ("direct", "extra", "additional")), [])
    layout = FeatureLayout.from_metadata(meta)
    assert sorted(cols) == list(range(527)) and layout.width == layout.n_blocks + len(cols)
    cache = data.FeatureCache("strix", layout, WIDE / "cache")
    keys = list(study["mapping"])
    rules = {k: KofN(*study["taggers"]["mn04"]["rules"][k]) for k in keys}
    sources = {k: CalibratedOr(tuple(p), tuple(map(tuple, p.values()))) for k, p in study["mapping"].items()}

    def raw(x, k):
        return np.column_stack([x[:, [layout.n_blocks + cols.index(i) for i in ids]].max(1)
                                for ids in sources[k].part_classes])

    def score(k, values, params):
        return sigmoid(sources[k].combine(values, params).astype(np.float32))

    params, thresholds = {}, {}
    for site in SITES:
        x, row, hours = background(cache, site, True)
        budget = round(2 * hours / 24) / hours * (1 + 1e-9)
        for k in keys:
            values = raw(x, k)
            params[site, k] = p = sources[k].site_params(values, row, hours, budget)
            thresholds[site, k] = primary_threshold(score(k, values, p), row, hours, budget, rules[k])
        del x

    def run(slug, starts):
        with np.load(WIDE / "real" / f"{slug}.npz") as z:
            f = layout.dequantise(z["main"], z["extra"])
        assert len(f) == len(starts)
        doc = dict(hazards=keys, label_map={"fireworks": "explosion"}, window_seconds=2,
                   window_starts=starts, scores_by_set={}, decisions={}, episodes={})
        for site in SITES:
            scores = np.column_stack([score(k, raw(f.x, k), params[site, k]) for k in keys])
            fired = np.column_stack([rules[k](scores[:, i] >= thresholds[site, k], f.row)
                                     for i, k in enumerate(keys)])
            decisions = Decisions(keys, scores, fired, fired, episode_starts(fired.any(1), f.row))
            doc["decisions"][site] = {"fired": fired.tolist()}
            doc["scores_by_set"][site] = scores.tolist()
            doc["episodes"][site] = episodes(decisions, starts, 2)
        return doc

    return run


# Event ID, profile and excerpt bounds in the reviewed recording.
EXAMPLES = {
    "mx5qm6yvgr9n": ("hospital", 0, 7),
    "mx5vq0ias588": ("hospital", 12, 20),
    "mx5rv70rg2sz": ("hospital", 63, 72),
    "mxflmacwql02": ("home", 0, 6),
    "mx5pydcbi1cp": ("hospital", 230, 237),
    "mx4f26bienk3": ("home", 0, 6),
}


def example(store, slug, event, old, new):
    site, a, b = EXAMPLES[event["id"]]
    key = event["hazard"]

    def alerts(doc):
        return [e for e in doc["episodes"][site] if a <= e["t_on"] <= b]

    assert not alerts(old)
    [alert] = alerts(new)
    assert alert["hazards"] == [key]
    assert detection_delays(old, site, key, event["start"], event["end"])["any"] is None
    delay = detection_delays(new, site, key, event["start"], event["end"])["aware"]
    assert delay == alert["t_on"] - event["start"] and delay <= 5
    meta = store.meta(slug)
    source = urlparse(meta["youtube"])
    video = source.path.split("/")[-1] if source.path.startswith("/shorts/") else parse_qs(source.query)["v"][0]
    offset = (meta.get("clip") or {}).get("start", 0) + a
    url = f"https://www.youtube.com/watch?v={video}&t={offset}s"
    samples = store.pcm(slug)[a*SR:b*SR].astype(np.float32)
    samples /= np.max(np.abs(samples))
    media = HERE / "audio"
    media.mkdir(exist_ok=True)
    sf.write(media / f"{event['id']}.mp3", samples * .85, SR, format="MP3")
    peaks = np.max(np.abs(samples.reshape(320, -1)), axis=1)
    return dict(id=event["id"], key=key, site=site, url=url, duration=b-a, start=round(event["start"]-a, 2),
                end=round(event["end"]-a, 2), alert=alert["t_on"]-a, peaks=np.rint(100*peaks).astype(int).tolist())


def generate():
    store = RecordingStore.named()
    base = baseline()
    history = historical_runs()
    slugs = store.slugs()
    delays, verdicts, examples = {}, {}, {}
    for slug in slugs:
        labels = store.labels_of(slug)
        runs = {v: json.loads(store.model_file(slug, "strix_3.7_quiet" if v == "3.7" else f"strix_{v}").read_text())
                for v in VERSIONS}
        old, new = runs["3.2"], runs["4.0"]
        runs["MN04"] = base(slug, old["window_starts"])
        runs.update(history(store, slug, old["window_starts"]))
        events = labelled_events(labels, old)
        for event in events:
            if event["id"] in EXAMPLES:
                examples[event["id"]] = example(store, slug, event, old, new)
        for v, doc in runs.items():
            assert doc["window_starts"] == old["window_starts"] and doc["window_seconds"] == 2
            assert labelled_events(labels, doc) == events
            for site in doc["decisions"]:
                d = delays.setdefault((v, site), [])
                for e in events:
                    d.append((e["hazard"], detection_delays(doc, site, e["hazard"], e["start"], e["end"])))
                eps = doc["episodes"][site]
                manual = match_verdicts(site, eps, labels["verdicts"], doc["label_map"])
                counts = verdicts.setdefault((v, site), Counter())
                for ep, decision in zip(eps, manual):
                    counts[decision if decision in ("ok", "bad") else inferred(ep, events)] += 1

    def totals(items):
        result = recall(items)
        return {k: result[k] for k in ("events", *MODES)}

    series = []
    for v in ("MN04", *FILES, *VERSIONS):
        model = {"version": v}
        for site in SITES:
            if site == "hospital" and v in ("Base", "1", "3.7"):
                assert (v, site) not in delays
                continue
            d, alerts = delays[v, site], verdicts[v, site]
            assert len(d) == 355 and len(slugs) == 98
            model[site] = dict(**totals([x for _, x in d]), correct=alerts["ok"], alerts=sum(alerts.values()))
            if v in ("MN04", "3.2", "4.0"):
                model[site]["classes"] = {k: totals([x for h, x in d if h == k]) for k in sorted({h for h, _ in d})}
        series.append(model)

    changes = {"3.2": {}, "MN04": {}}
    for site in SITES:
        for group in changes.values():
            group[site] = {}
        for mode, (field, limit) in MODES.items():
            def hits(v):
                return {i for i, (_, x) in enumerate(delays[v, site]) if x[field] is not None and x[field] <= limit}
            after = hits("4.0")
            for v, group in changes.items():
                before = hits(v)
                gained = after - before
                stats = dict(gained=len(gained), lost=len(before-after))
                if mode == "class_aware_any":
                    stats["silent"] = sum(delays[v, site][i][1]["any"] is None for i in gained)
                group[site][mode] = stats
    return dict(recordings=len(slugs), minutes=round(sum(store.meta(s)["duration"] for s in slugs)/60, 1),
                series=series, changes=changes, examples=[examples[k] for k in EXAMPLES])


if __name__ == "__main__":
    (HERE / "data.json").write_text(json.dumps(generate(), indent=2) + "\n")
