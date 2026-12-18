"""ESC-50 download (https://github.com/karolpiczak/ESC-50): a source of hazard test events (rsed.hazards.events)."""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


ESC50_URL = "https://github.com/karolpiczak/ESC-50/archive/refs/heads/master.zip"
ESC50_DIRNAME = "ESC-50-master"

def dataset_dir(root: str | Path) -> Path:
    return Path(root) / ESC50_DIRNAME


def is_prepared(root: str | Path) -> bool:
    d = dataset_dir(root)
    return (d / "meta" / "esc50.csv").exists() and len(list((d / "audio").glob("*.wav"))) == 2000


def _safe_extract(zf: zipfile.ZipFile, dest: Path) -> None:
    dest = dest.resolve()
    for member in zf.infolist():
        target = (dest / member.filename).resolve()
        if not target.is_relative_to(dest):
            raise RuntimeError(f"unsafe path in archive: {member.filename}")
    zf.extractall(dest)


def download(root: str | Path = "data", keep_zip: bool = False) -> Path:
    """Download (~650 MB) and extract ESC-50 into `<root>/ESC-50-master`. Idempotent."""
    root = Path(root)
    if is_prepared(root):
        print(f"ESC-50 already prepared at {dataset_dir(root)}")
        return dataset_dir(root)
    root.mkdir(parents=True, exist_ok=True)
    zip_path = root / "ESC-50-master.zip"
    if not zip_path.exists():
        from ..checkpoints import download_file
        download_file(ESC50_URL, zip_path, desc="ESC-50")
    print(f"Extracting {zip_path} ...")
    if dataset_dir(root).exists():
        shutil.rmtree(dataset_dir(root))  # remove a partial previous extraction
    with zipfile.ZipFile(zip_path) as zf:
        _safe_extract(zf, root)
    if not is_prepared(root):
        raise RuntimeError(f"ESC-50 extraction incomplete in {dataset_dir(root)}")
    if not keep_zip:
        zip_path.unlink()
    print(f"ESC-50 ready at {dataset_dir(root)}")
    return dataset_dir(root)
