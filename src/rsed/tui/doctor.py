"""Run Desktop checks in a new process with temporary workspaces and detector storage."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event


def diagnose(port):
    from .connection import _USB_LOCK
    with TemporaryDirectory(prefix="rsed-check-") as temp:
        root = Path(temp)
        env = dict(os.environ, RSED_HOME=str(root / "projects"), RSED_DETECTOR_DIR=str(root / "packages"),
                   XDG_CONFIG_HOME=str(root / "config"), APPDATA=str(root / "config"))
        env.pop("RSED_WORKSPACE", None)
        with _USB_LOCK:
            process = subprocess.run([sys.executable, "-m", "rsed.tui.doctor", port, temp],
                                     env=env, capture_output=True, timeout=240)
        if process.returncode:
            raise RuntimeError(process.stderr.decode(errors="replace")[-600:])
        return json.loads((root / "report.json").read_text(encoding="utf-8"))


def run_checks(port):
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
    from .connection import candidates
    from .library import move_clip
    from .player import ffplay

    if discover()[0]:
        raise RuntimeError("Doctor needs an empty temporary detector directory")
    store = RecordingStore.named("check")
    rows = []
    model = "strix_4.0"

    def require(ok, message):
        if not ok:
            raise RuntimeError(message)

    def check(name, operation, optional=False):
        try:
            result = operation()
        except Exception as exc:
            rows.append(["○" if optional else "✗", name, str(exc) or type(exc).__name__])
        else:
            rows.append(["✓", name, str(result or "")])

    def install():
        doc = install_package(PACKAGE)
        require(discover()[0].get(doc["id"]) == doc and inspect_model(doc).state == "FP32", "Invalid FP32")
        return doc["id"]

    def quantize():
        out, stats = convert(discover()[0]["rsed_demo_tone"])
        require(inspect_model(out).state == "INT8", "Invalid INT8")
        return f"{out['id']} · Δ {stats['max_error']:.6g}"

    def library():
        slug = prepare_sample(store, "glass_break")
        move_clip(store, slug)
        require(not store.slugs(), "Remove failed")
        move_clip(store, slug, True)
        require(len(store.pcm(slug)) > 0, "Empty clip")
        return slug

    def batch():
        queue = Queue(store)
        for key in bundle_names():
            queue.add(["glass_break"], key, False)
        Runner(queue, port, Event(), {"glass_break": 10}, lambda *_: None).run(queue.tasks)
        for task in queue.tasks:
            require(task.state == "Done", task.model + " · " + task.error)
        return f"{len(queue.tasks)} × PC"

    def compare_clips():
        other = next(name for name in bundle_names() if name != model)
        pair = compare(store, Settings(model, other, "home"))
        require(pair["clips"], "No paired clips")
        folder = history.save(store, pair)
        history.export(folder, *history.load(folder))
        return f"{model} / {other}"

    def benchmark():
        dataset, = scan(FOLDER)
        pair = [run_dataset(store, dataset, name) for name in ("rsed_demo_tone", "rsed_demo_tone_int8")]
        report = compare_shared(Settings("float", "int8", "home"), [item.benchmark for item in pair])
        require(not report["warnings"], str(report["warnings"]))
        for item in pair:
            require(unpack(item.benchmark)[METRICS[0]]["home"].f1 == 1, "Unexpected demo score")
        return "FP32 / INT8 · F1 1.0"

    def board():
        info = services.probe(port)
        if info.get("waveform") == "1":
            with services.connected(port) as (_, device):
                result = run_dataset(store, scan(FOLDER)[0], "rsed_demo_tone_int8", board=device)
            perf = result.benchmark["performance"]
            require(not perf.get("output_errors"), "INT8 mismatch")
        else:
            from ..detector import DetectorSpec, bundle_path
            selected = next((k for k in bundle_names() if DetectorSpec.load(bundle_path(k)).name == info["detector"]), None)
            require(selected, "Unknown firmware")
            _, doc = services.replay(store, "glass_break", selected, port)
            perf = doc["performance"]
            for site in info["sites"]:
                cmp = doc["board"]["comparison"][site]
                require(not cmp["detector_fired_differ"] and not cmp["detector_onsets_differ"], "Detector mismatch")
                if cmp["vs_pc_fired_differ"] or cmp["vs_pc_onsets_differ"]:
                    rows.append(["!", "5 · PC ↔ ESP32 · " + site,
                                 f"Δ fired {cmp['vs_pc_fired_differ']} · Δ onset {cmp['vs_pc_onsets_differ']}"])
        require(perf["max_step_ms"] <= perf["hop_ms"], "Over hop")
        return f"{info['detector']} · {perf['max_step_ms']:.2f}/{perf['hop_ms']:g} ms"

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
        return "1–8 / F6"

    def remove():
        for key in ("rsed_demo_tone", "rsed_demo_tone_int8"):
            if key in discover()[0]:
                remove_package(key)
        require(not discover()[0], "Remove failed")

    check("2 · F7", install)
    check("8 · INT8", quantize)
    check("3 · A / J / Ctrl+U", library)
    check("F6 · Queue", batch)
    check("3 · F9", lambda: export_report(store, "glass_break", model=model).name)
    check("4 · F11 / F12", lambda: import_scores(store, export_scores(store, model)).suffix)
    check("4 · Demo", benchmark)
    check("7 · A/B / H / X", compare_clips)
    if port == "auto" and not candidates():
        rows.append(["○", "5 · ESP32", "No board"])
    else:
        check("5 · ESP32", board)
    check("6 · FFmpeg", lambda: len(microphones()) or require(False, "No microphone"), optional=True)
    check("3 · ffplay", lambda: ffplay() or require(False, "Missing ffplay"), optional=True)
    check("F1", navigation)
    check("2 · F8", remove)
    return rows


if __name__ == "__main__":
    _, selected_port, directory = sys.argv
    root = Path(directory)
    if (not root.name.startswith("rsed-check-") or any(root.iterdir())
            or os.getenv("RSED_HOME") != str(root / "projects")
            or os.getenv("RSED_DETECTOR_DIR") != str(root / "packages")):
        raise SystemExit("Start Doctor from the Home page.")
    (root / "report.json").write_text(json.dumps(run_checks(selected_port)), encoding="utf-8")
