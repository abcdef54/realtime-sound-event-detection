"""CLI building blocks: `Command` classes in a registry, assembled into one argparse tree.

A command is a class with a `path` (("models",) -> `rsed models`, ("build", "heads") -> `rsed build heads`),
a help string, `add_arguments(parser)` and `run(args)`. Registering it with `@command` is all that is
needed for it to appear in `rsed --help`; `build_parser` never changes. Commands are thin: they parse
options, call the library (datasets, backends, evaluators) and print / write results.
"""
from __future__ import annotations

import argparse
import sys
from abc import ABC, abstractmethod
from typing import ClassVar

from .. import __version__
from .activity import WORK
from ..language import saved_language
from ..registry import Registry
from ..review import MissingReview


class Command(ABC):
    path: ClassVar[tuple[str, ...]]  # 1 level (top-level command) or 2 levels (group + subcommand)
    help: ClassVar[str]
    description: ClassVar[str] = ""
    examples: ClassVar[tuple[str, ...]] = ()
    working: ClassVar[str] = ""  # what a slow command shows while it runs

    def add_arguments(self, p: argparse.ArgumentParser) -> None:
        pass

    @abstractmethod
    def run(self, args: argparse.Namespace) -> None: ...


COMMANDS: Registry[type[Command]] = Registry("command")
GROUPS: dict[str, tuple[str, tuple[str, ...]]] = {}


def group(name: str, help: str, *examples: str) -> None:
    """Declare a command group (`rsed <name> <subcommand>`)."""
    GROUPS[name] = help, examples


def command(cls: type[Command]) -> type[Command]:
    """Class decorator: register a command under its `path`."""
    if len(cls.path) == 2 and cls.path[0] not in GROUPS:
        raise ValueError(f"command group '{cls.path[0]}' is not declared")
    COMMANDS.add(" ".join(cls.path), cls)
    return cls


def _examples(lines: tuple[str, ...], parent: str = "") -> str:
    sections = []
    if lines:
        sections.append("Examples\n" + "\n".join(f"  rsed {line}" for line in lines))
    if parent:
        sections.append(f"Run 'rsed {parent} --help' for command details.")
    return "\n\n".join(sections)


def build_parser(*, argv: list[str] | None = None, lang: str = "en") -> argparse.ArgumentParser:
    """Build the full CLI, or only load argument definitions for the requested command."""
    from ..detector import DEFAULT_BUNDLE
    ap = argparse.ArgumentParser(
        prog="rsed", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="RSED - Real-time Sound Event Detection\n"
                    "Detect and timestamp sounds on a PC or ESP32-S3.\n"
                    f"Default detector: {DEFAULT_BUNDLE}",
        epilog=_examples(("tui", "detectors", "detect clip.wav", "real-life prepare clip.wav", "real-life run clip",
                          "review real-life"), "COMMAND"),
    )
    ap.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}",
                    help="Show the RSED package version and exit")
    sub = ap.add_subparsers(dest="command", title="commands", metavar="COMMAND", required=True)
    groups: dict[str, argparse._SubParsersAction] = {}
    for _, cls in COMMANDS.items():  # registration order = order in --help
        cmd = cls()
        parent = sub
        if len(cls.path) == 2:
            g = cls.path[0]
            if g not in groups:
                summary, examples = GROUPS[g]
                group_parser = sub.add_parser(
                    g, help=summary, description=summary, formatter_class=argparse.RawDescriptionHelpFormatter,
                    epilog=_examples(examples, f"{g} COMMAND"))
                groups[g] = group_parser.add_subparsers(dest=f"{g}_cmd", title="commands",
                                                         metavar="COMMAND", required=True)
            parent = groups[g]
        p = parent.add_parser(cls.path[-1], help=cls.help, description=cls.description or cls.help,
                              formatter_class=argparse.RawDescriptionHelpFormatter, epilog=_examples(cls.examples))
        # Training argument choices import PyTorch. Keep discovery and help lightweight.
        if argv is None or tuple(argv[:len(cls.path)]) == cls.path:
            cmd.add_arguments(p)
            p.set_defaults(func=cmd.run)
    if lang == "vi":
        from .vietnamese import translate
        translate(ap)
    return ap


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or (len(argv) == 1 and argv[0] in GROUPS):
        argv = [*argv, "--help"]
    lang = saved_language()
    if lang != "en" and {"-h", "--help"} & set(argv) and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # A redirected Windows console may lack Vietnamese letters.
    try:
        args = build_parser(argv=argv, lang=lang).parse_args(argv)
        with WORK.running(args.func.__self__.working):
            args.func(args)
    except MissingReview as exc:
        raise SystemExit(str(exc)) from exc
    except ModuleNotFoundError as exc:
        profiles = {"torch": "research", "sklearn": "research", "pyloudnorm": "research",
                    "tqdm": "research", "tensorflow": "export", "ai_edge_litert": "desktop"}
        if exc.name not in profiles:
            raise
        profile = "export" if argv[:2] == ["build", "export"] else profiles[exc.name]
        raise SystemExit(f"Missing {exc.name}. Run {install_command(profile)}") from exc


# ---------------------------------------------------------------- shared options / helpers
def install_command(profile: str) -> str:
    flags = " --no-editable" if sys.platform == "win32" else ""
    return f"uv sync --locked --python 3.12 --extra {profile}{flags}"


def positive_int(value: str) -> int:
    """argparse type for counts that must be at least 1 (a negative slice would silently mean something else)."""
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError(f"must be a positive integer, got {value!r}")
    return n


def add_model_args(p: argparse.ArgumentParser, *, download_only: bool = False) -> None:
    from ..config import DEFAULT_MODEL, MODEL_SPECS
    p.add_argument("--model", default=DEFAULT_MODEL, choices=list(MODEL_SPECS), metavar="BACKBONE",
                   help="EfficientAT ID from 'rsed models' (default: %(default)s)")
    # Accept older download commands that supplied inference-only flags.
    p.add_argument("--device", default="auto", help=argparse.SUPPRESS if download_only else
                   "Compute device (auto, cpu, cuda or cuda:N, default: %(default)s)")
    p.add_argument("--precision", default="fp32", choices=["fp32", "fp16"],
                   help=argparse.SUPPRESS if download_only else "Use fp16 for CUDA autocast (default: %(default)s)")
    p.add_argument("--checkpoint-dir", default=None, metavar="DIR",
                   help="Checkpoint directory (default: $RSED_CHECKPOINT_DIR or ./checkpoints)")


def load_model(args):
    from ..models import EfficientATExtractor
    model = EfficientATExtractor.from_pretrained(args.model, device=args.device,
                                                 checkpoint_dir=args.checkpoint_dir, precision=args.precision)
    print(f"Loaded {model.spec.name} ({model.spec.checkpoint_file}) on {model.device}, "
          f"precision={'fp16-autocast' if model._use_fp16() else 'fp32'}, embedding_dim={model.embedding_dim}",
          file=sys.stderr)
    return model


