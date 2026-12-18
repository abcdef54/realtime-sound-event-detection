"""Packaged, synthetic inputs for trying the desktop workflows."""
from pathlib import Path

FOLDER = Path(__file__).parent / "resources" / "demo"
PACKAGE = FOLDER / "tone.zip"


def mark_demo(doc):
    """Remember only copies created through the built-in demo controls."""
    from .adapters.external import fingerprint
    from .packages import package_dir
    from .recordings import write_json
    if doc["id"] in ("rsed_demo_tone", "rsed_demo_tone_int8"):
        write_json(package_dir() / ("." + doc["id"] + ".demo.json"), {"revision": fingerprint(doc)})


def managed_demo(doc):
    import json
    from .adapters.external import fingerprint
    from .packages import package_dir
    if doc["id"] not in ("rsed_demo_tone", "rsed_demo_tone_int8"):
        return False
    marker = package_dir() / ("." + doc["id"] + ".demo.json")
    try:
        return not marker.is_symlink() and json.loads(marker.read_text(encoding="utf-8")) == {"revision": fingerprint(doc)}
    except (OSError, ValueError):
        return False


def reset_demo(store, *, packages=False):
    """Remove only marked dataset runs and demo-only comparisons. Keep exports."""
    import json
    from .packages import discover, remove_package
    from .recordings.dataset_runs import DatasetRun

    removed = 0
    datasets = store.benchmarks / "datasets"
    if not datasets.is_symlink():
        for path in datasets.glob("*.json"):
            if path.is_symlink():
                continue
            try:
                item = DatasetRun(**json.loads(path.read_text(encoding="utf-8")))
            except (OSError, ValueError, TypeError):
                continue
            if item.demo is True and path.stem.endswith("-" + str(item.key)):
                path.unlink()
                removed += 1
    for path in store.comparisons.glob("*/snapshot.json"):
        if path.is_symlink() or path.parent.is_symlink():
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if isinstance(doc, dict) and doc.get("demo") is True and doc.get("rule") == "Dataset benchmarks":
            for name in ("index.json", "snapshot.json"):
                (path.parent / name).unlink(missing_ok=True)
            if not any(path.parent.iterdir()):
                path.parent.rmdir()
            removed += 1
    if packages:
        for name, doc in discover()[0].items():
            if managed_demo(doc):
                remove_package(name)
                removed += 1
    return removed
