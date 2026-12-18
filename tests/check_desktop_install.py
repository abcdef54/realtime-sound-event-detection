"""Exercise an installed Desktop build without the source tree or an existing workspace."""
from __future__ import annotations

import asyncio
from contextlib import chdir
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


async def check():
    import rsed
    from rsed.cli import main
    from rsed.recordings import RecordingStore
    from rsed.samples import SAMPLES
    from rsed.tui.app import RsedApp

    if not Path(rsed.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
        raise SystemExit("Install RSED with --no-editable before this check.")
    app = RsedApp()
    async with app.run_test(size=(100, 32)) as pilot:
        await pilot.pause()
        assert not app.clips and not app.rows and app.page == 1

    store = RecordingStore.named()
    assert set(SAMPLES) == {"glass_break", "alarm", "dog_bark"}
    for sample in SAMPLES:
        main(["real-life", "prepare", "--sample", sample, "--parts", "1"])
        assert store.labels_of(sample)["events"]
    main(["real-life", "run", "all", "--model", "strix_4.0"])
    doc = json.loads(store.model_file("glass_break", "strix_4.0").read_text(encoding="utf-8"))
    assert doc["performance"]["elapsed_ms"] > 0 and not doc["performance"]["cache_hit"]
    for site in ("home", "hospital"):
        alert, = doc["episodes"][site]
        assert alert["t_on"] == 6 and alert["hazards"] == ["glass_break"]
    main(["real-life", "report", "glass_break"])
    assert list(store.reports("glass_break").glob("*.html"))
    main(["benchmark", "export", "--model", "strix_4.0"])
    scores, = (store.benchmarks / "exports").glob("*.json")
    main(["workspace", "create", "Receiver"])
    main(["benchmark", "import", str(scores)])
    app = RsedApp(lang="vi")
    async with app.run_test(size=(100, 32)) as pilot:
        await pilot.press("4")
        assert not app.clips and app.rows[0].recordings == len(SAMPLES)
    assert not list(Path.cwd().iterdir()), "The app wrote to its launch directory."


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run this check without Python optimization.")
    with TemporaryDirectory() as folder:
        root = Path(folder)
        os.environ.pop("RSED_WORKSPACE", None)
        os.environ.pop("RSED_INT8_DELEGATE", None)
        os.environ.update(RSED_HOME=str(root / "workspaces"), RSED_DETECTOR_DIR=str(root / "packages"),
                          CUDA_VISIBLE_DEVICES="", APPDATA=str(root / "config"), XDG_CONFIG_HOME=str(root / "config"))
        (root / "empty").mkdir()
        with chdir(root / "empty"):
            asyncio.run(check())
        assert not (root / "research").exists()
    print("Desktop check passed")
