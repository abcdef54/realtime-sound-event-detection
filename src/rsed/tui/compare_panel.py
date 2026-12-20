"""Compare saved runs or prepare missing PC predictions after confirmation."""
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
from .device import verdict
from .published import archives, published_pair
from .services import PROFILES, detect
from .library import Choice
from .recording_picker import RecordingPicker
from ..samples import SAMPLES, prepare_sample
from .views import note, table
from .workspace import duration

TOOLS = {
    "a": "Baseline", "b": "Candidate", "s": "Source", "n": "Choose what to compare", "p": "Profile", "c": "Class", "t": "Time",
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
        self.requested_dataset = None
        self.settings = self.report = self.folder = None
        self.progress = {}
        self.filter = "Changes"
        self.indices_shown = []

    def compose(self):
        for row in ("ab", "sn", "pctr", "iofuhx"):
            with Horizontal(classes="pair-tools", id="pair-tools-" + row):
                for key in row:
                    yield Button(id="pair-" + key, action=f"app.compare_tool('{key}')",
                                 flat=True, classes="primary" if key == "r" else "")
        yield note("pair-scope")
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
        self.requested_dataset = None
        self.settings = self.report = self.folder = None
        self.indices_shown = []
        self.grid.clear(columns=True)

    def open_dataset(self, item):
        self.clear_project()
        self.requested_dataset = item
        self.app.action_page(8)

    def open(self, refresh=False):
        if self.settings is None or refresh:
            if self.app.busy:
                return

            def ready(data):
                (self.files, skipped), self.archived = data
                if skipped:
                    self.notify(self.app.tr("Skipped unreadable runs") + f" · {len(skipped)}", severity="warning")
                self.archived.update((item.title, item.benchmark) for item in self.app.datasets)
                requested, self.requested_dataset = self.requested_dataset, None
                self.defaults(requested is not None)
                if requested:
                    cohort = requested.benchmark["cohort"]
                    other = next(d for d in self.app.datasets if d.key != requested.key
                                 and d.benchmark["cohort"] == cohort)
                    self.settings = replace(self.settings, left=other.title, right=requested.title)
                    self.reset_report()
                if self.app.page == 8:
                    self.query_one("#pair-a").focus()

            self.app.start_job(self.app.tr("Loading saved runs"), lambda: (inventory(self.app.store), archives(self.app.store)), ready)
        else:
            self.render_panel()
            (self.grid if self.indices_shown else self.query_one("#pair-a")).focus()

    def defaults(self, published):
        names = sorted(self.archived if published else self.files)
        if published:
            names = next((runs for runs in self.datasets().values() if len(runs) > 1), names)
        b = self.app.model if self.app.model in names else (names[-1] if names else "")
        if not published and not b and self.app.model in self.app.specs:
            b = self.app.model
        a = next((k for k in names if k != b), "")
        self.settings = Settings(a, b, self.app.profile, self.app.aware,
                                 None if self.app.deadline == "@any" else 5, published)
        self.reset_report()

    def datasets(self):
        """Saved scores grouped by their audio and labels."""
        groups = {}
        for name in sorted(self.archived, key=lambda k: self.archived[k].get("device", "")):
            groups.setdefault(self.archived[name].get("cohort") or name, []).append(name)
        return groups

    def dataset_label(self, name):
        data = self.archived.get(name, {})
        item = next((d for d in self.app.datasets if d.title == name), None)
        title = item.name if item else f"{self.app.tr('Imported scores')} {data.get('cohort', '')[:8]}".strip()
        try:
            rows = next(iter(data["scores"].values()))
            return f"{title} ({self.app.tr('{count} files', count=rows[0]['recordings'])})"
        except (KeyError, IndexError, StopIteration, TypeError):
            return title

    def shared_clips(self):
        s = self.settings
        both = self.files.get(s.left, {}).keys() & self.files.get(s.right, {}).keys()
        return both if s.recordings is None else both.intersection(s.recordings)

    def scope(self):
        """Say which recordings or which dataset the two runs use."""
        tr, s = self.app.tr, self.settings
        if s.published:
            names = [self.dataset_label(k) if k else "—" for k in (s.left, s.right)]
            same = names[0] == names[1] and self.archived.get(s.left, {}).get("cohort") == self.archived.get(
                s.right, {}).get("cohort")
            text = names[0] if same else f"A {names[0]}   ·   B {names[1]}"
            return tr("Saved scores from page 4") + "   ·   " + text
        parts = [tr("Workspace") + " " + self.app.store.name, tr("{count} recordings on page 3", count=len(self.app.clips)),
                 tr("{count} with results from A and B", count=len(self.shared_clips()))]
        return "   ·   ".join(parts)

    def profile_choices(self):
        def available(name):
            if self.settings.published:
                from ..recordings.benchmarks import unpack
                return list(unpack(self.archived[name])["class_aware_any"]) if name in self.archived else []
            if name not in self.files and name in self.app.specs:
                return list(self.app.specs[name][0].sites)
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

    def device(self, name):
        if not name:
            return ""
        if self.settings.published:
            return self.archived.get(name, {}).get("device", "?")
        if name.endswith("_board") or " · ESP32" in name:
            return "ESP32"
        if name.count(" · ") >= 2:
            return name.rsplit(" · ", 1)[1]
        return "PC"

    def caption(self, name):
        if not name:
            return ""
        device = self.device(name)
        return name if name.startswith(device + " · ") else f"{device} · {name.removesuffix('_board')}"

    def update_buttons(self):
        tr, s, report = self.app.tr, self.settings, self.report
        if s is None:
            return
        if s.published:
            subset = tr("Dataset") + ": " + (self.dataset_label(s.left) if s.left else "—")
        elif s.recordings is None:
            subset = tr("Recordings") + ": " + tr("all")
        else:
            subset = tr("Recordings") + ": " + tr("{count} selected", count=len(s.recordings))
        labels = dict(a=self.caption(s.left) or tr("Baseline"), b=self.caption(s.right) or tr("Candidate"),
                      s=tr("Source") + ": " + tr("Dataset scores" if s.published else "Recordings on page 3"),
                      n=subset,
                      c=tr("Class-aware" if s.aware else "Class-agnostic"),
                      p=tr(PROFILES.get(s.profile, s.profile or "—")),
                      t="@5s" if s.deadline else "@any")
        if report and "devices" in report:
            for key, value, device in zip(("a", "b"), (s.left, s.right), report["devices"]):
                if not labels[key].startswith(device + " · "):
                    labels[key] = device + " · " + value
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
            button.display = (key not in ("c", "t") or not self.overlap_only()) and (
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
        self.query_one("#pair-scope", Static).update(self.scope())
        if not report:
            summary_box.update(tr("Choose A and B. Press R to see what B gained or missed."))
            if s.left and s.left == s.right:
                hint = "Choose two different runs."
            elif s.published:
                hint = "Saved benchmarks · Choose two runs on the same dataset."
            elif not s.left or not s.right or self.needs_predictions():
                hint = ("Run two detectors on the bundled samples. Choose A and B, then press R." if not self.app.clips
                        else "Choose A and B. R can run missing PC predictions on the same recordings.")
            else:
                hint = "Only shared recordings count. Add labels in Web review to measure accuracy."
            notes.update(tr(hint))
            return
        content = summary(report, tr, self.app.current_theme)
        if "rates" in report:
            if not any(report["labeled"]):
                content = Text(tr("No event labels. Accuracy is unavailable."))
            a, b = report["rates"]
            content.append(f"\n{tr('alerts/h')}   {a:.2f} → {b:.2f}")
        timing = report["performance"].get("elapsed_ms")
        if timing:
            content.append(f"\n{tr('Time per run')}   {timing['a']:.1f} → {timing['b']:.1f} ms")
        memory = report["performance"].get("process_peak_bytes")
        if memory:
            content.append(f"\n{tr('Peak process memory')}   {memory['a']/2**20:.1f} → {memory['b']/2**20:.1f} MiB")
        devices = report.get("devices") or [self.device(k) for k in (s.left, s.right)]
        for letter, device, perf in zip("AB", devices, report.get("device_performance", [{}, {}])):
            line = "PC" if device == "PC" and "ESP32" in devices else verdict(device, perf, tr)
            if "elapsed_ms" in perf:
                line += f" · {perf['elapsed_ms']:.1f} ms/" + tr("File")
            content.append(f"\n{letter}  " + line)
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
            reasons.append("Saved totals have no audio to play.")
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
            if s.published:
                options = [(name, self.caption(name)) for name in sorted(self.archived, key=self.device)]
            else:
                names = sorted(set(self.files) | set(self.app.specs), key=lambda k: (self.device(k) != "PC", k))
                options = [(name, self.caption(name) + "   ·   " + (tr("{count} saved", count=len(self.files[name]))
                            if name in self.files else tr("Run on PC"))) for name in names]
            field = "left" if key == "a" else "right"
            self.choose(TOOLS[key], options, lambda k: update(**{field: k}), getattr(s, field))
        elif key == "s":
            if s.published or len(self.archived) >= 2:
                self.defaults(not s.published)
            else:
                self.notify(tr("No dataset scores to compare. Score the same folder with two detectors on page 4."))
        elif key == "n":
            self.choose_dataset() if s.published else self.choose_recordings()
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
            elif self.needs_predictions():
                self.offer_predictions()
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

    def choose_dataset(self):
        groups = [(runs, f"{self.dataset_label(runs[0])}   ·   " + self.app.tr("{count} runs", count=len(runs)))
                  for runs in self.datasets().values() if len(runs) > 1]

        def ready(runs):
            s = self.settings
            left = s.left if s.left in runs else next(k for k in runs if k != s.right)
            right = s.right if s.right in runs and s.right != left else next(k for k in runs if k != left)
            self.settings = replace(s, left=left, right=right)
            self.reset_report()

        if groups:
            self.choose("Choose a dataset", groups, ready,
                        next((runs for runs, _ in groups if self.settings.left in runs), None))
        else:
            self.notify(self.app.tr("No dataset scores to compare. Score the same folder with two detectors on page 4."))

    def available(self):
        """Recordings that have a run of both sides, or can get it on this computer."""
        s, clips = self.settings, self.app.clips
        sides = [self.files.get(name, {}) for name in (s.left, s.right) if name not in self.app.specs]
        return [slug for slug in clips if all(slug in side for side in sides)]

    def choose_recordings(self):
        app, tr, s = self.app, self.app.tr, self.settings
        slugs = self.available()
        if not slugs:
            self.notify(tr("No shared recordings. Run both detectors on the same audio first."))
            return

        def state(slug):
            return "   ".join(f"{side} {'✓' if slug in self.files.get(name, {}) else '—'}"
                              for side, name in (("A", s.left), ("B", s.right)))

        rows = {slug: (app.clips[slug].get("title") or slug,
                       f"{duration(app.clips[slug]['duration'])}   {state(slug)}") for slug in slugs}

        def ready(chosen):
            if chosen:
                self.settings = replace(s, recordings=None if len(chosen) == len(slugs) else tuple(chosen))
                self.reset_report()

        app.push_screen(RecordingPicker(tr("Choose recordings to compare"), "Use these", rows,
                                        slugs if s.recordings is None else s.recordings), ready)

    def needs_predictions(self):
        s = self.settings
        if s.published:
            return False
        if s.recordings is None or not s.left or not s.right:
            return not self.shared_clips()
        return bool(self.missing())

    def missing(self):
        """Chosen recordings that still need a run and can get it on this computer."""
        s = self.settings
        return [slug for slug in self.available() if slug in s.recordings
                and any(slug not in self.files.get(name, {}) for name in (s.left, s.right))]

    def offer_predictions(self):
        app, s = self.app, self.settings
        models = (s.left, s.right)
        # A saved device or external revision can only be paired on its existing recordings.
        targets = set(self.available() if s.recordings is None else self.missing())
        samples = not app.clips and all(name in app.specs for name in models)
        if not targets and not samples:
            self.notify(app.tr("No shared recordings. Run both detectors on the same audio first."))
            return
        count = len(SAMPLES) if samples else len(targets)
        prompt = app.tr("Run missing predictions on PC?")
        what = app.tr("Included samples") if samples else app.tr("Recordings")
        detail = f"{s.left}  ↔  {s.right}\n{what} · {count}"
        app.push_screen(Choice(prompt, detail, [("prepare-pair", "Run and compare")]),
                        lambda ok: self.prepare_pair(models, sorted(targets), samples) if ok else None)

    def prepare_pair(self, models, slugs, samples):
        app, store = self.app, self.app.store

        def compute():
            if samples:
                for name in SAMPLES:
                    slugs.append(prepare_sample(store, name))
            jobs = [(model, slug) for model in models if model in app.specs
                    for slug in slugs if slug not in self.files.get(model, {})]
            for i, (model, slug) in enumerate(jobs):
                app.progress(i, len(jobs))
                detect(store, slug, model, lambda n, total: app.progress(i * total + n, len(jobs) * total))
            return inventory(store)

        def refresh(error):
            if samples:
                for slug in slugs:
                    app.clips[slug] = store.meta(slug)
                    app.modified[slug] = store.path(slug).stat().st_mtime
            for model in models:
                app.local.pop(model, None)
            app.fill_clips()
            app.fill_scores()
            if error:
                self.settings = None
                if app.page == 8:
                    app.call_after_refresh(self.open)

        def ready(result):
            self.files, _ = result
            self.reset_report()
            self.run_pair()

        app.start_job(app.tr("Run and compare"), compute, ready, can_stop=True, settled=refresh)

    def run_pair(self):
        s = self.settings

        def compute():
            data = (published_pair(s, self.archived) if s.published else
                    compare(self.app.store, s, files=self.files, progress=self.app.progress))
            if s.published:
                items = {d.title: d for d in self.app.datasets}
                if s.left in items and s.right in items:
                    runs = [items[k] for k in (s.left, s.right)]
                    data["rule"] = "Dataset benchmarks"
                    data["demo"] = all(d.demo for d in runs)
                    data["rates"] = [d.rate(s.profile) for d in runs]
                    data["labeled"] = [d.labeled for d in runs]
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
            saved = self.report["settings"]
            if saved.get("recordings") is not None:
                saved = dict(saved, recordings=tuple(saved["recordings"]))
            self.settings = Settings(**saved)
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
