# Use the commands

[Documentation](../README.md) › Part 3. Commands and Python › Page 1 of 2 · [Tiếng Việt](../../vi/3-commands-and-python/1-command-line.md)

Run the commands in a terminal where you activated the environment during installation. Add `--help` to a command to see all its options.

To read the command help in Vietnamese, run the next command once. RSED remembers the choice, and the app also opens in Vietnamese.

```text
rsed language vi
```

Command names, option names, results and error messages stay in English. Run `rsed language en` to change back.

This page uses the folder `sounds` from [Get your first alert](../1-get-started/3-first-detection.md#step-6-prepare-a-test-folder). The [command list](../6-reference/2-commands.md) describes every command.

## Step 1. List the detectors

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

## Step 2. Test one file

```text
rsed detect sounds/glass_break.mp3
rsed detect sounds/glass_break.mp3 --model tyto_3.6
```

This command saves nothing. Add `--json` to get the score of each window. To keep the result, send the output to a file.

```bash
rsed detect sounds/glass_break.mp3 --json > result.json
```

## Step 3. Score a folder

```text
rsed benchmark run sounds
```

```text
PC  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  5 alerts, 600.0 per hour  ·  found 1/1 events  ·  precision 100%
```

`found 1/1 events` means that the detector found 1 of 1 labeled event. The result also shows on page 4 of the app. Run `rsed benchmark list` to see old runs. RSED saves each run as a file in `benchmarks/datasets/` of the [workspace folder](../6-reference/4-saved-files.md).

## Step 4. Save a recording and review it in the browser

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

## Step 5. Score and compare on saved recordings

The bundled sample already has labels. For your own file, label the events in step 4 before you score it.

```text
rsed real-life eval
rsed real-life run glass_break --model tyto_3.6
rsed real-life compare strix_4.0 tyto_3.6
```

The `compare` command uses the first detector as A and the second one as B, like [page Compare](../2-app/4-compare-detectors.md#step-1-choose-two-detectors-to-compare). It prints recall, precision and F1 of both detectors on the same recordings. The last line is the folder with the result.

```text
rsed real-life compare --list-runs
rsed real-life compare strix_4.0 tyto_3.6 --profile hospital --export
```

The first command lists the results that you can compare. `--export` also writes CSV and JSON files.

## Step 6. Test live with a microphone

```text
rsed listen --list
rsed listen --mic 1 --save alerts
```

The first command lists the microphones. The second one listens with microphone 1 and keeps the audio around each alert. Each alert prints one line.

```text
21:41:41  glass_break  (3 s)
```

Press **Ctrl+C** to stop. To stop after 60 seconds, add `--seconds 60`. To silence dog barking, add `--mute dog_bark`.

## Use your own recordings

Stop the review server with `Ctrl+C` first. In WSL, a Windows file such as `C:\Audio\clip.wav` is available at `/mnt/c/Audio/clip.wav`.

```bash
rsed real-life prepare "/path/to/clip.wav"
rsed real-life run clip --model strix_4.0
rsed review real-life
```

Use the recording ID from the folder printed by `prepare` (here, `clip`). To process every prepared recording, run `rsed real-life run all`.

| What you need | Where to find it |
|---|---|
| Alert times and sound types | `predictions/clip/model_strix_4.0.json` |
| Cached model features | `cache/clip/features_c_strix_4.0.npz` |
| Your labels and alert judgments | `annotations/clip.json` |
| Default evaluation output | `benchmarks/strix_4.0/results.json` |

Paths start at the folder printed by `rsed workspace current`. To copy an older library, run `rsed workspace import OLD_RECORDINGS --labels OLD_LABELS`. Replace both folder names with your paths. The command preserves the originals and skips IDs already in the workspace.

After marking events and judging alerts in the review app, run `rsed real-life eval` to measure event recall and alert precision.

## More options for a comparison

Use `--store NAME` for another library, `--agnostic` to accept any sound class or `--json` for structured output. Quote run names containing spaces. Each comparison saves a snapshot in `comparisons/<id>/`. **X** or `--export` creates a new folder containing `metrics.csv`, `events.csv` and `comparison.json`. These files include recording IDs and review information. Audio stays on your machine.

---

**Previous:** [Organize workspaces, batches and settings](../2-app/6-workspaces-and-queue.md) · **Next:** [Use RSED from Python](2-python.md)
