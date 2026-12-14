# Strix 3.8 candidates with one set of weights for two profiles

**Keep original N_all as the reference if detections on the 98 real recordings take priority.**
It led Hospital with 247/355 and tied for first in Quiet with 287/355. Replacing only glass
won both mixture comparisons. It lost two real detections in Quiet and one in Hospital and
produced one additional background alert per profile. No configuration led every measure.
The shipped model is unchanged.

## The eight combinations

Each row starts with [original N_all](separate.md), including the labelled ordinary negatives.
G replaces its glass head with Strix 3.7 Quiet's glass head, A replaces adult crying with
3.7's two-window head using Speech and Laughter, and N adds the [gain-augmented N1](gain.md)
trained with CochlScene backgrounds, seed 0. For example, GN changes glass and adds N1.
N1 subtracts up to one logit from each learned output before calibration. Explosion stays fixed
within each profile. Every candidate keeps the same weights across both profiles. The two
profiles use their own Strix 3.6 site settings and fitted offsets. The released 3.7 Quiet
detector is a separate comparator with its shipping thresholds.

Both profiles score the **same** 355 events on 98 varied recordings within five seconds using
the project's class-aware rule. Background alerts come from 21.57 hours of SINS for Quiet
and 6.47 hours of screened CochlScene Val for Hospital. The SINS sample includes unreviewed
audio. The last two columns count ordinary validation clips with at least one alert.

| Candidate | Quiet real /355 | Hospital real /355 | Quiet alerts | Hospital alerts | Quiet ordinary /26 | Hospital ordinary /26 |
|---|---:|---:|---:|---:|---:|---:|
| N_all | 287 | 247 | 12 | 4 | 9 | 1 |
| G | 285 | 246 | 13 | 5 | 7 | 2 |
| A | 287 | 239 | 10 | 4 | 10 | 1 |
| N | 279 | 245 | 10 | 4 | 8 | 1 |
| GA | 285 | 238 | 11 | 5 | 8 | 2 |
| GN | 273 | 244 | 11 | 5 | 5 | 1 |
| AN | 280 | 237 | 9 | 4 | 9 | 1 |
| GAN | 274 | 236 | 10 | 5 | 6 | 1 |
| Strix 3.7 Quiet | 283 | — | 7 | — | 8 | — |

- N_all gained 15 real events and lost 11 against shipped Quiet. Its +1.13 percentage point
  difference has a 95% interval of −2.11 to +4.86. All eight candidates had more SINS background
  alerts than shipped Quiet.
- A gained one adult cry and lost one scream in Quiet. In Hospital it lost six adult cries and
  two screams on balance. The 3.7 weights use the common candidate calibration procedure here,
  so replacing a head does not import its shipping thresholds.
- N lost eight Quiet events and gained none. GAN lost 13 net Quiet and 11 net Hospital events.
  Automatic counts of episodes away from real labels fell from 94 to 79 and 61 to 54 respectively.
  These inferred counts depend on annotation completeness.

## Mixtures and glass challenge

Each profile uses the same 460 source clips and 2,275 trials. Levels are loud (+20 and +30 dB),
medium (+6, +10 and +12 dB) and equal to the background (0 dB). Each cell gives **Quiet / Hospital**
hit counts. The last column counts glass alerts triggered by non-glass sounds in separate trials.

| Candidate | Loud /886 | Medium /1,017 | 0 dB /372 | All /2,275 | Isolated glass /175 | Confusers /110 |
|---|---:|---:|---:|---:|---:|---:|
| N_all | 714 / 727 | 446 / 555 | 38 / 87 | 1198 / 1369 | 115 / 108 | 39 / 13 |
| G | 723 / 741 | 451 / 560 | 38 / 87 | 1212 / 1388 | 107 / 100 | 37 / 14 |
| A | 714 / 725 | 443 / 553 | 37 / 87 | 1194 / 1365 | 115 / 108 | 39 / 13 |
| N | 716 / 733 | 447 / 544 | 39 / 85 | 1202 / 1362 | 116 / 105 | 38 / 13 |
| GA | 723 / 739 | 448 / 558 | 37 / 87 | 1208 / 1384 | 107 / 100 | 37 / 14 |
| GN | 725 / 739 | 448 / 547 | 38 / 82 | 1211 / 1368 | 106 / 96 | 37 / 13 |
| AN | 716 / 730 | 444 / 542 | 38 / 85 | 1198 / 1357 | 116 / 105 | 38 / 13 |
| GAN | 725 / 736 | 445 / 545 | 37 / 82 | 1207 / 1363 | 106 / 96 | 37 / 13 |

G gained 14 Quiet and 19 Hospital mixture detections over N_all, all glass. The paired gains
were +0.62 points (95% interval +0.18 to +1.10) and +0.84 (+0.22 to +1.50). On the isolated
glass challenge it lost eight detections in each profile. Those trials use 35 glass and
22 confuser intervals at five levels with matched background controls and fresh glass onsets.

Quiet uses the existing SINS mixtures. Hospital places the same events at the same levels and
times on 2,275 distinct ten-second Val clips from Cafe, CrowdedIndoor, Elevator and Restaurant
(seed 3801). SINS is band-limited and the Hospital audio uses full bandwidth. Backgrounds,
bandwidth and profile settings differ across columns. Compare candidates within each column.
Mixture scoring requires the correct class within five seconds. The paired bootstrap uses
10,000 draws over 54 source groups for real events and 460 clips for mixtures. Intervals
describe individual comparisons on these recordings without multiple-comparison correction.

## Calibration and recording users

Quiet matches the shipped per-class counts and 12 total episodes on 23.97 hours of SINS Tune.
Hospital uses two episodes per learned class and 15 total on the original 23.85-hour Train
draw (index 2). All offsets are set on background alone. The original shared training sample
contains 21,283 windows from that draw. Every one of the 423 Train users contributed to this
sample. Repeating the offset fit on the other four draws checks stability under resampling.
All five draws overlap training and each other.

The second check uses only the 70 recording users in the four screened Val scenes. We split
them into five groups of 14 (seed 3802). For each group, the other four supply 4.83–5.48 hours
to set the seven learned offsets. The held-out group supplies the background and event mixtures
to score. Each Val clip contributes to evaluation in one fold. The five sets of offsets are
also replayed on the same real recordings. The original 3.6 site rules and explosion settings
remain fixed. One episode per learned class on about five hours is a higher rate than two on
24 hours. This diagnostic cannot establish performance at an independent 24-hour operating point.

| Arm | Real range, five Train draws | Real range, five Val fits | Held-out Val mixtures /2,275 | Held-out Val alerts |
|---|---:|---:|---:|---:|
| N_all | 247–248 | 262–274 | 1503 | 19 |
| G | 246–247 | 260–272 | 1497 | 17 |
| A | 239–240 | 264–270 | 1500 | 19 |
| N | 245–250 | 267–278 | 1504 | 23 |
| GA | 238–239 | 262–268 | 1494 | 17 |
| GN | 244–249 | 264–277 | 1501 | 22 |
| AN | 237–242 | 268–269 | 1499 | 22 |
| GAN | 236–241 | 265–268 | 1496 | 21 |

The mixture advantage of replacing glass reversed in the shorter Val check. N gained one
mixture detection and four background alerts over N_all. The main comparison and the five-fold
check reuse Val audio. CochlScene Test remains reserved. All results are exploratory.

## Reproduction

See the [CSV summary](components.csv) and [complete results](components.json), including
counts by class, shifts, paired differences and fold results. Run after the
[Quiet replay](quiet_transfer.md) with the local 355 labels, the SINS source events, CochlScene
Val audio and the existing gain and glass outputs. The extra feature extraction uses the
3.7 Quiet graph. The 221 shared columns match on all 358 ordinary windows and 5,909 real windows.
The isolated glass comparison uses the shared columns because the extra two weights are zero.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="src:$study"
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/component_normal.py"
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/component_mix.py"
.venv/bin/python "$study/components.py"
diff -u "$study/components.json" results/glass_retrain/components.json
diff -u "$study/components.csv" results/glass_retrain/components.csv
```
