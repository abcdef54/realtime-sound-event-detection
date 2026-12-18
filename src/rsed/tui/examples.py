"""Present bundled examples without adding data until the user runs a detector."""
from __future__ import annotations

from time import time

from textual.widgets import Button, DataTable, Static

from ..samples import SAMPLES, catalog, prepare_sample
from . import benchmark, services as svc
from .compare_panel import Pick
from .player import Playback, Player
from .views import sound
from .workspace import duration


class SampleActions:
    def translate_catalog(self):
        table = self.query_one("#sample-list", DataTable)
        selected = table.cursor_row
        table.clear(columns=True)
        table.add_columns(*(self.tr(k) for k in ("Sound", "File", "Length", "Labeled event")))
        for name, file, seconds, start, end in catalog():
            table.add_row(self.tr(sound(name)), file, duration(seconds), f"{start:.2f}–{end:.2f} s", key=name)
        table.move_cursor(row=selected, animate=False)
        self.query_one("#sample-hint", Static).update(self.tr(
            "These samples include labels. Run a sample to add it to this workspace."))
        self.query_one("#try-sample", Button).label = "Enter  " + self.tr("Run on PC")

    def selected_sample(self):
        table = self.query_one("#sample-list", DataTable)
        return table.ordered_rows[table.cursor_row].key.value

    def remaining_samples(self):
        added = {meta.get("sample") for meta in self.clips.values()}
        if not added.intersection(SAMPLES):
            return []
        return [(name, seconds) for name, _, seconds, *_ in catalog() if name not in added]

    def preview_sample(self):
        name = self.pending_sample or self.selected_sample()
        target = "#clips" if self.pending_sample else "#sample-list"
        try:
            audio = Playback(SAMPLES[name], self.state.prefs.volume)
        except (OSError, ValueError, RuntimeError) as exc:
            self.notify(self.tr.error(str(exc)), severity="error", markup=False)
            return
        self.push_screen(Player(audio, self.tr(sound(name)), [], None),
                         lambda _: self.query_one(target, DataTable).focus())

    def action_examples(self):
        if not self.busy:
            choices = [(k, self.tr(sound(k))) for k in SAMPLES]
            self.push_screen(Pick(self.tr("Examples"), choices), self.run_sample)

    def action_sample(self):
        self.run_sample("glass_break")

    def run_sample(self, name):
        if not name or self.busy:
            return

        def ready(slug):
            self.imported(slug)
            self.action_detect()

        self.start_job(self.tr("Preparing sample"), lambda: prepare_sample(self.store, name), ready)

    @property
    def compatible_samples(self):
        if not self.package:
            return tuple(SAMPLES)
        return tuple(name for name in SAMPLES if name in self.package["labels"])

    @property
    def can_benchmark_samples(self):
        return bool(self.compatible_samples) and all(meta.get("sample") in SAMPLES for meta in self.clips.values())

    def sample_controls(self):
        empty = not self.clips
        tab = self.query_one("#page-3")
        tab.set_class(empty, "catalog")
        tab.set_class(not empty, "library")
        self.query_one("#score-samples", Button).display = not empty and self.can_benchmark_samples
        self.query_one("#export-benchmark", Button).display = not empty or bool(self.datasets)
        evaluate = self.query_one("#evaluate", Button)
        evaluate.label = "E  " + self.command_label("evaluate")
        evaluate.display = not empty or self.can_benchmark_samples
        intro = self.query_one("#benchmark-intro", Static)
        intro.display = empty
        if not empty:
            return
        self.query_one("#recording-title", Static).update(self.tr("Included samples") + "   ·   " + self.model)
        names = "   ·   ".join(self.tr(sound(name)) for name in self.compatible_samples)
        if names:
            intro.update(self.tr("Labeled samples for {model}", model=self.model) + "\n" + names)
        else:
            intro.update(self.tr("No sample matches this detector. Add a recording on page 3 or choose another detector on page 2."))

    def action_score_samples(self):
        if self.busy:
            return
        if not self.can_benchmark_samples:
            self.notify(self.tr("Use a new workspace for the sample benchmark.") if self.clips else
                        self.tr("No sample matches this detector. Add a recording on page 3 or choose another detector on page 2."))
            return
        names, store, model, package = self.compatible_samples, self.store, self.model, self.package
        prepared = []

        def run():
            for index, name in enumerate(names):
                self.progress(index, len(names))
                slug = prepare_sample(store, name)
                prepared.append(slug)

                def progress(done, total, clip=index):
                    self.progress(clip * total + done, len(names) * total)

                svc.detect(store, slug, model, progress)
            return benchmark.package_scores(store, package) if package else benchmark.local_results(store, model)

        def refresh(error):
            # Keep completed clips visible even after a cancellation or a failed run.
            for slug in prepared:
                self.clips[slug] = store.meta(slug)
                self.modified[slug] = time()
            self.filter_text = ""
            self.local.pop(model, None)
            self.comparisons.clear_project()
            self.fill_clips()
            if error:
                self.fill_scores()

        def complete(result):
            self.local[model] = result
            self.fill_scores()
            self.action_page(4)
            self.status(self.tr("Sample benchmark complete. Open page 3 to inspect the alerts."))

        self.start_job(self.tr("Running samples on PC"), run, complete, can_stop=True, settled=refresh)
