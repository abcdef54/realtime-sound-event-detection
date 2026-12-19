"""Local library operations. Display names can change without invalidating review IDs."""
from __future__ import annotations

import os
import subprocess
import sys
from time import time

from rich.text import Text
from textual import on
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from ..recordings import SLUG, write_json
from . import services as svc
from .browser import MediaPicker, folder_files
from .controls import Details, Prompt, VideoChoice


def removed_clips(store):
    trash = store.root / ".removed"
    if trash.is_symlink():
        return []
    return sorted((p.parent.name for p in trash.glob("*/meta.json")
                   if SLUG.fullmatch(p.parent.name) and not p.parent.is_symlink()),
                  key=lambda slug: (trash / slug).stat().st_mtime_ns)


def move_clip(store, slug, restore=False):
    trash = store.root / ".removed"
    trash.mkdir(exist_ok=True)
    if trash.is_symlink():
        raise OSError(str(trash))
    src, dst = store.path(slug), trash / slug
    if restore:
        src, dst = dst, src
    if src.is_symlink() or dst.is_symlink() or dst.exists() or not (src / "meta.json").is_file():
        raise FileExistsError(str(dst))
    os.utime(src, None)
    src.rename(dst)


def open_folder(folder):
    path = str(folder.resolve())
    if sys.platform == "win32":
        os.startfile(path)
    elif os.environ.get("WSL_DISTRO_NAME"):
        win = subprocess.check_output(["wslpath", "-w", path], text=True).strip()
        subprocess.Popen(["explorer.exe", win])
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Choice(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, title, detail, actions, default="cancel"):
        super().__init__()
        self.title_text, self.detail, self.actions, self.default = title, detail, actions, default

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog"):
            yield Static(self.title_text, markup=False, classes="heading")
            yield Static(self.detail, markup=False)
            with Horizontal(classes="dialog-actions"):
                for key, label in self.actions:
                    yield Button(tr(label), flat=True, id=key)
                yield Button(tr("Cancel"), flat=True, id="cancel")

    def on_mount(self):
        self.query_one("#" + self.default).focus()

    @on(Button.Pressed)
    def choose(self, event):
        self.dismiss(None if event.button.id == "cancel" else event.button.id)


class ReportChoice(Choice):
    BINDINGS = [("1", "dismiss('silent-report')", "Without audio"),
                ("2", "dismiss('audio-report')", "Include audio")]


def scan_files(paths, cancel):
    tracks, errors = {}, []
    for path in paths:
        for item in folder_files(path) if path.is_dir() else (path,):
            if cancel.is_set():
                raise InterruptedError
            if item in tracks:
                continue
            try:
                tracks[item] = svc.FFmpeg().tracks(item) if item.suffix.lower() in svc.CONTAINERS else None
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                errors.append((item, str(exc)))
    return tracks, errors


class LibraryActions:
    def action_import_audio(self):
        if not self.busy:
            self.push_screen(MediaPicker(self.state.prefs.folders), self.pick_files)

    def pick_files(self, paths):
        if not paths:
            return

        def scanned(result):
            tracks, errors = result
            if not tracks:
                self.import_results([], errors)
                return

            def confirm(accepted):
                if not accepted:
                    self.status(self.tr("Import cancelled. No files added."))
                elif any(t and t.has_video for t in tracks.values()):
                    self.status(self.tr("Choose whether to include a video preview."))
                    self.push_screen(VideoChoice(), lambda keep: self.add_files(tracks, errors, keep))
                else:
                    self.add_files(tracks, errors, False)

            if len(tracks) > 1 or any(p.is_dir() for p in paths):
                self.push_screen(Choice(self.tr("Add {count} files?", count=len(tracks)),
                                        self.tr("Includes subfolders. Existing recordings are kept."),
                                        [("confirm-import", "Add")]), confirm)
            else:
                confirm(True)
        def scan(confirmed):
            if confirmed:
                self.start_job(self.tr("Checking media tracks"),
                               lambda: scan_files(paths, self.cancel), scanned, can_stop=True)
        roots = [str(p) for p in paths if p.is_dir()]
        if roots:
            self.push_screen(Choice(self.tr("Scan this folder and its subfolders?"), "\n".join(roots),
                                    [("scan-folder", "Scan")]), scan)
        else:
            scan(True)

    def add_files(self, tracks, errors, keep):
        if keep is None:
            self.status(self.tr("Import cancelled. No files added."))
            return

        def prepare():
            added = []
            for i, (path, media) in enumerate(tracks.items()):
                if self.cancel.is_set():
                    break
                self.call_from_thread(self.status, f"{i + 1}/{len(tracks)}   ·   {path.name}")
                try:
                    slug = svc.import_audio(self.store, path, keep_video=bool(keep and media and media.has_video),
                                            tracks=media, unique=True)
                    added.append((slug, path))
                except Exception as exc:
                    errors.append((path, str(exc)))
            return added

        self.start_job(self.tr("Preparing audio and video") if keep else self.tr("Preparing audio"),
                       prepare, lambda added: self.import_results(added, errors), can_stop=True)

    def import_results(self, added, errors):
        if added:
            folders = [str(path.resolve().parent) for slug, path in reversed(added)]
            self.remember(folders=tuple(dict.fromkeys([*folders, *self.state.prefs.folders]))[:6])
            for slug, _ in added:
                self.clips[slug] = self.store.meta(slug)
                self.modified[slug] = time()
            self.imported(added[0][0])
        if errors or len(added) != 1 or self.cancel.is_set():
            summary = self.tr("Added {count}   ·   Failed {failed}", count=len(added), failed=len(errors))
            if self.cancel.is_set():
                summary = self.tr("Stopped") + "   ·   " + summary
            if not errors and not added and not self.cancel.is_set():
                summary = self.tr("No supported media found.")
            self.status(summary)
            for path, error in errors:
                self.log_message(f"{path.name}   ·   {error}")
            if errors:
                body = "\n".join(f"{p.name}   ·   {self.tr.error(e)}" for p, e in errors)
                self.push_screen(Details(summary, Text(body)))

    def action_report(self):
        if self.busy:
            return
        if not self.slug or not self.available:
            self.notify(self.tr("Select a recording with results first."))
            return
        self.report_for(self.slug, self.result_path().name if self.package else None)

    def report_for(self, slug, run=None):
        from ..recordings.report import export_report
        tr, model = self.tr, self.model
        source = run or f"{model}  ·  " + " + ".join(
            name for key, name in (("pc", "PC"), ("board", "ESP32")) if key in self.available)

        def saved(path):
            def open_output(action):
                try:
                    if action == "show-report":
                        open_folder(path.parent)
                    elif action == "open-report":
                        open_folder(path)
                except (OSError, subprocess.SubprocessError) as exc:
                    self.notify(str(exc), severity="error", markup=False)

            self.status(tr("Report saved") + "  ·  " + str(path))
            self.push_screen(Choice(tr("Report saved"), str(path.resolve()),
                                    [("open-report", "Open report"), ("show-report", "Open folder")]), open_output)

        def create(choice):
            if choice in ("silent-report", "audio-report"):
                self.start_job(tr("Creating HTML report"),
                               lambda: export_report(self.store, slug, model=model, run=run, lang=tr.lang,
                                                     include_audio=choice == "audio-report"), saved)

        detail = (f"{slug}   ·   {source}\n\n" +
                  tr("The report includes the title, spectrogram and detections. Anyone with the file can play any audio you include."))
        self.push_screen(ReportChoice(tr("Save an offline HTML report"), detail,
                                     [("silent-report", "1  No audio"), ("audio-report", "2  Include full audio")]), create)

    def action_saved_runs(self):
        from .saved import SavedRuns
        from .timeline import Timeline
        if self.busy or not self.slug:
            return
        slug = self.slug

        def open_saved(selected):
            if selected:
                hit, timestamp = selected
                self.open_review(hit.source, hit.profile, timestamp, event_index=hit.row)

        def show(selection):
            if isinstance(selection, str):
                self.report_for(slug, selection)
            elif selection:
                docs, points = selection
                self.push_screen(Timeline(points, docs, self.store.path(slug), self.clips[slug]["duration"],
                                          points[0].hits[0].row, "", saved=True), open_saved)

        self.push_screen(SavedRuns(self.store, slug), show)

    def action_manage(self):
        if self.busy or not self.slug:
            return
        slug = self.slug
        title = self.clips[slug].get("title") or slug

        def choose(action):
            if action == "rename":
                self.push_screen(Prompt("Rename recording", "The original file and ID stay unchanged.", title),
                                 lambda name: self.rename_clip(slug, name))
            if action == "open-folder":
                try:
                    open_folder(self.store.path(slug))
                except (OSError, subprocess.SubprocessError) as exc:
                    self.notify(str(exc), severity="error", markup=False)
            if action == "remove":
                self.push_screen(Choice(self.tr("Remove {name}?", name=title),
                                        self.tr("You can restore it with Ctrl+U. The original and labels stay in place."),
                                        [("confirm-remove", "Remove")]),
                                 lambda ok: self.change_library(slug, False) if ok else None)

        self.push_screen(Choice(title, str(self.store.path(slug).resolve()),
                                [("rename", "Rename"), ("open-folder", "Open folder"), ("remove", "Remove")]), choose)

    def rename_clip(self, slug, name):
        if not name:
            return
        try:
            meta = self.store.meta(slug)
            meta["title"] = name
            write_json(self.store.path(slug) / "meta.json", meta)
        except (ValueError, OSError) as exc:
            self.notify(str(exc), severity="error", markup=False)
            return
        self.clips[slug] = meta
        self.modified[slug] = time()
        self.filter_text = ""
        self.fill_clips()
        self.dashboard()

    def action_restore(self):
        if self.removed and not self.busy:
            self.change_library(self.removed[-1], True)

    def change_library(self, slug, restore):
        try:
            move_clip(self.store, slug, restore)
        except OSError as exc:
            self.notify(str(exc), severity="error", markup=False)
            return
        self.filter_text = ""
        if restore:
            self.slug = slug
        self.action_reload()
        self.action_page(3)
        self.status(self.tr("Restored {slug}" if restore else "Removed {slug}   ·   Ctrl+U to restore", slug=slug))

    def clip_value(self, slug, meta, field):
        if field == "recent":
            return self.modified[slug]
        if field == "name":
            return (meta.get("title") or slug).casefold()
        if field == "duration":
            return meta["duration"]
        if field == "video":
            return bool(meta.get("video"))
        if self.package:
            from ..adapters.external import output_path
            return output_path(self.store, slug, self.package, field).is_file()
        return self.store.model_file(slug, self.model + ("_board" if field == "board" else "")).exists()

    def sort_clips(self, field):
        reverse = not self.clip_sort[1] if self.clip_sort and self.clip_sort[0] == field else field != "name"
        self.clip_sort = field, reverse
        self.fill_clips()
        label = dict(name="Recording", duration="Length", recent="Recent", pc="PC", board="ESP32", video="Video")
        self.status(f"{self.tr(label[field])}   {'↓' if reverse else '↑'}")
