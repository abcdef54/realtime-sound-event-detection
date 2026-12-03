"""`rsed review ...`: local listening / labelling apps (open the printed http://127.0.0.1 address).

    rsed review real-life                   # real-world recordings, labels and alert verdicts (port 8765)
    rsed review false-alarms --model strix_3.2 --port 8767   # a detector's dataset false alarms, cut out for listening
    rsed review training --prepare          # once: extract the training clips of scream / adult crying
    rsed review training                    # listen to them and mark noisy or mislabelled clips (port 8766)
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
        from ..reallife import RecordingStore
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
        from ..reallife import RecordingStore
        from ..review.server import RecordingsAPI, serve
        store = RecordingStore.named(store_name(args.model))
        serve("real_life", store.root, RecordingsAPI(store), args.port)


@command
class ReviewTraining(Command):
    path = ("review", "training")
    help = "listen to training clips and mark noisy or mislabelled ones"

    def add_arguments(self, p):
        p.add_argument("--data", type=Path, default=Path("results/training_audio_review"))
        p.add_argument("--verdicts", type=Path, default=Path("research/training_clip_review.json"))
        p.add_argument("--port", type=int, default=8766)
        p.add_argument("--prepare", action="store_true", help="extract the clips (FSD50K audio, MP3 + image) and exit")

    def run(self, args):
        from ..review.server import VerdictsAPI, serve
        if args.prepare:
            from ..review.training_clips import prepare
            items = prepare(args.data)
            print(f"wrote {args.data / 'manifest.json'} ({len(items)} clips)")
            return
        if not (args.data / "manifest.json").exists():
            raise SystemExit(f"{args.data / 'manifest.json'} is missing: run with --prepare first")
        serve("training", args.data, VerdictsAPI(args.verdicts), args.port)
