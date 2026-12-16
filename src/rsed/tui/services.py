"""Local data for the terminal UI. No Textual imports or device access at import time."""
from __future__ import annotations

import json
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from ..detector import Detector, bundle_path
from ..reallife import evaluate, run
from ..reallife.board import check_board, run_board
from ..reallife.run import features
from ..reallife.verdicts import compare
from ..recordings.store import RecordingStore, slug_of
from ..runtime.board import DetectBoard

REPORTS = Path("research/benchmark_results")
SAMPLE = Path("research/model_timeline/web-reports/2026-11-30/audio/01-home-hit-glass_break.mp3")
PROFILES = {"home": "Quiet", "hospital": "Hospital"}


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


@dataclass(frozen=True)
class Score:
    model: str
    source: str
    profile: str
    recordings: int
    events: int
    hits: int
    precision: float | None
    inferred: bool

    @property
    def recall(self) -> float | None:
        return self.hits / self.events if self.events else None

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        if p is None or r is None:
            return None
        return 2 * p * r / (p + r) if p + r else 0.0


def scores(model: str, source: str, result: dict, verdicts: dict, metric: str) -> list[Score]:
    rows = []
    for site, env in result.get("env", {}).items():
        counts = env["event_recall"]["all"]
        if metric not in counts:
            continue
        # Only attach inferred precision when its alert counts match the saved evaluation.
        manual = env["alert_verdicts"]["all"]
        judged = manual.get("ok", 0) + manual.get("bad", 0)
        precision = manual.get("ok", 0) / judged if judged else None
        v = verdicts.get("precision", {}).get(site, {})
        inferred = ("ok_share" in v and sum(manual.values()) > 0
                    and sum(v.get(k, 0) for k in ("ok", "bad", "other_class")) == sum(manual.values())
                    and all(v.get("user_" + k, 0) == manual.get(k, 0) for k in ("ok", "bad")))
        rows.append(Score(model, source, site, result["recordings"], counts["events"], counts[metric],
                          v["ok_share"] if inferred else precision, inferred))
    return rows


def published(metric: str, root: Path = REPORTS) -> list[Score]:
    rows = []
    for path in sorted((root / "real_life_review").glob("*/results.json"), reverse=True):
        key = path.parent.name
        model = key.removesuffix("_board")
        board = key.endswith("_board")
        verdicts = read_json(root / "esp32s3_detector" / model / "verdicts.json")
        try:
            rows.extend(scores(model, "ESP32" if board else "PC", read_json(path),
                               verdicts.get("board" if board else "pc", {}), metric))
        except (KeyError, TypeError, AttributeError, ValueError):
            continue  # A malformed local report should not hide other reports.
    # The journal rescored older Strix versions on the same 355 events as Strix 4.0.
    # Keep board results and any newer standalone PC evaluations.
    journal = read_json(root.parent / "model_timeline/web-reports/2026-12-16/data.json")
    indexed = {(s.model, s.profile, s.source): s for s in rows}
    for entry in journal.get("series", []):
        version = entry["version"]
        model = {"MN04": "MN04", "3.7": "strix_3.7_quiet"}.get(version, f"strix_{version.lower()}")
        for profile in PROFILES:
            item = entry.get(profile)
            if not item or metric not in item:
                continue
            key = (model, profile, "PC")
            current = indexed.get(key)
            if current and (current.inferred or current.events > item["events"]):
                continue
            indexed[key] = Score(model, "PC", profile, journal["recordings"], item["events"], item[metric],
                                 item["correct"] / item["alerts"] if item["alerts"] else None, True)
    return list(indexed.values())


def local_results(store: RecordingStore, model: str) -> tuple[dict, dict]:
    result = evaluate(store, model)
    if not result["recordings"]:
        raise ValueError("No labeled PC results for this detector. Run detection and label events in rsed review real-life.")
    return result, next(iter(compare(store, [model]).values()))


def import_audio(store: RecordingStore, path: Path) -> str:
    path = path.expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")
    slug = slug_of(path)
    if not slug or slug == "all":
        raise ValueError("Choose a filename with a unique recording ID other than 'all'.")
    if (path == SAMPLE and (store.path(slug) / "pcm.npy").is_file()
            and store.meta(slug).get("source_file") == str(path)):
        return slug
    if store.path(slug).exists() or (store.labels / f"{slug}.json").exists():
        raise ValueError(f"Recording ID {slug} already exists. Select it or rename the input file.")
    # A failed decode must leave the ID available for a retry.
    import soundfile as sf
    store.root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=store.root) as tmp:
        staging = RecordingStore(store.name, Path(tmp), store.labels)
        parts = 1 + int(sf.info(path).duration // 60)
        staging.prepare(path, parts=parts)
        staging.path(slug).rename(store.path(slug))
    return slug


def detect(store: RecordingStore, slug: str, model: str, progress=None) -> dict:
    return run(store, slug, Detector.load(bundle_path(model)), model, progress=progress)


def probe(port: str) -> dict:
    with closing(DetectBoard(port, timeout=3)) as board:
        return board.info()


def replay(store: RecordingStore, slug: str, model: str, port: str, progress=None) -> tuple[dict, dict]:
    detector = Detector.load(bundle_path(model))
    try:
        features(store, slug, detector, model, extract=False)
    except FileNotFoundError as exc:
        raise ValueError("Run this recording on the PC with the selected detector first.") from exc
    with closing(DetectBoard(port)) as board:
        info = check_board(board, detector)
        doc = run_board(store, slug, detector, model, board, progress=progress)
        return info, doc
