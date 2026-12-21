"""Command-line interface: `rsed <command> ...` (or `python -m rsed ...`).

Each command is a `Command` class registered with `@command` (see `base.py`). The modules below are
imported for that side effect; their import order is the order of the commands in `rsed --help`.
To add a command: write a `Command` subclass in one of these modules (or a new module imported here).
"""
from . import tui, language, projects, general, listen, board, reallife, review, build, data, hazards  # noqa: F401,E402  (registers the commands)
from .base import COMMANDS, Command, build_parser, command, group, main

__all__ = ["COMMANDS", "Command", "build_parser", "command", "group", "main"]
