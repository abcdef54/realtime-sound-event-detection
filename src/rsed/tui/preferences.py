"""Small, local per-user settings. CLI overrides live only for the current session."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from ..detector import DEFAULT_BUNDLE
from ..packages import detector_names
from ..recordings import write_json
from ..runtime.board import DEFAULT_PORT
from .connection import AUTO


def config_dir() -> Path:
    base = os.getenv("APPDATA" if sys.platform == "win32" else "XDG_CONFIG_HOME")
    return Path(base or Path.home() / ".config") / "rsed"


@dataclass
class Preferences:
    lang: str = "en"
    theme: str = "paper"
    model: str = DEFAULT_BUNDLE
    profile: str = "home"
    aware: bool = True
    deadline: str = "@any"
    microphone: str = ""
    port: str = AUTO
    volume: int = 75
    alert_chime: bool = True
    alert_desktop: bool = True
    muted: tuple[str, ...] = ()
    keep: str = "all"
    folders: tuple[str, ...] = ()
    package_folders: tuple[str, ...] = ()


class LocalState:
    """Only persist explicit changes. Embedded users may opt into an in-memory session."""
    def __init__(self, folder: Path | None, *, history: Path | None = None):
        self.history_folder = history or folder
        self.folder = folder
        self.prefs = Preferences()
        self.error = ""
        self.messages = []
        if folder is None:
            return
        choices = dict(lang=("en", "vi"), theme=("paper", "graphite"), model=detector_names(),
                       profile=("home", "hospital"), deadline=("@5s", "@any"), keep=("all", "alerts", "none"))
        data = self._read("settings")
        # Earlier versions wrote the platform fallback even if no port was chosen.
        if "port_mode" not in data and data.get("port") == DEFAULT_PORT:
            data["port"] = AUTO
        for name, default in asdict(self.prefs).items():
            value = data.get(name)
            if name in ("folders", "package_folders", "muted") and isinstance(value, list):
                paths = tuple(x for x in (value if name == "muted" else value[:6]) if isinstance(x, str) and x and "\0" not in x)
                setattr(self.prefs, name, paths)
            elif (type(value) is type(default) and value in choices.get(name, (value,))
                  and (not isinstance(value, str) or (value.strip() and "\0" not in value))
                  and (name != "volume" or 0 <= value <= 100)):
                setattr(self.prefs, name, value)
        entries = self._read("history").get("entries")
        if isinstance(entries, list):
            self.messages = [e for e in entries[-50:] if isinstance(e, str)]

    def _file(self, key):
        folder = self.history_folder if key == "history" else self.folder
        return folder / f"{key}.json"

    def _read(self, key: str) -> dict:
        try:
            doc = json.loads((self._file(key)).read_text(encoding="utf-8"))
            if isinstance(doc, dict):
                return doc
            self.error = f"{key}.json"
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            self.error = str(exc)
        return {}

    def _write(self, key, data):
        if self.folder:
            try:
                write_json(self._file(key), data)
            except OSError as exc:
                self.error = str(exc)

    def remember(self, **changed):
        for key, value in changed.items():
            setattr(self.prefs, key, value)
        mode = "auto" if self.prefs.port == AUTO else "manual"
        self._write("settings", dict(asdict(self.prefs), port_mode=mode))

    def log(self, entry: str):
        self.messages = [*self.messages[-49:], entry]
        self._write("history", {"entries": self.messages})

    def clear(self):
        self.messages.clear()
        self._write("history", {"entries": []})
