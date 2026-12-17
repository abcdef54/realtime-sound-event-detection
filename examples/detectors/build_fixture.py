"""Regenerate the package manifest, synthetic PCM and independent interval annotations."""
from hashlib import sha256
import json
from pathlib import Path
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent


def save(path, data):
    (ROOT / path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main():
    labels = ["tone_500", "tone_1000"]
    digest = sha256((ROOT / "tone_pair/adapter.py").read_bytes()).hexdigest()
    save("tone_pair/manifest.json", dict(
        manifest_version=1, api_version=1, id="tone_pair", name="Tone pair", version="1.0",
        runtime="python", model="adapter.py", artifacts={"adapter.py": digest},
        audio=dict(sample_rate=8000, channels=1), labels=labels, profiles=["bench"],
        preprocessing={"type": "none"}, outputs=dict(type="window_scores", score_kind="amplitude"),
        windowing=dict(window_frames=2000, hop_frames=2000, tail="drop"),
        capabilities=["window_scores", "evidence"]))
    samples = np.zeros(64000, dtype="<i2")
    truth, events = [], []
    for i, (hz, label) in enumerate(zip((500, 1000), labels), 1):
        samples[i*8000:(i+1)*8000] = np.rint(24000*np.sin(2*np.pi*hz*np.arange(8000)/32000))
        truth.append(dict(hazard=label, start=i/4, end=(i+1)/4))
        events.append(dict(label=label, start_s=i/4, end_s=(i+1)/4, alert_s=(i+1)/4, profile="bench"))
    with wave.open(str(ROOT / "fixtures/tones.wav"), "wb") as file:
        file.setparams((1, 2, 32000, 0, "NONE", ""))
        file.writeframes(samples.tobytes())
    save("fixtures/labels.json", dict(slug="tones", events=truth))
    save("fixtures/expected.json", dict(
        result_version=1, time_unit="seconds", recording=dict(id="tones", duration_s=2),
        detector=dict(id="tone_reference", version="1", fingerprint=sha256(samples.tobytes()).hexdigest()),
        runtime="signal generator", hardware="CPU", classes=labels, profiles=["bench"],
        score_kind="amplitude", events=events))


if __name__ == "__main__":
    main()
