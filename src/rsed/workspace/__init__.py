"""Project discovery and storage. Never search a source checkout for user data."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path, PureWindowsPath
from uuid import uuid4

FOLDERS = ("recordings", "annotations", "predictions", "benchmarks", "comparisons", "reports", "cache")


def home() -> Path:
    return Path(os.getenv("RSED_HOME") or Path.home() / "RSED").expanduser().resolve()


def location(value: str | Path) -> Path:
    path = Path(value).expanduser()
    if path.is_absolute():
        return path.resolve()
    if (not str(value).strip() or PureWindowsPath(str(value)).name != str(value)
            or str(value) in (".", "..") or PureWindowsPath(str(value)).is_reserved()):
        raise ValueError("Use a workspace name or an absolute path.")
    return home() / path


def recent() -> list[Path]:
    index = home() / ".projects.json"
    if not index.exists():
        return []
    data = json.loads(index.read_text(encoding="utf-8"))
    if not isinstance(data, list) or any(not isinstance(p, str) or not Path(p).is_absolute() for p in data):
        raise ValueError(f"Invalid workspace list in {index}")
    return list(map(Path, data))


@dataclass(frozen=True)
class Project:
    path: Path
    name: str
    id: str

    @classmethod
    def open(cls, value: str | Path, *, create=False):
        path = location(value)
        marker = path / "project.json"
        if path.is_symlink() or marker.is_symlink() or any((path / name).is_symlink() for name in FOLDERS):
            raise ValueError("Choose a workspace without linked data folders.")
        if not marker.exists():
            if not create:
                raise ValueError(f"No project.json in {path}. Use 'rsed workspace create' first.")
            if path.exists() and any(path.iterdir()):
                raise ValueError(f"Choose an empty folder for a new workspace: {path}")
            path.mkdir(parents=True, exist_ok=True)
            with marker.open("x", encoding="utf-8") as f:
                json.dump(dict(version=1, name=path.name, id=uuid4().hex), f, ensure_ascii=False, indent=2)
        doc = json.loads(marker.read_text(encoding="utf-8"))
        if (not isinstance(doc, dict) or doc.get("version") != 1
                or any(not isinstance(doc.get(k), str) or not doc[k] for k in ("id", "name"))):
            raise ValueError(f"Invalid or unsupported workspace in {marker}")
        for name in FOLDERS:
            (path / name).mkdir(exist_ok=True)
        return cls(path, doc["name"], doc["id"])

    @classmethod
    def current(cls, name: str | Path | None = None):
        if name is not None and name != "real_life":
            return cls.open(name, create=isinstance(name, str))
        if override := os.getenv("RSED_WORKSPACE"):
            return cls.open(override)
        paths = recent()
        if paths and (paths[0] / "project.json").is_file():
            return cls.open(paths[0])
        project = cls.open("Default", create=True)
        project.activate()
        return project

    def activate(self):
        from ..recordings import write_json
        previous = [p for p in recent() if p != self.path]
        write_json(home() / ".projects.json", list(map(str, [self.path, *previous])))
