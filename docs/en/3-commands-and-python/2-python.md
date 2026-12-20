# Use RSED from Python

[Documentation](../README.md) › Part 3. Commands and Python › Page 2 of 2 · [Tiếng Việt](../../vi/3-commands-and-python/2-python.md)

Save each example as a `.py` file and run it with `python` in the activated environment.

The examples use the folder `sounds` from [Get your first alert](../1-get-started/3-first-detection.md#step-6-prepare-a-test-folder).

## Step 1. Run a detector on a file

```python
from contextlib import closing

from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_builtin("strix_4.0")) as detector:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("sounds/glass_break.mp3", rate))
	result = detector.predict(Audio(pcm, rate))

for event in result.events:
	print(event.profile, event.label, event.alert_s)
```

```text
home glass_break 6.0
hospital glass_break 6.0
```

`load_audio` converts the file to mono at the sample rate of the detector. `alert_s` is the second when the alert appears. `start_s` and `end_s` are the limits of the event.

## Step 2. Process audio in chunks

Use this when your program receives audio continuously. This example sends chunks of half a second.

```python
from contextlib import closing

from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.sdk import Audio

with closing(load_builtin("strix_4.0")) as detector, closing(detector.open_stream()) as stream:
	rate = detector.info.audio.sample_rate
	pcm = to_int16(load_audio("sounds/glass_break.mp3", rate))
	for start in range(0, len(pcm), rate // 2):
		update = stream.push(Audio(pcm[start:start + rate // 2], rate))
		for window in update.windows:
			if window.onset:
				print(window.profile, f"{window.end_s:.0f} s", window.fired)
	stream.finish()
```

```text
home 6 s ('glass_break',)
hospital 6 s ('glass_break',)
```

`window.onset` is `True` when a new alert starts. `window.fired` contains the sounds that alert now.

## Step 3. Score a folder

```python
from pathlib import Path

from rsed.recordings import RecordingStore
from rsed.recordings.benchmarks import METRICS, unpack
from rsed.recordings.dataset import scan
from rsed.recordings.dataset_runs import run_dataset

store = RecordingStore.named("trial")
dataset = scan(Path("sounds"))[0]
run = run_dataset(store, dataset, "strix_4.0")
for profile, score in unpack(run.benchmark)[METRICS[0]].items():
	print(profile, f"{score.hits}/{score.events}", score.precision, f"{run.rate(profile):.1f} alerts per hour")
```

```text
home 1/1 1.0 480.0 alerts per hour
hospital 1/1 1.0 600.0 alerts per hour
```

The result is in the workspace `trial`. To see it in the app, run `rsed tui --store trial`.

## Step 4. Listen with a microphone

```python
from threading import Event

from rsed.reallife import live
from rsed.reallife.microphone import microphones
from rsed.recordings import RecordingStore

stop, new = Event(), live.NewSounds()

def update(seconds, peak, windows):
	for window in windows:
		if sounds := new(window, "home"):
			print(f"{window.end:.0f} s", ", ".join(sounds))
	if seconds >= 20:
		stop.set()
	return []

mic = microphones()[0]
live.record(RecordingStore.named(), "strix_4.0", mic, stop, Event(), update, print, keep="none")
```

The program listens for 20 seconds and prints each new sound. `keep="none"` means that it saves no audio.

`rsed.sdk` is the stable part of the API. Other modules, such as `rsed.reallife`, can change between versions. To create your own detector, read the [custom detector guide](../5-custom-detectors/1-choose-a-way.md). The [SDK page](../7-development/2-python-sdk.md) describes all data types.

## Change the profile without a new run

After you run `glass_break` on the page [Use the commands](1-command-line.md), you can change the profile without processing the audio again.

```python
import numpy as np
from rsed.detector import Detector, bundle_path
from rsed.recordings import RecordingStore

detector = Detector.load(bundle_path("strix_4.0"))
with np.load(RecordingStore.named().features_file("glass_break", "strix_4.0")) as cache:
	features = detector.features(cache["main"], cache["extra"])

for profile in ("home", "hospital"):
	decisions = detector.run(features, profile)
	print(profile, decisions.onset.sum(), "alerts")
```

---

**Previous:** [Use the commands](1-command-line.md) · **Next:** [Prepare the ESP32-S3](../4-esp32/1-prepare-the-board.md)
