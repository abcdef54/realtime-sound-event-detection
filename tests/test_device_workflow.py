"""The packaged first-run demo must work without a USB device or user data."""
import asyncio

import pytest

from rsed.recordings import RecordingStore
from rsed.recordings.benchmarks import aggregate
from rsed.recordings.dataset import scan
from rsed.recordings.dataset_runs import history, run_dataset
from rsed.demo import PACKAGE, FOLDER, reset_demo
from rsed.packages import discover, install_package
from rsed.adapters.embedded import inspect_model
from rsed.tui.device import verdict
from rsed.tui.i18n import Translator


def test_measured_limits():
    tr = Translator("en")
    p = aggregate([dict(max_step_ms=n, hop_ms=100, output_errors=2) for n in [10, 105, 20]])
    assert "Over hop" in verdict("ESP32", p, tr)
    assert "not measured" in verdict("PC", p, tr)
    assert "no deadline" in verdict("ESP32", {}, tr)
    assert p["output_errors"] == 6


def test_preserve_other_results_and_packages(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))
    doc = install_package(PACKAGE)
    assert inspect_model(doc).state == "FP32"
    assert inspect_model(dict(doc, runtime="onnx")).state == "Blocked"
    store = RecordingStore.named("private")
    other = tmp_path / "demo"
    other.mkdir()
    (other / "quiet.wav").write_bytes((FOLDER / "quiet.wav").read_bytes())
    normal = run_dataset(store, scan(other)[0], doc["id"])
    run_dataset(store, scan(FOLDER)[0], doc["id"])
    assert reset_demo(store, packages=True) == 1
    assert list(history(store)) == [normal]
    assert doc["id"] in discover()[0]


def test_demo_controls(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.tui.app import RsedApp
    from rsed.tui.controls import Details
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))

    async def exercise():
        app = RsedApp(store="first", lang="vi", port="manual")
        async with app.run_test(size=(80, 24)) as pilot:
            async def settle():
                await pilot.pause()  # Let the dialog dismissal start its worker first.
                await app.workers.wait_for_complete()
                await pilot.pause()

            await pilot.press("8")
            assert not list(app.query("#install-custom"))
            assert app.query_one("#convert-empty").display
            await pilot.press("2", "f7")
            assert await pilot.click("#install-demo")
            await settle()
            assert app.highlighted_model() == "rsed_demo_tone"
            await pilot.press("enter", "8")
            assert app.page == 9
            assert await pilot.click("#convert-int8")
            await pilot.pause()
            assert await pilot.click("#demo-calibration", offset=(2, 0))
            await settle()
            assert isinstance(app.screen, Details), (app.busy, app.query_one("#status").content)
            assert "5/5 · Thời gian chạy" in app.screen.body.plain
            assert app.checks["rsed_demo_tone_int8"].state == "INT8"
            await pilot.press("escape")
            assert app.query_one("#convert-int8").disabled
            assert app.query_one("#benchmark-int8").display
            assert app.query_one("#convert-models").row_count == 1
            await pilot.press("enter")
            assert app.page == 4 and app.query_one("#dataset-folders").has_focus
            assert app.model == "rsed_demo_tone_int8"
            for _ in range(2):
                await pilot.press("4")
                assert await pilot.click("#demo-dataset")
                await settle()
                await pilot.press("enter")
                assert app.screen.query_one("#check-dataset-board")
                assert await pilot.click("#run-dataset")
                await settle()
                assert app.rows[0].f1 == 1
                assert app.query_one("#export-benchmark").display
            await pilot.press("h", "enter")
            assert await pilot.click("#compare-dataset")
            await settle()
            await pilot.press("r")
            await settle()
            assert app.comparisons.report["devices"] == ["PC", "PC"]
            await pilot.press("1")
            assert await pilot.click("#reset-demo")
            await pilot.pause()
            assert await pilot.click("#reset-packages", offset=(2, 0))
            await settle()
            assert not app.packages and not app.datasets
            assert not list(app.store.comparisons.glob("*/snapshot.json"))

    asyncio.run(exercise())


def test_doctor_does_not_alarm_about_rounding():
    pytest.importorskip("textual")
    from rsed.tui.doctor import board_row
    from rsed.tui.i18n import Translator
    for lang, same in (("en", "same time as on the PC"), ("vi", "cùng lúc với máy tính")):
        tr = Translator(lang)
        mark, name, text, values = board_row("Strix 4.0", 0)
        assert mark == "✓" and same in tr(text, **values) and "Strix 4.0" in tr(text, **values)
        for starts, expected in ((None, "✓"), (2, "!")):
            mark, name, text, values = board_row("Strix 4.0", starts)
            assert mark == expected and (tr(text) != text) == (lang == "vi")


def test_transient_doctor(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.tui.app import RsedApp
    from rsed.tui.controls import Details
    from rsed.tui import doctor
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))

    async def exercise():
        app = RsedApp(store="fresh", port="auto", state_dir=tmp_path / "cfg")
        async with app.run_test(size=(96, 28)) as pilot:
            original = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
            from threading import Event
            release = Event()
            step = tmp_path / "step"

            def check(port, *, watch):
                step.write_text("4/15 Run built-in models on PC")
                watch(step)
                release.wait(5)
                step.unlink()
                return [["✓", "sample", "", {}], ["○", "board", "No board", {}]]

            monkeypatch.setattr(doctor, "diagnose", check)
            assert await pilot.click("#doctor")
            line = app.query_one("#doctor-progress")
            try:
                await pilot.pause(0.2)
                before = str(line.content)
                assert line.display and "4/15" in before and "PC" in before
                assert app.query_one("#doctor").disabled
                await pilot.pause(1.2)
                assert str(line.content) != before and "00:00" not in str(line.content)
            finally:
                release.set()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert isinstance(app.screen, Details)
            assert "sample" in app.screen.body.plain and "could not be checked" in app.screen.body.plain
            assert not line.display
            assert original == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
            assert not app.state.messages

    asyncio.run(exercise())


def test_export_device_aggregate_without_folder(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    from rsed.recordings.benchmarks import export_document, read_scores
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))
    doc = install_package(PACKAGE)
    store = RecordingStore.named("export")
    run = run_dataset(store, scan(FOLDER)[0], doc["id"])
    path = export_document(store, run.benchmark)
    assert read_scores(path) == run.benchmark
    assert str(FOLDER) not in path.read_text()


def test_conversion_progress_and_recovery(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from threading import Event
    from rsed.tui.app import RsedApp
    from rsed.adapters import quantize

    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))
    install_package(PACKAGE)
    release = Event()

    def fail(doc, audio, *, watch):
        path = tmp_path / "step"
        path.write_text("2/5 Calibrate with audio")
        watch(path)
        release.wait(5)
        raise ValueError("Calibration failed")

    monkeypatch.setattr(quantize, "convert", fail)

    async def exercise():
        app = RsedApp(store="progress", lang="vi", port="manual")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("8", "enter")
            assert await pilot.click("#demo-calibration", offset=(2, 0))
            await pilot.pause(0.2)
            line = app.query_one("#convert-progress")
            try:
                assert line.display and "2/5" in str(line.content) and "Hiệu chuẩn" in str(line.content)
                assert app.query_one("#convert-int8").disabled
            finally:
                release.set()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert not line.display and not app.query_one("#convert-int8").disabled
            assert "Calibration failed" in str(app.query_one("#status").content)

    asyncio.run(exercise())


def test_converted_model_has_one_row(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.adapters.quantize import convert
    from rsed.demo import PACKAGE
    from rsed.packages import discover, install_package
    from rsed.tui.app import RsedApp
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))
    monkeypatch.setenv("RSED_HOME", str(tmp_path / "home"))
    source = install_package(PACKAGE)
    doc, _ = convert(source)
    fp32, int8 = source["id"], doc["id"]

    async def exercise():
        app = RsedApp(store="rows", lang="en", port="manual")
        async with app.run_test(size=(80, 24)) as pilot:
            def rows(table):
                return [row.key.value for row in app.query_one(table).ordered_rows if row.key.value in (fp32, int8)]

            async def remove(key, choice):
                await pilot.press(key)
                await pilot.pause()
                assert await pilot.click("#" + choice)
                await pilot.pause()

            await pilot.press("8")
            assert rows("#models") == rows("#convert-models") == [int8]
            assert fp32 in app.selectable and fp32 in str(app.query_one("#convert-hint").content)
            for item in app.query("#page-9 Button"):
                assert not item.display or item.region.right <= 80

            # Page 4 can select the original. Its row then returns, but a second conversion would collide.
            app.use_model(fp32)
            app.fill_conversion()
            assert sorted(rows("#models")) == sorted(rows("#convert-models")) == [fp32, int8]
            assert app.highlighted_model() == fp32 and app.query_one("#convert-int8").disabled
            await pilot.press("enter")
            assert app.screen is app.screen_stack[0] and "already has an INT8 copy" in str(app.query_one("#convert-hint").content)
            app.use_model(int8)
            app.fill_conversion()

            app.device_result(dict(detector="Standalone INT8", standalone="1", model_id=int8, model_ok="1", usb_invoke="1",
                                   model_sha256=doc["artifacts"][doc["model"]], serial_port="manual"))
            await pilot.press("delete")
            assert fp32 in app.screen.detail and "can no longer test it" in app.screen.detail
            await pilot.press("escape")
            assert set(discover()[0]) == {fp32, int8}
            await remove("delete", "remove-package")
            assert set(discover()[0]) == {fp32} and rows("#convert-models") == [fp32]
            assert not app.query_one("#convert-int8").disabled

            convert(source)
            app.action_reload()
            await pilot.press("2")
            app.query_one("#models").move_cursor(row=app.query_one("#models").get_row_index(int8))
            await remove("f8", "remove-both")
            assert not discover()[0] and app.query_one("#models").row_count == len(app.specs)

            # Reinstalling only the original must land on a row that exists.
            convert(install_package(PACKAGE))
            from rsed.packages import remove_package
            remove_package(fp32)
            app.action_reload()
            await pilot.press("f7")
            assert await pilot.click("#install-demo")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert fp32 in app.packages and app.highlighted_model() == int8

    asyncio.run(exercise())


def test_int8_firmware_check_before_dataset_run(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.tui import services
    from rsed.tui.app import RsedApp
    from rsed.adapters.quantize import convert

    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))
    model = convert(install_package(PACKAGE))[0]["id"]
    responses = iter([{}, {"detector": "Strix 4.0"}, {"detector": "Waveform", "waveform": "1"}])

    def probe(port):
        reply = next(responses)
        if not reply:
            raise OSError("USB offline")
        return reply

    monkeypatch.setattr(services, "probe", probe)

    async def exercise():
        app = RsedApp(store="firmware", model=model, lang="vi", port="manual")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("4", "enter")
            await app.workers.wait_for_complete()
            await pilot.pause()
            await pilot.press("enter")
            for expected in ("USB offline", "Strix 4.0", "Waveform v1"):
                assert not list(app.screen.query("#run-board-dataset"))
                assert app.screen.query_one("#run-dataset")
                assert await pilot.click("#check-dataset-board")
                await app.workers.wait_for_complete()
                await pilot.pause()
                assert expected in app.screen.detail
            assert app.screen.query_one("#run-board-dataset")
            assert not app.datasets
    asyncio.run(exercise())
