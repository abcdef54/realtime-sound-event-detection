"""Create and switch between self-contained recording projects."""
from pathlib import Path

from .base import Command, command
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
    help = "Share aggregate scores without audio, recording names, or individual labels"
    examples = ("benchmark export --out scores.json", "benchmark import scores.json", "benchmark list")

    def add_arguments(self, p):
        from ..detector import DEFAULT_BUNDLE
        from ..packages import detector_names
        p.add_argument("operation", choices=("export", "import", "list"))
        p.add_argument("file", nargs="?", type=Path, help="Benchmark JSON to import")
        p.add_argument("--model", default=DEFAULT_BUNDLE, choices=detector_names(), metavar="ID")
        p.add_argument("--board", action="store_true", help="Export ESP32 results")
        p.add_argument("--out", type=Path, help="New JSON file to create")
        p.add_argument("--store", help="Named workspace")

    def run(self, args):
        from ..recordings import RecordingStore
        from ..recordings.benchmarks import export_scores, import_scores, shared
        try:
            store = RecordingStore.named(args.store)
            if args.operation == "import" and args.file:
                print(import_scores(store, args.file))
            elif args.operation == "export" and not args.file:
                print(export_scores(store, args.model, board=args.board, target=args.out))
            elif args.operation == "list" and not args.file:
                print("\n".join(name for name, _ in shared(store)) or "No imported benchmarks.")
            else:
                raise SystemExit("Use 'rsed benchmark import FILE', 'export' or 'list'.")
        except (ValueError, OSError, RecursionError) as exc:
            raise SystemExit(str(exc)) from exc
