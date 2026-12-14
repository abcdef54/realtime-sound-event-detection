# Volume augmentation for the separate normal head

The Hospital recipe with 5% synthetic quiet, 85% CochlScene and 10% labelled normal audio (N1)
detected one additional scream after augmentation. It also triggered on one more glass confuser.
The difference in real detections was +0.28 percentage points (paired 95% interval 0 to +1.05).
Keep both variants for further testing. No deployment settings changed.
The [quiet transfer comparison](quiet_transfer.md) tests Hospital N1 against Strix 3.7 Quiet on SINS.

## Replay

Each pair shows original training → training at three volume levels. Use the same
[normal head protocol](normal.md), including Hospital glass B on 13 scenes, seed 0, and shipped
Home glass A. Hospital targets two calibration episodes per learned class and Home targets one.
The screened background column counts episodes after excluding known hazards and uncertain rows.
The hard negatives are 110 isolated glass confuser trials. Real counts include all eight hazards.

| Recipe | Quiet / ambient / labels (%) | Hospital real /355 | Hospital background | Hospital hard false /110 | Home real /355 |
|---|---|---|---|---|---|
| Head off | — | 238 | 6 | 8 | 275 |
| N0 | 0 / 100 / 0 | 241 → 241 | 6 → 6 | 8 → 9 | 278 → 278 |
| N1 | 5 / 85 / 10 | 241 → 242 | 5 → 5 | 8 → 9 | 272 → 272 |
| N2 | 5 / 75 / 20 | 240 → 241 | 6 → 6 | 8 → 9 | 268 → 268 |
| N3 | 5 / 65 / 30 | 238 → 239 | 6 → 6 | 8 → 9 | 264 → 265 |
| N4 | 5 / 45 / 50 | 235 → 236 | 6 → 6 | 8 → 9 | 263 → 263 |
| N5 | 0 / 80 / 20 | 240 → 240 | 6 → 6 | 9 → 9 | 269 → 270 |
| Labels | 0 / 0 / 100 | 230 → 230 | 7 → 6 | 9 → 8 | 256 → 257 |

- The calibration counts match per class. Overlapping alerts merged into 14 or 15 Hospital
  episodes (14 → 15 for N1, 14 → 14 for N2). With the lower Hospital budget N1 detected 235
  events in both arms. All three quiet draws agreed on the table counts.
- N1 on Hospital detected 15/44 glass events in both arms and triggered on 2/26 ordinary clips.
  N2 gained one glass detection (14 → 15). At Home, N0 kept 278 hits but triggered on 9 of
  26 ordinary clips after augmentation versus 8 before.
- [Hospital](gain_hospital.csv) and [Home](gain_home.csv) include both budgets and each seed.
  The paired columns compare each augmented fit to its original and each original to head off.
  Independent normal ROC AUC compares the 26 ordinary intervals (equal mass per interval) with
  the first maximum-overlap window of each real event. Source differences can influence this metric.

## Method

- Apply −6 dB, original gain and +6 dB to the waveform before PCM16 conversion and INT8 extraction.
  On the boosted version, compress peaks above 0.9 smoothly to stay below full scale. On 109 labelled
  training intervals the measured increase in RMS ranged from 4.54 to 6.00 dB (median 5.97).
  The augmentation changes the whole mixture, including its background. Nonlinear peak limiting
  can also change its spectrum. Original features matched all 1,502 labelled windows, 1,502
  backgrounds and 1,502 event mixtures exactly.
- Ambient uses CochlScene for Hospital and SINS for Home. Both profiles retain events mixed onto
  both sources. Divide each sample's weight equally among versions, preserving regularization
  and class balance. Calibration and evaluation use the original audio only.
- Quiet contains digital silence plus four white and four pink noise samples at each RMS level
  from −90 to −50 dBFS in 5 dB steps. Silence has identical copies and unchanged total weight.
  Seeds 0–2 vary only the synthetic noise. The logistic fit is deterministic. N0, N5 and labels
  have no synthetic noise and are fitted once per condition. All variants reuse the same real audio.

## Reproduction

After the [normal study](normal.md#reproduction), run from the repository root. The optional export
creates three local WAVs for each labelled training interval with a CSV index. Generated audio stays
under `results/glass_retrain/normal_head/gain/audio/`. The full reports and fitted heads are in the
adjacent site directories.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/gain_audio.py"
.venv-export/bin/python "$study/gain_audio.py" --export-labels
.venv/bin/python "$study/gain_study.py" hospital
.venv/bin/python "$study/gain_study.py" home
```
