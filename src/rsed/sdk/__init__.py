"""Experimental in-memory detector API. See docs/detector-api.md."""
from .audio import Audio, AudioFormat, TailPolicy, Windowing
from .contracts import (
    Cancellation, Capability, Detection, Detector, DetectorInfo, Prediction, Stream,
    StreamingDetector, WindowScores, check_cancelled, predict_once, validate_prediction,
)

__all__ = [
    "Audio", "AudioFormat", "Cancellation", "Capability", "Detection", "Detector",
    "DetectorInfo", "Prediction", "Stream", "StreamingDetector", "TailPolicy",
    "WindowScores", "Windowing", "check_cancelled", "predict_once", "validate_prediction",
]
