# Source code structure

[Documentation](../README.md) › Part 7. Development › Page 1 of 10 · [Tiếng Việt](../../vi/7-development/1-source-structure.md)

This page explains how RSED turns audio into alerts and where each part of the code is. Read it before you change the code. To install and try RSED, read the [first tutorial](../1-get-started/3-first-detection.md) or the [ESP32-S3 guide](../4-esp32/1-prepare-the-board.md).

## From audio to an alert

A built-in detector processes windows of 2 seconds, one every second. The computer and the ESP32 take the same five steps.

```mermaid
flowchart LR
	A["Audio<br/>32 kHz, mono"] --> B["Log-mel spectrum<br/>128 bands × 200 frames"]
	B --> C["INT8 neural network<br/>creates features"]
	C --> D["Linear classifiers<br/>one score per sound"]
	D --> E["Rules and thresholds<br/>per profile"]
	E --> F["Alert"]
```

| Step | On the computer | On the ESP32 |
|---|---|---|
| Read audio | [`rsed/audio.py`](../../../src/rsed/audio.py) for files, [`reallife/microphone.py`](../../../src/rsed/reallife/microphone.py) for the microphone | USB in [`detect.cc`](../../../rsed_c/firmware/main/detect.cc), microphone in [`mic_input.h`](../../../rsed_c/firmware/main/mic_input.h) |
| Log-mel spectrum | [`rsed_mel.c`](../../../rsed_c/core/rsed_mel.c), called by [`runtime/mel.py`](../../../src/rsed/runtime/mel.py) | [`rsed_spectrum.c`](../../../rsed_c/core/rsed_spectrum.c) |
| Neural network | LiteRT, called by [`runtime/tflm.py`](../../../src/rsed/runtime/tflm.py) | [The RSED engine](../8-how-it-works/7-engine.md), [`rsed_net.c`](../../../rsed_c/core/rsed_net.c) |
| Classifiers, rules, thresholds | [`rsed/detector`](../../../src/rsed/detector) in Python | [`rsed_detector.c`](../../../rsed_c/core/rsed_detector.c) in C |

The computer calculates the spectrum with `rsed_mel.c`. `setup.py` compiles this file as a Python module, so the installation needs a C compiler. The board uses other code for the same calculation, which is faster on its chip. [A few values differ](../8-how-it-works/3-pc-and-esp32.md) by the smallest step. The decisions are written twice, in Python and in C. The test [`test_c_detector.py`](../../../tests/test_c_detector.py) compares the two versions.

### Why the network and the classifiers are separate

The neural network is the heavy part and runs once per window. It creates a list of numbers called features. Strix 4.0 has 221 features. Run `rsed detectors` to see the number for each detector. Each classifier is one linear layer on this list. So you can retrain one sound or change a threshold without training the network again.

### Alert rules

One window with a high score does not always create an alert. Each sound has a k-of-n rule. For example, breaking glass uses 2 of 3, which means that 2 of the last 3 windows must be above the threshold. A second rule adds the scores of 3 windows and alerts when the sum is very high. A third rule, the early alert, needs only one very clear window. The alert starts at the first window that meets one of the three rules. [From sound to alert](../8-how-it-works/1-architecture.md#step-5-decide-with-three-rules) has the k and n of each sound and an example of each rule.

Strix 4.0 also has a renaming step. When a window alerts for dog barking but the score for an adult crying is very high, the alert says adult crying. Screams and baby crying work the same way.

Each profile has its own thresholds. `home` is for a quiet place and `hospital` is for a crowded place.

## Folders in the root

| Folder | Content |
|---|---|
| [`src/rsed`](../../../src/rsed) | Python package: detectors, app, commands and API |
| [`rsed_c`](../../../rsed_c) | C code and ESP32 firmware |
| [`tests`](../../../tests) | Tests for pytest |
| [`examples/detectors`](../../../examples/detectors) | Example detector packages and the scripts that create them |
| [`docs`](../..) | Documentation in `en` and `vi`, with the same file names |

`pyproject.toml` lists the dependencies and the install profiles, such as `lite`, `desktop` and `full`. `uv.lock` fixes the versions.

The branch `research` contains experiments and reports. The branch `main` only contains the application.

## Python package `src/rsed`

The folders form four groups. Run `git ls-files src/rsed | cut -d/ -f3 | sort -u` for the full list.

### Run a detector

| Place | Role |
|---|---|
| [`sdk`](../../../src/rsed/sdk) | Stable API: `Audio`, `Detection`, `Prediction` and the interface `Detector` |
| [`adapters`](../../../src/rsed/adapters) | Gives every kind of detector the interface of `sdk`: built-in, ONNX, TFLite and Python. The INT8 conversion is also here |
| [`detector`](../../../src/rsed/detector) | Built-in detectors: reads the bundle, calculates scores, applies rules and thresholds |
| [`runtime`](../../../src/rsed/runtime) | Calculates the spectrum, runs TFLite and speaks the USB protocol of the board |
| [`packages.py`](../../../src/rsed/packages.py) | Checks, installs and removes external detector packages |
| [`ffmpeg.py`](../../../src/rsed/ffmpeg.py) | Finds FFmpeg, or installs and removes the copy in `~/RSED/tools` |
| [`resources`](../../../src/rsed/resources) | The built-in detectors, audio samples and firmware images |
| [`audio.py`](../../../src/rsed/audio.py) | Reads audio files and converts them to 32 kHz mono |

### Work with recordings and the ESP32

| Place | Role |
|---|---|
| [`recordings`](../../../src/rsed/recordings) | Recordings, labels, saved results, scores and reports |
| [`workspace`](../../../src/rsed/workspace) | Creates, switches and remembers workspaces. The import of old workspaces is also here |
| [`samples`](../../../src/rsed/samples) | Adds the three bundled samples to the recordings |
| [`demo.py`](../../../src/rsed/demo.py) | Paths of the synthetic samples to try the app |
| [`reallife`](../../../src/rsed/reallife) | Runs a detector on recordings, the microphone of the computer and the microphone of the board. Long listening sessions and the alert log are also here |
| [`comparisons`](../../../src/rsed/comparisons) | Compares two detectors on the same recordings |
| [`deployment`](../../../src/rsed/deployment) | Writes, backs up, restores and erases the flash of the board |
| [`board.py`](../../../src/rsed/board.py) | Python API for the ESP32. The app and the `rsed board` commands share the steps in `deployment` |

### User interfaces

| Place | Role |
|---|---|
| [`cli`](../../../src/rsed/cli) | The `rsed` commands. Each command is a short class that calls the shared code |
| [`language.py`](../../../src/rsed/language.py) | The saved language, shared by the app and the command help |
| [`tui`](../../../src/rsed/tui) | The terminal app, written with Textual |
| [`review`](../../../src/rsed/review) | Local web page to listen, label and review alerts |
| [`registry.py`](../../../src/rsed/registry.py) | Registry by name for commands, datasets and other parts |

### Create a detector

You do not need this group to use a built-in detector. It needs the install profile `full`.

| Place | Role |
|---|---|
| [`datasets`](../../../src/rsed/datasets) | Downloads and reads CochlScene, SINS, FSD50K and ESC-50 |
| [`hazards`](../../../src/rsed/hazards) | Selects example sounds and mixes them into background audio |
| [`models`](../../../src/rsed/models) | EfficientAT networks in PyTorch |
| [`config.py`](../../../src/rsed/config.py), [`checkpoints.py`](../../../src/rsed/checkpoints.py) | List of the EfficientAT networks, and the download and check of their weights |
| [`taggers.py`](../../../src/rsed/taggers.py) | Runs the AudioSet networks through one interface |
| [`labels.py`](../../../src/rsed/labels.py) | The 527 labels of AudioSet. The list is in the folder `metadata` |
| [`export`](../../../src/rsed/export) | Converts a PyTorch network to INT8 TFLite |
| [`build`](../../../src/rsed/build) | The recipe of each detector: trains the classifiers, chooses the thresholds and creates the bundle |

## Inside a built-in detector

Each detector is a folder in [`resources/detectors`](../../../src/rsed/resources/detectors). The folder [`strix_4.0`](../../../src/rsed/resources/detectors/strix_4.0) has these files.

| File | Content |
|---|---|
| `features_int8.tflite` | INT8 neural network, about 1 MB |
| `features.json` | Information about the output of the network |
| `head_main.npz`, `head_glass.npz`, `head_baby_cry.npz`, `head_adult_cry.npz` | Weights of the classifiers |
| `spec.json` | Sounds, rules, thresholds per profile and the hashes of the files above |

RSED checks the hashes when it loads a detector. If you change a file, the detector does not run. Create a new detector with another name instead.

The name shows the size of the network: Tyto uses `mn02`, Strix uses `mn04` and Bubo uses `mn05`. A higher number means a larger network.

## C code and firmware `rsed_c`

| Folder | Content |
|---|---|
| [`core`](../../../rsed_c/core) | [The RSED engine](../8-how-it-works/7-engine.md), the log-mel spectrum and the detector in C, with assembly for the ESP32 and the ESP32-S3 |
| [`firmware`](../../../rsed_c/firmware) | ESP-IDF project for the ESP32-S3 and the ESP32. `detect.cc` runs the whole detector. `bench.cc` measures speed. `waveform.cc` runs an INT8 model that arrives over USB |
| [`standalone`](../../../rsed_c/standalone) | ESP-IDF project for custom INT8 detectors on many chips |
| [`host`](../../../rsed_c/host) | Tools for the computer: create the network file, package the project, create tables and test the microphone |
| [`tests`](../../../rsed_c/tests) | Compares the C code with the Python code |

The computer and the board talk over USB with requests and replies. The board only sends data when it is asked, so it also works on a charger. The top of [`detect.cc`](../../../rsed_c/firmware/main/detect.cc) describes each request. [`runtime/board.py`](../../../src/rsed/runtime/board.py) is the computer side.

The `detect` app has four tasks, so that slow work in one does not stop the others.

| Task | Work | File |
|---|---|---|
| Microphone | Records audio into a buffer of 41 seconds | `mic_input.h` |
| Analysis | Runs the detector. Only this task touches the model, the audio stream and the microphone settings | `detect.cc` |
| Alerts | Writes the alerts to flash and switches the alert pin. The analysis sends it a note about each new sound and does not wait | `alerts.h`, `alert_log.h` |
| USB | Answers the computer. It hands work on the model to the analysis with `on_analysis` and waits for the result | `usb_commands.h` |
| MQTT | Sends the alerts in flash to the server and publishes the status. It exists only when the board has a server | `mqtt.h`, `mqtt_message.h` |

## Where your data is

The app does not write to the source folder. The default folder is `RSED` in your home folder. Set the environment variable `RSED_HOME` to move it.

| In `RSED` | Content |
|---|---|
| `Default/recordings` | Imported audio |
| `Default/annotations` | Your labels |
| `Default/predictions` | Results of each detector |
| `Default/benchmarks` | Saved scores |
| `Default/alerts.csv` | Alert log |
| `firmware-backups` | Firmware backups of the boards |

The page [where RSED saves your files](../6-reference/4-saved-files.md) lists the files of each action.

`Default` is the first workspace. Every other workspace has its own folder.

## Which file to open for a change

| You want to | Start at | Related test |
|---|---|---|
| Use your own TFLite or ONNX model | [Custom detector guide](../5-custom-detectors/1-choose-a-way.md). No code change needed | `tests/test_packages.py` |
| Use a detector written in Python | [Write a detector in Python](../5-custom-detectors/4-python-detector.md) | `tests/test_detector_examples.py` |
| Change thresholds, rules or sounds | [`build/recipe.py`](../../../src/rsed/build/recipe.py), then create a new detector | `tests/test_build.py` |
| Add a way to calculate a score | [`detector/sources.py`](../../../src/rsed/detector/sources.py) and `rsed_detector.c` | `tests/test_c_detector.py` |
| Add an `rsed` command | [`cli`](../../../src/rsed/cli). Register the class with `@command` | `tests/test_architecture.py` |
| Change a page of the app | [`tui/views.py`](../../../src/rsed/tui/views.py) for the layout, [`tui/app.py`](../../../src/rsed/tui/app.py) for the actions | `tests/test_tui.py` |
| Change the Vietnamese text of the app | [`tui/i18n.py`](../../../src/rsed/tui/i18n.py) | `tests/test_tui.py` |
| Change the Vietnamese text of the command help | [`cli/vietnamese.py`](../../../src/rsed/cli/vietnamese.py) | `tests/test_cli_language.py` |
| Change the USB protocol or the microphone of the board | `usb_commands.h`, `mic_input.h` and `runtime/board.py` together | `tests/test_live.py` |
| Change how the board stores alerts | `alert_log.h` and `alerts.h` | `tests/test_board_alert_log.py` |
| Change the MQTT topics or messages | `mqtt_message.h` | `tests/test_board_mqtt_message.py` |
| Change the engine or its network file | `rsed_net.c`, `rsed_stream.c` and [`deployment/network.py`](../../../src/rsed/deployment/network.py) together | `tests/test_board_stream.py` |
| Change how firmware is written | [`deployment`](../../../src/rsed/deployment) | `tests/test_deployment.py` |

If you change the C code in `core` or `firmware`, [rebuild the firmware images in the app](6-firmware.md#rebuild-the-images-in-desktop). Otherwise **F** still installs the old version.

## Which API is stable

- `rsed.sdk` is the public interface. Use it for your own programs.
- `rsed.board` and `rsed.adapters.load_builtin` are the recommended entry points for the ESP32 and the built-in detectors.
- Other modules serve the app and the commands. They can change between versions.

## Run the tests

Install the profile `full` on Linux or WSL 2 and run pytest in the root folder.

```bash
uv sync --locked --python 3.12 --extra full
.venv/bin/python -m pytest
```

The tests need no board and no microphone. The [detector test page](4-tests.md#reproduce-the-reference-results) explains which behavior to keep when you change the detector.

---

**Previous:** [MQTT messages of the ESP32](../6-reference/10-mqtt-messages.md) · **Next:** [Python SDK](2-python-sdk.md)
