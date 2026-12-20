"""Draw the pictures of the README pages and the guides: the whole app, with numbered arrows in the guides.

    .venv/bin/python docs/screenshots.py en            # every picture of the English guides
    .venv/bin/python docs/screenshots.py vi mic-pins   # the Vietnamese pictures whose name contains this text

The script needs the `desktop` extra and Chrome or Chromium (set CHROME to its path if it is not found).
It runs the real app in a temporary folder. The ESP32, the microphone and the folder names are stand-ins, so it
needs no hardware and shows nothing about your computer. Detection results come from the bundled samples.
"""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from html import escape
from pathlib import Path
from tempfile import gettempdir
from threading import Event
from types import SimpleNamespace

LANG = sys.argv[1] if len(sys.argv) > 1 else ""
if LANG not in ("en", "vi"):
    raise SystemExit("Choose a language: en or vi")
OUT = Path(__file__).resolve().parent / "images" / LANG
SOUNDS = {"en": "sounds", "vi": "am-thanh"}[LANG]  # The folder that the guides create.
SIZE = (124, 36)
MARGIN = 56  # Room for the arrows at the left edge.
MARK = "#d6002a"
FONTS = "Cascadia Mono, Ubuntu Sans Mono"  # The browser picks a font for the missing accents.
ROOT = Path(gettempdir(), "rsed-docs")  # The file picker shows this path.
ROOT.mkdir()
os.environ.update(RSED_HOME=str(ROOT / "RSED"), RSED_DETECTOR_DIR=str(ROOT / "packages"), XDG_CONFIG_HOME=str(ROOT / "config"))
os.environ.pop("RSED_WORKSPACE", None)
os.environ.pop("NO_COLOR", None)  # Textual draws in gray with this variable.

import numpy as np  # noqa: E402

PORT = "COM8"
S3 = dict(chip="esp32s3", mac="00:00:00:00:00:01", size=1 << 24, octal=True, revision=2)


@dataclass
class Mark:
    """What an arrow points at: a widget (#id) or a text on the screen. `side` is where the arrow comes from."""
    target: str
    side: str = "left"
    length: int | None = None
    row: int | None = None   # A row of a table, 0 is the first one under the header.
    nth: int = 0             # Which match of a text, -1 is the last.
    shift: float = .5        # Where the arrow touches the box, from 0 to 1.


# --- stand-ins for the hardware -------------------------------------------------------------------------------------

class Board:
    """An ESP32 that answers the app. `model` is what it runs, None is a blank board."""
    def __init__(self):
        from rsed.runtime.board import MicSettings
        self.model, self.alerts, self.present = None, 0, True
        self.mic = MicSettings()

    def info(self):
        from rsed.detector import DetectorSpec, bundle_path
        from rsed.detector.spec import SPEC_FILE, sha256
        if self.model is None:
            raise RuntimeError("no reply")
        memory = dict(chip="esp32s3", serial_port=PORT, internal_total="295115", internal_free="76967",
                      psram_total="8388608", psram_free="4550712")
        bundle = bundle_path(self.model)
        spec = DetectorSpec.load(bundle)
        feature = spec.files_sha256[spec.feature_model]
        return dict(memory, detector=spec.name, bundle_sha256=sha256(bundle / SPEC_FILE), feature_model_sha256=feature,
                    model_sha256=feature, model_ok="1", arena="554088", arena_reserved="1048576", inference_cores="1",
                    sites=list(spec.sites), hazards=list(spec.keys), mic=self.mic.source, mic_dropped="0",
                    mic_overflows="0", events=str(self.alerts))

    def settings(self):
        return self.mic

    def apply(self, settings, *, save=False):
        self.mic = settings

    def events(self, keep=0):
        from rsed.runtime.board import BoardEvent
        found = [BoardEvent(60 * i, 0, 1 << 1, 1 << 1) for i in range(self.alerts)]
        if keep:
            self.alerts = 0
        return 400, 0, found


board = Board()
saved: list = []


def install_stand_ins() -> None:
    from rsed.deployment import archive, jobs
    from rsed.reallife import microphone
    from rsed.tui import board_mic, connection, doctor, services

    @contextmanager
    def connected(port, **options):
        if not board.present:
            raise connection.ConnectionIssue(connection.NO_BOARD)
        if board.model is None:
            raise connection.ConnectionIssue(connection.WRONG_FIRMWARE)
        yield PORT, board

    def probe(port, *, current=None):
        with connected(port):
            return board.info()

    def run(action, port, watch, *, folder=None, block=None, model=None, unsaved=None):
        import time
        steps = {"check": ["Identify chip and read protection settings", "Compare with saved backups"],
                 "install": ["Check current flash against backup", "Write detector firmware", "Verify written sectors"]}
        step = ROOT / "step"
        step.write_text("1 Identify chip and read protection settings", encoding="utf-8")
        watch(step)
        for number, text in enumerate(steps.get(action, ["Identify chip and read protection settings"]), 1):
            step.write_text(f"{number} {text}", encoding="utf-8")
            time.sleep(.05)
            if action == "install" and number == 2:
                board.writing.set()
                board.go.wait(20)
        watch(None)
        if action == "check":
            return dict(board=S3, port=PORT, blank=board.model is None, folder=board.saved, boot=board.model is None)
        if action == "install":
            board.model = model
            return dict(info=board.info())
        raise RuntimeError(action)

    def replay(store, slug, model, port, progress=None):
        """The real board gives the same alerts for this sample, so reuse the PC result."""
        from rsed.recordings import write_json
        doc = services.read_json(store.model_file(slug, model))
        doc["performance"].update(max_step_ms=347.9, hop_ms=1000., tensor_arena_bytes=554088)
        doc["board"] = dict(ms_median=dict(mel=41.5, invoke=302.5, detector=1.7), ms_max=dict(mel=42., invoke=303., detector=1.8),
                            comparison=dict(windows=9))
        doc["inference"] = dict(doc.get("inference") or {}, runtime="TFLite Micro", hardware="ESP32-S3")
        write_json(store.model_file(slug, model + "_board"), doc)
        return board.info(), doc

    def doctor_run(command, **options):
        """Doctor starts a new process. Hide the boards of this computer there."""
        code = ("import runpy, serial.tools.list_ports as ports; ports.comports = lambda *a, **k: []; "
                "runpy.run_module('rsed.tui.doctor', run_name='__main__')")
        return subprocess.run([sys.executable, "-c", code, *command[3:]], **options)

    doctor.subprocess = SimpleNamespace(run=doctor_run)
    connection.connected = connected
    connection.candidates = lambda: [PORT] if board.present else []
    connection.board_mac = lambda port: S3["mac"]
    services.connected, services.probe, services.replay = connected, probe, replay
    connection.probe = probe
    jobs.run = run
    archive.saved = lambda: list(saved)
    microphone.microphones = lambda: [microphone.Microphone(name, "unused", ()) for name in
                                      ("Microphone (USB Audio)", "Microphone Array (Realtek Audio)")]
    microphone.blocks = blocks
    board_mic.level = lambda device, settings: 10400
    board.saved, board.writing, board.go = "", Event(), Event()


def blocks(mic, stop):
    """The glass sample, then silence until the app stops listening."""
    from rsed.audio import load_audio, to_int16
    from rsed.samples import SAMPLES
    pcm = to_int16(load_audio(SAMPLES["glass_break"], 32000))
    for at in range(0, len(pcm), 3200):
        yield pcm[at:at + 3200]
    while not stop.wait(.05):
        yield np.zeros(320, np.int16)


# --- drawing --------------------------------------------------------------------------------------------------------

def rows_of(app) -> list[str]:
    return [strip.text for strip in app.screen._compositor.render_strips()]


def find(app, mark: Mark) -> tuple[int, int, int, int]:
    """x, y, width and height in cells."""
    from textual.widgets import Button, Input, Select
    if mark.target.startswith("#"):
        # A dialog leaves the page below it visible.
        widget = next(found for screen in reversed(app.screen_stack) for found in screen.query(mark.target))
        region = widget.region
        x, y, width, height = region
        if mark.row is not None:
            y, height = y + 1 + mark.row - round(widget.scroll_y), 1
        elif isinstance(widget, (Button, Input, Select)):
            return x, y, width, height
        # Leave out the empty part on the right.
        used = max(len(row[x:x + width].rstrip(" │▐")) for row in rows_of(app)[y:y + height])
        return x, y, min(width, used + 1), height
    found = [(row.index(mark.target), y) for y, row in enumerate(rows_of(app)) if mark.target in row]
    if not found:
        raise LookupError(f"{mark.target!r} is not on the screen:\n" + "\n".join(rows_of(app)))
    x, y = found[mark.nth]
    return x, y, len(mark.target), 1


def annotate(app, marks: list[Mark]) -> tuple[str, int, int]:
    svg = app.export_screenshot(title="RSED")
    cell_w, cell_h = 12.2, 24.4
    left, top = map(float, re.search(r'<g transform="translate\(([\d.]+), ([\d.]+)\)" clip-path', svg).groups())
    width, height = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    svg = re.sub(r"@font-face \{.*?\}", "", svg, flags=re.S)
    svg = re.sub(r"font-family: [^;]*;", f"font-family: {FONTS};", svg)
    svg = svg.replace('textLength="', 'lengthAdjust="spacingAndGlyphs" textLength="')  # Keeps the accents in place.
    if not marks:  # The README can have a dark background, so the corners get the color of the window frame.
        return svg.replace("<svg ", '<svg style="background:#292929" ', 1), round(width), round(height)
    svg = svg.replace(f'viewBox="0 0 {width:g} {height:g}"', f'viewBox="{-MARGIN} 0 {width + MARGIN:g} {height:g}"')
    shapes = [f'<defs><marker id="tip" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="4.2" markerHeight="4.2" '
              f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{MARK}"/></marker></defs>']
    for number, mark in enumerate(marks, 1):
        x, y, w, h = find(app, mark)
        x0, y0 = left + x * cell_w - 4, top + y * cell_h - 1
        w0, h0 = w * cell_w + 8, h * cell_h + 4
        reach = mark.length or (38 if mark.side in ("left", "right") else 29)
        tip, tail = {
            "down": ((x0 + w0 * mark.shift, y0 + h0 + 2), (0, reach)), "up": ((x0 + w0 * mark.shift, y0 - 2), (0, -reach)),
            "right": ((x0 + w0 + 2, y0 + h0 * mark.shift), (reach, 0)), "left": ((x0 - 2, y0 + h0 * mark.shift), (-reach, 0)),
        }[mark.side]
        bx, by = tip[0] + tail[0], tip[1] + tail[1]
        line = f'x1="{bx:.1f}" y1="{by:.1f}" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}"'
        shapes += [
            f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w0:.1f}" height="{h0:.1f}" rx="7" fill="none" stroke="{MARK}" stroke-width="3.5"/>',
            f'<line {line} stroke="#fff" stroke-width="10"/>',
            f'<line {line} stroke="{MARK}" stroke-width="5" marker-end="url(#tip)"/>',
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="17" fill="{MARK}" stroke="#fff" stroke-width="3"/>',
            f'<text x="{bx:.1f}" y="{by + 7:.1f}" text-anchor="middle" font-family="DejaVu Sans, Arial, sans-serif" '
            f'font-size="20" font-weight="bold" fill="#fff">{number}</text>']
    return svg.replace("</svg>", "".join(shapes) + "</svg>"), round(width + MARGIN), round(height)


def browser() -> str:
    cached = sorted(Path.home().glob(".cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"))
    found = os.environ.get("CHROME") or next(filter(None, map(shutil.which, (
        "chromium", "chromium-browser", "google-chrome", "chrome"))), None) or (str(cached[-1]) if cached else None)
    if not found:
        raise SystemExit("Install Chrome or Chromium, or set CHROME to its path.")
    return found


def draw(name: str, svg: str, width: int, height: int) -> None:
    page = ROOT / "page.html"
    page.write_text(f'<!doctype html><meta charset="utf-8"><title>{escape(name)}</title>'
                    f'<style>body{{margin:0;background:#fff}}svg{{display:block;width:{width}px}}</style>{svg}', encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{name}.png"
    subprocess.run([browser(), "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={width},{height}", f"--screenshot={target}", page.as_uri()], check=True, capture_output=True)
    try:
        from PIL import Image
    except ImportError:
        pass
    else:
        with Image.open(target) as image:
            image.convert("RGB").quantize(256, Image.Quantize.MAXCOVERAGE, kmeans=4, dither=Image.Dither.NONE).save(target, optimize=True)
    print(f"{target.name}  {target.stat().st_size / 1000:.0f} kB", flush=True)


# --- the walk through the app ---------------------------------------------------------------------------------------

class Walk:
    def __init__(self, app, pilot, wanted):
        self.app, self.pilot, self.wanted, self.names = app, pilot, wanted, []

    async def settle(self) -> None:
        await self.pilot.pause()
        for _ in range(3000):
            if not self.app.busy and not self.app.workers:
                break
            await asyncio.sleep(.02)
        await self.pilot.pause()
        await self.pilot.pause()

    async def press(self, *keys) -> None:
        for key in keys:
            await self.pilot.press(key)
            await self.settle()

    async def click(self, selector) -> None:
        self.app.screen.query_one(selector).press()
        await self.settle()

    async def row(self, table, text) -> None:
        """Put the cursor on the row that has `text` in its first column."""
        grid = self.app.screen.query_one(table)
        for number in range(grid.row_count):
            if text in str(grid.get_row_at(number)[0]):
                grid.move_cursor(row=number, animate=False)
                grid.focus()
                await self.settle()
                return
        raise LookupError(text)

    async def row_option(self, text) -> None:
        """Choose an entry of a list in a dialog."""
        from textual.widgets import OptionList
        options = self.app.screen.query_one(OptionList)
        options.highlighted = next(i for i in range(options.option_count)
                                   if text in str(options.get_option_at_index(i).prompt))
        options.focus()
        await self.press("enter")

    async def until(self, ready) -> None:
        for _ in range(1500):
            if ready():
                return
            await asyncio.sleep(.02)
        raise TimeoutError

    def shot(self, name, *marks) -> None:
        self.names.append(name)
        self.app.clear_notifications()
        if not self.wanted or self.wanted in name:
            draw(name, *annotate(self.app, list(marks)))


def samples() -> None:
    """A small folder of the user: three recordings, one label file."""
    from rsed.samples import SAMPLES
    folder = Path.cwd()
    for name, path in SAMPLES.items():
        shutil.copy(path, folder / f"{name}{path.suffix}")
    (folder / "glass_break.json").write_text('{"events": [{"hazard": "glass_break", "start": 4.5, "end": 7}]}', encoding="utf-8")


async def local_guide(w: Walk) -> None:
    app, press, shot = w.app, w.press, w.shot
    shot("terminal")  # The README pages show the app without arrows.
    shot("home", Mark("#nav", "down", shift=.93), Mark("#sample", "down", shift=.8), Mark("#doctor"), Mark(app.tr("1–8 Pages")))
    await press("ctrl+r")
    shot("doctor", Mark("✓", "left", 60), Mark("Esc"))
    await press("escape")
    from rsed import ffmpeg
    complete, build = ffmpeg.complete, ffmpeg.build
    ffmpeg.complete, ffmpeg.build = lambda: False, lambda: ffmpeg.BUILDS["win32", "x64"]
    await press("f2")
    app.screen.query_one("#ffmpeg-install").focus()
    await w.settle()
    shot("extra-features", Mark(start(w, "FFmpeg: microphone of the computer, sound playback, video, M4A and AAC"), "left", 60),
         Mark("#ffmpeg-state", "left", 60), Mark("#ffmpeg-install", "down"))
    ffmpeg.complete, ffmpeg.build = complete, build
    await press("escape", "2")
    await w.row("#models", "strix_4.0")
    await press("enter")
    shot("detectors", Mark("#nav-2", "down"), Mark("● strix_4.0"), Mark("#details"))
    await press("1", "s")
    await w.until(lambda: app.alerts)
    await press("3")
    shot("sample-result", Mark("#clips", row=0), Mark("#run", "up"), Mark("#events", row=0))
    await press("enter", "n")
    shot("timeline", Mark("#plot", "left", 70), Mark("#event-summary", "left", 70), Mark("#preview-play", "left", 70))
    await press("escape")
    if app.focused.id == "events":
        await press("escape")
    await press("a")
    app.screen.query_one("#files").focus()
    await press("down", "down", "space")
    shot("add-files", Mark("#file-path", "left", 60), Mark("glass_break.mp3", "left", 60), Mark("#add-files", "left", 60),
         Mark("#add-folder", "down"))
    await press("escape", "4", "d")
    app.screen.query_one("#files").focus()
    shot("add-folder", Mark("#file-path", "left", 60), Mark("#folder-name", "left", 60), Mark("#add-folder", "down"))
    await w.click("#add-folder")
    shot("score-detector", Mark("strix_4.0", nth=-1, length=60))
    await w.row_option("strix_4.0")
    shot("score-run", Mark(start(w, "{count} files with event labels. Only these files contribute to accuracy.", count=1), "left", 60), Mark("#run-dataset", "down"))
    await w.click("#run-dataset")
    app.query_one("#dataset-folders").focus()
    await w.settle()
    shot("score-table", Mark("#dataset-folders", row=1), Mark("#dataset", "up"), Mark("#scores", row=0), Mark("#score-info"))
    await press("6")
    shot("listen-setup", Mark("#mic-device-label"), Mark("#mic-target-label", "right"), Mark("#mic-keep-label"), Mark("#mic-start"), Mark("#mic-alerts", "down"))
    await press("ctrl+n")
    shot("listen-alerts", Mark("#alert-profile", "right"), Mark("#alert-sounds", "right"), Mark("#alert-ways", "right"), Mark("#alert-try", "down"), Mark("#alert-save", "left", 60))
    await press("escape")
    app.query_one("#mic-keep").value = "alerts"
    await w.settle()
    await pilot_press(w, "r")
    await w.until(lambda: app.mic.count and app.mic.heard > 9)
    shot("listen-running", Mark("#mic-level"), Mark("#mic-window"), Mark("#mic-history"), Mark("#mic-stop"))
    await press("escape")
    await press("ctrl+e")
    shot("listen-log", Mark("#alert-log-rows", "left", 60, row=1), Mark("#alert-open", "left", 60), Mark("#alert-folder", "down"))
    await press("escape")


def start(w: Walk, text: str, **values) -> str:
    """The start of a message in the language of the pictures. A dialog can break a longer text into lines."""
    known = w.app.tr(text, **{"name": "\n", "port": "\n", "time": "\n", **values}).split("\n")[0]
    words = known.split(". ")[0].rstrip(".").split()
    return " ".join(words if len(words) <= 5 else words[:3])


async def pilot_press(w: Walk, key: str) -> None:
    """Press a key that starts a job without an end."""
    await w.pilot.press(key)
    await w.pilot.pause()


async def board_guide(w: Walk) -> None:
    app, press, shot = w.app, w.press, w.shot
    board.present = True
    await press("5", "u")
    shot("esp32-new", Mark("#nav-5", "down"), Mark("#port"), Mark("#probe"), Mark("#edit-port", "up"), Mark("#device"))
    await press("2")
    await w.row("#models", "strix_4.0")
    shot("esp32-choose", Mark("● strix_4.0"), Mark("ESP32", "right", nth=1), Mark("#flash-detector"))
    await press("f")
    shot("esp32-confirm", Mark(start(w, "The board is blank. Write {name} with a bootloader and partition table to {port}. Keep USB connected."), "left", 60), Mark("#write-now", "down"))
    app.screen.query_one("#write-now").press()
    await w.until(board.writing.is_set)
    await asyncio.sleep(1)
    await w.pilot.pause()
    shot("esp32-writing", Mark("#model-progress"))
    board.go.set()
    await w.settle()
    shot("esp32-done", Mark(start(w, "{name} is running. Open page 4 to test it.", name="strix_4.0"), "left", 60))
    await press("escape", "5")
    shot("esp32-info", Mark("#device"), Mark("#board-details"), Mark("#backup-firmware"), Mark("#restore-firmware", "down"), Mark("#erase-board", "down"))
    await press("3")
    app.query_one("#clips").focus()
    await press("b")
    shot("esp32-compare", Mark("#clips", row=0), Mark("#both", "up"), Mark("#device-verdict"), Mark("#events", row=0))
    await press("6")
    app.query_one("#mic-keep").value = "all"
    app.query_one("#mic-device").value = 2
    await w.settle()
    shot("esp32-mic-select", Mark("#mic-device-label"), Mark("#mic-state"), Mark("#mic-board", "down"))
    await press("ctrl+b")
    app.screen.query_one("#source").value = "i2s"
    app.screen.query_one("#alert_pin").value = "7"
    await w.settle()
    await w.click("#board-mic-test")
    shot("esp32-mic-pins", Mark("#row-source", "left", 60), Mark("#row-clk", "left", 60), Mark("#row-alert_pin", "left", 60),
         Mark("#board-mic-test", "down"), Mark("#board-mic-note", "right"), Mark("#board-mic-save", "left", 60))
    await w.click("#board-mic-save")
    app.query_one("#mic-target").value = "board"
    board.alerts = 2
    await press("5", "u", "6")
    shot("esp32-mic-listen", Mark("#mic-device-label"), Mark("#mic-target-label", "right"), Mark("#mic-start"), Mark("#mic-state"), Mark("#mic-log", "down"))
    await press("ctrl+e")
    shot("esp32-mic-log", Mark("#alert-board", "down"))
    await press("escape")
    board.saved = ""
    await press("2")
    await w.row("#models", "tyto_3.6")
    await press("f")
    shot("esp32-backup", Mark("#backup-yes", "left", 60), Mark("#backup-no", "down"))
    await press("escape")
    await backups(w)
    await packages(w)


async def backups(w: Walk) -> None:
    from rsed.deployment.archive import Backup
    for number, name in enumerate(("strix_4.0", "tyto_3.6")):
        saved.append(Backup(ROOT / f"2026121{9 - number}T0{3 + number}1500Z-000000000001-ban{number}",
                            dict(S3, created=f"2026121{9 - number}T0{3 + number}1500Z", label=""), name, ""))
    await w.press("5")
    await w.click("#restore-firmware")
    w.shot("esp32-backups", Mark("#backups", "left", 60, row=0), Mark("#backup-restore", "left", 60), Mark("#backup-delete", "down"))
    board.saved = str(saved[0].folder)
    await w.press("enter")
    w.shot("esp32-restore", Mark(start(w, "Restore {name} from {time} to {port}. Keep power and USB connected.", name="strix_4.0"), "left", 60), Mark("#write-now", "down"))
    await w.press("escape")
    await w.click("#erase-board")
    w.shot("esp32-erase", Mark(start(w, "Erase the whole board?"), "left", 60), Mark("#write-now", "down"))
    await w.press("escape")


async def packages(w: Walk) -> None:
    app, press, shot = w.app, w.press, w.shot
    await press("2", "f7")
    shot("package-install", Mark("#file-path", "left", 60), Mark("#install-demo", "left", 60))
    await w.click("#install-demo")
    if len(app.screen_stack) > 1:
        await press("escape")
    await press("8")
    shot("int8-convert", Mark("#nav-8", "down"), Mark("#convert-models", row=0), Mark("#convert-int8"))
    await press("ctrl+k")
    shot("int8-calibration", Mark("#demo-calibration", "down"), Mark("#file-calibration", "down"))
    await w.click("#demo-calibration")
    await press("escape")
    shot("int8-flash", Mark("#convert-models", row=0), Mark("#deploy-model", "up"), Mark("#benchmark-int8"))
    await w.click("#deploy-model")
    shot("int8-audio", Mark("#flash-demo", "down"), Mark("#flash-file", "down"))
    await press("escape")


async def score_folder(w: Walk, folder: Path, model: str) -> None:
    await w.press("4")
    if not any(str(folder) in d.folder for d in w.app.datasets):
        await w.press("d")
        w.app.screen.query_one("#file-path").value = str(folder)
        await w.press("enter")
    else:
        w.app.query_one("#dataset-folders").move_cursor(row=1)
        w.app.query_one("#dataset-folders").focus()
        await w.press("enter")
    await w.row_option(model)
    await w.click("#run-dataset")


async def compare_guide(w: Walk) -> None:
    from rsed.workspace import Project
    app, press, shot = w.app, w.press, w.shot
    await press("7")
    shot("compare-open", Mark("#nav-7", "down"), Mark("#pair-a"), Mark("#pair-b", "up", shift=.8), Mark("#pair-p"), Mark("#pair-r", "down"), Mark("#pair-scope"))
    await press("a")
    shot("compare-choose", Mark("tyto_3.6", "left", 60))
    await w.row_option("tyto_3.6")
    await press("r")
    shot("compare-run", Mark("tyto_3.6", "left", 60, nth=-1), Mark(app.tr("Run and compare"), "down"))
    await w.click("#prepare-pair")
    shot("compare-result", Mark("#pair-summary"), Mark("#pair-notes"), Mark("#pair-grid", row=0), Mark("#pair-f", "down", shift=.85), Mark("#pair-x", "down"))
    await press("n")
    shot("compare-recordings", Mark("#picker-list", "left", 60), Mark("#picker-all", "down"), Mark("#picker-done", "left", 60))
    await press("escape", "f6", "n", "space", "down", "space")
    shot("queue-recordings", Mark("#picker-list", "left", 60), Mark("#picker-find", "left", 60), Mark("#picker-done", "left", 60))
    await press("escape")
    other = {"en": "Test room", "vi": "Phòng thử"}[LANG]
    Project.open(other, create=True).activate()
    app.store.project.activate()
    await press("1", "f10")
    shot("workspace", Mark("#workspace", "down"), Mark(app.tr("Create workspace"), "left", 60), Mark(other, "right"))
    await press("escape", "7")
    app.comparisons.grid.focus()
    await press("enter")
    shot("compare-listen", Mark("#pair-plot", "left", 60), Mark("#pair-play", "left", 60), Mark("#pair-listen-a", "left", 60), Mark("#pair-listen-b", "right"))
    await press("escape", "i")
    shot("compare-sounds", Mark("glass_break", "left", 60))
    await press("escape")
    for model in ("tyto_3.6", "strix_4.0"):
        await score_folder(w, ROOT / SOUNDS, model)
    await press("7", "f5")
    if not app.comparisons.settings.published:
        await press("s")
    shot("compare-folders", Mark("#pair-s"), Mark("#pair-n", "right"), Mark("#pair-a"), Mark("#pair-b", "up", shift=.8), Mark("#pair-r", "down"))


async def custom_guide(w: Walk) -> None:
    app, press, shot = w.app, w.press, w.shot
    await press("2", "f7")
    app.screen.query_one("#file-path").value = str(ROOT / "beeps.zip")
    await w.settle()
    shot("custom-install", Mark("#file-path", "left", 60))
    await press("enter")
    if len(app.screen_stack) > 1:
        await press("escape")
    await w.row("#models", "beeps")
    await press("enter")
    shot("custom-select", Mark("● beeps"), Mark("#details"))
    await score_folder(w, ROOT / "beeps" / "test", "beeps")
    shot("custom-score", Mark("#dataset-folders", row=1), Mark("#scores", row=0), Mark("#score-info"))
    await press("3", "a")
    app.screen.query_one("#file-path").value = str(ROOT / "beeps" / "test" / "clip_01.wav")
    await press("enter")
    app.query_one("#clips").focus()
    await press("r")
    shot("custom-recording", Mark("#clips", row=0), Mark("#run", "up"), Mark("#events", row=0))


async def main() -> None:
    from rsed.tui.app import RsedApp
    install_stand_ins()
    examples = Path(__file__).resolve().parents[1] / "examples" / "detectors"
    shutil.copy(examples / "beeps.zip", ROOT)
    subprocess.run([sys.executable, examples / "make_beeps.py"], cwd=ROOT, check=True)
    (ROOT / SOUNDS).mkdir()
    os.chdir(ROOT / SOUNDS)
    samples()
    count = 0
    for number, guides in enumerate(((local_guide, board_guide), (compare_guide,), (custom_guide,))):
        # Each group starts with an empty project.
        os.environ.update(RSED_HOME=str(ROOT / f"RSED{number or ''}"), RSED_DETECTOR_DIR=str(ROOT / f"packages{number or ''}"))
        board.present = False
        app = RsedApp(lang=LANG, theme="paper", port="auto")
        async with app.run_test(size=SIZE) as pilot:
            w = Walk(app, pilot, sys.argv[2] if len(sys.argv) > 2 else "")
            await w.settle()
            try:
                for guide in guides:
                    await guide(w)
            except Exception:
                print("\n".join(rows_of(app)))
                raise
            finally:
                board.go.set()
                app.mic.stop.set()
            count += len(w.names)
    print(count, "pictures")


if __name__ == "__main__":
    home = Path.cwd()
    try:
        asyncio.run(main())
    finally:
        os.chdir(home)
        shutil.rmtree(ROOT, ignore_errors=True)
