"""`rsed listen`: live detection in the terminal, with the same engine as page 6 of the app."""
from __future__ import annotations

import signal
from contextlib import suppress
from threading import Event, Thread

from .base import Command, command, positive_int
from .board import board_errors, port_arg
from ..detector import DEFAULT_BUNDLE, bundle_names
from ..packages import detector_names


def _choose(name: str | None):
    """An input by its number in --list, by a part of its name, or 'board'."""
    from ..reallife.board_mic import ESP32
    from ..reallife.microphone import microphones
    if name == "board":
        return ESP32
    inputs = microphones()
    if name is None:
        return inputs[0]
    if name.isdecimal() and 1 <= int(name) <= len(inputs):
        return inputs[int(name) - 1]
    found = [m for m in inputs if name.lower() in m.name.lower()]
    if len(found) != 1:
        raise SystemExit(f"{'More than one' if found else 'No'} input matches {name!r}. Run 'rsed listen --list'.")
    return found[0]


@command
class Listen(Command):
    path = ("listen",)
    working = "Listening"
    help = "Detect sounds live from a microphone"
    description = ("Print each alert at once. Press Ctrl+C to stop.\n"
                   "A microphone of this computer needs FFmpeg. F2 in 'rsed tui' installs it. '--mic board' uses the microphone on the ESP32.\n"
                   "By default RSED saves no audio. It writes the alerts to the alert log of the workspace.")
    examples = ("listen --list", "listen", "listen --mic 2 --save alerts", "listen --mic board --on board",
                "listen --seconds 60 --save all")

    def add_arguments(self, p):
        p.add_argument("--list", action="store_true", help="List the inputs of this computer without opening one")
        p.add_argument("--mic", metavar="INPUT", help="Number or part of a name from --list, or 'board' (default: the first)")
        p.add_argument("--on", choices=("pc", "board"), default="pc", help="Where the detector runs (default: %(default)s)")
        p.add_argument("--model", default=DEFAULT_BUNDLE, choices=detector_names(), metavar="ID",
                       help="Detector from 'rsed detectors' (default: %(default)s)")
        p.add_argument("--profile", default="home", help="Profile for the alerts, home or hospital (default: %(default)s)")
        p.add_argument("--mute", nargs="+", default=[], metavar="SOUND", help="Sounds that do not alert, such as dog_bark")
        p.add_argument("--save", choices=("none", "alerts", "all"), default="none",
                       help="Audio to keep: nothing, the seconds around each alert, or everything (default: %(default)s)")
        p.add_argument("--seconds", type=positive_int, metavar="N", help="Stop after N seconds")
        p.add_argument("--store", default="real_life", metavar="NAME", help="Named workspace (default: active workspace)")
        port_arg(p)

    def run(self, args):
        from datetime import datetime
        from ..reallife import live
        from ..reallife.board_mic import ESP32, BoardMicrophone, collect_alerts, follow_rule, forget_alerts
        from ..reallife.microphone import microphones
        from ..reallife.monitor import Alert
        from ..recordings import RecordingStore
        if args.list:
            with board_errors():
                for number, mic in enumerate(microphones(), 1):
                    print(f"{number}  {mic.name}")
            print("board  Microphone on the ESP32")
            return
        native = args.model in bundle_names()
        profiles, sounds = _choices(args.model, native)
        if profiles and args.profile not in profiles:
            if native and args.profile != "home":
                raise SystemExit(f"{args.model} has these profiles: {', '.join(profiles)}")
            args.profile = profiles[0]
        if unknown := set(args.mute) - set(sounds):
            raise SystemExit(f"Unknown sound {', '.join(sorted(unknown))}. {args.model} knows: {', '.join(sounds)}")
        store, stop, done, new, failed = RecordingStore.named(args.store), Event(), Event(), live.NewSounds(), []

        def update(seconds, peak, windows):
            alerts = []
            for window in windows:
                if names := new(window, args.profile):
                    loud, now = tuple(n for n in names if n not in args.mute), datetime.now()
                    alerts.append(Alert(window.end, now, args.profile, names, loud, ", ".join(loud or names)))
                    if loud:
                        print(f"{now:%H:%M:%S}  {', '.join(loud)}  ({window.end:.0f} s)", flush=True)
            if args.seconds and seconds >= args.seconds:
                stop.set()
            return alerts

        def interrupted(reason):
            print(reason, "The recorded part is saved.", flush=True)
            stop.set()

        def published(slug):
            print(f"          saved {slug}", flush=True)

        def capture(mic, board):
            options = dict(board=board, keep=args.save, published=published, notice=lambda *parts: print(" ".join(parts), flush=True))
            slug = (live.record if native else live.record_waveform)(
                store, args.model, mic, stop, Event(), update, interrupted, **options)
            if slug:
                published(slug)

        def work():
            from ..tui.connection import connected, resolve_port
            mic = _choose(args.mic)
            print(f"{args.model} listens with {mic.name} and runs on the {'ESP32' if args.on == 'board' else 'PC'}. "
                  "Press Ctrl+C to stop.", flush=True)
            if mic is not ESP32 and args.on == "pc":
                return capture(mic, None)
            with connected(args.port) as (_, board):
                if mic is not ESP32:
                    return capture(mic, board)
                if args.on == "board" and not native:
                    raise ValueError("A custom model on the ESP32 cannot use its microphone. Use --on pc.")
                mic = BoardMicrophone(board, lambda: resolve_port(args.port))
                collect_alerts(board, store.alert_log)
                if native:
                    follow_rule(board, mic.info["sites"], mic.info["hazards"], args.profile, args.mute)
                try:
                    return capture(mic, mic if args.on == "board" else None)
                finally:
                    with suppress(OSError):
                        forget_alerts(board)

        def guarded():
            try:
                work()
            except BaseException as exc:  # Show it from the main thread.
                failed.append(exc)
            finally:
                done.set()

        def finish(*_):
            if not stop.is_set():
                print("\nStopping.", flush=True)
            stop.set()

        if args.on == "board" or args.mic == "board":
            with board_errors(args):  # Ask here, because the work below runs in its own thread.
                pass
        # A handler, because KeyboardInterrupt can break the lock that the main thread waits on.
        previous = signal.signal(signal.SIGINT, finish)
        try:
            Thread(target=guarded, daemon=True).start()
            while not done.wait(0.2):
                pass
        finally:
            signal.signal(signal.SIGINT, previous)
        with board_errors():
            for exc in failed:
                if isinstance(exc, live.WrongFirmware):
                    raise ValueError(f"The ESP32 runs another model. Run 'rsed board install {args.model}'.") from exc
                raise exc
        if args.save != "all":
            print(f"Alert log: {store.alert_log}")


def _choices(model, native):
    if native:
        from ..detector import DetectorSpec, bundle_path
        spec = DetectorSpec.load(bundle_path(model))
        return tuple(spec.sites), tuple(spec.keys)
    from ..adapters.external import config
    from ..packages import discover
    doc = discover()[0][model]
    if doc["runtime"] == "python":
        raise SystemExit(f"{model} runs in Python and cannot listen live. Use 'rsed detect FILE --model {model}'.")
    info = config(doc)
    return tuple(info.profiles), tuple(info.labels)
