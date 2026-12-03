"""Recordings prepared for listening: the store (audio, display parts, labels, detector runs) and the detector-run
document the review app reads. Used by the real-life recordings (rsed.reallife), the dataset false alarms cut for
listening (rsed.build.false_alarms) and the review apps (rsed.review)."""
from .document import episodes, model_document
from .store import SR, SLUG, RecordingStore, write_json

__all__ = ["SLUG", "SR", "RecordingStore", "episodes", "model_document", "write_json"]
