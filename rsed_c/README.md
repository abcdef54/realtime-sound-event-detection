# rsed_c — on-device (C) port of the hazard detector

Separate from the Python pipeline in `src/rsed/`. Target board: ESP32-S3 N16R8
(16 MB flash, 8 MB octal PSRAM), ESP-IDF v6.1.1.

```
rsed_c/
├── core/       portable C (no ESP32 code): rsed_mel.c, the log-mel front end (rsed_mel_tables.h is generated from
│               the Python front end); rsed_detector.c, linear heads, scores, k-of-n, fallback and alert onsets of
│               the generation 2 decision chain, the base for the generation 3.2 port
├── firmware/   ESP-IDF project, three apps (idf.py -D RSED_APP=bench|serve|detect):
│   │             bench   times staged models, checks them against golden outputs
│   │             serve   audio over USB -> C mel -> models -> results back
│   │             detect  the complete detector (waits for the 3.2 port: its generated detector header is gone)
│   ├── models/     staged .tflite + golden files (gitignored, made by host/stage_models.py)
│   └── variants/   extra sdkconfig defaults (e.g. a 32 KB data cache)
├── host/       PC-side tools
│   ├── stage_models.py     copy models into the firmware, make golden input/output pairs
│   ├── collect_bench.py    capture one bench pass from the serial port
│   └── gen_mel_tables.py   generate core/rsed_mel_tables.h
└── tests/      laptop tests: check_mel.py builds core/ with gcc and compares with the Python front end
```

The detector the board will run is a bundle of `src/rsed/metadata/detectors/` (spec.json, the int8 feature model and
the heads); its PC runtime is `rsed.detector`. Generation 3.2 needs on top of the generation 2 chain: the adult
crying head on [features, 4 extra outputs] with a 2-window mean, the baby cry head, the calibrated-OR explosion score
with per-site offsets, the log-odds fallback with equal weights, and the relabelling rules.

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
