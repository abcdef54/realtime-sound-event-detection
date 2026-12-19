"""Create and switch between self-contained recording projects."""
import sys
from pathlib import Path

from .base import Command, command
from .board import board_errors, port_arg
from ..workspace import Project, recent


@command
class Workspace(Command):
    path = ("workspace",)
    help = "Create, switch, list or inspect recording workspaces"
    examples = ('workspace create "Demo project"', "workspace list", 'workspace use "Demo project"')

    def add_arguments(self, p):
        p.add_argument("operation", choices=("create", "use", "list", "current", "import"), nargs="?", default="current")
        p.add_argument("target", nargs="?", help="Workspace name or absolute path. For import, the old recording folder")
        p.add_argument("--labels", type=Path, help="Also copy matching JSON annotations from this folder")

    def run(self, args):
        op = args.operation
        if (op in ("create", "use", "import")) != bool(args.target) or (args.labels and op != "import"):
            raise SystemExit("Use 'rsed workspace --help' to check the required arguments.")
        try:
            if op in ("create", "use"):
                project = Project.open(args.target, create=op == "create")
                project.activate()
            else:
                project = Project.current()
            if op == "list":
                for path in recent():
                    if path != project.path:
                        print("  ", path)
                print("* ", project.path)
            elif op == "import":
                from ..workspace.legacy import import_library
                print("Imported", import_library(project, Path(args.target), args.labels), "recordings")
            else:
                print(project.path)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc


@command
class Benchmark(Command):
    path = ("benchmark",)
    help = "Score a folder of audio, or share scores without audio and names"
    description = ("Run one detector over every audio file in a folder. Name the labels clip.json beside clip.wav:\n"
                   '  {"events": [{"hazard": "alarm", "start": 0.1, "end": 0.9}]}\n'
                   "Without a folder, 'run' uses a two-second demo. Export and import share scores only.")
    examples = ("benchmark run clips/", "benchmark run clips/ --model tyto_3.6 --board", "benchmark export --out scores.json", "benchmark import scores.json", "benchmark list")

    def add_arguments(self, p):
        from ..detector import DEFAULT_BUNDLE
        from ..packages import detector_names
        p.add_argument("operation", choices=("run", "export", "import", "list"))
        p.add_argument("file", nargs="?", type=Path, help="Folder to run, or benchmark JSON to import")
        p.add_argument("--model", default=DEFAULT_BUNDLE, choices=detector_names(), metavar="ID")
        p.add_argument("--board", action="store_true", help="Run on the ESP32, or export its results")
        p.add_argument("--out", type=Path, help="New JSON file to create")
        p.add_argument("--split", help="Part of a CochlScene archive: Train, Val or Test")
        port_arg(p)
        p.add_argument("--store", help="Named workspace")

    def run(self, args):
        from ..recordings import RecordingStore
        from ..recordings.benchmarks import export_scores, import_scores, shared
        try:
            store = RecordingStore.named(args.store)
            if args.operation == "run":
                self.folder(args, store)
            elif args.operation == "import" and args.file:
                print(import_scores(store, args.file))
            elif args.operation == "export" and not args.file:
                print(export_scores(store, args.model, board=args.board, target=args.out))
            elif args.operation == "list" and not args.file:
                from ..recordings.dataset_runs import history
                print("\n".join([*(run.title for run in history(store)), *(name for name, _ in shared(store))])
                      or "No benchmarks yet.")
            else:
                raise SystemExit("Use 'rsed benchmark run FOLDER', 'import FILE', 'export' or 'list'.")
        except (ValueError, OSError, RecursionError) as exc:
            raise SystemExit(str(exc)) from exc

    def folder(self, args, store):
        from contextlib import nullcontext
        from dataclasses import asdict
        from ..demo import FOLDER
        from ..recordings import write_json
        from ..recordings.benchmarks import METRICS, unpack
        from ..recordings.dataset import scan
        from ..recordings.dataset_runs import run_dataset
        from ..tui.connection import connected

        if args.out and args.out.exists():
            raise ValueError(f"{args.out} already exists.")
        parts = [d for d in scan(args.file or FOLDER) if args.split in (None, d.split)]
        if len(parts) != 1:
            raise ValueError("Choose one part with --split: " + ", ".join(d.split for d in scan(args.file or FOLDER)))

        def progress(done, count):
            print(f"\r{done + 1}/{count}", end="", file=sys.stderr, flush=True)

        with board_errors(), connected(args.port) if args.board else nullcontext((None, None)) as (_, board):
            item = run_dataset(store, parts[0], args.model, progress=progress, board=board)
        print(file=sys.stderr)
        print(f"{item.benchmark['device']}  {args.model}  {len(parts[0].files)} files, {item.seconds:.0f} s, "
              f"{item.labeled} with labels")
        for profile, score in unpack(item.benchmark)[METRICS[0]].items():
            count = item.alerts[profile]
            text = f"{count} alert{'' if count == 1 else 's'}, {item.rate(profile):.1f} per hour"
            if item.labeled:
                text += f"  ·  found {score.hits}/{score.events} events"
                text += f"  ·  precision {score.precision:.0%}" if score.precision is not None else ""
            print(f"  {profile:<10}{text}")
        if args.out:
            write_json(args.out, asdict(item))
            print(args.out)
