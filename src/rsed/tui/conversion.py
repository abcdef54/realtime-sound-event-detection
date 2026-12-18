"""Select an installed waveform package and calibrate a separate INT8 copy."""
from rich.text import Text
from textual import on
from textual.widgets import Button, DataTable, Static

from .browser import MediaPicker
from .controls import Details
from .library import Choice


class ConversionActions:
    def action_conversion(self):
        self.action_page(9)

    def fill_conversion(self):
        grid = self.query_one("#convert-models", DataTable)
        grid.clear(columns=True)
        grid.add_columns(self.tr("Detector"), "ESP32", self.tr("Result"))
        for key, check in sorted(self.checks.items(), key=lambda pair: pair[1].state == "INT8"):
            grid.add_row(Text(key), self.tr(check.state), Text(self.tr(check.reason)), key=key)
        if self.model in self.checks:
            grid.move_cursor(row=grid.get_row_index(self.model), animate=False)
        self.query_one("#convert-title", Static).update(self.tr("Custom detectors · format check before hardware testing"))
        self.conversion_hint()

    @on(DataTable.RowHighlighted, "#convert-models")
    def conversion_hint(self):
        grid = self.query_one("#convert-models", DataTable)
        key = grid.ordered_rows[grid.cursor_row].key.value if grid.row_count else None
        check = self.checks.get(key)
        self.query_one("#convert-int8", Button).disabled = self.busy or not check or check.state != "FP32"
        hint = "F7 installs a ZIP. Try the FP32 demo."
        if check:
            hint = ("Enter converts a trusted model. Keep the original and compare scores on page 4."
                    if check.state == "FP32" else "Use page 4 with Waveform v1 firmware. Strix cannot load this model."
                    if check.state == "INT8" else check.reason)
        self.query_one("#convert-hint", Static).update(Text(self.tr(hint)))

    @on(DataTable.RowSelected, "#convert-models")
    def action_convert_int8(self):
        if self.page != 9 or self.busy:
            return
        grid = self.query_one("#convert-models", DataTable)
        if not grid.row_count:
            return
        key = grid.ordered_rows[grid.cursor_row].key.value
        if self.checks[key].state != "FP32":
            self.conversion_hint()
            return
        from ..adapters.quantize import convert
        doc = self.packages[key]

        def ready(result):
            from ..demo import managed_demo, mark_demo
            output, stats = result
            if managed_demo(doc):
                mark_demo(output)
            if self.page != 9:
                self.action_page(9)
            self.action_reload()
            grid.move_cursor(row=grid.get_row_index(output["id"]), animate=False)
            self.push_screen(Details(output["id"], Text(self.tr(
                "Calibrated {n} windows. Maximum absolute score change {delta:.6g}. Verify on ESP32 before use.",
                n=stats["windows"], delta=stats["max_error"]))))

        def start(paths):
            if paths is None:
                return
            if len(paths) > 1 or paths and not paths[0].is_file():
                self.notify(self.tr("Choose one audio file."), severity="warning")
                return
            self.start_job(self.tr("Converting to INT8"),
                           lambda watch: convert(doc, paths[0] if paths else None, watch=watch),
                           ready, activity="#convert-progress")

        def chosen(action):
            if action == "demo-calibration":
                start([])
            elif action == "file-calibration":
                self.push_screen(MediaPicker(self.state.prefs.folders), start)

        self.push_screen(Choice(key, self.tr("Use trusted models only. Choose representative audio or try the synthetic tone."),
                                [("demo-calibration", "Demo tone"), ("file-calibration", "Choose WAV")]), chosen)
