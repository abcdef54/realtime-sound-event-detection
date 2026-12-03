"""Frozen hazard detectors: spec bundles and the runtime (PC side of what the ESP32 runs).

    from rsed.detector import Detector, bundle_path
    det = Detector.load(bundle_path("strix_3.2"))
    f = det.features(int8_main, int8_extra)            # one stream of windows in time order
    d = det.run(f, "hospital")                         # Decisions: scores, primary, fired, onset
"""
from pathlib import Path

from .decision import EvidenceFallback, HazardRule, KofN, Relabel, episode_starts
from .detector import Decisions, Detector
from .features import FeatureLayout, Features
from .sources import SOURCES, ScoreSource
from .spec import DetectorSpec, HazardSpec, Site

BUNDLES = Path(__file__).resolve().parents[1] / "metadata" / "detectors"


def bundle_path(name: str) -> Path:
    """Directory of a detector bundle shipped with the package (e.g. "strix_3.2")."""
    path = BUNDLES / name
    if not (path / "spec.json").exists():
        have = sorted(p.name for p in BUNDLES.iterdir() if (p / "spec.json").exists()) if BUNDLES.exists() else []
        raise FileNotFoundError(f"no detector bundle '{name}' (have: {', '.join(have) or 'none'})")
    return path


__all__ = ["BUNDLES", "SOURCES", "Decisions", "Detector", "DetectorSpec", "EvidenceFallback", "FeatureLayout",
           "Features", "HazardRule", "HazardSpec", "KofN", "Relabel", "ScoreSource", "Site", "bundle_path",
           "episode_starts"]
