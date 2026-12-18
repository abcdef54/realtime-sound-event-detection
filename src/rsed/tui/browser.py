"""Keyboard and mouse file selection with a direct path field for pasted paths."""
from __future__ import annotations

import os
import shlex
from pathlib import Path

from rich.text import Text
from textual import events, on
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, OptionList, Select, Static

from .services import CONTAINERS, audio_path

EXTENSIONS = CONTAINERS | {".wav", ".flac", ".mp3", ".ogg", ".opus", ".aif", ".aiff", ".au", ".oga", ".caf"}


def parse_paths(raw: str, folder: Path) -> list[Path]:
    """Prefer a literal filename. Also accept file-manager quotes and shell-escaped drops."""
    def resolve(value):
        path = audio_path(value)
        if path.is_absolute():
            return path
        candidate = folder / path
        return candidate if candidate.exists() or not path.exists() else path.resolve()

    raw = raw.strip()
    if not raw:
        return []
    single = resolve(raw)
    if single.exists():
        return [single]
    try:
        tokens = shlex.split(raw, posix="\\" not in raw or "\\ " in raw)
        paths = [resolve(t) for t in tokens]
        if paths and all(p.exists() for p in paths):
            return paths
    except ValueError:
        pass
    return [single]


def folder_files(folder: Path):
    """Include nested media, skipping hidden directories and symlinked subtrees."""
    def fail(error):
        raise error
    for root, dirs, files in os.walk(folder, onerror=fail):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            path = Path(root) / name
            if not name.startswith(".") and path.suffix.lower() in EXTENSIONS and path.is_file():
                yield path


class PathInput(Input):
    """A drop can arrive as a list of paths, one per line."""
    def on_paste(self, event: events.Paste):
        lines = event.text.splitlines()
        if len(lines) > 1:
            event.prevent_default()
            event.stop()
            self.value = " ".join(f'"{line.strip().strip(chr(34))}"' for line in lines if line.strip())


class FilePicker(ModalScreen[list[Path]]):
    """Common navigation, path parsing and file list for the recording and detector pages."""

    extensions = EXTENSIONS
    heading = "Add an audio or video file"
    hint = "Space selects files   ·   Backspace goes up   ·   Ctrl+Enter adds"
    folder_label = "Add folder"
    BINDINGS = [("escape", "dismiss", "Cancel"), ("space", "mark", "Select"),
                ("backspace", "parent", "Parent"), ("ctrl+enter", "add", "Add")]

    def __init__(self, recent):
        super().__init__()
        self.folders = list(dict.fromkeys([*(Path(p) for p in recent if Path(p).is_dir()), Path.cwd(), Path.home()]))
        self.folder = self.folders[0]
        self.selected = {}
        self.entries = []

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="file-browser"):
            yield Static(tr(self.heading), classes="heading")
            yield PathInput(placeholder=tr("Paste a path or press ↓ to browse"), id="file-path")
            yield Select([(Text(str(p)), str(p)) for p in self.folders],
                         prompt=tr("Recent folders"), compact=True, id="folders")
            yield Static(markup=False, id="folder-name")
            if isinstance(self, DetectorPicker):
                yield Button(tr("Install demo · FP32"), id="install-demo", flat=True, action="screen.demo")
            yield OptionList(id="files")
            yield Static(tr(self.hint), classes="muted")
            with Horizontal(classes="dialog-actions"):
                yield Button(id="add-files", flat=True, classes="primary", action="screen.add")
                yield Button(tr(self.folder_label), id="add-folder", flat=True, action="screen.folder")
                yield Button(tr("Cancel"), flat=True, action="screen.dismiss")

    def on_mount(self):
        self.browse(self.folder)
        self.query_one(Input).focus()

    def browse(self, folder):
        try:
            paths = [p for p in folder.iterdir() if not p.name.startswith(".")
                     and (p.is_dir() or (p.suffix.lower() in self.extensions and p.is_file()))]
            paths.sort(key=lambda p: (not p.is_dir(), p.name.casefold()))
        except OSError as exc:
            self.notify(str(exc), severity="error", markup=False)
            return
        self.folder = folder
        self.on_folder_change()
        self.entries = [folder.parent, *paths]
        self.query_one("#folder-name", Static).update(str(folder))
        files = self.query_one(OptionList)
        files.clear_options().add_options(self.row(i) for i in range(len(self.entries)))
        files.highlighted = 1 if paths else 0
        self.update_count()

    def on_folder_change(self):
        """Subclasses may reset a selection when navigating to another folder."""

    def row(self, index):
        path = self.entries[index]
        if index == 0:
            return Text("↑  ..", "bold")
        if path.is_dir():
            return Text("›  " + path.name + "/", "bold")
        return Text(("✓  " if path in self.selected else "□  ") + path.name)

    def update_count(self):
        button = self.query_one("#add-files", Button)
        button.label = f"{self.app.tr('Add')} ({len(self.selected)})"
        button.refresh(layout=True)

    @on(Select.Changed, "#folders")
    def pick_recent(self, event):
        if isinstance(event.value, str):
            self.browse(Path(event.value))
            self.query_one(Select).clear()
            self.query_one(OptionList).focus()

    def on_key(self, event):
        if event.key == "down" and isinstance(self.focused, Input):
            self.query_one(OptionList).focus()
            event.stop()

    @on(OptionList.OptionSelected)
    def action_mark(self):
        files = self.query_one(OptionList)
        index = files.highlighted
        if index is None:
            return
        path = self.entries[index]
        if path.is_dir():
            self.browse(path)
            self.query_one(Input).value = ""
            return
        self.choose_file(path)
        files.replace_option_prompt_at_index(index, self.row(index))
        self.update_count()

    def choose_file(self, path):
        if path in self.selected:
            del self.selected[path]
        else:
            self.selected[path] = None

    def action_parent(self):
        self.browse(self.folder.parent)

    def action_folder(self):
        self.dismiss(list(dict.fromkeys([*self.selected, self.folder])))

    @on(Input.Submitted)
    def action_add(self):
        field = self.query_one(Input)
        try:
            paths = parse_paths(field.value, self.folder)
        except (OSError, ValueError, RuntimeError) as exc:
            self.notify(str(exc), severity="error", markup=False)
            return
        self.submit_paths(paths)

    def submit_paths(self, paths):
        field = self.query_one(Input)
        if len(paths) == 1 and paths[0].is_dir():
            self.browse(paths[0])
            field.value = ""
            self.query_one(OptionList).focus()
            return
        if not paths and not self.selected:
            self.query_one(OptionList).focus()
            return
        self.dismiss(list(dict.fromkeys([*self.selected, *paths])))


class MediaPicker(FilePicker):
    """Select multiple media files across folders."""


class DetectorPicker(FilePicker):
    """Choose one ZIP or a directory with a root manifest."""

    def action_demo(self):
        from ..demo import PACKAGE
        self.dismiss([PACKAGE])

    extensions = {".zip"}
    heading = "Install detector"
    hint = "Space selects a ZIP   ·   Backspace goes up   ·   Ctrl+Enter installs"
    folder_label = "Install this folder"

    def on_folder_change(self):
        self.selected.clear()
        self.query_one(Input).value = ""
        self.query_one("#add-folder", Button).disabled = not (self.folder / "manifest.json").is_file()

    def choose_file(self, path):
        self.query_one(Input).value = ""
        if self.selected and path not in self.selected:
            previous = self.entries.index(next(iter(self.selected)))
            self.selected.clear()
            self.query_one(OptionList).replace_option_prompt_at_index(previous, self.row(previous))
        super().choose_file(path)

    def update_count(self):
        button = self.query_one("#add-files", Button)
        button.label = self.app.tr("Install selected ZIP")
        button.disabled = not self.selected and not self.query_one(Input).value.strip()

    @on(Input.Changed)
    def path_changed(self):
        self.update_count()

    def action_folder(self):
        if (self.folder / "manifest.json").is_file():
            self.dismiss([self.folder])

    def submit_paths(self, paths):
        if len(paths) > 1:
            self.notify(self.app.tr("Choose one detector package at a time."), severity="warning")
            return
        if paths and paths[0].is_dir():
            if (paths[0] / "manifest.json").is_file():
                self.dismiss(paths)
            else:
                super().submit_paths(paths)
            return
        if not paths and not self.selected:
            self.query_one(OptionList).focus()
            return
        self.dismiss(paths or list(self.selected))


class BenchmarkPicker(FilePicker):
    extensions = {".json"}
    heading = "Import benchmarks"
    hint = "Choose benchmark JSON files. Audio and labels stay in their original workspace."

    def on_folder_change(self):
        self.query_one("#add-folder", Button).display = False

    def action_folder(self):
        pass
