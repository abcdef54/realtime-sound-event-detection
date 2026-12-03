"""`rsed data ...`: the source datasets.

    rsed data download [sins | fsd50k | all]    # resumable byte-range download into ./data
    rsed data verify [--wait]                   # check the downloads (IDs, headers of the hazard clips)
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group

group("data", "download and verify the source datasets (SINS Node 1, FSD50K)")


@command
class DataDownload(Command):
    path = ("data", "download")
    help = "download SINS Node 1 and / or FSD50K (resumes from completed ranges)"

    def add_arguments(self, p):
        p.add_argument("dataset", choices=("sins", "fsd50k", "all"), nargs="?", default="all")
        p.add_argument("--data-root", type=Path, default=Path("data"))

    def run(self, args):
        from ..datasets.fetch.download import download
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
