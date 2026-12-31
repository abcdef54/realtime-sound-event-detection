"""`rsed board ...`: install, back up and set up an ESP32 without the app. `rsed.board` does the work."""
from __future__ import annotations

import json
import sys
from contextlib import contextmanager
from math import log10
from pathlib import Path

from .activity import WORK
from .base import Command, command, group, install_command
from ..detector import DEFAULT_BUNDLE

group("board", "Install, back up and set up an ESP32",
      "board list", "board info", f"board install {DEFAULT_BUNDLE}", "board backup", "board mic --type i2s --test", "board wifi", "board mqtt",
      "board alerts")


def port_arg(p) -> None:
    p.add_argument("--port", default="auto", metavar="PORT",
                   help="ID from 'rsed board list', or a USB port such as COM8 or /dev/ttyACM0 "
                        "(default: find the ESP32, ask when there are several)")


def _list_boards() -> list:
    """Print every board with its number."""
    from ..tui.connection import adapters, boards, detector_on
    found = boards()
    # An unknown device can be behind an adapter, so RSED does not open one on its own.
    for port, name in adapters():
        print(f"USB adapter {port} ({name}). For an ESP32 behind it, use --port {port}")
    running = [detector_on(item.port) or "no RSED reply" if item.port else "not known yet" for item in found]
    if found:
        print(f"   {'Runs':<16}{'Port':<16}ID")
    for number, (item, runs) in enumerate(zip(found, running), 1):
        print(f"{number}  {runs:<16}{item.port or 'on Windows':<16}{item.id}")
    return found


def pick_board(port: str) -> str:
    """Let the user choose when there are several boards. A script never waits: it uses `--port` or the only open port."""
    from ..tui.connection import AUTO, boards
    if port != AUTO or not (sys.stdin.isatty() and sys.stdout.isatty()) or len(boards()) < 2:
        return port
    print("Several ESP32 boards are connected.")
    found = _list_boards()
    answer = WORK.ask(f"Which one? [1-{len(found)}] ").strip()
    if not (answer.isdecimal() and 1 <= int(answer) <= len(found)):
        raise SystemExit("No board chosen. Nothing was changed.")
    return found[int(answer) - 1].id


@contextmanager
def board_errors(args=None):
    """The shared code names the keys and pages of the app. Name the command instead.

    With `args`, first settle which board `args.port` means, so that every later step uses the same one."""
    from ..deployment.flash import OUTSIDE
    from ..reallife.board_mic import BAD_PINS, NO_MIC, NO_SUPPORT
    from ..reallife.board_mqtt import NO_MQTT
    from ..reallife.board_wifi import NO_WIFI
    from ..tui.connection import AWAY, MULTIPLE, NO_BOARD, NO_USBIPD, WRONG_FIRMWARE, boards
    install = f"rsed board install {DEFAULT_BUNDLE}"
    try:
        if args:
            args.port = pick_board(args.port)
        yield
    except ModuleNotFoundError as exc:
        if exc.name != "serial":
            raise
        raise SystemExit(f"Missing pyserial. Run {install_command('desktop')}") from exc
    except (OSError, RuntimeError, ValueError, IndexError) as exc:
        text = str(exc)
        hints = {
            NO_BOARD: "No ESP32 found. Connect its native USB port with a data cable, or name the port with --port.",
            AWAY: "This ESP32 is not connected. Run 'rsed board list' to see the connected boards.",
            NO_USBIPD: "WSL needs usbipd-win to attach USB devices. Install it on Windows, or name the port with --port.",
            WRONG_FIRMWARE: f"No RSED reply. Close other serial programs. To install RSED on an ESP32-S3 or ESP32, run '{install}'.",
            NO_SUPPORT: f"This ESP32 firmware cannot use a microphone. Update it with '{install}'.",
            NO_WIFI: f"This ESP32 firmware cannot use Wi-Fi. Update it with '{install}'.",
            NO_MQTT: f"This ESP32 firmware cannot use an MQTT server. Update it with '{install}'.",
            NO_MIC: "The ESP32 has no microphone set up. Run 'rsed board mic --type i2s' first.",
            BAD_PINS: "The ESP32 cannot start its microphone. Check its pins with 'rsed board mic'.",
            OUTSIDE: "The boot area or the saved settings also changed since this backup. Nothing was written. "
                     "Add --all to return the whole flash.",
        }
        if text == MULTIPLE:
            text = "Multiple ESP32 boards found. Choose one with --port: " + ", ".join(item.id for item in boards())
        raise SystemExit(hints.get(text, text) or type(exc).__name__) from exc


def _write_args(p) -> None:
    port_arg(p)
    p.add_argument("--no-backup", action="store_true",
                   help="Do not save the current firmware first. You cannot return to it")
    p.add_argument("-y", "--yes", action="store_true", help="Write without a question")


def _confirm(args, action: str):
    def confirm(state) -> bool:
        board = state["board"]
        print(f"{board['chip'].upper().replace('ESP32S', 'ESP32-S')}  {board['size'] >> 20} MB flash  {state['port']}")
        if state["blank"]:
            print("The flash is blank.")
        elif state["folder"]:
            print(f"This computer already has a backup: {Path(state['folder']).name}")
        else:
            print("The current firmware will be saved first." if state["will_back_up"] else
                  "The current firmware has no backup and will be lost.")
        if args.yes:
            return True
        if not sys.stdin.isatty():
            raise SystemExit("Nothing was written. Add --yes to write without a question.")
        return WORK.ask(f"{action} Keep USB connected. Continue? [y/N] ").strip().lower() in ("y", "yes")
    return confirm


def _show(info: dict) -> None:
    from ..reallife.board_mqtt import STATES as MQTT_STATES
    from ..reallife.board_wifi import STATES
    from ..tui.device import RESTARTS, chip_name, running
    rows = [("Runs", info.get("model_id") or info.get("detector", "?")), ("Port", info.get("serial_port", "?"))]
    if info.get("standalone") == "1":
        rows += [("Chip", chip_name(info.get("chip", "ESP32"))),
                 ("Windows", f"{info.get('windows', '?')} from the audio in its flash"),
                 ("Above limit", info.get("hits", "?"))]
    else:
        rows += [("Profiles", ", ".join(info.get("sites", ()))), ("Sounds", ", ".join(info.get("hazards", ())))]
        mic = info.get("mic")
        rows.append(("Microphone", {None: "this firmware cannot use one", "none": "not set up",
                                    "error": "cannot start, check its pins"}.get(mic, str(mic).upper())))
        if mic is not None:
            rows.append(("New alerts", info.get("events", "0")))
        if "wifi" in info:
            rows.append(("Wi-Fi", STATES[info["wifi"]].lower()))
        if "mqtt" in info:
            rows.append(("MQTT", MQTT_STATES[info["mqtt"]].lower()))
        if "restart" in info:
            rows += [("Last start", RESTARTS.get(info["restart"], info["restart"])), ("Running for", running(info))]
    for name, value in rows:
        print(f"{name:<12}{value}")


@command
class BoardList(Command):
    path = ("board", "list")
    working = "Looking for boards"
    help = "List the connected ESP32 boards"
    description = ("Use the ID with --port. It stays the same when the port changes.\n"
                   "In WSL, the list also has the boards that are still on Windows. RSED attaches a shared one when you choose it.")
    examples = ("board list", "board info --port 7c:e8:b1:00:00:01")

    def run(self, args):
        with board_errors():
            found = _list_boards()
        if not found:
            print("No ESP32 found. Connect its native USB port with a data cable.")
        for item in found:
            if not item.shared:
                print(f"To use {item.id} in WSL, run this once in administrator PowerShell: usbipd bind --busid {item.bus}")


@command
class BoardInfo(Command):
    path = ("board", "info")
    working = "Reading the ESP32"
    help = "Show what the ESP32 runs"
    examples = ("board info", "board info --json")

    def add_arguments(self, p):
        port_arg(p)
        p.add_argument("--json", action="store_true", help="Print every value that the firmware reports")

    def run(self, args):
        from .. import board
        with board_errors(args):
            info = board.info(args.port)
        print(json.dumps(info, indent=2)) if args.json else _show(info)


@command
class BoardInstall(Command):
    path = ("board", "install")
    working = "Preparing"
    help = "Put a detector on the ESP32"
    description = ("Built-in detectors need an ESP32-S3 or an ESP32 with two cores, and at least 4 MB of flash. It can be blank.\n"
                   "An INT8 package from 'rsed detectors convert' runs on more chips. The board must already start an\n"
                   "ESP-IDF app. It repeats a short recording when no computer is connected.\n"
                   "RSED saves the current firmware first when this computer has no copy of it.")
    examples = (f"board install {DEFAULT_BUNDLE}", "board install tyto_3.6 --port COM8 --yes",
                "board install rsed_demo_tone_int8 --audio clip.wav")

    def add_arguments(self, p):
        p.add_argument("model", metavar="ID", help="Detector from 'rsed detectors'")
        p.add_argument("--audio", type=Path, metavar="WAV", help="Recording for an INT8 package (default: a demo tone)")
        _write_args(p)

    def run(self, args):
        from .. import board
        with board_errors(args):
            info = board.install(args.model, args.port, audio=args.audio, backup=not args.no_backup, progress=WORK,
                                 confirm=_confirm(args, f"Replace the firmware with {args.model}."))
        print(f"{args.model} runs on the ESP32.")
        _show(info)


@command
class BoardBackup(Command):
    path = ("board", "backup")
    working = "Preparing"
    help = "Copy the whole flash of the ESP32 to this computer"
    description = "The board restarts. A 16 MB flash takes about 90 seconds. Keep the copy private."
    examples = ("board backup",)

    def add_arguments(self, p):
        port_arg(p)

    def run(self, args):
        from .. import board
        with board_errors(args):
            folder = board.backup(args.port, progress=WORK)
        print(folder or "The flash is blank, so there is nothing to back up.")


@command
class BoardBackups(Command):
    path = ("board", "backups")
    help = "List the firmware copies on this computer"
    examples = ("board backups",)

    def run(self, args):
        from .. import board
        from ..deployment.flash import backups
        items = board.backups()
        if not items:
            print("No firmware backup. Make one with 'rsed board backup'.")
            return
        for item in items:
            date = item.created.strftime("%Y-%m-%d %H:%M") if item.created else ""
            name = "  ".join(filter(None, (item.name or "unknown firmware", item.label)))
            print(f"{date}  {item.meta['size'] >> 20:>3} MB  {name}\n                  {item.folder.name}")
        print(f"\nFolder: {backups()}")


def _find(name: str) -> Path:
    from .. import board
    if Path(name).expanduser().is_dir():
        return Path(name).expanduser()
    found = [item.folder for item in board.backups() if item.folder.name.startswith(name)]
    if len(found) != 1:
        raise SystemExit(("More than one backup starts with" if found else "No backup starts with") +
                         f" {name!r}. Run 'rsed board backups' to list them.")
    return found[0]


@command
class BoardRestore(Command):
    path = ("board", "restore")
    working = "Preparing"
    help = "Return a saved firmware to the ESP32"
    description = ("A copy can only go back to the board it came from. RSED checks the board and every byte.")
    examples = ("board restore 20261218T143239Z", "board restore 20261218T143239Z --all")

    def add_arguments(self, p):
        p.add_argument("backup", metavar="BACKUP", help="Folder, or the start of its name from 'rsed board backups'")
        p.add_argument("--all", action="store_true", dest="everything",
                       help="Also return the boot area and the saved settings")
        _write_args(p)

    def run(self, args):
        from .. import board
        folder = _find(args.backup)
        with board_errors(args):
            board.restore(folder, args.port, everything=args.everything, backup=not args.no_backup, progress=WORK,
                          confirm=_confirm(args, f"Restore {folder.name}."))
        print("Restored and verified.")


@command
class BoardErase(Command):
    path = ("board", "erase")
    working = "Preparing"
    help = "Clear the whole flash of the ESP32"
    description = "This removes the bootloader, the app and the saved settings."
    examples = ("board erase",)

    def add_arguments(self, p):
        _write_args(p)

    def run(self, args):
        from .. import board
        with board_errors(args):
            board.erase(args.port, backup=not args.no_backup, progress=WORK,
                        confirm=_confirm(args, "Erase the whole board."))
        print("The flash is blank.")


@command
class BoardMic(Command):
    path = ("board", "mic")
    working = "Waiting for the ESP32"
    help = "Set up the microphone and the alert pin of the ESP32"
    description = ("Without options, show the saved settings. Each option that you give is saved on the board.\n"
                   "The suggested pins are I2S 4, 5, 6 and PDM 42, 41. Connect the microphone with the power off.")
    examples = ("board mic", "board mic --type i2s --clk 4 --ws 5 --din 6 --gain 20 --test",
                "board mic --type pdm --clk 42 --din 41", "board mic --alert-pin 7 --hold 5 --test-alert",
                "board mic --type none")

    def add_arguments(self, p):
        p.add_argument("--type", choices=("i2s", "pdm", "none"), dest="source", help="Microphone type")
        p.add_argument("--clk", type=int, metavar="GPIO", help="Clock (SCK, BCLK or CLK)")
        p.add_argument("--ws", type=int, metavar="GPIO", help="Word select of an I2S microphone (WS or LRCL)")
        p.add_argument("--din", type=int, metavar="GPIO", help="Data (SD, DOUT or DAT)")
        p.add_argument("--channel", choices=("left", "right"), help="Left when the L/R pin is on GND")
        p.add_argument("--gain", type=int, metavar="DB", dest="gain_db", help="Amplification in dB")
        p.add_argument("--alert-pin", type=int, metavar="GPIO", help="GPIO that is active during an alert, -1 for none")
        p.add_argument("--alert-level", choices=("high", "low"), help="Level of the pin during an alert")
        p.add_argument("--hold", type=int, metavar="SECONDS", dest="hold_s", help="How long the pin stays active")
        p.add_argument("--test", action="store_true", help="Listen for 3 seconds and print the highest level")
        p.add_argument("--test-alert", action="store_true", help="Activate the alert pin for 2 seconds")
        port_arg(p)

    def run(self, args):
        from dataclasses import replace
        from struct import error as struct_error
        from time import sleep
        from .. import board
        from ..reallife.board_mic import NO_SUPPORT, level, wiring
        given = {name: getattr(args, name) for name in ("source", "clk", "ws", "din", "gain_db", "alert_pin", "hold_s")
                 if getattr(args, name) is not None}
        if args.channel:
            given["right"] = args.channel == "right"
        if args.alert_level:
            given["alert_low"] = args.alert_level == "low"
        with board_errors(args), board.connect(args.port) as device:
            info = device.info()
            if "mic" not in info:
                raise ValueError(NO_SUPPORT)
            saved = settings = device.settings()
            if given:
                source = given.get("source", saved.source)
                pins = dict(clk=-1, ws=-1, din=-1) if source == "none" else {} if source == saved.source else wiring(source, info)
                settings = replace(saved, **{**pins, **given})
                if problem := settings.problem(info):
                    raise ValueError(problem)
                try:
                    settings.pack()
                except struct_error as exc:
                    raise ValueError("A value is out of range.") from exc
                device.apply(settings, save=True)
                print("Saved on the board.")
            if args.test:
                if settings.source == "none":
                    raise ValueError("Choose a microphone with --type first.")
                print("Listening for 3 seconds. Clap near the microphone.", flush=True)
                peak = level(device, settings)
                print("No signal. Check the wiring, the GPIO numbers and the channel." if not peak else
                      f"Highest level {20 * log10(peak / 32768):.0f} dBFS. A loud clap should reach about -10.")
            if args.test_alert:
                if settings.alert_pin < 0:
                    raise ValueError("Choose a pin with --alert-pin first.")
                print(f"GPIO {settings.alert_pin} is active for 2 seconds.", flush=True)
                # The idle level of the opposite setting is the alert level.
                device.apply(replace(settings, alert_low=not settings.alert_low))
                sleep(2)
                device.apply(settings)
        if not (given or args.test or args.test_alert):
            if settings.source == "none":
                print("Microphone  not set up")
            else:
                pins = f"clock {settings.clk}, " + (f"word select {settings.ws}, " if settings.source == "i2s" else "")
                print(f"Microphone  {settings.source.upper()}, {pins}data {settings.din}, "
                      f"{'right' if settings.right else 'left'} channel, gain {settings.gain_db} dB")
            print("Alert pin   " + (f"GPIO {settings.alert_pin}, {'low' if settings.alert_low else 'high'} for "
                                    f"{settings.hold_s} s" if settings.alert_pin >= 0 else "none"))


@command
class BoardWifi(Command):
    path = ("board", "wifi")
    working = "Reading the ESP32"
    help = "Connect the ESP32 to a Wi-Fi network"
    description = ("Without options, show the network and its state. With --name, the command asks for the password and saves\n"
                   "both on the board. A script can send the password on the standard input. The ESP32 only uses 2.4 GHz.\n"
                   "The board never sends the password back, but a firmware backup of the board contains it.")
    examples = ("board wifi", 'board wifi --name "My network"', "board wifi --name Cafe --open", "board wifi --forget")

    def add_arguments(self, p):
        choice = p.add_mutually_exclusive_group()
        choice.add_argument("--name", metavar="NAME", help="Name of the network (SSID)")
        choice.add_argument("--forget", action="store_true", help="Remove the saved network from the board")
        p.add_argument("--open", action="store_true", help="The network has no password")
        port_arg(p)

    def run(self, args):
        from getpass import getpass
        from .. import board
        from ..reallife.board_wifi import NO_NAME, NO_PASSWORD, PROBLEMS, details, join, read
        from ..runtime.board import wifi_settings
        if args.open and not args.name:
            raise SystemExit("Name the network with --name.")
        password = ""
        with board_errors(args):
            if args.name is not None and not args.open:
                password = (WORK.ask(f"Password of {args.name}: ", getpass) if sys.stdin.isatty() else
                            sys.stdin.readline().rstrip("\r\n"))
            if args.name is not None:
                if not args.name or not (password or args.open):
                    raise ValueError(NO_PASSWORD.replace("choose a network without a password", "add --open")
                                     if args.name else NO_NAME)
                wifi_settings(args.name, password)  # Refuse a wrong length before the board is needed.
            with board.connect(args.port) as device:
                now = read(device)
                if args.forget:
                    device.forget_wifi()
                    print("The board forgot its network.")
                    return
                if args.name is not None:
                    WORK(f"Connect to {args.name}")
                    now = join(device, args.name, password)
                    print("Saved on the board.")
        for name, value in details(now):
            print(f"{name:<18}{value}")
        if now.problem and now.state != "joined":
            print(PROBLEMS[now.problem])
            print("The board tries again on its own.")


@command
class BoardMqtt(Command):
    path = ("board", "mqtt")
    working = "Reading the ESP32"
    help = "Choose the MQTT server that gets the alerts of the ESP32"
    description = ("Without options, show the server and its state. With --server, save a server on the board. The connection always\n"
                   "uses TLS. With --user, the command asks for the password. A script can send it on the standard input.\n"
                   "The board never sends the password back, but a firmware backup of the board contains it.")
    examples = ("board mqtt", "board mqtt --server mqtt.example.com --user ward-3",
                "board mqtt --server 192.168.1.10:8883 --ca ca.crt", "board mqtt --test", "board mqtt --forget")

    def add_arguments(self, p):
        choice = p.add_mutually_exclusive_group()
        choice.add_argument("--server", metavar="HOST[:PORT]", help="Name or IPv4 address of the server. The usual port is 8883")
        choice.add_argument("--test", action="store_true", help="Send a test message to the server and wait for its confirmation")
        choice.add_argument("--forget", action="store_true", help="Remove the saved server from the board")
        p.add_argument("--user", metavar="NAME", help="User name on the server")
        p.add_argument("--ca", metavar="FILE", help="Certificate of your own authority (PEM or DER). A public one needs no file")
        port_arg(p)

    def run(self, args):
        from getpass import getpass
        from .. import board
        from ..reallife.board_mqtt import NO_PASSWORD, TESTS, advice, details, parse, read, send_test, use
        from ..runtime.board import mqtt_settings
        if args.server is None and (args.user is not None or args.ca is not None):
            raise SystemExit("Name the server with --server.")
        with board_errors(args):
            if args.server is not None:
                host, number = parse(args.server)
                mqtt_settings(host, number, args.user or "", "", args.ca)  # Refuse a mistake before the question.
                password = ""
                if args.user:
                    password = (WORK.ask(f"Password of {args.user}: ", getpass) if sys.stdin.isatty() else
                                sys.stdin.readline().rstrip("\r\n"))
                    if not password:
                        raise ValueError(NO_PASSWORD)
                mqtt_settings(host, number, args.user or "", password, args.ca)
            with board.connect(args.port) as device:
                now = read(device)
                if args.forget:
                    device.forget_mqtt()
                    print("The board forgot its server.")
                    return
                if args.test:
                    WORK("Send a test message")
                    now = send_test(device)
                if args.server is not None:
                    WORK(f"Connect to {host}")
                    now = use(device, host, number, args.user or "", password, args.ca)
                    print("Saved on the board.")
        for name, value in details(now):
            print(f"{name:<18}{value}")
        for text in advice(now):
            print(text)
        if args.test:
            if now.test != "confirmed":
                raise SystemExit(TESTS[now.test])
            print(TESTS[now.test])


@command
class BoardAlerts(Command):
    path = ("board", "alerts")
    working = "Reading the ESP32"
    help = "Read the alerts that the ESP32 heard without the computer"
    description = "Move the alerts from the board into the alert log of the active workspace, then show the newest rows."
    examples = ("board alerts",)

    def add_arguments(self, p):
        port_arg(p)
        p.add_argument("--store", default="real_life", metavar="NAME", help="Named workspace (default: active workspace)")

    def run(self, args):
        from .. import board
        from ..reallife.monitor import NO_TIME, read_log
        from ..recordings import RecordingStore
        log = RecordingStore.named(args.store).alert_log
        with board_errors(args):
            count = board.read_alerts(args.port, log)
        print(f"{count} new alert{'' if count == 1 else 's'} from the ESP32")
        for row in read_log(log, 20):
            if row["event"] == "alert":
                print(f"  {row['time']}  {row['sound']:<14}{row['profile']:<10}{row['device']}"
                      + ("  silenced" if row["silenced"] else "")
                      + ("  heard earlier, time unknown" if row["note"] == NO_TIME else ""))
        print(f"Log: {log}")
