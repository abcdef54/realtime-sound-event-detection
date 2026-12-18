"""User preferences, page guidance and state shared by terminal actions."""
from __future__ import annotations

from datetime import datetime

from rich.text import Text
from textual.widgets import Button, DataTable, Static

from .controls import COMMANDS, PAGES, Details
from .i18n import Translator
from .settings import History, Settings, diagnostics

GUIDE = (
    "Press S to try a 10-second recording. A adds your own file. M opens the microphone controls. "
    "Quiet and Hospital use different thresholds on the same detector.",
    "Use ↑↓ to preview a detector, I for results by sound, and Enter to make it your default.",
    "R runs the selected file on PC. B compares PC and ESP32. Each profile can alert on the same sound. "
    "W opens the spectrogram. X exports all alerts.",
    "Recall measures how many labeled events were found. Precision measures how many judged alerts were correct. "
    "F1 balances the two. Compare rows on the same recordings. C changes sound matching, T changes the deadline "
    "and P changes the environment.",
    "Auto connects while this tab is open. O switches ports. U checks again. Run on PC before replaying with Y.",
    "Choose an input and press R to record. Esc saves the audio and alerts. X discards the recording.",
    "Filter recordings on tab 3 with /. P changes the target for new tasks. K adds one recording, A adds all visible. "
    "R starts, pauses or resumes. Y retries one failed row. Enter opens results. Removing tasks keeps saved results.",
    "Choose two runs on the same audio. R shows how B differs from A. "
    "O explains coverage. F filters changes. U resumes pending reviews. H restores snapshots. X exports JSON and CSV.",
    "F7 installs a ZIP. Try the FP32 demo.",
)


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
        from .doctor import diagnose
        port = self.port

        def finished(rows):
            body = Text(self.tr("Temporary check. Microphone inputs only. No recording or flashing.") + "\n\n")
            for mark, name, detail in rows:
                body.append(f"{mark}  {self.tr(name)}   {self.tr(detail)}\n",
                            {"✗": "bold red", "!": "bold yellow", "○": "dim"}.get(mark, ""))
            body.append("\n" + self.tr("✓ Passed   ! Differences   ○ Unverified   ✗ Failed"))
            self.status(self.tr("Temporary check finished. No results saved."))
            self.push_screen(Details(self.tr("Doctor"), body))

        self.start_job(self.tr("Doctor"), lambda: diagnose(port), finished, transient=True)

    def action_diagnostics(self):
        if not self.busy:
            self.push_screen(Details(self.tr("System check"), diagnostics(self)))

    def action_guide(self):
        if not self.busy:
            text = Text(self.tr(GUIDE[self.page - 1]) + "\n\n")
            if self.page == 4:
                text.append(self.tr("In an empty workspace, E runs and scores the bundled samples on PC.") + "\n\n")
            if self.page == 3:
                text.append(self.tr("Browse samples with ↑↓. Space previews one. Enter runs it on PC.") + "\n")
                text.append(self.tr("F9 saves an offline HTML report. Choose whether to include audio.") + "\n")
                text.append(self.tr("K opens saved runs and imports JSON predictions.") + "\n")
                text.append(self.tr("N opens the timeline. Enter on a row inspects an event. P cycles its results.") + "\n")
                text.append(self.tr("Space plays a recording. Enter selects its alerts. Press Space on an alert to hear "
                                    "three seconds either side of it, or W to see it on the spectrogram. "
                                    "J manages the recording. Ctrl+U restores it.") + "\n\n")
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
        if not self.package:
            return ""
        if action in ("detect", "review", "listen") and self.slug:
            if not (self.store.path(self.slug) / "pcm.npy").is_file():
                return self.tr("Source audio is missing. Import the recording again.")
        return self.tr(restriction(action))

    def blocked(self, action):
        reason = self.restriction(action)
        if reason:
            self.notify(reason)
        return bool(reason)

    def unavailable(self, action):
        if reason := self.restriction(action):
            return reason
        browsing = self.tasks_panel.running and (
            action in ("timeline", "listen", "view", "differences", "filter") or
            (action == "review" and self.available))
        if self.busy and not browsing and action not in ("cancel_job", "quit", "microphone", "queue"):
            return self.tr("A task is already running.")
        if action == "score_samples" and not self.can_benchmark_samples:
            return self.tr("Use a new workspace for the sample benchmark." if self.clips else
                           "No sample matches this detector. Add a recording on page 3 or choose another detector on page 2.")
        if self.page == 3 and ((action == "listen" and not self.clips) or
                               (self.pending_sample and action in ("listen", "detect"))):
            return ""
        if action == "remove_detector" and (self.page != 2 or self.highlighted_model() not in self.packages):
            return self.tr("Select an external detector first.")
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
        if action == "replay" and "pc" not in self.available:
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
        self.query_one("#library-actions").set_class(bool(self.removed), "with-trash")
        for button in self.query("#library-actions Button, #page-3 .tools Button, #more-samples, "
                                 "#dataset, #dataset-history, #evaluate, #score-samples, #export-benchmark, #import-benchmark, "
                                 "#page-5 .tools Button, #page-1 .tools Button, #settings"):
            action = (button.action or "").removeprefix("app.")
            if action in COMMANDS:
                reason = self.unavailable(action)
                button.disabled = bool(reason)
                button.tooltip = reason or self.tr(COMMANDS[action].description)
        if self.page == 7:
            self.tasks_panel.controls()
        self.shortcuts()

    def recent_activity(self):
        self.recent = sorted(self.clips, key=self.modified.get, reverse=True)[:2]
        if self.recent:
            hint = self.tr("Recent recordings   ·   Select to reopen")
        else:
            hint = self.tr("Record from a microphone, import a file or try the 10 s sample.")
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
