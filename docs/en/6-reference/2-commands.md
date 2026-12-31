# Commands and environment variables

[Documentation](../README.md) › Part 6. Reference › Page 2 of 10 · [Tiếng Việt](../../vi/6-reference/2-commands.md)

Run `rsed COMMAND --help` to see every option of a command with examples. This list comes from `rsed --help`.

## Commands for daily use

| Command | What it does |
|---|---|
| `rsed tui` | Opens the app |
| `rsed language vi` | Changes the command help and the app to Vietnamese. `en` returns to English |
| `rsed detect FILE` | Detects sounds in one file and saves nothing |
| `rsed listen` | Detects sounds live from a microphone |
| `rsed detectors` | Lists detectors. `validate`, `install`, `convert` and `remove` manage packages |
| `rsed benchmark run FOLDER` | Scores a folder. `list`, `export` and `import` manage saved scores |
| `rsed workspace` | `create`, `use`, `list`, `current` and `import` manage workspaces |
| `rsed review real-life` | Opens the web page to listen and label |

## Commands for recordings

| Command | What it does |
|---|---|
| `rsed real-life prepare FILE` | Adds a recording |
| `rsed real-life run ID` | Runs a detector on a recording. `all` runs every recording |
| `rsed real-life eval` | Scores the labeled recordings |
| `rsed real-life compare A B` | Compares two detectors |
| `rsed real-life board ID` | Replays a recording on the ESP32 and compares it with the PC |
| `rsed real-life report ID` | Writes an HTML report |
| `rsed real-life import-results`, `export-results` | Read and write [result files](5-result-files.md) |
| `rsed real-life video` | Finds the video of a recording by its sound and adds it to the web page. `--folder` names the folder with the videos |
| `rsed real-life verdicts` | Compares your judgments of alerts with the judgments that RSED infers from labels |
| `rsed real-life split` | Compares isolated events with the original recording |

## Commands for the ESP32

| Command | What it does |
|---|---|
| `rsed board list` | Lists the connected boards and their IDs |
| `rsed board info` | Shows what the board runs |
| `rsed board install ID` | Puts a detector on the board |
| `rsed board backup`, `backups`, `restore` | Save, list and return firmware |
| `rsed board erase` | Erases the whole flash |
| `rsed board mic` | Sets up the microphone and the alert pin |
| `rsed board wifi` | Connects the board to a Wi-Fi network |
| `rsed board mqtt` | Chooses the MQTT server that gets the alerts |
| `rsed board alerts` | Reads the alerts that the board heard alone |

## Commands for detector development

Most of these commands need the profile `research`, `export` or `full` of the [installation](../1-get-started/2-installation.md#choose-another-installation-profile).

| Command | What it does |
|---|---|
| `rsed build` | Trains, calibrates and exports built-in detectors |
| `rsed data` | Downloads and checks the SINS, FSD50K and ESC-50 datasets |
| `rsed hazards` | Lists sound classes and prepares training audio |
| `rsed models`, `download-model`, `infer` | List, download and run EfficientAT networks |

## ESP32 tasks in the app, in commands and in Python

| Task | App | Command | Python |
|---|---|---|---|
| Choose one of several boards | Page 5, **O** | `rsed board list` | `board.connect("ID")` |
| See what the board runs | Page 5, **U** | `rsed board info` | `board.info()` |
| Install a detector | Page 2, **F** | `rsed board install ID` | `board.install(...)` |
| Back up | Page 5 | `rsed board backup` | `board.backup()` |
| Restore | Page 5 | `rsed board restore BACKUP` | `board.restore(...)` |
| Erase | Page 5 | `rsed board erase` | `board.erase()` |
| Replay a recording on the board | Page 3, **B** | `rsed real-life board ID` | `esp32.stream(pcm)` |
| Score a folder on the board | Page 4 | `rsed benchmark run FOLDER --board` | Use the command |
| Set up the microphone | Page 6, **Ctrl+B** | `rsed board mic` | `esp32.apply(...)` |
| Connect to Wi-Fi | Page 5, **Ctrl+L** | `rsed board wifi` | `esp32.join_wifi(...)` |
| Send alerts to an MQTT server | Page 5, **Ctrl+O** | `rsed board mqtt` | `esp32.use_mqtt(...)` |
| Listen live | Page 6, **R** | `rsed listen --mic board` | `esp32.live(...)` |
| Read alerts that the board heard alone | Page 6, **Ctrl+E** | `rsed board alerts` | `board.read_alerts()` |
| Convert a model to INT8 | Page 8, **Ctrl+K** | `rsed detectors convert ID` | `rsed.adapters.quantize.convert` |

## Environment variables

| Variable | What it changes |
|---|---|
| `RSED_HOME` | The folder that contains all workspaces and the firmware backups |
| `RSED_WORKSPACE` | The workspace for this session |
| `RSED_DETECTOR_DIR` | The folder of installed custom detectors |
| `RSED_FFMPEG` | The FFmpeg program for microphones and videos. Without it, RSED uses the copy that **F2** installed, then PATH |
| `RSED_FFPLAY` | The `ffplay` program that plays audio |
| `RSED_CHECKPOINT_DIR` | The folder of downloaded networks |
| `RSED_COCHLSCENE` | The folder of the CochlScene dataset for `rsed build` and `rsed hazards`. Without it, RSED reads `data/cochlscene` |
| `RSED_INT8_DELEGATE` | A library that makes [INT8 models faster on x86](../7-development/9-int8-on-x86.md) |

---

**Previous:** [App pages and keys](1-app-pages-and-keys.md) · **Next:** [Label files and dataset folders](3-label-files.md)
