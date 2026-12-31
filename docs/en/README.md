# RSED documentation

[Tiếng Việt](../vi/README.md)

RSED listens to audio and tells you when it hears a dangerous or important sound, such as breaking glass or a siren. It runs on a computer or on an ESP32-S3 board.

This documentation goes from the first installation to your own firmware. Read it in order, or start at the row that matches your goal.

![RSED Home with an empty workspace](../images/en/terminal.png)

## Where to start

| Your goal | Read |
|---|---|
| Use RSED for the first time | [Part 1](1-get-started/1-introduction.md), in order |
| Test your own recordings and see a score | Part 1, then [Work with recordings](2-app/1-recordings.md) and [Score a folder of audio](2-app/3-score-a-folder.md) |
| Listen with a microphone | Part 1, then [Listen live with a microphone](2-app/5-live-listening.md) |
| Run RSED on an ESP32-S3 | Part 1, then [Part 4](4-esp32/1-prepare-the-board.md) |
| Write a script or a program | Part 1, then [Part 3](3-commands-and-python/1-command-line.md) |
| Use your own model | Part 1, then [Part 5](5-custom-detectors/1-choose-a-way.md) |
| Find an error message | [Troubleshooting](6-reference/9-troubleshooting.md) |
| Change the source code | [Source code structure](7-development/1-source-structure.md) |
| Understand how RSED decides | [Part 8](8-how-it-works/1-architecture.md) |

## Contents

### Part 1. Get started

Learn what RSED does, install it and see your first alert.

1. [What RSED does](1-get-started/1-introduction.md): The sounds, the two profiles and the words used in this documentation
2. [Install RSED](1-get-started/2-installation.md): Windows, Linux, WSL 2 and macOS, with a check at the end
3. [Get your first alert](1-get-started/3-first-detection.md): A short tour of the app with a bundled sample

### Part 2. Use the app

Do everything on the screen, with one picture for each step.

1. [Work with recordings](2-app/1-recordings.md): Add, run, play, inspect, rename and remove audio
2. [Review alerts and share a report](2-app/2-review-and-report.md): Label events in the browser, compare devices and export an HTML report
3. [Score a folder of audio](2-app/3-score-a-folder.md): Run a detector on many files and read recall, precision and F1
4. [Compare two detectors](2-app/4-compare-detectors.md): See what one detector finds and another one misses
5. [Listen live with a microphone](2-app/5-live-listening.md): Get an alert when a sound happens, for minutes or for days
6. [Organize workspaces, batches and settings](2-app/6-workspaces-and-queue.md): Keep projects apart, run many recordings and change the defaults

### Part 3. Commands and Python

Do the same work from a terminal or from your own program.

1. [Use the commands](3-commands-and-python/1-command-line.md): Detect, score, review and compare from a terminal
2. [Use RSED from Python](3-commands-and-python/2-python.md): Call a detector from your own program

### Part 4. ESP32-S3

Put a detector on a board, add a microphone and let the board listen alone.

1. [Prepare the ESP32-S3](4-esp32/1-prepare-the-board.md): Check your board, connect it and find the port
2. [Install a detector on the board](4-esp32/2-install-a-detector.md): Flash a built-in detector and compare it with the computer
3. [Add a microphone to the board](4-esp32/3-board-microphone.md): Wire a microphone, test it and let the board listen without a computer
4. [Back up, restore or erase the board](4-esp32/4-backup-restore-erase.md): Save the old firmware, return to it or start again from zero
5. [Control the board with commands](4-esp32/5-board-commands.md): Install, check, listen, back up and erase from a terminal
6. [Control the board from Python](4-esp32/6-board-python.md): Install, send audio, read alerts and restore from your program

### Part 5. Custom detectors

Train or package your own detector and use it everywhere in RSED.

1. [Choose how to create a detector](5-custom-detectors/1-choose-a-way.md): Compare the three ways and try a ready-made example
2. [Train a small model](5-custom-detectors/2-train-a-model.md): Turn a folder of labeled audio into a detector package
3. [Package an existing model](5-custom-detectors/3-package-a-model.md): Put a TFLite or ONNX file in a package for RSED
4. [Write a detector in Python](5-custom-detectors/4-python-detector.md): Use your own processing, such as log-mel or PyTorch
5. [Install and use your detector](5-custom-detectors/5-install-and-use.md): Check the package, then run it in the app, in commands and in Python
6. [Run your detector on an ESP32](5-custom-detectors/6-run-on-esp32.md): Convert a TFLite model to INT8 and flash it

### Part 6. Reference

Look up a key, a command, a file format or an error.

1. [App pages and keys](6-reference/1-app-pages-and-keys.md): What every page does and which keys it uses
2. [Commands and environment variables](6-reference/2-commands.md): Every rsed command and the same task in the app and in Python
3. [Label files and dataset folders](6-reference/3-label-files.md): The JSON format, the label IDs and the error messages
4. [Where RSED saves your files](6-reference/4-saved-files.md): Every file that RSED writes, and how to open or delete it
5. [Format of result files](6-reference/5-result-files.md): The JSON file with the alerts of one recording
6. [Detector packages](6-reference/6-detector-packages.md): The manifest, the model requirements and the package commands
7. [Detectors and scores](6-reference/7-detectors-and-scores.md): The built-in detectors, their accuracy and their speed
8. [Supported microphones and boards](6-reference/8-hardware.md): What works, what was tested and what does not work
9. [Troubleshooting](6-reference/9-troubleshooting.md): Find a message or a symptom and what to do
10. [MQTT messages of the ESP32](6-reference/10-mqtt-messages.md): The topics and the JSON fields for a program on your server

### Part 7. Development

Change the code, the detectors or the firmware.

1. [Source code structure](7-development/1-source-structure.md): How audio becomes an alert and where each part of the code is
2. [Python SDK](7-development/2-python-sdk.md): The data types and the rules that a detector follows
3. [Python adapters](7-development/3-python-adapters.md): Permissions, debugging and API versions of Python detectors
4. [Test changes to a detector](7-development/4-tests.md): Which tests to run and which behavior to keep
5. [Rebuild a built-in detector](7-development/5-rebuild-a-detector.md): Prepare the datasets and run the training recipe
6. [Build the ESP32 firmware](7-development/6-firmware.md): Build, flash, replay and measure with ESP-IDF, and check the engine
7. [Test firmware Waveform v1](7-development/7-waveform-firmware.md): Run an INT8 model from PSRAM while a PC is connected
8. [Detector examples](7-development/8-detector-examples.md): Compare several detectors on a two-second recording
9. [Faster INT8 models on x86](7-development/9-int8-on-x86.md): Build the optional library for CPUs with AVX-VNNI
10. [Find the thresholds for your own place](7-development/10-tune-thresholds.md): Run the tuning again on 24 hours of your own audio

### Part 8. How RSED works

Understand the design, the trade-offs and the numbers behind it.

1. [From sound to alert](8-how-it-works/1-architecture.md): The features, the linear heads and the three alert rules
2. [The two profiles and their tuning](8-how-it-works/2-profiles-and-tuning.md): Why there are two sets of thresholds, with numbers before and after
3. [Computer and ESP32: what differs](8-how-it-works/3-pc-and-esp32.md): Where the small differences come from and how much they matter
4. [How RSED became fast enough for the ESP32](8-how-it-works/4-speed.md): Each step with its time before and after
5. [How the board works alone](8-how-it-works/5-board-alone.md): From flashing to unplugging, and what the board does after that
6. [How a detector gets onto the ESP32](8-how-it-works/6-flashing.md): The flashing tool, what it writes and how RSED checks it
7. [The RSED engine](8-how-it-works/7-engine.md): The code that runs the network on the ESP32, how it differs from TensorFlow Lite Micro and why its results are the same

## More

- [Listen to six examples](https://abcdef54.github.io/realtime-sound-event-detection/#reports/2026-12-16#nghe-thu).
- [Read the research journal](https://abcdef54.github.io/realtime-sound-event-detection/) with the history of the detectors, in Vietnamese.
- Read the [changelog](../../CHANGELOG.md), the [MIT License](../../LICENSE) and the [credits](../../README.md#license-and-credits).
- [Report a problem or ask a question](https://github.com/abcdef54/realtime-sound-event-detection/issues).

---

**Next:** [What RSED does](1-get-started/1-introduction.md)
