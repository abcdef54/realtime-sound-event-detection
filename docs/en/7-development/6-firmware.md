# Build the ESP32 firmware

[Documentation](../README.md) › Part 7. Development › Page 6 of 10 · [Tiếng Việt](../../vi/7-development/6-firmware.md)

The detector firmware runs on an ESP32-S3 with 4 MB of flash or more. It also builds for the original ESP32, but no real board has run that build yet. The network runs in [the RSED engine](../8-how-it-works/7-engine.md).

The PC sends 32 kHz mono audio as signed 16-bit samples over USB. The board evaluates the Quiet and Hospital profiles. It can also listen with [its own I2S or PDM microphone](#microphone-on-the-board).

## Detector on the board

| Current setup | Next step |
|---|---|
| The board already runs the matching `detect` firmware | [Replay a recording](#replay-a-recording) |
| The board is new or runs different firmware | [Install from the Desktop app](../4-esp32/2-install-a-detector.md#step-2-choose-a-detector-to-install) or with `rsed board install strix_4.0`, or [find the serial port](#choose-a-serial-port) and [build and flash Strix](#build-and-flash-strix-40) |
| You changed the C code or a detector | [Build from the repository](#build-from-the-repository) |
| You changed the engine | [Check the engine on the computer](#check-the-engine-on-the-computer) first |
| You want to time a network with TensorFlow Lite Micro | [Run the speed benchmark](#speed-benchmark) |

### Choose a serial port

Use the board's native USB connector and a data cable. The port belongs to the OS running the tool. Replace the example port and bus ID with the values on your machine.

| Where you run RSED or ESP-IDF | How to find the port | Example |
|---|---|---|
| Windows PowerShell | Device Manager → Ports (COM & LPT) | `COM8` |
| Native Linux | Check `ls -l /dev/serial/by-id/` or `ls /dev/ttyACM*` | `/dev/ttyACM0` |
| WSL 2 | Attach the USB device from Windows, then check the Linux port inside WSL | `/dev/ttyACM0` |

#### Forward USB to WSL 2

Skip these steps on native Windows and Linux. While WSL holds the device, Windows cannot use its COM port.

1. Install usbipd-win on Windows.
2. In PowerShell, run `usbipd list`. Find the BUSID for the native USB device `303a:1001`. Replace `1-1` below with that BUSID.
3. If the device is unshared, run `usbipd bind --busid 1-1` once in administrator PowerShell.
4. For flashing or command-line replay, run `usbipd attach --wsl --busid 1-1` if the device is detached. The dashboard can attach a single shared board automatically.
5. After use, close the WSL app. Run `usbipd detach --busid 1-1` to return the device to Windows.

### Build and flash Strix 4.0

The standalone ZIP includes the network and all C code. You need ESP-IDF 6.1 to build it and [RSED Desktop](../1-get-started/2-installation.md) to create it, because the script converts the model for the chip.

1. From the repository root, with the environment of RSED Desktop active, run `python rsed_c/host/package_embedded.py`.
2. Extract `exports/rsed-embedded-strix_4.0.zip`.
3. Open an ESP-IDF 6.1 shell in the extracted `rsed-embedded-strix_4.0` directory. On Windows, use the ESP-IDF terminal. On Linux or WSL, source the installation's `export.sh` if needed.
4. Build the firmware. The first build may download managed components.

```text
cd firmware
idf.py -D IDF_TARGET=esp32s3 -D RSED_APP=detect build
```

This command is for an ESP32-S3 with 16 MB of flash and octal PSRAM. The `README.md` in the ZIP has the command for the other ESP32-S3 modules.

**Flashing replaces the firmware on the selected board and makes no backup.** Run `rsed board backup` first if you need the old firmware. Check the port and close other serial applications. Run the command for your host from the same `firmware` directory.

| Host | Flash command |
|---|---|
| Windows | `idf.py -p COM8 flash` |
| Linux or WSL | `idf.py -p /dev/ttyACM0 flash` |

### Replay a recording

Install [RSED Desktop](../1-get-started/2-installation.md). Return to the repository root.

1. Run `rsed tui` and select **Strix 4.0** under **Detectors**.
2. Press **5**. The dashboard reads the firmware from a single native ESP32 USB port. If it finds several boards, press **O** to choose one.
3. Press **S** to run the sample on the PC.
4. In **Recordings**, select the sample and press **B** to compare both devices. Press **D** to show only mismatches.

For CLI replay, [prepare and run the sample on the PC](../3-commands-and-python/1-command-line.md#step-4-save-a-recording-and-review-it-in-the-browser) first. The command finds a single board. Add `--port` if several are connected. The CLI uses the PC feature cache for comparison.

```powershell
.\.venv\Scripts\rsed.exe real-life board glass_break --model strix_4.0
```

```bash
.venv/bin/rsed real-life board glass_break --model strix_4.0
```

The firmware checks the feature model hash at startup. Replay checks the bundle, model hashes, sound classes and profiles. It writes `predictions/<id>/model_strix_4.0_board.json` in the active workspace. Use `all` as the target to replay the whole library and write `results/real_life/.benchmarks/replay_strix_4.0.json`.

### Microphone on the board

[Desktop](../4-esp32/3-board-microphone.md#step-1-connect-a-microphone-to-the-board) and the command `rsed board mic` set the pins, the gain and the alert output. The [support page](../6-reference/8-hardware.md#microphones-on-the-esp32) lists the microphones. [detect.cc](../../../rsed_c/firmware/main/detect.cc) documents the USB requests, and [mic_input.h](../../../rsed_c/firmware/main/mic_input.h) reads the audio.

| Property | Behavior |
|---|---|
| New board | No microphone. The firmware writes nothing to flash until you save a setting |
| Saved settings | Stored in the `nvs` partition. They survive the installation of another detector |
| Audio from the PC | Pauses the microphone. It starts again after 10 seconds without a request |
| USB | The board only answers requests. A missing PC never blocks it |

`check_board_mic.py` tests both inputs without a microphone. I2S1 plays a known signal on the data pin and I2S0 records it. **Disconnect the microphone first**, because two outputs on one pin can damage it. The board must run a built-in detector.

```bash
python rsed_c/host/check_board_mic.py --port /dev/ttyACM0
```

On 19 December 2026 the Strix 4.0 image passed for I2S and PDM on both channels. The coherence with the source was 1.0000, all 23 windows equaled a USB replay of the same audio, and no audio was lost.

### Wi-Fi

[wifi.h](../../../rsed_c/firmware/main/wifi.h) joins the network that `rsed board wifi` saved.

| Property | Behavior |
|---|---|
| New board | No network. The firmware does not load the Wi-Fi driver |
| Core | The Wi-Fi and network tasks run on core 1. The analysis runs on core 0 |
| Lost connection | The board tries again after 1, 2, 4 seconds and so on, at most 5 minutes apart |
| Time | The board asks `pool.ntp.org` when it gets an address |
| Password | Stored in the `nvs` partition without encryption. A new network or `--forget` removes it from the flash |

### MQTT

[mqtt.h](../../../rsed_c/firmware/main/mqtt.h) sends the alerts to the server that `rsed board mqtt` saved. [mqtt_message.h](../../../rsed_c/firmware/main/mqtt_message.h) creates the topics and the JSON. To follow the rules of another server, change that file and [the description of the messages](../6-reference/10-mqtt-messages.md).

| Property | Behavior |
|---|---|
| New board | No server. The firmware does not start the MQTT task |
| Client | The component `espressif/mqtt`, because ESP-IDF 6 no longer includes it. `dependencies.lock.esp32s3` and `dependencies.lock.esp32` fix the version |
| Reading the alerts | The PC and the server have separate read positions in `alert_log.h`. The first server starts with the next alert. Another server in its place gets the waiting alerts, unless `--forget` came first |
| Confirmation | The task sends up to 16 alerts, or 4 on a board without PSRAM, and waits at most 20 seconds for all confirmations. One record in flash then marks them as sent. Without the confirmations, it connects again and repeats them |
| Lost connection | The board tries again after 1, 2, 4 seconds and so on, at most 60 seconds apart |
| Certificates | `CONFIG_MBEDTLS_HAVE_TIME_DATE` must stay on. Without it, the board accepts expired certificates |
| Memory | TLS and the MQTT buffers use PSRAM. On a board without PSRAM they use internal RAM, and TLS keeps its large buffers only while a message is on its way |
| Login | Stored in the `nvs` partition without encryption. A new server or `--forget` removes it from the flash |

**Keep the USB task above the alert task and the MQTT tasks on core 1.** The USB driver of ESP-IDF drops bytes without an error when its buffer is full. With equal priorities, TLS kept the core long enough to lose requests of the PC.

## Troubleshooting

- If a port is busy, close the serial monitor (`Ctrl+]` in the ESP-IDF monitor) or other software using it.
- If Linux denies access, check the device's owner and group with `ls -l` and verify your account's group membership with `id`.
- If the port changes after reconnecting, use Auto in the TUI or omit `--port`. On WSL, check the current BUSID with `usbipd list`.
- If the board prints `waiting for download`, unplug it and reconnect without holding BOOT.

## Build from the repository

Use this workflow after you change the C code. It needs the environment of RSED Desktop and an ESP-IDF 6.1 shell.

1. In the repository root, create the network file for the chip. If you changed the detector, run `rsed build c-header strix_4.0` first.

```bash
python rsed_c/host/gen_net.py esp32s3 src/rsed/resources/detectors/strix_4.0/features_int8.tflite rsed_c/firmware/models/network.net
```

2. In `rsed_c/firmware`, build the firmware and write it to the board.

```bash
idf.py -B build_detect -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_detect/sdkconfig -D RSED_APP=detect -D RSED_DETECTOR=strix_4_0 build
idf.py -B build_detect -p /dev/ttyACM0 flash
```

These commands are for an ESP32-S3 with 16 MB of flash and octal PSRAM. For another board, add `-D "SDKCONFIG_DEFAULTS=..."` to the first `idf.py` command, with these files in this order. Use a new build folder for each board.

| Board | Files |
|---|---|
| ESP32-S3 without octal PSRAM, 16 MB of flash | `sdkconfig.defaults;variants/internal_ram.defaults` |
| ESP32-S3 with octal PSRAM, 8 MB of flash | `sdkconfig.defaults;variants/flash_8mb.defaults` |
| ESP32-S3 without octal PSRAM, 8 MB of flash | `sdkconfig.defaults;variants/internal_ram.defaults;variants/flash_8mb.defaults` |
| ESP32 with 4 MB of flash | `sdkconfig.defaults;variants/internal_ram.defaults;variants/esp32.defaults;variants/flash_4mb.defaults` |

For 4 MB of flash, use `variants/flash_4mb.defaults` in place of `variants/flash_8mb.defaults`. For the original ESP32, also write `esp32` in place of `esp32s3` in both commands. A network file for one chip does not run on the other.

### What INFO reports

The USB request `INFO` describes the running firmware. It reports memory in bytes. `arena` is the working memory of the engine. `arena_reserved` has the same value, and older firmware used it for a larger reserved block. `inference_cores` is always 1. For both `internal` and `psram`, the fields give the total 8-bit heap, current free space, minimum free space since boot and largest free block. Read them after streaming to include runtime allocations.

`restart` in `INFO` names the cause of the last start: `power`, `usb`, `watchdog`, `crash`, `voltage`, `software` or `other`. `uptime_s` counts the seconds since then. `events` counts the alerts in flash that the PC has not read. `alert_log` is `ok` or `error`. `wifi` and `mqtt` give the state of each connection. `alerts_lost` counts the unread alerts since power-on that newer ones replaced, that belong to a detector with other names, or that the board could not write. It stays 0 in normal use. The `detect` app starts the task watchdog in `watchdog_start`. A new task that must not hang calls `esp_task_wdt_add` and then `esp_task_wdt_reset` after each piece of work. The `bench` and `waveform` apps do not use the task watchdog.

[Strix 4.0 measurements and replay instructions](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md)

### Rebuild the images in Desktop

Desktop ships one build for each built-in detector and each kind of board, without dates or local paths. The kinds are the ESP32-S3 with octal PSRAM, the ESP32-S3 without it, and the ESP32. In an ESP-IDF 6.1.1 shell run the following commands from the repository root. Name every detector, because `package.py` replaces the complete set.

```bash
bash rsed_c/firmware/release.sh .venv/bin/python build/firmware bubo_3.5 strix_3.5 strix_3.6 strix_3.7_quiet strix_3.8 strix_4.0 tyto_3.5 tyto_3.6
python rsed_c/firmware/package.py build/firmware
```

`release.sh` builds the three kinds at the same time. `KINDS=esp32` builds only one of them. `package.py` checks the target and the detector hash, then updates `src/rsed/resources/esp32`. It stores each app without its network, because Desktop creates the network from the model before it writes the app. A build in another folder changes the ELF hash that ESP-IDF stores and the image checksums, but not the code. Test the images on a board before you commit them.

## Check the engine on the computer

These scripts compile the C code of the engine with GCC and compare it with TensorFlow Lite Micro, byte by byte, for both layouts of the network file. They need Linux or WSL and the Full profile.

```bash
python rsed_c/tests/check_net.py strix_4.0
python rsed_c/tests/check_stream.py strix_4.0
```

`check_net.py` compares the network. `check_stream.py` compares the complete path from the audio to the features, with streams that start at random moments. Without a recording as argument, both use the samples of the package. The computer runs the portable C loops. The assembly for the chips needs a board or an emulator, so replay a recording on the board after you change it.

## Speed benchmark

The `bench` application times a network with TensorFlow Lite Micro and ESP-NN. It does not use the RSED engine. The time of the RSED engine is in the result of each [replay](#replay-a-recording).

First create the model files with reference inputs and outputs. This step needs the Full profile on Linux or WSL, the MN01 checkpoint and the ESC-50 test clip. It replaces the contents of `rsed_c/firmware/models/`. Run in the repository root

```bash
rsed download-model --model mn01
rsed data download esc50
python rsed_c/host/stage_models.py src/rsed/resources/detectors/strix_4.0/features_int8.tflite
```

In `rsed_c/firmware`, build `bench` with a large data cache, because TensorFlow Lite Micro keeps its tensors in PSRAM. Substitute your port in both the flash and capture commands.

```bash
idf.py -B build_bench -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_bench/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/tflm.defaults" -D RSED_APP=bench build
idf.py -B build_bench -p /dev/ttyACM0 flash
```

From the repository root, in a Python environment with pyserial installed, run

```bash
python rsed_c/host/collect_bench.py --port /dev/ttyACM0 --label mylabel --out results/esp32s3_latency
```

Flash `detect` again before using the TUI or replaying recordings.

The default build of `bench` batches the 3×3, stride-2 input convolution used by MN04 and MN05 into rows for ESP-NN's SIMD 1×1 kernel. Set `-D RSED_S3_STEM=OFF` to benchmark the original ESP-NN path with the same staged models. The benchmark reports median and nearest-rank p95 over 20 warm INT8 invocations. With the packed kernel enabled, `STEM_CHECK` compares the intermediate layer and final model outputs outside the timed section.

The two-core benchmark also splits the early 1×1 convolution across spatial positions when its input and output shapes match. Set `-D RSED_S3_POINTWISE_SPLIT=OFF` to compare with the standard ESP-NN scheduling while keeping the input convolution optimization enabled. `POINTWISE_CHECK` verifies the split layer and all final outputs outside the timed section.

See the [ESP32-S3 latency measurements](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md).

## Mel front end check

Run from the repository root on Linux or WSL with GCC and the Full profile.

```bash
.venv/bin/python rsed_c/tests/check_mel.py
```

## Firmware and host tools

| Path | Purpose |
|---|---|
| [core](../../../rsed_c/core) | The RSED engine, the audio spectrum and the alert rules in C, with assembly loops for the ESP32 and the ESP32-S3. `rsed build c-header` generates model headers. |
| [firmware](../../../rsed_c/firmware) | ESP-IDF project. The `detect` app exposes the audio features through `MEL` and `MODEL`. The `bench` app times staged models with TensorFlow Lite Micro. `variants` contains the settings for each kind of board. |
| [host](../../../rsed_c/host) | `gen_net.py` creates the network file of the engine. `package_embedded.py` creates the standalone ZIP. `stage_models.py` prepares models and reference data for `bench`. `collect_bench.py` reads serial results. `gen_mel_tables.py` generates the spectrum tables. `check_board_mic.py` tests the microphone inputs of a board. |
| [tests](../../../rsed_c/tests) | `check_net.py` and `check_stream.py` compare the engine with TensorFlow Lite Micro. `check_mel.py` and `check_detector.py` compare the C code with Python. |

## Standalone INT8 firmware

Desktop includes the images built from [standalone](../../../rsed_c/standalone). Follow the [deployment and restore guide](../5-custom-detectors/6-run-on-esp32.md#use-the-app) to test a classifier on audio stored in flash. The INFO request reads results. No input, model upload or clock from the host is required at runtime.

Command 9 accepts one quantized input window for the model already in flash and returns its scores and invocation time. The local audio loop resumes after each request or input timeout. The desktop verifies the model ID and SHA-256 before sending audio.

### Rebuild app images

Use an ESP-IDF 6.1.1 shell with the toolchains for your targets. From the repository root run the following commands in Bash. The temporary directory keeps each chip's dependency lock, sdkconfig and build products separate. They produce app images only. Keep the existing bootloader and partition table.

~~~bash
set -e
out=$(mktemp -d)
for profile in esp32 esp32s2 esp32s3 esp32s3-octal esp32c2 esp32c3 esp32c5 esp32c6 esp32c61 esp32h2 esp32p4
do
    cp -R rsed_c/standalone "$out/$profile"
    chip=$(echo "$profile" | cut -d- -f1)
    defaults=sdkconfig.defaults
    if [ "$profile" = esp32s3-octal ]
    then
        defaults="sdkconfig.defaults;octal.defaults"
    fi
    (cd "$out/$profile" && idf.py -D IDF_TARGET="$chip" -D SDKCONFIG_DEFAULTS="$defaults" build)
done
python rsed_c/standalone/package.py "$out"
~~~

The packaging script updates the binaries and SHA-256 index in the Desktop source tree. Reinstall Desktop before testing. Each binary occupies at most 0x90000 bytes. The packer appends a 144-byte header, a 16-byte-aligned TFLite graph, float32 class thresholds and mono PCM16. The firmware reads the payload from its running application partition. Do not flash a bare app binary without the payload.

## Download only the firmware files

To build Strix 4.0 without the other files of the repository, create the standalone ZIP with these commands.

```bash
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set rsed_c/core rsed_c/firmware rsed_c/host src/rsed/deployment src/rsed/resources/detectors/strix_4.0
python3 -m venv .venv
.venv/bin/pip install numpy ai-edge-litert
PYTHONPATH=src .venv/bin/python rsed_c/host/package_embedded.py
```

In PowerShell, replace the last three commands with these.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\pip.exe install numpy ai-edge-litert
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe rsed_c/host/package_embedded.py
```

Extract `exports/rsed-embedded-strix_4.0.zip` and follow the ESP-IDF 6.1 build instructions inside.

---

**Previous:** [Rebuild a built-in detector](5-rebuild-a-detector.md) · **Next:** [Test firmware Waveform v1](7-waveform-firmware.md)
