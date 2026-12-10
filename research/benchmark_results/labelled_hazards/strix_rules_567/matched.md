# Comparing Strix policies at the same background episode count

The comparison gives the three-rule baseline the same observed count of user-facing alarm episodes as each experimental arm on the same background recording set. The threshold sweep covers 0 to 2 logit units in steps of 0.01. It adjusts the primary cutoff, fallback cutoff, early-alert cutoff or all three together. The fallback cutoff moves by three times the offset for its three-window accumulation. Site score offsets, backbone, heads, history coefficients, vote counts and relabelling stay fixed.

Among settings at the target count, selection maximizes macro recall on the 511 development mixtures, then the number of timely development detections, then chooses the smaller offset. Each reported arm attained its exact budget. The experiment uses background test counts to match an observed operating point retrospectively. The real and mixture test labels play no role in threshold selection. The separate Val-matched hospital-like comparison allows the same chosen thresholds to be checked on CochlScene Test without matching on Test.

Each pair below gives **retuned three-rule baseline / experimental arm**, with correct detection within five seconds. The two operating profiles replay the same 98 recordings and 353 events. Background counts are episodes across all hazards. Class-specific episodes can overlap or be contiguous across different classes, so their counts need not sum to the global episode count. The CochlScene Test background has no individual listening verdicts for this study.

At nine SINS episodes in 13.58 hours the retuned baseline detects 286 real events and the combined arm detects 275. At seventeen CochlScene Test episodes in 6.61 hours the corresponding totals are 245 and 240. The combined arm catches three more real baby cries in the hospital-like profile (46 of 56 versus 43). The baseline wins on total mixture detections at each matched count.

Selecting the hospital-like baseline at fourteen reviewed Val episodes gives 244 real hits and 1,411 mixture hits. On the separate Test stream this same baseline produces fourteen episodes, compared with seventeen for the combined arm (240 real hits and 1,375 mixture hits). These are empirical comparisons for the frozen new rules and the tested baseline sweep. A new deployment would need independent calibration of the chosen operating point.

## Home, SINS Test

| Arm | Episodes per policy | Real hits | Mixture hits | Baseline threshold family | Offset |
|---|---:|---:|---:|---|---:|
| 5 | 5 | 280 / 267 | 1193 / 1148 | primary | 0.33 |
| 6 | 5 | 280 / 267 | 1193 / 1158 | primary | 0.33 |
| 7 | 9 | 286 / 275 | 1225 / 1160 | primary | 0.59 |
| 567 | 9 | 286 / 275 | 1225 / 1169 | primary | 0.59 |

### Real recordings

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 60 / 58 | 60 / 58 | 60 / 58 | 60 / 58 |
| glass_break | 44 | 21 / 16 | 21 / 16 | 22 / 20 | 22 / 20 |
| scream | 50 | 37 / 36 | 37 / 36 | 38 / 38 | 38 / 38 |
| alarm | 6 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 |
| baby_cry | 56 | 51 / 50 | 51 / 50 | 52 / 50 | 52 / 50 |
| siren | 16 | 15 / 15 | 15 / 15 | 15 / 15 | 15 / 15 |
| dog_bark | 52 | 48 / 48 | 48 / 48 | 48 / 48 | 48 / 48 |
| adult_cry | 63 | 43 / 39 | 43 / 39 | 46 / 41 | 46 / 41 |

### Test mixtures

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 380 | 134 / 130 | 134 / 130 | 139 / 132 | 139 / 132 |
| glass_break | 465 | 163 / 150 | 163 / 150 | 170 / 151 | 170 / 151 |
| scream | 455 | 337 / 329 | 337 / 330 | 347 / 330 | 347 / 331 |
| alarm | 85 | 44 / 39 | 44 / 40 | 45 / 41 | 45 / 42 |
| baby_cry | 160 | 96 / 91 | 96 / 95 | 102 / 91 | 102 / 95 |
| siren | 235 | 157 / 153 | 157 / 154 | 159 / 157 | 159 / 158 |
| dog_bark | 405 | 234 / 229 | 234 / 231 | 234 / 231 | 234 / 232 |
| adult_cry | 90 | 28 / 27 | 28 / 28 | 29 / 27 | 29 / 28 |

### Background episodes per class

| Hazard | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|
| explosion | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| glass_break | 0 / 0 | 0 / 0 | 2 / 4 | 2 / 4 |
| scream | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| alarm | 0 / 0 | 0 / 0 | 1 / 0 | 1 / 0 |
| baby_cry | 2 / 1 | 2 / 1 | 2 / 1 | 2 / 1 |
| siren | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| dog_bark | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| adult_cry | 2 / 2 | 2 / 2 | 3 / 2 | 3 / 2 |

## Hospital-like, CochlScene Test

| Arm | Episodes per policy | Real hits | Mixture hits | Baseline threshold family | Offset |
|---|---:|---:|---:|---|---:|
| 5 | 10 | 228 / 227 | 1356 / 1347 | early | 0.38 |
| 6 | 14 | 244 / 234 | 1411 / 1369 | all | 0.26 |
| 7 | 13 | 241 / 234 | 1399 / 1354 | all | 0.22 |
| 567 | 17 | 245 / 240 | 1427 / 1375 | all | 0.33 |

### Real recordings

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 46 / 46 | 53 / 49 | 51 / 46 | 53 / 49 |
| glass_break | 44 | 8 / 7 | 8 / 9 | 8 / 7 | 9 / 9 |
| scream | 50 | 35 / 35 | 38 / 35 | 38 / 37 | 38 / 37 |
| alarm | 6 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 |
| baby_cry | 56 | 41 / 41 | 43 / 43 | 43 / 45 | 43 / 46 |
| siren | 16 | 15 / 15 | 15 / 15 | 15 / 15 | 15 / 15 |
| dog_bark | 52 | 45 / 45 | 45 / 45 | 45 / 45 | 45 / 45 |
| adult_cry | 63 | 33 / 33 | 37 / 33 | 36 / 34 | 37 / 34 |

### Test mixtures

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 380 | 114 / 114 | 134 / 119 | 129 / 114 | 135 / 119 |
| glass_break | 465 | 247 / 240 | 257 / 242 | 255 / 242 | 263 / 244 |
| scream | 455 | 367 / 366 | 378 / 373 | 377 / 366 | 382 / 373 |
| alarm | 85 | 62 / 62 | 63 / 63 | 63 / 63 | 63 / 64 |
| baby_cry | 160 | 126 / 126 | 132 / 130 | 132 / 126 | 133 / 130 |
| siren | 235 | 179 / 179 | 182 / 182 | 180 / 181 | 182 / 183 |
| dog_bark | 405 | 261 / 260 | 265 / 260 | 263 / 262 | 269 / 262 |
| adult_cry | 0 | — | — | — | — |

### Background episodes per class

| Hazard | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|
| explosion | 1 / 1 | 1 / 2 | 1 / 1 | 2 / 2 |
| glass_break | 3 / 3 | 4 / 4 | 4 / 3 | 5 / 4 |
| scream | 2 / 2 | 4 / 2 | 4 / 4 | 4 / 4 |
| alarm | 1 / 1 | 1 / 1 | 1 / 1 | 2 / 1 |
| baby_cry | 2 / 2 | 5 / 2 | 4 / 4 | 5 / 4 |
| siren | 0 / 0 | 0 / 2 | 0 / 0 | 0 / 2 |
| dog_bark | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| adult_cry | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

## Hospital-like, reviewed CochlScene Val

| Arm | Episodes per policy | Real hits | Mixture hits | Baseline threshold family | Offset |
|---|---:|---:|---:|---|---:|
| 5 | 9 | 235 / 227 | 1374 / 1347 | fallback | 0.22 |
| 6 | 12 | 241 / 234 | 1399 / 1369 | all | 0.22 |
| 7 | 10 | 235 / 234 | 1383 / 1354 | all | 0.14 |
| 567 | 14 | 244 / 240 | 1411 / 1375 | all | 0.26 |

### Real recordings

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 49 / 46 | 51 / 49 | 48 / 46 | 53 / 49 |
| glass_break | 44 | 8 / 7 | 8 / 9 | 8 / 7 | 8 / 9 |
| scream | 50 | 36 / 35 | 38 / 35 | 36 / 37 | 38 / 37 |
| alarm | 6 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 |
| baby_cry | 56 | 43 / 41 | 43 / 43 | 42 / 45 | 43 / 46 |
| siren | 16 | 15 / 15 | 15 / 15 | 15 / 15 | 15 / 15 |
| dog_bark | 52 | 45 / 45 | 45 / 45 | 45 / 45 | 45 / 45 |
| adult_cry | 63 | 34 / 33 | 36 / 33 | 36 / 34 | 37 / 34 |

### Test mixtures

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 380 | 123 / 114 | 129 / 119 | 123 / 114 | 134 / 119 |
| glass_break | 465 | 243 / 240 | 255 / 242 | 251 / 242 | 257 / 244 |
| scream | 455 | 373 / 366 | 377 / 373 | 374 / 366 | 378 / 373 |
| alarm | 85 | 62 / 62 | 63 / 63 | 63 / 63 | 63 / 64 |
| baby_cry | 160 | 132 / 126 | 132 / 130 | 130 / 126 | 132 / 130 |
| siren | 235 | 180 / 179 | 180 / 182 | 180 / 181 | 182 / 183 |
| dog_bark | 405 | 261 / 260 | 263 / 260 | 262 / 262 | 265 / 262 |
| adult_cry | 0 | — | — | — | — |

### Background episodes per class

| Hazard | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|
| explosion | 2 / 2 | 3 / 3 | 3 / 2 | 3 / 3 |
| glass_break | 2 / 3 | 4 / 4 | 3 / 3 | 4 / 5 |
| scream | 3 / 2 | 3 / 3 | 2 / 3 | 3 / 4 |
| alarm | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| baby_cry | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| siren | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 |
| dog_bark | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| adult_cry | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 |

## Reproduction

Use the prepared data root, the project Python environment and the same single-thread settings as the main experiment.

```bash
python research/benchmark_results/labelled_hazards/strix_rules_567/matched.py
```
