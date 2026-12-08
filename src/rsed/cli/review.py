"""`rsed review ...`: local listening / labelling apps (open the printed http://127.0.0.1 address).

    rsed review real-life                   # real-world recordings, labels and alert verdicts (port 8765)
    rsed review false-alarms --model strix_3.4 --port 8767   # a detector's dataset false alarms, cut out for listening
    rsed review training --hazard glass_break   # a hazard's FSD50K training clips: keep / hard negative / drop (8766)
    rsed review background                  # background clips that may hold a real hazard (port 8768)
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group

group("review", "local listening and labelling apps")


@command
class ReviewRecordings(Command):
    path = ("review", "real-life")
    help = "review app for prepared recordings: listen, see the detector's alerts, label events, judge alerts"

    def add_arguments(self, p):
        p.add_argument("--store", default="real_life", help="recording store under results/")
        p.add_argument("--port", type=int, default=8765)

    def run(self, args):
        from ..recordings import RecordingStore
        from ..review.server import RecordingsAPI, serve
        store = RecordingStore.named(args.store)
        serve("real_life", store.root, RecordingsAPI(store), args.port)


@command
class ReviewFalseAlarms(Command):
    path = ("review", "false-alarms")
    help = "the review app on a detector's false alarms cut from the dataset backgrounds (rsed build false-alarms)"

    def add_arguments(self, p):
        from ..detector import bundle_names
        p.add_argument("--model", default=bundle_names()[0], choices=bundle_names(), help="detector bundle")
        p.add_argument("--port", type=int, default=8767)

    def run(self, args):
        from ..build.false_alarms import store_name
        from ..recordings import RecordingStore
        from ..review.server import RecordingsAPI, serve
        store = RecordingStore.named(store_name(args.model))
        serve("real_life", store.root, RecordingsAPI(store), args.port)


@command
class ReviewTraining(Command):
    path = ("review", "training")
    help = "listen to a hazard's FSD50K training clips and sort them: the hazard, a hard negative, or drop"

    def add_arguments(self, p):
        from ..hazards import by_key
        p.add_argument("--hazard", required=True, choices=sorted(by_key()))
        p.add_argument("--data", type=Path, default=Path("results/training_audio_review"))
        p.add_argument("--port", type=int, default=8766)
        p.add_argument("--prepare", action="store_true", help="extract the clips again (MP3 + image + manifest)")

    def run(self, args):
        import json

        from ..review.server import serve
        from ..review.training_clips import ReviewCSVAPI, prepare, review_csv
        manifest = args.data / args.hazard / "manifest.json"
        if args.prepare or not manifest.exists():
            doc = prepare(args.hazard, args.data)
            print(f"wrote {manifest} ({len(doc['clips'])} clips)", flush=True)
        doc = json.loads(manifest.read_text())
        print(f"verdicts: {review_csv(args.hazard)}", flush=True)
        serve("training", args.data / args.hazard, ReviewCSVAPI(args.hazard, doc), args.port)


@command
class ReviewBackground(Command):
    path = ("review", "background")
    help = "listen to suspected background clips and mark the hazards that are really in them"

    def add_arguments(self, p):
        p.add_argument("--data", type=Path, default=Path("results/background_review"), help="prepared clips")
        p.add_argument("--port", type=int, default=8768)

    def run(self, args):
        import json

        from ..review.background_clips import REVIEW_CSV, BackgroundReviewAPI
        from ..review.server import serve
        doc = json.loads((args.data / "manifest.json").read_text())
        print(f"verdicts: {REVIEW_CSV}", flush=True)
        serve("background", args.data, BackgroundReviewAPI(doc), args.port)
