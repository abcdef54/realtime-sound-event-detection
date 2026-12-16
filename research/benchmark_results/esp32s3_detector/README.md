# ESP32-S3 detector benchmarks

[Strix 4.0 · 2026-12-16](strix_4.0/README.md) covers one- and two-core timing, flash and heap usage, and the 98-recording replay.

# Complete detector on the ESP32-S3 · 2026-11-29

Step 3 of the on-device plan. The board now runs the whole **Strix 2** detector (int8) by itself on a continuous audio stream. Every second it runs the streaming C mel, the int8 feature model, the linear heads, the hazard scores, the k-of-n rules, the backup-evidence (fallback) rule and the alert onset. It reports the decisions over USB. Firmware: `rsed_c/firmware`, `idf.py -D RSED_APP=detect -D RSED_DETECTOR=strix_2`.

## 1. The C decision chain is exact (laptop)

`rsed_c/core/rsed_detector.c` was compiled with gcc and run on the stored int8 features of all 104,484 SINS test windows (13.58 h of home background and the hazard mixtures), then compared with the Python chain (`rsed_c/tests/check_detector.py`). The result was the same for all four frozen models.

| Model | Windows with a different decision | Alert onsets that differ | False alarms, C / Python |
|---|---:|---:|---:|
| Strix 2 | 0 | 0 | 5 / 5 |
| Strix 2 All | 0 | 0 | 5 / 5 |
| Tyto 2 | 0 | 0 | 8 / 8 |
| Tyto 2 All | 0 | 0 | 7 / 7 |

Scores agree within 9e-7. The AudioSet scores come from a 256-entry table built with numpy, so a score that lands exactly on a threshold is decided the same way as in Python. Without the table, Tyto differed on 9 windows.

## 2. The board end to end (replay)

`rsed_c/host/replay.py` used 20 SINS home background clips and 200 SINS hazard mixtures: 220 clips, 2,980 windows, 49.7 minutes of audio. Both sides worked on the same int16 audio.

- **Board:** audio in 1 s chunks over USB, reset at each clip.
- **PC:** Python mel, TFLite Micro reference kernels and the Python decision chain.

| | Result |
|---|---:|
| Windows with a different decision | **5 of 2,980 (0.17%)** |
| Alert onsets | board 35, PC 38 (3 differ) |
| Windows whose int8 features are not bit-identical | 685 (23%), max 32 LSB |
| Hazard score difference, max | 0.42 |

The model and the decision chain are exact (step 2: the model is bit-identical to PC TFLite Micro for the same input; section 1 above: the decision chain is identical). The remaining differences come from the mel front end. The board uses esp-dsp's optimized FFT, which rounds slightly differently from PyTorch. That moves a few int8 model inputs by one step, which can shift features by several LSB in some windows. Near a threshold, that can change a decision. This is the same effect as in step 2 (`../esp32s3_parity/`). With the portable FFT on the board, the input differences dropped from 110 to 15 per 7.6 M values in step 2. That would cost about 13 ms per second.

## 3. Timing on the board (per 1 s of audio)

| Stage | Median | Max |
|---|---:|---:|
| Mel (streaming: 103 new frames; a clip's first window computes all 200) | 41.4 ms | 80.5 ms |
| int8 feature model (MN04, PSRAM arena) | 320.7 ms | 321.1 ms |
| Heads + scores + rules | 0.34 ms | 0.38 ms |
| **Total** | **362.4 ms** | **402.0 ms** |

Strix 2 uses about **36% of one core** in real time. The second core is free for audio capture. Streaming the mel halves its cost: frames 2–98 of a window are copied from frames 102–198 of the previous window and are bit-identical to recomputing them.

## Not included

- **Thresholds are compiled in from the frozen SINS home example.** A deployment calibrates them on the site's first 24 h and regenerates the header (`rsed_c/host/gen_detector.py`); calibration on the device itself is not implemented.
- **There is no microphone driver yet.** Audio comes over USB.

# Strix 3.2 on the ESP32-S3 · 2026-12-03

The board runs the complete **Strix 3.2** detector (bundle `src/rsed/metadata/detectors/strix_3.2/`):
- the int8 feature model with the 4 extra crying-like outputs;
- three heads, the adult crying head with 2 windows of context;
- the calibrated-OR explosion score, k-of-n rules, the log-odds fallback and relabelling.

It decides **both sites** (home and hospital thresholds) on every window, each with its own state. Firmware: `idf.py -D RSED_APP=detect -D RSED_DETECTOR=strix_3_2`; header from `rsed build c-header strix_3.2`. At start the board hashes the staged model, and the replay refuses a board whose model or bundle sha256 differs from the bundle.

## 1. The C detector is exact (laptop)

`rsed_c/tests/check_detector.py` runs the gcc-built C detector and `rsed.detector` on the same int8 features. The streams are the 98 real-life recordings, the SINS test background and mixtures, the adult crying test mixtures and CochlScene Val hospital-like: 132,218 windows. Result for both sites and for Strix 3.2 and Tyto 3.2: **no decision and no onset differs**. Scores agree within 1.3e-6; the head sums run in another order than BLAS.

## 2. The 98 real-life recordings through the board

`rsed real-life board all --model strix_3.2` streamed the int16 audio of every reviewed recording in 1 s chunks, one stream per recording: 5,909 windows, 99.8 min of audio. It wrote the board's decisions as a source of the review app.

| | Home thresholds | Hospital thresholds |
|---|---:|---:|
| Board decisions vs `rsed.detector` on the board's own features | 0 differ | 0 differ |
| Windows with a different decision than the PC run | 200 (3.4%) | 177 (3.0%) |
| Alert onsets, board / PC | 438 / 438 | 372 / 375 |
| Events detected class-aware @5s, board / PC (of 353) | 263 / 265 | 200 / 206 |
| Events detected @5s by the PC only / by the board only | 5 / 3 | 8 / 2 |
| Hazard score difference, max | 0.50 | 0.50 |

Event recall and alert precision of the board run: `../real_life_review/strix_3.2_board/` (the PC run: `../real_life_review/strix_3.2/`). Per recording: `replay_strix_3.2.json`.

**Where the differences come from.** Two firmware commands separate the stages: `MEL` returns the board's quantised mel of a window, and `MODEL` runs the feature model alone on a given int8 input.
- **The feature model is bit-identical** to the PC (TFLite Micro reference kernels) on the same input.
- **The board's C mel moves a few int8 inputs by one step.** On 266 windows of 12 recordings: with esp-dsp, 241 of 6.8 M values in 141 windows; with the portable FFT, 53 values in 49 windows (+17 ms per second of audio). Disabling fused multiply-add does not help. The rest is math-library and FFT-table rounding on the Xtensa core.
- **The int8 feature model is very sensitive to that** (`rsed_c/tests/check_input_sensitivity.py`). One input raised by one step (1 of 25,600) changes a median of 176 of the 215 outputs of Strix 3.2, by up to 43 steps. It moves hazard scores by up to 0.48: the 95th percentile is 0.04–0.21 depending on the hazard. Tyto 3.2 behaves alike (96 of 118 outputs).
- **The board features follow.** 2,094 of 5,909 windows (35%) are not bit-identical to the PC's, by up to 39 steps.
- **This property belongs to the model, on the PC as well**, not to the board.

**Effect on the results: small, accepted as a known issue (decision 2026-12-03, no fix planned).** Precision, recall and F1 on the 353 labelled events:

| Thresholds | Run | Precision | Recall @5 s | F1 @5 s | Recall @10 s | F1 @10 s |
|---|---|---:|---:|---:|---:|---:|
| Home | PC | 72.6% | 75.1% | 73.8% | 80.5% | 76.3% |
| | Board | 73.3% | 74.5% | 73.9% | 79.6% | 76.3% |
| Hospital | PC | 76.0% | 58.4% | 66.0% | 63.2% | 69.0% |
| | Board | 75.8% | 56.7% | 64.8% | 61.5% | 67.9% |

- The alerts differ in both directions in similar numbers. With home thresholds, 415 of 438 board alerts are also PC alerts, 23 are board-only and 23 PC-only. With hospital thresholds the counts are 353, 19 and 23.
- The events found by one run only are not a significant difference (exact McNemar test): home 5 vs 3 (p = 0.73), hospital 8 vs 2 (p = 0.11).
- Most window-level differences do not change the event result, because the next windows still detect the event.
- The PC features already carry int8 quantisation error. The board's features carry another error of the same kind, not error added on top, so the thresholds calibrated on PC features apply to the board.
- Precision of the 42 board-only alerts uses verdicts inferred from the labels. These agree with the listener's verdicts on 95% of the alerts the listener reviewed.
- Not measured on the board: false alarms per hour on long background audio (the 24 h calibration streams).

## 3. Timing on the board (per 1 s of audio, Strix 3.2)

| Stage | Median | Max |
|---|---:|---:|
| Mel (streaming; a stream's first window computes all 200 frames) | 41.4 ms | 80.5 ms |
| int8 feature model (MN04 + 4 extra outputs, PSRAM arena 554 KB) | 320.3 ms | 320.5 ms |
| Detector: 3 heads, both sites, rules, relabelling | 1.49 ms | 1.50 ms |
| **Total** | **363.2 ms** | **402.5 ms** |

About 36% of one core in real time, as for Strix 2.

# Tyto 3.2 on the ESP32-S3 · 2026-12-03

The same firmware and replay as for Strix 3.2, with the **Tyto 3.2** bundle (MN02 backbone): header
`rsed build c-header tyto_3.2`, firmware `idf.py -B build_detect_tyto -D RSED_APP=detect -D RSED_DETECTOR=tyto_3_2`.
On the PC, the C detector already decides every window exactly like `rsed.detector` (section 1 above covers both
detectors).

## 1. The 98 real-life recordings through the board

`rsed real-life board all --model tyto_3.2`: 5,909 windows, 99.8 min of audio, 34 min of replay.

| | Home thresholds | Hospital thresholds |
|---|---:|---:|
| Board decisions vs `rsed.detector` on the board's own features | 0 differ | 0 differ |
| Windows with a different decision than the PC run | 197 (3.3%) | 131 (2.2%) |
| Alert onsets, board / PC | 318 / 318 | 254 / 253 |
| Board alerts also raised on the PC / board only / PC only | 300 / 18 / 18 | 237 / 17 / 16 |
| Hazard score difference, max | 0.45 | 0.45 |

The board's features differ from the PC's in 1,948 of 5,909 windows (33%), by up to 36 steps: the same one-step
mel differences and int8 sensitivity as for Strix 3.2 (Tyto 3.2: 96 of 118 outputs move for one input step).

Precision, recall and F1 on the 353 labelled events (precision with the inferred verdicts for alerts the listener did
not judge, as for Strix 3.2):

| Thresholds | Run | Precision | Recall @5 s | F1 @5 s | Recall @10 s | F1 @10 s |
|---|---|---:|---:|---:|---:|---:|
| Home | PC | 73.0% | 58.9% | 65.2% | 64.6% | 68.5% |
| | Board | 71.1% | 59.5% | 64.8% | 64.6% | 67.7% |
| Hospital | PC | 68.4% | 33.1% | 44.6% | 41.4% | 51.5% |
| | Board | 69.7% | 34.8% | 46.5% | 42.8% | 53.0% |

- Events found by one run only (exact McNemar test): home 3 PC-only vs 5 board-only at 5 s (p = 0.73), 4 vs 4 at
  10 s; hospital 0 vs 6 at 5 s (p = 0.03), 0 vs 5 at 10 s (p = 0.06). The hospital difference is in the board's
  favour and small (6 of 353 events); with four such tests, one p of 0.03 is not evidence of a real effect.
- As for Strix 3.2, this is the known, accepted int8 sensitivity: the board's features carry another error of the
  same kind as the PC's, so decisions move in both directions and the event-level results stay within a few events.
- Event recall and alert verdicts: `../real_life_review/tyto_3.2_board/results.json`; per recording:
  `replay_tyto_3.2.json`.

## 2. Timing on the board (per 1 s of audio, Tyto 3.2)

| Stage | Median | Max |
|---|---:|---:|
| Mel (streaming; a stream's first window computes all 200 frames) | 41.4 ms | 80.6 ms |
| int8 feature model (MN02 + 4 extra outputs, arena 261 KB) | 181.9 ms | 182.2 ms |
| Detector: 3 heads, both sites, rules, relabelling | 0.88 ms | 0.92 ms |
| **Total** | **224.2 ms** | **263.7 ms** |

About 22% of one core in real time, against 36% for Strix 3.2.
