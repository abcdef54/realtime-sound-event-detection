# Where RSED saves your files

[Documentation](../README.md) › Part 6. Reference › Page 4 of 10 · [Tiếng Việt](../../vi/6-reference/4-saved-files.md)

This page lists what each action saves and where. The app and the `rsed` commands use the same place, so a result from a command also shows in the app.

## Workspace folder

Each workspace has its own folder. The first one is `Default`. Print its path with this command.

```text
rsed workspace current
```

| System | Default path |
|---|---|
| Linux and WSL 2 | `~/RSED/Default` |
| Windows | `C:\Users\NAME\RSED\Default` |

- To move all workspaces, set the environment variable `RSED_HOME`.
- To use another workspace for one run, add `--store NAME` if the command has this option.

The paths in the next tables start at the workspace folder, unless a note says otherwise. `ID` is a recording ID such as `glass_break`.

## Results of each action

| Action | Command | In the app | Saved in |
|---|---|---|---|
| Detect in one file | `rsed detect` | | **Not saved**. See [how to keep it](#keep-the-result-of-rsed-detect) |
| Add a recording | `rsed real-life prepare` | Page 3, **A** | `recordings/ID/` |
| Run a detector on a recording | `rsed real-life run` | Page 3, **R** | `predictions/ID/model_DETECTOR.json` |
| Label a recording | `rsed review real-life` | Page 3, **W** | `annotations/ID.json` |
| Score a folder | `rsed benchmark run` | Page 4, **D** | `benchmarks/datasets/TIME-CODE.json` |
| Score the recordings | `rsed real-life eval` | Page 4, **E** | Command: `benchmarks/DETECTOR/results.json`. App: not saved, press **F12** to export |
| Compare two detectors | `rsed real-life compare` | Page 7, **R** | `comparisons/TIME-CODE/snapshot.json` |
| Listen with a microphone | `rsed listen` | Page 6, **R** | `alerts.csv`, and `recordings/` if you keep audio |

- A new run of the same detector on the same recording replaces the old result in `predictions/`.
- Each folder score and each comparison creates a new entry. Old entries stay.
- The result of a custom detector has a hash as its name, such as `predictions/glass_break/ddab92bc….json`. The hash changes when you change the detector.
- A folder score contains the totals and the path of the folder. RSED does not copy the audio or save each alert.

### Audio from the microphone

| **Save** on page 6 | Option of the command | RSED saves |
|---|---|---|
| **No audio, only the alert log** | `--save none`, the default of the command | `alerts.csv` |
| **Only around alerts** | `--save alerts` | `alerts.csv` and `recordings/alert_TIME/` |
| **The whole recording** | `--save all` | `recordings/mic_TIME/` |

## Files for other programs

| File | Command | In the app | Saved in |
|---|---|---|---|
| Alerts of one recording, CSV | `rsed real-life export-results ID model_DETECTOR.json --out alerts.csv` | Page 3, **X** | Command: the file you name. App: `recordings/ID/` |
| HTML report | `rsed real-life report ID` | Page 3, **F9** | `reports/ID/` |
| Scores to share, JSON | `rsed benchmark export --out scores.json` | Page 4, **F12** | Command: the file you name. App: `benchmarks/exports/` |
| Comparison tables, CSV and JSON | `rsed real-life compare A B --export` | Page 7, **X** | `comparisons/TIME-CODE/export-CODE/` |

The folder `export-CODE` has three files. `metrics.csv` contains the scores, `events.csv` contains each change and `comparison.json` contains the full result. Excel opens the CSV files.

### Keep the result of `rsed detect`

`rsed detect` only prints its result. To keep it, send the output to a file.

```bash
rsed detect sounds/glass_break.mp3 --json > result.json
```

To see the result in the app, use `rsed real-life prepare` and then `rsed real-life run`.

## Open old results

| Result | In the app | Command |
|---|---|---|
| Alerts of one recording | Page 3, **K** | `rsed review real-life` |
| Folder scores | Page 4, **H** | `rsed benchmark list` |
| Comparisons | Page 7, **H** | Open `comparisons/` |
| Alert log | Page 6, **Ctrl+E** | Open `alerts.csv` |

## Data shared by all workspaces

| Data | Saved in |
|---|---|
| Firmware backups of your boards | `firmware-backups/` in `RSED_HOME`, by default `~/RSED/firmware-backups` |
| Installed custom detectors | Linux and WSL 2: `~/.local/share/rsed/detectors`. Windows: `%LOCALAPPDATA%\rsed\detectors`. Change it with `RSED_DETECTOR_DIR` |

## Free disk space

- You can delete `cache/` at any time while RSED is closed. RSED creates it again when needed.
- Recordings that you removed in the app are in `recordings/.removed`. Delete this folder if you do not need to restore them.
- `recordings/` and `annotations/` contain your own data. Back up both folders before you delete a workspace.

---

**Previous:** [Label files and dataset folders](3-label-files.md) · **Next:** [Format of result files](5-result-files.md)
