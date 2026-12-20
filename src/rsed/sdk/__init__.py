"""In-memory detector API. See docs/en/7-development/2-python-sdk.md."""
from .audio import Audio, AudioFormat, TailPolicy, Windowing
from .contracts import (
    Cancellation, Capability, Detection, Detector, DetectorInfo, Prediction, Stream,
    StreamingDetector, WindowScores, check_cancelled, predict_once, validate_prediction,
)

from .testing import check_detector

__all__ = [
    "Audio", "AudioFormat", "Cancellation", "Capability", "Detection", "Detector",
    "DetectorInfo", "Prediction", "Stream", "StreamingDetector", "TailPolicy",
    "WindowScores", "Windowing", "check_cancelled", "check_detector", "predict_once", "validate_prediction",
]
