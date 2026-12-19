"""Manage the firmware copies on this computer. Only Restore writes to the board."""
from rich.text import Text
from textual import on
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Static

from ..deployment import archive
from .controls import Details, Prompt
from .device import chip_name
from .library import Choice, open_folder


def title(item, tr):
    name = item.name or tr("Unknown firmware")
    return f"{item.label}  ·  {name}" if item.label else name


def created(item, tr):
    date = item.created
    return date.strftime("%d/%m/%Y %H:%M" if tr.lang == "vi" else "%Y-%m-%d %H:%M") if date else item.meta["created"]


class Backups(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Close"), ("r", "rename", "Rename"), ("i", "details", "Details"),
                ("o", "folder", "Open folder"), ("delete", "remove", "Delete")]

    def __init__(self, mac):
        super().__init__()
        self.mac = mac
        self.items = []

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="backup-panel"):
            yield Static(tr("Firmware backups"), classes="heading")
            yield DataTable(id="backups", cursor_type="row", zebra_stripes=True, cursor_background_priority="css")
            yield Static(id="backup-info", markup=False)
            with Horizontal(classes="dialog-actions"):
                yield Button("Enter  " + tr("Restore"), id="backup-restore", action="screen.restore", flat=True, classes="primary")
                yield Button("R  " + tr("Rename"), action="screen.rename", flat=True)
                yield Button("I  " + tr("Details"), action="screen.details", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("O  " + tr("Open folder"), action="screen.folder", flat=True)
                yield Button("Delete  " + tr("Delete"), id="backup-delete", action="screen.remove", flat=True)
                yield Button(tr("Esc  Close"), action="screen.dismiss", flat=True)

    def on_mount(self):
        tr = self.app.tr
        self.query_one(DataTable).add_columns(tr("Model"), tr("Saved at"), tr("Size"), tr("Board"))
        self.reload()

    def reload(self, row=0):
        tr = self.app.tr
        # Put the connected board first. A copy can only go back to the board it came from.
        self.items = sorted(archive.saved(), key=lambda item: item.meta["mac"] != self.mac)
        grid = self.query_one(DataTable)
        grid.clear()
        for item in self.items:
            board = tr("This board") if item.meta["mac"] == self.mac else item.meta["mac"]
            name = Text(title(item, tr))
            name.truncate(34, overflow="ellipsis")
            grid.add_row(name, created(item, tr), f"{item.meta['size'] / 2**20:.0f} MB", board)
        if self.items:
            grid.move_cursor(row=min(row, len(self.items) - 1))
        total = sum(item.meta["size"] for item in self.items) / 2**20
        text = tr("{n} backups · {size:.0f} MB", n=len(self.items), size=total) if self.items else tr("No firmware backup found.")
        if self.items and self.mac and all(item.meta["mac"] != self.mac for item in self.items):
            text += " · " + tr("None belong to the connected board.")
        self.query_one("#backup-info", Static).update(text)
        for button in self.query("#backup-panel Button"):
            button.disabled = not self.items and button.action != "screen.dismiss"
        grid.focus()

    def selected(self):
        return self.items[self.query_one(DataTable).cursor_row] if self.items else None

    @on(DataTable.RowSelected)
    def action_restore(self):
        item = self.selected()
        if item and self.mac and item.meta["mac"] != self.mac:
            self.notify(self.app.tr("Backup belongs to a different board"), severity="warning")
        elif item:
            self.dismiss(item)

    def action_rename(self):
        item, row = self.selected(), self.query_one(DataTable).cursor_row

        def save(value):
            if value is not None:
                self.run(lambda: archive.rename(item, value), row)

        if item:
            self.app.push_screen(Prompt("Rename backup", "Leave blank to show only the model name.", item.label), save)

    def action_details(self):
        item, tr = self.selected(), self.app.tr
        if not item:
            return
        meta = item.meta
        lines = [created(item, tr), f"{chip_name(meta['chip'])}  ·  {meta['mac']}  ·  flash {meta['size'] // 2**20} MB"]
        if item.model:
            lines.append(tr("Model") + " SHA-256\n" + item.model)
        lines += [tr("Backup") + " SHA-256\n" + meta["sha256"], str(item.folder)]
        self.app.push_screen(Details(title(item, tr), Text("\n\n".join(lines))))

    def action_folder(self):
        if item := self.selected():
            self.run(lambda: open_folder(item.folder))

    def action_remove(self):
        item, tr, row = self.selected(), self.app.tr, self.query_one(DataTable).cursor_row
        if not item:
            return
        others = [x for x in self.items if x.folder != item.folder and x.meta["mac"] == item.meta["mac"]]
        if any(x.meta["sha256"] == item.meta["sha256"] for x in others):
            warning = tr("An identical backup remains.")
        elif item.model and any(x.model == item.model for x in others):
            warning = tr("Another backup of this model remains, from a different firmware build.")
        else:
            warning = tr("This is the only backup of this firmware. You cannot restore it after you delete it.")
        text = "\n".join((created(item, tr) + "  ·  " + item.meta["mac"], warning, tr("The ESP32 does not change.")))

        def confirmed(action):
            if action:
                self.run(lambda: archive.remove(item), row)

        self.app.push_screen(Choice(tr("Delete {name}?", name=title(item, tr)), text, [("delete-backup", "Delete")]), confirmed)

    def run(self, work, row=None):
        try:
            work()
        except (OSError, ValueError) as exc:
            self.notify(self.app.tr.error(str(exc)), severity="error", markup=False)
        if row is not None:
            self.reload(row)
