var e=`# Complete detector on the ESP32-S3 · 2026-11-29

Step 3 of the on-device plan. The board now runs the whole **Strix 2** detector (int8) by itself on a continuous audio stream. Every second it runs the streaming C mel, the int8 feature model, the linear heads, the hazard scores, the k-of-n rules, the backup-evidence (fallback) rule and the alert onset. It reports the decisions over USB. Firmware: \`rsed_c/firmware\`, \`idf.py -D RSED_APP=detect -D RSED_DETECTOR=strix_2\`.

## 1. The C decision chain is exact (laptop)

\`rsed_c/core/rsed_detector.c\` was compiled with gcc and run on the stored int8 features of all 104,484 SINS test windows (13.58 h of home background and the hazard mixtures), then compared with the Python chain (\`rsed_c/tests/check_detector.py\`). The result was the same for all four frozen models.

| Model | Windows with a different decision | Alert onsets that differ | False alarms, C / Python |
|---|---:|---:|---:|
| Strix 2 | 0 | 0 | 5 / 5 |
| Strix 2 All | 0 | 0 | 5 / 5 |
| Tyto 2 | 0 | 0 | 8 / 8 |
| Tyto 2 All | 0 | 0 | 7 / 7 |

Scores agree within 9e-7. The AudioSet scores come from a 256-entry table built with numpy, so a score that lands exactly on a threshold is decided the same way as in Python. Without the table, Tyto differed on 9 windows.

## 2. The board end to end (replay)

\`rsed_c/host/replay.py\` used 20 SINS home background clips and 200 SINS hazard mixtures: 220 clips, 2,980 windows, 49.7 minutes of audio. Both sides worked on the same int16 audio.

- **Board:** audio in 1 s chunks over USB, reset at each clip.
- **PC:** Python mel, TFLite Micro reference kernels and the Python decision chain.

| | Result |
|---|---:|
| Windows with a different decision | **5 of 2,980 (0.17%)** |
| Alert onsets | board 35, PC 38 (3 differ) |
| Windows whose int8 features are not bit-identical | 685 (23%), max 32 LSB |
| Hazard score difference, max | 0.42 |

The model and the decision chain are exact (step 2: the model is bit-identical to PC TFLite Micro for the same input; section 1 above: the decision chain is identical). The remaining differences come from the mel front end. The board uses esp-dsp's optimized FFT, which rounds slightly differently from PyTorch. That moves a few int8 model inputs by one step, which can shift features by several LSB in some windows. Near a threshold, that can change a decision. This is the same effect as in step 2 (\`../esp32s3_parity/\`). With the portable FFT on the board, the input differences dropped from 110 to 15 per 7.6 M values in step 2. That would cost about 13 ms per second.

## 3. Timing on the board (per 1 s of audio)

| Stage | Median | Max |
|---|---:|---:|
| Mel (streaming: 103 new frames; a clip's first window computes all 200) | 41.4 ms | 80.5 ms |
| int8 feature model (MN04, PSRAM arena) | 320.7 ms | 321.1 ms |
| Heads + scores + rules | 0.34 ms | 0.38 ms |
| **Total** | **362.4 ms** | **402.0 ms** |

Strix 2 uses about **36% of one core** in real time. The second core is free for audio capture. Streaming the mel halves its cost: frames 2–98 of a window are copied from frames 102–198 of the previous window and are bit-identical to recomputing them.

## Not included

- **Thresholds are compiled in from the frozen SINS home example.** A deployment calibrates them on the site's first 24 h and regenerates the header (\`rsed_c/host/gen_detector.py\`); calibration on the device itself is not implemented.
- **There is no microphone driver yet.** Audio comes over USB.
`;export{e as t};