# Real-time Sound Event Detection

**English** · [Tiếng Việt](docs/vi/README.md)

RSED detects and timestamps sounds on a PC or an ESP32-S3. It recognizes explosions (including fireworks), breaking glass, screams, alarms, baby crying, sirens, dog barking and adult crying or distress.

The default detector, **Strix 4.0**, applies two sets of alert thresholds to the same audio. Quiet (`home`) is for quiet rooms. Hospital (`hospital`) is for busy indoor spaces.

[Listen to six examples](https://abcdef54.github.io/realtime-sound-event-detection/#reports/2026-12-16#nghe-thu) · [View benchmarks](#strix-40-results) · [Run on ESP32-S3](#esp32-s3) · [Browse the research journal](https://abcdef54.github.io/realtime-sound-event-detection/)

The `main` branch includes three samples. Try `glass_break`, `dog_bark`, or `alarm` with `rsed detect --sample`. Your library starts empty. The benchmark recordings and labels are separate.

**[Guide to all eight pages, Doctor, demo packages and ESP32](docs/en/desktop.md)**

Step-by-step guides with the app, the `rsed` commands and Python:

1. [Test a detector on your computer](docs/en/test-on-computer.md)
2. [Install and use a detector on the ESP32-S3](docs/en/esp32-s3.md)
3. [Create your own detector](docs/en/custom-detector.md)
4. [Source code structure](docs/en/source-structure.md)

Two reference pages describe the [label files and dataset folders](docs/en/label-format.md) and [where RSED saves your files](docs/en/saved-files.md). The [list of all pages](docs/README.md) links to the English and Vietnamese versions.

[Flash a standalone INT8 model and restore your firmware](docs/en/desktop.md#flash-a-standalone-model)

## Quick start

Install the Desktop profile to run the included 10-second recording on a CPU. The model is bundled. Choose the instructions for your operating system.

### Windows 10 or 11 (x64) · PowerShell

Lite and Desktop run natively. Install Git, [uv](https://docs.astral.sh/uv/getting-started/installation/) and a C compiler. With [MSYS2](https://www.msys2.org/), run [`pacman -S mingw-w64-ucrt-x86_64-gcc`](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gcc) once in **MSYS2 UCRT64**. Then open PowerShell.

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
git clone --depth 1 --single-branch https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\rsed.exe --version
.\.venv\Scripts\rsed.exe detect --sample glass_break
```

Both `home` and `hospital` should report one `glass_break` alert at **6.00 s**.

Adjust the MSYS2 path if needed. In the commands below, replace `rsed` with `.\.venv\Scripts\rsed.exe`. The `--no-editable` option supports paths with Vietnamese characters. After a source update, repeat the sync command with `--reinstall-package rsed`. Use Linux or WSL 2 for training and model export.

### Linux and WSL 2 (x86-64)

Install Git, a C compiler (`sudo apt install build-essential` on Ubuntu) and [uv](https://docs.astral.sh/uv/getting-started/installation/). In a fresh terminal, fetch the current snapshot without the Git history and create a Python 3.12 environment from `uv.lock`.

```bash
git clone --depth 1 --single-branch https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
rsed --version
rsed detect --sample glass_break
```

Both `home` and `hospital` should report one `glass_break` alert at **6.00 s**.

### Choose a workflow

| Task | Start here |
|---|---|
| Check a file without saving it | `rsed detect clip.wav` |
| Listen with a microphone | `rsed listen` |
| Score an audio folder | `rsed benchmark run sounds` |
| Install a detector on an ESP32-S3 | `rsed board install strix_4.0` |
| Browse recordings and listen to alerts | [Terminal dashboard](#open-the-terminal-dashboard-optional) |
| Save a run and inspect it in a browser | [Recording workflow](#run-a-detector-on-a-recording) |
| Compare detectors on the same audio | [Two-second example](examples/detectors/README.md) |
| Review predictions from another tool | [Import JSON and export CSV](docs/en/results.md) |
| Integrate a model | [ONNX or TFLite](docs/en/detector-packages.md) · [Python adapter](docs/en/python-adapters.md) · [Python SDK](docs/en/detector-api.md) |

<details>
<summary>Installation options and smaller downloads</summary>

Replace `desktop` with one profile below. Add `--branch <tag>` to the clone command to select a specific release. Older versions may have different setup instructions.

| Profile | Use |
|---|---|
| `desktop` | CPU detection, terminal dashboard, mic, web review and USB |
| `lite` | CPU recording analysis from the CLI |
| `research` | CPU training and evaluation |
| `cuda` | Linux research with an NVIDIA GPU and compatible driver |
| `export` | CPU model export with TensorFlow |
| `full` | Desktop, research, export and tests on CPU |

Lite and Desktop use C for audio processing and LiteRT for inference, with no PyTorch, TensorFlow or CUDA downloads. For pip, run `python -m pip install '.[desktop]'` in a Python 3.12 environment.

Add `--json` to `rsed detect clip.wav` to see scores for each audio window.

#### Download a smaller PC checkout

For Lite or Desktop, replace the clone step with these commands. Both include the sample recordings.

```sh
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set src/rsed rsed_c/core
```

Continue from the `uv sync` step for your OS. Use `git sparse-checkout disable` to restore the full source tree.

</details>

### Open the terminal dashboard (optional)

![RSED Home with an empty library](docs/images/en/terminal.png)

```bash
rsed tui
```

In an empty workspace, open **3 · Recordings** to browse the three labeled samples. Use **Space** to listen and **Enter** to run the selected sample on PC. The other samples stay in the list after your first run. **Shift+S** opens the sample picker in any workspace.

To try all three at once, open **4 · Benchmark** and press **E** in an empty workspace. RSED runs the detector and shows recall, precision, and F1. These scores describe the samples only. With recordings in the workspace, **E** scores saved runs. Use **Shift+E** to run the full sample set in a workspace that contains only samples.

Use **A** to add your own file, **R** to run it, and **W** to review it in a browser.

### Manage workspaces

Press **F10** to create or switch workspaces. The first workspace lives in `~/RSED/Default`. Each workspace has a `project.json` file and its own recordings, annotations, predictions, benchmarks, comparisons, reports, and cache.

```sh
rsed workspace create "Test room"
rsed workspace list
rsed workspace use Default
rsed workspace current
```

Use a name or an absolute path. Set `RSED_HOME` to change the parent folder. Set `RSED_WORKSPACE` to select an existing workspace for the current session.

<details>
<summary>Keyboard shortcuts, playback and batch processing</summary>

Use `rsed tui --store demo` to keep test recordings separate. Start in Vietnamese with `rsed tui --lang vi`.

| Task | Keys |
|---|---|
| Move focus | `Tab`, `Shift+Tab` |
| Find a command or open page help | `?` or `Ctrl+P` for commands, `F1` for help |
| Change language or theme | `G` for language, `L` for theme |
| Open settings or check tools and ports | `F2` for settings, `F3` for diagnostics |
| Review or clear the last 50 task messages | `F4` |
| Copy the focused row or status where supported | `Ctrl+Y` |
| Sort benchmark results | Click a column or press `Z` to cycle through recall, precision, and F1 |
| Stop a run or quit | `Esc` to stop, `Q` to quit |

Preferences stay under `%APPDATA%\rsed` on Windows or `$XDG_CONFIG_HOME/rsed` (usually `~/.config/rsed`) on Linux. Each workspace keeps its own task history. It may include filenames and error details. Launch flags override saved settings for the session. To reset preferences, choose **Restore defaults** and **Save** in Settings.

| Key | Page | Actions |
|---|---|---|
| 1 | Home | View recall after scoring your labeled recordings |
| 2 | Detectors | Use ↑↓ and Enter to select a detector, or `I` to inspect its scores by sound |
| 3 | Recordings | `Space` listen, `/` find, `J` manage, `R` run on PC, `B` run on both devices, `W` open web review, **F9** save an HTML report |
| 4 | Benchmark | [**D** to run a dataset, **H** for saved runs](docs/en/comparing-detectors.md#benchmark-an-audio-folder), `P` profile, `C` sound matching, `T` time limit, Enter for results by sound, `E` to score saved local runs with labels |
| 5 | ESP32-S3 | `O` select or enter a port, `U` check firmware and memory, `Y` replay a previous PC run |
| 6 | Live mic | `F5` refresh inputs, `R` record, `Ctrl+N` choose alerts, `Ctrl+E` alert log, `Ctrl+B` ESP32 microphone, `Esc` stop and save, `X` discard |
| 7 | [Compare](docs/en/comparing-detectors.md) | `A` baseline, `B` candidate, `R` compare, `F` filter changes, `U` review, `H` history, `X` export |
| 8 | INT8 | F7 on page 2 installs the demo. Convert to INT8 and [flash once for offline and USB use](docs/en/desktop.md#flash-a-standalone-model) |

#### Connect a board

**Automatic ESP32 connection** works with the board’s native USB Serial/JTAG port on Windows, Linux and WSL 2. Open tab 5 to connect and watch for reconnection. Replay and batch jobs also find the board on demand. Press `O` to pin a port for USB adapters or multiple boards. Choose **Automatic connection** to switch back, or launch with `rsed tui --port auto`.

**WSL 2** needs usbipd-win on Windows. Run `usbipd list` in PowerShell. If the ESP32 is not shared, run `usbipd bind --busid <BUSID>` once in administrator PowerShell using its current BUSID. RSED attaches a single shared ESP32 automatically. Windows cannot use that COM port while WSL has it.

#### Import and queue recordings

**Add recordings** with `A`. Paste a path, drop files into the path field if your terminal supports it, or press ↓ to browse. Use Space to mark files, Backspace to go up, then **Add** or `Ctrl+Enter`. **Add folder** includes subfolders. Duplicate names get a suffix. Choose once per import whether to keep video previews.

**Run a batch** with `F6`. Filter recordings with `/` on tab 3 first if needed. In the queue, `P` chooses PC or PC + ESP32 for new tasks. Press `K` to add the selected recording or `A` for all filtered recordings. `R` starts, pauses or resumes. Enter opens results while other tasks run, `D` shows the log and `Y` retries one failed row.

Each library saves its queue in `recordings/.queue.json`. After an interruption, reopen the same library and press `F6`, then `R`. The interrupted stage restarts. A USB retry reuses the saved PC result and feature cache when available. Clearing completed rows keeps the recordings and results.

#### Playback and inspection

**Listen** with `Space` on a recording, even before running detection. Enter opens its alerts and Esc returns to the same recording. Select an alert and press Space to hear three seconds on either side. In the player, Space pauses, ←/→ seek, `[` and `]` jump between alert times, `L` loops, `S` changes speed, `+`/`-` adjust volume, `F` plays the full clip and Esc closes. Install `ffplay` from FFmpeg on PATH or set `RSED_FFPLAY`. Use `F3` to check availability.

**Explore a detection** with `N` or Enter on an event. Click a marker or use ←/→, zoom with `+`/`-`, cycle device and profile results with `P` or open the selected result with `W`. Space plays or pauses audio inside the timeline. Shift+←/→ seeks two seconds, `,`/`.` adjust volume and `F` switches between the excerpt and full recording. Esc stops playback and closes the timeline. A single-device view groups alerts with identical onset times and sound sets. The comparison table and CSV keep each profile separate.

The inspector shows the first firing window for each sound, its recent scores and the saved trigger rule. Scores are model outputs, not calibrated confidence estimates. Older recordings and board runs can lack rule details. Run on PC again to save a full trace.

**Manage** with `J` to rename a recording, open its folder or remove it from the library. The original file and labels stay in place. Removed data stays in `recordings/.removed` and still uses disk space. `Ctrl+U` restores the most recent removal. Sort with the column headers or `Z`.

#### Microphone and video input

**Live microphone** requires FFmpeg on your PATH. Press `6` or `M`, select an input and press `R` to start. Strix 4.0 shows Quiet and Hospital alerts after 2 seconds of audio, then every second. Recording continues when you switch tabs. After saving, press `3` for the WAV recording and alerts or `W` to review the spectrogram. On WSL, use `ffmpeg.exe` on your PATH to access Windows microphones. To listen overnight, save [only the audio around alerts](docs/en/desktop.md#listen-for-hours). The ESP32 can also listen with [its own microphone](docs/en/desktop.md#use-a-microphone-on-the-esp32), with or without the computer. See [which microphones and boards work](docs/en/hardware.md).

**Video import** needs FFmpeg and FFprobe (`sudo apt install ffmpeg` on Ubuntu, or the Windows tools on the WSL PATH). Press `A` and paste a path to an MP4, MOV, MKV or WebM file. Choose `Y` for a synced preview or `N` for audio only. Both extract the first audio track for detection and keep your original file untouched.

#### Review and compare alerts

For a custom detector, open **Xem mọi mô hình** (all detectors) to select a run and profile, inspect available window scores, and edit event labels.

**Web review** opens the highlighted alert at its timestamp and profile. Use `V` to choose PC or ESP32 before pressing `W`. The combined view opens PC results unless only the board reported the alert. Missing runs trigger PC inference. Keep the TUI open and use `[` and `]` in the browser to step through windows, inspect scores and follow the spectrogram.

For recordings shorter than 2 seconds, RSED appends silence for one full detection window on both PC and ESP32-S3. The Recordings tab shows how much silence is added. The original file and playback stay unchanged.

**Run PC + ESP32** (`B`) runs detection on the PC first, then sends the same clip to a board with [matching firmware](#esp32-s3). A match requires the same alert time, span when available, profile and sound types. Press `V` to cycle through PC, ESP32 and side-by-side results. Press `D` to show only mismatched alerts or press it again to restore all alerts. `X` saves all alerts to a new CSV in the recording folder. If USB fails, the PC result stays available.

**Benchmark** defaults to Class-aware @any. Class-aware checks the sound type. Class-agnostic accepts any detected type. @5s requires detection within five seconds of the event start. @any removes this deadline. Recall measures the fraction of labeled events detected. Precision measures the fraction of judged alerts that were correct, including inferred judgments where available. F1 is the harmonic mean of precision and recall. Press `I` for recall, precision and F1 per sound. A multi-sound alert counts once for each predicted sound. A group approval alone cannot verify every type, so each type is checked against event labels. A dash means the metric is unavailable.

In **Benchmark**, press **F12** to export aggregate scores or **F11** to open a score file. [Compare results and interpret performance measurements](docs/en/comparing-detectors.md).

#### Share an offline report

On **Recordings**, select a recording with results. Press **F9** to include the selected detector’s PC and ESP32 results when available. For a single saved or imported run, press **K**, select the run, then press **F9**.

Choose **No audio** to share the title, spectrogram, and detections. Choose **Include full audio** only if everyone who receives the file may hear the entire recording. Select **Open report** to check the file before you share it.

From the command line, run `rsed real-life report clip --out clip.html`. Replace `clip` with the recording ID. Add `--include-audio` to embed the audio. Open the HTML file in a browser without RSED or an internet connection.

</details>

### Run a detector on a recording

In the active workspace, `prepare` creates a local recording, `run` saves predictions and `review` starts the browser interface.

```sh
rsed real-life prepare --sample glass_break --parts 1
rsed real-life run glass_break
rsed review real-life
```

Open the [local review app](http://127.0.0.1:8765), select the recording and press play. Both profiles should report one glass-break alert at **6 seconds**. Press `Ctrl+C` in the terminal to stop the server.

**On Linux or WSL**, reactivate the environment next time. Adjust the path if you cloned elsewhere.

```bash
cd ~/realtime-sound-event-detection
source .venv/bin/activate
rsed review real-life
```

### Use your own audio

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

## Strix 4.0 results

The Strix 4.0 release benchmark used the same 98 recordings on the PC and ESP32-S3. The recordings came from YouTube, film, and television. Each result shows how many of the 355 labeled events the detector found, followed by that fraction as a percentage (recall).

**Class-aware** checks the sound type, with [limited exceptions for similar sounds](src/rsed/reallife/evaluate.py). **@5s** counts detections within five seconds of the event starting. **@any** removes that deadline but still requires a time match.

| Profile | Platform | Class-aware @5s | Class-aware @any |
|---|---|---:|---:|
| Quiet (`home`) | PC | 287/355 (80.85%) | 305/355 (85.92%) |
| Quiet | ESP32-S3 | 284/355 (80.00%) | 303/355 (85.35%) |
| Hospital (`hospital`) | PC | 251/355 (70.70%) | 272/355 (76.62%) |
| Hospital | ESP32-S3 | 244/355 (68.73%) | 270/355 (76.06%) |

A later Linux run used the C audio frontend introduced in RSED 0.5.0. Quiet detected 289 events within five seconds and 306 without the deadline. Hospital counts stayed the same. For regression tests, [match the label set and runtime](docs/en/detector-testing.md#reproduce-the-reference-results) before comparing counts.

On PC, Strix 4.0 caught two more screams and two more baby cries within five seconds than 3.8 under the `hospital` profile. Quiet results stayed the same. The team used these recordings to tune the detector. Performance in a new hospital remains unverified.

[Release notes](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/README.md) · [PC results](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0/results.json) · [ESP32-S3 results](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0_board/results.json) · [Compare 16 model versions](https://abcdef54.github.io/realtime-sound-event-detection/#strix-progress)

## Detector bundles

In **Detectors**, press **F7** to [install an external package](docs/en/detector-packages.md) and **F8** to remove it. [Run compatible ONNX or TFLite models](docs/en/detector-packages.md#run-a-waveform-detector) on CPU. Press **Enter** to select a compatible package, then **3** and **R** to run a recording.

Use `rsed detectors` to find built-in IDs for `rsed real-life run --model`. Each [bundle](src/rsed/resources/detectors) contains the feature model, its settings, the trained classifiers and the alert rules.

```bash
rsed detectors                   # List installed detectors and profiles
rsed detectors strix_4.0         # Inspect sound classes, features and timing
rsed models                      # List EfficientAT backbones for rsed infer
rsed real-life run --help        # Show options and examples for a command
```

Add `--json` to `rsed detectors` or `rsed models` for scripts. Use `rsed --help` for all commands.

| Bundle ID | Backbone | Profiles | When to use it |
|---|---|---|---|
| [`strix_4.0`](src/rsed/resources/detectors/strix_4.0) | MN04 | Both | Start here for new recordings |
| [`tyto_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/tyto_3.6/README.md) | MN02 | Both | Try a smaller model with 54 features per window |
| [`strix_3.8`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.8/README.md) | MN04 | Both | Compare the previous alert thresholds |
| [`strix_3.7_quiet`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.7_quiet/README.md) | MN04 | Quiet | Compare adult crying detection in quiet rooms |
| [`strix_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.6/README.md) | MN04 | Both | Reproduce the glass-break study |

### How it works

RSED converts audio to 32 kHz mono and analyzes a two-second window every second. An 8-bit [EfficientAT](https://github.com/fschmid56/EfficientAT) network extracts features. The [detector](src/rsed/detector) scores each sound, checks recent windows and groups consecutive detections into one alert.

<details>
<summary>Run the decision rules in Python using cached features</summary>

After running `clip.wav` above, you can switch profiles without processing the audio again.

```python
import numpy as np
from rsed.detector import Detector, bundle_path

detector = Detector.load(bundle_path("strix_4.0"))
from rsed.recordings import RecordingStore

with np.load(RecordingStore.named().features_file("clip", "strix_4.0")) as cache:
    features = detector.features(cache["main"], cache["extra"])

for profile in ("home", "hospital"):
    decisions = detector.run(features, profile)
    print(profile, decisions.onset.sum(), "alerts")
```

</details>

## ESP32-S3

The board receives audio from a PC over USB or from [an I2S or PDM microphone](docs/en/desktop.md#use-a-microphone-on-the-esp32). If it already runs Strix 4.0, skip to [replay](rsed_c/README.md#replay-a-recording). On an ESP32-S3 N16R8, the Desktop app [installs Strix 4.0 or another built-in detector from page 2](docs/en/desktop.md#install-a-built-in-detector) without ESP-IDF. The command `rsed board install strix_4.0` does the same. To build the firmware yourself, use Git and Python 3 to create a standalone firmware ZIP. From a full checkout, run only the last command.

```bash
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set rsed_c/core rsed_c/firmware rsed_c/host src/rsed/resources/detectors/strix_4.0
python3 rsed_c/host/package_embedded.py
```

In PowerShell replace `python3` with `py -3`. Extract `exports/rsed-embedded-strix_4.0.zip` and follow the ESP-IDF 6.1 build instructions inside.

The **ESP32-S3 N16R8** runs Strix 4.0 in real time at 240 MHz. The `detect` firmware receives audio over USB and evaluates both profiles on the board. The following measurements cover 247 streaming windows from 31 clips and exclude USB transfer time.

| Inference cores | Median per 1 s of audio | 95th percentile | Free internal heap after replay |
|---|---:|---:|---:|
| 1 (default) | 344.4 ms | 344.5 ms | 104.9 KiB |
| 2 | 319.2 ms | 319.8 ms | 75.3 KiB |

The application takes **1.35 MiB** of 16 MiB flash and leaves **6.87 MiB** of 8 MiB PSRAM free. The default build leaves the second core available for other tasks.

Follow the [firmware and serial port guide](rsed_c/README.md#detector-on-the-board) for Windows, Linux or WSL 2. The standalone build includes Strix 4.0. Only the research build needs the ESC-50 test clip.

For automatic connection, use tab 5 in the TUI. For CLI replay, [prepare and run the sample on the PC](#run-a-detector-on-a-recording), then choose the command for your host. Add `--port` if several boards are connected.

```powershell
.\.venv\Scripts\rsed.exe real-life board glass_break
```

```bash
.venv/bin/rsed real-life board glass_break
```

[Strix 4.0 board measurements and raw data](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Earlier board tests](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/README.md)

## Development

For direct use in Python, see the [Python SDK](docs/en/detector-api.md) with a 16 kHz example. To run your detector from the CLI or dashboard, [package a compatible waveform model](docs/en/detector-packages.md) or [write and test a Python adapter](docs/en/python-adapters.md).

To rebuild models and run tests on Linux, switch to Full. See [detector tests](docs/en/detector-testing.md) for a shorter check.

```bash
uv sync --locked --python 3.12 --extra full
.venv/bin/python -m pytest
```

### Rebuild a detector

Run `rsed build recipes` to list the models you can train and calibrate with the CLI. The example below rebuilds Strix 3.5. Strix 4.0 has separate [release and verification scripts](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/research/benchmark_results/labelled_hazards/strix_4.0).

<details>
<summary>Prepare datasets and run the Strix 3.5 recipe</summary>

Training requires `background_review.csv`, `fsd50k_alarm_review.csv`, and `fsd50k_crying_review.csv` in `results/reviews/`. Use your own labels or copy the [original training reviews](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/src/rsed/metadata). Built-in detectors run without these files.

Checkpoints download to `checkpoints/` unless you set `RSED_CHECKPOINT_DIR`.

- Put the [CochlScene](https://zenodo.org/records/7080122) volumes `CochlScene.z01` through `.z05` and `CochlScene.zip` in one directory.
- Place [Dataset-AOB](https://zenodo.org/records/4319802) metadata at `data/aob/downloads/metadata_DatasetEVAL-AOB.csv` and extract the evaluation audio to `data/aob/extracted/EVALUATION_dataset_AOB/`.
- The download command fetches [SINS Node 1](https://zenodo.org/records/2546677), [FSD50K](https://zenodo.org/records/4060432) and [ESC-50](https://github.com/karolpiczak/ESC-50).

```bash
export RSED_COCHLSCENE=/path/to/cochlscene
.venv/bin/rsed data download all
.venv/bin/rsed hazards select

render_windows() {
  .venv/bin/rsed hazards extract --taggers mn04 --cache-dir cache/v6 \
    --window-seconds 2 --hop-seconds 1 "$@"
}

render_windows --conditions sins_8k --splits tune --kinds stream \
  --sins-stride 1 --sins-first-hours 24 --cache-suffix _first24h
render_windows --conditions sins_8k --splits test --kinds mix stream
render_windows --conditions cochl_full --splits tune --kinds mix \
  --repeats-tune 3 --cache-suffix _r3
render_windows --conditions cochl_full --splits tune val --kinds stream

.venv/bin/rsed build mixtures
.venv/bin/rsed build export --recipe strix_3.5
.venv/bin/rsed build features --recipe strix_3.5
.venv/bin/rsed build freeze --recipe strix_3.5
```

The [site protocols](src/rsed/build/sites.py) use SINS for quiet rooms and CochlScene for crowded spaces. Evaluation measures recall on mixtures and false alarms on background recordings.

</details>

### Research journal

[Explore the timeline and benchmark library in Vietnamese](https://abcdef54.github.io/realtime-sound-event-detection/).

[Python source](src/rsed) · [Build recipes](src/rsed/build/recipe.py) · [C runtime](rsed_c) · [Tests](tests) · [Benchmark reports](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/research/benchmark_results)
