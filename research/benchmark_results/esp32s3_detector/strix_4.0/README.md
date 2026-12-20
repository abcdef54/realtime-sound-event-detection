# Strix 4.0 on ESP32-S3 · 16 December 2026

## 98 real-life recordings

**The default one-core build processed all 5,909 windows within the one-second budget.** Median compute time was 344.404 ms, p95 was 344.502 ms and the maximum was 383.517 ms. This includes 98 first windows and 48 short final hops that required a full mel calculation. Free heap was unchanged from the start to the end of this run.

The PC streamed 99.8 minutes of mono 32 kHz INT16 audio over USB. The board spent 34.0 minutes computing. The replay took 48.0 minutes including transfers and host work. Both platforms used the same recordings and 355 labeled events.

| Profile | Platform | Recall @5s | Recall @any | Alert precision | F1 @5s | F1 @any |
|---|---|---:|---:|---:|---:|---:|
| Quiet | PC | 287 (80.85%) | 305 (85.92%) | 314/448 (70.09%) | 75.08% | 77.20% |
| Quiet | ESP32-S3 | 284 (80.00%) | 303 (85.35%) | 313/442 (70.81%) | 75.13% | 77.41% |
| Hospital | PC | 251 (70.70%) | 272 (76.62%) | 291/385 (75.58%) | 73.06% | 76.10% |
| Hospital | ESP32-S3 | 244 (68.73%) | 270 (76.06%) | 291/375 (77.60%) | 72.90% | 76.82% |

Recall uses [class-aware matching](../../../../src/rsed/reallife/evaluate.py). The five-second deadline is measured on the audio timeline. @any keeps the event overlap rule without the deadline. [Alert precision](verdicts.json) uses listener judgments where available and [infers the rest from labels](../../../../src/rsed/reallife/verdicts.py), including 135 Quiet and 127 Hospital alerts on the board. F1 is the harmonic mean of alert precision and event recall. These recordings were used for tuning. The replay tests a USB audio stream and does not establish performance with a live microphone or at a new hospital.

### Where the PC and board differ

| Comparison | Quiet | Hospital |
|---|---:|---:|
| Events detected by both within 5 s | 283 | 243 |
| Detected within 5 s by PC only / board only | 4 / 1 | 8 / 1 |
| Detected at any matching time by PC only / board only | 2 / 0 | 3 / 1 |
| Windows with at least one different firing decision | 185 | 181 |
| Different firing decisions or alert onsets given identical board features | 0 | 0 |

The board's features differed from the PC's in 2,094 windows. Running Python on the board's own features reproduced all firing decisions and alert onsets. The differences therefore arise before the decision rules. [Earlier measurements](../README.md) traced similar differences to FFT rounding before input quantization. This replay did not isolate individual FFT operations.

## One or two inference cores

Both builds ran [25 November samples](../../../model_timeline/web-reports/2026-11-30/audio) and [six December samples](../../../model_timeline/web-reports/2026-12-16/audio) in the same order. These 309 seconds of public audio make the timing test reproducible without the full evaluation corpus. Each build ran 31 first windows and 247 subsequent windows. The device evaluated Quiet and Hospital together every second.

| Stage | One core median | One core p95 | Two cores median | Two cores p95 |
|---|---:|---:|---:|---:|
| Streaming mel | 41.418 ms | 41.424 ms | 41.430 ms | 41.436 ms |
| Input quantization and MN04 | 301.259 ms | 301.369 ms | 276.017 ms | 276.664 ms |
| Heads and rules for both profiles | 1.681 ms | 1.690 ms | 1.717 ms | 1.726 ms |
| **Streaming total** | **344.360 ms** | **344.466 ms** | **319.175 ms** | **319.801 ms** |
| First window total | 383.132 ms | 383.245 ms | 357.963 ms | 358.587 ms |

The second core cuts median streaming time by **25.185 ms (7.31%)**. The slowest windows including stream starts took 383.596 ms and 358.641 ms respectively. Both builds produced the same features, scores and decisions across all 278 windows. The Python detector also reproduced every primary decision, final decision and alert onset from the board's features.

The firmware times each stage on the chip. The total is the sum for each window before taking the median, nearest-rank p95 or maximum. The first window of each clip computes all 200 mel frames. Each subsequent full hop reuses 97 frames. Timings exclude audio capture, USB transfers and PCM buffering. The two-second input window and the alert rules also affect when a listener gets an alert.

## Memory

| Measurement | One core | Two cores |
|---|---:|---:|
| INT8 feature model | 969,552 B | 969,552 B |
| Application image including model | 1,413,184 B | 1,413,792 B |
| Static internal code and data (DIRAM) | 155,758 B | 155,918 B |
| Free internal heap before replay | 107,395 B | 102,743 B |
| Free internal heap after 31 clips | 107,395 B | 77,075 B |
| Minimum free internal heap | 75,364 B | 20,464 B |
| Largest free internal block after replay | 63,488 B | 31,744 B |
| Free PSRAM after replay | 7,208,584 B | 7,208,584 B |

One core leaves **29.6 KiB more internal memory free** after streaming. It also leaves the second core available for other tasks. This is the default configuration.

The INT8 model is embedded in the application alongside the detector, runtime and test fixtures. The 15 MiB application partition has about 91% space left. The ESP-IDF linker reports static internal code and data separately from the free heap measured on the device.

The tensor arena is a workspace inside PSRAM. TFLite Micro uses 554,088 bytes (541.1 KiB) of the 1 MiB reserved by the firmware. The two-second PCM buffer occupies another 128,000 bytes in PSRAM. The mel buffer occupies 102,400 bytes of internal RAM. These allocations are already reflected in the free heap readings. The minimum free heap is ESP-IDF's sum of per-region low water marks since boot.

## Reproduce

- ESP32-S3 N16R8 rev 0.2, 240 MHz, 16 MiB flash, 8 MiB octal PSRAM at 80 MHz, 64 KiB data cache.
- ESP-IDF 6.1.1, ESP-NN 1.5.0, ESP-DSP 1.8.2 and ESP-TFLite-Micro 1.4.3. The packed input convolution and pointwise split are enabled. The latter uses the second core when available.
- Strix 4.0 with 221 INT8 features per window, four linear heads and eight sound classes. The host checks the model and configuration SHA-256 hashes against the board before replay.

Follow the [reference build guide](../../../../rsed_c/README.md#regenerate-the-reference-build) to stage the model and flash `detect`. Use `-D RSED_DETECT_DUAL_CORE=ON` and then `OFF` with otherwise identical settings. The commands below reproduce the original Linux environment. Replace the virtual environment path and [serial port](../../../../rsed_c/README.md#choose-a-serial-port) as needed. Run from the repository root after each flash, changing the output name for the second run.

```bash
report=research/benchmark_results/esp32s3_detector/strix_4.0
.venv-export/bin/python "$report/measure.py" /tmp/dual.json --port /dev/ttyACM0
wc -c rsed_c/firmware/build_detect/rsed_fw.bin
python -m esp_idf_size rsed_c/firmware/build_detect/rsed_fw.map
```

[One-core measurements](single.json) · [Two-core measurements](dual.json). Each timing row contains mel, quantization plus model invocation, and detector time in microseconds. Each file includes heap snapshots before and after playback, hashes of the PCM inputs and a hash of the returned features, scores and decisions.

For the accuracy test, use the one-core build and the same prepared recordings, cached PC features and labels as the [PC evaluation](../../real_life_review/strix_4.0/results.json). The original recordings are local. Each recording starts a new stream.

```bash
.venv-export/bin/rsed real-life board all --model strix_4.0 --port /dev/ttyACM0
.venv-export/bin/rsed real-life eval --model strix_4.0 --source board
```

[Replay by recording](../replay_strix_4.0.json) · [Board results by class](../../real_life_review/strix_4.0_board/results.json) · [Per-window timing](timings.csv)

The CSV uses one-based recording and window numbers in the order of `recording_slugs` in the evaluation. The replay JSON reports the median of recording medians for each stage. The CSV preserves individual measurements for pooled timing statistics.

[Each speed optimization, 20 December](speed/README.md)
