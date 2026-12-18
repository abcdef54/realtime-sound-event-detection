"""Explicit confirmations for flash operations, independent of the recording library."""
import json
from pathlib import Path

from rich.text import Text

from ..deployment import flash, jobs
from .compare_panel import Pick
from .controls import Details
from .library import Choice


class FirmwareActions:
    def flash_job(self, label, work, done, folder=None):
        def failed(error):
            body = self.tr.error(str(error))
            if folder:
                body += "\n\n" + self.tr("Recovery · Page 5 → Restore firmware") + "\n" + str(folder)
            self.status(self.tr("Failed"))
            self.push_screen(Details(self.tr(label), Text(body)))
            return True

        self.board_info = {}
        self.last_replay = None
        self.show_device()
        self.start_job(self.tr(label), work, done, activity="#flash-progress" if self.page == 5 else "#convert-progress",
                       on_error=failed)

    def action_backup_firmware(self):
        if self.busy:
            return
        port = self.port

        def saved(result):
            folder = Path(result["folder"])
            meta, _ = flash.load_backup(folder)
            body = self.backup_summary(meta, folder)
            self.push_screen(Details(self.tr("Verified backup"), Text(body)))

        def begin(choice):
            if choice:
                self.flash_job("Back up firmware", lambda watch: jobs.run("backup", port, watch), saved)

        self.push_screen(Choice(self.tr("Back up firmware"), self.port_label + "\n" + self.tr(
            "This restarts the board and reads the entire flash. Keep the private backup safe.") +
            "\n" + str(flash.backups()), [("backup-now", "Back up firmware")]), begin)

    def backup_summary(self, meta, folder):
        return (f"{meta['chip'].upper()} · {meta['mac']} · {meta['size']/2**20:g} MiB\n"
                f"{folder}\nSHA-256 · {meta['sha256']}")

    def action_restore_firmware(self):
        if self.busy:
            return
        port = self.port
        choices = []
        for path in sorted(flash.backups().glob("*/board.json"), reverse=True):
            try:
                meta = json.loads(path.read_text(encoding="utf-8"))
                title = f"{meta['created']} · {meta['chip']} · {meta['mac']} · {meta['sha256'][:8]}"
            except (KeyError, ValueError, OSError, TypeError):
                continue
            choices.append(((path.parent, meta), title))
        if not choices:
            self.notify(self.tr("No firmware backup found."), severity="warning")
            return

        def confirm(selected):
            if not selected:
                return
            folder, meta = selected

            def restored(result):
                self.push_screen(Details(self.tr("Restored and verified"), Text(
                    self.tr("All flash bytes match the backup. Press U to read RSED firmware.") +
                    "\nSHA-256 · " + result["sha256"])))

            def begin(action):
                if action:
                    self.flash_job("Restore firmware", lambda watch: jobs.run("restore", port, watch, folder=folder),
                                   restored, folder)

            text = (self.port_label + "\n" + self.backup_summary(meta, folder) + "\n" +
                    self.tr("Replace the current app with this backup? Keep power and USB connected."))
            self.push_screen(Choice(self.tr("Restore firmware"), text, [("restore-now", "Restore firmware")]), begin)

        self.push_screen(Pick(self.tr("Choose the backup for this board"), choices), confirm)

    def action_deploy_model(self):
        from textual.widgets import DataTable
        from ..deployment.image import assemble, pack
        from .browser import MediaPicker
        from .device import board_details

        if self.busy or self.page != 9:
            return
        grid = self.query_one("#convert-models", DataTable)
        if not grid.row_count:
            return
        key = grid.ordered_rows[grid.cursor_row].key.value
        if self.checks[key].state != "INT8":
            return
        doc, port = self.packages[key], self.port

        def confirmed(result):
            snapshot, block, offset, size, source = result
            folder = Path(snapshot["folder"])
            board = snapshot["board"]
            detail = (f"{key} · {source}\n{snapshot['port']} · {board['chip'].upper()} · {board['mac']}\n"
                      f"0x{offset:X} · {size:,} bytes\n" + self.tr("Verified backup") + f"\n{folder}\n" +
                      self.tr("Replace the current app? The model and audio stay on the board. Keep power and USB connected."))

            def finished(report):
                self.device_result(report["info"])
                self.action_page(5)
                text = "\n".join(board_details(report["info"], self.tr)) + "\n\n" + self.tr("Verified backup") + f"\n{folder}"
                self.push_screen(Details(self.tr("Running independently"), Text(text)))

            def begin(action):
                if action == "deploy-now":
                    self.flash_job("Flash model", lambda watch: jobs.run(
                        "deploy", snapshot["port"], watch, folder=folder, block=block), finished, folder)

            self.push_screen(Choice(self.tr("Confirm flash write"), detail, [("deploy-now", "Flash model")]), begin)

        def prepare(paths):
            if paths is None:
                return
            if len(paths) > 1 or paths and not paths[0].is_file():
                self.notify(self.tr("Choose one audio file."), severity="warning")
                return
            audio = paths[0] if paths else None
            source = audio.name if audio else self.tr("Demo dataset")

            def work(watch):
                block = pack(doc, audio)
                snapshot = jobs.run("backup", port, watch)
                board, original = flash.load_backup(Path(snapshot["folder"]))
                offset, image = assemble(board, original, block)
                return snapshot, block, offset, len(image), source

            self.flash_job("Back up firmware", work, confirmed)

        def choose(action):
            if action == "flash-demo":
                prepare([])
            elif action == "flash-file":
                self.push_screen(MediaPicker(self.state.prefs.folders), prepare)

        self.push_screen(Choice(key + " · " + self.port_label, self.tr(
            "Use only trusted INT8 models. The board loops local audio after boot without a PC or mic. "
            "Choose audio to restart the board and back up flash. Confirm the write separately."),
            [("flash-demo", "Demo audio"), ("flash-file", "Choose WAV")]), choose)
