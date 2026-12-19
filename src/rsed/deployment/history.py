"""Remember which exact models have loaded on which chip, as reported by the firmware itself."""
from __future__ import annotations

from datetime import datetime, timezone
import json

from ..recordings import write_json
from ..workspace import home


def _path():
    return home() / "esp32-models.json"


def load() -> dict:
    """{model SHA-256: {chip: date first seen}}"""
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {key: chips for key, chips in data.items() if isinstance(chips, dict)} if isinstance(data, dict) else {}


def model_hash(info) -> str:
    """The flashed graph of a standalone model or the bundle of a built-in detector."""
    if info.get("model_ok") != "1":
        return ""
    return info.get("model_sha256" if info.get("standalone") == "1" else "bundle_sha256") or ""


def record(info) -> None:
    key = model_hash(info)
    # Detect firmware runs only on ESP32-S3 and does not report its chip.
    chip = info.get("chip") or "esp32s3"
    seen = load()
    if key and chip not in seen.get(key, {}):
        seen.setdefault(key, {})[chip] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        write_json(_path(), seen)
