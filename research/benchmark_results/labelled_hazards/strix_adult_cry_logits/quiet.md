# Quiet Strix profile follow-up

This follow-up compares the existing shipping Strix 3.6 head, the 29-logit refit, and the +2 and +4 refits under the quiet profile. The fits and the other hazard outputs stay fixed. Thresholds are swept only for adult crying while the shipping dog-bark arbitration stays active. The hospital-like profile keeps its shipping detector.

## Evaluation

The first two comparisons select thresholds on the first 24 hours of SINS, at **13 total / 2 adult-cry episodes** and **12 total / 1 adult-cry episode**. The third matches **6 / 1** on the published SINS Test background. It is a retrospective diagnostic, since it uses the background test stream to match the operating points. The shipping policy is replayed as an additional reference.

Within each matched budget, threshold candidates are ranked by timely detections and delay on **75 development mixtures**. These use the same five held-out FSD50K Dev crying clips at five levels with three backgrounds per level. The backgrounds come from SINS tune days after the calibration day. This development set is separate from the FSD50K Eval mixtures and the 98 real recordings, which are opened for scoring after thresholds are locked.

A transfer check replays **480 additional SINS Test minutes** drawn evenly from the four test days. Minutes already used in the published SINS Test background or either SINS test mixture set are excluded. This sample is unreviewed, so it reports observed alerts per hour. The published and additional SINS minutes come from the same home recording series.

Real recall uses a five-second deadline on the fixed benchmark of 98 recordings. The inferred false-alarm rate uses the project's event-overlap rule described in the [main report](README.md). Paired bootstrap intervals use 10,000 draws, grouping excerpts from the same source video. The recall benchmark covers recordings already reported in the main study, and the additional SINS sample tests background transfer.

## Results

**The +4 head improves timely recall at the exact SINS Test match. The improvement comes with more inferred false alarms on the real recordings and one additional alert on the new background sample.** The tighter calibration comparison favours Refit 29 or +2 if the aim is to improve recall with a smaller increase in inferred real-recording false alarms. No refit both improves real recall and holds the inferred real-recording false-alarm rate at the shipping level.

The background columns give **total / adult-cry episodes**, followed by the total rate. The published SINS Test stream covers **13.58 h**. The additional sample covers **7.99 h**. Real inferred rates use **1.663 h** of event-focused recordings. One alert on either background stream is a small count difference.

### Calibration-only selection

The **12 / 1** match uses only calibration background and quiet development labels to select thresholds.

| Head | Real adult cry @5s | All real @5s | Real inferred FA/h | SINS Test background | Additional SINS background | SINS crying mixtures @5s |
|---|---:|---:|---:|---:|---:|---:|
| Shipping Strix 3.6 | 39/63 | 274/353 | 50.50 | 7/2 (0.52/h) | 1/1 (0.13/h) | 27/90 |
| Retuned Strix 3.6 | 39/63 | 274/353 | 50.50 | 7/2 (0.52/h) | 1/1 (0.13/h) | 27/90 |
| Refit 29 | 48/63 | 283/353 | 56.51 | 6/1 (0.44/h) | 1/1 (0.13/h) | 25/90 |
| +2 | 47/63 | 282/353 | 54.11 | 6/1 (0.44/h) | 1/1 (0.13/h) | 25/90 |
| +4 | 47/63 | 282/353 | 57.11 | 6/1 (0.44/h) | 2/2 (0.25/h) | 28/90 |

On the two disjoint SINS test samples combined (**21.57 h**), the shipping detector and calibration-selected +4 each produce **8 total / 3 adult-cry alerts**, or **0.37 total alerts/h**. Refit 29 and +2 each produce **7 / 2**, or **0.32 total alerts/h**. Because the additional sample is unreviewed, these combined rates describe observed alerts.

The released head at the **13 / 2** calibration match reproduces the shipping results. Refit 29 and +2 each detect **48/63** real adult cries at that match, and +4 detects **47/63**. The inferred real rates are **59.52, 59.52 and 57.11/h**, respectively. On the published SINS Test stream, Refit 29 and +2 produce **7 / 2** episodes, and +4 produces **6 / 1**. The additional sample has **1 / 1, 2 / 2 and 2 / 2** episodes, respectively. This second calibration budget gives the same quiet +4 results as the 12 / 1 match.

### Exact match on SINS Test

Each head attains **6 total / 1 adult-cry episode** on the published SINS Test stream, about **0.44 / 0.07 per hour**.

| Head | Real adult cry @5s | All real @5s | Real inferred FA/h | SINS Test background | Additional SINS background | SINS crying mixtures @5s |
|---|---:|---:|---:|---:|---:|---:|
| Retuned Strix 3.6 | 39/63 | 273/353 | 50.50 | 6/1 (0.44/h) | 1/1 (0.13/h) | 27/90 |
| Refit 29 | 48/63 | 283/353 | 57.11 | 6/1 (0.44/h) | 1/1 (0.13/h) | 25/90 |
| +2 | 47/63 | 282/353 | 54.71 | 6/1 (0.44/h) | 1/1 (0.13/h) | 26/90 |
| +4 | 49/63 | 285/353 | 58.31 | 6/1 (0.44/h) | 2/2 (0.25/h) | 28/90 |

Relative to retuned Strix 3.6, +4 adds **10 timely adult-cry events** at this diagnostic point, or **+15.87 percentage points**. Its paired 95% bootstrap interval is **+5.88 to +25.58 points** over 54 source groups. The inferred real false-alarm rate also rises by **7.82/h** with an interval of **+0.71 to +16.59/h**. The +4 threshold selected on Test transfers to **14 / 3** on the calibration stream. Under the 12 / 1 calibration-only comparison, +4 gains **8 events** over shipping Strix 3.6, or **+12.70 points** (interval **+1.18 to +23.81**), with an inferred real false-alarm increase of **6.61/h** (interval **0.00 to +14.61/h**).

The compact +4 feature graph matches the wide INT8 outputs on **196 windows** sampled across all 98 real recordings. Both additional data extractions also passed LiteRT versus TFLite Micro spot checks.

## Reproduction

Generate the wide INT8 caches and fit the three adult-cry candidates using [the main study](README.md). In the project export environment, run:

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_adult_cry_logits
python "$study/quiet.py" prepare --workers 8
python "$study/quiet.py" run
```

The prepare phase exports a compact graph and tests a sample of each extraction against TFLite Micro. The run phase checks the compact graph against the archived wide outputs on sampled windows from every real recording. The exact host delegate is optional for extraction. [Full results](quiet_results.json) include the thresholds, bootstrap intervals, and each hazard's recall, latency, and background alert rates.
