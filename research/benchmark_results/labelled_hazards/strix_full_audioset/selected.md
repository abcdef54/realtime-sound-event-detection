# Adding selected AudioSet logits to Strix 3.5

The base starts with the refitted 23-logit Strix 3.5 heads, pooled MN04 block features, and released decision rules from the [23–527 experiment](results.md). Each candidate retrains only a single output on the same 218,419 labelled training windows, with the same binary cross-entropy weighting and regularization. The 23-logit refit control also trains a single output to measure the effect of refitting alone.

| Arm | AudioSet logits added | Output refitted |
|---|---|---|
| Glass +4 | 442 Chink, clink · 441 Glass · 470 Breaking · 443 Shatter | Glass breaking |
| Glass +6 | The four glass logits and 364 Dishes, pots, and pans · 365 Cutlery, silverware | Glass breaking |
| Alarm +2 | 398 Buzzer · 388 Alarm | Alarm |

Each operating point starts with the previous 23-logit policy for that profile and background set. The seven thresholds outside the target hazard are fixed within each comparison. The target thresholds are first calibrated on the original calibration audio and then swept with the same grid for every arm. Within the observed episode budget, selection ranks candidates by timely target recall and delay on development mixtures from CochlScene Train. Those mixtures come from the training corpus. The real and test mixture event labels are used for evaluation.

The **total** comparison uses the global episode budget. The **total and class** comparison also caps target-class episodes at the original 23-logit operating point. The tables show observed counts so differences in achieved budgets remain visible. Alerts on CochlScene Test have not been individually reviewed. All detections in the tables use a five-second deadline. Each profile replays the same 98 recordings and 353 labelled events.

## Result summary

Glass +6 gives the strongest held-out hospital-like result on real recordings. At ten total and three glass episodes on CochlScene Test, real glass recall is 8/44 for the 23-logit base, 14/44 for +4 and 15/44 for +6. The same arms score 252/465, 285/465 and 289/465 on the CochlScene Test mixtures. Refitting with 23 gives the same counts as the base at both matched budgets. In the home profile the SINS match gives 22/44, 15/44 and 18/44 on real glass, respectively. Both extended arms score 183/465 on the mixtures, versus 163/465 for the base.

The independent calibration transfer also favours the glass extension in the hospital-like profile. At fifteen CochlScene Train episodes and two glass episodes, +6 scores 14 real glass hits versus 9 for the base. Applying the selected thresholds on CochlScene Test yields ten total and three glass episodes for +6, versus twelve total and five glass episodes for the base. At home the original calibration gives +6 two more real glass hits and two more SINS background episodes.

Alarm +2 gives five of six real alarm detections for both profiles, equal to the base. Alarm mixture counts at the matched Test points move from 44 to 40 on SINS and from 64 to 66 on CochlScene. The two target refit controls match the base detection counts at all three test operating points. Every reported arm attains the requested total and target-class episode counts on the matching background, and the two matching constraints select the same threshold pairs in this run.

## SINS Test matching

| Output and model | Budget | Real target hits | Mixture target hits | Real all eight | Mixture all eight | Total background episodes | Class episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| glass_break · base | total | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · base | total_and_class | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · refit23 | total | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · refit23 | total_and_class | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · glass4 | total | 15/44 | 183/465 | 273/353 | 1198/2275 | 5 | 0 |
| glass_break · glass4 | total_and_class | 15/44 | 183/465 | 273/353 | 1198/2275 | 5 | 0 |
| glass_break · glass6 | total | 18/44 | 183/465 | 276/353 | 1198/2275 | 5 | 0 |
| glass_break · glass6 | total_and_class | 18/44 | 183/465 | 276/353 | 1198/2275 | 5 | 0 |
| alarm · base | total | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · base | total_and_class | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · refit23 | total | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · refit23 | total_and_class | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · alarm2 | total | 5/6 | 40/85 | 277/353 | 1169/2275 | 5 | 0 |
| alarm · alarm2 | total_and_class | 5/6 | 40/85 | 277/353 | 1169/2275 | 5 | 0 |

## CochlScene Val matching

| Output and model | Budget | Real target hits | Mixture target hits | Real all eight | Mixture all eight | Total background episodes | Class episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| glass_break · base | total | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · base | total_and_class | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · refit23 | total | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · refit23 | total_and_class | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · glass4 | total | 13/44 | 270/465 | 236/353 | 1389/2185 | 8 | 2 |
| glass_break · glass4 | total_and_class | 13/44 | 270/465 | 236/353 | 1389/2185 | 8 | 2 |
| glass_break · glass6 | total | 15/44 | 290/465 | 238/353 | 1409/2185 | 8 | 2 |
| glass_break · glass6 | total_and_class | 15/44 | 290/465 | 238/353 | 1409/2185 | 8 | 2 |
| alarm · base | total | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · base | total_and_class | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · refit23 | total | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · refit23 | total_and_class | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · alarm2 | total | 5/6 | 63/85 | 230/353 | 1349/2185 | 8 | 0 |
| alarm · alarm2 | total_and_class | 5/6 | 63/85 | 230/353 | 1349/2185 | 8 | 0 |

## CochlScene Test matching

| Output and model | Budget | Real target hits | Mixture target hits | Real all eight | Mixture all eight | Total background episodes | Class episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| glass_break · base | total | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · base | total_and_class | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · refit23 | total | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · refit23 | total_and_class | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · glass4 | total | 14/44 | 285/465 | 246/353 | 1411/2185 | 10 | 3 |
| glass_break · glass4 | total_and_class | 14/44 | 285/465 | 246/353 | 1411/2185 | 10 | 3 |
| glass_break · glass6 | total | 15/44 | 289/465 | 247/353 | 1415/2185 | 10 | 3 |
| glass_break · glass6 | total_and_class | 15/44 | 289/465 | 247/353 | 1415/2185 | 10 | 3 |
| alarm · base | total | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · base | total_and_class | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · refit23 | total | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · refit23 | total_and_class | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · alarm2 | total | 5/6 | 66/85 | 239/353 | 1366/2185 | 10 | 1 |
| alarm · alarm2 | total_and_class | 5/6 | 66/85 | 239/353 | 1366/2185 | 10 | 1 |

## Thresholds chosen on calibration audio

These points match on the original calibration stream and then transfer to separate background sets.

| Profile | Output and model | Calibration episodes | SINS Test or CochlScene Val episodes | CochlScene Test episodes | Real target hits | Mixture target hits |
|---|---|---:|---:|---:|---:|---:|
| home | glass_break · base | 14 | 5 | — | 21 | 161 |
| home | glass_break · refit23 | 14 | 5 | — | 21 | 161 |
| home | glass_break · glass4 | 14 | 8 | — | 23 | 195 |
| home | glass_break · glass6 | 14 | 7 | — | 23 | 190 |
| home | alarm · base | 14 | 6 | — | 5 | 39 |
| home | alarm · refit23 | 14 | 6 | — | 5 | 39 |
| home | alarm · alarm2 | 14 | 5 | — | 5 | 40 |
| hospital | glass_break · base | 15 | 10 | 12 | 9 | 246 |
| hospital | glass_break · refit23 | 15 | 10 | 12 | 9 | 246 |
| hospital | glass_break · glass4 | 15 | 9 | 10 | 14 | 280 |
| hospital | glass_break · glass6 | 15 | 8 | 10 | 14 | 276 |
| hospital | alarm · base | 15 | 8 | 10 | 5 | 62 |
| hospital | alarm · refit23 | 15 | 8 | 10 | 5 | 62 |
| hospital | alarm · alarm2 | 15 | 8 | 10 | 5 | 62 |

The [three-rule follow-up](selected_early.md) replays these glass fits with the locked early-alert branch.

## Reproduction

Create the full feature cache, real cache and 23-logit reference results with the commands in the [experiment setup](README.md).

```bash
python research/benchmark_results/labelled_hazards/strix_full_audioset/selected.py
```

The [full results](selected_results.json) contain counts and latency by hazard, onset signal level, matched thresholds and background split.
