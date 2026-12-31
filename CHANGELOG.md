# Changelog

## Unreleased

Install the detector on each ESP32-S3 again over USB after you update the app. The board then gets the faster firmware. The settings of the microphone, the alert pin, Wi-Fi and MQTT stay. The new app also works with a board that still has older firmware. An older app cannot send recordings to a board with the new firmware.

### Added

- The built-in detectors run on every ESP32-S3 with 4 MB of flash or more. PSRAM is not necessary.
- The app chooses the firmware and the flash layout for the board. A board with 4 MB of flash has room for one app, so it cannot get later updates over the network.
- Experimental firmware for the original ESP32 with two cores and 4 MB of flash or more. It has only run in an emulator, so its speed, microphone and Wi-Fi are unknown.
- [The RSED engine](docs/en/8-how-it-works/7-engine.md) explains how the network runs on the board.

### Changed

- The built-in detectors run on the ESP32 with an engine written for RSED, in place of TensorFlow Lite Micro. All results are the same, byte for byte.
- Strix 4.0 needs 116 ms for each second of audio on an ESP32-S3. Version 0.26.0 needed 348 ms.
- The network of Strix 4.0 needs 62 KiB of internal memory. Version 0.26.0 needed 542 KiB of PSRAM. With PSRAM, a microphone, Wi-Fi and MQTT, the lowest amount of free internal memory is now 60 KiB in place of 81 KiB.
- The ESP32-S3 has the result about 60 ms after the last sound of a window. Before, this took about 350 ms.
- To build the firmware from the source code, you now create the network file with `rsed_c/host/gen_net.py`. The build options `RSED_DETECT_DUAL_CORE` and `RSED_MEL_FFT` no longer exist.
- `rsed_c/host/package_embedded.py` needs the environment of RSED Desktop, because it converts the model for the chip.

## 0.26.0 (31 December 2026)

Install the detector on each ESP32-S3 again over USB after you update the app. The board then gets the firmware with Wi-Fi and MQTT. The settings of the microphone and the alert pin stay.

### Added

- The ESP32-S3 can join a 2.4 GHz Wi-Fi network. Set it up with **Ctrl+L** in the app or with `rsed board wifi`. The board comes back to the network after a loss.
- The ESP32-S3 sends its alerts to an MQTT server over TLS. Choose the server with **Ctrl+O** in the app, with `rsed board mqtt` or with `use_mqtt` in Python. Alerts wait in flash while the network or the server is away.
- **Send test** in the app and `rsed board mqtt --test` send a marked test message to the MQTT server and show whether the server confirmed it.
- The ESP32-S3 publishes its state every minute. The server marks the board as offline when it disappears.
- The ESP32-S3 reads the time from the internet when it has a network.
- The ESP32-S3 keeps about 8,000 alerts in flash. They stay there without power until the computer reads them.
- `rsed board list` shows every connected ESP32, what it runs and its ID. In WSL, it also shows the boards that are still on Windows.
- With several boards, a command in a terminal asks which one to use. The option `--port` also takes the ID of a board.
- The port list of the app shows what each board runs. The app remembers the chosen board when its port changes.
- Page 5 tells you when another ESP32 is connected.

### Changed

- The board removes the old value from its flash when you change a setting.

## 0.25.0 (24 December 2026)

Install the detector on each ESP32-S3 once over USB after you update the app. The board then gets the new firmware and the new flash layout. The settings of the microphone and the alert pin stay.

### Added

- A watchdog restarts the ESP32-S3 when its detector firmware hangs for 10 seconds, and the board listens again.
- The details on page 5 and `rsed board info` show why the board started last and how long it has run.

### Changed

- The ESP32-S3 has a new flash layout with two app partitions of 6 MiB, so that later versions can update it over the network.
- One app partition is now 6 MiB in place of 15 MiB. A custom INT8 model with a long audio clip can need a shorter clip.
- RSED can restore, inspect and write boards that use ESP-IDF updates. It follows the app that the bootloader starts.
- The ESP32-S3 answers the computer while it analyzes audio. A slow computer no longer delays alerts from the microphone of the board.
- The detector firmware leaves 186 KiB more internal memory free for later functions. One second of audio takes 3 ms longer.
- A backup of the ESP32-S3 continues when the USB connection loses data on a busy computer. RSED reads only the damaged part again. Before, the whole backup failed.
- The alert pin goes off at the end of its hold time. Before, it could wait for the end of an analysis.

## 0.24.2 (21 December 2026)

### Changed

- The check of the app (Ctrl+R) starts with one plain sentence about the result. A small rounding difference between the PC and the ESP32 no longer looks like a fault.

## 0.24.1 (21 December 2026)

### Added

- See that a slow command still works. The last line of the terminal shows the current step, its time and, where RSED can measure it, how much is done.

## 0.24.0 (21 December 2026)

### Added

- Read the command help in Vietnamese. `rsed language vi` saves the language for the commands and the app.

## 0.23.0 (20 December 2026)

### Added

- Install every built-in detector on an ESP32-S3 N16R8 from the app, back up and restore the firmware, and erase the board.
- Listen with a microphone on the ESP32-S3, with or without a computer, and read the alerts later.
- Run built-in and INT8 detectors on the ESP32-S3 with the microphone of the computer.
- Listen for hours and keep only the audio around each alert.
- Control the board and live listening with `rsed board`, `rsed listen` and the Python API.
- Convert a TFLite detector to INT8, test it and install it on ESP32 boards.
- Score a folder of audio on the computer and on the ESP32-S3, and compare both.
- Choose the recordings to compare and to queue.
- Install FFmpeg from the settings. RSED needs it for microphones of the computer, sound playback, video, M4A and AAC files.
- Add a video to a recording later by giving it the same name.
- Try the app with a small demo package and check the installation with Doctor.
- Read the documentation as one handbook in English and Vietnamese.
- Use the code under the MIT License.

### Changed

- RSED supports Python 3.10 to 3.14. LiteRT has no build for Python 3.15.
- The results of Strix 4.0 in the documentation use the 16-bit audio of the app.
- CochlScene is read from `data/cochlscene` unless you set `RSED_COCHLSCENE`. Feature extraction starts at most one worker for each CPU.

### Fixed

- `rsed real-life split` no longer stops with an error.
- Commands say what to do when a recording, an audio file, a dataset or FFmpeg is missing.
- The review server refuses requests that use another host name.

### Removed

- The `dymn20` teacher, two board experiments and other code that only the development used.

## 0.22.0 (18 December 2026)

- Score folders of audio and compare the built-in detectors.
