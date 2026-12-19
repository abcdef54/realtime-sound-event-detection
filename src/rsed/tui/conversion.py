"""Select an installed waveform package and calibrate a separate INT8 copy."""
from time import monotonic

from rich.text import Text
from textual.widgets import Button, DataTable, Static

from ..packages import int8_id
from .browser import MediaPicker
from .controls import Details
from .device import waveform_hint
from .library import Choice


class ConversionActions:
    def listed_as(self, key):
        """The row that shows this package. An INT8 copy stands in for its FP32 original unless that one is selected."""
        copy = self.checks.get(int8_id(key))
        return int8_id(key) if key != self.model and self.checks[key].state == "FP32" and copy and copy.state == "INT8" else key

    def original(self, key):
        """The installed FP32 package behind this INT8 copy."""
        if self.checks[key].state == "INT8":
            return next((k for k, check in self.checks.items() if check.state == "FP32" and int8_id(k) == key), None)

    def model_state(self, key, *, detail=False):
        from ..adapters.waveform_board import installed, compatible
        doc = self.packages[key]
        if installed(doc, self.board_info):
            return self.tr("On ESP32" if compatible(doc, self.board_info) else "On ESP32 · update required")
        check = self.checks[key]
        if check.state == "INT8" and detail:
            return self.tr("Ready to flash")
        return self.tr(check.reason if detail else check.state)

    def action_conversion(self):
        self.action_page(9)

    def fill_conversion(self):
        grid = self.query_one("#convert-models", DataTable)
        grid.clear(columns=True)
        grid.add_columns(self.tr("Detector"), "ESP32", self.tr("Result"))
        for key, check in sorted(self.checks.items(), key=lambda pair: pair[1].state == "INT8"):
            if self.listed_as(key) == key:
                grid.add_row(Text(key), self.tr(check.state), Text(self.model_state(key, detail=True)), key=key)
        if self.model in self.checks:
            grid.move_cursor(row=grid.get_row_index(self.model), animate=False)
        grid.display = bool(self.checks)
        empty = self.query_one("#convert-empty", Static)
        empty.display = not grid.display
        empty.update(self.tr("No custom models yet. On page 2 press F7 and install the FP32 demo. Then return to page 8."))
        self.query_one("#convert-title", Static).update(self.tr("Custom detectors · format check before hardware testing"))
        self.conversion_hint()

    def conversion_hint(self):
        grid = self.query_one("#convert-models", DataTable)
        key = grid.ordered_rows[grid.cursor_row].key.value if grid.row_count else None
        check = self.checks.get(key)
        converted = int8_id(key or "") in self.packages
        self.query_one("#convert-int8", Button).disabled = self.busy or not check or check.state != "FP32" or converted
        remove = self.query_one("#remove-converted", Button)
        remove.display, remove.disabled = bool(check), self.busy
        test = self.query_one("#benchmark-int8", Button)
        test.display = bool(check and check.state == "INT8")
        test.disabled = self.busy or key not in self.selectable
        deploy = self.query_one("#deploy-model", Button)
        deploy.display = test.display
        deploy.disabled = self.busy
        from ..adapters.waveform_board import installed, compatible
        label = "Flash model"
        if test.display and installed(self.packages[key], self.board_info):
            label = "On ESP32 · options" if compatible(self.packages[key], self.board_info) else "Update ESP32"
        deploy.label = self.tr(label)
        self.query_one("#convert-int8", Button).display = bool(check and not test.display)
        self.query_one("#convert-hint", Static).display = bool(check)
        if check:
            hint = self.tr(check.reason)
            if check.state == "FP32":
                hint = self.tr("Enter converts a trusted model. Keep the original and compare scores on page 4." if not converted else
                               "This model already has an INT8 copy. Remove the copy to convert again with other audio.")
            elif check.state == "INT8":
                hint = waveform_hint(self.board_info, self.tr, self.packages[key])
                hint += "\n" + self.tr("Enter opens page 4 to run a dataset.")
                if source := self.original(key):
                    hint += "\n" + self.tr("The FP32 original {name} is kept. Choose it on page 4 to compare scores.", name=source)
            self.query_one("#convert-hint", Static).update(Text(hint))

    def action_benchmark_int8(self):
        grid = self.query_one("#convert-models", DataTable)
        if self.page != 9 or self.busy or not grid.row_count:
            return
        key = grid.ordered_rows[grid.cursor_row].key.value
        if self.checks[key].state == "INT8" and key in self.selectable:
            self.use_model(key)
            self.action_page(4)
            self.query_one("#dataset-folders").focus()
            self.status(self.tr("{model} · Select a dataset and press Enter.", model=key))

    def action_convert_int8(self):
        if self.page != 9 or self.busy:
            return
        grid = self.query_one("#convert-models", DataTable)
        if not grid.row_count:
            return
        key = grid.ordered_rows[grid.cursor_row].key.value
        if self.checks[key].state == "INT8":
            self.action_benchmark_int8()
            return
        if self.checks[key].state != "FP32" or int8_id(key) in self.packages:
            self.conversion_hint()
            return
        from ..adapters.quantize import convert
        doc = self.packages[key]

        def ready(started, result):
            from ..demo import managed_demo, mark_demo
            output, stats = result
            if managed_demo(doc):
                mark_demo(output)
            if self.page != 9:
                self.action_page(9)
            self.action_reload()
            if self.model == doc["id"]:
                self.use_model(output["id"])  # One row is enough. The original stays available on page 4.
                self.fill_conversion()
            grid.move_cursor(row=grid.get_row_index(output["id"]), animate=False)
            self.conversion_hint()
            grid.focus()
            message = "5/5 · " + self.tr("Elapsed · {seconds:.1f} s", seconds=monotonic()-started) + "\n"
            message += self.tr("INT8 copy created on PC. Calibrated {n} windows. Maximum score change {delta:.6g}.",
                              n=stats["windows"], delta=stats["max_error"])
            message += "\n\n" + self.tr("Close this window and press Enter on the INT8 row to open page 4.")
            message += "\n" + self.tr("For independent inference, choose Flash model. Use page 5 to restore the previous firmware.")
            self.push_screen(Details(output["id"], Text(message)))

        def start(paths):
            if paths is None:
                return
            if len(paths) > 1 or paths and not paths[0].is_file():
                self.notify(self.tr("Choose one audio file."), severity="warning")
                return
            started = monotonic()
            self.start_job(self.tr("Converting to INT8"),
                           lambda watch: convert(doc, paths[0] if paths else None, watch=watch),
                           lambda result: ready(started, result), activity="#convert-progress")

        def chosen(action):
            if action == "demo-calibration":
                start([])
            elif action == "file-calibration":
                self.push_screen(MediaPicker(self.state.prefs.folders), start)

        self.push_screen(Choice(key, self.tr("Use trusted models only. Choose representative audio or try the synthetic tone."),
                                [("demo-calibration", "Demo tone"), ("file-calibration", "Choose WAV")]), chosen)
