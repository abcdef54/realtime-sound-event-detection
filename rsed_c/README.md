# rsed_c — on-device (C) port of the hazard detector

Separate from the Python pipeline in `src/rsed/`. Target board: ESP32-S3 N16R8
(16 MB flash, 8 MB octal PSRAM), ESP-IDF v6.1.1.

```
rsed_c/
└── firmware/   ESP-IDF project (currently: step 0 board check)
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
