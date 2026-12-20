"""Batch controls and progress. The queue stays mounted while browsing other pages."""
from __future__ import annotations

from collections import Counter
from time import monotonic, time

from rich.text import Text
from textual import on
from textual.coordinate import Coordinate
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, DataTable, Static

from .batch import Progress, Queue, Runner
from .recording_picker import RecordingPicker
from .views import note
from .workspace import duration


def clock(seconds):
    if seconds is None:
        return "—"
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return (f"{hours}:" if hours else "") + f"{minutes:02}:{seconds:02}"


def task_time(task):
    if not task.elapsed:
        return "—"
    return "<1s" if task.elapsed < 1 else clock(task.elapsed)


def estimate(seconds):
    return "—" if seconds is None else "~" + clock(seconds)


ACTIONS = {
    "target": ("p", "Target"),
    "one": ("k", "Add selected"),
    "visible": ("a", "Add visible"),
    "choose": ("n", "Choose recordings"),
    "start": ("r", "Start batch"),
    "retry": ("y", "Retry row"),
    "details": ("d", "Show log"),
    "remove": ("delete", "Remove row"),
    "clear": ("c", "Clear done"),
}


class TaskTable(DataTable):
    """Home and End navigate recordings in a row-oriented table."""

    def action_scroll_home(self):
        self.action_scroll_top()

    def action_scroll_end(self):
        self.action_scroll_bottom()


class QueuePanel(VerticalScroll):
    shortcuts = {key: name for name, (key, _) in ACTIONS.items()}

    def __init__(self):
        super().__init__(id="page-7", classes="page")
        self.board = False
        self.running = False
        self.expanded = False
        self.progress: Progress | None = None
        self.active = None
        self.started = None
        self.queue = None

    def compose(self):
        yield note("queue-title", "heading")
        yield note("queue-scope")
        for group, actions in (("run", ("target", "start")), ("add", ("one", "visible", "choose")),
                               ("rows", ("retry", "details", "remove", "clear"))):
            with Horizontal(classes="queue-actions", id="queue-actions-" + group):
                for name in actions:
                    yield Button(id="queue-" + name, flat=True, classes="primary" if name == "start" else "")
        yield note("batch-status", "")
        yield note("batch-meter", "")
        yield note("batch-stats")
        yield TaskTable(id="tasks", cursor_type="row", zebra_stripes=True, cursor_background_priority="css")
        yield note("task-info", "info")
        with VerticalScroll(id="task-log"):
            yield note("task-lines", "")

    def on_mount(self):
        self.queue = Queue(self.app.store)
        self.board = any(task.board and task.state != "Done" for task in self.queue.tasks)
        self.set_interval(1, self.tick)

    def on_resize(self):
        if self.display:
            self.rebuild()

    def tick(self):
        if self.running and self.display:
            self.render_progress()

    @property
    def grid(self):
        return self.query_one("#tasks", DataTable)

    @property
    def current(self):
        index = self.grid.cursor_row
        return self.queue.tasks[index] if 0 <= index < len(self.queue.tasks) else None

    @property
    def visible_slugs(self):
        return [row.key.value for row in self.app.query_one("#clips", DataTable).ordered_rows
                if row.key.value in self.app.clips]

    def open(self):
        if self.app.restriction("both"):
            self.board = False
        self.rebuild()
        self.grid.focus()

    def rebuild(self):
        if self.queue is None:
            return
        tr = self.app.tr
        grid = self.grid
        selected = grid.cursor_row
        grid.clear(columns=True)
        grid.add_columns(*(tr(s) for s in ("Recording", "Detector", "Target", "Status", "Elapsed")))
        for i, task in enumerate(self.queue.tasks):
            label = Text(self.app.clips.get(task.slug, {}).get("title") or task.slug)
            label.truncate(max(9, min(40, self.size.width - 52)), overflow="ellipsis")
            status = Text(tr(task.state), "bold" if task.state in ("Failed", "Running") else "")
            grid.add_row(label, task.model, "PC + ESP32" if task.board else "PC", status,
                         task_time(task), key=str(i))
        if grid.row_count:
            grid.move_cursor(row=min(selected, grid.row_count - 1), animate=False)
        self.render_progress()
        self.controls()
        self.details()

    def controls(self):
        tr = self.app.tr
        target = "PC + ESP32" if self.board else "PC"
        port = f"   ·   {self.app.port_label}" if self.board else ""
        self.query_one("#queue-title", Static).update(
            f"{tr('Task queue')}   /   {self.app.model}   ·   {target}{port}")
        clip = self.app.slug or "—"
        self.query_one("#queue-scope", Static).update(tr("Visible {count}   ·   Selected {clip}",
                                                        clip=clip, count=len(self.visible_slugs)))
        for name, label in self.labels():
            button = self.query_one("#queue-" + name, Button)
            if button.label.plain != label:
                button.label = label
                button.refresh(layout=True)
            button.disabled = not self.enabled(name)
            if name == "target":
                button.tooltip = self.app.restriction("both") or None

    def labels(self):
        for name, (key, title) in ACTIONS.items():
            if name == "target":
                title = "Use PC" if self.board else "Use PC + ESP32"
            if name == "start":
                if self.running:
                    title = "Pause"
                elif any(t.state == "Paused" for t in self.queue.tasks):
                    title = "Resume"
            if name == "details" and self.expanded:
                title = "Hide log"
            yield name, ("Del" if key == "delete" else key.upper()) + "  " + self.app.tr(title)

    def enabled(self, name):
        if name == "target" and self.app.restriction("both"):
            return False
        if name == "details":
            return bool(self.queue.tasks)
        if self.app.busy:
            return self.running and name == "start" and not self.app.cancel.is_set()
        if self.queue.problem:
            return False
        if name == "start":
            return any(t.state in ("Queued", "Paused") for t in self.queue.tasks)
        if name == "retry":
            return self.current is not None and self.current.state == "Failed"
        if name == "remove":
            return self.current is not None
        if name == "clear":
            return any(t.state == "Done" for t in self.queue.tasks)
        if name in ("visible", "one"):
            return bool(self.app.slug)
        if name == "choose":
            return bool(self.app.clips)
        return True

    @on(Button.Pressed)
    def clicked(self, event):
        self.action_command(event.button.id.removeprefix("queue-"))

    def action_command(self, name):
        if name == "target" and self.app.blocked("both"):
            return
        if not self.enabled(name):
            return
        tr = self.app.tr
        try:
            if name == "target":
                self.board = not self.board
            elif name in ("visible", "one"):
                self.add(self.visible_slugs if name == "visible" else [self.app.slug])
            elif name == "choose":
                self.choose()
                return
            elif name == "details":
                self.expanded = not self.expanded
                self.details()
                self.controls()
                return
            elif name == "remove":
                self.queue.tasks.remove(self.current)
                self.queue.save()
            elif name == "clear":
                self.queue.tasks = [t for t in self.queue.tasks if t.state != "Done"]
                self.queue.save()
            elif name == "start" and self.running:
                self.app.action_cancel_job()
            elif name in ("retry", "start"):
                selected = [self.current] if name == "retry" else [
                    t for t in self.queue.tasks if t.state in ("Queued", "Paused")]
                self.start(selected)
        except OSError as exc:
            self.queue.reload()
            self.app.notify(tr.error(str(exc)), severity="error", markup=False)
        self.rebuild()

    def add(self, slugs):
        count = self.queue.add(slugs, self.app.model, self.board)
        self.app.status(self.app.tr("Queued {count}   ·   Already listed {skipped}",
                                    count=count, skipped=len(slugs)-count))

    def choose(self):
        app, tr = self.app, self.app.tr

        def ready(slugs):
            if slugs:
                try:
                    self.add(slugs)
                except OSError as exc:
                    self.queue.reload()
                    app.notify(tr.error(str(exc)), severity="error", markup=False)
                self.rebuild()
            self.grid.focus()

        rows = {slug: (clip.get("title") or slug, duration(clip["duration"])) for slug, clip in app.clips.items()}
        title = f"{tr('Choose recordings')}   /   {app.model}   ·   {'PC + ESP32' if self.board else 'PC'}"
        app.push_screen(RecordingPicker(title, "Add to queue", rows), ready)

    @on(DataTable.RowHighlighted, "#tasks")
    def highlight(self):
        self.details()
        self.query_one("#queue-retry").disabled = not self.enabled("retry")

    @on(DataTable.RowSelected, "#tasks")
    def browse(self):
        task = self.current
        app = self.app
        if app.busy and not self.running:
            app.notify(app.tr("A task is already running."))
            return
        if not task or task.slug not in app.clips or task.model not in app.selectable:
            app.notify(app.tr("Recording or detector unavailable."))
            return
        if task.slug not in self.visible_slugs:
            app.filter_text = ""
        app.model, app.slug = task.model, task.slug
        app.source, app.diff_only = ("both" if task.board else "pc"), False
        app.fill_models()
        app.fill_clips()
        app.fill_scores()
        app.action_page(3)

    def details(self):
        tr = self.app.tr
        task = self.current
        self.query_one("#task-log").display = self.expanded and task is not None
        if task:
            text = f"{task.stage}   ·   {tr(task.state)}   ·   {tr('Attempts')} {task.attempts}   ·   {task.slug}"
            if task.error:
                text += "\n" + self.app.tr.error(task.error)
            lines = "\n".join(self.log_line(line) for line in reversed(task.log)) or tr("No attempts yet.")
            self.query_one("#task-lines", Static).update(lines)
        else:
            text = tr("Choose a target, then add recordings. N opens a list where you can select several.")
        if self.queue.problem:
            text = tr("Cannot read queue") + "   ·   " + tr.error(self.queue.problem)
        self.query_one("#task-info", Static).update(text)

    def log_line(self, line):
        prefix, _, message = line.partition(" · ")
        state, sep, detail = message.partition(" · ")
        return f"{prefix} · {self.app.tr(state)}{sep}{self.app.tr.error(detail)}"

    def render_progress(self):
        tr = self.app.tr
        counts = Counter(t.state for t in self.queue.tasks)
        remaining = counts["Queued"] + counts["Paused"]
        summary = tr("Done {done}   ·   Failed {failed}   ·   Waiting {pending}",
                     done=counts["Done"], failed=counts["Failed"], pending=remaining)
        p = self.progress
        if self.running and p:
            percent = p.overall
            elapsed = clock(monotonic() - self.started)
            eta = estimate(p.remaining)
            stage = f"{p.index}/{p.total}   {p.stage} {p.fraction:.0%}   {self.active.slug}"
            stats = f"{tr('Elapsed')} {elapsed}    {tr('Remaining')} {eta}"
            summary = f"{summary}\n{stats}"
        else:
            total = len(self.queue.tasks)
            percent = (counts["Done"] + counts["Failed"]) / max(1, total)
            if counts["Paused"]:
                stage = tr("Queue paused")
            elif remaining:
                stage = tr("Ready to run")
            elif counts["Failed"]:
                stage = tr("Finished with errors")
            else:
                stage = tr("Batch complete" if total else "No tasks yet")
        width = max(12, min(72, self.size.width - 14))
        filled = round(width * percent)
        meter = "━" * filled + "─" * (width - filled) + f"   {percent:.1%}"
        self.query_one("#batch-status", Static).update(stage)
        self.query_one("#batch-meter", Static).update(meter)
        self.query_one("#batch-stats", Static).update(summary)

    def start(self, selected):
        self.running = True
        self.grid.focus()
        self.started = monotonic()
        self.progress = None
        app = self.app
        self.positions = {task.key: i for i, task in enumerate(self.queue.tasks)}
        durations = {slug: clip["duration"] for slug, clip in app.clips.items()}
        runner = Runner(self.queue, app.port, app.cancel, durations,
                        lambda *args: app.call_from_thread(self.update_task, *args))

        def complete(_):
            counts = Counter(t.state for t in selected)
            message = app.tr("Done {done}   ·   Failed {failed}   ·   Waiting {pending}", done=counts["Done"],
                             failed=counts["Failed"], pending=len(selected)-counts["Done"]-counts["Failed"])
            app.status(message)
            app.log_message(app.tr("Task queue") + "   ·   " + message)
            if counts["Failed"]:
                hint = app.tr("Select a failed row and press Y to retry.")
                if app.page != 7:
                    hint = "F6   ·   " + hint
                app.notify(hint, severity="warning")

        def settled(error):
            self.running = False
            app.recent_activity()
            if error:
                self.queue.reload()
            self.rebuild()

        app.start_job(app.tr("Task queue"), lambda: runner.run(selected), complete,
                      can_stop=True, settled=settled)

    def update_task(self, task, progress):
        app = self.app
        if progress is not None:
            self.active, self.progress = task, progress
            if not progress.fraction:
                self.refresh_row(task)
            self.render_progress()
            eta = estimate(progress.remaining)
            app.status(f"{progress.overall:.1%}   {progress.index}/{progress.total}   {progress.stage}   "
                       f"{app.tr('Remaining')} {eta}   {task.slug}")
            return
        if task.state == "Failed":
            app.log_message(f"{task.slug}   ·   {task.stage}   ·   {task.error}")
        if task.state in ("Done", "Running") or (task.state == "Paused" and task.stage == "ESP32"):
            app.modified[task.slug] = time()
            if app.local.pop(task.model, None) is not None:
                app.fill_scores()
            if task.model == app.model and task.slug in self.visible_slugs:
                grid = app.query_one("#clips", DataTable)
                index = grid.get_row_index(task.slug)
                for column, field in ((2, "pc"), (3, "board")):
                    if app.clip_value(task.slug, app.clips[task.slug], field):
                        grid.update_cell_at(Coordinate(index, column), "✓")
                if app.slug == task.slug:
                    app.show_alerts()
        self.refresh_row(task)
        self.render_progress()

    def refresh_row(self, task):
        index = self.positions[task.key]
        if index < self.grid.row_count:
            state = Text(self.app.tr(task.state), "bold" if task.state in ("Running", "Failed") else "")
            self.grid.update_cell_at(Coordinate(index, 3), state, update_width=True)
            self.grid.update_cell_at(Coordinate(index, 4), task_time(task), update_width=True)
        if self.current is task:
            self.details()
