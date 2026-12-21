"""User preferences, page guidance and state shared by terminal actions."""
from __future__ import annotations

from datetime import datetime

from rich.text import Text
from textual.widgets import Button, DataTable, Static

from .controls import COMMANDS, PAGES, Details
from .i18n import Translator
from .settings import History, Settings, diagnostics

from .guides import GUIDES


def duration(seconds):
    if seconds < 60:
        return f"{seconds:.3f}s" if seconds < 2 else f"{seconds:.1f}s"
    minutes, sec = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return (f"{hours}h " if hours else "") + f"{minutes}m {sec:02d}s"


class WorkspaceActions:
    def report_config_error(self):
        if self.state.error:
            self.notify(self.tr("Local settings or history unavailable") + " · " + self.state.error,
                        severity="warning", markup=False)
            self.state.error = ""

    def remember(self, **changes):
        self.state.remember(**changes)
        self.report_config_error()

    def log_message(self, message):
        self.state.log(f"{datetime.now():%Y-%m-%d %H:%M}   {message}")
        self.report_config_error()

    def action_settings(self):
        if not self.busy:
            self.push_screen(Settings(), self.apply_settings)

    def change_ffmpeg(self, adding):
        from .. import ffmpeg

        def done(_):
            self.mic.devices = []  # Page 6 looks for microphones again.
            self.action_page(self.page)
            self.status(self.tr("FFmpeg is ready." if adding else "FFmpeg was uninstalled."))

        self.start_job(self.tr("Installing FFmpeg" if adding else "Uninstalling FFmpeg"),
                       (lambda: ffmpeg.install(self.progress)) if adding else ffmpeg.remove, done, can_stop=adding)

    def apply_settings(self, values):
        if not values:
            return
        self.remember(**values)
        if self.model != values["model"]:
            self.source, self.diff_only = "both", False
        if self.port != values["port"]:
            self.board_info, self.last_replay = {}, None
            self.missing_port = False
            self.connection_hint = ""
            self.retry_usb_after = 0.
        if "microphone" in values:
            self.mic.devices = []
        self.theme = values["theme"]
        self.tr = Translator(values["lang"])
        for key in ("model", "port", "profile", "aware", "deadline"):
            setattr(self, key, values[key])
        self.translate()
        self.fill_models()
        self.fill_clips()
        self.fill_scores()
        self.action_page(self.page)
        self.status(self.tr("Preferences saved."))

    def action_history(self):
        if not self.busy:
            self.push_screen(History())

    def action_reset_demo(self):
        if self.busy:
            return
        from ..demo import reset_demo
        from .library import Choice

        def confirmed(action):
            if not action:
                return
            try:
                count = reset_demo(self.store, packages=action == "reset-packages")
            except OSError as exc:
                self.notify(str(exc), severity="error", markup=False)
                return
            self.comparisons.clear_project()
            self.action_page(1)
            self.action_reload()
            self.status(self.tr("Removed demo items · {n}", n=count))

        self.push_screen(Choice(self.tr("Reset demo"), self.tr(
            "Remove demo dataset runs and demo comparisons here. Optionally uninstall the two demo packages for all workspaces. Keep recordings and exports."),
            [("reset-results", "Results only"), ("reset-packages", "Results + packages")]), confirmed)

    def action_doctor(self):
        if self.busy:
            return
        from time import monotonic
        from .doctor import diagnose
        port = self.port
        started = monotonic()

        def finished(rows):
            marks = [row[0] for row in rows]
            body = Text()
            body.append(self.tr("{count} checks failed. Read the lines with ✗.", count=marks.count("✗")) if "✗" in marks else
                        self.tr("RSED works. Read the line with !.") if "!" in marks else
                        self.tr("RSED works. The lines with ○ could not be checked.") if "○" in marks else
                        self.tr("RSED works. All checks passed."), "bold")
            body.append("\n\n")
            for mark, name, detail, values in rows:
                body.append(f"{mark}  {self.tr(name)}\n", {"✗": "bold red", "!": "bold yellow", "○": "dim"}.get(mark, ""))
                if detail:
                    body.append(f"   {self.tr(detail, **values)}\n", "dim")
            body.append("\n" + self.tr("Elapsed · {seconds:.1f} s", seconds=monotonic()-started) + "\n")
            body.append(self.tr("The check used temporary files. It recorded nothing and wrote nothing to the board."))
            self.status(self.tr("Temporary check finished. No results saved."))
            self.push_screen(Details(self.tr("Doctor"), body))

        self.start_job(self.tr("Checking"), lambda watch: diagnose(port, watch=watch), finished,
                       transient=True, activity="#doctor-progress")

    def action_diagnostics(self):
        if not self.busy:
            self.push_screen(Details(self.tr("System check"), diagnostics(self)))

    def action_guide(self):
        if not self.busy:
            text = Text(GUIDES[self.tr.lang][self.page - 1] + "\n\n")
            for action in ("settings", "diagnostics", "history", "copy_selection", "help"):
                cmd = COMMANDS[action]
                text.append(f"{cmd.shortcut:<9}{self.tr(cmd.label)}\n")
            self.push_screen(Details(self.tr({7: "Task queue", 8: "Compare", 9: "INT8"}.get(self.page) or PAGES[self.page - 1]), text))

    def action_copy_selection(self):
        table = self.focused
        if isinstance(table, DataTable) and table.row_count:
            cells = table.get_row_at(table.cursor_row)
            text = "\t".join(map(str, cells))
        else:
            text = str(self.query_one("#status", Static).content)
        self.copy_to_clipboard(text)
        self.notify(self.tr("Copy requested. Your terminal must allow clipboard access."))

    def restriction(self, action):
        from ..adapters.external import restriction
        if action in ("both", "replay") and not self.package and self.board_info.get("standalone") == "1":
            return self.tr("Select the model running on ESP32 on page 2.")
        if not self.package:
            return ""
        if action in ("detect", "review", "listen") and self.slug:
            if not (self.store.path(self.slug) / "pcm.npy").is_file():
                return self.tr("Source audio is missing. Import the recording again.")
        if action in ("microphone", "record_mic") and self.checks[self.model].state == "INT8":
            return ""
        if action in ("replay", "both", "view", "differences") and self.checks[self.model].state == "INT8":
            if action in ("both", "replay") and self.board_info:
                from ..adapters.waveform_board import compatible
                from .device import waveform_hint
                if not compatible(self.package, self.board_info):
                    return waveform_hint(self.board_info, self.tr, self.package)
            return ""
        return self.tr(restriction(action))

    def blocked(self, action):
        reason = self.restriction(action)
        if reason:
            self.notify(reason)
        return bool(reason)

    def unavailable(self, action):
        if reason := self.restriction(action):
            return reason
        browsing = (self.tasks_panel.running or self.mic.recording) and (
            action in ("timeline", "listen", "view", "differences", "filter") or
            (action == "review" and self.available))
        if self.busy and not browsing and action not in ("cancel_job", "quit", "microphone", "queue", "alerts", "alert_log"):
            return self.tr("A task is already running.")
        if action == "score_samples" and not self.can_benchmark_samples:
            return self.tr("Use a new workspace for the sample benchmark." if self.clips else
                           "No sample matches this detector. Add a recording on page 3 or choose another detector on page 2.")
        if self.page == 3 and ((action == "listen" and not self.clips) or
                               (self.pending_sample and action in ("listen", "detect"))):
            return ""
        if action == "remove_detector" and (self.page not in (2, 9) or self.highlighted_model() not in self.packages):
            return self.tr("Select an external detector first.")
        if action == "flash_detector" and self.page != 2:
            return self.tr("Choose a detector on page 2 first.")
        if action == "sort" and self.page not in (3, 4):
            return self.tr("Open Recordings or Benchmark to sort.")
        if action == "timeline" and not self.groups:
            return self.tr("No visible alerts to inspect.")
        if action == "restore" and not self.removed:
            return self.tr("No recordings to restore.")
        if action in ("both", "detect", "replay", "review", "export", "listen", "manage", "saved_runs") and not self.slug:
            return self.tr("Select or import a recording first.")
        if action in ("view", "differences") and len(self.available) != 2:
            return self.tr("Run both devices with B to compare their alerts.")
        if action == "replay" and not self.package and "pc" not in self.available:
            return self.tr("Run this recording on the PC with the selected detector first.")
        if action in ("export", "report") and not self.available:
            return self.tr("Select a recording with results first.")
        if action == "filter" and not self.clips:
            return self.tr("Press A to import a recording first.")
        return ""

    def sync_controls(self):
        self.query_one("#restore", Button).display = bool(self.removed)
        self.query_one("#restore-empty", Button).display = not self.clips and bool(self.removed)
        self.query_one("#try-sample", Button).disabled = self.busy
        for item in self.query("#firmware-actions Button"):
            item.disabled = self.busy
        self.query_one("#library-actions").set_class(bool(self.removed), "with-trash")
        for button in self.query("#library-actions Button, #page-3 .tools Button, #more-samples, "
                                 "#doctor, #reset-demo, #demo-dataset, #dataset, #dataset-history, #evaluate, #score-samples, #export-benchmark, #import-benchmark, "
                                 "#page-5 .tools Button, #page-1 .tools Button, #settings"):
            action = (button.action or "").removeprefix("app.")
            if action in COMMANDS:
                reason = self.unavailable(action)
                button.disabled = bool(reason)
                button.tooltip = reason or self.tr(COMMANDS[action].description)
        if self.page == 4:
            self.folder_controls()
        if self.page == 9:
            self.conversion_hint()
        if self.page == 7:
            self.tasks_panel.controls()
        self.shortcuts()

    def recent_activity(self):
        self.recent = sorted(self.clips, key=self.modified.get, reverse=True)[:2]
        if self.recent:
            hint = self.tr("Recent recordings   ·   Select to reopen")
        else:
            hint = self.tr("Start on PC · S runs a glass-break sample. Ctrl+R checks the app without saving.")
            hint += "\n" + self.tr("Custom model · 2 → F7 → Install demo · 8 → Convert · 4 → Demo dataset → PC")
        self.query_one("#home-hint", Static).update(hint)
        for i, button in enumerate(self.query(".recent")):
            button.display = i < len(self.recent)
            if button.display:
                slug = self.recent[i]
                meta = self.clips[slug]
                title = Text(meta.get("title") or slug)
                title.truncate(max(18, min(72, self.size.width - 26)), overflow="ellipsis")
                button.label = Text.assemble("›  ", title, "    ", duration(meta["duration"]))
                button.tooltip = Text(slug)

    def action_recent(self, index):
        if index < len(self.recent):
            self.filter_text = ""
            self.slug = self.recent[index]
            self.fill_clips()
            self.action_page(3)
