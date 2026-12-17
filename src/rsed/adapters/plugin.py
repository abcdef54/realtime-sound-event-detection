"""Explicit per-revision trust. A separate interpreter isolates dependencies, not user permissions."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile

import numpy as np

from ..packages import discover, inspect_package, package_dir
from ..recordings import write_json
from ..sdk import Detection, Prediction, WindowScores, check_cancelled, validate_prediction
from ..sdk import _worker
from .external import RecordingAdapter, fingerprint

TRUST_REQUIRED = "Review the Python package, then use rsed detectors ID --trust-python PATH."


def _interpreter(path):
    path = Path(os.path.abspath(Path(path).expanduser()))
    root = path.parent.parent
    config = root / "pyvenv.cfg"
    if (not path.is_file() or not config.is_file() or root.resolve() == Path(sys.prefix).resolve()
            or "include-system-site-packages=true" in "".join(config.read_text().lower().split())):
        raise ValueError("Use a dedicated virtual environment with system packages disabled.")
    return path


def set_trust(name, python):
    doc = discover()[0].get(name)
    if not doc or doc["runtime"] != "python":
        raise ValueError("Expected an installed Python package.")
    record = package_dir() / (name + ".trust.json")
    if python is None:
        record.unlink(missing_ok=True)
        return
    if inspect_package(package_dir() / (name + ".zip")) != doc:
        raise ValueError("Package changed during validation")
    digest = fingerprint(doc)
    _worker.python_info(doc, digest)
    write_json(record, {"fingerprint": digest, "python": str(_interpreter(python))})


def interpreter(doc, digest):
    path = package_dir() / (doc["id"] + ".trust.json")
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["fingerprint"] == digest:
            return _interpreter(record["python"])
    except (OSError, KeyError, TypeError, ValueError):
        pass
    raise ValueError(TRUST_REQUIRED)


class Plugin(RecordingAdapter):
    """Launch a fresh process per recording. No imports from an installed archive in the host."""
    def __init__(self, doc, digest, path):
        self.doc = doc
        self.info = _worker.python_info(doc, digest)
        self.path = path
        self.closed = False
        self.execute("probe")

    def close(self):
        self.closed = True

    def execute(self, operation, audio=None, cancel=None):
        check_cancelled(cancel)
        if self.closed:
            raise ValueError("Detector closed")
        digest = self.info.fingerprint
        python = interpreter(self.doc, digest)
        with TemporaryDirectory(prefix="rsed-worker-") as tmp:
            root = Path(tmp)
            with ZipFile(self.path) as archive:
                for name, expected in self.doc["artifacts"].items():
                    data = archive.read(name)
                    if hashlib.sha256(data).hexdigest() != expected:
                        raise ValueError("Plugin checksum mismatch")
                    target = root / "package" / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            write_json(root / "request.json", [self.doc, digest, operation])
            if audio is not None:
                np.save(root / "input.npy", audio.samples, allow_pickle=False)
            command = [str(python), "-I", "-B", str(Path(_worker.__file__).resolve()), sys.prefix]
            with (root / "errors").open("w+b") as log, subprocess.Popen(
                    command, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log) as child:
                start = monotonic()
                try:
                    while child.poll() is None:
                        check_cancelled(cancel)
                        if monotonic() - start > 600:
                            raise TimeoutError("Python adapter exceeded 10 minutes")
                        try:
                            child.wait(timeout=.1)
                        except subprocess.TimeoutExpired:
                            pass
                finally:
                    if child.poll() is None:
                        child.kill()
                if child.returncode:
                    log.seek(max(0, log.seek(0, 2) - 3000))
                    raise ValueError("Python adapter failed: " + log.read().decode(errors="replace").strip())
            return json.loads((root / "response.json").read_text(encoding="utf-8"))

    def predict(self, audio, *, cancel=None, progress=None):
        if audio.format != self.info.audio:
            raise ValueError("Wrong audio format")
        data = self.execute("predict", audio, cancel)
        events = tuple(Detection(**dict(e, evidence=tuple(e["evidence"]))) for e in data["events"])
        windows = tuple(WindowScores(**dict(w, values=tuple(w["values"]))) for w in data["windows"])
        result = Prediction(events, windows)
        validate_prediction(self.info, result, len(audio.samples))
        if progress:
            progress(1, 1)
        return result
