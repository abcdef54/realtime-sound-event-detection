"""`rsed review ...`: local listening / labelling apps (open the printed http://127.0.0.1 address).

    rsed review real-life                   # real-world recordings, labels and alert verdicts (port 8765)
    rsed review false-alarms --model strix_3.2 --port 8767   # a detector's dataset false alarms, cut out for listening
"""
from __future__ import annotations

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
