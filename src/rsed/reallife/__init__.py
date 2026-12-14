"""Real-world recordings (a rsed.recordings store): run a frozen detector over them, evaluate the alerts.

    store = RecordingStore.named("real_life")
    slug = store.prepare(Path("data/real_life/clip.wav"))
    run(store, slug, Detector.load(bundle_path("strix_4.0")), "strix_4.0")
    evaluate(store, "strix_4.0")
"""
from .evaluate import evaluate
from .run import run

__all__ = ["evaluate", "run"]
