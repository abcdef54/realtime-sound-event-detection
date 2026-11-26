"""`rsed hazards ...`: the labelled hazards of branch A and their example clips.

    rsed hazards list                      # hazards, tiers, AudioSet classes, enabled flags
    rsed hazards select                    # pick example clips (FSD50K / ESC-50 / AOB) -> results/hazards/events.csv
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
