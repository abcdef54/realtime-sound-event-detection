"""Stream a folder through one detector. Save only completed runs in the active project."""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import closing, nullcontext
from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json
from uuid import uuid4

from ..adapters.external import load_external
from ..comparisons.engine import Settings, count_recording
from ..demo import FOLDER
from ..detector import Detector, bundle_names, bundle_path
from ..reallife.run import detect
from ..sdk import check_cancelled
from .benchmarks import METRICS, aggregate, unpack
from .metrics import Score, SoundScore
from .performance import Profile
from .store import SR, write_json


@dataclass(frozen=True)
class DatasetRun:
    name: str
    folder: str
    split: str
    created: str
    key: str
    seconds: float
    labeled: int
    alerts: dict
    benchmark: dict
    demo: bool = False

    @property
    def title(self):
        return f"{self.benchmark['device']} · {self.benchmark['model']} · {self.name} · {self.created} · {self.key}"

    def rate(self, profile):
        return self.alerts[profile] * 3600 / self.seconds


def history(store):
    for path in sorted((store.benchmarks / "datasets").glob("*.json"), reverse=True):
        try:
            item = DatasetRun(**json.loads(path.read_text(encoding="utf-8")))
            rows = unpack(item.benchmark)[METRICS[0]]
            if (all(isinstance(s, str) for s in (item.name, item.folder, item.split, item.created, item.key))
                    and item.seconds > 0 and set(rows) == set(item.alerts)
                    and "elapsed_ms" in item.benchmark["performance"]
                    and all(type(n) is int and n >= 0 for n in item.alerts.values())
                    and 0 <= item.labeled <= next(iter(rows.values())).recordings):
                yield item
        except (OSError, ValueError, KeyError, AttributeError, TypeError, RecursionError):
            continue


def _score(model, native, site, count, totals, labeled, device):
    def precision(c):
        return c["correct"] / c["alerts"] if c["alerts"] else None

    sounds = tuple(SoundScore(c["events"], c["hits"], precision(c), k, c["correct"], c["alerts"])
                   for k, c in sorted((k, v) for k, v in totals.items() if k is not None))
    overall = totals[None]
    score = Score(overall["events"], overall["hits"], precision(overall), model,
                  device if native else "Same-class overlap", site, count, native and bool(labeled), sounds)
    return dict(asdict(score), breakdown=[asdict(s) for s in sounds])


def _predict(adapter, native, pcm, cancel):
    if native:
        return detect(adapter, pcm, cancel=cancel)
    with Profile() as timer:
        doc = adapter.recording(pcm, "dataset", cancel=cancel)
    return timer.attach(doc, len(pcm) / SR)


def run_dataset(store, dataset, model, *, progress=None, cancel=None, board=None):
    check_cancelled(cancel)
    if not dataset.files:
        raise ValueError("No supported audio files in this folder.")
    native = model in bundle_names()
    device = "ESP32" if board is not None else "PC"
    metrics = METRICS if native else METRICS[:1]
    if native:
        context = nullcontext(Detector.load(bundle_path(model)))
    elif board is None:
        context = closing(load_external(model))
    else:
        from ..adapters.waveform_board import BoardWaveform
        context = closing(BoardWaveform(model, board))
    buckets = {m: defaultdict(lambda: defaultdict(Counter)) for m in metrics}
    timings, signatures, alerts = [], [], Counter()
    frames = labeled = 0
    count = len(dataset.files)
    with context as adapter, closing(dataset.recordings(cancel)) as recordings:
        if board is not None and native:
            from ..reallife.board import check_board, stream_document
            info = check_board(board, adapter)
        for index, (pcm, labels) in enumerate(recordings):
            if progress:
                progress(index, count)
            digest = hashlib.sha256(pcm.astype("<i2", copy=False))
            digest.update(json.dumps(labels, sort_keys=True).encode())
            signatures.append(digest.digest())
            if board is None:
                doc = _predict(adapter, native, pcm, cancel)
            elif not native:
                doc = adapter.recording(pcm, "dataset", cancel=cancel)
            else:
                doc, _, _ = stream_document(pcm, adapter, board, "dataset", info,
                                            lambda *_: check_cancelled(cancel))
            frames += len(pcm)
            timings.append(doc["performance"])
            labeled += labels is not None
            for profile in doc["profiles"] or [None]:
                site = profile or "—"
                alerts[site] += (len(doc["episodes"][profile]) if native else
                                 sum(e.get("profile") == profile for e in doc["events"]))
                for metric in metrics:
                    counts = buckets[metric][site]
                    if labels is not None:
                        settings = Settings(model, "", profile, metric.startswith("class_aware"),
                                            5 if metric.endswith("_5s") else None)
                        try:
                            count_recording(doc, labels, settings, native, counts)
                        except ValueError as exc:
                            raise ValueError(f"{dataset.files[index]} · {exc}") from exc
    check_cancelled(cancel)
    perf = aggregate(timings)
    data = dict(benchmark_version=1, model=model, device=device, performance=perf,
                revision=doc["detector"]["fingerprint"], rule="windows" if native else "overlap",
                cohort=hashlib.sha256(b"".join(sorted(signatures))).hexdigest(),
                scores={m: [_score(model, native, site, count, totals, labeled, device) for site, totals in sites.items()]
                        for m, sites in buckets.items()})
    unpack(data)
    now = datetime.now().astimezone()
    item = DatasetRun(dataset.name, str(dataset.root), dataset.split, now.isoformat(timespec="seconds"),
                      uuid4().hex[:8], frames / SR, labeled, dict(alerts), data, demo=dataset.root == FOLDER.resolve())
    path = store.benchmarks / "datasets" / f"{now:%Y%m%d-%H%M%S-%f}-{item.key}.json"
    check_cancelled(cancel)
    write_json(path, asdict(item))
    return item
