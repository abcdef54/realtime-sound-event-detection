"""Inspect stored detector outputs without loading the detector that created them."""
from __future__ import annotations

from datetime import datetime

from rich.text import Text
from textual import on
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, OptionList, Static
from textual.widgets.option_list import Option

from ..recordings.performance import describe
from ..recordings.results import export_result, import_result, overlap_counts, read_result, saved_results
from .controls import Details, Prompt
from .events import Event, Hit
from .services import audio_path


def saved_points(docs: dict[str, dict]) -> list[Event]:
    """Group identical markers while retaining every original interval and score."""
    groups = {}
    for source, doc in docs.items():
        for i, event in enumerate(doc["events"]):
            when = event.get("alert_s")
            key = (event["start_s"] if when is None else when, event["label"])
            groups.setdefault(key, []).append(Hit(i, source, event.get("profile") or ""))
    return [Event(t, (label,), tuple(hits)) for (t, label), hits in sorted(groups.items())]


class SavedRuns(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Close"), ("a", "add", "Import JSON"),
                ("f9", "report", "Report"), ("e", "score", "Score"), ("b", "overlay", "All runs"), ("x", "export", "Export CSV")]

    def __init__(self, store, slug):
        super().__init__()
        self.store, self.slug = store, slug
        self.docs = {}

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="saved-panel"):
            yield Static(f"{tr('Saved runs')}  /  {self.slug}", classes="heading", markup=False)
            yield OptionList()
            yield Static(id="saved-status", markup=False)
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Enter  Timeline"), action="screen.inspect_run", flat=True, classes="primary")
                yield Button("B  " + tr("All runs"), action="screen.overlay", flat=True)
                yield Button("E  " + tr("Score"), action="screen.score", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("A  " + tr("Import JSON"), action="screen.add", flat=True)
                yield Button("X  " + tr("Export CSV"), action="screen.export", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("F9  " + tr("Report"), action="screen.report", flat=True)
                yield Button(tr("Esc  Close"), action="screen.dismiss", flat=True)

    def on_mount(self):
        self.reload()

    def reload(self, selected=None):
        tr = self.app.tr
        options = self.query_one(OptionList)
        options.clear_options()
        self.docs.clear()
        duration = self.store.meta(self.slug)["duration"]
        for path in saved_results(self.store, self.slug):
            native = path.name.startswith("model_")
            try:
                doc = read_result(path, self.slug, duration, legacy=native)
                det = doc["detector"]
                source = doc.get("source", "PC") if native else tr("Imported")
                if not native and path.stem == det["fingerprint"]:
                    source = "PC"
                title = f"{det['id']} {det['version']}   ·   {source}   ·   {len(doc['events'])}"
                if not native:
                    title += f"   ·   {path.stem[:8]}"
                self.docs[path.name] = doc
                options.add_option(Option(Text(title), id=path.name))
            except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
                options.add_option(Option(Text(f"{path.name}  ·  {exc}"), disabled=True))
        options.highlighted = options.get_option_index(selected.name) if selected else next(
            (options.get_option_index(key) for key in self.docs), None)
        self.query_one("#saved-status", Static).update(
            "" if self.docs else tr("No saved runs. Press A to import JSON."))
        options.focus()

    @on(OptionList.OptionHighlighted)
    def show_measurements(self, event):
        if event.option.id in self.docs:
            doc = self.docs[event.option.id]
            self.query_one("#saved-status", Static).update(describe(doc))

    def action_add(self):
        def load(value):
            if not value:
                return
            try:
                self.reload(import_result(self.store, self.slug, audio_path(value)))
            except (OSError, ValueError, OverflowError) as exc:
                self.notify(str(exc), severity="error", markup=False)
        self.app.push_screen(Prompt("Import JSON", "Paste the path to an RSED result v1 JSON file."), load)

    def selection(self):
        options = self.query_one(OptionList)
        if options.highlighted is not None:
            return options.get_option_at_index(options.highlighted).id

    @on(OptionList.OptionSelected)
    def action_inspect_run(self):
        key = self.selection()
        if key in self.docs:
            self.show_runs({key: self.docs[key]})

    def action_overlay(self):
        self.show_runs(self.docs)

    def show_runs(self, docs):
        points = saved_points(docs)
        if points:
            self.dismiss((docs, points))
        else:
            self.notify(self.app.tr("No events in this selection."))

    def action_score(self):
        key = self.selection()
        if key not in self.docs:
            return
        tr = self.app.tr
        try:
            labels = self.store.labels_of(self.slug)
            counts = overlap_counts(self.docs[key], labels) if labels else {}
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.notify(str(exc), severity="error", markup=False)
            return
        if not counts:
            self.notify(tr("This run needs annotations with matching class IDs."))
            return
        text = Text(tr("Same class and overlapping times. Each event counts once."))
        for profile, (matched, actual, predicted) in counts.items():
            recall = matched / actual
            precision = matched / predicted if predicted else 0.
            f1 = 2 * matched / (actual + predicted)
            text.append(f"\n\n{profile or '—'}   ·   {matched}/{actual}\n")
            text.append(f"Recall {tr.percent(recall)}   Precision {tr.percent(precision)}   F1 {tr.percent(f1)}")
        self.app.push_screen(Details(tr("Event overlap"), text))

    def action_report(self):
        key = self.selection()
        if key in self.docs:
            self.dismiss(key)

    def action_export(self):
        key = self.selection()
        if key not in self.docs:
            return
        path = self.store.path(self.slug) / datetime.now().strftime("events_%Y%m%d_%H%M%S_%f.csv")
        try:
            export_result(self.docs[key], path)
        except OSError as exc:
            self.notify(str(exc), severity="error", markup=False)
        else:
            self.app.push_screen(Details(self.app.tr("Saved events"), Text(str(path))))
