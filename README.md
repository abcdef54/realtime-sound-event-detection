<div align="center">

# <img src="docs/images/icon.svg" alt="" height="28"> RSED

**Real-time sound event detection for PC and ESP32-S3**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![Python 3.10 to 3.14](https://img.shields.io/badge/python-3.10--3.14-blue)](docs/en/1-get-started/2-installation.md) [![Windows and Linux](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)](docs/en/1-get-started/2-installation.md) [![ESP32-S3](https://img.shields.io/badge/board-ESP32--S3-red)](docs/en/4-esp32/1-prepare-the-board.md)

[Documentation](docs/en/README.md) · [Tiếng Việt](docs/vi/README.md) · [Audio examples](https://abcdef54.github.io/realtime-sound-event-detection/#reports/2026-12-16#nghe-thu) · [Changelog](CHANGELOG.md)

![Home page of the RSED app](docs/images/en/terminal.png)

</div>

RSED listens to audio and tells you which sound it heard and when. It recognizes explosions, breaking glass, screams, alarms, sirens, baby crying, adult crying and dog barking. All processing happens on your device.

## Features

- **Files and microphone:** Find events in recordings, or get an alert while you listen live.
- **ESP32-S3:** Run the same detector on the board, with or without a computer.
- **App, commands and Python:** Use the terminal app, the `rsed` commands or the Python API.
- **Your own detector:** Add a TFLite, ONNX or Python model and compare it with the built-in ones.

## Installation

You need [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). You do not need a GPU.

On Ubuntu or WSL 2, run these commands. For Windows, follow the [installation guide](docs/en/1-get-started/2-installation.md#windows-10-and-11).

```bash
sudo apt install git build-essential
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
```

## Usage

Run the detector on a bundled sample.

```bash
rsed detect --sample glass_break
```

```text
Strix 4.0 (int8)  10.00 s
home  1 alert(s)
  6.00 s  glass_break
hospital  1 alert(s)
  6.00 s  glass_break
```

`home` is the Quiet profile for quiet rooms. `hospital` is the Hospital profile for crowded indoor places.

```bash
rsed detect clip.wav    # Analyze your own file
rsed listen             # Listen with a microphone
rsed tui                # Open the app
```

The microphone of the computer needs [FFmpeg](docs/en/1-get-started/2-installation.md#add-ffmpeg-for-the-microphone-and-sound-playback), which the app can install. To use a board, start with [Prepare the ESP32-S3](docs/en/4-esp32/1-prepare-the-board.md).

## Results

The table shows how many events the default detector, Strix 4.0, names correctly within 5 seconds.

| Test | Quiet | Hospital |
|---|---:|---:|
| Loud events, 20 and 30 dB above the background, on a PC | 82.17% | 81.94% |
| 98 real recordings with 355 events, on a PC | 80.85% | 70.70% |
| The same recordings on an ESP32-S3 | 80.00% | 68.73% |

The ESP32-S3 needs 116 ms for each 2-second window and starts a new window every second. It runs the network with [the RSED engine](docs/en/8-how-it-works/7-engine.md), which is written for this project and needs no PSRAM. [Detectors and scores](docs/en/6-reference/7-detectors-and-scores.md) has the method, the false alerts and the results for each sound.

> [!WARNING]
> RSED misses some sounds and gives some false alarms. The Hospital profile has not been tested in a real hospital. Do not use RSED as your only fire, medical or burglar alarm.

## License and credits

The code uses the [MIT License](LICENSE). These parts come from other projects and keep their own terms.

- **Neural networks:** the network code and the INT8 models derive from [EfficientAT](https://github.com/fschmid56/EfficientAT) by Florian Schmid, under its own [MIT License](src/rsed/models/LICENSE.EfficientAT).
- **Firmware images:** they include code from Espressif Systems and, for custom detectors, from the TensorFlow authors and Google under the Apache License 2.0. A `NOTICE.txt` beside the [images of the built-in detectors](src/rsed/resources/esp32/NOTICE.txt) and the [standalone images](src/rsed/resources/standalone/NOTICE.txt) lists the components.
- **Sample recordings:** the sounds are CC0 recordings from Freesound by [gevaroy](https://freesound.org/people/gevaroy/sounds/173618/), [PHetish](https://freesound.org/people/PHetish/sounds/398885/) and [jameswrowles](https://freesound.org/people/jameswrowles/sounds/323238/). The backgrounds come from [SINS](https://zenodo.org/records/2546677) (Dekkers et al., DCASE 2017 Workshop). Read the terms on that page before you share the samples.
- **Training and test data, not included:** [AudioSet](https://research.google.com/audioset/download.html), [FSD50K](https://zenodo.org/records/4060432), [ESC-50](https://github.com/karolpiczak/ESC-50), [Dataset-AOB](https://zenodo.org/records/4319802), [SINS](https://zenodo.org/records/2546677) and [CochlScene](https://zenodo.org/records/7080122).
