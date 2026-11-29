# Deployed int8 detectors (as on the ESP32-S3) vs FP32 on SINS, 24 h calibration

Tyto 1 Refit (MN02) and Strix 1 Folded (MN04). int8 = the exact models flashed to the board, run with TFLite Micro reference kernels (bit-exact with the board on 296 windows), inputs quantised like the board. Same windows, rules, fallback and 13.58 h home test as `strix_compact_24h_with_mn01.md`. Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream), fire counts toward false alarms only.

| Model | Scores and thresholds | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | FP32 (published) | 62.9% | 21.8% | 5.9% | 5 | 0.37 |
| Tyto | int8, FP32 thresholds | 62.8% | 20.6% | 6.2% | 5 | 0.37 |
| Tyto | int8, recalibrated on int8 first 24 h | 57.9% | 17.7% | 7.3% | 6 | 0.44 |
| Tyto | FP32, recalibrated (check) | 62.9% | 21.8% | 5.9% | 5 | 0.37 |
| Strix | FP32 (published) | 77.5% | 41.2% | 17.5% | 6 | 0.44 |
| Strix | int8, FP32 thresholds | 74.7% | 37.4% | 14.1% | 22 | 1.62 |
| Strix | int8, recalibrated on int8 first 24 h | 75.9% | 39.2% | 15.8% | 13 | 0.96 |
| Strix | FP32, recalibrated (check) | 77.5% | 41.2% | 17.5% | 6 | 0.44 |

## Per hazard, loud recall and false alarms

| Model | Hazard | FP32 loud | int8 recal loud | FP32 FA | int8 recal FA |
|---|---|---:|---:|---:|---:|
| Tyto | explosion | 91.7% | 83.3% | 0 | 0 |
| Tyto | glass_break | 27.4% | 27.4% | 1 | 0 |
| Tyto | scream | 80.2% | 69.8% | 1 | 1 |
| Tyto | alarm | 32.4% | 41.2% | 1 | 4 |
| Tyto | baby_cry | 52.5% | 27.5% | 1 | 0 |
| Tyto | siren | 84.0% | 88.3% | 0 | 0 |
| Tyto | fire | 3.5% | 4.1% | 0 | 0 |
| Tyto | fireworks | 74.3% | 68.6% | 1 | 1 |
| Tyto | dog_bark | 69.1% | 61.7% | 0 | 0 |
| Strix | explosion | 83.3% | 91.7% | 0 | 0 |
| Strix | glass_break | 67.2% | 62.9% | 3 | 4 |
| Strix | scream | 81.9% | 78.0% | 0 | 0 |
| Strix | alarm | 41.2% | 61.8% | 0 | 0 |
| Strix | baby_cry | 85.0% | 77.5% | 0 | 2 |
| Strix | siren | 94.7% | 95.7% | 2 | 6 |
| Strix | fire | 1.8% | 0.0% | 0 | 0 |
| Strix | fireworks | 74.3% | 74.3% | 0 | 0 |
| Strix | dog_bark | 82.7% | 79.6% | 1 | 1 |

Per-hazard false alarms do not add up to the totals, because episodes of different hazards can overlap. Loud events per hazard: explosion 12, glass break 186, scream 182, alarm 34, baby cry 40, siren 94, fire 170, fireworks 140, dog bark 162. Hazards with few events, such as explosion, alarm and baby cry, swing by several points for one or two events.

## What it shows

- **The setup reproduces FP32 exactly.** Both FP32 rows match the published compact benchmark, and recalibrating FP32 reproduces its thresholds and results.
- **Strix int8, recalibrated on int8 scores (the realistic deployment case):**
  - Recall is 1.6 / 2.0 / 1.7 points lower (loud / mid / 0 dB). That is in line with the 2–3 points measured for earlier int8 detectors.
  - **False alarms roughly double: 6 → 13 in 13.58 h (0.44 → 0.96 per hour).** The extra false alarms come mostly from siren (2 → 6) and baby cry (0 → 2), which are AudioSet-based hazards, and glass break (3 → 4).
- **Strix int8 with the FP32 thresholds is worse: 22 false alarms (1.62 per hour), 18 of them from glass break.** int8 raises the glass-break score on home background (+1.4 logits on average, see `../esp32s3_parity/`). So the thresholds must be calibrated on the device's own int8 scores.
- **Tyto int8 with the FP32 thresholds is almost lossless:** 62.8 / 20.6 / 6.2% recall with the same 5 false alarms. Recalibrating on int8 scores picks stricter thresholds and loses 5.0 / 4.1 points loud / mid. The largest losses are baby cry (52.5 → 27.5%, 40 events) and scream (80.2 → 69.8%).
- **The supervised hazards (glass break, scream, fire) lose a moderate amount under int8 recalibration.** For Strix: glass break 67.2 → 62.9%, scream 81.9 → 78.0%; fire stays near 0 in both. Retraining these three heads on int8 features would address only this part. It would not address the extra siren and baby cry false alarms, which come from the int8 backbone's AudioSet outputs.
- **There is an export flaw that does not affect these results.** The int8 output range of the AudioSet logits ends at +0.60 (Tyto) and +0.73 (Strix), because the neutral calibration audio has few loud hazard sounds. Every deployed AudioSet threshold lies below that cap, and the fallback only accumulates windows below the threshold, so no decision changes. A re-export with calibration audio that contains hazard sounds should still fix it.

Produced by `scripts/strix_int8_board_benchmark.py`; numbers in `strix_int8_board_24h.json`.
