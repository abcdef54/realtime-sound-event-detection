"""Keep Textual optional, including when formatting CLI help."""
import argparse
from pathlib import PureWindowsPath

from ..packages import detector_names, discover
from ..runtime.board import DEFAULT_PORT
from .base import Command, command, install_command


def store_name(value: str) -> str:
    if not value.strip() or value in (".", "..") or PureWindowsPath(value).name != value:
        raise argparse.ArgumentTypeError("use a folder name under results/, e.g. demo")
    return value


class PortOverride(argparse.Action):
    """Distinguish an explicit --port COM3 from the platform fallback."""
    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, values)
        namespace.explicit_port = True


@command
class Tui(Command):
    path = ("tui",)
    help = "Open the interactive terminal dashboard"
    description = ("Detect live microphone audio (6 or M, FFmpeg), run recordings, compare benchmarks and inspect an ESP32-S3.\n"
                   f"Install with {install_command('desktop')} from the repository root.")
    examples = ("tui", "tui --lang vi", "tui --model tyto_3.6 --store demo", f"tui --port {DEFAULT_PORT}")

    def add_arguments(self, p):
        p.add_argument("--model", choices=detector_names(), metavar="ID",
                       help="Initial detector from 'rsed detectors' (overrides saved setting)")
        p.add_argument("--store", type=store_name, default="real_life",
                       help="Recording folder under results/ (default: %(default)s)")
        p.add_argument("--lang", choices=("en", "vi"),
                       help="Interface language, English or Vietnamese (press G to switch)")
        p.add_argument("--theme", choices=("paper", "graphite"),
                       help="Light or dark appearance (press L to switch)")
        p.add_argument("--port", default=DEFAULT_PORT, action=PortOverride,
                       help="auto discovers the ESP32-S3, or specify a serial port to override saved settings")

    def run(self, args):
        try:
            from ..tui.app import RsedApp
        except ModuleNotFoundError as exc:
            if exc.name not in ("textual", "rich"):
                raise
            raise SystemExit(f"Install the terminal UI with {install_command('desktop')}") from exc
        from ..tui.preferences import config_dir
        if args.model and (doc := discover()[0].get(args.model)):
            from ..adapters.external import unavailable
            if reason := unavailable(doc):
                raise SystemExit(reason)
        port = args.port if getattr(args, "explicit_port", False) else None
        RsedApp(args.model, args.store, port, args.theme, args.lang, state_dir=config_dir()).run()
