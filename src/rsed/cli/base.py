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
from ..registry import Registry


class Command(ABC):
    path: ClassVar[tuple[str, ...]]  # 1 level (top-level command) or 2 levels (group + subcommand)
    help: ClassVar[str]

    def add_arguments(self, p: argparse.ArgumentParser) -> None:
        pass

    @abstractmethod
    def run(self, args: argparse.Namespace) -> None: ...


COMMANDS: Registry[type[Command]] = Registry("command")
GROUPS: dict[str, str] = {}  # group name -> help text


def group(name: str, help: str) -> None:
    """Declare a command group (`rsed <name> <subcommand>`)."""
    GROUPS[name] = help


def command(cls: type[Command]) -> type[Command]:
    """Class decorator: register a command under its `path`."""
    if len(cls.path) == 2 and cls.path[0] not in GROUPS:
        raise ValueError(f"command group '{cls.path[0]}' is not declared")
    COMMANDS.add(" ".join(cls.path), cls)
    return cls


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="rsed", description="EfficientAT (HEAR) embeddings, AudioSet tagging, "
                                                          "ESC-50 evaluation")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)
    groups: dict[str, argparse._SubParsersAction] = {}
    for _, cls in COMMANDS.items():  # registration order = order in --help
        cmd = cls()
        if len(cls.path) == 1:
            p = sub.add_parser(cls.path[0], help=cls.help)
        else:
            g = cls.path[0]
            if g not in groups:
                groups[g] = sub.add_parser(g, help=GROUPS[g]).add_subparsers(dest=f"{g}_cmd", required=True)
            p = groups[g].add_parser(cls.path[1], help=cls.help)
        cmd.add_arguments(p)
        p.set_defaults(func=cmd.run)
    return ap


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args)


# ---------------------------------------------------------------- shared options / helpers
def positive_int(value: str) -> int:
    """argparse type for counts that must be at least 1 (a negative slice would silently mean something else)."""
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError(f"must be a positive integer, got {value!r}")
    return n


def add_model_args(p: argparse.ArgumentParser) -> None:
    from ..config import DEFAULT_MODEL, MODEL_SPECS
    p.add_argument("--model", default=DEFAULT_MODEL, choices=list(MODEL_SPECS), help="pretrained model")
    p.add_argument("--device", default="auto", help="auto | cpu | cuda | cuda:N")
    p.add_argument("--precision", default="fp32", choices=["fp32", "fp16"],
                   help="fp32 (default, device-independent) or fp16 = CUDA autocast as in the official "
                        "EfficientAT inference (CUDA only)")
    p.add_argument("--checkpoint-dir", default=None, help="default: $RSED_CHECKPOINT_DIR or ./checkpoints")


def load_model(args):
    from ..models import EfficientATExtractor
    model = EfficientATExtractor.from_pretrained(args.model, device=args.device,
                                                 checkpoint_dir=args.checkpoint_dir, precision=args.precision)
    print(f"Loaded {model.spec.name} ({model.spec.checkpoint_file}) on {model.device}, "
          f"precision={'fp16-autocast' if model._use_fp16() else 'fp32'}, embedding_dim={model.embedding_dim}",
          file=sys.stderr)
    return model


