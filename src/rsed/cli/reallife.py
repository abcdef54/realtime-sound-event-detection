"""`rsed real-life ...`: real-world recordings through a frozen detector, and their evaluation.

    rsed real-life prepare data/real_life/clip.wav [--parts 10]   # decode, parts (MP3 + log-mel image)
    rsed real-life run all --model strix_4.0                      # int8 features + detector
    rsed real-life eval --model strix_4.0                         # event recall, alert precision
    rsed real-life verdicts --models strix_4.0 tyto_3.5           # inferred vs the user's alert verdicts
    rsed real-life video [slug | all]                             # aligned video for the review app
    rsed real-life split <slug> --model strix_4.0                 # each labelled event as its own stream
    rsed real-life board all --model strix_4.0                    # the same recordings through the ESP32-S3
    rsed real-life eval --model strix_4.0 --source board          # evaluate the board's decisions

Feature extraction uses LiteRT. Research installs also check a sample of windows against TFLite Micro.
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so makes it faster with the same bytes (docs/en/7-development/9-int8-on-x86.md).
"""
from __future__ import annotations

import json
from pathlib import Path

from .activity import WORK
from .base import Command, command, group, positive_int
from ..detector import DEFAULT_BUNDLE, bundle_names
from .board import board_errors, port_arg
from ..samples import SAMPLES

group("real-life", "Prepare recordings, detect events and evaluate alerts",
      "real-life prepare clip.wav", "real-life run clip", "review real-life",
      "real-life eval --out results/evaluation", "real-life board clip")
STORE = "real_life"


def _store(args):
    from ..recordings import RecordingStore
    return RecordingStore.named(args.store)


def _recordings(store, target: str) -> list[str]:
    """The IDs that TARGET names."""
    names = store.slugs()
    if target != "all" and target not in names:
        raise SystemExit(f"No recording named {target}. Run 'rsed real-life prepare FILE' first.")
    return names if target == "all" else [target]


def _store_arg(p):
    p.add_argument("--store", default=STORE, metavar="NAME",
                   help="Named workspace (default: active workspace)")


def _model_args(p, many: bool = False, *, external=False):
    from ..packages import detector_names
    names = detector_names() if external else bundle_names()
    if many:
        p.add_argument("--models", nargs="+", default=names, choices=names, metavar="ID",
                       help="Detector IDs from 'rsed detectors' (default: all)")
    else:
        p.add_argument("--model", default=DEFAULT_BUNDLE, choices=names, metavar="ID",
                       help="Detector ID from 'rsed detectors' (default: %(default)s)")
    _store_arg(p)


def _detector(name: str):
    from ..detector import Detector, bundle_path
    return Detector.load(bundle_path(name))


@command
class RealLifePrepare(Command):
    path = ("real-life", "prepare")
    working = "Preparing audio"
    help = "Prepare recordings for detection and review"
    description = ("Decode audio to 32 kHz mono and save playback clips and spectrograms.\n"
                   "Use the folder name printed for each recording as its ID.")
    examples = ("real-life prepare clip.wav", "real-life prepare a.wav b.mp3 --parts 1")

    def add_arguments(self, p):
        p.add_argument("audio", nargs="*", type=Path, metavar="FILE", help="One or more audio files")
        p.add_argument("--sample", choices=SAMPLES, help="Prepare a bundled recording")
        p.add_argument("--parts", type=positive_int, default=10, metavar="N",
                       help="Playback segments per recording (default: %(default)s)")
        _store_arg(p)

    def run(self, args):
        store = _store(args)
        if args.sample:
            from ..samples import prepare_sample
            slug = prepare_sample(store, args.sample, parts=args.parts)
            print(f"prepared {store.path(slug)} ({store.meta(slug)['duration']:.1f} s)")
        elif not args.audio:
            raise SystemExit("Choose a FILE or use --sample glass_break.")
        from ..recordings.media import import_media
        for src in args.audio:
            try:
                slug = import_media(store, src, parts=args.parts)
            except (ValueError, OSError, RuntimeError) as exc:
                raise SystemExit(str(exc)) from exc
            print(f"prepared {store.path(slug)} ({store.meta(slug)['duration']:.1f} s)")


@command
class ImportResults(Command):
    path = ("real-life", "import-results")
    help = "Attach portable JSON predictions to a recording without loading a detector"
    examples = ("real-life import-results clip predictions.json",)

    def add_arguments(self, p):
        p.add_argument("slug", metavar="ID", help="Prepared recording ID")
        p.add_argument("file", type=Path, metavar="JSON", help="RSED result v1 file")
        _store_arg(p)

    def run(self, args):
        from ..recordings.results import import_result
        try:
            path = import_result(_store(args), args.slug, args.file)
        except (OSError, ValueError, OverflowError) as exc:
            raise SystemExit(f"Cannot import {args.file}: {exc}") from exc
        print(f"{path}\nOpen Recordings in rsed tui and press K for saved runs.")


@command
class ExportResults(Command):
    path = ("real-life", "export-results")
    help = "Export events from a saved native or imported run to a new CSV"
    examples = ("real-life export-results clip model_strix_4.0.json --out alerts.csv",)

    def add_arguments(self, p):
        p.add_argument("slug", metavar="ID", help="Prepared recording ID")
        p.add_argument("run", help="Saved JSON file name or path printed by import-results")
        p.add_argument("--out", type=Path, required=True, metavar="CSV", help="New CSV file")
        _store_arg(p)

    def run(self, args):
        from ..recordings.results import export_result, read_result, saved_results
        store = _store(args)
        try:
            path = next((p for p in saved_results(store, args.slug) if p.name == Path(args.run).name), None)
            if path is None:
                raise ValueError(f"no saved run {args.run!r} for {args.slug}")
            doc = read_result(path, args.slug, store.meta(args.slug)["duration"], legacy=path.name.startswith("model_"))
            export_result(doc, args.out)
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
            raise SystemExit(f"Cannot export {args.run}: {exc}") from exc
        print(args.out)


@command
class RealLifeRun(Command):
    path = ("real-life", "run")
    working = "Detecting sounds"
    help = "Detect events in prepared recordings on the PC"
    description = ("Run every profile of the selected detector on each recording.\n"
                   "Built-in results use model_<detector>.json. External results appear in Saved runs.\n"
                   "Open 'rsed review real-life' to listen and inspect alerts.")
    examples = ("real-life prepare clip.wav", "real-life run clip", f"real-life run all --model {DEFAULT_BUNDLE}")

    def add_arguments(self, p):
        p.add_argument("target", metavar="TARGET", help="Recording ID from 'prepare' or 'all'")
        _model_args(p, external=True)
        p.add_argument("--no-extract", action="store_true", help="Fail if cached features are missing or stale")

    def run(self, args):
        from ..reallife import run
        if args.model not in bundle_names():
            from contextlib import closing
            from ..adapters.external import load_external
            from ..reallife.run import run_external
            if args.no_extract:
                raise SystemExit("External models require audio inference. Omit --no-extract.")
            store = _store(args)
            try:
                with closing(load_external(args.model)) as adapter:
                    for slug in _recordings(store, args.target):
                        doc = run_external(store, slug, adapter, progress=WORK.progress)
                        print(f"{slug}: {len(doc['events'])} events")
            except (OSError, RuntimeError, ValueError) as exc:
                raise SystemExit(str(exc)) from exc
            return
        store, det = _store(args), _detector(args.model)
        for slug in _recordings(store, args.target):
            try:
                doc = run(store, slug, det, args.model, extract=not args.no_extract,
                          progress=WORK.progress if WORK.on else None)
            except (OSError, RuntimeError, ValueError) as exc:
                raise SystemExit(f"Cannot analyse {slug}: {exc}") from exc
            print(f"{slug}: " + ", ".join(f"{s} {len(e)} alerts" for s, e in doc["episodes"].items()), flush=True)


@command
class RealLifeEval(Command):
    path = ("real-life", "eval")
    working = "Scoring"
    help = "Measure event recall and alert precision against your labels"
    description = ("Score the alerts saved by 'rsed real-life run' or 'rsed real-life board'.\n"
                   "Label events and judge alerts in 'rsed review real-life' first.")
    examples = ("real-life eval --out results/evaluation", "real-life eval --source board")

    def add_arguments(self, p):
        _model_args(p)
        p.add_argument("--source", default="pc", choices=["pc", "board"], help="Results to score (default: %(default)s)")
        p.add_argument("--out", type=Path, default=None,
                       metavar="DIR", help="Write results.json here (default: "
                       "<workspace>/benchmarks/<model>[_board])")

    def run(self, args):
        from ..detector import bundle_path
        from ..reallife.board import board_model
        from ..reallife.evaluate import evaluate, summary, write
        ev = bundle_path(args.model) / "evaluation.json"
        fa = json.loads(ev.read_text(encoding="utf-8"))["false_alarms_per_hour"] if ev.exists() else None
        name = board_model(args.model) if args.source == "board" else args.model
        store = _store(args)
        res = evaluate(store, name, fa)
        if not res["recordings"]:
            raise SystemExit("No labeled runs to score. Run a recording and label it in 'rsed review real-life'.")
        write(res, args.out or store.benchmarks / name)
        print(summary(res))


@command
class RealLifeVerdicts(Command):
    path = ("real-life", "verdicts")
    working = "Comparing"
    help = "Compare manual alert judgments with those inferred from labels"
    examples = (f"real-life verdicts --models {DEFAULT_BUNDLE} tyto_3.6",)

    def add_arguments(self, p):
        _model_args(p, many=True)
        p.add_argument("--out", type=Path, metavar="FILE",
                       help="Write comparison JSON (default: <workspace>/benchmarks/auto_verdicts.json)")

    def run(self, args):
        from ..reallife.verdicts import compare
        store = _store(args)
        res = compare(store, args.models)
        if not res or None in res:
            raise SystemExit("No shared labeled runs. Use --models to select detectors you ran on the same recordings.")
        out = args.out or store.benchmarks / "auto_verdicts.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1) + "\n")
        print(json.dumps(res, indent=1))


@command
class RealLifeVideo(Command):
    path = ("real-life", "video")
    working = "Matching videos"
    help = "Align a video with a recording for playback in the review app"
    description = ("Match videos to recordings by their sound. A video with the same name comes first.\n"
                   "The review page does this without a command for a video with the same name.\n"
                   "Requires FFmpeg.")
    examples = ("real-life video clip", "real-life video --folder ~/Videos")

    def add_arguments(self, p):
        p.add_argument("target", nargs="?", default="all", metavar="TARGET",
                       help="Recording ID from 'prepare' (default: all)")
        p.add_argument("--redo", action="store_true", help="Replace existing aligned videos")
        p.add_argument("--folder", type=Path, metavar="DIR",
                       help="Folder with the videos (default: the folder of each original audio file)")
        p.add_argument("--min-corr", type=float, default=None, help="Minimum correlation for accepting a match")
        _store_arg(p)

    def run(self, args):
        from ..reallife.video import MIN_CORR, FFmpeg, VideoAttacher
        store = _store(args)
        names = _recordings(store, args.target)
        try:
            ffmpeg = FFmpeg()
        except FileNotFoundError as exc:
            raise SystemExit(str(exc)) from exc
        VideoAttacher(store, ffmpeg, MIN_CORR if args.min_corr is None else args.min_corr, args.folder).attach_all(names, args.redo)


@command
class RealLifeSplit(Command):
    path = ("real-life", "split")
    working = "Working"
    help = "Compare isolated events with the original recording"
    examples = ("real-life split clip",)

    def add_arguments(self, p):
        p.add_argument("slug", metavar="ID", help="Prepared recording with labeled events")
        _model_args(p)

    def run(self, args):
        from ..reallife.split import split_events
        store = _store(args)
        _recordings(store, args.slug)
        if not store.model_file(args.slug, args.model).is_file() or not (store.labels_of(args.slug) or {}).get("events"):
            raise SystemExit("Run this detector on the recording and label events in 'rsed review real-life' first.")
        s = split_events(store, args.slug, _detector(args.model), args.model)
        for k, v in s["recall"].items():
            print(f"{k:28s} {v}/{s['events']}")


@command
class RealLifeBoard(Command):
    path = ("real-life", "board")
    working = "Running on the ESP32"
    help = "Replay recordings on an ESP32-S3 and compare with the PC"
    description = ("Install the same detector with 'rsed board install' and connect the board over USB.\n"
                   "Run 'rsed real-life run' first to cache PC features for comparison.")
    examples = ("real-life run clip", "real-life board clip --port COM8",
                "real-life board all --summary results/replay.json")

    def add_arguments(self, p):
        p.add_argument("target", metavar="TARGET", help="Recording ID from 'prepare' or 'all'")
        _model_args(p, external=True)
        port_arg(p)
        p.add_argument("--summary", type=Path, default=None,
                       metavar="FILE", help="Replay JSON for target 'all' (default: "
                       "<workspace>/benchmarks/replay_<model>.json)")

    def run(self, args):
        from ..board import connect
        with board_errors(args), connect(args.port) as board:
            (self.replay if args.model in bundle_names() else self.waveform)(args, board)

    def waveform(self, args, board):
        from contextlib import closing
        from ..adapters.external import output_path
        from ..adapters.waveform_board import BoardWaveform
        from ..reallife.run import run_external
        store = _store(args)
        with closing(BoardWaveform(args.model, board)) as adapter:
            for slug in _recordings(store, args.target):
                doc = run_external(store, slug, adapter, out=output_path(store, slug, adapter.doc, "board"),
                                   progress=WORK.progress)
                perf = doc["performance"]
                print(f"{slug}: {len(doc['events'])} events, slowest window {perf['max_step_ms']:.1f} ms, "
                      f"INT8 differences {perf['output_errors']}", flush=True)

    def replay(self, args, board):
        from ..reallife.board import WrongFirmware, check_board, replay_summary, run_board
        store, det = _store(args), _detector(args.model)
        try:
            info = check_board(board, det)
        except WrongFirmware as exc:
            raise ValueError(f"The ESP32 runs another model. Run 'rsed board install {args.model}'.") from exc
        print(f"board: {info['detector']} with {info['model']}, arena {info.get('arena')}", flush=True)
        slugs = _recordings(store, args.target)
        docs = {}
        for n, slug in enumerate(slugs, 1):
            docs[slug] = run_board(store, slug, det, args.model, board, info=info, progress=WORK.progress)
            c = docs[slug]["board"]["comparison"]
            print(f"{n}/{len(slugs)} {slug}: {c['windows']} windows, features differ in {c['features_windows_differ']}, "
                  + ", ".join(f"{s}: vs PC {c[s]['vs_pc_fired_differ']} decisions / {c[s]['vs_pc_onsets_differ']} onsets"
                              for s in det.spec.sites), flush=True)
        total = replay_summary(docs, det, info)
        out = args.summary or store.benchmarks / f"replay_{args.model}.json"
        if args.target == "all":
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps({"total": total, "recordings": {s: d["board"] for s, d in docs.items()}}, indent=1) + "\n")
            print(f"wrote {out}")
        print(json.dumps(total, indent=1))


@command
class RealLifeCompare(Command):
    path = ("real-life", "compare")
    working = "Comparing"
    help = "Compare two saved detector runs or imported benchmarks"
    examples = ("real-life compare --list-runs", "real-life compare strix_3.8 strix_4.0 --profile hospital --within-5s",
                "real-life compare strix_4.0 strix_4.0_board --export")

    def add_arguments(self, p):
        p.add_argument("baseline", nargs="?")
        p.add_argument("candidate", nargs="?")
        p.add_argument("--profile", help="Shared profile ID, e.g. home or hospital")
        p.add_argument("--list-runs", action="store_true", help="List IDs and profile choices")
        p.add_argument("--imported", "--published", dest="published", action="store_true", help="Compare imported benchmarks in this workspace")
        p.add_argument("--agnostic", action="store_true", help="Accept any detected class")
        p.add_argument("--within-5s", action="store_true", help="Limit recall to five seconds from label onset")
        p.add_argument("--export", action="store_true", help="Write CSV and JSON beside the saved snapshot")
        p.add_argument("--json", action="store_true", help="Print the full comparison as JSON")
        _store_arg(p)

    def run(self, args):
        from collections import Counter
        from ..comparisons import history
        from ..comparisons.engine import Settings, compare, inventory, profiles
        from ..recordings.benchmarks import compare_shared, shared as imported_scores

        store = _store(args)
        files = dict(imported_scores(store)) if args.published else inventory(store)[0]

        def sites(name):
            if args.published:
                from ..recordings.benchmarks import unpack
                return list(unpack(files[name])["class_aware_any"])
            return profiles(store, files[name])

        if not files and args.published and not (args.list_runs and args.json):
            raise SystemExit("No imported benchmarks. Use 'rsed benchmark import FILE' first.")
        if args.list_runs:
            names = {name: sites(name) for name in sorted(files)}
            print(json.dumps(names) if args.json else "\n".join(f"{k}   {v}" for k, v in names.items()))
            return
        a, b = args.baseline, args.candidate
        if a == b or a not in files or b not in files:
            raise SystemExit("Choose two distinct runs from --list-runs.")
        shared = [s for s in sites(a) if s in sites(b)]
        profile = args.profile or ("home" if "home" in shared else next(iter(shared), None))
        if profile not in shared:
            raise SystemExit(f"Choose a shared profile from {shared}.")
        settings = Settings(a, b, profile, not args.agnostic, 5 if args.within_5s else None, args.published)
        try:
            data = (compare_shared(settings, [files[a], files[b]]) if args.published
                    else compare(store, settings, files=files))
            folder = history.save(store, data)
            exported = history.export(folder, data, {}) if args.export else None
        except (OSError, ValueError, KeyError) as exc:
            raise SystemExit(f"Cannot compare runs: {exc}") from exc
        if args.json:
            print(json.dumps(dict(data, folder=str(folder), export=str(exported) if exported else None)))
            return
        print(f"{a} → {b}   {profile or '—'}   {settings.metric}   {data.get('rule', '—')}")
        print(f"Scored {data.get('shared_count', len(data['scored']))}   A only {len(data['only_a'])}   B only {len(data['only_b'])}"
              f"   Excluded {len(data['excluded'])}")
        for message in data["warnings"] + list(set(data["excluded"].values()))[:4]:
            print(message)
        pair = data["metrics"]
        if pair:
            for name in ("recall", "precision", "f1"):
                delta = pair["delta"].get(name)
                values = [f"{pair[s][name]:.2%}" if pair[s][name] is not None else "—" for s in ("a", "b")]
                print(f"{name:10} {values[0]:>8} → {values[1]:>8}", f"{delta*100:+.2f} pp" if delta is not None else "—")
        for key, m in data["performance"].items():
            print(f"{key:24} {m['a']:.3f} → {m['b']:.3f}  {m['delta']:+.3f}")
        for key, count in Counter(row["kind"] for row in data["rows"]).items():
            print(f"{key:24} {count}")
        print(exported or folder)


@command
class RealLifeReport(Command):
    path = ("real-life", "report")
    working = "Writing the report"
    help = "Create an offline HTML report from saved detections"
    examples = ("real-life report clip --out clip.html", "real-life report clip --include-audio --lang vi",
                "real-life report clip --run model_strix_4.0_board.json")

    def add_arguments(self, p):
        p.add_argument("slug", metavar="ID", help="Prepared recording ID")
        source = p.add_mutually_exclusive_group()
        source.add_argument("--model", default=DEFAULT_BUNDLE, metavar="ID",
                            help="Include saved PC and ESP32 results for this detector (default: %(default)s)")
        source.add_argument("--run", help="One saved result filename, including an imported JSON result")
        p.add_argument("--out", type=Path, metavar="FILE", help="New .html file (default: workspace reports folder)")
        p.add_argument("--include-audio", action="store_true", help="Embed the full listening audio for recipients")
        p.add_argument("--lang", choices=["en", "vi"], default="en", help="Initial report language")
        _store_arg(p)

    def run(self, args):
        from ..recordings.report import export_report
        store = _store(args)
        _recordings(store, args.slug)
        try:
            path = export_report(store, args.slug, model=args.model, run=args.run, out=args.out,
                                 include_audio=args.include_audio, lang=args.lang)
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
            raise SystemExit(f"Cannot create report: {exc}") from exc
        print(path)
