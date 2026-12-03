"""Real-world recordings: prepare them, run a frozen detector over them, review and evaluate the alerts.

    store = RecordingStore.named("real_life")
    slug = store.prepare(Path("data/real_life/clip.wav"))
    run(store, slug, Detector.load(bundle_path("strix_3.2")), "strix_3.2")
    evaluate(store, "strix_3.2")
"""
from .evaluate import evaluate
from .run import episodes, model_document, run
from .store import RecordingStore

__all__ = ["RecordingStore", "episodes", "evaluate", "model_document", "run"]
