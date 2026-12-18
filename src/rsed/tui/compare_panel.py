"""Compare saved runs without starting inference or changing the active detector."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

from rich.text import Text
from textual import on
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, OptionList, Static
from textual.widgets.option_list import Option

from ..comparisons import history
from ..comparisons.engine import Settings, compare, inventory, profiles
from .controls import Details
from .published import archives, published_pair
from .services import PROFILES
from .views import note, table

TOOLS = {
    "a": "Baseline", "b": "Candidate", "s": "Source", "p": "Profile", "c": "Class", "t": "Time",
    "r": "Compare", "i": "By sound", "o": "Coverage", "f": "Filter", "u": "Review queue",
    "h": "History", "x": "Export", "space": "Listen",
}
PENDING = ("Lost", "Missed by both", "New false alert", "Device mismatch", "Needs judgment",
           "Gained", "Resolved false alert", "Earlier", "Later")
FILTERS = ("Changes", "Review queue", "All events", *PENDING, "Both detected", "Alert")


class Pick(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, title, options, selected=None):
        super().__init__()
        self.title_text, self.options, self.selected = title, options, selected

    def compose(self):
        with Vertical(classes="dialog", id="pair-options"):
            yield Static(self.title_text, classes="heading", markup=False)
            yield OptionList(*(Option(Text(label)) for _, label in self.options))
            yield Button(self.app.tr("Esc  Cancel"), action="screen.dismiss", flat=True)

    def on_mount(self):
        menu = self.query_one(OptionList)
        menu.highlighted = next((i for i, (v, _) in enumerate(self.options) if v == self.selected), 0)
        menu.focus()

    @on(OptionList.OptionSelected)
    def pick(self, event):
        self.dismiss(self.options[event.option_index][0])


def summary(report, tr, theme):
    pair = report["metrics"]
    if not pair:
        return Text(tr("No comparable scores. Open Coverage for details."))
    text = Text(f"{'':15}{'A':>12}{'B':>12}{tr('Change'):>13}", style="bold")
    for key, title in (("recall", "Recall"), ("precision", "Precision"), ("f1", "F1"), ("hits", "Found")):
        a, b = pair["a"], pair["b"]
        delta = pair["delta"].get(key)
        if key == "hits":
            values = [f"{side['hits']}/{side['events']}" for side in (a, b)]
            change = f"{delta:+}" if delta is not None else "—"
        else:
            values = [tr.percent(side[key]) for side in (a, b)]
            change = f"{100 * delta:+.2f} pp" if delta is not None else "—"
        text.append(f"\n{tr(title):<15}{values[0]:>12}{values[1]:>12}", "not bold")
        color = theme.primary if delta and delta > 0 else theme.secondary if delta else theme.variables["quiet"]
        text.append((change.replace(".", ",") if tr.lang == "vi" else change).rjust(13), color)
    return text


def details(report, tr, classes):
    if classes:
        text = Text()
        for label, pair in report["classes"].items():
            text.append(label + "\n", "bold")
            for key in ("recall", "precision", "f1"):
                change = pair["delta"].get(key)
                value = "—" if change is None else f"{100*change:+.2f} pp"
                text.append(f"{tr(key.title()):<12}{tr.percent(pair['a'][key]):>10}"
                            f"{tr.percent(pair['b'][key]):>11}{value:>13}\n")
        return Text(" " * 21 + "A          B\n") + text if text else Text(tr("No comparable scores. Open Coverage for details."))
    text = Text(tr(report.get("rule", "No matching results")) + "\n", "bold")
    if not report["settings"]["published"]:
        text.append(tr("Only the shared labeled recordings contribute to local scores.") + "\n")
    if report.get("rule") == "Window decisions":
        text.append(tr("Precision uses reviewed and inferred alerts.") + "\n")
    for letter, item in zip("AB", report["identities"]):
        text.append(f"\n{letter}  " + ", ".join(item["labels"]) + "\n")
        if item.get("mapping"):
            text.append(str(item["mapping"]) + "\n")
    for side, key in zip("AB", ("only_a", "only_b")):
        text.append(f"\n{side}  {tr('Only here')} ({len(report[key])})   " + ", ".join(report[key]) + "\n")
    for slug, why in report["excluded"].items():
        text.append(f"{slug}   {tr(why)}\n")
    title = ("ESP32 · median times and tensor arena size" if report["settings"]["published"] and "tensor_arena_bytes" in report["performance"] else
             "Performance · median over paired recordings")
    text.append("\n" + tr(title) + "\n", "bold")
    if not report["performance"]:
        text.append(tr("No paired timing or memory measurements.") + "\n")
    for key, item in report["performance"].items():
        scale = 2**20 if key.endswith("_bytes") else 1
        unit = " MiB" if scale > 1 else " ms" if key.endswith("_ms") else ""
        text.append(f"{tr(key)}   {item['a']/scale:.3f} → {item['b']/scale:.3f}{unit}   "
                    f"({item['delta']/scale:+.3f}, n={item['recordings']})\n")
    text.append("\n" + tr("Scored recordings") + "\n" + ", ".join(report["scored"]))
    return text


class ComparePanel(VerticalScroll):
    def __init__(self):
        super().__init__(id="page-8", classes="page")
        self.files, self.archived = {}, {}
        self.settings = self.report = self.folder = None
        self.progress = {}
        self.filter = "Changes"
        self.indices_shown = []

    def compose(self):
        for row in ("ab", "spctr", "iofuhx"):
            with Horizontal(classes="pair-tools", id="pair-tools-" + row):
                for key in row:
                    yield Button(id="pair-" + key, action=f"app.compare_tool('{key}')",
                                 flat=True, classes="primary" if key == "r" else "")
        yield note("pair-summary", "")
        yield note("pair-notes")
        yield table("pair-grid")
        with Horizontal(classes="pair-tools"):
            yield Button(id="pair-enter", action="app.compare_tool('enter')", flat=True)
            yield Button(id="pair-space", action="app.compare_tool('space')", flat=True)

    @property
    def grid(self):
        return self.query_one("#pair-grid", DataTable)

    def clear_project(self):
        self.files, self.archived, self.progress = {}, {}, {}
        self.settings = self.report = self.folder = None
        self.indices_shown = []
        self.grid.clear(columns=True)

    def open(self, refresh=False):
        if self.settings is None or refresh:
            if self.app.busy:
                return

            def ready(data):
                (self.files, skipped), self.archived = data
                if skipped:
                    self.notify(self.app.tr("Skipped unreadable runs") + f" · {len(skipped)}", severity="warning")
                self.defaults(len(self.files) < 2 and len(self.archived) >= 2)
                if self.app.page == 8:
                    self.query_one("#pair-a").focus()

            self.app.start_job(self.app.tr("Loading saved runs"), lambda: (inventory(self.app.store), archives(self.app.store)), ready)
        else:
            self.render_panel()
            (self.grid if self.indices_shown else self.query_one("#pair-a")).focus()

    def defaults(self, published):
        names = sorted(self.archived if published else self.files)
        b = self.app.model if self.app.model in names else (names[-1] if names else "")
        a = next((k for k in names if k != b), "")
        self.settings = Settings(a, b, self.app.profile, self.app.aware,
                                 None if self.app.deadline == "@any" else 5, published)
        self.reset_report()

    def profile_choices(self):
        def available(name):
            if self.settings.published:
                from ..recordings.benchmarks import unpack
                return list(unpack(self.archived[name])["class_aware_any"]) if name in self.archived else []
            return profiles(self.app.store, self.files.get(name, {}))
        left = available(self.settings.left)
        right = available(self.settings.right)
        return [p for p in left if p in right]

    def overlap_only(self):
        s = self.settings
        return s.published and any(self.archived.get(k, {}).get("rule") == "overlap" for k in (s.left, s.right))

    def reset_report(self):
        if self.overlap_only():
            self.settings = replace(self.settings, aware=True, deadline=None)
        self.report = self.folder = None
        self.progress = {}
        sites = self.profile_choices()
        if self.settings.profile not in sites:
            self.settings = replace(self.settings, profile=sites[0] if sites else None)
        self.render_panel()

    def on_resize(self):
        if self.is_mounted and self.settings:
            self.update_buttons()

    def update_buttons(self):
        tr, s, report = self.app.tr, self.settings, self.report
        if s is None:
            return
        labels = dict(a=s.left or tr("Baseline"), b=s.right or tr("Candidate"),
                      s=tr("From file" if s.published else "My runs"),
                      c=tr("Class-aware" if s.aware else "Class-agnostic"),
                      p=tr(PROFILES.get(s.profile, s.profile or "—")),
                      t="@5s" if s.deadline else "@any")
        if self.size.width < 104:
            labels.update(i=tr("Sounds"), o=tr("Scope"), f=tr("Filter"), u=tr("Review"), x=tr("Export files"))
        if self.size.width < 78:
            labels.update(c=tr("Exact" if s.aware else "Any type"), h=tr("Log"), u=tr("Review"))
        for key, name in dict(TOOLS, enter="Inspect").items():
            button = self.query_one("#pair-" + key, Button)
            value = labels.get(key, tr(name))
            shortcut = key.title() if key in ("space", "enter") else key.upper()
            button.label = Text(f"{shortcut} {value}", no_wrap=True, overflow="ellipsis")
            button.tooltip = tr(name)
            button.display = (key != "s" or len(self.archived) >= 2) and (
                key not in ("c", "t") or not self.overlap_only()) and (
                key not in ("i", "o", "x", "f", "u") or bool(report))
            button.disabled = (not button.display or (not report and key in ("i", "o", "x"))
                               or (key in ("f", "u") and not (report and report["rows"]))
                               or (key in ("space", "enter") and not self.indices_shown))

    def render_panel(self):
        self.update_buttons()
        tr, s, report = self.app.tr, self.settings, self.report
        self.grid.clear(columns=True)
        self.indices_shown = []
        summary_box = self.query_one("#pair-summary", Static)
        notes = self.query_one("#pair-notes", Static)
        self.grid.display = self.query_one("#pair-enter").parent.display = False
        if not report:
            summary_box.update(tr("Choose A and B. Press R to see what B gained or missed."))
            notes.update(tr("Choose two different runs.") if s.left and s.left == s.right else
                         tr("Run two detectors on the same recording, then press F5.") if not s.left or not s.right
                         else tr("Imported scores have no audio to play.") if s.published
                         else tr("Only shared recordings count. Add labels in Web review to measure accuracy."))
            return
        content = summary(report, tr, self.app.current_theme)
        timing = report["performance"].get("elapsed_ms")
        if timing:
            content.append(f"\n{tr('Time per run')}   {timing['a']:.1f} → {timing['b']:.1f} ms")
        memory = report["performance"].get("process_peak_bytes")
        if memory:
            content.append(f"\n{tr('Peak process memory')}   {memory['a']/2**20:.1f} → {memory['b']/2**20:.1f} MiB")
        summary_box.update(content)
        notes.update(self.note())
        if not report["rows"]:
            return
        self.grid.display = self.query_one("#pair-enter").parent.display = True
        compact = self.size.width < 78
        headings = ("Kind", "ID", "Sound", "s", "A", "B") if compact else (
            "Change", "Recording", "Sound", "Time", "A", "B")
        self.grid.add_columns(*(tr(x) for x in headings))
        for i in self.indices(self.filter):
            row = report["rows"][i]
            self.indices_shown.append(i)
            kind = tr(row["kind"])
            if str(i) in self.progress:
                kind = "✓ " + kind
            def cell(value, limit):
                return Text(value if len(value) <= limit else value[:limit-1] + "…")
            self.grid.add_row(cell(kind, 13 if compact else 24), cell(row["slug"], 10 if compact else 22),
                              cell(row["label"], 9 if compact else 20),
                              *("—" if row[k] is None else f"{row[k]:.2f}" for k in ("time", "a", "b")), key=str(i))
        for key in ("enter", "space"):
            self.query_one("#pair-" + key).disabled = not self.indices_shown

    def indices(self, mode):
        for i, row in enumerate(self.report["rows"]):
            kind = row["kind"]
            if mode == "Review queue":
                if kind in PENDING and str(i) not in self.progress:
                    yield i
            elif mode == kind or mode == "All events" or (mode == "Changes" and kind in PENDING
                                                          and kind not in ("Needs judgment", "Missed by both")):
                yield i

    def note(self):
        tr, r = self.app.tr, self.report
        info = [tr(r.get("rule", "No matching results")), f"{r.get('shared_count', len(r['scored']))} {tr('Recordings')}"]
        if r["only_a"] or r["only_b"] or r["excluded"]:
            info.append(f"A +{len(r['only_a'])}  B +{len(r['only_b'])}  {tr('Excluded')} {len(r['excluded'])}")
        if r["rows"]:
            info.append(f"{tr(self.filter)} {len(list(self.indices(self.filter)))}")
        if self.progress:
            info.append(tr("Saved review"))
        if r["rows"] and self.filter == "Changes":
            counts = Counter(row["kind"] for row in r["rows"])
            info.append(f"{tr('Gained')} {counts['Gained']}  ·  {tr('Lost')} {counts['Lost']}")
        reasons = list(r["warnings"]) + list(Counter(r["excluded"].values()))[:2]
        if r["settings"]["published"]:
            reasons.append("Imported scores have no audio to play.")
        if any(k.startswith("hash:") for k in self.progress):
            reasons.append("Annotations changed. Compare again to update scores.")
        return "   ·   ".join(info) + ("\n" + " · ".join(tr(x) for x in reasons) if reasons else "")

    def choose(self, title, options, callback, selected=None):
        if options:
            self.app.push_screen(Pick(self.app.tr(title), options, selected),
                                 lambda value: callback(value) if value is not None else None)
        else:
            self.notify(self.app.tr("No matching results"))

    def command(self, key):
        if self.app.busy or not self.settings:
            return
        tr, s = self.app.tr, self.settings

        def update(**kwargs):
            self.settings = replace(s, **kwargs)
            self.reset_report()

        if key in ("a", "b"):
            names = self.archived if s.published else self.files
            field = "left" if key == "a" else "right"
            self.choose(TOOLS[key], [(k, k) for k in sorted(names)], lambda k: update(**{field: k}), getattr(s, field))
        elif key == "s":
            if len(self.archived) >= 2:
                self.defaults(not s.published)
        elif key == "p":
            sites = self.profile_choices()
            self.choose("Profile", [(i, tr(PROFILES.get(k, k or "—"))) for i, k in enumerate(sites)],
                        lambda i: update(profile=sites[i]))
        elif key == "c":
            update(aware=not s.aware)
        elif key == "t":
            update(deadline=None if s.deadline else 5)
        elif key == "r":
            if not s.left or not s.right or s.left == s.right:
                self.notify(tr("Choose two different runs."))
            elif not self.profile_choices():
                self.notify(tr("No common profile. Use K in Recordings to overlay runs."), severity="warning")
            else:
                self.run_pair()
        elif key == "h":
            self.choose("History", list(history.history(self.app.store)), self.restore)
        elif not self.report:
            self.notify(tr("Press R to compare first."))
        elif key in ("i", "o"):
            self.app.push_screen(Details(tr(TOOLS[key]), details(self.report, tr, key == "i")))
        elif key == "f":
            options = [(mode, f"{tr(mode)}   {len(list(self.indices(mode)))}") for mode in FILTERS]
            self.choose("Filter", options, self.show_filter, self.filter)
        elif key == "u":
            self.show_filter("Review queue")
            if self.indices_shown:
                self.inspect()
        elif key == "x":
            try:
                path = history.export(self.folder, self.report, self.progress)
                self.app.push_screen(Details(tr("Export"), Text(str(path.resolve()))))
            except OSError as exc:
                self.notify(str(exc), severity="error", markup=False)
        elif key in ("enter", "space") and self.indices_shown:
            self.inspect(key == "space")

    def run_pair(self):
        s = self.settings

        def compute():
            data = (published_pair(s, self.archived) if s.published else
                    compare(self.app.store, s, files=self.files, progress=self.app.progress))
            return data, history.save(self.app.store, data)

        def ready(result):
            self.report, self.folder = result
            self.progress = {}
            self.show_filter("Changes" if next(self.indices("Changes"), None) is not None else "All events")
            self.app.status(self.app.tr("Comparison saved. H opens history."))

        self.app.start_job(self.app.tr("Compare"), compute, ready, can_stop=True)

    def show_filter(self, mode):
        self.filter = mode
        self.render_panel()
        if self.app.page == 8:
            focus = "#pair-f" if self.report["rows"] else "#pair-o"
            (self.grid if self.indices_shown else self.query_one(focus)).focus()

    def restore(self, folder):
        try:
            self.report, self.progress = history.load(folder)
            self.folder = folder
            self.settings = Settings(**self.report["settings"])
            self.show_filter("All events")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.notify(str(exc), severity="error", markup=False)

    @on(DataTable.RowSelected, "#pair-grid")
    def inspect_row(self):
        self.inspect()

    def inspect(self, play=False):
        from .pair_review import PairReview
        if self.indices_shown:
            self.app.push_screen(PairReview(self, self.grid.cursor_row, play), self.after_review)

    def after_review(self, position):
        if isinstance(position, tuple):
            position, filename, timestamp, slug = position
            self.app.open_review(filename, self.settings.profile or "", timestamp, slug=slug)
        self.render_panel()
        if self.indices_shown:
            self.grid.move_cursor(row=min(position or 0, len(self.indices_shown)-1), animate=False)
            self.grid.focus()
