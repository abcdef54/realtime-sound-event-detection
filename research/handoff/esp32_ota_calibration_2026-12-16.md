# ESP32-S3 handoff · OTA and 24-hour site calibration · 2026-12-16

**Status — feasibility checked. Implementation is pending.** The user wants over-the-air updates and automatic tuning during the first 24 hours at the installation site. They welcome architectural changes. The last request was to preserve this plan for the next session. No firmware, partition table, model or deployed settings changed during this study.

Baseline at review time was RSED **0.6.1**, commit `57d7166` on `feat/zero-shot-listener`, with **Strix 4.0**. Keep one model with separate Quiet (`home`) and Hospital (`hospital`) profiles. The last fix pads short file replays with trailing silence and leaves live streaming unchanged. Preserve USB replay, PC comparison and the English and Vietnamese TUI.

## Start here when implementation begins

**P0 first.** Separate the blocking USB loop in [detect.cc](../../rsed_c/firmware/main/detect.cc) from audio buffering, inference and alert delivery. Keep USB as a reproducible test input. Introduce a runtime site configuration with immutable factory defaults, a version and detector fingerprint, validation, persistence and recovery after an interrupted write. Keep local configuration separate from the shipped model so the host can verify and reproduce the effective settings.

Verify unchanged Quiet and Hospital decisions and onsets on the same 98 recordings, including resets between clips. Check short files, partial final hops, missing or incompatible settings and power loss during a configuration change. Update the [Embedded ZIP packager](../../rsed_c/host/package_embedded.py) when splitting firmware sources.

The following sequence and version numbers are proposals. The user prefers a verified version bump, commit and push per completed phase, and handles merges into `main`.

| Phase | Proposed RSED | Scope |
|---|---|---|
| P0 | 0.7.0 | Modular firmware, configuration storage and parity checks |
| P1 | 0.8.0 | Standalone I2S microphone, continuous capture and dropped-sample monitoring |
| P2 | 0.9.0 | Wi-Fi provisioning, signed HTTPS OTA, boot self-test and rollback |
| P3 | 0.10.0 | Compare calibration methods offline and define acceptance criteria |
| P4 | 0.11.0 | On-device 24-hour observation, trial profile and reversible activation |
| P5 | 1.0.0 | TUI device health, update status, calibration progress/history and endurance tests |

## OTA feasibility

The ESP32-S3 N16R8 has 16 MiB flash and 8 MiB PSRAM. The [current partition table](../../rsed_c/firmware/partitions.csv) has one 15 MiB factory slot. Plan a one-time USB migration with backup and recovery testing. ESP-IDF's partition generator validated this **candidate** in memory, leaving 3.875 MiB unused. It has never been flashed.

| Partition | Offset | Size |
|---|---|---|
| nvs | 0x9000 | 24 KiB |
| phy_init | 0xf000 | 4 KiB |
| otadata | 0x10000 | 8 KiB |
| site_cfg (NVS) | 0x12000 | 56 KiB |
| ota_0 | 0x20000 | 6 MiB |
| ota_1 | 0x620000 | 6 MiB |

Initially ship firmware and embedded detector together. Download to the inactive slot, verify the server and image signature, reboot, check model integrity and run an inference self-test before confirming the new image. Keep the last working image and compatible settings available for rollback. Apply validated site settings without rebooting. Independent model downloads can come later.

The [one-core benchmark](../benchmark_results/esp32s3_detector/strix_4.0/README.md) measured a 1.35 MiB image, 344 ms median compute per one-second hop, 107,395 B free internal heap and 7,208,584 B free PSRAM after 31 clips. USB replay excludes microphone capture. Measure internal RAM, audio gaps and worst-case timing with Wi-Fi, TLS and flash writes active. Account for reboot downtime.

Espressif references include [OTA and rollback](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/ota.html), [HTTPS and image verification](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/esp_https_ota.html) and [flash concurrency](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_flash/spi_flash_concurrency.html).

## Calibration feasibility and evidence

Start detection immediately with the selected factory profile. Observe 24 hours of valid input locally, accounting for gaps and restarts. Keep aggregate statistics or bounded score histories and avoid retaining raw conversations. At one hop per second, eight float32 scores per window cost about 2.64 MiB per day per profile. Raw 32 kHz mono int16 audio would cost 5.53 GB. Test whether summaries preserve episode timing and rule history.

The [C detector](../../rsed_c/core/rsed_detector.c) supports four sites and shares the neural network and head computations. A temporary PC test duplicated both profiles, then changed one copy's glass primary threshold to 0.95. The trial output changed on 69 windows. Both original profiles stayed byte-identical across all 5,909 cached windows from 98 recordings. This tests isolation on the host. Firmware and host protocol support for additional profiles still need work.

**Do not automatically promote the existing calibration algorithm unchanged.** In an offline Strix 4.0 experiment, [calibrate](../../src/rsed/detector/calibration.py) refit primary and fallback thresholds for each class at the existing 0.0625 episodes/hour budget per class per branch. All other parameters, including early alerts, stayed fixed. Results below compare shipped → recalibrated on the original cached PC features, before the newer C frontend. Class-aware recall counts use 355 labeled events.

| Profile | Calibration hours | Background validation | Recall @5s | Recall @any |
|---|---:|---|---:|---:|
| Quiet | 23.97 | 7 → 8 alerts in 13.58 h | 287 → 287 | 305 → 307 |
| Hospital | 23.85 | 4 → 5 alerts in 6.47 h | 251 → 240 | 272 → 266 |

To reproduce, use the [release verification data path](../benchmark_results/labelled_hazards/strix_4.0/verify.py), [background selection](../benchmark_results/labelled_hazards/glass_retrain/evaluate.py) and [event matching](../../src/rsed/reallife/evaluate.py). Use the original `features_strix_4.0.npz` caches. SINS and screened CochlScene are proxies. These results cannot establish performance at a new installation.

For P3, compare bounded per-class adjustments against unchanged profiles. Include primary, fallback and early alerts in the combined evaluation. A real day may contain genuine events. Unlabeled alert counts alone cannot measure false alarms or recall. Keep the trial silent while the original profile delivers alerts. Validate on separate background days and labeled events, reject unreliable candidates and support restoring defaults.

Open decisions include the microphone and wiring, Wi-Fi setup, update hosting and signing-key ownership, acceptable downtime and calibration acceptance limits.
