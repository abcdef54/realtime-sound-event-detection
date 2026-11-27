# int8 re-export with neutral calibration data

## Summary (2026-11-27)
**Why:** the int8 models used so far were calibrated on ESC-50 windows, and ESC-50 clips are also hazard test
events, so the quantisation ranges had seen test audio. The new export uses data that is in no evaluation set.

**How to reproduce:**
`.venv-export/bin/python -m rsed.export --models mn04 --window-seconds 5 --hop-seconds 2.5 --quant int8
--calib-source neutral --calib-windows 400 --out-dir exports/calib_neutral` (one model per run; mn02/mn04, 3 s/5 s),
then `rsed hazards extract --backends int8 --export-dir exports/calib_neutral --cache-dir cache/calib_neutral ...`
and `python scripts/compare_int8_calibration.py`.

### Fidelity to fp32 (ESC-50 fold 1, AudioSet head)
| model | window | embedding cosine mean (min), old -> new | AudioSet top-1 agreement | ESC-50 mAP old -> new (fp32) | TFLM arena |
|---|---|---|---|---|---|
| MN04 | 5 s | 0.921 (0.66) -> **0.959 (0.82)** | 0.75 -> **0.82** | 0.863 -> **0.876** (0.888) | 845 KB (unchanged) |
| MN04 | 3 s | 0.900 (0.52) -> 0.920 (0.59) | 0.67 -> 0.68 | 0.849 -> 0.848 (0.860) | 540 KB |
| MN02 | 5 s | 0.948 (0.78) -> 0.946 (0.78) | 0.68 -> 0.70 | 0.808 -> 0.800 (0.827) | 563 KB |
| MN02 | 3 s | 0.951 (0.72) -> 0.959 (0.79) | 0.69 -> 0.71 | 0.782 -> 0.775 (0.790) | 360 KB |

The old models were calibrated on ESC-50 (other folds), so this comparison favours them, and the new ones still
match or beat them. On the hazard background streams, the mean |log p_int8 - log p_fp32| over the 42 hazard
classes is equal for MN04 (0.46 vs 0.46 ASC, 0.35 vs 0.36 SINS) and lower for MN02 with the new calibration
(0.72 -> 0.61 ASC, 0.74 -> 0.65 SINS). For MN04 5 s, TFLite Micro (the device runtime) vs fp32 embedding cosine
rises from 0.912 to 0.958.

### Hazard benchmark
- Recall: no consistent difference (within about 3 points either way).
- False alarms on test: at 5 s the new model has more FA at the 3/h and 6/h budgets (MN04 ASC 5 -> 11, SINS 29 -> 42
  at 3/h), at 3 s it has fewer (MN04 ASC n-shots 9 -> 4 at 3/h, 3 -> 0 at 1/h). None of these differences is
  significant (exact binomial test on equal test hours: p = 0.15-0.27), and the direction flips between windows.
- The old baseline v1 numbers (MN04 int8 5 s, n-shots, 3/h: 47.1 % / 1.54 FA/h on ASC) are reproduced exactly
  from the old cache, so all variants are evaluated on identical audio.

### Why the new model has more false alarms on SINS at 5 s (MN04, n-shots, 3/h)
- Both models use the tune budget alike (31 vs 32 per-hazard episodes on the 11.2 h of SINS tune days).
- The increase on the test days is almost all **siren (6 -> 14)**, plus explosion (4 -> 8) and alarm (0 -> 3).
  The siren threshold is practically unchanged (0.0117 vs 0.0114).
- **Every siren false alarm of both models happens while the TV is on** (SINS label `watching tv`); the explosion
  ones happen mostly while cooking. On the test days the new model scores the TV audio slightly higher in the far tail:
  99.9th percentile of the siren score 0.0071 -> 0.0097, so 16 instead of 7 of the 18,768 test windows cross the
  threshold.
- The 8 kHz SINS home is quiet, so the per-hazard budget (3/h / 11 hazards = 0.27/h, about 3 episodes on tune) puts
  the thresholds at the extreme tail (around 0.01). A threshold set by about 3 windows is very sensitive to small
  score shifts, and 6 vs 14 is itself not significant (exact binomial test, p = 0.12). At 3 s the new model has
  fewer SINS false alarms one-shot (37 -> 32).
- What this shows: in a home, **TV audio is the main false-alarm source for siren/alarm** (and cooking for
  explosion), whichever int8 export is used. Context (TV on / scene) or site calibration is the lever.

**Conclusion:** the neutral calibration is at least as faithful to fp32 and removes the test-data leak; it neither
helps nor hurts the hazard benchmark measurably. Use the `calib_neutral` exports from now on.

## Detailed tables

Old int8: calibrated on 400 ESC-50 windows (ESC-50 clips are also hazard test events).
New int8: 400 windows, CochlScene Train backgrounds (13 scenes, 400 distinct users), 1/3 of them with an
FSD50K dev event mixed in at SNR -6..12 dB; Freesound IDs of hazard test events excluded
(`python -m rsed.export --calib-source neutral`, src/rsed/export/calibration.py).
Same rendered mixtures and streams for every variant; thresholds and N-shots rules chosen on tune.

Each cell: **system recall / FA per hour on test (FA episodes)**.

## mn04, 5 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 36.3% / 1.23 (4) | 36.3% / 1.23 (4) | 49.7% / 2.15 (7) | 55.4% / 3.38 (11) |
| int8 old (ESC-50 calib) | 35.5% / 1.23 (4) | 35.5% / 1.23 (4) | 48.3% / 1.54 (5) | 52.9% / 3.38 (11) |
| int8 new (neutral calib) | 34.5% / 1.23 (4) | 34.5% / 1.23 (4) | 47.1% / 3.08 (10) | 52.6% / 5.23 (17) |

## mn04, 5 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 36.9% / 1.23 (4) | 36.9% / 1.23 (4) | 49.4% / 2.46 (8) | 54.3% / 3.38 (11) |
| int8 old (ESC-50 calib) | 34.3% / 1.23 (4) | 34.3% / 1.23 (4) | 47.1% / 1.54 (5) | 52.3% / 3.38 (11) |
| int8 new (neutral calib) | 34.9% / 1.23 (4) | 34.9% / 1.23 (4) | 46.0% / 3.38 (11) | 52.1% / 5.23 (17) |

## mn04, 5 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 64.1% / 0.81 (11) | 65.1% / 1.10 (15) | 73.1% / 2.72 (37) | 77.5% / 5.01 (68) |
| int8 old (ESC-50 calib) | 62.5% / 0.59 (8) | 63.9% / 0.74 (10) | 73.9% / 2.06 (28) | 79.0% / 4.49 (61) |
| int8 new (neutral calib) | 65.7% / 0.81 (11) | 67.9% / 1.25 (17) | 74.8% / 3.17 (43) | 78.7% / 5.52 (75) |

## mn04, 5 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 65.7% / 0.81 (11) | 68.6% / 1.10 (15) | 74.0% / 2.65 (36) | 77.2% / 4.93 (67) |
| int8 old (ESC-50 calib) | 66.6% / 0.74 (10) | 71.7% / 1.62 (22) | 76.7% / 2.14 (29) | 79.6% / 4.71 (64) |
| int8 new (neutral calib) | 64.3% / 0.81 (11) | 68.6% / 1.18 (16) | 75.9% / 3.09 (42) | 80.0% / 5.30 (72) |

## mn02, 5 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 30.6% / 2.77 (9) | 30.6% / 2.77 (9) | 40.7% / 3.08 (10) | 46.0% / 7.38 (24) |
| int8 old (ESC-50 calib) | 20.3% / 1.23 (4) | 20.3% / 1.23 (4) | 36.1% / 2.77 (9) | 44.1% / 7.38 (24) |
| int8 new (neutral calib) | 23.2% / 1.54 (5) | 23.2% / 1.54 (5) | 35.4% / 2.46 (8) | 44.2% / 8.00 (26) |

## mn02, 5 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 30.3% / 2.77 (9) | 30.3% / 2.77 (9) | 40.7% / 4.00 (13) | 45.3% / 9.54 (31) |
| int8 old (ESC-50 calib) | 20.7% / 1.23 (4) | 20.7% / 1.23 (4) | 35.6% / 3.08 (10) | 43.3% / 7.38 (24) |
| int8 new (neutral calib) | 23.3% / 1.54 (5) | 23.3% / 1.54 (5) | 36.9% / 3.08 (10) | 43.5% / 7.38 (24) |

## mn02, 5 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 80.9% / 1.62 (22) | 83.1% / 3.17 (43) | 86.4% / 4.64 (63) | 88.4% / 6.19 (84) |
| int8 old (ESC-50 calib) | 77.8% / 1.03 (14) | 80.7% / 1.25 (17) | 84.7% / 1.99 (27) | 87.1% / 4.79 (65) |
| int8 new (neutral calib) | 76.4% / 1.03 (14) | 77.6% / 1.18 (16) | 82.9% / 3.17 (43) | 85.6% / 4.86 (66) |

## mn02, 5 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 80.1% / 1.62 (22) | 83.1% / 3.24 (44) | 86.3% / 4.71 (64) | 87.9% / 5.96 (81) |
| int8 old (ESC-50 calib) | 77.6% / 1.03 (14) | 81.3% / 1.55 (21) | 85.0% / 2.80 (38) | 88.0% / 4.49 (61) |
| int8 new (neutral calib) | 77.2% / 1.18 (16) | 77.5% / 1.62 (22) | 83.0% / 3.68 (50) | 86.2% / 5.30 (72) |

## mn04, 3 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 35.6% / 0.00 (0) | 35.6% / 0.00 (0) | 50.0% / 1.85 (6) | 55.5% / 4.31 (14) |
| int8 old (ESC-50 calib) | 30.0% / 0.62 (2) | 30.0% / 0.62 (2) | 42.8% / 1.23 (4) | 50.7% / 4.31 (14) |
| int8 new (neutral calib) | 28.8% / 0.00 (0) | 28.8% / 0.00 (0) | 41.1% / 0.62 (2) | 52.4% / 3.08 (10) |

## mn04, 3 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 39.0% / 0.62 (2) | 39.0% / 0.62 (2) | 51.7% / 4.00 (13) | 55.2% / 5.54 (18) |
| int8 old (ESC-50 calib) | 32.7% / 0.92 (3) | 32.7% / 0.92 (3) | 45.5% / 2.77 (9) | 52.1% / 6.46 (21) |
| int8 new (neutral calib) | 37.9% / 0.00 (0) | 37.9% / 0.00 (0) | 45.3% / 1.23 (4) | 53.3% / 4.00 (13) |

## mn04, 3 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 63.5% / 0.88 (12) | 63.6% / 0.88 (12) | 73.7% / 1.69 (23) | 77.2% / 3.46 (47) |
| int8 old (ESC-50 calib) | 70.8% / 0.81 (11) | 72.6% / 1.03 (14) | 79.1% / 2.72 (37) | 82.1% / 4.27 (58) |
| int8 new (neutral calib) | 68.6% / 0.96 (13) | 69.5% / 1.10 (15) | 76.5% / 2.36 (32) | 80.7% / 4.27 (58) |

## mn04, 3 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 64.9% / 1.25 (17) | 66.5% / 1.18 (16) | 75.8% / 1.55 (21) | 79.5% / 3.76 (51) |
| int8 old (ESC-50 calib) | 72.1% / 1.33 (18) | 74.0% / 1.91 (26) | 79.6% / 2.50 (34) | 83.1% / 4.93 (67) |
| int8 new (neutral calib) | 69.7% / 1.62 (22) | 71.8% / 1.40 (19) | 77.5% / 2.43 (33) | 81.4% / 5.23 (71) |

## mn02, 3 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 27.5% / 0.92 (3) | 27.5% / 0.92 (3) | 38.1% / 1.85 (6) | 47.6% / 7.38 (24) |
| int8 old (ESC-50 calib) | 24.4% / 1.54 (5) | 24.4% / 1.54 (5) | 37.2% / 1.85 (6) | 43.7% / 4.31 (14) |
| int8 new (neutral calib) | 24.0% / 1.54 (5) | 24.0% / 1.54 (5) | 36.4% / 2.15 (7) | 46.5% / 3.38 (11) |

## mn02, 3 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 33.2% / 2.77 (9) | 33.2% / 2.77 (9) | 42.5% / 4.62 (15) | 49.3% / 11.08 (36) |
| int8 old (ESC-50 calib) | 33.2% / 1.23 (4) | 33.2% / 1.23 (4) | 39.3% / 2.15 (7) | 45.0% / 4.92 (16) |
| int8 new (neutral calib) | 30.1% / 1.85 (6) | 30.1% / 1.85 (6) | 39.5% / 2.77 (9) | 47.9% / 6.15 (20) |

## mn02, 3 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 81.3% / 0.74 (10) | 81.5% / 1.25 (17) | 84.6% / 3.02 (41) | 88.6% / 6.11 (83) |
| int8 old (ESC-50 calib) | 77.4% / 0.52 (7) | 80.1% / 1.18 (16) | 85.3% / 2.95 (40) | 87.9% / 4.20 (57) |
| int8 new (neutral calib) | 80.2% / 1.10 (15) | 81.1% / 1.18 (16) | 85.9% / 2.21 (30) | 88.1% / 4.27 (58) |

## mn02, 3 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 81.7% / 0.88 (12) | 83.6% / 2.50 (34) | 85.9% / 4.27 (58) | 89.1% / 5.89 (80) |
| int8 old (ESC-50 calib) | 79.8% / 0.81 (11) | 82.4% / 1.33 (18) | 85.5% / 3.09 (42) | 88.6% / 5.01 (68) |
| int8 new (neutral calib) | 81.0% / 1.62 (22) | 82.0% / 1.91 (26) | 86.6% / 3.17 (43) | 88.6% / 4.34 (59) |

### per-hazard recall, mn04 5 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 47% | 46% | 42% |
| explosion | 39% | 11% | 17% |
| glass_break | 68% | 67% | 66% |
| scream | 47% | 47% | 51% |
| alarm | 31% | 24% | 27% |
| baby_cry | 62% | 46% | 48% |
| siren | 72% | 77% | 71% |
| shout_yell | 6% | 0% | 3% |
| fire | 5% | 8% | 6% |
| fireworks | 52% | 52% | 49% |
| dog_bark | 74% | 67% | 63% |

### per-hazard recall, mn04 5 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 33% | 53% | 31% |
| explosion | 100% | 100% | 100% |
| glass_break | 84% | 89% | 87% |
| scream | 78% | 82% | 82% |
| alarm | 94% | 94% | 96% |
| baby_cry | 89% | 80% | 78% |
| siren | 92% | 94% | 95% |
| shout_yell | 7% | 13% | 16% |
| fire | 51% | 43% | 60% |
| fireworks | 97% | 98% | 97% |
| dog_bark | 98% | 98% | 98% |

### per-hazard recall, mn02 5 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 36% | 30% | 26% |
| explosion | 6% | 0% | 11% |
| glass_break | 38% | 35% | 39% |
| scream | 39% | 41% | 36% |
| alarm | 45% | 39% | 29% |
| baby_cry | 62% | 55% | 62% |
| siren | 72% | 62% | 62% |
| shout_yell | 0% | 1% | 1% |
| fire | 6% | 6% | 4% |
| fireworks | 45% | 41% | 39% |
| dog_bark | 67% | 48% | 65% |

### per-hazard recall, mn02 5 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 86% | 72% | 76% |
| explosion | 100% | 100% | 100% |
| glass_break | 92% | 93% | 89% |
| scream | 83% | 93% | 84% |
| alarm | 76% | 61% | 75% |
| baby_cry | 95% | 97% | 96% |
| siren | 99% | 98% | 96% |
| shout_yell | 3% | 7% | 6% |
| fire | 75% | 68% | 62% |
| fireworks | 98% | 97% | 98% |
| dog_bark | 99% | 98% | 100% |

### per-hazard recall, mn04 3 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 56% | 43% | 40% |
| explosion | 28% | 11% | 22% |
| glass_break | 66% | 59% | 57% |
| scream | 44% | 42% | 40% |
| alarm | 47% | 39% | 45% |
| baby_cry | 76% | 62% | 66% |
| siren | 78% | 72% | 70% |
| shout_yell | 4% | 6% | 3% |
| fire | 7% | 5% | 6% |
| fireworks | 54% | 50% | 50% |
| dog_bark | 74% | 65% | 70% |

### per-hazard recall, mn04 3 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 41% | 59% | 56% |
| explosion | 100% | 100% | 100% |
| glass_break | 84% | 86% | 84% |
| scream | 78% | 84% | 82% |
| alarm | 96% | 92% | 94% |
| baby_cry | 88% | 90% | 89% |
| siren | 95% | 95% | 95% |
| shout_yell | 9% | 16% | 12% |
| fire | 54% | 54% | 51% |
| fireworks | 98% | 99% | 96% |
| dog_bark | 98% | 98% | 97% |

### per-hazard recall, mn02 3 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 37% | 47% | 41% |
| explosion | 17% | 17% | 11% |
| glass_break | 40% | 38% | 32% |
| scream | 30% | 27% | 32% |
| alarm | 35% | 35% | 55% |
| baby_cry | 68% | 65% | 62% |
| siren | 74% | 67% | 71% |
| shout_yell | 0% | 1% | 1% |
| fire | 5% | 2% | 7% |
| fireworks | 59% | 50% | 51% |
| dog_bark | 74% | 61% | 58% |

### per-hazard recall, mn02 3 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 80% | 78% | 83% |
| explosion | 100% | 100% | 100% |
| glass_break | 92% | 92% | 93% |
| scream | 84% | 93% | 88% |
| alarm | 67% | 63% | 57% |
| baby_cry | 99% | 100% | 99% |
| siren | 99% | 99% | 100% |
| shout_yell | 3% | 3% | 6% |
| fire | 76% | 68% | 73% |
| fireworks | 100% | 98% | 100% |
| dog_bark | 98% | 98% | 99% |

