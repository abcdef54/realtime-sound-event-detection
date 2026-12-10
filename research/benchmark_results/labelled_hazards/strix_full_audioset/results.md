# Strix 3.5 results

Each pair reports **23 logits → 527 logits**. Detection counts use a five-second deadline. Both variants use the same 98 real recordings and 353 events.

| Profile and operating point | Real detections | Mixture detections | SINS Test or CochlScene Val episodes | CochlScene Test episodes | Calibration episodes |
|---|---:|---:|---:|---:|---:|
| Home, Recipe thresholds | 267 → 242 / 353 | 1142 → 1143 / 2275 | 5 → 5 | — | 14 → 15 |
| Home, Calibration cap of 14 episodes | 267 → 242 / 353 | 1142 → 1141 / 2275 | 5 → 5 | — | 14 → 13 |
| Home, matched on SINS Test | 277 → 248 / 353 | 1172 → 1172 / 2275 | 5 → 5 | — | 26 → 25 |
| Hospital, Recipe thresholds | 227 → 216 / 353 | 1330 → 1306 / 2185 | 8 → 6 | 10 → 8 | 15 → 15 |
| Hospital, Matched on calibration audio | 227 → 216 / 353 | 1330 → 1306 / 2185 | 8 → 6 | 10 → 8 | 15 → 15 |
| Hospital, matched on CochlScene Val | 230 → 232 / 353 | 1348 → 1369 / 2185 | 8 → 8 | 11 → 14 | 20 → 40 |
| Hospital, Matched on CochlScene Test | 239 → 224 / 353 | 1363 → 1347 / 2185 | 12 → 7 | 10 → 10 | 30 → 27 |

At the five-episode SINS operating point, the wide model ties on mixture detections and loses 29 timely real detections. At the ten-episode CochlScene Test operating point, it loses 16 mixture detections and 15 real detections. Matching eight episodes on reviewed CochlScene Val gives the wide model two additional real detections and 21 additional test mixture detections. Transferring that configuration to the separate CochlScene Test background raises the observed count from 11 to 14 relative to the matched baseline.

On the shared observed budgets, glass break gains four real detections at home and three for the hospital-like profile. The corresponding glass-specific background counts go from zero to three on SINS Test and three to zero on CochlScene Test. Since the matching constraint is total episodes, the distribution across hazards can change. At home the calibration sweep found 13 episodes for the wide arm under the cap of 14.

## Home, matched on SINS Test

The matched background recorded 5 and 5 episodes over 13.58 h.

| Hazard | Real events | Real detections | Mixture events | Mixture detections | Background episodes for class |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 59 → 59 | 380 | 132 → 139 | 0 → 0 |
| glass_break | 44 | 19 → 23 | 465 | 157 → 195 | 0 → 3 |
| scream | 50 | 37 → 24 | 455 | 333 → 309 | 0 → 0 |
| alarm | 6 | 5 → 5 | 85 | 43 → 36 | 0 → 0 |
| baby_cry | 56 | 51 → 47 | 160 | 95 → 81 | 2 → 0 |
| siren | 16 | 15 → 15 | 235 | 154 → 166 | 1 → 1 |
| dog_bark | 52 | 48 → 44 | 405 | 230 → 218 | 1 → 1 |
| adult_cry | 63 | 43 → 31 | 90 | 28 → 28 | 2 → 0 |

## Hospital, matched on CochlScene Val

The matched background recorded 8 and 8 episodes over 6.475 h.

| Hazard | Real events | Real detections | Mixture events | Mixture detections | Background episodes for class |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 46 → 53 | 380 | 119 → 134 | 2 → 3 |
| glass_break | 44 | 7 → 10 | 465 | 229 → 257 | 2 → 0 |
| scream | 50 | 36 → 33 | 455 | 370 → 383 | 2 → 1 |
| alarm | 6 | 5 → 5 | 85 | 62 → 45 | 0 → 1 |
| baby_cry | 56 | 42 → 46 | 160 | 129 → 137 | 1 → 2 |
| siren | 16 | 15 → 13 | 235 | 180 → 144 | 0 → 0 |
| dog_bark | 52 | 45 → 45 | 405 | 259 → 269 | 1 → 1 |
| adult_cry | 63 | 34 → 27 | 0 | — | 0 → 0 |

## Hospital, matched on CochlScene Test

The matched background recorded 10 and 10 episodes over 6.61 h.

| Hazard | Real events | Real detections | Mixture events | Mixture detections | Background episodes for class |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 52 → 48 | 380 | 126 → 128 | 1 → 1 |
| glass_break | 44 | 7 → 10 | 465 | 237 → 255 | 3 → 0 |
| scream | 50 | 37 → 31 | 455 | 370 → 379 | 2 → 1 |
| alarm | 6 | 5 → 5 | 85 | 63 → 43 | 1 → 0 |
| baby_cry | 56 | 42 → 46 | 160 | 128 → 132 | 2 → 7 |
| siren | 16 | 15 → 12 | 235 | 179 → 142 | 0 → 0 |
| dog_bark | 52 | 45 → 45 | 405 | 260 → 268 | 1 → 1 |
| adult_cry | 63 | 36 → 27 | 0 | — | 0 → 0 |

The dataset cache audit compared 659,797 shared windows against the old extraction and found 0 windows with differences. The old real-life archive differed on 4 windows across 2 recordings. Both model variants used the same freshly extracted common features. Class-specific episode counts can overlap.

The [full results](results.json) include thresholds, class latency, detections by mixture level and each calibration and background count.
