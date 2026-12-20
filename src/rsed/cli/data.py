"""`rsed data ...`: the source datasets.

    rsed data download [sins | fsd50k | esc50 | all]   # resumable download into ./data
    rsed data verify [--wait]                   # check the downloads (IDs, headers of the hazard clips)
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group

group("data", "Download and verify SINS, FSD50K and ESC-50 datasets",
      "data download esc50", "data download all", "data verify")


@command
class DataDownload(Command):
    path = ("data", "download")
    help = "Download one dataset or all three"
    description = ("Download SINS Node 1, FSD50K or ESC-50. SINS and FSD50K support resuming.\n"
                   "Choose esc50 for the ESP32-S3 firmware test clip.")
    examples = ("data download esc50", "data download sins --data-root data")

    def add_arguments(self, p):
        p.add_argument("dataset", choices=("sins", "fsd50k", "esc50", "all"), nargs="?", default="all",
                       help="Dataset to fetch (default: %(default)s)")
        p.add_argument("--data-root", type=Path, default=Path("data"), metavar="DIR",
                       help="Dataset directory (default: %(default)s)")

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
    help = "Verify downloaded SINS Node 1 and FSD50K files"
    examples = ("data verify",)

    def add_arguments(self, p):
        p.add_argument("--data-root", type=Path, default=Path("data"), metavar="DIR",
                       help="Dataset directory (default: %(default)s)")
        p.add_argument("--wait", action="store_true", help="Wait for both download manifests")

    def run(self, args):
        from ..datasets.fetch.verify import verify_datasets
        try:
            verify_datasets(args.data_root, args.wait)
        except FileNotFoundError as exc:
            raise SystemExit(f"{exc} in {args.data_root}. Run 'rsed data download' first.") from exc
        except (TimeoutError, ValueError) as exc:
            raise SystemExit(str(exc)) from exc
