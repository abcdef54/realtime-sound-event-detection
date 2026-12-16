"""Keep Textual optional, including when formatting CLI help."""
import argparse
from pathlib import PureWindowsPath

from ..detector import DEFAULT_BUNDLE, bundle_names
from ..runtime.board import DEFAULT_PORT
from .base import Command, command, install_command


def store_name(value: str) -> str:
    if not value.strip() or value in (".", "..") or PureWindowsPath(value).name != value:
        raise argparse.ArgumentTypeError("use a folder name under results/, e.g. demo")
    return value


@command
class Tui(Command):
    path = ("tui",)
    help = "Open the interactive terminal dashboard"
    description = ("Detect live microphone audio (6 or M, FFmpeg), run recordings, compare benchmarks and inspect an ESP32-S3.\n"
                   f"Install with {install_command('desktop')} from the repository root.")
    examples = ("tui", "tui --lang vi", "tui --model tyto_3.6 --store demo", f"tui --port {DEFAULT_PORT}")

    def add_arguments(self, p):
        p.add_argument("--model", choices=bundle_names(), default=DEFAULT_BUNDLE, metavar="ID",
                       help="Initial detector from 'rsed detectors' (default: %(default)s)")
        p.add_argument("--store", type=store_name, default="real_life",
                       help="Recording folder under results/ (default: %(default)s)")
        p.add_argument("--lang", choices=("en", "vi"), default="en",
                       help="Interface language, English or Vietnamese (press G to switch)")
        p.add_argument("--theme", choices=("paper", "graphite"), default="paper",
                       help="Light or dark appearance (press L to switch)")
        p.add_argument("--port", default=DEFAULT_PORT, help="ESP32-S3 serial port (default: %(default)s)")

    def run(self, args):
        try:
            from ..tui.app import RsedApp
        except ModuleNotFoundError as exc:
            if exc.name not in ("textual", "rich"):
                raise
            raise SystemExit(f"Install the terminal UI with {install_command('desktop')}") from exc
        RsedApp(args.model, args.store, args.port, args.theme, args.lang).run()
