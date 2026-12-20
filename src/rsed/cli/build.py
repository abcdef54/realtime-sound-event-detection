"""`rsed build ...`: a frozen detector from a recipe (rsed.build.recipe).

    rsed build recipes                              # the registered recipes
    rsed build export --recipe strix_3.5            # the int8 feature model (TensorFlow, .venv-export)
    rsed build mixtures                             # mixture lists of the crying, laughter and baby crying parts
    rsed build features --recipe strix_3.5          # int8 feature model over every window (TFLite Micro)
    rsed build features --recipe strix_3.5 --check  # re-extract a few rows per part, compare with the cache
    rsed build heads --recipe strix_3.5             # train (or reuse) the main, baby cry and adult crying heads
    rsed build freeze --recipe strix_3.5            # heads + calibration + relabelling + evaluation -> bundle
    rsed build false-alarms --recipe strix_3.5      # cut the bundle's background false alarms for listening
    rsed build c-header strix_4.0                   # the bundle as a C header for the board (rsed_c/core/models/)

The dataset parts themselves (cache/v6) are rendered by `rsed hazards extract`. `export` needs TensorFlow and
`features` needs tflite-micro: run them in the export environment,
    .venv-export/bin/python -m rsed build features --recipe strix_3.5
"""
from __future__ import annotations

import os

from .base import Command, command, group
from ..detector import DEFAULT_BUNDLE

group("build", "Train, calibrate and export detectors for PC and ESP32-S3",
      "build recipes", "build features --recipe strix_3.5 --check",
      f"build c-header {DEFAULT_BUNDLE}")


def _recipe_arg(p):
    from ..build.recipe import RECIPES
    p.add_argument("--recipe", required=True, choices=RECIPES.names(), metavar="NAME",
                   help="Training recipe from 'rsed build recipes' (%(choices)s)")


def _recipe(args):
    from ..build.recipe import RECIPES
    return RECIPES.get(args.recipe)


@command
class BuildRecipes(Command):
    path = ("build", "recipes")
    help = "List available training recipes"
    description = ("List recipes accepted by --recipe. Some releases have separate build scripts.\n"
                   "Use 'rsed detectors' to list installed detectors.")
    examples = ("build recipes",)

    def run(self, args):
        from ..build.recipe import RECIPES
        for name, r in RECIPES.items():
            print(f"{name:12s} {r.title} ({r.backbone}): {r.description}")


@command
class BuildExport(Command):
    path = ("build", "export")
    help = "Export an INT8 TFLite feature model and metadata with TensorFlow"
    examples = ("build export --recipe strix_3.5",)

    def add_arguments(self, p):
        _recipe_arg(p)
        from ..datasets import cochlscene
        p.add_argument("--cochl-root", default=cochlscene.ROOT, metavar="DIR",
                       help="CochlScene ZIP directory (default: %(default)s)")

    def run(self, args):
        from ..build.export import export
        model, meta = export(_recipe(args), args.cochl_root)
        print(f"wrote {model} and {meta}")


@command
class BuildMixtures(Command):
    path = ("build", "mixtures")
    help = "Prepare mixture lists for crying, laughter and baby cries"
    examples = ("build mixtures", "build mixtures --parts baby_train")

    def add_arguments(self, p):
        from ..build import data
        from ..datasets import cochlscene
        p.add_argument("--parts", nargs="+", default=list(data.CRYING_PARTS), choices=data.CRYING_PARTS,
                       metavar="PART", help="Choose from %(choices)s (default: all)")
        p.add_argument("--cochl-root", default=cochlscene.ROOT, metavar="DIR",
                       help="CochlScene ZIP directory (default: %(default)s)")

    def run(self, args):
        from ..build import mixtures
        mixtures.write(args.parts, args.cochl_root)


@command
class BuildFeatures(Command):
    path = ("build", "features")
    help = "Extract or verify cached INT8 features for a recipe"
    examples = ("build features --recipe strix_3.5", "build features --recipe strix_3.5 --check 20")

    def add_arguments(self, p):
        _recipe_arg(p)
        p.add_argument("--parts", nargs="+", metavar="PART", help="Limit extraction to named parts (default: all)")
        p.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1),
                       help="Worker processes (default: %(default)s)")
        p.add_argument("--check", type=int, nargs="?", const=40, default=None, metavar="ROWS",
                       help="Check the first ROWS of every cached part with TFLite Micro (default: %(const)s)")

    def run(self, args):
        from ..build import extract
        if args.check is not None:
            raise SystemExit(0 if extract.check(_recipe(args), args.check, args.workers) else 1)
        extract.extract(_recipe(args), args.parts, args.workers)


@command
class BuildHeads(Command):
    path = ("build", "heads")
    help = "Train classifiers and reuse unchanged ones from the cache"
    examples = ("build heads --recipe strix_3.5",)

    def add_arguments(self, p):
        _recipe_arg(p)
        p.add_argument("--retrain", action="store_true", help="Train even if the cached heads are up to date")

    def run(self, args):
        import json

        from ..build import data
        from ..build.heads import heads
        from ..detector.features import FeatureLayout
        r = _recipe(args)
        cache = data.FeatureCache(r.features_key, FeatureLayout.load(r.feature_metadata), r.window_features)
        _, report = heads(r, cache, args.retrain)
        print(json.dumps(report, indent=1))


@command
class BuildFreeze(Command):
    path = ("build", "freeze")
    help = "Calibrate a detector, save the bundle and evaluate it"
    examples = ("build freeze --recipe strix_3.5",)

    def add_arguments(self, p):
        _recipe_arg(p)
        p.add_argument("--retrain", action="store_true", help="Retrain the classifier heads")
        p.add_argument("--frozen", default=None, metavar="DATE", help="Date saved in the spec (default: today)")

    def run(self, args):
        from ..build.freeze import freeze
        out = freeze(_recipe(args), retrain=args.retrain, frozen=args.frozen)
        print(f"wrote {out}")


@command
class BuildFalseAlarms(Command):
    path = ("build", "false-alarms")
    help = "Cut background alerts into clips for 'rsed review false-alarms'"
    examples = ("build false-alarms --recipe strix_3.5", "review false-alarms --model strix_3.5")

    def add_arguments(self, p):
        _recipe_arg(p)

    def run(self, args):
        from ..build.false_alarms import cut
        from ..detector import Detector, bundle_path
        r = _recipe(args)
        summary = cut(r, Detector.load(bundle_path(r.name)))
        print(f"{len(summary)} false alarms cut")


@command
class BuildCHeader(Command):
    path = ("build", "c-header")
    help = "Generate ESP32-S3 detector headers in rsed_c/core/models/"
    examples = (f"build c-header {DEFAULT_BUNDLE}",)

    def add_arguments(self, p):
        from ..detector import bundle_names
        p.add_argument("bundles", nargs="+", choices=bundle_names(), metavar="ID",
                       help="One or more detector IDs from 'rsed detectors'")

    def run(self, args):
        from ..runtime.cdetector import write_header
        for b in args.bundles:
            print(f"wrote {write_header(b)}")
