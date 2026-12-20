# C code and ESP32-S3 firmware

This folder contains the spectrogram code in C, the firmware for the ESP32 and the tools that build and test them.

| Folder | Content |
|---|---|
| [core](core) | C code that the computer and the ESP32 share |
| [firmware](firmware) | Firmware for the built-in detectors and the Waveform v1 test app |
| [standalone](standalone) | Firmware for custom INT8 detectors |
| [host](host) | Tools that run on the computer |
| [tests](tests) | Tests of the C code |

| Task | English | Tiếng Việt |
|---|---|---|
| Put a detector on a board without ESP-IDF | [Install a detector on the board](../docs/en/4-esp32/2-install-a-detector.md) | [Cài mô hình lên bo](../docs/vi/4-esp32/2-install-a-detector.md) |
| Build the firmware with ESP-IDF | [Build the ESP32-S3 firmware](../docs/en/7-development/6-firmware.md) | [Build firmware ESP32-S3](../docs/vi/7-development/6-firmware.md) |
| Use the Waveform v1 test app | [Test firmware Waveform v1](../docs/en/7-development/7-waveform-firmware.md) | [Firmware thử Waveform v1](../docs/vi/7-development/7-waveform-firmware.md) |
