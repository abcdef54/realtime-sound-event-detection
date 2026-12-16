# rsed_c — on-device (C) port of the hazard detector

Separate from the Python pipeline in `src/rsed/`. Target board: ESP32-S3 N16R8
(16 MB flash, 8 MB octal PSRAM), ESP-IDF v6.1.1.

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

The board runs a bundle of `src/rsed/metadata/detectors/` (spec.json, the int8 feature model and the heads); its PC
runtime is `rsed.detector`, and the C detector decides every window of the real-life corpus and the evaluation streams
exactly as it does (`rsed_c/tests/check_detector.py`).

## Detector on the board

```bash
.venv/bin/python -m rsed build c-header strix_4.0      # rsed_c/core/models/strix_4_0.h
.venv-export/bin/python rsed_c/host/stage_models.py src/rsed/metadata/detectors/strix_4.0/features_int8.tflite
. ~/esp/esp-idf/export.sh
(cd rsed_c/firmware && idf.py -B build_detect -D SDKCONFIG=build_detect/sdkconfig -D RSED_APP=detect \
    -D RSED_DETECTOR=strix_4_0 -p /dev/ttyACM0 flash)
.venv/bin/python -m rsed real-life board all --model strix_4.0
```

The board checks at start that the staged model is the bundle's feature model (sha256), and the replay refuses a
board that runs another bundle. Replay results: model_<bundle>_board.json per recording (a source of the review app,
`rsed real-life eval --source board`) and research/benchmark_results/esp32s3_detector/replay_<bundle>.json.

The default detector uses one core for inference. Build with `-D RSED_DETECT_DUAL_CORE=ON` to enable the ESP-NN worker on the second core. USB `INFO` reports the active core count in `inference_cores`, even if the worker could not start.

`INFO` also reports memory in bytes. `arena` is the tensor memory used inside the `arena_reserved` allocation. For both `internal` and `psram`, the fields give the total 8-bit heap, current free space, minimum free space since boot and largest free block. Read them after streaming to include runtime allocations.

[Strix 4.0 measurements and replay instructions](../research/benchmark_results/esp32s3_detector/strix_4.0/README.md)

## Speed benchmark

```bash
.venv-export/bin/python rsed_c/host/stage_models.py \
    src/rsed/metadata/detectors/strix_4.0/features_int8.tflite        # any .tflite files
. ~/esp/esp-idf/export.sh
(cd rsed_c/firmware && idf.py build && idf.py -p /dev/ttyACM0 flash)
python rsed_c/host/collect_bench.py --label mylabel --out research/benchmark_results/esp32s3_latency
```

The default optimized ESP32-S3 build batches the 3×3, stride-2 input convolution used by MN04 and MN05 into rows for ESP-NN's SIMD 1×1 kernel. This applies to both `bench` and `detect`. Set `-D RSED_S3_STEM=OFF` to benchmark the original ESP-NN path with the same staged models. The benchmark reports median and nearest-rank p95 over 20 warm INT8 invocations. With the packed kernel enabled, `STEM_CHECK` compares the intermediate layer and final model outputs outside the timed section.

The two-core benchmark also splits the early 1×1 convolution across spatial positions when its input and output shapes match. Set `-D RSED_S3_POINTWISE_SPLIT=OFF` to compare with the standard ESP-NN scheduling while keeping the input convolution optimization enabled. `POINTWISE_CHECK` verifies the split layer and all final outputs outside the timed section.

Results: [research/benchmark_results/esp32s3_latency](../research/benchmark_results/esp32s3_latency/README.md).

## Mel front end check

```bash
.venv/bin/python rsed_c/tests/check_mel.py
```

## Build and flash (WSL)

The board must be attached to WSL with usbipd-win (it appears as `/dev/ttyACM0`):

```powershell
# Windows PowerShell, keep the window open
& "C:\Program Files\usbipd-win\usbipd.exe" attach --wsl --busid 1-2 --auto-attach --unplugged
```

```bash
. ~/esp/esp-idf/export.sh
cd rsed_c/firmware
idf.py build
idf.py -p /dev/ttyACM0 flash monitor     # Ctrl+] leaves the monitor
```

If the board was powered up with BOOT held (download mode), `idf.py`'s reset after
flashing stays in download mode (`waiting for download`). Unplug and replug it
without holding BOOT; after a normal power-up the reset after flashing starts the app.

## Board check (step 0, 2026-11-29)

| | |
|---|---|
| Chip | ESP32-S3 rev v0.2, 2 cores, 239 MHz measured |
| Flash / PSRAM | 16 MB / 8 MB (8064 KB largest free block) |
| Internal heap | 380 KB free of 430 KB, largest block 288 KB |
