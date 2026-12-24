"""Run Desktop checks in a new process with temporary workspaces and detector storage."""
from __future__ import annotations

from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event


BOARD = "Check ESP32 over USB"


def diagnose(port, *, watch=None):
    from .connection import _USB_LOCK
    with TemporaryDirectory(prefix="rsed-check-") as temp, ExitStack() as cleanup:
        root = Path(temp)
        env = dict(os.environ, RSED_HOME=str(root / "projects"), RSED_DETECTOR_DIR=str(root / "packages"),
                   XDG_CONFIG_HOME=str(root / "config"), APPDATA=str(root / "config"))
        env.pop("RSED_WORKSPACE", None)
        if watch:
            watch(root / "step")
            cleanup.callback(watch, None)
        with _USB_LOCK:
            process = subprocess.run([sys.executable, "-m", "rsed.tui.doctor", port, temp],
                                     env=env, capture_output=True, timeout=240)
        if process.returncode:
            raise RuntimeError(process.stderr.decode(errors="replace")[-600:])
        return json.loads((root / "report.json").read_text(encoding="utf-8"))


def board_row(model, starts=None):
    """`starts` counts the alerts that start at another time than on the PC. A custom model has no such comparison.

    A decision inside an alert may differ, because rounding can move one score across its threshold. The user gets the
    same alert, so that difference stays out of this result. A run with both devices on page 3 still shows it."""
    return ["!" if starts else "✓", BOARD,
            "{model} works and is fast enough, but some alerts start at another time than on the PC. Compare both on page 3 with B."
            if starts else "{model} is fast enough. Its alerts start at the same time as on the PC."
            if starts == 0 else "{model} is fast enough and gives the same results as the PC.", dict(model=model)]


def run_checks(port, progress=None):
    """One row for each check: a mark, what was checked, a detail for the user and the values in the detail."""
    from ..adapters.embedded import inspect_model
    from ..adapters.quantize import convert
    from ..comparisons import history
    from ..comparisons.engine import Settings, compare
    from ..demo import PACKAGE, FOLDER
    from ..detector import bundle_names
    from ..packages import install_package, discover, remove_package
    from ..reallife.microphone import microphones
    from ..recordings import RecordingStore
    from ..recordings.benchmarks import compare_shared, export_scores, import_scores, unpack, METRICS
    from ..recordings.dataset import scan
    from ..recordings.dataset_runs import run_dataset
    from ..recordings.report import export_report
    from ..samples import prepare_sample
    from . import services
    from .batch import Queue, Runner
    from .connection import automatic, candidates
    from .library import move_clip
    from .player import Playback

    if discover()[0]:
        raise RuntimeError("Doctor needs an empty temporary detector directory")
    store = RecordingStore.named("check")
    rows = []
    model = "strix_4.0"

    def require(ok, message):
        if not ok:
            raise RuntimeError(message)

    number = 0

    def check(description, operation, optional=False, skip=False):
        nonlocal number
        number += 1
        if progress:
            progress.write_text(f"{number}/15 {description}", encoding="utf-8")
        if skip:
            rows.append(["○", description, "No board", {}])
            return
        try:
            result = operation()
        except Exception as exc:
            rows.append(["○" if optional else "✗", description, str(exc) or type(exc).__name__, {}])
        else:
            rows.append(["✓", description, "", {}] if not isinstance(result, list) else result)

    def install():
        doc = install_package(PACKAGE)
        require(discover()[0].get(doc["id"]) == doc and inspect_model(doc).state == "FP32", "Invalid FP32")

    def quantize():
        out, _ = convert(discover()[0]["rsed_demo_tone"])
        require(inspect_model(out).state == "INT8", "Invalid INT8")

    def library():
        slug = prepare_sample(store, "glass_break")
        move_clip(store, slug)
        require(not store.slugs(), "Remove failed")
        move_clip(store, slug, True)
        require(len(store.pcm(slug)) > 0, "Empty clip")

    def batch():
        queue = Queue(store)
        for key in bundle_names():
            queue.add(["glass_break"], key, False)
        Runner(queue, port, Event(), {"glass_break": 10}, lambda *_: None).run(queue.tasks)
        for task in queue.tasks:
            require(task.state == "Done", task.model + " · " + task.error)

    def recording_tools():
        from ..recordings.results import export_result, import_result, read_result
        from .timeline import waveform
        slug = "glass_break"
        target = store.model_file(slug, model)
        peaks = waveform(store.path(slug) / "pcm.npy")
        require(peaks is not None and peaks.size, "No timeline")
        imported = import_result(store, slug, target)
        doc = read_result(imported, slug, store.meta(slug)["duration"])
        csv = store.path(slug) / "events.csv"
        export_result(doc, csv)
        require("glass_break" in csv.read_text(encoding="utf-8-sig"), "Missing CSV events")

    def review_page():
        from http.client import HTTPConnection
        from urllib.parse import urlsplit
        from .review import ReviewSession
        review = ReviewSession(store)
        try:
            url, _ = review.open("glass_break", model, "home", launch=False)
            connection = HTTPConnection("127.0.0.1", urlsplit(url).port, timeout=5)
            try:
                connection.request("GET", "/")
                response = connection.getresponse()
                require(response.status == 200 and response.read(), "Web review failed")
            finally:
                connection.close()
        finally:
            review.close()

    def compare_clips():
        other = next(name for name in bundle_names() if name != model)
        pair = compare(store, Settings(model, other, "home"))
        require(pair["clips"], "No paired clips")
        folder = history.save(store, pair)
        history.export(folder, *history.load(folder))

    def benchmark():
        dataset, = scan(FOLDER)
        pair = [run_dataset(store, dataset, name) for name in ("rsed_demo_tone", "rsed_demo_tone_int8")]
        report = compare_shared(Settings("float", "int8", "home"), [item.benchmark for item in pair])
        require(not report["warnings"], str(report["warnings"]))
        for item in pair:
            require(unpack(item.benchmark)[METRICS[0]]["home"].f1 == 1, "Unexpected demo score")
        from ..demo import reset_demo
        require(reset_demo(store) == 2, "Demo reset failed")

    def board():
        starts = None
        info = services.probe(port)
        if info.get("standalone") == "1":
            from ..adapters.waveform_board import compatible
            demo = discover()[0].get("rsed_demo_tone_int8")
            if not demo or not compatible(demo, info):
                return ["✓", BOARD, "{model} runs from its own flash.", dict(model=info["model_id"])]
        if info.get("waveform") == "1" or info.get("standalone") == "1":
            with services.connected(port) as (_, device):
                result = run_dataset(store, scan(FOLDER)[0], "rsed_demo_tone_int8", board=device)
            perf = result.benchmark["performance"]
            require(not perf.get("output_errors"), "INT8 mismatch")
            require(unpack(result.benchmark)[METRICS[0]]["home"].f1 == 1, "Unexpected demo score")
        else:
            from ..detector import DetectorSpec, bundle_path
            selected = next((k for k in bundle_names() if DetectorSpec.load(bundle_path(k)).name == info["detector"]), None)
            require(selected, "Unknown firmware")
            _, doc = services.replay(store, "glass_break", selected, port)
            perf = doc["performance"]
            starts = 0
            for site in info["sites"]:
                cmp = doc["board"]["comparison"][site]
                require(not cmp["detector_fired_differ"] and not cmp["detector_onsets_differ"], "Detector mismatch")
                starts += cmp["vs_pc_onsets_differ"]
        require(perf["max_step_ms"] <= perf["hop_ms"], "The ESP32 is too slow for live sound.")
        return board_row(info.get("model_id") or info["detector"], starts)

    def navigation():
        import asyncio
        from .app import RsedApp
        from .controls import Details

        async def exercise():
            app = RsedApp(store="navigation", lang="vi", port="manual")
            async with app.run_test(size=(80, 24)) as pilot:
                for key in ("1", "2", "3", "4", "5", "6", "7", "8", "f6"):
                    await pilot.press(key)
                    await app.workers.wait_for_complete()
                    await pilot.press("f1")
                    require(isinstance(app.screen, Details), "F1 " + key)
                    await pilot.press("escape")
        asyncio.run(exercise())

    def remove():
        for key in ("rsed_demo_tone", "rsed_demo_tone_int8"):
            if key in discover()[0]:
                remove_package(key)
        require(not discover()[0], "Remove failed")

    check("Install the FP32 demo", install)
    check("Convert FP32 to INT8", quantize)
    check("Import and restore audio", library)
    check("Run built-in models on PC", batch)
    check("Check timeline and CSV", recording_tools)
    check("Open local web review", review_page)
    check("Export the report", lambda: export_report(store, "glass_break", model=model).name)
    check("Import and export scores", lambda: import_scores(store, export_scores(store, model)).suffix)
    check("Benchmark and reset demo", benchmark)
    check("Compare saved runs", compare_clips)
    check(BOARD, board, skip=automatic(port) and not candidates(port))
    check("List microphone inputs", lambda: len(microphones()) or require(False, "No microphone"), optional=True)
    check("Check audio playback", lambda: Playback(store.path("glass_break") / "pcm.npy", 0).exe, optional=True)
    check("Open tabs and help", navigation)
    check("Remove temporary models", remove)
    return rows


if __name__ == "__main__":
    _, selected_port, directory = sys.argv
    root = Path(directory)
    if (not root.name.startswith("rsed-check-") or any(root.iterdir())
            or os.getenv("RSED_HOME") != str(root / "projects")
            or os.getenv("RSED_DETECTOR_DIR") != str(root / "packages")):
        raise SystemExit("Start Doctor from the Home page.")
    (root / "report.json").write_text(json.dumps(run_checks(selected_port, root / "step")), encoding="utf-8")
