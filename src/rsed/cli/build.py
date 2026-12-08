"""`rsed build ...`: a frozen detector from a recipe (rsed.build.recipe).

    rsed build recipes                              # the registered recipes
    rsed build export --recipe strix_3.4            # the int8 feature model (TensorFlow, .venv-export)
    rsed build mixtures                             # mixture lists of the crying, laughter and baby crying parts
    rsed build features --recipe strix_3.4          # int8 feature model over every window (TFLite Micro)
    rsed build features --recipe strix_3.4 --check  # re-extract a few rows per part, compare with the cache
    rsed build heads --recipe strix_3.4             # train (or reuse) the main, baby cry and adult crying heads
    rsed build freeze --recipe strix_3.4            # heads + calibration + relabelling + evaluation -> bundle
    rsed build false-alarms --recipe strix_3.4      # cut the bundle's background false alarms for listening
    rsed build c-header strix_3.4                   # the bundle as a C header for the board (rsed_c/core/models/)

The dataset parts themselves (cache/v6) are rendered by `rsed hazards extract`. `export` needs TensorFlow and
`features` needs tflite-micro: run them in the export environment,
    .venv-export/bin/python -m rsed build features --recipe strix_3.4
"""
from __future__ import annotations

from .base import Command, command, group

group("build", "build frozen detectors from recipes (heads, calibration, evaluation, bundle)")


def _recipe_arg(p):
    from ..build.recipe import RECIPES
    p.add_argument("--recipe", required=True, choices=RECIPES.names())


def _recipe(args):
    from ..build.recipe import RECIPES
    return RECIPES.get(args.recipe)


@command
class BuildRecipes(Command):
    path = ("build", "recipes")
    help = "list the recipes"

    def run(self, args):
        from ..build.recipe import RECIPES
        for name, r in RECIPES.items():
            print(f"{name:12s} {r.title} ({r.backbone}): {r.description}")


@command
class BuildExport(Command):
    path = ("build", "export")
    help = "convert the recipe's int8 feature model (TFLite) and write its metadata (needs TensorFlow)"

    def add_arguments(self, p):
        _recipe_arg(p)
        from ..datasets import cochlscene
        p.add_argument("--cochl-root", default=cochlscene.ROOT, help="folder of the CochlScene ZIP volumes")

    def run(self, args):
        from ..build.export import export
        model, meta = export(_recipe(args), args.cochl_root)
        print(f"wrote {model} and {meta}")


@command
class BuildMixtures(Command):
    path = ("build", "mixtures")
    help = "write the mixture lists of the crying, laughter and baby crying parts and of the augmented parts"

    def add_arguments(self, p):
        from ..build import data
        from ..datasets import cochlscene
        p.add_argument("--parts", nargs="+", default=list(data.CRYING_PARTS), choices=data.ROW_PARTS)
        p.add_argument("--cochl-root", default=cochlscene.ROOT, help="folder of the CochlScene ZIP volumes")
        p.add_argument("--rir-banks", nargs="+",
                       help="the augmented parts: room impulse responses under data/rir/<bank> (several: all of them)")
        p.add_argument("--new-pools", action="store_true",
                       help="the augmented parts: draw the impulse responses and overlay clips again from the data")

    def run(self, args):
        from ..build import augmented, data, mixtures
        crying = [p for p in args.parts if p in data.CRYING_PARTS]
        aug = [p for p in args.parts if p in data.AUG_PARTS]
        if aug and not args.rir_banks:
            raise SystemExit(f"{', '.join(aug)}: --rir-banks is required")
        if crying:
            mixtures.write(crying, args.cochl_root)
        if aug:
            augmented.write(args.rir_banks, aug, args.cochl_root, new_pools=args.new_pools)


@command
class BuildRooms(Command):
    path = ("build", "rooms")
    help = "simulate a bank of hospital and home room impulse responses (pyroomacoustics) for the augmented parts"

    def add_arguments(self, p):
        p.add_argument("--bank", default="sim_rooms", help="written to data/rir/<bank>")
        p.add_argument("--per-type", type=int, default=80)

    def run(self, args):
        from ..hazards import augment, rooms
        n = rooms.build(augment.RIR_ROOT / args.bank, args.per_type)
        print(f"wrote {n} impulse responses to {augment.RIR_ROOT / args.bank}")


@command
class BuildFeatures(Command):
    path = ("build", "features")
    help = "run the recipe's int8 feature model over every window of the build parts (cached per part)"

    def add_arguments(self, p):
        _recipe_arg(p)
        p.add_argument("--parts", nargs="+", default=None, help="default: every build part")
        p.add_argument("--workers", type=int, default=12)
        p.add_argument("--check", type=int, nargs="?", const=40, default=None, metavar="ROWS",
                       help="instead: re-extract the first ROWS rows of every cached part and compare")

    def run(self, args):
        from ..build import extract
        if args.check is not None:
            raise SystemExit(0 if extract.check(_recipe(args), args.check, args.workers) else 1)
        extract.extract(_recipe(args), args.parts, args.workers)


@command
class BuildHeads(Command):
    path = ("build", "heads")
    help = "train the heads of a recipe (final and held-out); reused when nothing they depend on changed"

    def add_arguments(self, p):
        _recipe_arg(p)
        p.add_argument("--retrain", action="store_true", help="train even if the cached heads are up to date")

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
    help = "freeze a recipe into a detector bundle and write its dataset evaluation"

    def add_arguments(self, p):
        _recipe_arg(p)
        p.add_argument("--retrain", action="store_true", help="retrain the heads")
        p.add_argument("--frozen", default=None, help="freeze date written into the spec (default: today)")

    def run(self, args):
        from ..build.freeze import freeze
        out = freeze(_recipe(args), retrain=args.retrain, frozen=args.frozen)
        print(f"wrote {out}")


@command
class BuildFalseAlarms(Command):
    path = ("build", "false-alarms")
    help = "cut the frozen bundle's background false alarms out for listening (rsed review false-alarms)"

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
    help = "write a detector bundle as the C configuration header of the board's detector (rsed_c/core/models/)"

    def add_arguments(self, p):
        from ..detector import bundle_names
        p.add_argument("bundles", nargs="+", choices=bundle_names())

    def run(self, args):
        from ..runtime.cdetector import write_header
        for b in args.bundles:
            print(f"wrote {write_header(b)}")


@command
class BuildAblation(Command):
    path = ("build", "ablation")
    help = "rebuild a recipe's detector in the ways of an ablation study (its arms) over many budgets"

    def add_arguments(self, p):
        from ..build.ablation import BUDGETS_PER_DAY, STUDIES
        _recipe_arg(p)
        p.add_argument("--study", default="augmentation", choices=list(STUDIES),
                       help="; ".join(f"{s.name}: arms {', '.join(s.arms)}" for s in STUDIES.values()))
        p.add_argument("--arms", nargs="+", help="some of the study's arms (default: all)")
        p.add_argument("--budgets", nargs="+", type=int, default=list(BUDGETS_PER_DAY),
                       help="false alarms per 24 h calibration day, per hazard")
        p.add_argument("--max-rss-mb", type=float, default=9000,
                       help="abort above this resident memory (the largest arm needs about 3500 MB)")

    def run(self, args):
        from ..build import ablation
        study = ablation.STUDIES[args.study]
        ablation.run(study, _recipe(args), args.arms or list(study.arms), tuple(args.budgets), args.max_rss_mb)
