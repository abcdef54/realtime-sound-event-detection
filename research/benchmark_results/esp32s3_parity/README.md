# ESP32-S3 "same answers" check · 2026-11-29

Step 2 of the on-device plan. The board now runs the deployed detectors from raw audio: 16-bit audio, then the C mel front end, then the int8 model. The two detectors are **Tyto 1 Refit** (MN02) and **Strix 1 Folded** (MN04). This check compares the board's outputs with the laptop on 296 real 2 s windows.

## Test set

The 296 windows were re-rendered from the cached SINS home test set (`cache/v6/hazards_mn04_sins_8k_test_*_w2_h1.npz`). The rendering is the same as the benchmark: BS.1770 mixing plus the 8 kHz band limit.

- **176 hazard windows.** For every enabled hazard, 4 mixtures at each loudness level (+30/+20/+10/+6/0 dB; baby cry +20..0), each represented by the window that overlaps its event most.
- **120 random home-background windows.**
- The audio is stored as int16, which is what a microphone delivers.
- **Rendering check:** the FP32 AudioSet logits of these windows match the cached benchmark values, mean |difference| 0.016 (Tyto) and 0.044 (Strix). That is float16-cache and GPU-vs-CPU noise, so these are the benchmark's windows.

## Results

| | Tyto 1 Refit | Strix 1 Folded |
|---|---:|---:|
| int8 model on the board, per 2 s window | 169.8 ms | 309.0 ms |
| C mel front end on the board, full 2 s window (200 frames) | 80.5 ms | 80.5 ms |
| **A. Model: board vs PC TFLite Micro, same int8 input** | **0 LSB in all 296 windows** | **0 LSB in all 296 windows** |
| B. End to end: board (C mel) vs PC (Python mel) + PC TFLite Micro: windows not bit-exact | 72 of 296 | 73 of 296 |
| B. Hazard score difference, mean / max | 0.002 / 0.26 | 0.005 / 0.43 |
| C. int8 board vs FP32 PyTorch, AudioSet-based hazards: mean score difference | 0.001–0.007 | 0.001–0.010 |
| C. int8 board vs FP32, supervised hazards (glass break / scream / fire) | 0.077 / 0.036 / 0.038 | 0.170 / 0.033 / 0.166 |

### A. The model runs exactly on the board

With the same int8 input, every output of both models on every window is bit-identical to TFLite Micro on the PC.

An earlier run showed rare mismatches. They came from the PC side's input rounding, not from the board. `round(x/s + zp)` in float32 can round a value sitting exactly on a .5 boundary differently from `round(x/s) + zp`, which is what TFLite's quantize kernel and the board compute. The project's Python `TFLiteRunner` uses the first form. That affects about one input value in a rare window, so earlier benchmarks are not materially affected.

### B. The C mel front end

- **On the laptop (portable FFT, gcc):** max |C − Python| = 5.9e-5. After int8 input quantization, **30 of 7.6 million values** land on a different step, each by 1 step.
- **On the board (esp-dsp FFT):** max |C − Python| = 3.3e-4, and **110 of 7.6 million** input values differ by 1 step. esp-dsp's optimized FFT is slightly less precise than the portable one.
- **Effect on scores:** those few flipped inputs change 72–73 windows by a few LSB. The mean hazard-score change is 0.002–0.005, but a single window can move by up to 0.43 (Strix). Steep int8 decision regions make individual windows sensitive to tiny input changes. Using the portable FFT on the board as well would cost about 25 ms more per full window.

**Board mel time, before and after optimization (full 2 s window):**

| Stage | First version | Final |
|---|---:|---:|
| Window + pre-emphasis | 27.4 ms | 13.3 ms |
| FFT (200 × 512-point complex) | 64.2 ms | 39.1 ms (esp-dsp) |
| Real-FFT split + power | 16.3 ms | 15.3 ms |
| Mel filters | 7.3 ms | 7.2 ms |
| log | 31.3 ms | 5.6 ms (table log, no divisions) |
| **Total** | **146.5 ms** | **80.5 ms** |

When streaming with a 1 s hop, only the 100 new frames need computing, so the mel should cost about 40 ms per second. That figure is estimated, not yet measured in a streaming loop.

### C. What int8 does to the hazard scores

The AudioSet-based hazards survive int8: the mean score changes by 0.001–0.010. **The three supervised hazards do not.** Their linear heads rely heavily on the pooled block features, which have about 31–37% relative error in int8. Computing the head in float on top of the int8 backbone gives the same error, so the cause is the backbone's int8 block features, not the head arithmetic.

The table below counts single windows whose score is at or above the deployed primary threshold, ignoring the k-of-n rules. The samples are small (8 loud windows per hazard), so this is only an indication.

| Strix 1 Folded | Loud windows over threshold, FP32 → int8 | All own windows, FP32 → int8 | Background windows over threshold (of 120), FP32 → int8 |
|---|---:|---:|---:|
| explosion | 2 → 2 of 8 | 2 → 2 of 20 | 0 → 0 |
| glass break | 3 → 6 of 8 | 4 → 9 of 20 | 0 → 0 |
| scream | 6 → 3 of 8 | 14 → 10 of 20 | 0 → 0 |
| alarm | 6 → 4 of 8 | 10 → 6 of 20 | 0 → 0 |
| baby cry | 4 → 3 of 4 | 8 → 7 of 16 | 0 → 0 |
| siren | 6 → 5 of 8 | 11 → 9 of 20 | 0 → 0 |
| fire (recall not scored) | 0 → 0 of 8 | 0 → 0 of 20 | 0 → 0 |
| fireworks | 2 → 2 of 8 | 2 → 2 of 20 | 0 → 0 |
| dog bark | 8 → 7 of 8 | 12 → 10 of 20 | 2 → 1 |

For Tyto, only the six AudioSet-based hazards have deployed thresholds; Refit's supervised thresholds are recalibrated by the benchmark and are not stored. Its window-level decisions agree with FP32 on 98.6–100% of windows.

**The full int8 recall and false-alarm benchmark has not been run.** That needs the k-of-n rules, the fallback rule and 24 h calibration with int8 scores. The user deferred int8 accuracy until later.

## Files and reproduction

- `results.json`: all numbers above, per hazard.
- Raw board outputs and the test set are kept locally (gitignored) in `results/esp32_parity/` (`testset.npz`, `raw.npz`).

```bash
PYTHONPATH=src .venv-export/bin/python rsed_c/host/export_deployed.py   # deployed tflite + rsed_c/deployed/*.json
PYTHONPATH=src .venv/bin/python rsed_c/host/make_testset.py              # needs pyloudnorm (main venv)
.venv/bin/python rsed_c/tests/check_mel.py                               # C mel vs Python on the laptop
PYTHONPATH=src .venv-export/bin/python rsed_c/host/stage_models.py exports/deployed/tyto_w2s_int8.tflite exports/deployed/strix_w2s_int8.tflite
(cd rsed_c/firmware && idf.py -B build_serve -D SDKCONFIG=build_serve/sdkconfig -D RSED_APP=serve -p /dev/ttyACM0 flash)
PYTHONPATH=src:<pyserial> .venv-export/bin/python rsed_c/host/parity.py
```
