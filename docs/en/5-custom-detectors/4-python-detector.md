# Write a detector in Python

[Documentation](../README.md) › Part 5. Custom detectors › Page 4 of 6 · [Tiếng Việt](../../vi/5-custom-detectors/4-python-detector.md)

Your class receives audio and returns events, with the API in `rsed.sdk`. You choose the Python packages and the processing. This example reports `pulse` at the first loud sample.

## Step 1. Write the detector

Create the folder `pulse_demo` and save this code as `pulse_demo/adapter.py`.

```python
import numpy as np
from rsed.sdk import Detection, Prediction, check_cancelled


class Pulse:
	def __init__(self, info):
		self.info = info

	def predict(self, audio, *, cancel=None):
		if audio.format != self.info.audio:
			raise ValueError("Wrong audio format")
		check_cancelled(cancel)
		loud = np.flatnonzero(np.abs(audio.samples[:, 0].astype(float)) > 20000)
		if not len(loud):
			return Prediction()
		first, rate = int(loud[0]), audio.sample_rate
		return Prediction((Detection("pulse", first / rate, (first + 1) / rate),))

	def close(self):
		pass


def build(info):
	return Pulse(info)
```

- `build(info)` creates the detector. Load the weights of your model in `__init__`, with paths that start at `Path(__file__).parent`.
- `predict` receives `audio.samples` as 16-bit integers with the shape `(samples, 1)`, at the sample rate that you declare. It must raise an error when the audio format differs from the declared one.
- `Detection(label, start, end)` uses seconds from the beginning of the file. The end cannot be after the end of the file.
- `close` releases resources. RSED can call it more than once.

## Step 2. Create the package

Save this code as `make_python_package.py` **beside** the folder `pulse_demo` and run it. For a model with weights, add the name of the weight file to `files`.

```python
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

folder = Path("pulse_demo")
files = ["adapter.py"]
manifest = {
	"manifest_version": 1,
	"api_version": 1,
	"id": "pulse_demo",
	"name": "Pulse",
	"version": "1.0",
	"runtime": "python",
	"model": "adapter.py",
	"artifacts": {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in files},
	"audio": {"sample_rate": 8000, "channels": 1},
	"labels": ["pulse"],
	"preprocessing": {"type": "none"},
	"outputs": {"type": "events", "score_kind": "raw"},
	"capabilities": [],
}
with ZipFile("pulse_demo.zip", "w") as package:
	package.writestr("manifest.json", json.dumps(manifest, indent=2))
	for name in files:
		package.write(folder / name, name)
```

## Step 3. Install the package and allow it to run

> **Warning**
> A Python detector runs with the permissions of your account. Read the code before you allow it, especially code from other people.

RSED runs this code in its own Python environment. Create the environment and install the packages that your code needs.

```bash
python3 -m venv .pulse-env
.pulse-env/bin/python -m pip install numpy
rsed detectors install pulse_demo.zip
rsed detectors pulse_demo --trust-python .pulse-env/bin/python
rsed detectors pulse_demo --test
rsed detect sounds/glass_break.mp3 --model pulse_demo
```

The last command uses the folder from [prepare a test folder](../1-get-started/3-first-detection.md#step-6-prepare-a-test-folder).

On Windows, use `py -3.12 -m venv .pulse-env` and `.\.pulse-env\Scripts\python.exe`.

After each change of the code, create the package again and remove the old copy with `rsed detectors remove pulse_demo`. Then install it and allow it again. The [Python adapter page](../7-development/3-python-adapters.md) describes how to debug and how to process audio in chunks.

---

**Previous:** [Package an existing model](3-package-a-model.md) · **Next:** [Install and use your detector](5-install-and-use.md)
