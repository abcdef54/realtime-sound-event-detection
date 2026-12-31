# How RSED became fast enough for the ESP32

[Documentation](../README.md) › Part 8. How RSED works › Page 4 of 7 · [Tiếng Việt](../../vi/8-how-it-works/4-speed.md)

Strix 4.0 runs in real time on the ESP32-S3 with its current configuration: a window of 2 seconds and a hop of 1 second. A new window arrives every second, so the board has 1,000 ms to finish each one. The whole detector, from the spectrum to the alert rules, takes **116 ms** on one core.

This result is only for Strix 4.0. Your own model can have another network, window length or hop, so it is not certain to run in real time. [Measure that model](#measure-your-own-model) again.

This page shows which changes made that possible and how much time each one saves. The largest one is [the RSED engine](7-engine.md), which has its own page.

All measurements come from an ESP32-S3 N16R8 at 240 MHz.

## Where the time goes

| Step | Time for each second of audio | Share |
|---|---:|---:|
| Spectrum | 24.3 ms | 21.1% |
| Neural network | 89.5 ms | 77.5% |
| Heads and rules for both profiles | 1.7 ms | 1.4% |
| **Total** | **115.5 ms** | 100% |

The remaining 884 ms are free. The first window of a recording takes 167 ms, because it has no earlier second to reuse.

About 40% of this work happens in small pieces while the audio arrives. After the last sample of a window, the board needs about 60 ms until it knows the result.

[Speed on the ESP32-S3](../6-reference/7-detectors-and-scores.md#speed-on-the-esp32-s3) also shows the time and the memory with a microphone, Wi-Fi and MQTT.

## Each step, before and after

Each row adds one change to the row above it, except the last row, which replaces the engine. The times are for Strix 4.0 and one second of audio.

| Firmware | Spectrum | Neural network | Total |
|---|---:|---:|---:|
| INT8 network in plain C | 58.4 ms | 1,768.9 ms | 1,828.9 ms |
| + ESP-NN for the network | 58.4 ms | 320.0 ms | 380.0 ms |
| + ESP-DSP for the spectrum | 41.4 ms | 320.2 ms | 363.3 ms |
| + packed first convolution | 41.4 ms | 301.3 ms | 344.4 ms |
| + spectrum in PSRAM, version 0.26.0 | 44.0 ms | 301.7 ms | 347.3 ms |
| RSED engine, **this version** | 24.3 ms | 89.5 ms | **115.5 ms** |

This version is **3.0 times** as fast as version 0.26.0 and **15.8 times** as fast as the same network in plain C. The plain C version takes longer than the 1,000 ms that are available. All rows use INT8 and reuse the spectrum. The first row is the median of 21 windows from four recordings. The next four rows are medians of 247 windows from 31 recordings, and the last row is the median of 50 windows from 12 recordings.

The last four rows give the same features, scores and alerts, byte for byte. ESP-DSP rounds the spectrum differently from the first two rows, and the RSED engine repeats that rounding. It causes the [small differences between the board and the computer](3-pc-and-esp32.md#where-the-difference-starts).

### INT8 and the vector unit

The ESP32-S3 has instructions that calculate with 16 numbers of 8 bits at the same time. An FP32 network cannot use them. In an earlier test, the FP32 version of the same MN04 network took 3,944 ms. Versions up to 0.26.0 used these instructions through ESP-NN, a library from Espressif. The RSED engine has its own loops for them.

### Faster spectrum code

The first version of `rsed_mel.c` took 146.5 ms for a full 2-second window. Three changes reduced it to 80.5 ms. The table above shows only the second one.

| Part | Before | After | Change |
|---|---:|---:|---|
| Window and pre-emphasis | 27.4 ms | 13.3 ms | A faster loop |
| FFT | 64.2 ms | 39.1 ms | The FFT of ESP-DSP, written for this chip |
| Logarithm | 31.3 ms | 5.6 ms | A table and no divisions |
| Other parts | 23.6 ms | 22.5 ms | Almost no change |

[New spectrum code](7-engine.md#the-spectrum-has-its-own-code) came with the RSED engine. It needs 47.0 ms for a full window and gives the same bytes.

### Reuse of the shared second

Two neighboring windows share 1 second of audio. Versions up to 0.26.0 kept the part of the spectrum that both windows need. This reduced the spectrum from 80.5 to 41.4 ms.

The RSED engine calculates each column of the spectrum only once. It also keeps the results of the first 13 layers of the network, which saves 29 ms for each window.

### First layer of the network

The first layer reads an image with one channel, and ESP-NN has no fast path for this shape. Versions up to 0.26.0 rearranged the input so that the layer could use another fast kernel of ESP-NN, which saved 18.9 ms. In the RSED engine, this layer has its own loop and needs no such step.

### One core

The detector uses one core. The other core runs Wi-Fi, MQTT and USB, so these tasks do not delay the analysis. With 116 ms of 1,000 ms in use, a second core for the network would not help the detector.

## Memory

| Data | Size | Where |
|---|---:|---|
| Neural network | 865,408 bytes | Flash |
| Working memory of the network | 62 KiB | Internal RAM |
| Audio for the next column of the spectrum | 2.5 KiB | Internal RAM |
| Audio from the microphone, with PSRAM | 41 seconds, 2.5 MiB | PSRAM |
| Audio from the microphone, without PSRAM | 1.3 seconds, 80 KiB | Internal RAM |

Version 0.26.0 needed 542 KiB for the network, 125 KiB for two seconds of audio and 100 KiB for their spectrum. That did not fit in the internal RAM, so it ran only on boards with PSRAM. The RSED engine never holds the audio, the spectrum or a large tensor of a whole window. [Supported boards](../6-reference/8-hardware.md) has the list.

## Measure your own model

The board keeps up when the time for one window is shorter than the hop. A hop of 1 second gives the board 1,000 ms. A hop of 0.5 seconds gives only 500 ms. A larger network or a longer window usually needs more time.

The RSED engine runs only the built-in detectors. Your own model runs with TensorFlow Lite Micro, so the times on this page do not apply to it.

After you [flash your model](../5-custom-detectors/6-run-on-esp32.md), open **Details** on page **5** and look for [**Within hop**](../4-esp32/2-install-a-detector.md#step-6-compare-the-board-with-the-computer). Measure again each time you change the model, the window length, the hop or the type of board.

## Measure these steps on your board

- For this version, install the detector and replay a recording. The result shows the time of each step.
- For the rows of version 0.26.0 and before, build the firmware from the tag `v0.26.0`. Its options `RSED_S3_STEM` and `RSED_MEL_FFT` turn single steps off. `CONFIG_NN_ANSI_C=y` in `sdkconfig` replaces ESP-NN with plain C.
- The [`bench` application](../7-development/6-firmware.md#speed-benchmark) measures a network with TensorFlow Lite Micro and ESP-NN.

[Each step on Strix 4.0 up to version 0.26.0](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/speed/README.md) · [Strix 4.0 on the board](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Network and first convolution](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md) · [Spectrum](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Previous:** [Computer and ESP32: what differs](3-pc-and-esp32.md) · **Next:** [How the board works alone](5-board-alone.md)
