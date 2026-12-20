# Find the thresholds for your own place

[Documentation](../README.md) › Part 7. Development › Page 10 of 10 · [Tiếng Việt](../../vi/7-development/10-tune-thresholds.md)

Run the threshold search of RSED on recordings of your own place. The result is a copy of Strix 4.0 with new thresholds. The network and the heads do not change. [The two profiles and their tuning](../8-how-it-works/2-profiles-and-tuning.md) explains why the thresholds depend on the place.

You need RSED with the profile `desktop` and some Python.

## Step 1. Record the normal sound of the place

Record at least 24 hours with the microphone that you will use later. Save the audio as WAV, FLAC or MP3 files of up to one hour each, in one folder.

Listen to the suspicious parts and remove each file with a real event, such as a scream or a siren. The search treats every alert as a false positive, so a real event makes the thresholds too high.

**Do not use a short recording.** The limit is 0.0625 false positives per hour for each sound and each rule, which is one in 16 hours. With less audio, the search sets each threshold just above the highest score that it heard. In a test with 20 quiet minutes, the threshold of a scream fell from 0.97 to 0.07. Such a detector gives false alerts as soon as the place gets louder.

## Step 2. Find the thresholds

Save this script as `tune.py`. Change `PROFILE` to `hospital` to start from the profile for crowded places.

```python
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from rsed.adapters.features import int8_stream
from rsed.audio import find_audio_files, load_audio, tile_starts, to_int16
from rsed.detector import Detector, bundle_path
from rsed.detector.calibration import calibrate

MODEL, PROFILE, RATE = "strix_4.0", "home", 32000
detector = Detector.load(bundle_path(MODEL))
spec, site = detector.spec, detector.site(PROFILE)
window, hop = int(spec.window_seconds * RATE), int(spec.hop_seconds * RATE)

main, extra, row, hours = [], [], [], 0.0
for number, path in enumerate(find_audio_files(sys.argv[1])):
	pcm = to_int16(load_audio(path, RATE))
	a, b = int8_stream(detector, pcm, tile_starts(len(pcm), window, hop))
	main.append(a)
	extra.append(b)
	row.append(np.full(len(a), number))
	hours += len(pcm) / RATE / 3600
features = detector.features(np.concatenate(main), np.concatenate(extra), np.concatenate(row))

scores = detector.scores(features, site)
thresholds = {}
for column, key in enumerate(detector.keys):
	thresholds[key] = calibrate(scores[:, column], features.row, hours, spec.budget_per_hour, spec.rule(key))
tuned = replace(site, thresholds=thresholds)

for name, profile in ("before", site), ("after", tuned):
	print(f"{name:6} {detector.run(features, profile).onset.sum()} alerts in {hours:.2f} hours")
for key in detector.keys:
	print(f"{key:12} {site.thresholds[key][0]:.4f} -> {thresholds[key][0]:.4f}   {site.thresholds[key][1]:.2f} -> {thresholds[key][1]:.2f}")

folder = Path("strix_my_place")
shutil.copytree(bundle_path(MODEL), folder)
replace(spec, name="Strix 4.0 my place", sites={**spec.sites, PROFILE: tuned}).save(folder)
```

Run it with your folder in the activated environment. A recording of 24 hours takes about 25 minutes on the test computer. If the folder `strix_my_place` already exists, the script stops at the end without saving, so remove or rename that folder first.

```text
python tune.py my-place
```

This is the output for 24 hours from the home in the SINS dataset, on the day after the one that Strix 4.0 was tuned on. These files have a constant offset that a normal microphone does not have, so the test removed it first.

```text
before 47 alerts in 23.97 hours
after  19 alerts in 23.97 hours
explosion    0.5000 -> 0.2340   -4.56 -> -5.31
glass_break  0.9206 -> 0.8951   8.39 -> 5.66
scream       0.9685 -> 0.9956   8.08 -> 13.28
alarm        0.9942 -> 0.9974   17.78 -> 20.69
baby_cry     0.9217 -> 0.9346   7.48 -> 7.59
siren        0.9899 -> 0.9991   8.93 -> 20.22
dog_bark     0.9749 -> 0.8417   13.71 -> 9.78
adult_cry    0.9821 -> 0.9902   12.08 -> 9.98
```

The first column of numbers is the threshold of the k-of-n rule, and the second one is the threshold of the accumulation rule. The value `inf` turns the accumulation rule off for that sound.

The functions `one_window_threshold`, `primary_threshold`, `fallback_threshold` and `calibrate` in [`calibration.py`](../../../src/rsed/detector/calibration.py) do the search. The script does not change the early alerts, the shift of each sound or the two base levels of explosion and fireworks. In 24 hours, each of the two rules can give one alert for each of the eight sounds, which makes 16. The other three alerts in this test are early alerts for a scream.

To accept more or fewer false positives, replace `spec.budget_per_hour` in the script with your own limit.

## Step 3. Check the new detector

Higher thresholds miss more events. Lower thresholds give more false alerts. Try the new detector on recordings that contain real events, and on normal audio that you did not use in step 2.

```python
from rsed.adapters.builtin import BuiltinDetector
from rsed.audio import load_audio, to_int16
from rsed.detector import Detector
from rsed.sdk import Audio

detector = BuiltinDetector(Detector.load("strix_my_place"))
pcm = to_int16(load_audio("recording.wav", 32000))
for event in detector.predict(Audio(pcm, 32000)).events:
	print(event.profile, event.label, event.alert_s)
```

## Step 4. Use it in the app or on the board

The app lists the detectors that are inside RSED. With an installation from the source code, copy the folder there and open the app again.

```bash
cp -r strix_my_place src/rsed/resources/detectors/
rsed detectors strix_my_place
```

The app has no compiled firmware for your copy, so the board needs a build with ESP-IDF. Create the header with the new thresholds:

```bash
rsed build c-header strix_my_place
```

Then follow [Regenerate the reference build](6-firmware.md#regenerate-the-reference-build) with `strix_my_place` in place of `strix_4.0` and `strix_4_0`.

---

**Previous:** [Faster INT8 models on x86](9-int8-on-x86.md) · **Next:** [From sound to alert](../8-how-it-works/1-architecture.md)
