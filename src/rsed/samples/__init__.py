"""Short audio examples shipped with RSED."""

from pathlib import Path

SAMPLES = {name: Path(__file__).with_name(f"{name}.mp3") for name in ("glass_break", "dog_bark", "alarm")}
