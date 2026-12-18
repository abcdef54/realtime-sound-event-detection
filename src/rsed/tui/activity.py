"""Live feedback for a foreground task whose child reports steps in its scratch directory."""
from time import monotonic

from textual.widgets import Static


class Activity:
    def __init__(self, app, widget, label):
        self.app = app
        self.line = app.query_one(widget, Static)
        self.status = app.query_one("#status", Static)
        self.label = label
        self.started = monotonic()
        self.path = None
        self.step = ""
        self.line.display = True
        self.tick()
        self.timer = app.set_interval(0.1, self.tick)

    def watch(self, path):
        """Called by the worker. Only the UI timer touches widgets."""
        self.path = path

    def tick(self):
        elapsed = monotonic() - self.started
        frames = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
        frame = frames[int(elapsed * 10) % len(frames)]
        minutes, seconds = divmod(int(elapsed * 10), 600)
        if self.path:
            try:
                step = self.path.read_text(encoding="utf-8").strip()
                if step:
                    self.step = step
            except OSError:
                pass  # Child hasn't started or has already removed the scratch directory.
        number, _, name = self.step.partition(" ")
        detail = (self.app.tr("Step {number}", number=number) + " · " + self.app.tr(name)
                  if name else self.app.tr("Starting…"))
        message = f"{frame}  {minutes:02}:{seconds/10:04.1f}  {self.label} · {detail}"
        self.line.update(message)
        self.status.update(message)

    def stop(self):
        self.timer.stop()
        self.line.display = False
        self.line.update("")
