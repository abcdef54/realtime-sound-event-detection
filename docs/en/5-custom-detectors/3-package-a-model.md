# Package an existing model

[Documentation](../README.md) › Part 5. Custom detectors › Page 3 of 6 · [Tiếng Việt](../../vi/5-custom-detectors/3-package-a-model.md)

Use this way if you have a `.tflite` or `.onnx` file that takes the audio waveform.

A package is a ZIP file with `manifest.json` and the model file.

## Requirements for the model

- One input with a fixed size: `[1, samples]` or `[1, samples, 1]`. The input is the waveform of one channel.
- One output `[1, labels]`, in the same order as the labels in the manifest.
- The type is `float32`. TFLite can also use `int8` and `uint8`.

RSED converts each audio sample to `(sample / 32768 - mean) / std`. Train the model with the same conversion. RSED does not add a sigmoid or softmax.

If your model takes log-mel input, use [a Python detector](4-python-detector.md).

## Create the package

Save this code as `make_package.py` beside your `model.tflite`. Change the values to match your model and run `python make_package.py`.

```python
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

data = Path("model.tflite").read_bytes()
manifest = {
	"manifest_version": 1,
	"api_version": 1,
	"id": "my_detector",
	"name": "My detector",
	"version": "1.0",
	"runtime": "tflite",
	"model": "model.tflite",
	"artifacts": {"model.tflite": hashlib.sha256(data).hexdigest()},
	"audio": {"sample_rate": 16000, "channels": 1},
	"labels": ["high_beep", "low_beep"],
	"profiles": ["home"],
	"capabilities": ["window_scores"],
	"windowing": {"window_frames": 16000, "hop_frames": 8000, "tail": "pad"},
	"preprocessing": {"type": "waveform", "layout": "NT"},
	"outputs": {"type": "window_scores", "score_kind": "probability", "thresholds": [0.5, 0.5]},
}
with ZipFile("my_detector.zip", "w") as package:
	package.writestr("manifest.json", json.dumps(manifest, indent=2))
	package.writestr("model.tflite", data)
```

If you do not have a `model.tflite` yet, take the one inside `beeps.zip` for a trial.

The reference page describes [every field of `manifest.json`](../6-reference/6-detector-packages.md#fields-of-manifestjson). Continue with [Install and use your detector](5-install-and-use.md).

---

**Previous:** [Train a small model](2-train-a-model.md) · **Next:** [Write a detector in Python](4-python-detector.md)
