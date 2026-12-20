# Install and use your detector

[Documentation](../README.md) › Part 5. Custom detectors › Page 5 of 6 · [Tiếng Việt](../../vi/5-custom-detectors/5-install-and-use.md)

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

![Dialog to install a detector with the path of beeps.zip](../../images/en/custom-install.png)

1. Paste the path of the ZIP file and press **Enter**.

Skip this step if you already installed it with the command.

### Step 2. Select the detector

Move to the row of the detector and press **Enter**.

![Detectors page with beeps selected](../../images/en/custom-select.png)

1. ● marks the active detector.
2. This part shows the version, the sample rate and the labels.

### Step 3. Run it on a recording

Press **3**. Press **A** to add a file, select the recording and press **R**.

![Recordings page with one Low beep alert](../../images/en/custom-recording.png)

1. The selected recording.
2. **R Run on PC**.
3. The alert of your detector.

### Step 4. Score it

Press **4**, press **D** and choose the test folder. Select your detector and then **Run on PC**. The page [Score a folder of audio](../2-app/3-score-a-folder.md#step-1-choose-a-folder-to-score) has a picture for each step.

![Benchmark page with the score of beeps](../../images/en/custom-score.png)

1. The test folder.
2. The number of events found, recall, precision and F1.
3. The number of labeled files and the speed.

To compare two versions of your detector, score both on the same folder and follow [compare the scores of a folder](../2-app/4-compare-detectors.md#step-4-compare-the-scores-of-a-folder).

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

## More about packages in the app

1. [Install Desktop](../1-get-started/2-installation.md), open `rsed tui` and press **2** for **Detectors**.
2. Press **F7**. Paste a ZIP or folder path and press **Enter**, or press **↓** to browse. **Enter** opens a folder and **Backspace** goes up one level.
3. For a ZIP, select it with **Space** or a click and press **Ctrl+Enter** or **Install selected ZIP**. For a folder, open the directory containing `manifest.json` and choose **Install this folder**.
4. Highlight the installed detector and press **Enter**. If it says **Inspection only**, the package is installed but cannot run. Press **Enter** to see why.
5. Press **3**, select a recording and press **R**. Select an alert to inspect it. **W** opens web review and **X** exports CSV.

Use **F6** for a batch. **F5** refreshes the detector list after external changes. **F8** asks before removing an installed copy. Saved results remain under **Recordings → K**.

Waveform packages process recordings on the PC. Use [page 8](../6-reference/1-app-pages-and-keys.md#keys-on-every-page) for INT8 conversion and page 4 for hardware testing with [Waveform v1](../7-development/7-waveform-firmware.md). Live audio requires streaming support, and ESP32 replay requires matching firmware.

## Score saved runs

On page **4**, press **E** and then **Enter** for scores by sound. A recording needs at least one labeled event other than `other`. Every such label must belong to the selected detector. Compare runs on the same recordings using the same [interval matching rules](../6-reference/5-result-files.md#how-scoring-works).

---

**Previous:** [Write a detector in Python](4-python-detector.md) · **Next:** [Run your detector on an ESP32](6-run-on-esp32.md)
