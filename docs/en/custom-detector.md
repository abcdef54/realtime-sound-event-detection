# Create your own detector

[Tiếng Việt](../vi/custom-detector.md)

Follow this guide to add your own detector to RSED. After you install it, you can use it in the `rsed` commands, in the app and in Python like a built-in detector.

Install RSED first with the [install section](test-on-computer.md#install). Run every command from the root folder of the repository.

## Choose a way

| You have | Way |
|---|---|
| Labeled audio and no model | [A. Train a small model](#a-train-a-small-model) |
| A `.tflite` or `.onnx` file that takes the audio waveform | [B. Package an existing model](#b-package-an-existing-model) |
| A model with its own processing, such as log-mel or PyTorch | [C. Write a detector in Python](#c-write-a-detector-in-python) |

Each kind of detector runs in these places.

| Place | TFLite | ONNX | Python |
|---|---|---|---|
| Audio file, page 3 | Yes | Yes | Yes |
| Score a folder, page 4 | Yes | Yes | Yes |
| Compare, page 7 | Yes | Yes | Yes |
| Microphone of the computer, command `rsed listen` | Yes | Yes | No |
| Microphone of the computer, page 6 | After conversion to INT8 | No | No |
| ESP32 over USB, page 8 | After conversion to INT8 | No | No |
| Microphone on the ESP32, without a computer | No | No | No |

## A. Train a small model

This way uses [`train_waveform.py`](../../examples/detectors/train_waveform.py). The script reads a folder of labeled audio, trains a small network with TensorFlow and writes a ZIP package.

To try the other parts of this guide before you train, use the package [`examples/detectors/beeps.zip`](../../examples/detectors/beeps.zip) and go to [install the package](#install-and-check-the-package).

### Step 1. Install the training tools

Use Linux or WSL 2. This command also downloads TensorFlow and PyTorch, so it needs a few GB of disk space.

```bash
uv sync --locked --python 3.12 --extra desktop --extra export
source .venv/bin/activate
```

### Step 2. Prepare the data

Create the practice dataset. The script writes 40 files to `beeps/train` and 12 files to `beeps/test`. Each file is 4 seconds long. It has the label `low_beep`, the label `high_beep`, or only noise.

```bash
python examples/detectors/make_beeps.py
```

For your own data, follow the [label format page](label-format.md) and these points.

- Keep the training folder and the test folder apart. Put all clips from one recording in the same folder.
- Name each `hazard` after your sound. Each different name becomes a label of the model.
- Add many `{"events": []}` files with background audio from the place of use. Without them the model gives many false alarms.

### Step 3. Train

```bash
python examples/detectors/train_waveform.py beeps/train --id beeps --out beeps.zip
```

```text
224 training windows, 56 check windows
high_beep: found 4/4, false 0/52
low_beep: found 8/8, false 0/48
Saved beeps.zip  106 kB
```

The script keeps one fifth of the files to check the result. For each label, `found` counts the windows with the sound that the model found. `false` counts the false alarms.

TensorFlow also prints some warnings about CUDA. You can ignore them.

| Option | Meaning |
|---|---|
| `--id` | ID of the detector in RSED. Use lowercase letters, digits, `_`, `-` and `.` |
| `--epochs` | Number of training passes. Default 40 |
| `--threshold` | Alert threshold from 0 to 1. Default 0.5. Raise it to get fewer false alarms |

The model uses 1-second windows at 16 kHz. To change the network, edit the function `network` in the script. It is a starting point, not an optimized model. Continue with [install the package](#install-and-check-the-package).

## B. Package an existing model

A package is a ZIP file with `manifest.json` and the model file.

### Requirements for the model

- One input with a fixed size: `[1, samples]` or `[1, samples, 1]`. The input is the waveform of one channel.
- One output `[1, labels]`, in the same order as the labels in the manifest.
- The type is `float32`. TFLite can also use `int8` and `uint8`.

RSED converts each audio sample to `(sample / 32768 - mean) / std`. Train the model with the same conversion. RSED does not add a sigmoid or softmax.

If your model takes log-mel input, use [way C](#c-write-a-detector-in-python).

### Create the package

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

### Fields of `manifest.json`

| Field | Value |
|---|---|
| `manifest_version`, `api_version` | Always `1` |
| `id` | ID for the commands. It starts with a lowercase letter or a digit and has lowercase letters, digits, `_`, `-` and `.`, up to 64 characters. It cannot be the ID of a built-in detector |
| `name`, `version` | Your own name and version |
| `runtime` | `tflite`, `onnx` or `python` |
| `model` | Name of the model file in the package |
| `artifacts` | Every file in the package except `manifest.json`, with its SHA-256 hash |
| `audio` | The sample rate that the model needs, and the number of channels. `channels` is `1` |
| `labels` | Label IDs in the order of the output. Use the same IDs in the [JSON label files](label-format.md) |
| `profiles` | At most one profile. Leave it out if you do not need one |
| `capabilities` | `["window_scores"]` for TFLite and ONNX |
| `windowing.window_frames` | Samples in one window, equal to the input size |
| `windowing.hop_frames` | Samples between two windows. Not greater than `window_frames` |
| `windowing.tail` | What happens at the end of the file: `pad` adds silence, `align_end` moves the last window back, `drop` leaves out the rest |
| `preprocessing` | `type` is `waveform`. `layout` is `NT` for `[1, samples]` or `NTC` for `[1, samples, 1]`. `mean` and `std` default to 0 and 1 |
| `outputs.score_kind` | `probability`, `logit` or `raw` |
| `outputs.thresholds` | One threshold for each label, in the units of the output |

An ONNX package also needs `--extra onnx` in the `uv sync` command. The [package page](detector-packages.md#package-format) has the full description.

## C. Write a detector in Python

Your class receives audio and returns events, with the API in `rsed.sdk`. You choose the Python packages and the processing. This example reports `pulse` at the first loud sample.

### Step 1. Write the detector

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

### Step 2. Create the package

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

### Step 3. Install the package and allow it to run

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

The last command uses the folder from [prepare a test folder](test-on-computer.md#prepare-a-test-folder).

On Windows, use `py -3.12 -m venv .pulse-env` and `.\.pulse-env\Scripts\python.exe`.

After each change of the code, create the package again and remove the old copy with `rsed detectors remove pulse_demo`. Then install it and allow it again. The [Python adapter page](python-adapters.md) describes how to debug and how to process audio in chunks.

## Install and check the package

The other parts use `beeps.zip` as the example. Replace `beeps` with the ID of your detector.

```text
rsed detectors validate beeps.zip
rsed detectors install beeps.zip
rsed detectors beeps --test
```

```text
Valid  beeps
Installed  beeps
Passed  beeps  0.47 ms  RTF 0.0003  peak RSS 46.7 MiB
```

`Passed` means that the detector returns the correct format. It does not say whether the detector is accurate.

To install a new version, run `rsed detectors remove beeps` and install again.

## Use it in the `rsed` commands

Add `--model beeps` to the usual commands.

```text
rsed detect beeps/test/clip_01.wav --model beeps
rsed benchmark run beeps/test --model beeps
```

```text
beeps  4.00 s  1 events
  1.000–2.500s  low_beep
PC  beeps  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
```

The label of `clip_01.wav` is from 1.19 to 1.99 seconds. RSED joins consecutive windows above the threshold into one event, so the detected interval is wider.

The score of 100% only shows that the whole process works. Generated beeps are much easier than real sounds.

To save the result on page 3 or to listen with a microphone, use these commands.

```text
rsed real-life prepare beeps/test/clip_01.wav --parts 1
rsed real-life run clip_01 --model beeps
rsed listen --model beeps --seconds 20
```

## Use it in the app

### Step 1. Install the package

Open `rsed tui --lang en`. Press **2** and then **F7**.

![Dialog to install a detector with the path of beeps.zip](../images/en/custom-install.png)

1. Paste the path of the ZIP file and press **Enter**.

Skip this step if you already installed it with the command.

### Step 2. Select the detector

Move to the row of the detector and press **Enter**.

![Detectors page with beeps selected](../images/en/custom-select.png)

1. ● marks the active detector.
2. This part shows the version, the sample rate and the labels.

### Step 3. Run it on a recording

Press **3**. Press **A** to add a file, select the recording and press **R**.

![Recordings page with one Low beep alert](../images/en/custom-recording.png)

1. The selected recording.
2. **R Run on PC**.
3. The alert of your detector.

### Step 4. Score it

Press **4**, press **D** and choose the test folder. Select your detector and then **Run on PC**. The [test guide](test-on-computer.md#step-7-choose-a-folder-to-score) has a picture for each step.

![Benchmark page with the score of beeps](../images/en/custom-score.png)

1. The test folder.
2. The number of events found, recall, precision and F1.
3. The number of labeled files and the speed.

To compare two versions of your detector, score both on the same folder and follow [compare the scores of a folder](test-on-computer.md#step-14-compare-the-scores-of-a-folder).

## Use it in Python

An installed detector returns the same data types as a built-in one.

```python
from contextlib import closing

from rsed.adapters.external import load_external
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_external("beeps")) as detector:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("beeps/test/clip_01.wav", rate))
	result = detector.predict(Audio(pcm, rate))

for event in result.events:
	print(event.label, event.start_s, event.end_s)
```

```text
low_beep 1.0 2.5
```

## Run it on an ESP32

Only a `float32` TFLite model can become INT8. For `--audio`, use audio like that in the place of use.

```text
rsed detectors convert beeps --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8
```

```text
Largest score difference 0.0039 over 4 windows
Converted  beeps_int8
```

Score the INT8 copy on the PC as above to see whether the conversion lowers the score. Then put it on the board. If an ESP32-S3 N16R8 is blank, install a built-in detector first, because it brings the bootloader.

```text
rsed board install strix_4.0
rsed board install beeps_int8 --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8 --board
```

The PC and the board give the same score for the practice data.

```text
PC  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
ESP32  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
```

The [ESP32 guide](esp32-s3.md#install-an-int8-detector-on-another-board) shows the same steps in the app and lists the boards.

The firmware supports these operators: `FULLY_CONNECTED`, `CONV_2D`, `DEPTHWISE_CONV_2D`, `MAX_POOL_2D`, `AVERAGE_POOL_2D`, `MEAN`, `REDUCE_MAX`, `REDUCE_MIN`, `ADD`, `MUL`, `NEG`, `ABS`, `PAD`, `RESHAPE`, `CONCATENATION`, `QUANTIZE`, `SOFTMAX`, `LOGISTIC`, `RELU`, `RELU6` and `HARD_SWISH`. Page 8 names an operator that is not supported.

## Troubleshooting

| You see | What to do |
|---|---|
| `SHA-256 mismatch` | The model file changed after you created the manifest. Create the package again |
| `Missing or undeclared artifacts` | The package has a file that `artifacts` does not list, such as `__pycache__`. Create the package again |
| `Probability outside [0, 1]` | The output has no sigmoid. Add one to the model, or change `score_kind` to `logit` and set new thresholds |
| `Install ONNX Runtime with the onnx extra` | Install again with `--extra onnx` |
| `Unknown annotation class` | A label file uses an ID that is not in the `labels` of the detector |
| `This detector cannot stream live audio` on page 6 | Convert the TFLite model to INT8, or use `rsed listen` |
| The detector alerts all the time | Raise `thresholds`, or add background audio to the training data |

## What was tested

The commands and code on this page ran on WSL 2 on 19 December 2026. The live example used a simulated microphone. `beeps_int8` ran on one ESP32-S3 N16R8. The `uv sync` command in step 1 of way A was only checked with `--dry-run`. The Windows commands were not run again.
