# Label files and dataset folders

[Documentation](../README.md) › Part 6. Reference › Page 3 of 10 · [Tiếng Việt](../../vi/6-reference/3-label-files.md)

This page describes the audio folder and the JSON label files that RSED uses to calculate scores. Page **4 Benchmark**, the command `rsed benchmark run` and the Python function `scan` use the same format.

## What you need for a score

| The folder contains | RSED reports |
|---|---|
| Audio only | Number of alerts, alerts per hour, speed and memory |
| Audio and label files with events | The same numbers, and recall, precision and F1 |
| Audio and label files with `{"events": []}` | Every alert on those files is a false alarm, so precision goes down |

You do not need to label every file. RSED calculates the scores from the labeled files. Alerts per hour uses every file.

## Folder layout

```text
sounds/
	glass_break.mp3
	glass_break.json
	kitchen/
		clip_01.wav
		clip_01.json
		clip_02.wav
```

- Put the label file beside the audio file. Both files have the same name and a different extension.
- RSED reads subfolders. It skips hidden files, hidden folders and symbolic links.
- Audio can be `.wav`, `.flac`, `.ogg`, `.mp3`, `.aiff`, `.aif` or `.opus`.
- Files can have different sample rates and channel counts. RSED converts them.
- Two audio files in one folder cannot share a name. For example, `clip.wav` and `clip.mp3` would share `clip.json`, so RSED reports an error.

In this example `clip_02.wav` has no label file. RSED runs the file but does not score it.

## JSON label file

```json
{
	"events": [
		{"hazard": "glass_break", "start": 4.5, "end": 7},
		{"hazard": "dog_bark", "start": 8.2, "end": 9.1}
	]
}
```

| Field | Type | Rule |
|---|---|---|
| `events` | List | Required. Each item is one event. |
| `hazard` | String | Required. Exactly one label ID of the detector, up to 200 characters. |
| `start` | Number | Required. Start in seconds from the beginning of the file. 0 or more. |
| `end` | Number | Required. End in seconds. Greater than `start` and not after the end of the file. |

- Save the file as UTF-8.
- Write times as numbers, such as `4.5`. Do not write `"4.5"`, `4,5` or `0:04`.
- Events can overlap.
- RSED ignores other fields, such as `note`.

### Files without events and files without labels

- You listened and the file has no sound that needs an alert: write `{"events": []}`.
- You have not listened: do not create a JSON file.

These two cases give different scores. With `{"events": []}`, RSED counts an alert as a false alarm.

## Label IDs

Run `rsed detectors strix_4.0` to see the label IDs of a detector. The built-in detectors use these eight.

| ID | Sound | ID | Sound |
|---|---|---|---|
| `explosion` | Explosion | `baby_cry` | Baby crying |
| `glass_break` | Breaking glass | `siren` | Siren |
| `scream` | Scream | `dog_bark` | Dog barking |
| `alarm` | Alarm | `adult_cry` | Adult crying or moaning |

- IDs are case-sensitive. `Glass Break` is wrong.
- Use `other` to note a different sound. RSED does not score this label.
- A custom detector has its own label IDs. They are in the `labels` field of its [`manifest.json`](6-detector-packages.md#fields-of-manifestjson).

## Create label files

### Write them by hand

1. Open the audio in a program that shows the time, such as Audacity.
2. Write down the start and the end of each sound that needs an alert, in seconds.
3. Create a `.json` file with the same name in a text editor.

### Label in the RSED web page

1. Add the file to RSED and run a detector.

	```text
	rsed real-life prepare sounds/glass_break.mp3 --parts 1
	rsed real-life run glass_break
	rsed review real-life
	```

2. Open the address that the last command prints. This page is in Vietnamese.
3. Play the recording. Press **S** when the sound starts and **E** when it ends.
4. Choose the sound under **Loại** and select **+ Thêm nhãn** to add the label.

RSED saves the labels to `annotations/glass_break.json` in the [workspace folder](4-saved-files.md). The file uses the same format. To score a folder, copy the file beside the audio file.

### Create them in Python

Use this when the event times are already in a spreadsheet or another program.

```python
import json
from pathlib import Path

folder = Path("my-data")
labels = {
	"clip_01.wav": [("glass_break", 4.5, 7), ("dog_bark", 8.2, 9.1)],
	"clip_02.wav": [],  # Reviewed. No sound needs an alert.
}
for name, events in labels.items():
	doc = {"events": [{"hazard": label, "start": start, "end": end} for label, start, end in events]}
	(folder / name).with_suffix(".json").write_text(json.dumps(doc), encoding="utf-8")
```

Replace `my-data`, the file names and the times with your own.

### Convert Audacity labels

Audacity exports labels to a `.txt` file. Each line has the start in seconds, the end in seconds and the label, separated by tabs.

1. In Audacity, use the label IDs of the detector as label names.
2. Export the labels to a `.txt` file in the folder `sounds`, with the same name as the audio file.
3. Run this code. It was tested with a file written by hand in this format, not with a file exported by Audacity.

```python
import json
from pathlib import Path

for source in Path("sounds").glob("*.txt"):
	events = []
	for line in source.read_text(encoding="utf-8").splitlines():
		if not line.strip() or line.startswith("\\"):
			continue
		start, end, label = line.split("\t")
		events.append({"hazard": label.strip(), "start": float(start), "end": float(end)})
	source.with_suffix(".json").write_text(json.dumps({"events": events}, indent=2), encoding="utf-8")
```

## Check a folder

Run this command. The last number on the first line is the number of labeled files.

```text
rsed benchmark run sounds
```

```text
PC  strix_4.0  3 files, 30 s, 1 with labels
```

The command stops at the first bad file and prints its name.

| You see | Cause |
|---|---|
| `expected an events list` | The JSON file has no `events`, or it starts with `[` |
| `expected hazard and 0 ≤ start < end ≤ 10 s` | A field is missing, a time is in quotation marks, or a time is after the end of the file |
| `invalid event` | An item of `events` is not inside `{}` |
| `Expecting value` or `Expecting ',' delimiter` | The JSON syntax is wrong, for example a comma or a bracket is missing |
| `Unknown annotation class` | The detector does not have this label ID |
| `Two audio files share a label file` | Two audio files have the same name. Rename one |
| `No supported audio files in this folder` | The folder has no audio file in a supported format |

## How RSED matches alerts and labels

- RSED scores a built-in detector by its decision for each 2-second window. You can require the same sound or accept any sound, and limit the time to 5 seconds after the sound starts.
- RSED scores a custom detector by time intervals. An alert is correct when it has the same label as an event and overlaps it. Each event matches one alert.

The two methods differ, so do not compare the score of a custom detector with the score of a built-in one.

## Use CochlScene

Choose the folder that contains `CochlScene.zip` and its parts `.z01` and `.z02`. You do not need to extract them. RSED asks for the part `Train`, `Val` or `Test`. With the command, add `--split Test`.

CochlScene only names the scene, such as a café. It has no event times, so RSED can only report alerts per hour.

---

**Previous:** [Commands and environment variables](2-commands.md) · **Next:** [Where RSED saves your files](4-saved-files.md)
