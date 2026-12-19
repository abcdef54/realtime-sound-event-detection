"""Explicit confirmations for flash operations, independent of the recording library."""
from contextlib import suppress
from importlib import invalidate_caches
from importlib.util import find_spec
from pathlib import Path
import sys

from rich.text import Text

from ..deployment import archive, flash, jobs
from .controls import Details
from .library import Choice


def identity(port):
    from .connection import connected
    with connected(port, timeout=3) as (device, board):
        try:
            return dict(board.info(), serial_port=device)
        except (TimeoutError, ValueError, IndexError):
            # Non-RSED apps can still be backed up before a confirmed write.
            return {"serial_port": device}


def flash_state(port, watch, info=None, **wanted):
    """What the board runs, and whether this computer already holds a backup of it."""
    try:
        info = info or identity(port)
    except (OSError, RuntimeError, ValueError):
        info = {}  # esptool can still reach a board that does not answer.
    state = jobs.run("check", port, watch, **wanted)
    return dict(state, name=info.get("model_id") or info.get("detector") or "")


def keep_alerts(port, path):
    """Every flash operation restarts the board. That clears the alerts it heard on its own, so save them first."""
    from ..reallife.board_mic import collect_alerts
    from .connection import connected
    with suppress(OSError, RuntimeError, ValueError, IndexError), connected(port, timeout=3) as (_, board):
        return collect_alerts(board, path)
    return 0


class FirmwareActions:
    def can_flash(self):
        """Explain a missing esptool before any question, not after the last one."""
        invalidate_caches()
        if find_spec("esptool"):
            return True
        command = f'uv pip install --python "{sys.executable}" "esptool>=5.2,<6"'
        self.push_screen(Details(self.tr("esptool is missing"), Text(self.tr(
            "The app needs esptool to read and write ESP32 flash. Run this command in a terminal, then try again.") +
            "\n\n" + command)))
        return False

    def flash_job(self, label, work, done, recovery=None, outside=None):
        """A job with a recovery record writes to the board. Its folder can arrive while the job runs."""
        def failed(error):
            if outside and str(error) == flash.OUTSIDE:
                outside()
                return True
            body = self.tr.error(str(error))
            if recovery and recovery["folder"]:
                body += "\n\n" + self.tr("Recovery · Page 5 → Backups and restore") + "\n" + str(recovery["folder"])
            self.status(self.tr("Failed"))
            self.push_screen(Details(self.tr(label), Text(body)))
            return True

        port, log = self.port, self.store.alert_log
        # A write always follows a check, which has saved the alerts.
        listens = recovery is None and (not self.board_info or self.board_info.get("mic", "none") != "none")

        def job(watch):
            if listens and (count := keep_alerts(port, log)):
                self.call_from_thread(self.notify, self.tr("{count} new alerts from the ESP32.", count=count))
            return work(watch)

        if recovery is not None:
            self.last_replay = None
            self.device_result({})
        self.start_job(self.tr(label), job, done, on_error=failed,
                       activity={2: "#model-progress", 5: "#flash-progress"}.get(self.page, "#convert-progress"))

    def ask_write(self, title, text, label, state, write, done, recovery=None, outside=None, confirm=False):
        """One question before a write. It offers a backup only when the board is not blank and has none."""
        saved = state["blank"] or state["folder"]

        def answered(action):
            if action and confirm and not saved:
                # An answer about the backup is not yet consent to lose everything on the board.
                note = "\n" + self.tr("No backup will be saved.") if action == "backup-no" else ""
                self.push_screen(Choice(title, text + note, [("write-now", label)]), lambda sure: begin(sure and action))
            else:
                begin(action)

        def begin(action):
            if not action:
                return
            record = recovery or dict(folder=state["folder"])

            def work(watch):
                folder = state["folder"]
                if action == "backup-yes":
                    folder = jobs.run("backup", state["port"], watch)["folder"]
                    if not recovery:
                        record["folder"] = folder
                return write(watch, dict(folder=folder) if folder or state["blank"] else dict(unsaved=state["board"]))

            self.flash_job(label, work, done, record, outside)

        if saved:
            note = [self.tr("The current firmware already has a backup.")] if state["folder"] else []
            choice = Choice(title, "\n".join([*note, text]), [("write-now", label)])
        else:
            question = (self.tr("Back up {name} on the ESP32 first?", name=state["name"]) if state.get("name") else
                        self.tr("Back up the current firmware on the ESP32 first?"))
            choice = Choice(question, text + "\n" + self.tr(
                "This computer has no copy of the current firmware. Without a backup you cannot restore it."),
                [("backup-yes", "Yes, back up"), ("backup-no", "No backup")], default="backup-yes")
        self.push_screen(choice, answered)

    def action_backup_firmware(self):
        if self.busy or not self.can_flash():
            return
        port = self.port

        def saved(result):
            if result.get("blank"):
                self.push_screen(Details(self.tr("Blank board"), Text(self.tr("The flash is empty, so there is nothing to back up."))))
                return
            self.refresh_device()
            heading = "Already backed up. No new copy." if result.get("reused") else "Verified backup"
            self.push_screen(Details(self.tr(heading), Text(str(result["folder"]))))

        def begin(choice):
            if choice:
                self.flash_job("Back up firmware", lambda watch: jobs.run("backup", port, watch), saved)

        self.push_screen(Choice(self.tr("Back up firmware"), self.port_label + "\n" + self.tr(
            "This restarts the board and reads the entire flash. Keep the private backup safe.") +
            "\n" + str(flash.backups()), [("backup-now", "Back up firmware")]), begin)

    def action_erase_board(self):
        if self.busy or not self.can_flash():
            return
        port = self.port

        def erased(_):
            self.device_result({})
            self.push_screen(Details(self.tr("Board erased"), Text(self.tr(
                "The board stays blank until you flash it. Page 2 installs a built-in detector on an ESP32-S3 N16R8. "
                "Backups and restore returns a saved firmware."))))

        def checked(state):
            from ..deployment.image import detector_board
            if state["blank"]:
                self.push_screen(Details(self.tr("Blank board"), Text(self.tr("The flash is already empty."))))
                return
            text = self.tr("Erase the bootloader, app, models and saved settings on {port}. Keep USB connected.", port=state["port"])
            if not detector_board(state["board"]):
                text += "\n" + self.tr("This app has no bootloader for this board. Only a backup can bring it back.")
            self.ask_write(self.tr("Erase the whole board?"), text, "Erase board", state,
                           lambda watch, source: jobs.run("erase", state["port"], watch, **source), erased, confirm=True)

        self.flash_job("Check ESP32", lambda watch: flash_state(port, watch), checked)

    def action_restore_firmware(self):
        if self.busy:
            return
        from .backups import Backups
        from .connection import board_mac

        def closed(item):
            self.refresh_device()  # Copies may have been deleted.
            if item:
                self.restore_backup(item)

        self.push_screen(Backups(board_mac(self.port)), closed)

    def restore_backup(self, item):
        from .backups import created, title
        if not self.can_flash():
            return
        port, recovery = self.port, dict(folder=item.folder)

        def restored(result):
            self.select_board_model(result)
            self.push_screen(Details(self.tr("Restored and verified"), Text(
                result.get("model_id") or result.get("detector") or self.tr("Press U to check the board."))))

        def restore(watch, everything):
            jobs.run("restore-all" if everything else "restore", port, watch, folder=item.folder)
            try:
                return identity(port)
            except (OSError, RuntimeError, ValueError):
                return {}

        def outside():
            def begin(action):
                if action:
                    self.flash_job("Restore firmware", lambda watch: restore(watch, True), restored, recovery)

            self.push_screen(Choice(self.tr("Restore entire flash"), self.tr(
                "The bootloader, partition table or saved settings also changed since this backup. Nothing was written. "
                "Return the whole flash to {time}?", time=created(item, self.tr)), [("restore-all", "Restore entire flash")]), begin)

        def checked(state):
            text = self.tr("Restore {name} from {time} to {port}. Keep power and USB connected.",
                           name=title(item, self.tr), time=created(item, self.tr), port=state["port"])
            # A blank board has no bootloader or settings to keep.
            self.ask_write(self.tr("Restore firmware"), text, "Restore firmware", state,
                           lambda watch, _: restore(watch, state["blank"]), restored, recovery, outside)

        self.flash_job("Check ESP32", lambda watch: flash_state(port, watch), checked)

    def remember_board(self, info):
        from ..deployment import history
        try:
            history.record(info)
        except OSError as exc:
            self.notify(str(exc), severity="warning", markup=False)

    def model_hash(self, name):
        if doc := self.packages.get(name):
            return doc["artifacts"].get(doc.get("model"), "")
        return next((key for key, value in archive.builtin_hashes().items() if value == name), "")

    def board_backup(self, name):
        """The newest copy of this exact model that belongs to the connected board."""
        key = self.model_hash(name)
        return next((item for item in self.board_facts()[1] if key and item.model == key), None)

    def board_facts(self):
        """Models seen on a chip and copies of the connected board. Each table refresh reads them once."""
        from ..deployment import history
        from .connection import board_mac
        if self.facts is None:
            mac = board_mac(self.port)
            self.facts = history.load(), [item for item in archive.saved() if mac and item.meta["mac"] == mac]
        return self.facts

    def installable(self, name):
        from ..deployment.image import detector_manifest
        return name in detector_manifest()["apps"] and self.board_info.get("chip", "esp32s3") == "esp32s3"

    def outdated(self):
        """The running detector is a built-in one, from a build without the microphone."""
        return bool(self.board_info) and "mic" not in self.board_info and self.installable(self.board_model())

    def board_status(self, name, *, detail=False):
        """What the ESP32 can do with this model now. The table shows the first fact, the details show all."""
        from .device import chip_name
        tr = self.tr
        if name in self.packages:
            current = self.model_state(name, detail=detail)
            if self.checks[name].state != "INT8":
                return current
            running = self.board_info.get("model_id") == name and self.board_model() == name
        else:
            current = tr("Needs an ESP-IDF build" if detail else "PC only")
            running = self.board_model() == name
            if self.installable(name):
                current = tr("Can install on ESP32-S3 N16R8" if detail else "Can install")
        chips = self.board_facts()[0].get(self.model_hash(name), {})
        facts = [tr("Running") + (" · " + tr("F updates") if self.outdated() else "")] if running else []
        if chips:
            facts.append(tr("Has run") + " · " + ", ".join(map(chip_name, chips)))
        if self.board_backup(name):
            facts.append(tr("Backup of this board" if detail else "Backup"))
        if not facts or detail and not running and (name in self.packages or self.installable(name)):
            facts.append(current)
        return "  ·  ".join(dict.fromkeys(facts)) if detail else facts[0]

    def action_flash_detector(self):
        from ..deployment.image import detector_board
        if self.busy or self.page != 2:
            return
        name = self.highlighted_model()
        if name in self.packages:
            if self.checks[name].state == "INT8":
                self.deploy_package(name)
            else:
                self.notify(self.model_state(name, detail=True) if self.checks[name].state != "FP32" else
                            self.tr("Convert this model to INT8 on page 8 first."), severity="warning")
        elif name and name == self.board_model() and not self.outdated():
            self.notify(self.tr("{name} is already running on the ESP32.", name=name))
        elif (item := self.board_backup(name)) and not (self.installable(name) and detector_board(item.meta)):
            self.restore_backup(item)  # Otherwise the packaged build is the same detector with newer firmware.
        elif self.installable(name):
            self.install_detector(name)
        else:
            self.notify(self.tr("No backup of {name} for this board. See the ESP-IDF build steps in rsed_c/README.md.", name=name),
                        severity="warning")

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
        # Firmware built from another revision of the same detector is not this detector.
        return next((k for k, (spec, _) in self.specs.items() if spec.name == info.get("detector")
                     and info.get("bundle_sha256") in (None, self.model_hash(k))), None)

    def action_use_board(self):
        name = self.board_model()
        if name and not self.busy:
            self.use_model(name)
            self.fill_conversion()
            self.status(self.tr("Selected {model}. Press 3 to choose a recording.", model=name))

    def select_board_model(self, info):
        self.device_result(info)
        self.action_use_board()

    def install_detector(self, name):
        if not self.can_flash():
            return
        port = self.port

        def finished(result):
            self.select_board_model(result["info"])
            self.push_screen(Details(self.tr("Model flashed to ESP32"), Text(
                self.tr("{name} is running. Open page 4 to test it.", name=name))))

        def checked(state):
            text = ("The board is blank. Write {name} with a bootloader and partition table to {port}. Keep USB connected."
                    if state["blank"] else
                    "Replace the bootloader, partition table and app on {port} with {name}. This also clears settings "
                    "saved by the previous firmware. Keep USB connected." if state["boot"] else
                    "Replace the current app on {port} with {name}. Keep USB connected.")
            self.ask_write(name, self.tr(text, name=name, port=state["port"]), "Flash model", state,
                           lambda watch, source: jobs.run("install", state["port"], watch, model=name, **source), finished)

        self.flash_job("Check ESP32", lambda watch: flash_state(port, watch, model=name), checked)

    def action_deploy_model(self):
        from textual.widgets import DataTable
        if self.busy or self.page != 9:
            return
        grid = self.query_one("#convert-models", DataTable)
        if not grid.row_count:
            return
        key = grid.ordered_rows[grid.cursor_row].key.value
        if self.checks[key].state == "INT8":
            self.deploy_package(key)

    def deploy_package(self, key):
        from ..deployment.image import assemble, pack
        from .browser import MediaPicker
        from ..adapters.waveform_board import compatible, installed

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
            state, block, source = result
            self.ask_write(key + " · " + source, self.tr(
                "Replace the current app on {port} with {name}. Keep USB connected.", port=state["port"], name=key),
                "Flash model", state,
                lambda watch, saved: jobs.run("deploy", state["port"], watch, block=block, **saved), finished)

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
                return flash_state(port, watch, current, block=block), block, source

            self.flash_job("Check ESP32", work, confirmed)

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
            if not self.can_flash():
                return
            self.push_screen(Choice(key, self.tr(
                "Choose audio for offline use. The board restarts for a check before you confirm."),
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
            if not action or not self.can_flash():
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
