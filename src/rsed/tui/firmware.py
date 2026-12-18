"""Explicit confirmations for flash operations, independent of the recording library."""
from pathlib import Path

from rich.text import Text

from ..deployment import flash, jobs
from .compare_panel import Pick
from .controls import Details
from .device import chip_name
from .library import Choice


def identity(port):
    from .connection import connected
    with connected(port, timeout=3) as (device, board):
        try:
            return dict(board.info(), serial_port=device)
        except (TimeoutError, ValueError, IndexError):
            # Non-RSED apps can still be backed up before a confirmed write.
            return {"serial_port": device}


class FirmwareActions:
    def flash_job(self, label, work, done, folder=None):
        def failed(error):
            body = self.tr.error(str(error))
            if folder:
                body += "\n\n" + self.tr("Recovery · Page 5 → Restore firmware") + "\n" + str(folder)
            self.status(self.tr("Failed"))
            self.push_screen(Details(self.tr(label), Text(body)))
            return True

        if folder:
            self.last_replay = None
            self.device_result({})
        self.start_job(self.tr(label), work, done, activity="#flash-progress" if self.page == 5 else "#convert-progress",
                       on_error=failed)

    def action_backup_firmware(self):
        if self.busy:
            return
        port = self.port

        def saved(result):
            folder = Path(result["folder"])
            body = str(folder)
            self.push_screen(Details(self.tr("Verified backup"), Text(body)))

        def begin(choice):
            if choice:
                self.flash_job("Back up firmware", lambda watch: jobs.run("backup", port, watch), saved)

        self.push_screen(Choice(self.tr("Back up firmware"), self.port_label + "\n" + self.tr(
            "This restarts the board and reads the entire flash. Keep the private backup safe.") +
            "\n" + str(flash.backups()), [("backup-now", "Back up firmware")]), begin)

    def backup_summary(self, item):
        date = item.created
        date = date.strftime("%d/%m/%Y %H:%M" if self.tr.lang == "vi" else "%Y-%m-%d %H:%M") if date else item.meta["created"]
        return f"{item.name or self.tr('Unknown firmware')}  ·  {date}  ·  {chip_name(item.meta['chip'])}"

    def action_restore_firmware(self):
        if self.busy:
            return
        from ..deployment.archive import saved
        from .connection import board_mac
        port = self.port
        items, mac = saved(), board_mac(port)
        # A USB adapter does not report the chip. Show the MAC so the user can tell boards apart.
        choices = [(item, self.backup_summary(item) + ("" if mac else "  ·  " + item.meta["mac"]))
                   for item in items if mac in (None, item.meta["mac"])]
        if not choices:
            self.notify(self.tr("No backup of this board. {n} backups belong to other boards.", n=len(items)) if items
                        else self.tr("No firmware backup found."), severity="warning")
            return

        def confirm(selected):
            if not selected:
                return
            folder = selected.folder

            def restored(result):
                self.select_board_model(result)
                self.push_screen(Details(self.tr("Restored and verified"), Text(
                    result.get("model_id") or result.get("detector") or self.tr("Press U to check the board."))))

            def restore(watch):
                jobs.run("restore", port, watch, folder=folder)
                try:
                    return identity(port)
                except (OSError, RuntimeError, ValueError):
                    return {}

            def begin(action):
                if action:
                    self.flash_job("Restore firmware", restore,
                                   restored, folder)

            text = (self.port_label + "\n" + self.backup_summary(selected) + "\n" +
                    self.tr("Replace the current app with this backup? Keep power and USB connected."))
            self.push_screen(Choice(self.tr("Restore firmware"), text, [("restore-now", "Restore firmware")]), begin)

        self.push_screen(Pick(self.tr("Choose the backup for this board"), choices), confirm)

    def action_board_details(self):
        from .device import board_details
        if self.board_info and not self.busy:
            lines = board_details(self.board_info, self.tr)
            self.push_screen(Details(self.port_label, Text("\n".join(lines))))

    def board_model(self):
        from ..adapters.waveform_board import installed
        info = self.board_info
        name = info.get("model_id")
        if name in self.packages and installed(self.packages[name], info) and name in self.selectable:
            return name
        return next((k for k, (spec, _) in self.specs.items() if spec.name == info.get("detector")), None)

    def action_use_board(self):
        name = self.board_model()
        if name and not self.busy:
            self.use_model(name)
            self.fill_conversion()
            self.status(self.tr("Selected {model}. Press 3 to choose a recording.", model=name))

    def select_board_model(self, info):
        self.device_result(info)
        self.action_use_board()

    def action_deploy_model(self):
        from textual.widgets import DataTable
        from ..deployment.image import assemble, pack
        from .browser import MediaPicker
        from ..adapters.waveform_board import compatible, installed

        if self.busy or self.page != 9:
            return
        grid = self.query_one("#convert-models", DataTable)
        if not grid.row_count:
            return
        key = grid.ordered_rows[grid.cursor_row].key.value
        if self.checks[key].state != "INT8":
            return
        doc, port = self.packages[key], self.port

        def finished(report):
            self.select_board_model(report["info"])
            self.action_page(5)
            self.push_screen(Details(self.tr("Model flashed to ESP32"), Text(
                self.tr("{name} is running. Open page 4 to test it.", name=key))))

        def confirmed(result):
            if result is None:
                self.notify(self.tr("Already installed. Nothing written."))
                return
            snapshot, block, source = result
            folder = Path(snapshot["folder"])
            detail = self.tr("Backup verified. Replace the current app on {port}? Keep USB connected.",
                             port=snapshot["port"])

            def begin(action):
                if action == "deploy-now":
                    self.flash_job("Flash model", lambda watch: jobs.run(
                        "deploy", snapshot["port"], watch, folder=folder, block=block), finished, folder)

            self.push_screen(Choice(key + " · " + source, detail, [("deploy-now", "Flash model")]), begin)

        def prepare(paths):
            if paths is None:
                return
            if len(paths) > 1 or paths and not paths[0].is_file():
                self.notify(self.tr("Choose one audio file."), severity="warning")
                return
            audio = paths[0] if paths else None
            source = audio.name if audio else self.tr("Demo audio")

            def work(watch):
                block = pack(doc, audio)
                current = identity(port)
                if installed(doc, current) and compatible(doc, current) and current.get("block_sha256") == flash.digest(block):
                    return None
                snapshot = jobs.run("backup", port, watch)
                board, original = flash.load_backup(Path(snapshot["folder"]))
                assemble(board, original, block)
                return snapshot, block, source

            self.flash_job("Back up firmware", work, confirmed)

        def choose(action):
            if action == "flash-demo":
                prepare([])
            elif action == "flash-file":
                self.push_screen(MediaPicker(self.state.prefs.folders), prepare)
            elif action == "test-existing":
                self.action_page(4)
                self.query_one("#dataset-folders").focus()
            elif action == "change-audio":
                audio_picker()

        def audio_picker():
            self.push_screen(Choice(key, self.tr(
                "Choose audio for offline use. The board restarts for backup before you confirm."),
                [("flash-demo", "Demo audio"), ("flash-file", "Choose WAV")]), choose)

        def checked(info):
            nonlocal port
            port = info["serial_port"]
            self.device_result(info if info.get("detector") else {})
            if installed(doc, info) and compatible(doc, info):
                self.action_use_board()
                self.push_screen(Choice(self.tr("Already installed. Nothing written."),
                                        self.tr("{name} is running. Open page 4 to test it.", name=key),
                                        [("test-existing", "Open page 4"), ("change-audio", "Change audio")]), choose)
            elif installed(doc, info):
                self.push_screen(Choice(key, self.tr("Update once to test via USB. Keep the saved model and audio."),
                                        [("update-only", "Update ESP32")]), upgrade)
            else:
                audio_picker()

        def upgrade(action):
            if not action:
                return

            def work(watch):
                from ..deployment.image import saved_block
                snapshot = jobs.run("backup", port, watch)
                board, original = flash.load_backup(Path(snapshot["folder"]))
                block = saved_block(original, doc)
                assemble(board, original, block)
                return snapshot, block, self.tr("Update ESP32")

            self.flash_job("Back up firmware", work, confirmed)

        self.flash_job("Check ESP32", lambda watch: identity(port), checked)
