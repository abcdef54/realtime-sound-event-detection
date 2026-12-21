"""The language that the user chose. The app and the command help share it."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

LANGUAGES = {"en": "English", "vi": "Tiếng Việt"}


def config_dir() -> Path:
    base = os.getenv("APPDATA" if sys.platform == "win32" else "XDG_CONFIG_HOME")
    return Path(base or Path.home() / ".config") / "rsed"


def _settings() -> dict:
    try:
        doc = json.loads((config_dir() / "settings.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(doc, dict):
        raise ValueError(f"{config_dir() / 'settings.json'} is not a settings file")
    return doc


def saved_language() -> str:
    """The saved language, or English. An unreadable settings file must not stop a command."""
    try:
        lang = _settings().get("lang")
    except (OSError, ValueError):
        return "en"
    return lang if isinstance(lang, str) and lang in LANGUAGES else "en"


def save_language(lang: str) -> None:
    from .recordings import write_json
    write_json(config_dir() / "settings.json", {**_settings(), "lang": lang})
