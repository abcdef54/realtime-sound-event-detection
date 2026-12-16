"""`rsed hazards ...`: the hazard event classes, their example clips and the rendered dataset parts.

    rsed hazards list       # hazard classes, tiers, AudioSet classes, enabled flags
    rsed hazards select     # pick example clips (FSD50K / ESC-50 / AOB) -> results/hazards/events.csv
    rsed hazards extract    # render event mixtures and background streams, cache the window tables (cache/)
"""
from __future__ import annotations

from pathlib import Path

from .base import Command, command, group, positive_int


def _event_roots(p) -> None:
    """Where the event clip datasets are (FSD50K, ESC-50, AOB)."""
    from ..hazards.mixtures import EVENT_ROOTS
    for name, flag in (("fsd50k", "--fsd50k-root"), ("esc50", "--esc50-root"), ("aob", "--aob-root")):
        p.add_argument(flag, default=EVENT_ROOTS[name], metavar="DIR",
                       help=f"{name.upper()} directory (default: %(default)s)")


group("hazards", "Inspect sound classes and prepare training audio",
      "hazards list", "hazards select", "hazards extract --help")


@command
class HazardsList(Command):
    path = ("hazards", "list")
    help = "List hazard classes, training tiers and AudioSet labels"
    examples = ("hazards list",)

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
    help = "Select isolated examples and split them into tuning and test sets"
    examples = ("hazards select",)

    def add_arguments(self, p):
        _event_roots(p)
        p.add_argument("--out", default="results/hazards/events.csv", metavar="CSV",
                       help="Output CSV with a Markdown summary alongside it (default: %(default)s)")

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
    help = "Render mixtures and background streams and cache model outputs"
    description = ("Build audio from the event CSV and background datasets.\n"
                   "Run 'rsed hazards select' first. Use --limit for a short trial.")
    examples = ("hazards extract --taggers mn04 --conditions sins_8k --limit 5",)

    def add_arguments(self, p):
        from ..datasets import cochlscene
        from ..hazards.mixtures import CONDITIONS
        from ..taggers import tagger_names
        selection = p.add_argument_group("selection")
        selection.add_argument("--taggers", nargs="+", default=["mn02", "mn04"], choices=tagger_names(),
                               metavar="ID", help="Taggers from %(choices)s (default: mn02 mn04)")
        selection.add_argument("--conditions", nargs="+", default=list(CONDITIONS), choices=list(CONDITIONS),
                               metavar="NAME", help="Audio conditions from %(choices)s (default: all)")
        selection.add_argument("--splits", nargs="+", default=["tune", "test"], choices=["tune", "test", "val"],
                               metavar="SET", help="tune and test by default. val is for CochlScene only")
        selection.add_argument("--kinds", nargs="+", default=["mix", "stream"], choices=["mix", "stream"],
                               metavar="KIND", help="mix for events, stream for background (default: both)")
        selection.add_argument("--limit", type=positive_int, metavar="N", help="Use only the first N rows of each set")

        inputs = p.add_argument_group("audio sources")
        inputs.add_argument("--events", default="results/hazards/events.csv", metavar="CSV",
                            help="Output of 'rsed hazards select' (default: %(default)s)")
        inputs.add_argument("--sins-root", default="data/sins", metavar="DIR",
                            help="SINS directory (default: %(default)s)")
        inputs.add_argument("--sins-stride", type=int, default=6, metavar="N",
                            help="Sample every Nth SINS minute (default: %(default)s)")
        inputs.add_argument("--sins-first-hours", type=float, metavar="N",
                            help="Use the first N contiguous hours of each SINS split")
        inputs.add_argument("--cochl-root", default=cochlscene.ROOT, metavar="DIR", help="CochlScene ZIP directory")
        inputs.add_argument("--cochl-group", default="all", metavar="GROUP",
                            help="Scene group (default: all). Options include " + ", ".join(cochlscene.GROUPS))
        _event_roots(inputs)

        output = p.add_argument_group("windows and cache")
        output.add_argument("--window-seconds", type=float, default=1.0, metavar="SEC",
                            help="Window duration in seconds (default: %(default)s)")
        output.add_argument("--hop-seconds", type=float, default=0.5, metavar="SEC",
                            help="Time between windows in seconds (default: %(default)s)")
        output.add_argument("--repeats-tune", type=int, default=1, metavar="N",
                            help="Random mixtures per tune or val event (default: %(default)s)")
        output.add_argument("--cache-dir", default="cache", metavar="DIR", help="Output directory (default: %(default)s)")
        output.add_argument("--cache-suffix", default="", metavar="TEXT", help="Append text to cache names")
        output.add_argument("--embeddings", action="store_true", help="Save FP32 backbone embeddings for each window")
        output.add_argument("--overwrite", action="store_true", help="Replace existing cached tables")

        runtime = p.add_argument_group("runtime")
        runtime.add_argument("--device", default="auto", help="Compute device (default: %(default)s)")
        runtime.add_argument("--checkpoint-dir", metavar="DIR", help="Directory with pretrained checkpoints")
        runtime.add_argument("--batch-size", type=int, default=8, metavar="N",
                             help="Recordings per batch (default: %(default)s)")
        runtime.add_argument("--max-windows", type=int, default=256, metavar="N",
                             help="Windows per tagger call (default: %(default)s)")
        runtime.add_argument("--workers", type=int, default=8, metavar="N",
                             help="Data loader workers (default: %(default)s)")
        runtime.add_argument("--max-rss-mb", type=float, default=3000, metavar="MB",
                             help="Stop if process memory exceeds this limit (default: %(default)s, 0 disables)")
        runtime.add_argument("--no-progress", action="store_true", help="Hide progress bars")

    def run(self, args):
        from ..hazards.tables import TableJob, render_tables
        from ..memguard import start_memory_guard
        start_memory_guard(args.max_rss_mb)
        render_tables(TableJob(
            events=args.events, taggers=tuple(args.taggers), conditions=tuple(args.conditions),
            splits=tuple(args.splits), kinds=tuple(args.kinds), sins_root=args.sins_root, sins_stride=args.sins_stride,
            sins_first_hours=args.sins_first_hours, cochl_root=args.cochl_root, cochl_group=args.cochl_group,
            roots={"fsd50k": args.fsd50k_root, "esc50": args.esc50_root, "aob": args.aob_root},
            repeats_tune=args.repeats_tune, window_seconds=args.window_seconds, hop_seconds=args.hop_seconds,
            limit=args.limit, cache_dir=args.cache_dir, cache_suffix=args.cache_suffix, embeddings=args.embeddings,
            device=args.device, checkpoint_dir=args.checkpoint_dir, batch_size=args.batch_size,
            max_windows=args.max_windows, workers=args.workers, overwrite=args.overwrite, progress=not args.no_progress))
