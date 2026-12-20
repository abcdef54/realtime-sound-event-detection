"""Choose several recordings from the workspace. The queue and the comparison share this dialog."""
from __future__ import annotations

from rich.text import Text
from textual import on
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, OptionList, Static

from .i18n import search_text


class Checklist(OptionList):
    """Space and a click mark a row. Enter finishes."""

    BINDINGS = [Binding("space", "select", "Select"), Binding("enter", "screen.done", "Done")]


class RecordingPicker(ModalScreen[list[str]]):
    BINDINGS = [("escape", "dismiss", "Cancel"), ("a", "all", "All or none"), ("slash", "find", "Find")]

    def __init__(self, title: str, done: str, rows: dict[str, tuple[str, str]], selected=()):
        """`rows` maps a recording ID to its title and a short note."""
        super().__init__()
        self.title_text, self.done, self.rows = title, done, rows
        self.selected = {slug for slug in selected if slug in rows}
        self.shown: list[str] = []

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="recording-picker"):
            yield Static(self.title_text, classes="heading", markup=False)
            yield Input(placeholder=tr("/  Find by name"), id="picker-find")
            yield Checklist(id="picker-list")
            yield Static(tr("Space selects   ·   A all or none   ·   / finds   ·   Enter finishes"), classes="muted")
            with Horizontal(classes="dialog-actions"):
                yield Button(id="picker-done", flat=True, classes="primary", action="screen.done")
                yield Button(id="picker-all", flat=True, action="screen.all")
                yield Button(tr("Esc  Cancel"), flat=True, action="screen.dismiss")

    def on_mount(self):
        self.fill()
        self.query_one(Checklist).focus()

    def row(self, slug):
        title, extra = self.rows[slug]
        text = Text(("✓  " if slug in self.selected else "□  ") + title, no_wrap=True, overflow="ellipsis")
        return text.append("   " + extra, self.app.current_theme.variables["quiet"]) if extra else text

    @on(Input.Changed)
    def fill(self):
        query = search_text(self.query_one(Input).value.strip())
        self.shown = [slug for slug, (title, _) in self.rows.items() if query in search_text(f"{title} {slug}")]
        options = self.query_one(Checklist)
        options.clear_options().add_options(self.row(slug) for slug in self.shown)
        options.highlighted = 0 if self.shown else None
        self.update_buttons()

    def update_buttons(self):
        tr = self.app.tr
        done, every = self.query_one("#picker-done", Button), self.query_one("#picker-all", Button)
        done.label = f"{tr(self.done)} ({len(self.selected)})"
        done.disabled = not self.selected
        every.label = "A  " + tr("Select none" if self.all_shown else "Select all")
        for item in (done, every):
            item.refresh(layout=True)

    @property
    def all_shown(self):
        return bool(self.shown) and self.selected.issuperset(self.shown)

    @on(OptionList.OptionSelected)
    def mark(self, event):
        slug = self.shown[event.option_index]
        self.selected ^= {slug}
        event.option_list.replace_option_prompt_at_index(event.option_index, self.row(slug))
        self.update_buttons()

    def action_all(self):
        """Only change the rows that the search shows."""
        self.selected = self.selected.difference(self.shown) if self.all_shown else self.selected.union(self.shown)
        options = self.query_one(Checklist)
        for i, slug in enumerate(self.shown):
            options.replace_option_prompt_at_index(i, self.row(slug))
        self.update_buttons()

    def action_find(self):
        self.query_one(Input).focus()

    @on(Input.Submitted)
    def browse(self):
        self.query_one(Checklist).focus()

    def on_key(self, event):
        if event.key == "down" and isinstance(self.focused, Input):
            self.query_one(Checklist).focus()
            event.stop()

    def action_done(self):
        if self.selected:
            self.dismiss([slug for slug in self.rows if slug in self.selected])
        else:
            self.notify(self.app.tr("Press Space to select a recording."))
