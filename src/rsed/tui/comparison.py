"""Compare alert episodes, independent of the UI and of detector window scores."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

Sounds = tuple[str, ...]


@dataclass(frozen=True)
class Alert:
    time: float
    profile: str
    pc: Sounds
    board: Sounds

    @property
    def verdict(self) -> str:
        if not self.pc:
            return "ESP32 only"
        if not self.board:
            return "PC only"
        return "Match" if self.pc == self.board else "Different"


def _episodes(doc: dict) -> dict[tuple[float, str], Sounds]:
    # The detector can emit at most one episode per profile and onset window.
    return {(float(e["t_on"]), site): tuple(sorted(e["hazards"]))
            for site, events in doc.get("episodes", {}).items() for e in events}


def compare_alerts(pc: dict, board: dict) -> list[Alert]:
    """Full outer join. An onset shift is visible as two rows, never a silent match."""
    left, right = _episodes(pc), _episodes(board)
    return [Alert(*key, left.get(key, ()), right.get(key, ())) for key in sorted(left.keys() | right.keys())]


def export_alerts(folder: Path, model: str, alerts: list[Alert], *, paired: bool) -> Path:
    """Create a fresh CSV beside the recording so repeated exports preserve earlier runs."""
    with NamedTemporaryFile(mode="w", dir=folder, prefix=f"alerts_{model}_", suffix=".csv",
                            newline="", encoding="utf-8-sig", delete=False) as out:
        writer = csv.writer(out)
        writer.writerow(("time_seconds", "profile", "pc", "esp32", "comparison"))
        for row in alerts:
            writer.writerow((row.time, row.profile, ", ".join(row.pc), ", ".join(row.board),
                             row.verdict if paired else ""))
        return Path(out.name)
