# Computer and ESP32: what differs

[Documentation](../README.md) › Part 8. How RSED works › Page 3 of 7 · [Tiếng Việt](../../vi/8-how-it-works/3-pc-and-esp32.md)

The ESP32-S3 runs the same detector as the computer, with the same INT8 model, heads, rules and thresholds. The results are very close but not always identical. This page shows where the small differences come from and how much they matter.

## Which parts are identical

| Step | Computer | ESP32-S3 | Same result? |
|---|---|---|---|
| Spectrum | `rsed_mel.c` with a portable FFT | `rsed_spectrum.c` with an FFT for this chip | **Almost.** A few values differ by the smallest INT8 step |
| Neural network | INT8 model with LiteRT | The same INT8 model with [the RSED engine](7-engine.md) | Yes, when the input is the same |
| Heads and rules | Python | C | Yes, when the features are the same |

The tests behind the last two rows found no difference:

- The network gave the same bytes on the board and on the computer for 296 windows of real audio. The RSED engine gives the same bytes as [TensorFlow Lite Micro](7-engine.md#why-the-results-are-the-same), which this test used.
- For the 5,909 windows of the 98 real recordings, the C rules on the board and the Python rules made the same decisions from the same features.

## Where the difference starts

An FFT turns audio into frequencies. The FFT on the board is faster and rounds its last digits in another order. After the conversion to INT8, one to four of every 100,000 input values move by one step.

An INT8 network can be sensitive to such a step. One changed input moves many of its outputs a little, because every layer rounds its result to whole numbers. The change is usually too small to see. It matters when a score is already next to a threshold. Then one side alerts and the other side does not, or it alerts one second later.

The computer has the same sensitivity. This behavior belongs to the INT8 model and not to the board.

## How much it changes the results

The same 98 recordings ran on the computer and on an ESP32-S3 N16R8, with Strix 4.0. They contain 355 labeled events.

| Measure | Quiet, computer | Quiet, ESP32 | Hospital, computer | Hospital, ESP32 |
|---|---:|---:|---:|---:|
| Correct sound within 5 s | 287 | 284 | 251 | 244 |
| Any sound within 5 s | 310 | 311 | 276 | 271 |
| Correct sound, no time limit | 305 | 303 | 272 | 270 |
| Alert precision | 70.09% | 70.81% | 75.58% | 77.60% |
| F1 within 5 s | 75.08% | 75.13% | 73.06% | 72.90% |

- About 3% of the windows have a different decision: 185 of 5,909 in the Quiet profile and 181 in the Hospital profile.
- The changes go both ways. In the Quiet profile, the computer alone found 4 events within 5 seconds and the board alone found 1. In the Hospital profile, the numbers are 8 and 1.
- F1 changes by less than 0.2 percentage points.

The project accepts this difference. The board could use the order of the portable FFT, which reduces the number of changed inputs but takes more time in every second.

## INT8 and the original model

INT8 is the larger change, and it is already part of every built-in detector. The original network uses 32-bit numbers (FP32). INT8 stores each number in 8 bits, so the model is about a third of the size and runs more than 30 times as fast on the ESP32-S3. The FP32 version of MN04 needs about 4 seconds for a window, which is too slow for one window per second.

INT8 moves the scores more than the board does. For this reason, the heads and thresholds of Strix 4.0 were made from INT8 features and not from FP32 features. Do the same for your detector: measure the INT8 copy, and set its thresholds again if its scores changed.

## Check it on your board

Open a recording on page 3 and press **B** to run it on the computer and on the board. Press **D** to show only the alerts that differ. [Install a detector on the board](../4-esp32/2-install-a-detector.md) explains the result.

[Strix 4.0 on the board, with all data](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Comparison of every step](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/README.md) · [First comparison of the network](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_parity/README.md)

---

**Previous:** [The two profiles and their tuning](2-profiles-and-tuning.md) · **Next:** [How RSED became fast enough for the ESP32](4-speed.md)
