"""Listening set for the "Women in danger" class of the Audio Signal Dataset for Danger Detection of Women and
Children (Aziz et al., Mendeley Data 2023, doi 10.17632/gfvsdtnf3v.1, CC BY 4.0): does it contain adult crying?

The dataset ships 1 s clips (40 kHz mono): every original 1 s segment of a recording ("<rec>_<seg>.wav") plus three
augmented copies (_left, _right, _patch). Here the original segments of each recording are put back in order
(one file per recording, 32 kHz) and the FP32 MN04 AudioSet tagger's top classes are listed to help the review.

    PYTHONPATH=src .venv/bin/python scripts/label_review/dwc_women_samples.py
    python3 scripts/label_review/review_server.py results/hazard_review/dwc_women --port 8768
"""
import io
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
import torch

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / "data/Audio Signal Dataset for Danger Detection of Women and Children.zip"
OUT = ROOT / "results/hazard_review/dwc_women"
OPTIONS = ["adult_cry", "scream", "speech_distress", "not_crying", "unsure"]


def main():
    sys.path.insert(0, str(ROOT / "src"))
    from rsed.labels import audioset_names
    from rsed.models import EfficientATExtractor
    names = audioset_names()
    net = EfficientATExtractor.from_pretrained("mn04", device="cpu")
    z = zipfile.ZipFile(ZIP)
    recs = defaultdict(list)
    for m in z.namelist():
        hit = re.search(r"/(train|test)/Women/(.+)_(\d+)\.wav$", m)
        if hit:  # original segments only (augmented copies end in _left/_right/_patch)
            recs[hit.group(2)].append((int(hit.group(3)), hit.group(1), m))
    (OUT / "audio").mkdir(parents=True, exist_ok=True)
    items = []
    for rec, segs in sorted(recs.items(), key=lambda kv: kv[0]):
        segs.sort()
        y = np.concatenate([sf.read(io.BytesIO(z.read(m)), dtype="float32")[0] for _, _, m in segs])
        y = soxr.resample(y, 40000, 32000, quality="HQ").astype(np.float32)
        name = re.sub(r"[^A-Za-z0-9_-]", "_", rec)
        sf.write(OUT / "audio" / f"{name}.wav", y, 32000)
        win = [y[s:s + 64000] for s in range(0, max(1, len(y) - 64000 + 1), 32000)] or [np.pad(y, (0, 64000 - len(y)))]
        win = [np.pad(w, (0, 64000 - len(w))) for w in win]
        p = torch.sigmoid(net(torch.from_numpy(np.stack(win)))["logits"]).numpy().max(0)
        top = np.argsort(-p)[:5]
        items.append({"id": name, "audio": f"{name}.wav", "split": sorted({s for _, s, _ in segs}),
                      "title": f"recording {rec} · {len(segs)} s · {'/'.join(sorted({s for _, s, _ in segs}))}",
                      "suggested": "", "labels": [f"{names[i]} {p[i]:.2f}" for i in top], "tags": [],
                      "description": f"Crying, sobbing {p[22]:.2f} · Whimper {p[24]:.2f} · Wail, moan {p[25]:.2f} · "
                                     f"Screaming {p[14]:.2f} · Speech {p[0]:.2f} · Music {p[137]:.2f}"})
    (OUT / "items.json").write_text(json.dumps({"title": "Women in danger: có tiếng người lớn khóc không?",
                                                "options": OPTIONS, "items": items}, indent=1, ensure_ascii=False))
    print(f"{len(items)} recordings, {sum(len(v) for v in recs.values())} s -> {OUT}")


if __name__ == "__main__":
    main()
