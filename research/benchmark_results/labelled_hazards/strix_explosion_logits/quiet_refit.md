# Quiet Strix explosion refit follow-up

This compares the shipping explosion readout in Strix 3.7 Quiet with the four-input refit from the [first experiment](README.md). Both use the same INT8 logits for Explosion, Boom, Fireworks and Firecracker. The other hazard decisions use the shipping configuration. The refit weights are reused from the first experiment.

## Test design

The primary comparison selects thresholds on the first SINS calibration day at **12 total / 1 explosion episode**. The stricter comparison uses **11 / 0** on the same calibration audio. Candidates are ranked by recall and delay on 260 mixtures of 52 held-out FSD50K Dev explosion and fireworks clips at five levels. The backgrounds come from the two SINS tune days outside the calibration stream. The **6 / 0** match on SINS Test is a retrospective diagnostic.

Once thresholds are locked, evaluation uses the same 98 real recordings with 353 events, the published SINS Test background and mixtures, and 480 additional SINS minutes that were excluded from the published Test background and test mixtures. The latter sample is unreviewed and is also used in the adult-cry quiet-profile study. The relevant scores are real class-aware recall within five seconds, total alerts per hour on the background streams, and inferred false alerts per hour on the real collection. Paired bootstrap intervals group excerpts from the same source video.

## Results

**The four-input refit does not win at the deployment-style operating points.** At equal calibration counts of **12 / 1**, it detects **51/66** real explosion events versus **59/66** for the stock readout. Both score **7 alerts over 21.57 hours** across the two disjoint background samples. The loss is **12.12 percentage points**, with a paired 95% bootstrap interval of **−33.33 to −5.13** over 54 source groups. The stricter **11 / 0** calibration also favours the stock readout, **56/66 versus 46/66**.

### Recall and false alarms

The first background column covers 13.58 hours. The additional unreviewed background sample covers 7.99 hours. The real-recording rate is inferred from event labels over 1.6634 hours.

| Policy and head | Real explosion recall | All real recall | SINS Test background | Additional background | Real inferred false alarms |
|---|---:|---:|---:|---:|---:|
| Shipping 3.7 Quiet | 58/66 (87.88%) | 282/353 (79.89%) | 6 (0.44/h) | 1 (0.13/h) | 90 (54.11/h) |
| 12 / 1 calibration · Stock | 59/66 (89.39%) | 283/353 (80.17%) | 6 (0.44/h) | 1 (0.13/h) | 91 (54.71/h) |
| 12 / 1 calibration · Refit | 51/66 (77.27%) | 275/353 (77.90%) | 6 (0.44/h) | 1 (0.13/h) | 87 (52.30/h) |
| 11 / 0 calibration · Stock | 56/66 (84.85%) | 280/353 (79.32%) | 6 (0.44/h) | 1 (0.13/h) | 91 (54.71/h) |
| 11 / 0 calibration · Refit | 46/66 (69.70%) | 270/353 (76.49%) | 6 (0.44/h) | 1 (0.13/h) | 86 (51.70/h) |
| 6 / 0 SINS Test · Stock | 61/66 (92.42%) | 285/353 (80.74%) | 6 (0.44/h) | 2 (0.25/h) | 94 (56.51/h) |
| 6 / 0 SINS Test · Refit | 63/66 (95.45%) | 287/353 (81.30%) | 6 (0.44/h) | 1 (0.13/h) | 87 (52.30/h) |

At the retrospective SINS Test match, the refit detects **63/66** versus **61/66** and yields **1** alert on the extra background sample versus **2** for stock. The recall difference of **+3.03 points** has a paired interval of **−16.67 to +12.24 points**. The chosen refit threshold transfers to **28 total / 17 explosion episodes** on calibration audio, versus **19 / 8** for stock at the same Test operating point.

At the primary calibration match the refit alerts on **14/33 thunder** and **0/38 door-slam** challenge clips, versus **30/33** and **5/38** for the stock readout. On the SINS event mixtures the same refit detects **5/30 explosion** and **102/350 fireworks** mixtures, versus **15/30** and **124/350** for stock.

### Real recall by class at the primary calibration point

| Hazard | Shipping Strix 3.7 Quiet | Stock at matched calibration | Refit at matched calibration |
|---|---:|---:|---:|
| Explosion | 58/66 (87.88%) | 59/66 (89.39%) | 51/66 (77.27%) |
| Glass break | 23/44 (52.27%) | 23/44 (52.27%) | 23/44 (52.27%) |
| Scream | 36/50 (72.00%) | 36/50 (72.00%) | 36/50 (72.00%) |
| Alarm | 5/6 (83.33%) | 5/6 (83.33%) | 5/6 (83.33%) |
| Baby cry | 50/56 (89.29%) | 50/56 (89.29%) | 50/56 (89.29%) |
| Siren | 15/16 (93.75%) | 15/16 (93.75%) | 15/16 (93.75%) |
| Dog bark | 48/52 (92.31%) | 48/52 (92.31%) | 48/52 (92.31%) |
| Adult cry | 47/63 (74.60%) | 47/63 (74.60%) | 47/63 (74.60%) |
| All hazards | 282/353 (79.89%) | 283/353 (80.17%) | 275/353 (77.90%) |

The results support keeping the shipping explosion readout in Strix 3.7 Quiet.

## Reproduction

With the [parent experiment features](README.md) and the project export environment, run:

```bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_explosion_logits
python "$study/study_explosion.py" fit
python "$study/quiet_refit.py" prepare --workers 8
python "$study/quiet_refit.py" evaluate
```

The prepare command reuses the [quiet-profile background cache](../strix_adult_cry_logits/quiet.md) when available. The result file includes locked thresholds, exact counts, recall and rates by hazard, and the paired intervals. [Full results](quiet_refit_results.json)
