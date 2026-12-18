"""Frozen hazard detectors: spec bundles and the runtime (PC side of what the ESP32 runs).

    from rsed.detector import Detector, bundle_path
    det = Detector.load(bundle_path("strix_4.0"))
    f = det.features(int8_main, int8_extra)            # one stream of windows in time order
    d = det.run(f, "hospital")                         # Decisions: scores, primary, fired, onset
"""
from pathlib import Path

from .decision import EvidenceFallback, HazardRule, KofN, Relabel, episode_starts
from .detector import Decisions, Detector
from .features import FeatureLayout, Features
from .sources import SOURCES, ScoreSource
from .spec import DetectorSpec, HazardSpec, Site

DEFAULT_BUNDLE = "strix_4.0"
BUNDLES = Path(__file__).resolve().parents[1] / "resources" / "detectors"


def bundle_names() -> list[str]:
    """Detector bundles shipped with the package."""
    return sorted(p.parent.name for p in BUNDLES.glob("*/spec.json"))


def bundle_path(name: str) -> Path:
    """Directory of a detector bundle shipped with the package (e.g. "strix_4.0")."""
    path = BUNDLES / name
    if name not in bundle_names():
        raise FileNotFoundError(f"no detector bundle '{name}' (have: {', '.join(bundle_names()) or 'none'})")
    return path


__all__ = ["DEFAULT_BUNDLE", "BUNDLES", "SOURCES", "Decisions", "Detector", "DetectorSpec", "EvidenceFallback", "FeatureLayout",
           "Features", "HazardRule", "HazardSpec", "KofN", "Relabel", "ScoreSource", "Site", "bundle_names", "bundle_path",
           "episode_starts"]
