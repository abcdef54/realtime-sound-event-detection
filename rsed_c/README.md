# rsed_c — on-device (C) port of the hazard detector

Separate from the Python pipeline in `src/rsed/`. Target board: ESP32-S3 N16R8
(16 MB flash, 8 MB octal PSRAM), ESP-IDF v6.1.1.

```
rsed_c/
├── core/       portable C (no ESP32 code): rsed_mel.c, the log-mel front end
│               (rsed_mel_tables.h is generated from the Python front end); rsed_detector.c, heads,
│               scores, k-of-n, fallback, alerts; models/<name>.h, frozen detectors (host/gen_detector.py)
├── deployed/   metadata of the deployed int8 detectors (columns, hazards, thresholds, quantisation)
├── firmware/   ESP-IDF project, two apps (idf.py -D RSED_APP=bench|serve):
│   │             bench  times staged models, checks them against golden outputs (step 1)
│   │             serve  audio over USB -> C mel -> models -> results back (step 2)
│   ├── models/     staged .tflite + golden files (gitignored, made by host/stage_models.py)
│   └── variants/   extra sdkconfig defaults (e.g. a 32 KB data cache)
├── host/       PC-side tools
│   ├── stage_models.py     copy models into the firmware, make golden input/output pairs
│   ├── collect_bench.py    capture one bench pass from the serial port
│   ├── deployed_heads.py   Tyto 1 Refit / Strix 1 Folded heads as one linear form
│   ├── export_deployed.py  export the deployed detectors to float32 / int8 TFLite
│   ├── gen_mel_tables.py   generate core/rsed_mel_tables.h
│   ├── make_testset.py     re-render 296 SINS test windows as int16 + FP32 references
│   └── parity.py           stream the test set through the serve app and compare
└── tests/      laptop tests: check_mel.py builds core/ with gcc and compares with Python
```

## Speed benchmark (step 1)

```bash
E=exports/calib_neutral
PYTHONPATH=src .venv-export/bin/python rsed_c/host/stage_models.py \
    $E/mn02_w2s_backbone_int8.tflite $E/mn04_w2s_backbone_int8.tflite   # any .tflite files
. ~/esp/esp-idf/export.sh
(cd rsed_c/firmware && idf.py build && idf.py -p /dev/ttyACM0 flash)
python rsed_c/host/collect_bench.py --label mylabel --out research/benchmark_results/esp32s3_latency
```

Results: [research/benchmark_results/esp32s3_latency](../research/benchmark_results/esp32s3_latency/README.md).

## Same-answers check (step 2)

See [research/benchmark_results/esp32s3_parity](../research/benchmark_results/esp32s3_parity/README.md)
for the commands and results. The serve app is built in its own build folder:
`idf.py -B build_serve -D SDKCONFIG=build_serve/sdkconfig -D RSED_APP=serve build`.

## Complete detector (step 3)

```bash
PYTHONPATH=src .venv/bin/python rsed_c/host/gen_detector.py "Strix 2"      # -> core/models/strix_2.h
PYTHONPATH=src .venv/bin/python rsed_c/tests/check_detector.py             # C vs Python on the laptop
PYTHONPATH=src .venv-export/bin/python rsed_c/host/stage_models.py exports/features/strix_w2s_int8.tflite
(cd rsed_c/firmware && idf.py -B build_detect -D SDKCONFIG=build_detect/sdkconfig \
    -D RSED_APP=detect -D RSED_DETECTOR=strix_2 -p /dev/ttyACM0 flash)
PYTHONPATH=src:<pyserial+pyloudnorm> .venv-export/bin/python rsed_c/host/replay.py
```

Results: [research/benchmark_results/esp32s3_detector](../research/benchmark_results/esp32s3_detector/README.md).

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
