# How RSED became fast enough for the ESP32

[Documentation](../README.md) › Part 8. How RSED works › Page 4 of 6 · [Tiếng Việt](../../vi/8-how-it-works/4-speed.md)

Strix 4.0 runs in real time on the ESP32-S3 with its current configuration: a window of 2 seconds and a hop of 1 second. A new window arrives every second, so the board has 1,000 ms to finish each one. The whole detector, from the spectrum to the alert rules, takes **347 ms** on one core.

This result is only for Strix 4.0. Your own model can have another network, window length or hop, so it is not certain to run in real time. [Measure that model](#measure-your-own-model) again.

This page shows which changes made that possible and how much time each one saves.

All measurements come from an ESP32-S3 N16R8 at 240 MHz.

## Where the time goes

| Step | Time for each second of audio | Share |
|---|---:|---:|
| Spectrum | 44.0 ms | 12.7% |
| Neural network, with the conversion of its input to INT8 | 301.7 ms | 86.8% |
| Heads and rules for both profiles | 1.7 ms | 0.5% |
| **Total** | **347.3 ms** | 100% |

The remaining 653 ms are free. The first window of a recording takes 385 ms, because it has no earlier spectrum to reuse.

With its own microphone, Wi-Fi and MQTT, the board takes 350 ms. [Speed on the ESP32-S3](../6-reference/7-detectors-and-scores.md#speed-on-the-esp32-s3) also shows the memory in both cases.

## Each optimization, before and after

Each row adds one change to the row above it. The times are for Strix 4.0 and one second of audio.

| Firmware | Spectrum | Neural network | Total |
|---|---:|---:|---:|
| INT8 network in plain C | 58.4 ms | 1,768.9 ms | 1,828.9 ms |
| + ESP-NN for the network | 58.4 ms | 320.0 ms | 380.0 ms |
| + ESP-DSP for the spectrum | 41.4 ms | 320.2 ms | 363.3 ms |
| + packed first convolution | 41.4 ms | 301.3 ms | 344.4 ms |
| + spectrum in PSRAM, **the release** | 44.0 ms | 301.7 ms | **347.3 ms** |
| + second core, optional | 44.0 ms | 276.5 ms | 322.2 ms |

The release is **5.3 times** as fast as the same network in plain C, which takes longer than the 1,000 ms that are available. All rows already use INT8 and reuse the spectrum. Each row is the median of 247 windows from 31 recordings, except the first, which has 21 windows from four of them.

The last four rows give the same features, scores and alerts, byte for byte. ESP-DSP rounds the spectrum differently from the first two rows, which causes the [small differences between the board and the computer](3-pc-and-esp32.md#where-the-difference-starts).

### INT8 and ESP-NN

The ESP32-S3 has SIMD instructions, which calculate with many 8-bit numbers at the same time. The ESP-NN library from Espressif uses them for the layers of the network. An FP32 network cannot use them. In an earlier test, the FP32 version of the same MN04 network took 3,944 ms.

### Faster spectrum code

The first version of `rsed_mel.c` took 146.5 ms for a full 2-second window. Three changes reduced it to 80.5 ms. The table above shows only the second one.

| Part | Before | After | Change |
|---|---:|---:|---|
| Window and pre-emphasis | 27.4 ms | 13.3 ms | A faster loop |
| FFT | 64.2 ms | 39.1 ms | The FFT of ESP-DSP, written for this chip |
| Logarithm | 31.3 ms | 5.6 ms | A table and no divisions |
| Other parts | 23.6 ms | 22.5 ms | Almost no change |

### Reuse of the spectrum

Two neighboring windows share 1 second of audio. The board keeps 97 of the 200 columns of the spectrum and calculates only the other 103. These are the new second and the columns at the edges, where the audio around them changed. This reduces the spectrum from 80.5 to 41.4 ms.

### Packed first convolution

The first layer reads an image with one channel, and ESP-NN has no fast path for this shape. The firmware rearranges the input so that the layer can use a fast kernel that ESP-NN already has. The network takes 18.9 ms less, and the output is identical, byte for byte. In a separate test with Strix 3.4, the layer itself went from 31.5 to 12.4 ms. The code is in [`esp32s3_conv.c`](../../../rsed_c/firmware/main/esp32s3_conv.c).

### Spectrum in PSRAM

This change saves memory, not time. The spectrum takes 100 KiB, and it was the largest buffer in the internal RAM. In PSRAM it costs 3 ms for each second of audio and leaves the internal RAM to functions that cannot use PSRAM.

### Second core, optional

ESP-NN can share some layers between the two cores. The standard version does not share one slow early layer, so the firmware splits that layer too. The split saves 8.6 ms.

The release uses one core. The second core saves only 7% of the time, needs up to 53 KiB more internal memory and would no longer be free for other tasks.

## Memory

| Data | Size | Where |
|---|---:|---|
| Neural network | 969,552 bytes | Flash |
| Working memory of the network | 541 KiB | PSRAM |
| Two seconds of audio | 125 KiB | PSRAM |
| Spectrum | 100 KiB | PSRAM |

The working memory is larger than the free internal RAM, so Strix 4.0 needs PSRAM. RSED supports only boards with octal PSRAM. [Supported boards](../6-reference/8-hardware.md) has the list.

## Measure your own model

The board keeps up when the time for one window is shorter than the hop. A hop of 1 second gives the board 1,000 ms. A hop of 0.5 seconds gives only 500 ms. A larger network or a longer window usually needs more time.

After you [flash your model](../5-custom-detectors/6-run-on-esp32.md), open **Details** on page **5** and look for [**Within hop**](../4-esp32/2-install-a-detector.md#step-6-compare-the-board-with-the-computer). Measure again each time you change the model, the window length, the hop or the type of board.

## Measure each optimization on your board

[Build the firmware](../7-development/6-firmware.md) and follow its section about the `bench` application. The options `RSED_S3_STEM`, `RSED_MEL_FFT`, `RSED_DETECT_DUAL_CORE` and `RSED_S3_POINTWISE_SPLIT` turn these optimizations on and off. `CONFIG_NN_ANSI_C=y` in `sdkconfig` replaces ESP-NN with plain C.

[Each optimization on Strix 4.0](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/speed/README.md) · [Strix 4.0 on the board](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Network and first convolution](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md) · [Spectrum](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Previous:** [Computer and ESP32: what differs](3-pc-and-esp32.md) · **Next:** [How the board works alone](5-board-alone.md)
