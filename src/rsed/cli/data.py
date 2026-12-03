"""`rsed data ...`: the source datasets.

    rsed data download [sins | fsd50k | esc50 | all]   # resumable download into ./data
    rsed data verify [--wait]                   # check the downloads (IDs, headers of the hazard clips)
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group

group("data", "download and verify the source datasets (SINS Node 1, FSD50K, ESC-50)")


@command
class DataDownload(Command):
    path = ("data", "download")
    help = "download SINS Node 1, FSD50K and / or ESC-50 (SINS and FSD50K resume from completed ranges)"

    def add_arguments(self, p):
        p.add_argument("dataset", choices=("sins", "fsd50k", "esc50", "all"), nargs="?", default="all")
        p.add_argument("--data-root", type=Path, default=Path("data"))

    def run(self, args):
        from ..datasets import esc50
        from ..datasets.fetch.download import download
        if args.dataset in ("esc50", "all"):
            esc50.download(args.data_root)
        if args.dataset != "esc50":
            download(args.dataset, args.data_root)


@command
class DataVerify(Command):
    path = ("data", "verify")
    help = "verify the downloaded SINS Node 1 and FSD50K data"

    def add_arguments(self, p):
        p.add_argument("--data-root", type=Path, default=Path("data"))
        p.add_argument("--wait", action="store_true", help="wait for both download manifests")

    def run(self, args):
        from ..datasets.fetch.verify import verify_datasets
        verify_datasets(args.data_root, args.wait)
