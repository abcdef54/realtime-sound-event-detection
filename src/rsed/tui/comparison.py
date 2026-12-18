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
    pc_span: tuple = ()
    board_span: tuple = ()
    pc_index: int | None = None
    board_index: int | None = None

    @property
    def verdict(self) -> str:
        if not self.pc:
            return "ESP32 only"
        if not self.board:
            return "PC only"
        if self.pc != self.board:
            return "Different"
        if self.pc_span and self.board_span and self.pc_span != self.board_span:
            return "Span"
        return "Match"


def _episodes(doc: dict) -> dict[tuple[float, str], tuple[Sounds, tuple]]:
    # The detector can emit at most one episode per profile and onset window.
    return {(float(e["t_on"]), site): (tuple(sorted(e["hazards"])), tuple(e.get("span") or ()))
            for site, events in doc.get("episodes", {}).items() for e in events}


def compare_alerts(pc: dict, board: dict) -> list[Alert]:
    """Full outer join. An onset shift is visible as two rows, never a silent match."""
    left, right = _episodes(pc), _episodes(board)
    rows = []
    for key in sorted(left.keys() | right.keys()):
        pc, a = left.get(key, ((), ()))
        esp, b = right.get(key, ((), ()))
        rows.append(Alert(*key, pc, esp, a, b))
    return rows


def export_alerts(folder: Path, model: str, alerts: list[Alert], *, paired: bool) -> Path:
    """Create a fresh CSV beside the recording so repeated exports preserve earlier runs."""
    with NamedTemporaryFile(mode="w", dir=folder, prefix=f"alerts_{model}_", suffix=".csv",
                            newline="", encoding="utf-8-sig", delete=False) as out:
        writer = csv.writer(out)
        writer.writerow(("time_seconds", "profile", "pc", "esp32", "comparison", "pc_span_s", "esp32_span_s"))
        for row in alerts:
            writer.writerow((row.time, row.profile, ", ".join(row.pc), ", ".join(row.board),
                             row.verdict if paired else "", str(row.pc_span or ""), str(row.board_span or "")))
        return Path(out.name)


def portable_alerts(docs):
    """Join by label and onset. Preserve each side's own review index."""
    pairs = {}
    for source, doc in docs.items():
        seen = {}
        for i, event in enumerate(doc["events"]):
            time = event["start_s"] if event.get("alert_s") is None else event["alert_s"]
            key = (time, event.get("profile") or "", event["label"])
            rank = seen.get(key, 0)
            seen[key] = rank + 1
            data = pairs.setdefault((*key, rank), dict(pc=(), board=()))
            data[source] = (event["label"],)
            data[source + "_span"] = (event["start_s"], event["end_s"])
            data[source + "_index"] = i
    return [Alert(*key[:2], **pairs[key]) for key in sorted(pairs)]
