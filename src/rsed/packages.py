"""Data-only detector packages. Keep archives sealed and separate from executable bundles."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile
import zlib

from .detector import bundle_names
from .sdk import AudioFormat, Capability, TailPolicy, Windowing

MAX_BYTES = 512 * 1024**2
MAX_MANIFEST = 256 * 1024
MAX_ENTRIES = 256
MANIFEST = "manifest.json"
ACTIONS = ("validate", "install", "remove", "convert")
ID = re.compile(r"[a-z0-9][a-z0-9_.-]{0,63}")
PART = re.compile(r"[a-zA-Z0-9_-][a-zA-Z0-9._-]*")


def package_dir() -> Path:
    if os.getenv("RSED_DETECTOR_DIR"):
        return Path(os.environ["RSED_DETECTOR_DIR"]).expanduser()
    if sys.platform == "win32":
        base = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData/Local")
    else:
        base = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
    return base / "rsed" / "detectors"


def _reserved(name):
    return bool(re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", name.split(".")[0], re.I))


def _id(name):
    if (not isinstance(name, str) or not ID.fullmatch(name) or name.endswith(".")
            or _reserved(name) or name in ACTIONS or name in bundle_names()):
        raise ValueError(f"Invalid or reserved detector ID {name!r}")
    return name


def _path(name):
    if len(name) > 240 or any(not PART.fullmatch(p) or p.endswith(".") or _reserved(p)
                             for p in name.split("/")):
        raise ValueError(f"Unsafe package path {name!r}")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate manifest field {key!r}")
        result[key] = value
    return result


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def _manifest(raw: bytes) -> dict:
    doc = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)
    json.dumps(doc, allow_nan=False)
    if not isinstance(doc, dict):
        raise ValueError("Expected a manifest object")
    for key in ("manifest_version", "api_version"):
        if type(doc.get(key)) is not int or doc[key] != 1:
            raise ValueError(f"Unsupported {key}, expected 1")
    _id(doc.get("id"))
    for key in ("name", "version", "runtime"):
        if not _text(doc.get(key)):
            raise ValueError(f"Missing or invalid {key}")
    for key in ("labels", "profiles", "capabilities"):
        values = doc.get(key, [] if key == "profiles" else None)
        if (not isinstance(values, list) or not all(map(_text, values))
                or len(set(values)) != len(values) or (key == "labels" and not values)):
            raise ValueError(f"Invalid {key}, expected distinct names")
    for capability in doc["capabilities"]:
        Capability(capability)
    for key in ("audio", "preprocessing", "outputs", "artifacts"):
        if not isinstance(doc.get(key), dict) or not doc[key]:
            raise ValueError(f"Expected a nonempty object for {key}")
    audio = doc["audio"]
    AudioFormat(audio.get("sample_rate"), audio.get("channels"))
    if "windowing" in doc:
        plan = doc["windowing"]
        if not isinstance(plan, dict):
            raise ValueError("Invalid windowing")
        Windowing(plan.get("window_frames"), plan.get("hop_frames"), TailPolicy(plan.get("tail")))
    if not _text(doc["preprocessing"].get("type")) or not _text(doc["outputs"].get("score_kind")):
        raise ValueError("Specify preprocessing.type and outputs.score_kind")
    if doc["outputs"].get("type") not in ("events", "window_scores"):
        raise ValueError("Invalid outputs.type")
    if doc["outputs"]["type"] == "window_scores" and (
            "windowing" not in doc or "window_scores" not in doc["capabilities"]):
        raise ValueError("Window scores require windowing and the window_scores capability")
    if not isinstance(doc.get("model"), str) or doc["model"] not in doc["artifacts"]:
        raise ValueError("model must reference an artifact")
    for name, digest in doc["artifacts"].items():
        _path(name)
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid SHA-256 for {name!r}")
    if doc["runtime"] == "python":
        from .sdk._worker import python_info
        python_info(doc, "static")
    return doc


def inspect_package(path: Path, *, verify=True) -> dict:
    """Check all member names and limits before reading any payload. Never extract a file."""
    if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Expected a regular detector ZIP of at most 512 MiB")
    try:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ENTRIES or sum(e.file_size for e in entries) > MAX_BYTES:
                raise ValueError("Detector package exceeds size or entry limit")
            files, seen = {}, set()
            for entry in entries:
                name = entry.filename.removesuffix("/")
                _path(name)
                mode = stat.S_IFMT(entry.external_attr >> 16)
                expected = stat.S_IFDIR if entry.is_dir() else stat.S_IFREG
                if (entry.orig_filename != entry.filename or mode not in (0, expected)
                        or entry.flag_bits & 1 or entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                        or name.casefold() in seen or (entry.is_dir() and entry.file_size)):
                    raise ValueError(f"Unsupported or duplicate member {name!r}")
                seen.add(name.casefold())
                if not entry.is_dir():
                    files[name] = entry
            filenames = {name.casefold() for name in files}
            for member in seen:
                parts = member.split("/")
                if any("/".join(parts[:n]) in filenames for n in range(1, len(parts))):
                    raise ValueError(f"File used as a directory in {member!r}")
            if MANIFEST not in files or files[MANIFEST].file_size > MAX_MANIFEST:
                raise ValueError("Expected manifest.json at the ZIP root (max 256 KiB)")
            doc = _manifest(archive.read(files.pop(MANIFEST)))
            if files.keys() != doc["artifacts"].keys():
                raise ValueError("Missing or undeclared artifacts")
            if verify:
                for name, entry in files.items():
                    digest = hashlib.sha256()
                    count = 0
                    with archive.open(entry) as src:
                        while block := src.read(1024**2):
                            count += len(block)
                            digest.update(block)
                    if count != entry.file_size or not entry.file_size or digest.hexdigest() != doc["artifacts"][name]:
                        raise ValueError(f"Empty file or SHA-256 mismatch for {name!r}")
            return doc
    except (BadZipFile, NotImplementedError, EOFError, zlib.error, RecursionError) as exc:
        raise ValueError(f"Invalid detector ZIP: {exc}") from exc


@contextmanager
def _snapshot(source: Path, root: Path | None):
    """Validate the same bytes we publish, even if the original file changes."""
    with NamedTemporaryFile(dir=root, suffix=".tmp", delete=False) as temp:
        path = Path(temp.name)
    try:
        if source.is_dir() and not source.is_symlink():
            total = 0
            with ZipFile(path, "w") as archive:
                for i, member in enumerate(source.rglob("*")):
                    name = member.relative_to(source).as_posix()
                    _path(name)
                    if (member.is_symlink() or i >= MAX_ENTRIES
                            or getattr(member.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                        raise ValueError("Links or too many entries in package directory")
                    if member.is_dir():
                        continue
                    total += member.stat().st_size
                    if not member.is_file() or total > MAX_BYTES:
                        raise ValueError(f"Invalid or oversized artifact {name!r}")
                    archive.write(member, name)
        else:
            if not source.is_file() or source.is_symlink() or source.stat().st_size > MAX_BYTES:
                raise ValueError("Expected a detector ZIP or directory")
            with source.open("rb") as src, path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        yield path
    finally:
        path.unlink(missing_ok=True)


def validate_package(source: Path) -> dict:
    if source.is_file():
        return inspect_package(source)
    with _snapshot(source, None) as path:
        return inspect_package(path)


def install_package(source: Path) -> dict:
    root = package_dir()
    root.mkdir(parents=True, exist_ok=True)
    with _snapshot(source, root) as path:
        doc = inspect_package(path)
        try:
            os.link(path, root / (doc["id"] + ".zip"))
        except FileExistsError:
            raise ValueError(f"{doc['id']} is already installed") from None
        except OSError as exc:
            raise OSError(f"Cannot publish package in {root}. Choose a writable RSED_DETECTOR_DIR "
                          f"on a filesystem supporting hard links. {exc}") from exc
    return doc


def remove_package(name: str) -> None:
    path = package_dir() / (_id(name) + ".zip")
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"No installed package {name!r}")
    if inspect_package(path, verify=False)["id"] != name:
        raise ValueError("Installed detector ID does not match its filename")
    (package_dir() / (name + ".trust.json")).unlink(missing_ok=True)
    path.unlink()
    (package_dir() / ("." + name + ".demo.json")).unlink(missing_ok=True)


def int8_id(name: str) -> str:
    """The ID that conversion gives to the INT8 copy of this package."""
    return name[:59] + "_int8"


def detector_names():
    return bundle_names() + list(discover()[0])


def discover() -> tuple[dict, list[str]]:
    """Read bounded manifests only. One damaged package must not hide other detectors."""
    packages, errors = {}, []
    for path in sorted(package_dir().glob("*.zip")):
        try:
            doc = inspect_package(path, verify=False)
            if path.stem != doc["id"]:
                raise ValueError("Installed filename does not match detector ID")
            packages[path.stem] = doc
        except (OSError, ValueError) as exc:
            errors.append(f"{path.name}: {exc}")
    return packages, errors
