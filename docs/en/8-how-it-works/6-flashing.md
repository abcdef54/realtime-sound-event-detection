# How a detector gets onto the ESP32

[Documentation](../README.md) › Part 8. How RSED works › Page 6 of 7 · [Tiếng Việt](../../vi/8-how-it-works/6-flashing.md)

When you press **F** on page 2 or run `rsed board install`, RSED writes a program to the flash of the board. This page explains which tool writes it, what it contains, where each part goes and how RSED checks the result. For the steps with pictures, read [Install a detector on the board](../4-esp32/2-install-a-detector.md).

## The tools

| Tool | What it does | When you need it |
|---|---|---|
| [esptool](https://github.com/espressif/esptool) | Reads, writes, erases and checks the flash over USB. Espressif makes it for its chips | Always. The profile `desktop` installs it with RSED, and the app starts it for you |
| [ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/) 6.1.1 | Compiles the firmware from C and C++ | Only when you change the firmware. RSED includes compiled firmware |
| [RSED engine](7-engine.md) | Runs the INT8 network of a built-in detector on the chip. It is compiled into the firmware | Never on its own |
| ESP-TFLite-Micro with ESP-NN | Does the same for a custom INT8 detector | Never on its own |

The app, the command `rsed board` and the Python module `rsed.board` use the same code and write the same bytes.

## What goes into the flash

The model is not a separate file on the board. It is a part of the app, next to the code that runs it. These are the parts for a built-in detector on an ESP32-S3 N16R8:

| Address | Part | Size | Content |
|---|---|---:|---|
| `0x0` | Bootloader | 22,144 bytes | Starts the app after power-on |
| `0x8000` | Partition table | 3,072 bytes | Lists the addresses in this table |
| `0x9000` | Settings (`nvs`) | 24 KiB | Pins of the microphone and the alert pin, profile, silenced sounds, the Wi-Fi network and the MQTT server |
| `0xF000` | Radio data (`phy_init`) | 4 KiB | Reserved by ESP-IDF |
| `0x10000` | Active app (`otadata`) | 8 KiB | Which of the two apps starts |
| `0x12000` | Settings of the place (`site_cfg`) | 56 KiB | Reserved. The firmware does not use it |
| `0x20000` | App 1 (`ota_0`) | up to 6 MiB | Firmware and model |
| `0x620000` | App 2 (`ota_1`) | up to 6 MiB | Reserved for updates over the network |
| `0xC20000` | Alerts (`alerts`) | 256 KiB | The alerts that the board heard. RSED does not write here when it installs a detector |

A board with 8 MB of flash has the same parts with two apps of up to 3.8 MiB. A board with 4 MB has room for only one app of up to 3.6 MiB, so it cannot get updates over the network later. On the original ESP32, the bootloader starts at `0x1000`.

The app of Strix 4.0 is 1,904,064 bytes for this board. It contains three things:

- **The INT8 network**, a network file of 865,408 bytes. RSED makes it from `features_int8.tflite`, as [From the model to the network file](7-engine.md#from-the-model-to-the-network-file) explains.
- **The heads, the rules and the thresholds of both profiles**, as constants in C. `rsed build c-header` creates them from `spec.json`.
- **The program** that reads the audio, calculates the spectrum, runs the network and answers over USB.

RSED already has the model for the computer, so it stores the app without the network. Before a write, RSED converts the model for the chip and puts the two together. It then compares the SHA-256 of the result with the one from the build.

There is one program for each of three kinds of boards: ESP32-S3 with octal PSRAM, ESP32-S3 without it, and ESP32. RSED chooses the program and the partition table from what it reads on the board.

## What happens during a write

1. **Identify the board.** esptool restarts the chip in its download mode and reads the chip type, the revision, the flash size and the PSRAM. RSED stops if the firmware does not fit the board, or if Secure Boot or flash encryption is on.
2. **Look for a backup.** The chip calculates the MD5 of its whole flash. RSED compares it with the saved copies. The alert partition does not count, because the board writes to it on its own. If none matches, RSED copies the whole flash first, unless you decline.
3. **Choose what to replace.** If the board already has this partition table, RSED replaces only the active app. Otherwise it writes the whole area from `0x0` as well. RSED 0.24 and older used one app of 15 MiB. When RSED finds that table, it keeps the settings of the microphone and the alert pin. It clears the settings of any other firmware.
4. **Write.** The app goes first. The bootloader and the partition table go last.
5. **Check the bytes.** The chip calculates the MD5 of every part that was written, and RSED compares it with the MD5 on the computer.
6. **Check the detector.** The board restarts. The firmware checks the checksum of the network in its flash and compares the SHA-256 of its model with the one that the detector needs. RSED reads the result over USB and reports success only when the detector and the model are the expected ones.

If the cable comes loose during a write, the new app can be incomplete. The download mode is in the chip itself and not in the flash, so you can hold **BOOT**, connect USB again and repeat the write.

## A custom INT8 model

A custom model also needs no compiler. RSED has one finished program for each supported chip, and that program reads the model from a fixed place behind it.

| Position in the app partition | Content |
|---|---|
| Start | Program for the chip, at most 576 KiB |
| `0x90000` | Header of 144 bytes with the window, the hop, the sample rate and the SHA-256 of the model |
| After the header | The INT8 model, the threshold of each sound and the audio clip that the board repeats |

This write replaces only the app, so the board must already have a bootloader and a partition table from ESP-IDF. After the restart, RSED checks the SHA-256 and waits until the board has processed new windows. [Run your detector on an ESP32](../5-custom-detectors/6-run-on-esp32.md) has the steps and the limits.

## Your own firmware build

If you change the C code, compile it with ESP-IDF and write it with `idf.py flash`. That command also uses esptool. It does not make a backup and does not check the detector after the restart. [Build the ESP32 firmware](../7-development/6-firmware.md) has the commands.

## Find it in the code

| Step | File |
|---|---|
| Connection, backup, write and MD5 check | [`flash.py`](../../../src/rsed/deployment/flash.py) |
| Parts of the app and their SHA-256 | [`image.py`](../../../src/rsed/deployment/image.py) |
| Partition table and the place of the app | [`layout.py`](../../../src/rsed/deployment/layout.py) |
| Order of the steps and the check after the restart | [`jobs.py`](../../../src/rsed/deployment/jobs.py) |
| Functions for your own program | [`board.py`](../../../src/rsed/board.py) |
| Network file for the chip | [`network.py`](../../../src/rsed/deployment/network.py) |
| Compiled firmware and its SHA-256 | [`resources/esp32`](../../../src/rsed/resources/esp32) |

---

**Previous:** [How the board works alone](5-board-alone.md) · **Next:** [The RSED engine](7-engine.md)
