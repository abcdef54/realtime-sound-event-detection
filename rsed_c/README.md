# RSED on ESP32-S3

The `detect` firmware runs Strix 4.0 on an ESP32-S3 N16R8 (16 MB flash, 8 MB octal PSRAM). It takes 32 kHz mono int16 audio over native USB Serial/JTAG. Use `bench` only for timing and reference-output checks.

```
rsed_c/
├── core/       portable C (no ESP32 code): rsed_mel.c, the log-mel front end (rsed_mel_tables.h is generated from
│               the Python front end); rsed_detector.c, the C port of rsed.detector (heads with context, calibrated
│               OR, k-of-n, fallback, onsets, relabelling, every site); models/<bundle>.h, generated from a bundle
│               (rsed build c-header)
├── firmware/   ESP-IDF project, two apps (idf.py -D RSED_APP=bench|detect):
│   │             bench   times staged models, checks them against golden outputs
│   │             detect  the complete detector of a bundle (default strix_4_0), every site on every window; its
│   │                     MEL and MODEL commands return the board's int8 mel input and the feature model's output
│   ├── models/     staged .tflite + golden files (gitignored, made by host/stage_models.py)
│   └── variants/   extra sdkconfig defaults (e.g. a 32 KB data cache)
├── host/       PC-side tools
│   ├── stage_models.py     copy models into the firmware, make golden input/output pairs
│   ├── collect_bench.py    capture one bench pass from the serial port
│   └── gen_mel_tables.py   generate core/rsed_mel_tables.h
└── tests/      laptop tests (gcc): check_mel.py (C vs Python mel), check_detector.py (C vs rsed.detector on every
                window of the real-life corpus and the evaluation streams), detector_cli.c
```

## Detector on the board

If the board already runs the matching `detect` firmware, skip the build and go to [replay](#replay-a-recording). Otherwise, use the standalone project for Strix 4.0. The research workflow for regenerating the model and test fixtures is [below](#regenerate-the-reference-build).

### Choose a serial port

Use the board's native USB connector and a data cable. The port belongs to the OS running the tool. Replace the example port and bus ID with the values on your machine.

| Where you run RSED or ESP-IDF | How to find the port | Example |
|---|---|---|
| Windows PowerShell | Device Manager → Ports (COM & LPT) | `COM8` |
| Native Linux | Check `ls -l /dev/serial/by-id/` or `ls /dev/ttyACM*` | `/dev/ttyACM0` |
| WSL 2 | Attach the USB device from Windows, then check the Linux port inside WSL | `/dev/ttyACM0` |

**Only WSL 2 needs USB forwarding.** Install usbipd-win on Windows. In PowerShell, run `usbipd list` and find the ESP32's BUSID (native USB ID `303a:1001`). If it is not shared, run `usbipd bind --busid 1-1` once in administrator PowerShell. For flashing or CLI replay, run `usbipd attach --wsl --busid 1-1` in PowerShell if the board is shared but detached. The TUI can attach a single shared board automatically. To return it to Windows, close the WSL app and run `usbipd detach --busid 1-1`.

### Build and flash Strix 4.0

From the repository root, run `python3 rsed_c/host/package_embedded.py` on Linux or WSL, or `py -3 rsed_c/host/package_embedded.py` in PowerShell. Extract `exports/rsed-embedded-strix_4.0.zip`. The archive includes the trained model and generated header. No training data or Python ML packages are needed.

Open an **ESP-IDF 6.1 shell** in the extracted `rsed-embedded-strix_4.0` directory. Use the ESP-IDF terminal on Windows. On Linux or WSL, source the installation's `export.sh` if needed. The first build may download managed components.

```text
cd firmware
idf.py -D IDF_TARGET=esp32s3 -D RSED_APP=detect build
```

Close other serial applications. Flashing replaces the running firmware. Run **one** command from that same directory.

| Host | Flash command |
|---|---|
| Windows | `idf.py -p COM8 flash` |
| Linux or WSL | `idf.py -p /dev/ttyACM0 flash` |

### Replay a recording

Use the [Desktop installation](../README.md#quick-start) from the repository root. Open `rsed tui`, select Strix 4.0, and press `5`. The TUI discovers a single native ESP32 USB port and reads the firmware. Press `O` to choose a port manually. Press `S` to prepare and run the sample on the PC, then `B` to compare both devices.

For CLI replay, [prepare and run the sample on the PC](../README.md#run-a-detector-on-a-recording) first. Pass the actual port explicitly. The CLI uses the PC feature cache for comparison.

```powershell
.\.venv\Scripts\rsed.exe real-life board 01-home-hit-glass_break --model strix_4.0 --port COM8
```

```bash
.venv/bin/rsed real-life board 01-home-hit-glass_break --model strix_4.0 --port /dev/ttyACM0
```

The firmware checks the feature model hash at startup. Replay checks the bundle, model hashes, sound classes and profiles. It writes `model_strix_4.0_board.json` beside the recording. Use `all` as the target to replay the whole library and write `research/benchmark_results/esp32s3_detector/replay_strix_4.0.json`.

### Regenerate the reference build

Use this workflow to reproduce the research builds with golden inputs and outputs. Staging needs the Full Python environment on Linux or WSL, the MN01 checkpoint and the ESC-50 test clip. It replaces the contents of `rsed_c/firmware/models/`. In the repository root, with the Full environment active, run

```bash
rsed download-model --model mn01
rsed data download esc50
rsed build c-header strix_4.0
python rsed_c/host/stage_models.py src/rsed/metadata/detectors/strix_4.0/features_int8.tflite
```

Then open an ESP-IDF shell in `rsed_c/firmware`. Use the port from the table above. The following commands use the Linux example.

```bash
idf.py -B build_detect -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_detect/sdkconfig -D RSED_APP=detect -D RSED_DETECTOR=strix_4_0 build
idf.py -B build_detect -p /dev/ttyACM0 flash
```

The default detector uses one core for inference. Build with `-D RSED_DETECT_DUAL_CORE=ON` to enable the ESP-NN worker on the second core. USB `INFO` reports the active core count in `inference_cores`, even if the worker could not start.

`INFO` also reports memory in bytes. `arena` is the tensor memory used inside the `arena_reserved` allocation. For both `internal` and `psram`, the fields give the total 8-bit heap, current free space, minimum free space since boot and largest free block. Read them after streaming to include runtime allocations.

[Strix 4.0 measurements and replay instructions](../research/benchmark_results/esp32s3_detector/strix_4.0/README.md)

## Speed benchmark

Use the staged reference files above. The standalone ZIP contains only the detector app. In the repository's `rsed_c/firmware` directory, build `bench` separately. Substitute your port in both the flash and capture commands.

```bash
idf.py -B build_bench -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_bench/sdkconfig -D RSED_APP=bench build
idf.py -B build_bench -p /dev/ttyACM0 flash
```

From the repository root, in a Python environment with pyserial installed, run

```bash
python rsed_c/host/collect_bench.py --port /dev/ttyACM0 --label mylabel --out research/benchmark_results/esp32s3_latency
```

Flash `detect` again before using the TUI or replaying recordings.

The default optimized ESP32-S3 build batches the 3×3, stride-2 input convolution used by MN04 and MN05 into rows for ESP-NN's SIMD 1×1 kernel. This applies to both `bench` and `detect`. Set `-D RSED_S3_STEM=OFF` to benchmark the original ESP-NN path with the same staged models. The benchmark reports median and nearest-rank p95 over 20 warm INT8 invocations. With the packed kernel enabled, `STEM_CHECK` compares the intermediate layer and final model outputs outside the timed section.

The two-core benchmark also splits the early 1×1 convolution across spatial positions when its input and output shapes match. Set `-D RSED_S3_POINTWISE_SPLIT=OFF` to compare with the standard ESP-NN scheduling while keeping the input convolution optimization enabled. `POINTWISE_CHECK` verifies the split layer and all final outputs outside the timed section.

Results: [research/benchmark_results/esp32s3_latency](../research/benchmark_results/esp32s3_latency/README.md).

## Mel front end check

Run from the repository root on Linux or WSL with GCC and the Full profile.

```bash
.venv/bin/python rsed_c/tests/check_mel.py
```

## Troubleshooting

- If a port is busy, close the serial monitor (`Ctrl+]` in the ESP-IDF monitor) or other software using it.
- If Linux denies access, check the device's owner and group with `ls -l` and verify your account's group membership with `id`.
- If the port changes after reconnecting, use Auto in the TUI or update the CLI port. On WSL, check the current BUSID with `usbipd list`.
- If the board prints `waiting for download`, unplug it and reconnect without holding BOOT.

## Board check (step 0, 2026-11-29)

| | |
|---|---|
| Chip | ESP32-S3 rev v0.2, 2 cores, 239 MHz measured |
| Flash / PSRAM | 16 MB / 8 MB (8064 KB largest free block) |
| Internal heap | 380 KB free of 430 KB, largest block 288 KB |
