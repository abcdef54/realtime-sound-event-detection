"""Write two small labeled folders, beeps/train and beeps/test, to try train_waveform.py without your own data.

    python examples/detectors/make_beeps.py
"""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

RATE = 16000

for seed, (name, count) in enumerate([("train", 40), ("test", 12)]):
    random = np.random.default_rng(seed)
    folder = Path("beeps", name)
    folder.mkdir(parents=True)
    for number in range(count):
        audio = random.normal(0, 0.02, 4 * RATE)
        events = []
        if number % 4:  # Every fourth recording has noise only.
            label, pitch = ("low_beep", 600) if number % 2 else ("high_beep", 2400)
            start = round(random.uniform(0.2, 2.6), 2)
            time = np.arange(int(0.8 * RATE)) / RATE
            first = int(start * RATE)
            audio[first:first + len(time)] += random.uniform(0.1, 0.5) * np.sin(2 * np.pi * pitch * time)
            events.append({"hazard": label, "start": start, "end": round(start + 0.8, 2)})
        clip = folder / f"clip_{number:02}.wav"
        sf.write(clip, audio, RATE)
        clip.with_suffix(".json").write_text(json.dumps({"events": events}), encoding="utf-8")
