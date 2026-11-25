"""`rsed esc50 ...`: download, label mapping, embedding extraction, zero-shot AudioSet-head evaluation."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from .base import Command, add_extract_args, add_model_args, command, group, load_model

group("esc50", "ESC-50 dataset commands")


def _dataset(args):
    from ..datasets.esc50 import ESC50Dataset
    return ESC50Dataset(args.root, folds=args.folds, per_class=args.per_class)


@command
class Esc50Download(Command):
    path = ("esc50", "download")
    help = "download + extract ESC-50 (~650 MB)"

    def add_arguments(self, p):
        p.add_argument("--root", default="data")
        p.add_argument("--keep-zip", action="store_true")

    def run(self, args):
        from ..datasets import esc50
        esc50.download(args.root, keep_zip=args.keep_zip)


@command
class Esc50Mapping(Command):
    path = ("esc50", "mapping")
    help = "print the AudioSet -> ESC-50 label mapping"

    def add_arguments(self, p):
        p.add_argument("-v", "--verbose", action="store_true", help="show notes and rejected candidates")

    def run(self, args):
        from ..evaluation.esc50_mapping import ESC50_TO_AUDIOSET, validate_mapping
        validate_mapping()
        for m in ESC50_TO_AUDIOSET:
            labels = ", ".join(f"{n} [{i}]" for i, n in m.audioset) or "-"
            print(f"{m.esc50:<18} {m.tier:<12} {labels}")
            if args.verbose:
                if m.note:
                    print(f"{'':31}note: {m.note}")
                for n, why in m.rejected:
                    print(f"{'':31}rejected '{n}': {why}")


class _Esc50Clips(Command):
    """Options shared by `esc50 embed` and `esc50 eval`."""

    def add_arguments(self, p):
        p.add_argument("--root", default="data")
        p.add_argument("--folds", type=int, nargs="+", default=None, help="official folds to use (default all)")
        p.add_argument("--per-class", type=int, default=None, help="subset: first N clips per class per fold")
        add_model_args(p)
        add_extract_args(p)


@command
class Esc50Embed(_Esc50Clips):
    path = ("esc50", "embed")
    help = "extract ESC-50 embeddings + logits to .npz"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.add_argument("--out", default=None, help="default: cache/esc50_<model>_f<folds>[_pcN].npz")

    def run(self, args):
        from ..embeddings import extract_cached
        ds = _dataset(args)
        items, names = ds.items(), ds.label_names
        out = Path(args.out) if args.out else ds.default_cache(args.model)
        model = load_model(args)
        table = extract_cached(model, items, out, overwrite=args.overwrite, batch_size=args.batch_size,
                               num_workers=args.workers, clip_seconds=ds.clip_seconds, label_names=names,
                               progress=not args.no_progress, extra_meta={"dataset": ds.title})
        print(f"ESC-50: {len(table)} clips, embeddings {table.embeddings.shape} -> {out}")
        return table


@command
class Esc50Eval(_Esc50Clips):
    path = ("esc50", "eval")
    help = "evaluate the pretrained AudioSet head on ESC-50"

    def add_arguments(self, p):
        super().add_arguments(p)
        p.add_argument("--cache", default=None, help="reuse/create this embedding cache (.npz)")
        p.add_argument("--out-dir", default=None, help="default: results/<cache name>")
        p.set_defaults(out=None)

    @staticmethod
    def _from_cache(args, ds):
        """Evaluate an existing cache (possibly a superset, e.g. all folds): it must come from the
        requested model/precision and contain every requested clip; then restrict to those clips."""
        from ..embeddings import EmbeddingTable
        table = EmbeddingTable.load(args.cache)
        want_prec = "fp16-autocast" if args.precision == "fp16" else "fp32"
        if table.meta.get("model") != args.model or table.meta.get("precision") != want_prec:
            sys.exit(f"cache {args.cache} was built with model={table.meta.get('model')} "
                     f"precision={table.meta.get('precision')}, but --model {args.model} "
                     f"--precision {args.precision} was requested (use --overwrite to rebuild)")
        wanted = [it.key for it in ds.items()]
        pos = {k: i for i, k in enumerate(table.keys.tolist())}
        missing = [k for k in wanted if k not in pos]
        if missing:
            sys.exit(f"cache {args.cache} lacks {len(missing)} requested clips (e.g. {missing[0]}); "
                     "use --overwrite to rebuild it for this selection")
        sel = np.zeros(len(table), dtype=bool)
        sel[[pos[k] for k in wanted]] = True
        table = table.subset(sel)
        print(f"Using cached logits from {args.cache} ({len(table)} clips selected)", file=sys.stderr)
        return table

    def run(self, args):
        from ..evaluation import TaggingEvaluator, format_report, write_report
        ds = _dataset(args)
        if args.cache and Path(args.cache).exists() and not args.overwrite:
            table = self._from_cache(args, ds)
        else:
            if args.cache:
                args.out = args.cache
            table = Esc50Embed().run(args)
        res = TaggingEvaluator(table.label_names, ds.mapping).run(table)  # class names stored in the cache
        print(format_report(res))
        out_dir = Path(args.out_dir) if args.out_dir else Path("results") / Path(
            args.cache or ds.default_cache(args.model)).stem
        js, cs = write_report(res, out_dir, extra={"cache_meta": table.meta})
        print(f"\nwrote {js}\nwrote {cs}")
