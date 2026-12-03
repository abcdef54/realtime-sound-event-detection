"""`rsed hazards ...`: the hazard event classes, their example clips and the rendered dataset parts.

    rsed hazards list       # hazard classes, tiers, AudioSet classes, enabled flags
    rsed hazards select     # pick example clips (FSD50K / ESC-50 / AOB) -> results/hazards/events.csv
    rsed hazards extract    # render event mixtures and background streams, cache the window tables (cache/)
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group


def _event_roots(p) -> None:
    """Where the event clip datasets are (FSD50K, ESC-50, AOB)."""
    from ..hazards.mixtures import EVENT_ROOTS
    for name, flag in (("fsd50k", "--fsd50k-root"), ("esc50", "--esc50-root"), ("aob", "--aob-root")):
        p.add_argument(flag, default=EVENT_ROOTS[name])

group("hazards", "hazard event classes, example clips and rendered dataset parts")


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
        _event_roots(p)
        p.add_argument("--out", default="results/hazards/events.csv")

    def run(self, args):
        from ..hazards.events import select_events, summary_table, write_events
        events, dropped = select_events(args.fsd50k_root, args.esc50_root, args.aob_root)
        out = write_events(events, args.out)
        table = summary_table(events)
        print(table)
        print(f"\ndropped: {dropped}")
        Path(out).with_suffix(".md").write_text(f"# Hazard example clips\n\n{table}\n\nDropped: {dropped}\n")
        print(f"wrote {out} ({len(events)} events) and {Path(out).with_suffix('.md')}")


@command
class HazardsExtract(Command):
    path = ("hazards", "extract")
    help = "render event mixtures and background streams per condition and cache the tagger logits"

    def add_arguments(self, p):
        from ..datasets import cochlscene
        from ..hazards.mixtures import CONDITIONS
        from ..taggers import tagger_names
        p.add_argument("--taggers", nargs="+", default=["mn02", "mn04"], choices=tagger_names())
        p.add_argument("--conditions", nargs="+", default=list(CONDITIONS), choices=list(CONDITIONS))
        p.add_argument("--splits", nargs="+", default=["tune", "test"], choices=["tune", "test", "val"],
                       help="val: CochlScene Val only")
        p.add_argument("--kinds", nargs="+", default=["mix", "stream"], choices=["mix", "stream"])
        p.add_argument("--events", default="results/hazards/events.csv", help="from `rsed hazards select`")
        p.add_argument("--sins-root", default="data/sins")
        p.add_argument("--sins-stride", type=int, default=6, help="every n-th SINS minute (6 -> ~11 h tune, ~14 h test)")
        p.add_argument("--sins-first-hours", type=float, default=None,
                       help="only the first N contiguous hours of the SINS split (site-calibration experiments)")
        p.add_argument("--cache-suffix", default="", help="appended to cache names, e.g. _first24h")
        p.add_argument("--embeddings", action="store_true",
                       help="also store the fp32 backbone embeddings (blocks, clf1) of every window")
        p.add_argument("--repeats-tune", type=int, default=1,
                       help="mixtures per tune/val event (each at a random level and background), e.g. for training a head")
        p.add_argument("--cochl-root", default=cochlscene.ROOT, help="folder of the CochlScene ZIP volumes")
        p.add_argument("--cochl-group", default="all", help="CochlScene scenes: all, or a group such as hospital_approx")
        _event_roots(p)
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

    def run(self, args):
        from ..config import MODEL_SPECS
        from ..hazards.events import read_events
        from ..hazards.mixtures import (CONDITIONS, build_mixtures, build_streams, cache_matches, cochl_backgrounds, extract,
                                  sins_backgrounds)
        from ..memguard import start_memory_guard
        from ..taggers import load_tagger
        start_memory_guard(args.max_rss_mb)
        events = read_events(args.events)
        roots = {"fsd50k": args.fsd50k_root, "esc50": args.esc50_root, "aob": args.aob_root}
        by_source: dict[str, list[tuple[str, str]]] = {}  # source -> [(condition, bandwidth)]
        for cond in args.conditions:
            source, bw = CONDITIONS[cond]
            by_source.setdefault(source, []).append((cond, bw))
        variants = [(n, n, MODEL_SPECS[n].sha256) for n in args.taggers]  # (cache tag, model name, checkpoint hash)
        taggers = {}
        suffix = (f"_n{args.limit}" if args.limit else "") + args.cache_suffix
        for source, conds in by_source.items():
            for split in args.splits:
                if split == "val" and source != "cochl":
                    raise SystemExit("--splits val exists for CochlScene conditions only")
                bgs = (cochl_backgrounds(args.cochl_root, split, args.cochl_group) if source == "cochl"
                       else sins_backgrounds(args.sins_root, split, args.sins_stride, args.sins_first_hours))
                for kind in args.kinds:
                    rows = (build_mixtures(events, bgs, split, source, repeats_tune=args.repeats_tune) if kind == "mix"
                            else build_streams(bgs, split, source))
                    rows = rows[:args.limit] if args.limit else rows
                    paths = {(tag, bw): Path(args.cache_dir) / (f"hazards_{tag}_{cond}_{split}_{kind}_w{args.window_seconds:g}"
                                                               f"_h{args.hop_seconds:g}{suffix}.npz")
                             for tag, *_ in variants for cond, bw in conds}
                    todo = [(tag, name, bw) for tag, name, sha in variants for cond, bw in conds
                            if args.overwrite or not cache_matches(paths[(tag, bw)], tag, sha, rows, args.window_seconds,
                                                                   args.hop_seconds, bw)]
                    if not todo:
                        print(f"cached: {source}/{split}/{kind}")
                        continue
                    bws = [bw for _, bw in conds if any(b == bw for *_, b in todo)]
                    names = sorted({name for _, name, _ in todo})
                    for name in names:
                        if name not in taggers:
                            taggers[name] = load_tagger(name, args.device, args.checkpoint_dir, "fp32")
                    hws = extract([taggers[n] for n in names], rows, roots, bandwidths=bws,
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
