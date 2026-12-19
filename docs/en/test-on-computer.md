# Test a detector on your computer

[Tiếng Việt](../vi/test-on-computer.md)

Follow this guide to run a sound detector on your computer, check its results and score it on your own audio. You do not need an ESP32.

There are three ways to work. All three use the same detector and give the same results.

| Way | Use it when |
|---|---|
| [A. Use the app](#a-use-the-app) | You want to see, hear and compare results on the screen |
| [B. Use the `rsed` commands](#b-use-the-rsed-commands) | You want to run many files or write a script |
| [C. Use the Python API](#c-use-the-python-api) | You want to call the detector from your own program |

To run a detector on a board, read the [ESP32-S3 guide](esp32-s3.md). To understand the code, read the [source code structure](source-structure.md).

## Install

The detectors are part of the repository. You do not need a GPU.

### Windows 10 and 11

1. Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Install [MSYS2](https://www.msys2.org/). Open **MSYS2 UCRT64** and run `pacman -S mingw-w64-ucrt-x86_64-gcc`.
3. To play audio and use a microphone, install [FFmpeg](https://ffmpeg.org/download.html). Add the folder with `ffmpeg.exe`, `ffprobe.exe` and `ffplay.exe` to PATH.
4. Open PowerShell and run these commands.

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks `Activate.ps1`, skip that line. Type `.\.venv\Scripts\rsed.exe` instead of `rsed` in every command below.

### Linux and WSL 2

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. On Ubuntu, run `sudo apt install git build-essential ffmpeg`.
3. Run these commands.

```bash
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
```

### Check the installation

Run the detector on the bundled 10-second sample of breaking glass.

```text
rsed detect --sample glass_break
```

You should see one glass alert at 6 seconds for each profile. The time and the memory on the first line differ between computers.

```text
181.6 ms  ·  RTF 0.018  ·  RSS 50.7 MiB
Strix 4.0 (int8)  10.00 s
home  1 alert(s)
  6.00 s  glass_break
hospital  1 alert(s)
  6.00 s  glass_break
```

`home` is for a quiet place. `hospital` is for a crowded place. Both profiles use the same network and have different alert thresholds. RTF is the processing time divided by the length of the audio. An RTF below 1 means that the computer is faster than real time.

### Prepare a test folder

The steps below use a folder named `sounds` with the three bundled samples. Do exactly this to get the same results as this guide.

1. In the root folder of the repository, create the folder and copy the samples.

Linux and WSL 2:

```bash
mkdir sounds
cp src/rsed/resources/samples/*.mp3 sounds/
```

Windows PowerShell:

```powershell
mkdir sounds
copy src\rsed\resources\samples\*.mp3 sounds
```

2. Create the file `sounds/glass_break.json` with this content. `start` and `end` are in seconds.

```json
{"events": [{"hazard": "glass_break", "start": 4.5, "end": 7}]}
```

To test your own audio, add files to this folder. To score a file, create a JSON label file with the same name beside it, like `glass_break.json` and `glass_break.mp3`.

- `hazard` is the ID of the sound.
- `start` and `end` are the seconds where the sound starts and ends, from the beginning of the file.
- For a file with no sound that needs an alert, write `{"events": []}`.

The [label format page](label-format.md) has every rule, four ways to create label files and a table of errors.

You can use the labels `explosion`, `glass_break`, `scream`, `alarm`, `baby_cry`, `siren`, `dog_bark` and `adult_cry`. A file without labels also runs, but it only gives the number of alerts.

## A. Use the app

Open the app with this command.

```text
rsed tui --lang en
```

In each picture, the numbers in red circles match the numbers in the explanation. The pictures use a simulated microphone. You can press the key shown on a button or click it.

### Step 1. Look at the home page

![Home page with the page bar, the Run sample button and the Doctor button](../images/en/home.png)

1. The eight pages of the app. Press **1** to **8** to switch.
2. **S Run sample** runs the detector on the glass sample.
3. **Ctrl+R Doctor** tests the main functions of the app.
4. The last line always shows the keys for the current page.

### Step 2. Check the app

Press **Ctrl+R** and wait a few seconds.

![Doctor results with a check mark on each line](../images/en/doctor.png)

1. ✓ means passed. ✗ means failed. The ESP32 line shows ○ when no board is connected.
2. Press **Esc** to close.

### Step 3. Choose a detector

Press **2**. Move to a row with the arrow keys and press **Enter**.

![Detectors page with the eight built-in detectors](../images/en/detectors.png)

1. Page **2 Detectors**.
2. ● marks the active detector. The default is `strix_4.0`.
3. This part lists the sounds that the detector recognizes.

### Step 4. Run the bundled sample

Press **1** and then **S**. When it finishes, press **3** to open **Recordings**.

![Recordings page after the glass sample ran](../images/en/sample-result.png)

1. The selected recording. ✓ in the **PC** column means that it has a result.
2. **R Run on PC** runs the detector on the selected recording.
3. Each row is one alert with its time, profile and sound. For this sample you see **Glass break** at 6.00s.

### Step 5. See why the detector alerted

Press **Enter** to move to the alert table and then press **N**.

![Timeline of a glass alert](../images/en/timeline.png)

1. The waveform of the recording and the position of the alert.
2. The profile and the detector that alerted.
3. Press **Space** to play this part of the audio.

The middle of the dialog shows the score of each 2-second window and the threshold. Press **Esc** to close.

### Step 6. Add your own audio

On page **3**, press **A**.

![Dialog to add audio files with one file selected](../images/en/add-files.png)

1. Paste the path of a file or folder here. You can also press **↓** to browse.
2. Press **Space** to select one or more files.
3. Press **Ctrl+Enter** or select **Add** to add the selected files to **Recordings**.
4. **Add folder** takes every file in the open folder.

Then select the new recording and press **R**, as in step 4.

### Step 7. Choose a folder to score

Use this step when you have many files. To get recall, precision and F1, at least one file needs a [JSON label file](label-format.md). Without labels the app only shows the number of alerts and the speed. The app runs the whole folder and does not copy the audio to **Recordings**. Press **4** and then **D**.

![Dialog to choose an audio folder](../images/en/add-folder.png)

1. Paste the path of the folder and press **Enter**.
2. Check which folder is open.
3. Select **Use this folder**.

### Step 8. Choose the detector to score

Select the row of the folder and press **Enter**.

![List of detectors for the benchmark](../images/en/score-detector.png)

1. Select a detector and press **Enter**.

### Step 9. Run on the PC

![Confirmation with the number of labeled files and the Run on PC button](../images/en/score-run.png)

1. The number of labeled files. The app calculates scores from these files only.
2. Select **Run on PC**.

### Step 10. Read the scores

![Score table of the sounds folder](../images/en/score-table.png)

1. The dataset that you ran.
2. **Ctrl+D** adds another folder.
3. The scores of this run. See [how to read the scores](#read-the-scores-correctly).
4. Total duration, number of alerts, speed and number of labeled files.

The app saves each run. Press **H** to see old runs. The page [where RSED saves your files](saved-files.md) lists every file.

### Step 11. Choose two detectors to compare

Page **Compare** shows what detector B finds or misses compared with detector A. You only need the recordings on page 3. If you have none, the app uses the three bundled samples.

The pictures in steps 11 to 13 use a new workspace with those three samples. Your numbers differ if page 3 has other recordings.

Press **7**.

![Compare page with the buttons for A, B, the profile and Compare](../images/en/compare-open.png)

1. Page **7 Compare**.
2. Press **A** to choose the baseline.
3. Press **B** to choose the candidate.
4. Press **P** to change the profile.
5. Press **R** to compare.

When you press **A** or **B**, the app opens a list of detectors and saved results.

![List of detectors for the baseline](../images/en/compare-choose.png)

1. Select a row and press **Enter**. This example uses `tyto_3.6` as A and `strix_4.0` as B.

If a detector has not run on the recordings, the app asks before it runs them.

![Question to run the missing recordings](../images/en/compare-run.png)

1. The two detectors and the number of recordings.
2. Select **Run and compare**.

### Step 12. Read the comparison

![Comparison of tyto_3.6 and strix_4.0 on three samples](../images/en/compare-result.png)

1. The score of A, the score of B and the change. The change is B minus A. A positive number means that B is higher.
2. The number of recordings and changes.
3. Each row is one change. **Gained** means that B found an event that A missed. **Lost** is the opposite. The last two columns show the second when A and B alerted.
4. **F Filter** shows one kind of change.
5. **X Export** saves the result as CSV and JSON.

Press **I** to see the score of each sound.

![Scores by sound for both detectors](../images/en/compare-sounds.png)

1. For breaking glass, A found 0% and B found 100% of the events. A dash means that there is no data for this number.

These three samples only show how the page works. Do not judge two detectors by three events.

### Step 13. Listen where the detectors differ

Select a row and press **Enter**.

![Timeline with the label, the result of A and the result of B](../images/en/compare-listen.png)

1. The waveform, the label, the result of A and the result of B on one time axis.
2. Press **Space** to play the audio around the selected marker.
3. Press **A** to play the moment when A alerted. The button is gray when A did not alert.
4. Press **B** to play the moment when B alerted.

Press **→** for the next change. Press **Esc** to close.

### Step 14. Compare the scores of a folder

Use this step after you scored two detectors on the same folder with steps 7 to 10. On page 7, press **F5** and then **S**.

![Compare page with two runs on the sounds folder](../images/en/compare-folders.png)

1. **S** switches between recordings and saved scores. When the button says **Use recordings**, you are comparing saved scores.
2. Press **A** to choose the first run.
3. Press **B** to choose the second run.
4. Press **R** to compare.

Both runs must use the same audio and the same labels. This way only compares totals. To listen to each change, add the files to page 3 and follow step 11.

The [comparison page](comparing-detectors.md) explains the other keys and the scoring rules.

### Step 15. Test live with a microphone

Connect a microphone and press **6**.

![Live mic page with three choices and the start button](../images/en/listen-setup.png)

1. **Listen with** chooses the microphone.
2. **Run on** chooses where the detector runs. Choose **PC**.
3. **Save** chooses the audio to keep. To listen for hours, choose **Only around alerts**.
4. **R** starts listening.
5. **Ctrl+N Alerts** chooses how RSED alerts you.

### Step 16. Choose how RSED alerts you

Press **Ctrl+N**. Skip this step to keep the default settings.

![Alerts dialog with the profile, the sounds and the kinds of alert](../images/en/listen-alerts.png)

1. The profile that the alerts follow.
2. Press **Space** to turn a sound on or off.
3. Choose an alert sound, a desktop notification, or both.
4. **Try it** plays an example alert.
5. **Save** keeps your choices.

### Step 17. Listen and watch the alerts

Press **R** and make a sound that the detector recognizes. You can play a sample file near the microphone.

![Live mic page while listening, with a new glass alert](../images/en/listen-running.png)

1. The volume. If it always says **Silent**, check the microphone.
2. The result of the last 2-second window.
3. The latest alerts.
4. Press **Esc** to stop.

### Step 18. Open the alert log

Press **Ctrl+E**.

![Alert log with one glass alert](../images/en/listen-log.png)

1. Each row is one alert. ✓ means that its audio is saved.
2. Press **Enter** to open the recording of that alert.
3. **Open folder** opens the folder that contains `alerts.csv`.

## B. Use the `rsed` commands

Run the commands in a terminal where you activated the environment during installation. Add `--help` to a command to see all its options.

### Step 1. List the detectors

```text
rsed detectors
```

```text
Detector ID          Backbone  Features  Profiles
bubo_3.5             mn05           263  home, hospital
strix_3.5            mn04           215  home, hospital
strix_3.6            mn04           221  home, hospital
strix_3.7_quiet      mn04           223  home
strix_3.8            mn04           221  home, hospital
strix_4.0            mn04           221  home, hospital  (default)
tyto_3.5             mn02           118  home, hospital
tyto_3.6             mn02            54  home, hospital
```

### Step 2. Test one file

```text
rsed detect sounds/glass_break.mp3
rsed detect sounds/glass_break.mp3 --model tyto_3.6
```

This command saves nothing. Add `--json` to get the score of each window. To keep the result, send the output to a file.

```bash
rsed detect sounds/glass_break.mp3 --json > result.json
```

### Step 3. Score a folder

```text
rsed benchmark run sounds
```

```text
PC  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  5 alerts, 600.0 per hour  ·  found 1/1 events  ·  precision 100%
```

`found 1/1 events` means that the detector found 1 of 1 labeled event. The result also shows on page 4 of the app. Run `rsed benchmark list` to see old runs. RSED saves each run as a file in `benchmarks/datasets/` of the [workspace folder](saved-files.md).

### Step 4. Save a recording and review it in the browser

1. Add the glass sample and its labels to RSED.

```text
rsed real-life prepare --sample glass_break --parts 1
```

For your own file, replace `--sample glass_break` with its path. The command prints the folder of the recording. The last part of that path is the recording ID, which the next commands use.

2. Run the detector and save the result.

```text
rsed real-life run glass_break
```

```text
glass_break: home 1 alerts, hospital 1 alerts
```

3. Open the page to listen and label. Open the address that the command prints in a browser. Press **Ctrl+C** in the terminal to stop.

```text
rsed review real-life
```

### Step 5. Score and compare on saved recordings

The bundled sample already has labels. For your own file, label the events in step 4 before you score it.

```text
rsed real-life eval
rsed real-life run glass_break --model tyto_3.6
rsed real-life compare strix_4.0 tyto_3.6
```

The `compare` command uses the first detector as A and the second one as B, like [page Compare](#step-11-choose-two-detectors-to-compare). It prints recall, precision and F1 of both detectors on the same recordings. The last line is the folder with the result.

```text
rsed real-life compare --list-runs
rsed real-life compare strix_4.0 tyto_3.6 --profile hospital --export
```

The first command lists the results that you can compare. `--export` also writes CSV and JSON files.

### Step 6. Test live with a microphone

```text
rsed listen --list
rsed listen --mic 1 --save alerts
```

The first command lists the microphones. The second one listens with microphone 1 and keeps the audio around each alert. Each alert prints one line.

```text
21:41:41  glass_break  (3 s)
```

Press **Ctrl+C** to stop. To stop after 60 seconds, add `--seconds 60`. To silence dog barking, add `--mute dog_bark`.

## C. Use the Python API

Save each example as a `.py` file and run it with `python` in the activated environment.

### Step 1. Run a detector on a file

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

### Step 2. Process audio in chunks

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

### Step 3. Score a folder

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

### Step 4. Listen with a microphone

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

`rsed.sdk` is the stable part of the API. Other modules, such as `rsed.reallife`, can change between versions. To create your own detector, read the [custom detector guide](custom-detector.md). The [SDK page](detector-api.md) describes all data types.

## Where results are saved

All three ways save to the workspace folder. The default is `RSED/Default` in your home folder. Run `rsed workspace current` to see the path.

| Action | Saved in the workspace folder |
|---|---|
| `rsed detect` | Not saved |
| Run a detector on a recording | `predictions/` |
| Score a folder | `benchmarks/datasets/` |
| Compare | `comparisons/` |
| Listen with a microphone | `alerts.csv` and `recordings/` |

The page [where RSED saves your files](saved-files.md) has the full list, with exported files, old results and how to free disk space.

## Read the scores correctly

| Number | Question that it answers | Better when |
|---|---|---|
| Recall | How many of the labeled events did the detector find? | High |
| Precision | How many of the alerts on labeled files are correct? | High |
| F1 | How well balanced are recall and precision? | High |
| Alerts per hour | How often does the app alert in one hour, including correct alerts? | Low on background audio |

- A short test does not show the accuracy. The example above has 4 alerts in 30 seconds because each file contains a sound that needs an alert. So 480 alerts per hour is not a false alarm rate.
- To measure false alarms, use many hours of background audio from the place where the device will be.
- Compare two detectors on the same folder with the same labels.

The scores of Strix 4.0 on a large dataset are in the [results section of the README](../../README.md#strix-40-results).

## Troubleshooting

| You see | What to do |
|---|---|
| The command `rsed` is not found | Activate the environment again, or use `.venv/bin/rsed` on Linux and `.\.venv\Scripts\rsed.exe` on Windows |
| `_mel` fails to compile during installation | Install the C compiler from the install section. On Windows, set `$env:Path` again and rerun `uv sync` |
| The list has no microphone | Install FFmpeg and allow microphone access for desktop apps. Then press **F5** on page 6 |
| The app plays no sound | Check `ffplay` with the command `ffplay -version` |
| `No labeled runs to score` | The recording has no labels. Add them with `rsed review real-life` |
| `Unknown annotation class` | The detector does not have a label from the JSON file. Use the correct [label IDs](label-format.md#label-ids) |

## What was tested

The commands and Python examples in parts B and C ran on WSL 2 on 19 December 2026. The live examples used a simulated microphone. The Windows commands were not run again on Windows for this guide.
