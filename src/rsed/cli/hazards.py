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
        p.add_argument("--limit", type=positive_int, default=None, help="only the first n rows of each set (smoke test)")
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
