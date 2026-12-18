"""Serial inference queue. Only a successfully saved stage is a resume point."""
from __future__ import annotations

import json
from contextlib import ExitStack
from dataclasses import asdict, dataclass, field
from datetime import datetime
from threading import Event
from time import monotonic
from uuid import uuid4

from ..detector import bundle_names
from ..recordings import SLUG, RecordingStore, write_json
from . import services as svc


@dataclass
class Task:
    slug: str
    model: str
    board: bool
    state: str = "Queued"
    stage: str = "PC"
    elapsed: float = 0
    attempts: int = 0
    error: str = ""
    log: list[str] = field(default_factory=list)

    @property
    def key(self):
        return self.slug, self.model, self.board

    def record(self, message):
        self.log = [*self.log[-19:], f"{datetime.now():%Y-%m-%d %H:%M:%S}   {message}"]

    @classmethod
    def read(cls, data):
        task = cls(**data)
        if (not SLUG.fullmatch(task.slug) or not SLUG.fullmatch(task.model.replace(".", "_"))
                or type(task.board) is not bool or task.stage not in ("PC", "ESP32")
                or task.state not in ("Queued", "Running", "Paused", "Done", "Failed")
                or (not task.board and task.stage == "ESP32")
                or not isinstance(task.elapsed, (int, float)) or not 0 <= task.elapsed < 1e10
                or not isinstance(task.attempts, int) or not isinstance(task.error, str)
                or not isinstance(task.log, list) or not all(isinstance(line, str) for line in task.log)):
            raise ValueError("Invalid queue entry")
        if task.state == "Running":
            task.state = "Paused"
            task.record(f"{task.stage} · Interrupted")
        return task


class Queue:
    def __init__(self, store: RecordingStore):
        self.store = store
        self.path = store.root / ".queue.json"
        self.tasks: list[Task] = []
        self.revision = None
        self.problem = ""
        self.reload()

    def reload(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data["version"] != 1 or not isinstance(data["revision"], str):
                raise ValueError("Unknown queue version")
            if not isinstance(data["tasks"], list):
                raise ValueError("Invalid queue entry")
            tasks = [Task.read(item) for item in data["tasks"]]
            if len({task.key for task in tasks}) != len(tasks):
                raise ValueError("Invalid queue entry")
            self.tasks = tasks
            self.revision = data["revision"]
        except FileNotFoundError:
            self.tasks, self.revision = [], None
        except (AttributeError, ValueError, TypeError, KeyError, OSError) as exc:
            self.tasks, self.revision = [], None
            self.problem = str(exc)
            return
        self.problem = ""

    def save(self):
        if self.problem:
            raise OSError(self.problem)
        # Detect stale sessions before replacing a queue another terminal has changed.
        if self.path.exists() or self.revision is not None:
            current = svc.read_json(self.path).get("revision")
            if not current or current != self.revision:
                raise OSError("Queue changed on disk. Press F5 to reload.")
        revision = uuid4().hex
        write_json(self.path, {"version": 1, "revision": revision, "tasks": [asdict(t) for t in self.tasks]})
        self.revision = revision

    def add(self, slugs, model, board):
        existing = {task.key for task in self.tasks}
        before = len(self.tasks)
        for slug in slugs:
            task = Task(slug, model, board)
            if task.key not in existing:
                existing.add(task.key)
                self.tasks.append(task)
        if len(self.tasks) != before:
            self.save()
        return len(self.tasks) - before


@dataclass(frozen=True)
class Progress:
    index: int
    total: int
    stage: str
    fraction: float
    overall: float
    remaining: float | None


class Runner:
    """One worker owns the queue until it stops. Progress callbacks never run inference."""
    def __init__(self, queue: Queue, port: str, cancel: Event, durations: dict[str, float], publish):
        self.queue, self.port, self.cancel = queue, port, cancel
        self.durations, self.publish = durations, publish

    def run(self, tasks: list[Task]):
        from ..adapters.external import load_external, restriction
        builtins = set(bundle_names())
        with ExitStack() as stack:
            external = {}
            for task in tasks:
                if task.model not in builtins:
                    if task.board:
                        from ..adapters.embedded import inspect_model
                        from ..packages import discover
                        doc = discover()[0].get(task.model)
                        if not doc or inspect_model(doc).state != "INT8":
                            raise ValueError(restriction("both"))
                    if task.model not in external:
                        adapter = load_external(task.model)
                        stack.callback(adapter.close)
                        external[task.model] = adapter
            self._execute(tasks, external)

    def _execute(self, tasks, external):
        from ..reallife.run import run_external
        store = self.queue.store
        rates = {"PC": [0., 0.], "ESP32": [0., 0.]}
        weights = [max(self.durations.get(t.slug, 1), 1) for t in tasks]
        total = sum(weights)
        completed = 0.
        for index, task in enumerate(tasks):
            if self.cancel.is_set():
                break
            if task.stage == "ESP32" and not self._has_pc(task, external):
                task.stage = "PC"
            task.state, task.error = "Running", ""
            task.attempts += 1
            stages = ["PC", "ESP32"] if task.board and task.stage == "PC" else [task.stage]
            for part, stage in enumerate(stages):
                task.stage = stage
                task.record(stage + " · Running" + (f" · {self.port}" if stage == "ESP32" else ""))
                self.queue.save()
                begin = monotonic()
                last = 0.

                def progress(done, count):
                    nonlocal last
                    if self.cancel.is_set():
                        raise InterruptedError
                    now = monotonic()
                    if done and done < count and now - last < 0.12:
                        return
                    last = now
                    fraction = min(1., done / max(1, count))
                    work = completed + weights[index] * (part + fraction) / len(stages)
                    eta = self._estimate(tasks, weights, rates, index, stage, fraction, now - begin)
                    self.publish(task, Progress(index + 1, len(tasks), stage, fraction, work / total, eta))

                try:
                    progress(0, 1)
                    if stage == "PC" and task.model in external:
                        run_external(store, task.slug, external[task.model], progress=progress, cancel=self.cancel)
                    elif stage == "PC":
                        svc.detect(store, task.slug, task.model, progress)
                    else:
                        svc.replay(store, task.slug, task.model, self.port, progress)
                except InterruptedError:
                    task.state = "Paused"
                    task.record(stage + " · Paused")
                except Exception as exc:
                    task.state = "Failed"
                    task.error = str(exc) or type(exc).__name__
                    task.record(f"{stage} · Failed · {task.error}")
                else:
                    rates[stage][0] += monotonic() - begin
                    rates[stage][1] += weights[index]
                    task.record(stage + " · Done")
                    if part + 1 == len(stages):
                        task.state = "Done"
                    else:
                        task.stage = stages[part + 1]
                        if self.cancel.is_set():
                            task.state = "Paused"
                task.elapsed += monotonic() - begin
                self.queue.save()
                self.publish(task, None)
                if task.state != "Running":
                    break
            completed += weights[index]

    def _has_pc(self, task, external):
        store = self.queue.store
        if task.model in external:
            from ..adapters.external import output_path
            return output_path(store, task.slug, external[task.model].doc).is_file()
        return (store.model_file(task.slug, task.model).is_file()
                and store.features_file(task.slug, task.model).is_file())

    @staticmethod
    def _estimate(tasks, weights, rates, index, stage, fraction, elapsed):
        # A cached CPU pass and a USB replay can differ by orders of magnitude.
        remaining = {"PC": 0., "ESP32": 0.}
        remaining[stage] = weights[index] * (1 - fraction)
        if stage == "PC" and tasks[index].board:
            remaining["ESP32"] += weights[index]
        for i in range(index + 1, len(tasks)):
            if tasks[i].stage == "PC":
                remaining["PC"] += weights[i]
            if tasks[i].board:
                remaining["ESP32"] += weights[i]
        estimate = 0.
        for name, seconds in remaining.items():
            spent, audio = rates[name]
            if stage == name and fraction:
                spent += elapsed
                audio += fraction * weights[index]
            if seconds and not audio:
                return None
            if audio:
                estimate += seconds * spent / audio
        return estimate
