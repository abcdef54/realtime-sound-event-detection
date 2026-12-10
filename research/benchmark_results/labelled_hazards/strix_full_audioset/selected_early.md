# Selected glass logits with the three-rule Strix policy

The experiment reuses the one-output fits from the [selected-logit comparison](selected.md). The released k-of-n and evidence-accumulation rules are joined by the [locked auxiliary early-alert policy](../strix_score_history/final_validation.md). The glass early statistic uses the locked eight-window coefficients at home and the current logit for the hospital-like profile. The expanded heads change the input logit sequence. Their glass thresholds are recalibrated on the original site background. The other seven hazards keep the released head scores and the locked decision policy in each comparison.

The replay verifies the locked baseline on both profiles. For the matched rows, glass k-of-n, accumulation and early-alert cutoffs are selected in the same search for each arm, within the locked baseline’s combined episode count and glass episode count on that stream. The development mixture labels rank timely glass recall and delay. These mixtures come from CochlScene Train and overlap the training corpus. The held-out real and test mixture event labels contribute only to the reported results. All detection counts use a five-second deadline.

At the CochlScene Test match of ten total and three glass episodes, the 23-logit control detects 8/44 real glass events. The +4 and +6 variants detect 14/44 and 15/44. The mixture counts are 254/465, 299/465 and 297/465. On SINS, all three variants attain five total episodes and zero glass episodes. The 23-logit control leads on real glass events with 22/44, compared with 15/44 and 18/44.

The hospital-like +6 configuration also transferred from the calibration stream. At fifteen total and two glass calibration episodes, it detects fourteen real events versus eight for the 23-logit control. The observed CochlScene Test background episodes fall from eleven to ten overall and from four to three for glass.

| Profile and matching stream | Model | Real glass | Mixture glass | Real all eight | Mixture all eight | Matched stream total episodes | Glass episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| home · calibration | 23 logits | 21/44 | 162/465 | 272/353 | 1160/2275 | 14 | 2 |
| home · calibration | 23 logits, glass refit | 21/44 | 162/465 | 272/353 | 1160/2275 | 14 | 2 |
| home · calibration | +4 glass logits | 23/44 | 197/465 | 274/353 | 1195/2275 | 14 | 2 |
| home · calibration | +6 with kitchen logits | 23/44 | 190/465 | 274/353 | 1188/2275 | 14 | 2 |
| home · reviewed | 23 logits | 22/44 | 163/465 | 273/353 | 1161/2275 | 5 | 0 |
| home · reviewed | 23 logits, glass refit | 22/44 | 163/465 | 273/353 | 1161/2275 | 5 | 0 |
| home · reviewed | +4 glass logits | 15/44 | 183/465 | 266/353 | 1181/2275 | 5 | 0 |
| home · reviewed | +6 with kitchen logits | 18/44 | 183/465 | 269/353 | 1181/2275 | 5 | 0 |
| hospital · calibration | 23 logits | 8/44 | 257/465 | 228/353 | 1364/2185 | 15 | 2 |
| hospital · calibration | 23 logits, glass refit | 8/44 | 257/465 | 228/353 | 1364/2185 | 15 | 2 |
| hospital · calibration | +4 glass logits | 13/44 | 286/465 | 233/353 | 1393/2185 | 15 | 2 |
| hospital · calibration | +6 with kitchen logits | 14/44 | 288/465 | 234/353 | 1395/2185 | 15 | 2 |
| hospital · reviewed | 23 logits | 9/44 | 256/465 | 229/353 | 1363/2185 | 8 | 2 |
| hospital · reviewed | 23 logits, glass refit | 9/44 | 256/465 | 229/353 | 1363/2185 | 8 | 2 |
| hospital · reviewed | +4 glass logits | 13/44 | 283/465 | 233/353 | 1390/2185 | 8 | 2 |
| hospital · reviewed | +6 with kitchen logits | 15/44 | 296/465 | 235/353 | 1403/2185 | 8 | 2 |
| hospital · test | 23 logits | 8/44 | 254/465 | 228/353 | 1361/2185 | 10 | 3 |
| hospital · test | 23 logits, glass refit | 8/44 | 254/465 | 228/353 | 1361/2185 | 10 | 3 |
| hospital · test | +4 glass logits | 14/44 | 299/465 | 234/353 | 1406/2185 | 10 | 3 |
| hospital · test | +6 with kitchen logits | 15/44 | 297/465 | 235/353 | 1404/2185 | 10 | 3 |

## Transfer from matched calibration thresholds

| Profile | Model | Calibration total / glass | SINS Test or CochlScene Val total / glass | CochlScene Test total / glass | Real glass | Mixture glass |
|---|---|---:|---:|---:|---:|---:|
| home | 23 logits | 14 / 2 | 5 / 0 | — | 21/44 | 162/465 |
| home | 23 logits, glass refit | 14 / 2 | 5 / 0 | — | 21/44 | 162/465 |
| home | +4 glass logits | 14 / 2 | 8 / 3 | — | 23/44 | 197/465 |
| home | +6 with kitchen logits | 14 / 2 | 7 / 2 | — | 23/44 | 190/465 |
| hospital | 23 logits | 15 / 2 | 10 / 4 | 11 / 4 | 8/44 | 257/465 |
| hospital | 23 logits, glass refit | 15 / 2 | 10 / 4 | 11 / 4 | 8/44 | 257/465 |
| hospital | +4 glass logits | 15 / 2 | 9 / 3 | 10 / 3 | 13/44 | 286/465 |
| hospital | +6 with kitchen logits | 15 / 2 | 8 / 2 | 10 / 3 | 14/44 | 288/465 |

The test background episodes on CochlScene Test were not individually reviewed. The [full results](selected_early_results.json) preserve each fitted head hash, thresholds, exact episode counts, and all eight class results including delay.

## Reproduction

Generate the feature caches and the selected heads using the [selected-logit setup](selected.md), then run from the repository data root.

```bash
python research/benchmark_results/labelled_hazards/strix_full_audioset/selected_early.py
```
