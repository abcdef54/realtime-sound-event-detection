# Compare two detectors

[Tiếng Việt](../vi/comparing-detectors.md) · [Dashboard setup](../../README.md)

Open **7 · Compare** to compare two built-in detectors on your recordings. If the project is empty, RSED offers to run the bundled samples. You can also select saved results from other detectors.

1. Press **F5** to find new runs. To measure accuracy, label the events in the web viewer.
2. Choose a baseline with **A** and a candidate with **B**. For a device comparison, choose the **PC** and **ESP32** rows for the same model. The PC calculates differences.
3. Choose a shared profile with **P**. Use **C** to require a matching sound class or accept any class. Use **T** to count detections within five seconds of the labeled start or at any eligible time.
4. Press **R**. If the models have no recordings in common, confirm the missing PC runs. Otherwise, RSED compares their shared recordings. Changes are B minus A, calculated before rounding.

**I** shows recall, precision and F1 by sound. **O** lists included, missing and excluded recordings, plus median timing and memory figures when both runs recorded the same measurements.

## Benchmark an audio folder

1. Open **4 · Benchmark** and press **D**. Paste a folder path and press **Enter**, or browse and select **Use this folder**.
2. Choose a detector and check the file count. Select **Run on PC** or **Run on ESP32** with matching firmware. **Esc** cancels the run.
3. Press **H** to reopen a result. Choose **Run another detector** to scan the same folder again.
4. To compare saved results, open **7 · Compare** and press **S**. Select two runs with **A** and **B**, then press **R**.

RSED scans subfolders for WAV, FLAC, MP3, Ogg, Opus, and AIFF files. For CochlScene, select the folder with the ZIP and its volumes. Choose Train, Val, or Test. Scene names describe the environment. They cannot verify individual alerts.

For event scores, place a JSON file beside each labeled recording. For example, save the following as `clip.json` beside `clip.wav`. Use detector class IDs and times in seconds.

```json
{"events": [{"hazard": "dog_bark", "start": 1.2, "end": 3.5}]}
```

Use `{"events": []}` for a verified negative recording. Omit the JSON file for unreviewed audio. Only labeled files contribute to recall, precision, and F1. All files contribute to alerts per hour and median inference time and memory. An alert counts even if nobody has verified it.

Each completed run saves a summary and the source folder path in `benchmarks/datasets/` in the workspace. RSED checks the audio and event labels before showing score differences. To inspect individual alerts, add the recording in **3 · Recordings**.

## Share scores between workspaces

In **Benchmark**, press **F12** to save scores under `benchmarks/exports/`. In the receiving workspace, press **F11** to open the file. After you import two files, press **S** in **Compare** to switch sources. You can also use the CLI.

```sh
rsed benchmark export --model strix_4.0 --out scores.json
rsed benchmark import scores.json
rsed benchmark list
rsed real-life compare --imported --list-runs
```

The JSON includes the detector ID and revision, device, aggregate scores, performance measurements, and a hash of the audio and annotations. It omits audio, recording names, paths, notes, and individual labels. RSED shows differences only for matching recordings, annotations, and scoring rules.

## Read performance measurements

RSED times each prediction, including any feature cache reads. The real-time factor (RTF) divides processing time by audio duration. An RTF of 0.1 means that ten seconds of audio took one second to process. If cache use differs, rerun both detectors before comparing speed.

On Windows and Linux, RSED samples resident memory (RSS) for the whole process every 20 milliseconds. The peak can miss short spikes and excludes child processes. For ESP32, RSED reports total USB replay time separately from on-board processing time. It also shows tensor arena size when the firmware supplies it.

## Inspect changes

Press **F** to see counts and filter by newly detected events, lost detections, earlier or later alerts, false alarms, device disagreements or missed events. One alert can appear under multiple filters. Use **U** to resume pending reviews.

| Key | In the timeline |
|---|---|
| Enter from the table | Inspect the waveform, reference labels and both runs together |
| Space | Play or pause up to three seconds on either side of the selected time |
| A / B | Listen around that detector’s alert |
| + / − | Zoom in or out |
| ← / → or N | Go back or skip ahead without marking the row |
| W | Open the local web viewer for B, or A when only A detected the event |
| D | Mark reviewed without changing labels |
| E | Correct the sound class of an existing reference event for both runs |
| 1 / 2 / 3 | For an unjudged native B alert, record correct, wrong sound or false alarm |
| Esc | Return to the table |

RSED asks before saving label corrections or judgments. It saves the original annotation file under `original/` in the comparison folder. Press **R** again to recalculate scores after editing. **H** reopens earlier measurements and their review progress. Playback still needs the local recording.

## How scoring works

Local scores use only shared recordings with compatible annotations, class mappings and detector revisions. If profiles differ, use **K** in Recordings to overlay individual results. Imported comparisons hide changes when the recording sets or scoring rules cannot be matched.

- **Window decisions** use the existing native benchmark rules. Precision uses human judgments when available and infers the rest from reference events. Check inferred false alarms against the audio, especially with incomplete labels.
- **Interval overlap** applies to both sides when comparing portable predictions. Each prediction can match one overlapping reference event. The five-second limit affects recall. Precision still uses the full intervals.

## Command line and exports

```sh
rsed real-life prepare --sample glass_break --parts 1
rsed real-life run glass_break --model strix_3.8
rsed real-life run glass_break --model strix_4.0
rsed real-life compare --list-runs
rsed real-life compare strix_3.8 strix_4.0 --profile hospital --within-5s --export
```

Use `--store NAME` for another library, `--agnostic` to accept any sound class or `--json` for structured output. Quote run names containing spaces. Each comparison saves a snapshot in `comparisons/<id>/`. **X** or `--export` creates a new folder containing `metrics.csv`, `events.csv` and `comparison.json`. These files include recording IDs and review information. Audio stays on your machine.
