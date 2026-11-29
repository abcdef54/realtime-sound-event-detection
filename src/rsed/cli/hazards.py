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
        p.add_argument("--splits", nargs="+", default=["tune", "test"], choices=["tune", "test", "val"],
                       help="val: CochlScene Val only")
        p.add_argument("--kinds", nargs="+", default=["mix", "stream"], choices=["mix", "stream"])
        p.add_argument("--events", default="results/hazards/events.csv", help="from `rsed hazards select`")
        p.add_argument("--asc-root", default="data/tut_asc2016")
        p.add_argument("--sins-root", default="data/sins")
        p.add_argument("--sins-stride", type=int, default=6, help="every n-th SINS minute (6 -> ~11 h tune, ~14 h test)")
        p.add_argument("--sins-first-hours", type=float, default=None,
                       help="only the first N contiguous hours of the SINS split (site-calibration experiments)")
        p.add_argument("--cache-suffix", default="", help="appended to cache names, e.g. _first24h")
        p.add_argument("--embeddings", action="store_true",
                       help="also store the fp32 backbone embeddings (blocks, clf1) of every window")
        p.add_argument("--repeats-tune", type=int, default=1,
                       help="mixtures per tune/val event (each at a random level and background), e.g. for training a head")
        p.add_argument("--cochl-root", default="/mnt/e/datasets/cochlscene")
        p.add_argument("--cochl-group", default="all", help="CochlScene scenes: all, or a group such as hospital_approx")
        p.add_argument("--fsd50k-root", default="data/fsd50k")
        p.add_argument("--esc50-root", default="data/ESC-50-master")
        p.add_argument("--aob-root", default="data/aob")
        p.add_argument("--window-seconds", type=float, default=1.0)
        p.add_argument("--hop-seconds", type=float, default=0.5)
        p.add_argument("--limit", type=int, default=None, help="only the first n rows of each set (smoke test)")
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--device", default="auto")
        p.add_argument("--checkpoint-dir", default=None)
        p.add_argument("--batch-size", type=int, default=8)
        p.add_argument("--max-windows", type=int, default=256)
        p.add_argument("--workers", type=int, default=8)
        p.add_argument("--max-rss-mb", type=float, default=3000)
        p.add_argument("--overwrite", action="store_true")
        p.add_argument("--no-progress", action="store_true")
        p.add_argument("--backends", nargs="+", default=["fp32", "int8"], choices=["fp32", "int8"],
                       help="fp32 = PyTorch models on the GPU; int8 = exported LiteRT models "
                            "(exports/<model>_w<W>s_audioset_int8.tflite) on CPU in the workers, cached as <model>-int8. "
                            "Both run on the same rendering in one pass")
        p.add_argument("--export-dir", default="exports")

    def run(self, args):
        from ..config import MODEL_SPECS
        from ..hazard_data import read_events
        from ..hazard_mix import (CONDITIONS, asc_backgrounds, build_mixtures, build_streams, cache_matches, cochl_backgrounds,
                                  extract, file_sha256, int8_model_path, sins_backgrounds)
        from ..memguard import start_memory_guard
        from ..taggers import load_tagger
        start_memory_guard(args.max_rss_mb)
        events = read_events(args.events)
        roots = {"fsd50k": args.fsd50k_root, "esc50": args.esc50_root, "aob": args.aob_root}
        by_source: dict[str, list[tuple[str, str]]] = {}  # source -> [(condition, bandwidth)]
        for cond in args.conditions:
            source, bw = CONDITIONS[cond]
            by_source.setdefault(source, []).append((cond, bw))
        tflite = {n: int8_model_path(n, args.window_seconds, args.export_dir) for n in args.taggers}
        # (cache tag, model name, backend, checkpoint hash)
        variants = [(n, n, "fp32", MODEL_SPECS[n].sha256) for n in args.taggers if "fp32" in args.backends]
        variants += [(f"{n}-int8", n, "int8", file_sha256(tflite[n])) for n in args.taggers if "int8" in args.backends]
        taggers = {}
        suffix = (f"_n{args.limit}" if args.limit else "") + args.cache_suffix
        for source, conds in by_source.items():
            for split in args.splits:
                if split == "val" and source != "cochl":
                    raise SystemExit("--splits val exists for CochlScene conditions only")
                bgs = (asc_backgrounds(args.asc_root, split) if source == "asc"
                       else cochl_backgrounds(args.cochl_root, split, args.cochl_group) if source == "cochl"
                       else sins_backgrounds(args.sins_root, split, args.sins_stride, args.sins_first_hours))
                for kind in args.kinds:
                    rows = (build_mixtures(events, bgs, split, source, repeats_tune=args.repeats_tune) if kind == "mix"
                            else build_streams(bgs, split, source))
                    rows = rows[:args.limit] if args.limit else rows
                    paths = {(tag, bw): Path(args.cache_dir) / (f"hazards_{tag}_{cond}_{split}_{kind}_w{args.window_seconds:g}"
                                                               f"_h{args.hop_seconds:g}{suffix}.npz")
                             for tag, *_ in variants for cond, bw in conds}
                    todo = [(tag, name, backend, bw) for tag, name, backend, sha in variants for cond, bw in conds
                            if args.overwrite or not cache_matches(paths[(tag, bw)], tag, sha, rows, args.window_seconds,
                                                                   args.hop_seconds, bw)]
                    if not todo:
                        print(f"cached: {source}/{split}/{kind}")
                        continue
                    bws = [bw for _, bw in conds if any(b == bw for *_, b in todo)]
                    fp32_names = sorted({name for _, name, backend, _ in todo if backend == "fp32"})
                    int8_names = sorted({name for _, name, backend, _ in todo if backend == "int8"})
                    for name in fp32_names:
                        if name not in taggers:
                            taggers[name] = load_tagger(name, args.device, args.checkpoint_dir, "fp32")
                    hws = extract([taggers[n] for n in fp32_names], rows, roots, bandwidths=bws,
                                  int8_models={n: str(tflite[n]) for n in int8_names},
                                  window_seconds=args.window_seconds, hop_seconds=args.hop_seconds,
                                  batch_size=args.batch_size, max_windows=args.max_windows, num_workers=args.workers,
                                  progress=not args.no_progress, extra_meta={"source": source, "split": split, "kind": kind},
                                  embeddings=args.embeddings)
                    for (tag, bw), hw in hws.items():
                        if (tag, bw) not in paths:
                            continue
                        hw.meta["condition"] = next(c for c, b in conds if b == bw)
                        hw.save(paths[(tag, bw)])
                        print(f"Saved {len(hw.row)} windows of {len(rows)} rows -> {paths[(tag, bw)]} "
                              f"({hw.meta['extract_seconds']} s)", flush=True)
                    errs = next(iter(hws.values())).meta.get("errors")
                    if errs:
                        print(f"WARNING: {len(errs)} rows failed to render: {list(errs.items())[:3]}", flush=True)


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
        p.add_argument("--json", default="results/hazards/eval.json")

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
        focus = "1" if 1.0 in args.budgets else f"{args.budgets[0]:g}"
        out.write_text(report(results, args.budgets, focus, window_seconds=args.window_seconds) + "\n")
        js = Path(args.json)
        js.parent.mkdir(parents=True, exist_ok=True)
        js.write_text(json.dumps({f"{t}/{c}/{s}": r for (t, c, s), r in results.items()}, indent=1, default=float))
        print(f"wrote {out} and {js}")


@command
class HazardsEvalWindows(Command):
    path = ("hazards", "eval-windows")
    help = "run `hazards eval` for several window lengths (hop = half the window) and compare them in one table"

    def add_arguments(self, p):
        p.add_argument("--windows", nargs="+", type=float, default=[1.0, 2.0, 3.0])
        p.add_argument("--taggers", nargs="+", default=["mn02", "mn04", "mn02-int8", "mn04-int8"])
        p.add_argument("--conditions", nargs="+", default=["asc_full", "sins_8k"])
        p.add_argument("--budgets", nargs="+", type=float, default=[0.5, 1.0, 3.0, 6.0, 12.0])
        p.add_argument("--shots", nargs="+", default=["one-shot", "n-shots", "fixed"])
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--out-dir", default="research/benchmark_results/labelled_hazards")

    def run(self, args):
        import json
        from ..hazard_eval import evaluate_condition, load_condition, report, window_comparison
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        by_window = {}
        for w in args.windows:
            res = {}
            for tg in args.taggers:
                for cond in args.conditions:
                    try:
                        data = load_condition(args.cache_dir, tg, cond, w, w / 2)
                    except FileNotFoundError as e:
                        print(f"skip w{w:g} {tg}/{cond}: {e}")
                        continue
                    for shots in args.shots:
                        res[(tg, cond, shots)] = evaluate_condition(*data, budgets=args.budgets, shots=shots)
                        s = res[(tg, cond, shots)]["budgets"]["1" if 1.0 in args.budgets else f"{args.budgets[0]:g}"]["system"]
                        print(f"w{w:g}s {tg:<10} {cond:<9} {shots:<8} recall {s['recall_micro']:.1%} FA/h {s['fa_per_hour']:.1f}",
                              flush=True)
            by_window[w] = res
            focus = "1" if 1.0 in args.budgets else f"{args.budgets[0]:g}"
            (out / f"report_w{w:g}s.md").write_text(report(res, args.budgets, focus, window_seconds=w) + "\n")
            Path(f"results/hazards/eval_w{w:g}s.json").write_text(
                json.dumps({f"{t}/{c}/{s}": r for (t, c, s), r in res.items()}, indent=1, default=float))
        (out / "window_comparison.md").write_text(window_comparison(by_window))
        print(f"wrote {out}/report_w*.md and {out}/window_comparison.md")


@command
class HazardsFreeze(Command):
    path = ("hazards", "freeze")
    help = "freeze a branch-A detector (classes, thresholds, k-of-n rules chosen on tune) into a JSON file"

    def add_arguments(self, p):
        p.add_argument("--tagger", default="mn04-int8")
        p.add_argument("--window-seconds", type=float, default=5.0)
        p.add_argument("--condition", default="asc_full")
        p.add_argument("--budget", type=float, default=3.0, help="system false-alarm budget per hour on tune")
        p.add_argument("--shots", default="n-shots", choices=["one-shot", "n-shots", "fixed"])
        p.add_argument("--cache-dir", default="cache")
        p.add_argument("--out", default=None,
                       help="default: src/rsed/metadata/hazard_baselines/<tagger>_w<W>s_<budget>perh_<shots>.json")

    def run(self, args):
        import json
        from ..hazard_eval import freeze_baseline
        args.out = args.out or (f"src/rsed/metadata/hazard_baselines/{args.tagger}_w{args.window_seconds:g}s_"
                                f"{args.budget:g}perh_{args.shots}.json")
        cfg = freeze_baseline(args.tagger, args.condition, args.window_seconds, args.budget, args.shots, args.cache_dir)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(cfg, indent=1, ensure_ascii=False))
        print(f"wrote {args.out}")
