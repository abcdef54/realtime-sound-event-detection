# rsed_c — on-device (C) port of the hazard detector

Separate from the Python pipeline in `src/rsed/`. Target board: ESP32-S3 N16R8
(16 MB flash, 8 MB octal PSRAM), ESP-IDF v6.1.1.

```
rsed_c/
├── core/       portable C (no ESP32 code): rsed_mel.c, the log-mel front end (rsed_mel_tables.h is generated from
│               the Python front end); rsed_detector.c, the C port of rsed.detector (heads with context, calibrated
│               OR, k-of-n, fallback, onsets, relabelling, every site); models/<bundle>.h, generated from a bundle
│               (rsed build c-header)
├── firmware/   ESP-IDF project, three apps (idf.py -D RSED_APP=bench|serve|detect):
│   │             bench   times staged models, checks them against golden outputs
│   │             serve   audio over USB -> C mel -> models -> results back
│   │             detect  the complete detector of a bundle (default strix_3_2), every site on every window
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
PYTHONPATH=src .venv/bin/python -m rsed build c-header strix_3.2      # rsed_c/core/models/strix_3_2.h
PYTHONPATH=src .venv-export/bin/python rsed_c/host/stage_models.py src/rsed/metadata/detectors/strix_3.2/features_int8.tflite
. ~/esp/esp-idf/export.sh
(cd rsed_c/firmware && idf.py -B build_detect -D SDKCONFIG=build_detect/sdkconfig -D RSED_APP=detect \
    -D RSED_DETECTOR=strix_3_2 -p /dev/ttyACM0 flash)
PYTHONPATH=src:<dir with pyserial> .venv/bin/python -m rsed real-life board all --model strix_3.2
```

The board checks at start that the staged model is the bundle's feature model (sha256), and the replay refuses a
board that runs another bundle. Replay results: model_<bundle>_board.json per recording (a source of the review app,
`rsed real-life eval --source board`) and research/benchmark_results/esp32s3_detector/replay_<bundle>.json.

## Speed benchmark

```bash
PYTHONPATH=src .venv-export/bin/python rsed_c/host/stage_models.py \
    src/rsed/metadata/detectors/strix_3.2/features_int8.tflite        # any .tflite files
. ~/esp/esp-idf/export.sh
(cd rsed_c/firmware && idf.py build && idf.py -p /dev/ttyACM0 flash)
python rsed_c/host/collect_bench.py --label mylabel --out research/benchmark_results/esp32s3_latency
```

Results: [research/benchmark_results/esp32s3_latency](../research/benchmark_results/esp32s3_latency/README.md).
The serve app is built in its own build folder:
`idf.py -B build_serve -D SDKCONFIG=build_serve/sdkconfig -D RSED_APP=serve build`.

## Mel front end check

```bash
PYTHONPATH=src .venv/bin/python rsed_c/tests/check_mel.py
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
