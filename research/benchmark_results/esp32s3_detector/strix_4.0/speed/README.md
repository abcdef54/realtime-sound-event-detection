# Each speed optimization on Strix 4.0 · 20 December 2026

The default build needs **344.4 ms** for one second of audio. The same INT8 network in plain C needs 1,828.9 ms, so the optimizations make the firmware **5.3 times** as fast.

Each row adds one change to the row above it. The last row replaces the fifth. Times are medians in milliseconds for streaming windows.

| Build | Spectrum | Input quantization and network | Heads and rules | Total | Total p95 | First window | Output hash |
|---|---:|---:|---:|---:|---:|---:|---|
| [INT8 in plain C](plain.json) | 58.4 | 1768.9 | 1.6 | **1828.9** | 1829.0 | 1883.9 | - |
| [+ ESP-NN](portable.json) | 58.4 | 320.0 | 1.7 | **380.0** | 380.1 | 435.0 | 45dd2e2da7b5 |
| [+ ESP-DSP FFT](stock.json) | 41.4 | 320.2 | 1.7 | **363.3** | 363.4 | 402.3 | ada1bdba306c |
| [+ packed first convolution (default)](shipped.json) | 41.4 | 301.3 | 1.7 | **344.4** | 344.5 | 383.3 | ada1bdba306c |
| [+ second core, no pointwise split](dual_nosplit.json) | 41.4 | 286.1 | 1.7 | **329.2** | 329.4 | 368.1 | ada1bdba306c |
| [+ second core with the split](dual.json) | 41.4 | 277.5 | 1.7 | **320.6** | 320.8 | 359.6 | ada1bdba306c |

- Five builds ran all 31 public journal samples, with 31 first windows and 247 streaming windows. The plain C build ran only the first four December samples, with 21 streaming windows, because it is slower than real time.
- The four builds with ESP-DSP gave the same features, scores and decisions as the run of 16 December, byte for byte. The portable FFT rounds differently, so its hash differs.
- For the five full runs, the Python detector reproduced every decision and alert onset from the features of the board. That check did not run for the plain C build.
- All builds use INT8 and reuse the spectrum of the previous second.

## Build options

All builds use the firmware at `5e33950`, ESP-IDF 6.1.1, ESP-NN 1.5.0, ESP-DSP 1.8.2 and ESP-TFLite-Micro 1.4.3, on an ESP32-S3 N16R8 at 240 MHz.

| Build | `RSED_S3_STEM` | `RSED_MEL_FFT` | `RSED_DETECT_DUAL_CORE` | `RSED_S3_POINTWISE_SPLIT` | `sdkconfig` |
|---|---|---|---|---|---|
| INT8 in plain C | OFF | portable | OFF | ON | CONFIG_NN_ANSI_C=y |
| + ESP-NN | OFF | portable | OFF | ON | default |
| + ESP-DSP FFT | OFF | esp_dsp | OFF | ON | default |
| + packed first convolution (default) | ON | esp_dsp | OFF | ON | default |
| + second core, no pointwise split | ON | esp_dsp | ON | OFF | default |
| + second core with the split | ON | esp_dsp | ON | ON | default |

After each flash, [`measure.py`](../measure.py) replayed the samples over USB and wrote the JSON file. For the plain C build, its functions ran on four samples. Each row of `timings_us` holds the spectrum, network and detector times of one window in microseconds.
