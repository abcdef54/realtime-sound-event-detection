"""Folder benchmarks, saved independently of the recording library."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

from rich.text import Text
from textual.widgets import Button, DataTable

from ..demo import FOLDER
from ..recordings import write_json
from ..recordings.benchmarks import METRICS, unpack
from ..recordings.dataset import scan
from ..recordings.dataset_runs import DatasetRun, history, run_dataset
from .benchmark import ImportedScore
from .browser import FilePicker
from .compare_panel import Pick
from .device import waveform_hint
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

        self.folder_file = self.store.project.path / "dataset-folders.json"
        try:
            saved = json.loads(self.folder_file.read_text(encoding="utf-8"))
            if not isinstance(saved, list) or not all(isinstance(x, str) and Path(x).is_absolute() for x in saved):
                raise ValueError("Invalid folder list")
        except FileNotFoundError:
            saved = [d.folder for d in self.datasets if not d.demo]
        except (OSError, ValueError) as exc:
            self.notify(str(exc), severity="warning", markup=False)
            saved = []
        self.folders = list(dict.fromkeys(Path(x) for x in saved if Path(x) != FOLDER))
        self.fill_folders()

    def fill_folders(self, selected=None):
        grid = self.query_one("#dataset-folders", DataTable)
        row = grid.cursor_row
        grid.clear(columns=True)
        grid.add_columns(self.tr("Datasets"), self.tr("Folder · Enter to run"))
        grid.add_row(self.tr("Demo dataset"), "tone.wav + quiet.wav  ·  2 s")
        for path in self.folders:
            grid.add_row(Text(path.name or str(path)), Text(str(path)))
        if selected in self.folders:
            row = self.folders.index(selected) + 1
        grid.move_cursor(row=min(row, len(self.folders)), animate=False)
        self.folder_controls()

    def folder_controls(self):
        self.query_one("#run-folder", Button).disabled = self.busy
        row = self.query_one("#dataset-folders", DataTable).cursor_row
        self.query_one("#forget-folder", Button).disabled = self.busy or not row

    def action_forget_folder(self):
        grid = self.query_one("#dataset-folders", DataTable)
        if self.busy or self.page != 4 or not grid.cursor_row:
            return
        selected = self.folders[grid.cursor_row - 1]

        def confirm(action):
            if action == "forget-path":
                self.save_folders([p for p in self.folders if p != selected])
            grid.focus()

        self.push_screen(Choice(self.tr("Remove from this list?"),
                                str(selected) + "\n" + self.tr("Files and saved scores will stay in place."),
                                [("forget-path", "Forget path")]), confirm)

    def save_folders(self, folders, selected=None):
        try:
            write_json(self.folder_file, list(map(str, folders)))
        except OSError as exc:
            self.notify(str(exc), severity="error", markup=False)
            return
        self.folders = folders
        self.fill_folders(selected)

    def action_run_folder(self):
        if self.page == 4 and not self.busy:
            row = self.query_one("#dataset-folders", DataTable).cursor_row
            self.scan_dataset(self.folders[row-1] if row else FOLDER)

    def action_demo_dataset(self):
        if not self.busy:
            self.action_page(4)
            self.query_one("#dataset-folders", DataTable).move_cursor(row=0, animate=False)
            self.scan_dataset(FOLDER)

    def action_dataset(self):
        if self.busy:
            return
        self.action_page(4)
        recent = [str(path) for path in self.folders[:6]]
        self.push_screen(DatasetPicker(recent or self.state.prefs.folders),
                         lambda paths: self.scan_dataset(paths[0], remember=True) if paths else None)

    def scan_dataset(self, folder, split=None, *, remember=False):
        def choose(items):
            if remember and items and items[0].root != FOLDER:
                path = items[0].root
                self.save_folders([path, *(p for p in self.folders if p != path)], path)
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

        title = self.tr("Choose a detector") + " · " + dataset.name
        if dataset.root == FOLDER:
            title = self.tr("Choose a detector") + " · " + self.tr("Demo dataset")
            if "rsed_demo_tone" not in self.packages:
                title += "\n" + self.tr("For the 440 Hz tone, install the FP32 demo on page 2 with F7.")
            else:
                title += "\n" + self.tr("For the 440 Hz tone, select rsed_demo_tone or its INT8 copy.")
        self.push_screen(Pick(title, [(m, m) for m in self.selectable], self.model),
                         lambda model: self.confirm_dataset(dataset, model) if model else None)

    def confirm_dataset(self, dataset, model, error=""):
        from . import services
        prompt = self.tr("Run {model} on {count} files?", model=model, count=len(dataset.files))
        info = self.tr("{count} files with event labels. Only these files contribute to accuracy.",
                       count=len(dataset.annotations)) if dataset.annotations else self.tr(
            "No event labels. This run measures alerts per hour, speed and memory.")
        actions = [("run-dataset", "Run on PC")]
        native = model in self.specs
        if native or self.checks[model].state == "INT8":
            board = self.board_info
            if native:
                expected = self.specs[model][0].name
                compatible = board.get("detector") == expected and board.get("waveform") != "1"
                if board and not compatible:
                    info += "\n" + self.tr("Board · {name}. This model needs {expected} firmware.",
                                            name=board.get("detector", "?"), expected=expected)
            else:
                from ..adapters.waveform_board import compatible as can_run
                compatible = can_run(self.packages[model], board)
                info += "\n" + waveform_hint(board, self.tr, self.packages[model])
                if board and not compatible:
                    actions.append(("open-deployment", "Open page 8"))
            if compatible:
                actions.append(("run-board-dataset", "Run on ESP32"))
            else:
                actions.append(("check-dataset-board", "Check ESP32 again" if board else "Check ESP32"))
        elif self.checks[model].state == "FP32":
            info += "\n" + self.tr("FP32 runs on PC. Page 8 creates an INT8 copy.")
        if error:
            info += "\n" + error

        def checked(result):
            self.device_result(result)
            self.confirm_dataset(dataset, model)

        def failed(exc):
            self.device_result({})
            self.confirm_dataset(dataset, model, self.tr.error(str(exc)))
            return True

        def choose(action):
            if action == "open-deployment":
                self.use_model(model)
                self.action_page(9)
            elif action == "check-dataset-board":
                port = self.port
                self.start_job(self.tr("Reading {port}", port=self.port_label), lambda: services.probe(port),
                               checked, on_error=failed)
            elif action:
                self.run_folder(dataset, model, action == "run-board-dataset")

        path = self.tr("Demo dataset") if dataset.root == FOLDER else str(dataset.root)
        self.push_screen(Choice(prompt, f"{path} {dataset.split}\n{info}", actions), choose)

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
