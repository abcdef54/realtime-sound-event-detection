"""`rsed dcase ...`: DCASE 2020 Task 2 anomaly detection (embedding extraction + kNN normal-bank evaluation)."""
from __future__ import annotations

import itertools
from pathlib import Path

from .base import Command, add_extract_args, add_model_args, command, group, load_model

group("dcase", "DCASE 2020 Task 2 anomaly detection (kNN on embeddings)")


class _DcaseCommand(Command):
    """Options and embedding loading shared by `dcase extract` and `dcase eval`."""

    def add_arguments(self, p):
        from ..backends import BACKENDS
        p.add_argument("--root", default="data/dcase2020_task2")
        p.add_argument("--types", nargs="+", default=None, help="machine types (default: all six)")
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--max-rss-mb", type=float, default=2500)
        p.add_argument("--window-seconds", type=float, default=None,
                       help="device-style embeddings: windows of this length (~50%% overlap), mean over windows")
        p.add_argument("--backend", default="torch", choices=BACKENDS.names(),
                       help="with --window-seconds: torch = fp32 PyTorch, litert = exported int8 TFLite model")
        p.add_argument("--tflite", default=None,
                       help="int8 model (default exports/<model>_w<W>s_backbone_int8.tflite)")
        p.add_argument("--threads", type=int, default=4, help="LiteRT threads")
        add_model_args(p)
        add_extract_args(p)

    @staticmethod
    def source(args):
        from ..sources import ClipEmbeddings, LazyModel, WindowedEmbeddings
        common = dict(prefix="dcase", batch_size=args.batch_size, num_workers=args.workers,
                      progress=not args.no_progress, overwrite=args.overwrite)
        model = LazyModel(lambda: load_model(args))
        if args.window_seconds:
            return WindowedEmbeddings(args.model, model, args.cache_dir, window_seconds=args.window_seconds,
                                      backend=args.backend, tflite=args.tflite, threads=args.threads, **common)
        return ClipEmbeddings(args.model, model, args.cache_dir, **common)

    @staticmethod
    def iter_groups(args, src):
        """Yield (machine type, GroupData(clips, embedding table)) one type at a time."""
        from ..anomaly import GroupData
        from ..datasets.dcase2020t2 import DCASE2020T2Dataset
        from ..memguard import start_memory_guard
        start_memory_guard(args.max_rss_mb)
        ds = DCASE2020T2Dataset(args.root)
        for t in args.types or ds.groups:
            clips = ds.load_group(t)
            table = src.table(t, ds.to_items(clips), ds.clip_seconds(clips), label_names=["normal", "anomaly"],
                              extra_meta={"dataset": ds.title, "machine_type": t})
            if table.meta.get("load_errors"):
                raise SystemExit(f"{len(table.meta['load_errors'])} files failed to load for {t}; "
                                 "refusing to build a normal bank from silence")
            yield t, GroupData(clips, table)


@command
class DcaseExtract(_DcaseCommand):
    path = ("dcase", "extract")
    help = "extract + cache embeddings per machine type"

    def run(self, args):
        for t, g in self.iter_groups(args, self.source(args)):
            print(f"{t}: {len(g.clips)} clips -> embeddings {g.table.embeddings.shape}, clf1 {g.table.clf1.shape}")


@command
class DcaseEval(_DcaseCommand):
    path = ("dcase", "eval")
    help = "kNN normal-bank anomaly detection, AUC/pAUC per machine ID"

    def add_arguments(self, p):
        from ..anomaly import FEATURES, NORMALIZATIONS, SCOPES
        super().add_arguments(p)
        p.add_argument("--features", nargs="+", default=["hear"], choices=FEATURES.names())
        p.add_argument("--norm", nargs="+", default=["zscore_l2"], choices=list(NORMALIZATIONS))
        p.add_argument("--k", nargs="+", type=int, default=[5])
        p.add_argument("--scope", nargs="+", default=["id"], choices=list(SCOPES),
                       help="one normal bank per machine ID (default), per machine type, or one shared bank")
        p.add_argument("--threshold-percentile", type=float, default=90.0)
        p.add_argument("--save-banks", action="store_true", help="save the first config's normal banks (.npz)")
        p.add_argument("--out-dir", default=None)

    def run(self, args):
        from ..anomaly import AnomalyConfig, AnomalyEvaluator
        src = self.source(args)
        data = dict(self.iter_groups(args, src))
        grid = [AnomalyConfig(*c) for c in itertools.product(args.features, args.norm, args.k, args.scope)]
        wtag = src.tag
        out_dir = Path(args.out_dir or f"results/dcase_knn_{args.model}{wtag}")

        def save_bank(ci, machine_type, mid, bank):
            if ci == 0:
                bank.meta |= {"model": args.model, "features": grid[0].features, "machine_type": machine_type,
                              "machine_id": mid, "scope": grid[0].scope}
                bank.save(out_dir / "normal_banks" / f"{machine_type}_id{mid}.npz")

        ev = AnomalyEvaluator(data, threshold_percentile=args.threshold_percentile)
        res = ev.run(grid, args.model, on_scorer=save_bank if args.save_banks else None)
        self.print_report(args, grid, wtag, res, list(data))
        js, cs = res.write(out_dir)
        print(f"\nwrote {js}, {cs}" + (f", normal banks in {out_dir / 'normal_banks'}" if args.save_banks else ""))

    @staticmethod
    def print_report(args, grid, wtag, res, types):
        g0 = grid[0]
        print(f"\nDCASE 2020 T2 dev | model={args.model}{wtag or ' (10 s clip, fp32)'} | features={g0.features} "
              f"norm={g0.norm} k={g0.k} bank={g0.scope} | "
              f"threshold = P{args.threshold_percentile:g} of leave-one-out bank scores")
        print(f"{'machine':<12}{'id':>4}{'AUC':>8}{'pAUC':>8}{'prec':>7}{'rec':>7}{'F1':>7}{'FAR':>7}{'bank':>6}")
        for t, v in res.primary.items():
            for mid, m in v["ids"].items():
                print(f"{t:<12}{mid:>4}{m['auc']:8.3f}{m['pauc']:8.3f}{m['precision']:7.2f}{m['recall']:7.2f}"
                      f"{m['f1']:7.2f}{m['false_alarm_rate']:7.2f}{m['bank_size']:6d}")
            print(f"{t + ' (mean)':<16}{v['auc']:8.3f}{v['pauc']:8.3f}{'':14}{v['f1']:7.2f}")
        if len(grid) > 1:
            print("\nconfig sweep (mean over machine types; AUC / pAUC):")
            print(f"{'features':<10}{'norm':<11}{'k':>3} {'bank':<5}{'AUC':>7}{'pAUC':>7}  " +
                  " ".join(f"{t[:8]:>13}" for t in types))
            for s in sorted(res.summary, key=lambda s: -s["mean"]["auc"]):
                print(f"{s['features']:<10}{s['norm']:<11}{s['k']:>3} {s['scope']:<5}{s['mean']['auc']:7.3f}"
                      f"{s['mean']['pauc']:7.3f}  " + " ".join(f"{v['auc']:.3f}/{v['pauc']:.3f}".rjust(13)
                                                             for v in s["per_type"].values()))
