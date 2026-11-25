"""`rsed aob ...`: label mapping and zero-shot AudioSet-head evaluation on Dataset-AOB."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .base import Command, add_extract_args, add_model_args, command, group, load_model

group("aob", "Dataset-AOB commands")


@command
class AobMapping(Command):
    path = ("aob", "mapping")
    help = "print the AudioSet -> AOB label mapping"

    def add_arguments(self, p):
        p.add_argument("-v", "--verbose", action="store_true")

    def run(self, args):
        from ..datasets import aob
        from ..evaluation.aob_mapping import AOB_TO_AUDIOSET
        from ..evaluation.esc50_mapping import validate_mapping
        validate_mapping(list(aob.CLASSES), AOB_TO_AUDIOSET)
        for m in AOB_TO_AUDIOSET:
            print(f"{m.esc50:<18} {m.tier:<9} " + (", ".join(f"{n} [{i}]" for i, n in m.audioset)))
            if args.verbose:
                if m.note:
                    print(f"{'':28}note: {m.note}")
                for n, why in m.rejected:
                    print(f"{'':28}rejected '{n}': {why}")


@command
class AobEval(Command):
    path = ("aob", "eval")
    help = "zero-shot evaluation of the AudioSet head on Dataset-AOB"

    def add_arguments(self, p):
        p.add_argument("--root", default="data/aob")
        p.add_argument("--split", default="dev", choices=["dev", "eval", "all"])
        p.add_argument("--clip-seconds", type=float, default=4.0, help="pad/truncate every clip to this length")
        p.add_argument("--window-seconds", type=float, default=None,
                       help="sliding windows of this length inside the clip (~50%% overlap), max over windows")
        p.add_argument("--cache", default=None)
        p.add_argument("--out-dir", default=None)
        p.add_argument("--max-rss-mb", type=float, default=2500)
        add_model_args(p)
        add_extract_args(p)

    @staticmethod
    def _table(args, ds, model):
        from ..embeddings import EmbeddingTable, extract_cached, extract_windowed_logits
        items = ds.items()
        if args.window_seconds:
            # sliding windows inside the padded clip, max over windows (no cache: cheap to recompute)
            logits = extract_windowed_logits(model, items, clip_seconds=args.clip_seconds,
                                             window_seconds=args.window_seconds, batch_size=args.batch_size,
                                             num_workers=args.workers, progress=not args.no_progress)
            z = np.zeros((len(items), 0), np.float32)
            return EmbeddingTable(z, logits, z, np.array([it.key for it in items]),
                                  np.array([it.label for it in items]), np.array([it.fold for it in items]),
                                  ds.label_names, {"model": args.model, "window_seconds": args.window_seconds,
                                                   "clip_seconds": args.clip_seconds,
                                                   "aggregation": "max over windows"})
        cache = Path(args.cache or f"cache/aob_{args.model}_{args.split}_c{args.clip_seconds:g}s.npz")
        return extract_cached(model, items, cache, overwrite=args.overwrite, batch_size=args.batch_size,
                              num_workers=args.workers, clip_seconds=args.clip_seconds, label_names=ds.label_names,
                              progress=not args.no_progress, extra_meta={"dataset": ds.title, "split": args.split})

    def run(self, args):
        from ..datasets.aob import AOBDataset
        from ..evaluation import TaggingEvaluator, write_report
        from ..memguard import start_memory_guard
        start_memory_guard(args.max_rss_mb)
        ds = AOBDataset(args.root, args.split, args.clip_seconds)
        clips = ds.clips()
        table = self._table(args, ds, load_model(args))
        assert table.keys.tolist() == [c.key for c in clips], "cache order does not match clip list"
        res = TaggingEvaluator.for_dataset(ds).run(table, ds.subsets(table))
        self.print_report(args, ds, res)
        wtag = f"_w{args.window_seconds:g}s" if args.window_seconds else ""
        out_dir = Path(args.out_dir or f"results/aob_{args.model}_{args.split}{wtag}")
        js, cs = write_report(res, out_dir, extra={"cache_meta": table.meta}, name="aob_audioset_head")
        print(f"\nwrote {js}\nwrote {cs}")

    @staticmethod
    def print_report(args, ds, res):
        fmt = lambda x: "  -  " if x is None else f"{x:.3f}"  # noqa: E731
        win_txt = (f", windows {args.window_seconds:g} s (~50% overlap, max over windows)"
                   if args.window_seconds else "")
        print(f"\nDataset-AOB split={args.split}  model={args.model}  clips={len(ds.clips())}  "
              f"input={args.clip_seconds:g} s (zero-pad / truncate){win_txt}")
        print(f"{'class':<18}{'tier':<9}{'n':>5}{'AP':>8}{'P':>8}{'R':>8}{'F1':>8}")
        for r in sorted(res["per_class"], key=lambda r: -(r["ap"] or 0)):
            star = " *" if r["class"] in ds.hazard_classes else ""
            print(f"{r['class']:<18}{r['tier']:<9}{r['n_clips']:>5}{fmt(r['ap']):>8}{fmt(r['precision']):>8}"
                  f"{fmt(r['recall']):>8}{fmt(r['f1']):>8}{star}")
        a = res["aggregate"]["all_supported"]
        print(f"mAP={fmt(a['mAP'])}  top-1 acc={fmt(a['top1_acc'])}  macro-F1={fmt(a['macro_f1'])}"
              "   (* = hazard class)")
        cm = res["confusion"]
        short = [n[:6] for n in cm["labels"]]
        print("\nconfusion (rows = true, cols = predicted):\n" + " " * 18 + "".join(f"{s:>7}" for s in short))
        for lab, row in zip(cm["labels"], cm["matrix"]):
            print(f"{lab:<18}" + "".join(f"{v:>7}" for v in row))
        print("\nbreakdown:")
        for k, v in res["breakdown"].items():
            print(f"  {k:<20} n={v['n_clips']:>5}  mAP={fmt(v['mAP'])}  top-1={fmt(v['top1_acc'])}")
