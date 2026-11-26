"""Download + integrity-check the official EfficientAT checkpoints."""
from __future__ import annotations

import hashlib
import os
import urllib.request
from pathlib import Path

import torch
from tqdm import tqdm

from .config import DyMNSpec, ModelSpec

DEFAULT_CHECKPOINT_DIR = Path(os.environ.get("RSED_CHECKPOINT_DIR", "checkpoints"))


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def download_file(url: str, dest: Path, desc: str | None = None) -> Path:
    """Stream `url` into `dest` via a .part file; renamed only after a complete download."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "rsed-downloader"})
    with urllib.request.urlopen(req) as resp:
        total = int(resp.headers.get("Content-Length") or 0) or None
        with open(tmp, "wb") as f, tqdm(total=total, unit="B", unit_scale=True,
                                         desc=desc or dest.name) as bar:
            while block := resp.read(1 << 20):
                f.write(block)
                bar.update(len(block))
    tmp.replace(dest)
    return dest


def ensure_checkpoint(spec: ModelSpec | DyMNSpec, checkpoint_dir: Path | str | None = None) -> Path:
    """Return the local path of the checkpoint for `spec`, downloading + verifying it if needed."""
    checkpoint_dir = Path(checkpoint_dir) if checkpoint_dir else DEFAULT_CHECKPOINT_DIR
    path = checkpoint_dir / spec.checkpoint_file
    if not path.exists():
        download_file(spec.checkpoint_url, path)
    digest = sha256_of(path)
    if digest != spec.sha256:
        raise RuntimeError(
            f"SHA-256 mismatch for {path}: got {digest}, expected {spec.sha256}. "
            "Delete the file and re-download."
        )
    return path


def load_state_dict(path: Path) -> dict[str, torch.Tensor]:
    # weights_only=True: the release files are plain state dicts; never unpickle arbitrary objects.
    return torch.load(path, map_location="cpu", weights_only=True)
