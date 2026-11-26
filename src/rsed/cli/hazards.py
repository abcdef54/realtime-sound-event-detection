"""`rsed hazards ...`: the labelled hazards of branch A and their example clips.

    rsed hazards list                      # hazards, tiers, AudioSet classes, enabled flags
    rsed hazards select                    # pick example clips (FSD50K / ESC-50 / AOB) -> results/hazards/events.csv
    rsed hazards exclude-list              # FSD50K clips with hazard labels, to keep out of branch-B training
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group

group("hazards", "labelled hazards (branch A): configuration and example clips")


@command
class HazardsList(Command):
    path = ("hazards", "list")
    help = "show the hazard configuration"

    def run(self, args):
        from ..hazards import HAZARDS
        print("| hazard | tier | enabled | AudioSet classes | optional (chosen on tune) | context-gated |")
        print("|---|---|---|---|---|---|")
        for h in HAZARDS:
            gated = [n for i, n in h.audioset + h.audioset_optional if i in h.context_gated]
            print(f"| {h.key} | {h.tier} | {'yes' if h.enabled else 'no'} | "
                  + "; ".join(f"{n} ({i})" for i, n in h.audioset) + " | "
                  + "; ".join(f"{n} ({i})" for i, n in h.audioset_optional) + f" | {'; '.join(gated)} |")


@command
class HazardsSelect(Command):
    path = ("hazards", "select")
    help = "pick isolated example clips of every enabled hazard (tune / test split, Freesound de-duplication)"

    def add_arguments(self, p):
        p.add_argument("--fsd50k-root", default="data/fsd50k")
        p.add_argument("--esc50-root", default="data/ESC-50-master")
        p.add_argument("--aob-root", default="data/aob")
        p.add_argument("--out", default="results/hazards/events.csv")

    def run(self, args):
        from ..hazard_data import select_events, summary_table, write_events
        events, dropped = select_events(args.fsd50k_root, args.esc50_root, args.aob_root)
        out = write_events(events, args.out)
        table = summary_table(events)
        print(table)
        print(f"\ndropped: {dropped}")
        Path(out).with_suffix(".md").write_text(f"# Hazard example clips\n\n{table}\n\nDropped: {dropped}\n")
        print(f"wrote {out} ({len(events)} events) and {Path(out).with_suffix('.md')}")


@command
class HazardsExcludeList(Command):
    path = ("hazards", "exclude-list")
    help = "FSD50K clips carrying hazard-related labels (keep them out of the training of the unlabelled head)"

    def add_arguments(self, p):
        p.add_argument("--fsd50k-root", default="data/fsd50k")
        p.add_argument("--out", default="results/hazards/fsd50k_exclude_from_unlabelled_training.csv")

    def run(self, args):
        from ..hazard_data import write_exclude_list
        r = write_exclude_list(args.fsd50k_root, args.out)
        print(f"labels: {', '.join(r['labels'])}")
        print(f"{r['clips']} clips -> {args.out}")


@command
class HazardsExtract(Command):
    path = ("hazards", "extract")
    help = "render event mixtures and background streams per condition and cache the tagger logits"

    def add_arguments(self, p):
        from ..hazard_mix import CONDITIONS
        from ..taggers import tagger_names
        p.add_argument("--taggers", nargs="+", default=["mn02", "mn04"], choices=tagger_names())
        p.add_argument("--conditions", nargs="+", default=list(CONDITIONS), choices=list(CONDITIONS))
        p.add_argument("--splits", nargs="+", default=["tune", "test"], choices=["tune", "test"])
        p.add_argument("--kinds", nargs="+", default=["mix", "stream"], choices=["mix", "stream"])
        p.add_argument("--events", default="results/hazards/events.csv", help="from `rsed hazards select`")
        p.add_argument("--asc-root", default="data/tut_asc2016")
        p.add_argument("--sins-root", default="data/sins")
        p.add_argument("--sins-stride", type=int, default=6, help="every n-th SINS minute (6 -> ~11 h tune, ~14 h test)")
        p.add_argument("--fsd50k-root", default="data/fsd50k")
        p.add_argument("--esc50-root", default="data/ESC-50-master")
        p.add_argument("--aob-root", default="data/aob")
        p.add_argument("--window-seconds", type=float, default=1.0)
        p.add_argument("--hop-seconds", type=float, default=0.5)
        p.add_argument("--limit", type=int, default=None, help="only the first n rows of each set (smoke test)")
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--device", default="auto")
        p.add_argument("--checkpoint-dir", default=None)
        p.add_argument("--batch-size", type=int, default=16)
        p.add_argument("--max-windows", type=int, default=256)
        p.add_argument("--workers", type=int, default=6)
        p.add_argument("--max-rss-mb", type=float, default=3000)
        p.add_argument("--overwrite", action="store_true")
        p.add_argument("--no-progress", action="store_true")
        p.add_argument("--int8", action="store_true",
                       help="run the exported int8 AudioSet models (exports/<model>_w<W>s_audioset_int8.tflite) on CPU "
                            "instead of the PyTorch fp32 models; cached as <model>-int8")
        p.add_argument("--export-dir", default="exports")

    def run(self, args):
        from ..config import MODEL_SPECS
        from ..hazard_data import read_events
        from ..hazard_mix import (CONDITIONS, asc_backgrounds, build_mixtures, build_streams, cache_matches,
                                  extract, extract_int8, file_sha256, int8_model_path, sins_backgrounds)
        from ..memguard import start_memory_guard
        from ..taggers import load_tagger
        start_memory_guard(args.max_rss_mb)
        events = read_events(args.events)
        roots = {"fsd50k": args.fsd50k_root, "esc50": args.esc50_root, "aob": args.aob_root}
        by_source: dict[str, list[tuple[str, str]]] = {}  # source -> [(condition, bandwidth)]
        for cond in args.conditions:
            source, bw = CONDITIONS[cond]
            by_source.setdefault(source, []).append((cond, bw))
        taggers = {}
        for source, conds in by_source.items():
            for split in args.splits:
                bgs = (asc_backgrounds(args.asc_root, split) if source == "asc"
                       else sins_backgrounds(args.sins_root, split, args.sins_stride))
                for kind in args.kinds:
                    rows = build_mixtures(events, bgs, split, source) if kind == "mix" else build_streams(bgs, split, source)
                    rows = rows[:args.limit] if args.limit else rows
                    suffix = f"_n{args.limit}" if args.limit else ""
                    tag = (lambda n: f"{n}-int8") if args.int8 else (lambda n: n)
                    sha = {n: (file_sha256(int8_model_path(n, args.window_seconds, args.export_dir)) if args.int8
                               else MODEL_SPECS[n].sha256) for n in args.taggers}
                    paths = {(name, bw): Path(args.cache_dir) / (f"hazards_{tag(name)}_{cond}_{split}_{kind}_w{args.window_seconds:g}"
                                                                f"_h{args.hop_seconds:g}{suffix}.npz")
                             for name in args.taggers for cond, bw in conds}
                    todo = [(name, bw) for (name, bw), path in paths.items() if args.overwrite or not cache_matches(
                        path, tag(name), sha[name], rows, args.window_seconds, args.hop_seconds, bw)]
                    if not todo:
                        print(f"cached: {source}/{split}/{kind}")
                        continue
                    names = sorted({n for n, _ in todo})
                    bws = [bw for _, bw in conds if any(b == bw for _, b in todo)]
                    meta = {"source": source, "split": split, "kind": kind}
                    if args.int8:
                        hws = extract_int8({n: str(int8_model_path(n, args.window_seconds, args.export_dir)) for n in names},
                                           rows, roots, bandwidths=bws, window_seconds=args.window_seconds,
                                           hop_seconds=args.hop_seconds, num_workers=args.workers,
                                           progress=not args.no_progress, extra_meta=meta)
                        hws = {(n.removesuffix("-int8"), bw): hw for (n, bw), hw in hws.items()}
                    else:
                        for name in names:
                            if name not in taggers:
                                taggers[name] = load_tagger(name, args.device, args.checkpoint_dir, "fp32")
                        hws = extract([taggers[n] for n in names], rows, roots, bandwidths=bws,
                                      window_seconds=args.window_seconds, hop_seconds=args.hop_seconds,
                                      batch_size=args.batch_size, max_windows=args.max_windows,
                                      num_workers=args.workers, progress=not args.no_progress, extra_meta=meta)
                    for (name, bw), hw in hws.items():
                        cond = next(c for c, b in conds if b == bw)
                        hw.meta["condition"] = cond
                        hw.save(paths[(name, bw)])
                        print(f"Saved {len(hw.row)} windows of {len(rows)} rows -> {paths[(name, bw)]} "
                              f"({hw.meta['extract_seconds']} s)")
                    errs = next(iter(hws.values())).meta.get("errors")
                    if errs:
                        print(f"WARNING: {len(errs)} rows failed to render: {list(errs.items())[:3]}")


@command
class HazardsEval(Command):
    path = ("hazards", "eval")
    help = "branch-A evaluation on the cached hazard windows: thresholds from tune streams, recall / FA per hour / P/R/F1"

    def add_arguments(self, p):
        from ..hazard_mix import CONDITIONS
        p.add_argument("--taggers", nargs="+", default=["mn02", "mn04", "mn02-int8", "mn04-int8"])
        p.add_argument("--conditions", nargs="+", default=list(CONDITIONS), choices=list(CONDITIONS))
        p.add_argument("--budgets", nargs="+", type=float, default=[0.5, 1.0, 3.0, 6.0, 12.0])
        p.add_argument("--shots", nargs="+", default=["one-shot", "n-shots", "fixed"],
                       choices=["one-shot", "n-shots", "fixed"])
        p.add_argument("--window-seconds", type=float, default=1.0)
        p.add_argument("--hop-seconds", type=float, default=None, help="default: half the window")
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--out", default="research/benchmark_results/labelled_hazards/report.md")

    def run(self, args):
        import json
        from ..hazard_eval import evaluate_condition, load_condition, report
        results = {}
        for tg in args.taggers:
            for cond in args.conditions:
                try:
                    data = load_condition(args.cache_dir, tg, cond, args.window_seconds,
                                          args.hop_seconds or args.window_seconds / 2)
                except FileNotFoundError as e:
                    print(f"skip {tg}/{cond}: {e}")
                    continue
                for shots in args.shots:
                    r = results[(tg, cond, shots)] = evaluate_condition(*data, budgets=args.budgets, shots=shots)
                    s = r["budgets"]["6" if 6.0 in args.budgets else f"{args.budgets[-1]:g}"]["system"]
                    print(f"{tg:<10} {cond:<9} {shots:<8} recall {s['recall_micro']:.1%}  FA/h {s['fa_per_hour']:.1f}",
                          flush=True)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report(results, args.budgets, "1" if 1.0 in args.budgets else f"{args.budgets[0]:g}") + "\n")
        js = Path("results/hazards/eval.json")
        js.write_text(json.dumps({f"{t}/{c}/{s}": r for (t, c, s), r in results.items()}, indent=1, default=float))
        print(f"wrote {out} and {js}")
