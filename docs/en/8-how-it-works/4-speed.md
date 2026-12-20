# How RSED became fast enough for the ESP32

[Documentation](../README.md) › Part 8. How RSED works › Page 4 of 5 · [Tiếng Việt](../../vi/8-how-it-works/4-speed.md)

The ESP32-S3 must finish one window before the next one arrives, so it has 1,000 ms. Strix 4.0 needs **344 ms** on one core. This page shows which changes made that possible and how much time each one saves.

All measurements come from an ESP32-S3 N16R8 at 240 MHz.

## Where the time goes

| Step | Time for each second of audio | Share |
|---|---:|---:|
| Spectrum | 41.4 ms | 12.0% |
| Neural network, with the conversion of its input to INT8 | 301.3 ms | 87.5% |
| Heads and rules for both profiles | 1.7 ms | 0.5% |
| **Total** | **344.4 ms** | 100% |

The remaining 656 ms are free. The first window of a recording takes 383 ms, because it has no earlier spectrum to reuse.

## Each optimization, before and after

Each row is a separate measurement. Some rows used an earlier detector with the same MN04 network, so do not add the savings together.

| Optimization | What was measured | Before | After |
|---|---|---:|---:|
| INT8 in place of FP32 | MN04 network | 3,944 ms | **299.7 ms** |
| Faster spectrum code | Spectrum of a full 2-second window | 146.5 ms | **80.5 ms** |
| Reuse of the spectrum | Spectrum for each new second | 80.5 ms | **41.4 ms** |
| Packed first convolution | First layer of Strix 3.4 | 31.5 ms | **12.4 ms** |
| | Whole network of Strix 3.4 | 307.2 ms | **288.1 ms** |
| Second core, optional | Strix 4.0, all steps | 344.4 ms | **319.2 ms** |

### INT8 in place of FP32

The ESP32-S3 has SIMD instructions, which calculate with many 8-bit numbers at the same time. The ESP-NN library from Espressif uses them for the layers of the network. An FP32 network cannot use them. Without INT8, MN04 needs almost 4 seconds for a window, which is too slow.

### Faster spectrum code

The first version of `rsed_mel.c` took 146.5 ms. Three changes reduced it to 80.5 ms.

| Part | Before | After | Change |
|---|---:|---:|---|
| Window and pre-emphasis | 27.4 ms | 13.3 ms | A faster loop |
| FFT | 64.2 ms | 39.1 ms | The FFT of ESP-DSP, written for this chip |
| Logarithm | 31.3 ms | 5.6 ms | A table and no divisions |
| Other parts | 23.6 ms | 22.5 ms | Almost no change |

The ESP-DSP FFT is also the reason for the [small differences between the board and the computer](3-pc-and-esp32.md#where-the-difference-starts).

### Reuse of the spectrum

Two neighboring windows share 1 second of audio. The board keeps 97 of the 200 columns of the spectrum and calculates only the other 103. These are the new second and the columns at the edges, where the audio around them changed.

### Packed first convolution

The first layer reads an image with one channel, and ESP-NN has no fast path for this shape. The firmware rearranges the input so that the layer can use a fast kernel that ESP-NN already has. The output is identical, byte for byte. The code is in [`esp32s3_conv.c`](../../../rsed_c/firmware/main/esp32s3_conv.c).

### Second core, optional

ESP-NN can share some layers between the two cores. The standard version does not share one slow early layer, so the firmware splits that layer too. In a separate test with Strix 3.4, this split reduced the layer from 23.0 to 13.3 ms and the network from 271.9 to 262.3 ms.

The release uses one core. The second core saves only 7% of the time, uses 30 KiB more internal memory and would no longer be free for other tasks.

## Memory

| Data | Size | Where |
|---|---:|---|
| Neural network | 969,552 bytes | Flash |
| Working memory of the network | 541 KiB | PSRAM |
| Two seconds of audio | 125 KiB | PSRAM |
| Spectrum | 100 KiB | Internal RAM |

The working memory is larger than the free internal RAM, so Strix 4.0 needs PSRAM. RSED supports only boards with octal PSRAM. [Supported boards](../6-reference/8-hardware.md) has the list.

## What was tried and not used

- **Working memory in internal RAM.** A copy of some buffers into internal RAM saved at most 0.5 ms for MN04.
- **Larger networks.** MN05 took 390.7 ms for the network alone. The dynamic network dymn04 took 1,272 ms, which is over the limit.

## Measure your own board

[Build the firmware](../7-development/6-firmware.md) and follow its section about the `bench` application. The options `RSED_S3_STEM`, `RSED_MEL_FFT` and `RSED_DETECT_DUAL_CORE` turn these optimizations on and off.

[Strix 4.0 on the board](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Network and first convolution](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/README.md) · [Spectrum](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Previous:** [Computer and ESP32: what differs](3-pc-and-esp32.md) · **Next:** [How the board works alone](5-board-alone.md)
