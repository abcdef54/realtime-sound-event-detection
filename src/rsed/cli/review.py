"""`rsed review ...`: local listening / labelling apps (open the printed http://127.0.0.1 address).

    rsed review real-life                   # real-world recordings, labels and alert verdicts (port 8765)
    rsed review false-alarms --model strix_3.5 --port 8767   # a detector's dataset false alarms, cut out for listening
    rsed review training --hazard glass_break   # a hazard's FSD50K training clips: keep / hard negative / drop (8766)
    rsed review background                  # background clips that may hold a real hazard (port 8768)
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group

group("review", "Open local web apps to listen, label and review alerts",
      "review real-life", "review real-life --port 9000", "review training --hazard glass_break")


def _port(p, default):
    p.add_argument("--port", type=int, default=default, help="Local web server port (default: %(default)s)")


@command
class ReviewRecordings(Command):
    path = ("review", "real-life")
    help = "Listen to recordings, label events and judge detector alerts"
    description = ("Review the output of 'rsed real-life prepare' and 'rsed real-life run'.\n"
                   "Open the printed address in a browser. Press Ctrl+C to stop the server.")
    examples = ("review real-life", "review real-life --store demo --port 9000")

    def add_arguments(self, p):
        p.add_argument("--store", default="real_life", metavar="NAME",
                       help="Recording folder under results/ (default: %(default)s)")
        _port(p, 8765)

    def run(self, args):
        from ..recordings import RecordingStore
        from ..review.server import RecordingsAPI, serve
        store = RecordingStore.named(args.store)
        serve("real_life", store.root, RecordingsAPI(store), args.port)


@command
class ReviewFalseAlarms(Command):
    path = ("review", "false-alarms")
    help = "Listen to clips created by 'rsed build false-alarms'"
    examples = ("review false-alarms --model strix_3.5",)

    def add_arguments(self, p):
        from ..detector import bundle_names
        names = bundle_names()
        p.add_argument("--model", default=names[0] if names else None, choices=names, metavar="ID",
                       help="Detector used to generate the clips (default: %(default)s)")
        _port(p, 8767)

    def run(self, args):
        from ..build.false_alarms import store_name
        from ..recordings import RecordingStore
        from ..review.server import RecordingsAPI, serve
        store = RecordingStore.named(store_name(args.model))
        serve("real_life", store.root, RecordingsAPI(store), args.port)


@command
class ReviewTraining(Command):
    path = ("review", "training")
    help = "Classify training clips as positives, hard negatives or exclusions"
    examples = ("review training --hazard glass_break",)

    def add_arguments(self, p):
        from ..hazards import by_key
        p.add_argument("--hazard", required=True, choices=sorted(by_key()), metavar="CLASS",
                       help="Sound class from 'rsed hazards list'")
        p.add_argument("--source", choices=("fsd50k", "glass-review", "glass-audit"), default="fsd50k",
                       help="Clip source (default: %(default)s). Both glass sources require glass_break")
        p.add_argument("--data", type=Path, default=Path("results/training_audio_review"),
                       help="Clip directory (default: %(default)s)")
        _port(p, 8766)
        p.add_argument("--prepare", action="store_true", help="Rebuild audio, images and manifest except for glass-audit")

    def run(self, args):
        import json

        from ..review.server import serve
        from ..review import REVIEWS
        from ..review.training_clips import ReviewCSVAPI, prepare, prepare_glass, review_csv
        if args.source == "glass-audit":
            from ..review.glass_audit import GlassAuditAPI
            directory = args.data / "glass_audit"
            manifest = directory / "manifest.json"
            if args.hazard != "glass_break":
                raise SystemExit("Glass audit requires --hazard glass_break")
            if args.prepare or not manifest.exists():
                raise SystemExit("Provide --data DIR containing glass_audit/manifest.json and omit --prepare.")
            api = GlassAuditAPI(json.loads(manifest.read_text()), args.data / "glass_labels")
            return serve("training", directory, api, args.port)
        candidates = args.source == "glass-review"
        if candidates and args.hazard != "glass_break":
            raise SystemExit("--source glass-review requires --hazard glass_break")
        directory = args.data / ("glass_candidates" if candidates else args.hazard)
        manifest = directory / "manifest.json"
        if args.prepare or not manifest.exists():
            doc = prepare_glass(directory) if candidates else prepare(args.hazard, args.data)
            print(f"wrote {manifest} ({len(doc['clips'])} clips)", flush=True)
        doc = json.loads(manifest.read_text())
        file = REVIEWS / "glass_candidates_review.csv" if candidates else review_csv(args.hazard)
        print(f"verdicts: {file}", flush=True)
        serve("training", directory, ReviewCSVAPI(args.hazard, doc, file), args.port)


@command
class ReviewBackground(Command):
    path = ("review", "background")
    help = "Check background clips for real sound events"
    examples = ("review background",)

    def add_arguments(self, p):
        p.add_argument("--data", type=Path, default=Path("results/background_review"),
                       help="Directory with manifest.json and clips (default: %(default)s)")
        _port(p, 8768)

    def run(self, args):
        import json

        from ..review.background_clips import REVIEW_CSV, BackgroundReviewAPI
        from ..review.server import serve
        doc = json.loads((args.data / "manifest.json").read_text())
        print(f"verdicts: {REVIEW_CSV}", flush=True)
        serve("background", args.data, BackgroundReviewAPI(doc), args.port)
