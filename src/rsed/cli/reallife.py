"""`rsed real-life ...`: real-world recordings through a frozen detector, and their evaluation.

    rsed real-life prepare data/real_life/clip.wav [--parts 10]   # decode, parts (MP3 + log-mel image)
    rsed real-life run all --model strix_4.0                      # int8 features + detector
    rsed real-life eval --model strix_4.0                         # event recall, alert precision
    rsed real-life verdicts --models strix_4.0 tyto_3.5           # inferred vs the user's alert verdicts
    rsed real-life video [slug | all]                             # aligned video for the review app
    rsed real-life split <slug> --model strix_4.0                 # each labelled event as its own stream
    rsed real-life board all --model strix_4.0                    # the same recordings through the ESP32-S3
    rsed real-life eval --model strix_4.0 --source board          # evaluate the board's decisions

Feature extraction (run on audio without cached features) needs LiteRT and tflite-micro: the export environment,
    .venv-export/bin/python -m rsed real-life run all --model strix_4.0
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so makes it faster with the same bytes (rsed_c/host/int8/README.md).
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import Command, command, group

group("real-life", "real-world recordings: prepare, run a frozen detector, evaluate")
STORE = "real_life"


def _store(args):
    from ..recordings import RecordingStore
    return RecordingStore.named(args.store)


def _model_args(p, many: bool = False):
    from ..detector import DEFAULT_BUNDLE, bundle_names
    names = bundle_names()
    if many:
        p.add_argument("--models", nargs="+", default=names, choices=names, help="detector bundles")
    else:
        p.add_argument("--model", default=DEFAULT_BUNDLE, choices=names, help="detector bundle (default: %(default)s)")
    p.add_argument("--store", default=STORE, help="recording store under results/ (default: real_life)")


def _detector(name: str):
    from ..detector import Detector, bundle_path
    return Detector.load(bundle_path(name))


@command
class RealLifePrepare(Command):
    path = ("real-life", "prepare")
    help = "decode recordings as the model hears them and cut the display parts (MP3 + log-mel image)"

    def add_arguments(self, p):
        p.add_argument("audio", nargs="+", type=Path)
        p.add_argument("--parts", type=int, default=10)
        p.add_argument("--store", default=STORE)

    def run(self, args):
        store = _store(args)
        for src in args.audio:
            slug = store.prepare(src, args.parts)
            print(f"prepared {store.path(slug)} ({store.meta(slug)['duration']:.1f} s)")


@command
class RealLifeRun(Command):
    path = ("real-life", "run")
    help = "run a frozen detector over prepared recordings (one stream each, every site's thresholds)"

    def add_arguments(self, p):
        p.add_argument("target", help="a recording slug, or 'all'")
        _model_args(p)
        p.add_argument("--no-extract", action="store_true", help="only use cached features")

    def run(self, args):
        from ..reallife import run
        store, det = _store(args), _detector(args.model)
        for slug in store.slugs() if args.target == "all" else [args.target]:
            doc = run(store, slug, det, args.model, extract=not args.no_extract)
            print(f"{slug}: " + ", ".join(f"{s} {len(e)} alerts" for s, e in doc["episodes"].items()), flush=True)


@command
class RealLifeEval(Command):
    path = ("real-life", "eval")
    help = "event-level recall and alert precision of a detector on the labelled recordings"

    def add_arguments(self, p):
        _model_args(p)
        p.add_argument("--source", default="pc", choices=["pc", "board"], help="the PC run or the board run")
        p.add_argument("--out", type=Path, default=None,
                       help="default: research/benchmark_results/real_life_review/<model>[_board]")

    def run(self, args):
        from ..detector import bundle_path
        from ..reallife.board import board_model
        from ..reallife.evaluate import OUT, evaluate, summary, write
        ev = bundle_path(args.model) / "evaluation.json"
        fa = json.loads(ev.read_text())["false_alarms_per_hour"] if ev.exists() else None
        name = board_model(args.model) if args.source == "board" else args.model
        res = evaluate(_store(args), name, fa)
        write(res, args.out or OUT / name)
        print(summary(res))


@command
class RealLifeVerdicts(Command):
    path = ("real-life", "verdicts")
    help = "alert verdicts inferred from the labels vs the user's verdicts, and precision with inferred verdicts"

    def add_arguments(self, p):
        _model_args(p, many=True)
        p.add_argument("--out", type=Path, default=Path("research/benchmark_results/real_life_review/auto_verdicts.json"))

    def run(self, args):
        from ..reallife.verdicts import compare
        res = compare(_store(args), args.models)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps(res, indent=1))


@command
class RealLifeVideo(Command):
    path = ("real-life", "video")
    help = "attach a video aligned with the recording's audio, for the review app"

    def add_arguments(self, p):
        p.add_argument("target", nargs="?", default="all", help="a recording slug, or 'all'")
        p.add_argument("--redo", action="store_true", help="make the video again")
        p.add_argument("--min-corr", type=float, default=None, help="lowest accepted alignment correlation")
        p.add_argument("--store", default=STORE)

    def run(self, args):
        from ..reallife.video import MIN_CORR, FFmpeg, VideoAttacher
        store = _store(args)
        att = VideoAttacher(store, FFmpeg(), MIN_CORR if args.min_corr is None else args.min_corr)
        att.attach_all(store.slugs() if args.target == "all" else [args.target], args.redo)


@command
class RealLifeSplit(Command):
    path = ("real-life", "split")
    help = "run each labelled event of a compilation recording as its own stream and compare with the full run"

    def add_arguments(self, p):
        p.add_argument("slug")
        _model_args(p)

    def run(self, args):
        from ..reallife.split import split_events
        s = split_events(_store(args), args.slug, _detector(args.model), args.model)
        for k, v in s["recall"].items():
            print(f"{k:28s} {v}/{s['events']}")


@command
class RealLifeBoard(Command):
    path = ("real-life", "board")
    help = "stream prepared recordings through the detect firmware on the ESP32-S3 and compare with the PC"

    def add_arguments(self, p):
        p.add_argument("target", help="a recording slug, or 'all'")
        _model_args(p)
        p.add_argument("--port", default="/dev/ttyACM0")
        p.add_argument("--summary", type=Path, default=None,
                       help="default: research/benchmark_results/esp32s3_detector/replay_<model>.json")

    def run(self, args):
        from ..reallife.board import check_board, replay_summary, run_board
        from ..runtime.board import DetectBoard
        store, det = _store(args), _detector(args.model)
        board = DetectBoard(args.port)
        info = check_board(board, det)
        print(f"board: {info['detector']} with {info['model']}, arena {info.get('arena')}", flush=True)
        slugs = store.slugs() if args.target == "all" else [args.target]
        docs = {}
        for n, slug in enumerate(slugs, 1):
            docs[slug] = run_board(store, slug, det, args.model, board)
            c = docs[slug]["board"]["comparison"]
            print(f"{n}/{len(slugs)} {slug}: {c['windows']} windows, features differ in {c['features_windows_differ']}, "
                  + ", ".join(f"{s}: vs PC {c[s]['vs_pc_fired_differ']} decisions / {c[s]['vs_pc_onsets_differ']} onsets"
                              for s in det.spec.sites), flush=True)
        total = replay_summary(docs, det, info)
        out = args.summary or Path("research/benchmark_results/esp32s3_detector") / f"replay_{args.model}.json"
        if args.target == "all":
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps({"total": total, "recordings": {s: d["board"] for s, d in docs.items()}}, indent=1) + "\n")
            print(f"wrote {out}")
        print(json.dumps(total, indent=1))
