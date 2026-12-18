"""Install bundled examples into a workspace without replacing edited labels."""
from functools import cache
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "resources"
SAMPLES = {name: ROOT / "samples" / f"{name}.mp3" for name in ("glass_break", "dog_bark", "alarm")}


@cache
def catalog():
    """Describe bundled media without preparing a recording or starting a detector."""
    import soundfile as sf
    rows = []
    for name, path in SAMPLES.items():
        label = json.loads((ROOT / "annotations" / f"{name}.json").read_text(encoding="utf-8"))
        event = label["events"][0]
        rows.append((name, path.name, sf.info(path).duration, event["start"], event["end"]))
    return tuple(rows)


def prepare_sample(store, name: str, *, parts=1):
    from ..recordings import write_json
    from ..recordings.media import import_media

    slug = import_media(store, SAMPLES[name], unique=True, parts=parts)
    label = store.labels / f"{slug}.json"
    if not label.exists():
        doc = json.loads((ROOT / "annotations" / f"{name}.json").read_text(encoding="utf-8"))
        write_json(label, dict(doc, slug=slug, source="sample"))
    return slug
