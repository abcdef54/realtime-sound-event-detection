# Burst/pop and Bang as Strix explosion inputs

This study compares five configurations of the merged explosion output on Strix 3.6 and Strix 3.7 Quiet, in both quiet and hospital-like settings. The 3.7 hospital-like setting is an experimental replay using the 3.6 hospital policy and the previously calibrated hospital thresholds for the 3.7 adult-cry head. The other seven hazard scores and their threshold rules carry over from each base.

| Arm | Readout inputs |
|---|---|
| Stock | Released calibrated OR of Explosion (426), Boom (436), Fireworks (432) and Firecracker (433) |
| Refit | Linear head on the same four logits |
| Burst/pop | Refit inputs plus Burst, pop (434) |
| Bang | Refit inputs plus Bang (466) |
| Both | Refit inputs plus both new logits |

The refits use the same INT8 input bytes, training windows, seed and regularization. Explosion and fireworks use the existing merged class definition. The four existing logits are identical across the two bases, so each candidate head is fitted once and evaluated in every base/profile combination. The refit is a control for changing the readout and retraining. Comparing the three extensions with that control isolates the additional inputs.

## Evaluation

The [quiet refit follow-up](quiet_refit.md) tests the four-input refit with quiet development mixtures and additional SINS background.

Calibration comparisons select thresholds on the default SINS calibration stream or the selected CochlScene Train draw. Matched Test diagnostics choose the largest common episode pair within each stock budget. They match **total episodes and explosion episodes**. The direct cross-base diagnostic intersects attainable episode pairs across both bases. Candidate thresholds are ranked by timely recall and delay on held-out Dev explosion/fireworks mixtures. The existing event labels and release thresholds are retained for the original baseline replay.

The 98 real recordings and Test event labels are opened after threshold selection. Recall measures correct-class detection within five seconds, with the total pooled across 353 events. Quiet background rates come from SINS Test and hospital-like background rates from reviewed CochlScene Val and unreviewed CochlScene Test. The separate FSD50K Eval challenge uses predominant thunder and door slams with no labelled explosion, boom, fireworks or gunshot. Its rows are dataset-labelled clips, and the result counts clips in which the explosion output fired.

## Results

**The three additions all lose real-recording recall against the stock detector at matched Test alert budgets.** In the quiet diagnostic, the four-input refit detects 63 of 66 real events versus 61 for stock. It transfers back to the calibration stream with eight more background episodes on both bases. At the thresholds selected on calibration, all refits lose real explosion recall relative to stock.

### Recall at matched Test background budgets

Each profile has an **explosion recall** row and an **all-hazard recall** row. The five arms in each row have the same total and explosion episode counts. Profile and base are held fixed within a row. No joint Test-background episode pair was attainable across both bases within their stock ceilings. The hospital bases can also be compared at **8 total / 2 explosion episodes on reviewed CochlScene Val**, where each base gives **46, 44, 42, 40, 42 out of 66** real explosion detections in the order shown below.

| Base and profile | Background total / explosion | Measure | Retuned stock | Refit | Burst/pop | Bang | Both |
|---|---:|---|---:|---:|---:|---:|---:|
| 3.6 · Quiet | 7/0 (0.52/h) | Explosion | 61/66 (92.42%) | 63/66 (95.45%) | 58/66 (87.88%) | 60/66 (90.91%) | 58/66 (87.88%) |
|  |  | All hazards | 277/353 (78.47%) | 279/353 (79.04%) | 274/353 (77.62%) | 276/353 (78.19%) | 274/353 (77.62%) |
| 3.6 · Hospital-like | 10/1 (1.51/h) | Explosion | 53/66 (80.30%) | 23/66 (34.85%) | 33/66 (50.00%) | 21/66 (31.82%) | 35/66 (53.03%) |
|  |  | All hazards | 241/353 (68.27%) | 211/353 (59.77%) | 221/353 (62.61%) | 209/353 (59.21%) | 223/353 (63.17%) |
| 3.7 Quiet · Quiet | 6/0 (0.44/h) | Explosion | 61/66 (92.42%) | 63/66 (95.45%) | 58/66 (87.88%) | 60/66 (90.91%) | 58/66 (87.88%) |
|  |  | All hazards | 285/353 (80.74%) | 287/353 (81.30%) | 282/353 (79.89%) | 284/353 (80.45%) | 282/353 (79.89%) |
| 3.7 Quiet · Hospital-like | 11/1 (1.66/h) | Explosion | 53/66 (80.30%) | 23/66 (34.85%) | 33/66 (50.00%) | 21/66 (31.82%) | 35/66 (53.03%) |
|  |  | All hazards | 239/353 (67.71%) | 209/353 (59.21%) | 219/353 (62.04%) | 207/353 (58.64%) | 221/353 (62.61%) |

Changes from the retuned stock head at the same Test alert budget, in **percentage points of explosion recall / total recall**.

| Base and profile | Refit | Burst/pop | Bang | Both |
|---|---:|---:|---:|---:|
| 3.6 · Quiet | +3.03 / +0.57 | -4.55 / -0.85 | -1.52 / -0.28 | -4.55 / -0.85 |
| 3.6 · Hospital-like | -45.45 / -8.50 | -30.30 / -5.67 | -48.48 / -9.07 | -27.27 / -5.10 |
| 3.7 Quiet · Quiet | +3.03 / +0.57 | -4.55 / -0.85 | -1.52 / -0.28 | -4.55 / -0.85 |
| 3.7 Quiet · Hospital-like | -45.45 / -8.50 | -30.30 / -5.67 | -48.48 / -9.07 | -27.27 / -5.10 |

### Recall of the other seven hazards

In each profile, the five arms produce the same correct-class counts for these hazards.

| Hazard | Events | 3.6 quiet | 3.7 quiet | 3.6 hospital | 3.7 hospital replay |
|---|---:|---:|---:|---:|---:|
| Glass break | 44 | 23/44 (52.27%) | 23/44 (52.27%) | 14/44 (31.82%) | 14/44 (31.82%) |
| Scream | 50 | 36/50 (72.00%) | 36/50 (72.00%) | 35/50 (70.00%) | 35/50 (70.00%) |
| Alarm | 6 | 5/6 (83.33%) | 5/6 (83.33%) | 5/6 (83.33%) | 5/6 (83.33%) |
| Baby cry | 56 | 50/56 (89.29%) | 50/56 (89.29%) | 41/56 (73.21%) | 41/56 (73.21%) |
| Siren | 16 | 15/16 (93.75%) | 15/16 (93.75%) | 15/16 (93.75%) | 15/16 (93.75%) |
| Dog bark | 52 | 48/52 (92.31%) | 48/52 (92.31%) | 45/52 (86.54%) | 44/52 (84.62%) |
| Adult cry | 63 | 39/63 (61.90%) | 47/63 (74.60%) | 33/63 (52.38%) | 32/63 (50.79%) |

### Calibration policy transfer

Each line lists the stock, refit, Burst/pop, Bang, and both arms, in that order. The total alert rate for the quiet rows uses SINS Test. The total alert rate for the hospital rows uses unreviewed CochlScene Test. See the full results for the individual rates on reviewed CochlScene Val and for the label-inferred rates on the real collection.

| Base and profile | Calibration total / explosion | Real explosion hits out of 66 | All real hits out of 353 | Test alerts/h |
|---|---:|---|---|---|
| 3.6 · Quiet | 13/1 | 59 / 51 / 52 / 47 / 52 | 275 / 267 / 268 / 263 / 268 | 0.52 / 0.52 / 0.52 / 0.52 / 0.52 |
| 3.6 · Hospital-like | 15/1 | 46 / 28 / 37 / 27 / 37 | 234 / 216 / 225 / 215 / 225 | 1.51 / 1.66 / 1.66 / 1.66 / 1.66 |
| 3.7 Quiet · Quiet | 12/1 | 59 / 51 / 52 / 47 / 52 | 283 / 275 / 276 / 271 / 276 | 0.44 / 0.44 / 0.44 / 0.44 / 0.44 |
| 3.7 Quiet · Hospital-like | 15/1 | 46 / 28 / 37 / 27 / 37 | 232 / 214 / 223 / 213 / 223 | 1.66 / 1.82 / 1.82 / 1.82 / 1.82 |

### Simulated mixtures and confusing sounds

At the 3.6 hospital Test match of **10 / 1**, the stock readout detects **19/30** explosion mixtures and **115/350** fireworks mixtures. The joint extension detects **7/30** and **140/350**, respectively. Its pooled mixture recall rises from **134/380 (35.26%) to 147/380 (38.68%)** while real explosion recall falls from **53/66 to 35/66**. The same change in explosion and fireworks mixture counts appears on the 3.7 hospital replay at **11 / 1**.

At those two hospital Test points, the joint extension fires on **6/33** predominant thunder clips and **0/38** door-slam clips, versus **30/33** and **3/38** for the retuned stock readout. On quiet SINS Test at each base's matched point, the corresponding counts are **18/33** and **1/38**, versus **31/33** and **11/38** for stock. These are clip-level challenge results from FSD50K Eval, with SINS and CochlScene background rates reported separately.

## Reproduction

Use the repository data root, the export environment, and the [527-logit INT8 feature cache](../strix_full_audioset/README.md).

```bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_explosion_logits
python "$study/study_explosion.py" fit
python "$study/study_explosion.py" evaluate
```

Candidate heads and locked policies are saved under `results/strix_explosion_logits`. [Full results](results.json) include per-class counts, recall timing, background rates, mixture levels, and the confuser challenge.
