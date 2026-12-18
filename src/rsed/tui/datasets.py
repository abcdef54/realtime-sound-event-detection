"""Folder benchmarks, saved independently of the recording library."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from textual.widgets import Button, DataTable

from ..recordings.benchmarks import METRICS, unpack
from ..recordings.dataset import scan
from ..recordings.dataset_runs import DatasetRun, history, run_dataset
from .benchmark import ImportedScore
from .browser import FilePicker
from .compare_panel import Pick
from .library import Choice
from .services import PROFILES
from .workspace import duration


class DatasetPicker(FilePicker):
    extensions = set()
    heading = "Choose a dataset folder"
    hint = "Enter opens a folder. Ctrl+Enter selects it. Include all subfolders."
    folder_label = "Use this folder"

    def update_count(self):
        self.query_one("#add-files", Button).display = False

    def submit_paths(self, paths):
        if not paths:
            self.action_folder()
        elif len(paths) == 1 and paths[0].is_dir():
            self.dismiss(paths)
        else:
            self.notify(self.app.tr("Choose a dataset folder."), severity="warning")


@dataclass(frozen=True)
class DatasetScore(ImportedScore):
    run: DatasetRun

    @property
    def rate(self):
        return self.run.rate(self.profile)


def dataset_rows(runs, metric):
    for item in runs:
        data = item.benchmark
        for row in unpack(data).get(metric, {}).values():
            yield DatasetScore(**dict(vars(row), source="Dataset"), key=item.key, rule=data["rule"], run=item)


class DatasetActions:
    def load_datasets(self):
        self.datasets = list(history(self.store))
        self.query_one("#dataset-history", Button).display = bool(self.datasets)

    def action_demo_dataset(self):
        from ..demo import FOLDER
        if not self.busy:
            self.action_page(4)
            self.scan_dataset(FOLDER)

    def action_dataset(self):
        if self.busy:
            return
        self.action_page(4)
        recent = list(dict.fromkeys(d.folder for d in self.datasets))[:6]
        self.push_screen(DatasetPicker(recent or self.state.prefs.folders),
                         lambda paths: self.scan_dataset(paths[0]) if paths else None)

    def scan_dataset(self, folder, split=None):
        def choose(items):
            if split is not None:
                items = [item for item in items if item.split == split]
            if not items:
                self.notify(self.tr("Dataset split missing."), severity="warning")
            elif len(items) == 1:
                self.choose_detector(items[0])
            else:
                options = [(item, f"{item.name} · {len(item.files):,}") for item in items]
                self.push_screen(Pick(self.tr("Choose a split"), options), self.choose_detector)

        self.start_job(self.tr("Scanning audio files"), lambda: scan(folder, self.cancel), choose, can_stop=True)

    def choose_detector(self, dataset):
        if not dataset:
            return

        def confirm(model):
            if not model:
                return
            prompt = self.tr("Run {model} on {count} files?", model=model, count=len(dataset.files))
            info = self.tr("{count} files with event labels. Only these files contribute to accuracy.",
                           count=len(dataset.annotations)) if dataset.annotations else self.tr(
                "No event labels. This run measures alerts per hour, speed and memory.")
            actions = [("run-dataset", "Run on PC")]
            if model in self.checks and self.checks[model].state == "INT8":
                info += "\n" + self.tr("ESP32 runs the graph. PC prepares audio and checks INT8 scores.")
            if model in self.specs or model in self.checks and self.checks[model].state == "INT8":
                actions.append(("run-board-dataset", "Run on ESP32"))
            self.push_screen(Choice(prompt, f"{dataset.root}  {dataset.split}\n{info}",
                                    actions),
                             lambda ok: self.run_folder(dataset, model, ok == "run-board-dataset") if ok else None)

        title = self.tr("Choose a detector") + " · " + dataset.name
        self.push_screen(Pick(title, [(m, m) for m in self.selectable], self.model), confirm)

    def run_folder(self, dataset, model, on_board=False):
        port = self.port

        def compute():
            options = dict(progress=self.progress, cancel=self.cancel)
            if on_board:
                from .connection import connected
                with connected(port) as (_, board):
                    return run_dataset(self.store, dataset, model, board=board, **options)
            return run_dataset(self.store, dataset, model, **options)

        def complete(item):
            self.load_datasets()
            self.comparisons.clear_project()
            self.model = model
            if not self.package and self.profile not in item.alerts:
                self.profile = next(iter(item.alerts))
            self.fill_models()
            self.fill_clips()
            self.fill_scores()
            self.action_page(4)
            row = next((i for i, r in enumerate(self.rows) if getattr(r, "key", None) == item.key), 0)
            self.query_one("#scores", DataTable).move_cursor(row=row, animate=False)
            self.status(self.tr("Saved. H opens dataset history. Compare runs on page 7."))

        device = "ESP32" if on_board else "PC"
        self.start_job(f"{device} · {model} · {dataset.name} · {len(dataset.files):,}",
                       compute,
                       complete, can_stop=True)

    def action_dataset_history(self):
        if self.busy:
            return
        self.action_page(4)
        if not self.datasets:
            self.action_dataset()
            return

        self.push_screen(Pick(self.tr("Dataset history"), [(d, d.title) for d in self.datasets]), self.show_dataset)

    def show_dataset(self, item):
        if item is None:
            return
        rows = unpack(item.benchmark)[METRICS[0]]
        lines = [item.folder, self.tr("Labeled files") + f"  {item.labeled}/{next(iter(rows.values())).recordings}",
                 self.tr("Class-aware") + " @any"]
        for site, row in rows.items():
            lines.append(f"{self.tr(PROFILES.get(site, site))}   {self.dataset_info(row, item)}")
            if item.labeled:
                lines.append(f"Recall {self.tr.percent(row.recall)}   Precision {self.tr.percent(row.precision)}"
                             f"   F1 {self.tr.percent(row.f1)}")

        def perform(action):
            if action == "rerun":
                self.scan_dataset(Path(item.folder), item.split)
            elif action == "compare-dataset":
                self.comparisons.open_dataset(item)
        actions = [("rerun", "Run another detector")]
        if any(d.key != item.key and d.benchmark["cohort"] == item.benchmark["cohort"] for d in self.datasets):
            actions.append(("compare-dataset", "Compare"))
        self.push_screen(Choice(item.title, "\n".join(lines), actions), perform)

    def dataset_info(self, row, item):
        perf = item.benchmark["performance"]
        parts = [duration(item.seconds), self.tr("{n} alerts", n=item.alerts[row.profile]),
                 f"{item.rate(row.profile):.2f} " + self.tr("alerts/h"),
                 f"{perf['elapsed_ms']:.1f} " + self.tr("ms/file")]
        if "process_peak_bytes" in perf:
            parts.append(f"RSS {perf['process_peak_bytes']/2**20:.1f} MiB")
        from .device import verdict
        return verdict(item.benchmark["device"], perf, self.tr) + "\n" + " · ".join(parts)
