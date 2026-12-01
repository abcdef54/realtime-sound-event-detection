# Strix 3: longer evidence accumulation (fallback)

Produced by `scripts/fallback_length_experiment.py` (2026-12-01, user request). The fallback of Strix 2 / 3 alerts after primary misses when s_t + 0.7 s_(t-1) + 0.49 s_(t-2) crosses its own threshold. Here its length (3, 5, 8, 12 windows), weights (decay 0.7 per window, or equal) and values (probabilities, or log-odds) are varied; everything else of Strix 3 is fixed (heads, primary rules and thresholds, budget), and the fallback threshold is recalibrated for each variant with the same budget. "no fallback" = primary rule only. No variant is chosen here.

- Home: SINS test (13.6 h), thresholds from SINS 24 h; recall of the 8 hazards and of adult crying (loud / mid), false alarms of the 9 hazards (count and per hour). The current row reproduces the frozen Strix 3 numbers.
- Hospital-like: recall on the held-out mixtures (CochlScene user / event-clip hold-out) with heads refitted without them and thresholds recalibrated for them (calibration-user draws, mean), pooled over the events of the 9 hazards (counts in `results.json`); false alarms on CochlScene Val hospital-like (6.5 h, final heads, median of the draws). CochlScene Test is not used.
- Real life: alerts over the 30 YouTube recordings in use (the user removed 8 in the review app before this run) and the delay of the alarm in the VTV clip "Người phụ nữ mất con…" (label 0:08.1), hospital-like draw-2 thresholds; illustration only.

| Fallback | Home 8 hazards loud / mid | Home adult crying loud / mid | Home false alarms (per h) | Held-out 9 hazards loud / mid | Val false alarms (per h) | Real-life alerts (30 recordings) | VTV alarm delay |
|---|---|---|---|---|---|---|---|
| no fallback | 75.1% / 36.1% | 64% / 28% | 3 (0.22) | 55.8% / 33.8% | 6 (0.93) | 93 | 17 s |
| **3 windows, decay0.7, prob** (Strix 3 now) | 78.2% / 40.8% | 64% / 31% | 6 (0.44) | 62.2% / 43.8% | 8 (1.23) | 110 | 17 s |
| 5 windows, decay0.7, prob | 78.0% / 38.9% | 64% / 31% | 5 (0.37) | 61.4% / 41.0% | 6 (0.93) | 108 | 17 s |
| 8 windows, decay0.7, prob | 77.9% / 38.4% | 64% / 31% | 3 (0.22) | 61.6% / 40.5% | 6 (0.93) | 127 | 17 s |
| 12 windows, decay0.7, prob | 77.3% / 38.2% | 64% / 31% | 5 (0.37) | 61.3% / 40.3% | 7 (1.08) | 141 | 17 s |
| 3 windows, equal, prob | 77.2% / 40.0% | 64% / 31% | 6 (0.44) | 64.5% / 45.1% | 7 (1.08) | 106 | 17 s |
| 5 windows, equal, prob | 77.1% / 38.2% | 67% / 31% | 8 (0.59) | 62.2% / 40.8% | 8 (1.23) | 111 | 17 s |
| 8 windows, equal, prob | 76.5% / 37.2% | 64% / 31% | 4 (0.29) | 61.6% / 38.8% | 8 (1.23) | 112 | 17 s |
| 12 windows, equal, prob | 75.8% / 36.3% | 64% / 28% | 9 (0.66) | 61.1% / 38.6% | 11 (1.70) | 119 | 16 s |
| 3 windows, decay0.7, logit | 79.1% / 40.3% | 64% / 28% | 8 (0.59) | 64.6% / 39.7% | 7 (1.08) | 108 | 17 s |
| 5 windows, decay0.7, logit | 79.2% / 41.2% | 64% / 31% | 9 (0.66) | 64.5% / 43.1% | 6 (0.93) | 102 | 17 s |
| 8 windows, decay0.7, logit | 79.9% / 41.7% | 64% / 31% | 8 (0.59) | 63.9% / 42.9% | 6 (0.93) | 99 | 16 s |
| 12 windows, decay0.7, logit | 79.9% / 41.9% | 64% / 31% | 8 (0.59) | 64.0% / 42.9% | 6 (0.93) | 103 | 16 s |
| 3 windows, equal, logit | 79.8% / 40.5% | 64% / 28% | 6 (0.44) | 64.9% / 43.7% | 8 (1.23) | 107 | 17 s |
| 5 windows, equal, logit | 78.6% / 40.1% | 64% / 31% | 6 (0.44) | 61.3% / 40.7% | 6 (0.93) | 105 | 17 s |
| 8 windows, equal, logit | 78.5% / 38.6% | 64% / 31% | 6 (0.44) | 60.8% / 38.9% | 6 (0.93) | 114 | 17 s |
| 12 windows, equal, logit | 78.2% / 38.8% | 64% / 31% | 7 (0.52) | 61.1% / 39.6% | 8 (1.23) | 117 | 17 s |

Why the VTV alarm is not earlier with a longer memory: the fallback threshold is recalibrated for each variant, and the 24 h background has long alarm-like stretches, so a longer memory gets a higher threshold. As the average alarm probability per window the fallback needs (home thresholds): 3 windows, decay0.7 0.998; 5 windows, decay0.7 0.988; 8 windows, decay0.7 0.974; 12 windows, decay0.7 0.975; 3 windows, equal 0.998; 5 windows, equal 0.988; 8 windows, equal 0.965; 12 windows, equal 0.942. In the VTV clip the alarm score is 0.7–0.97 in 8–13 s but drops to 0.08–0.44 in 13–20 s, about 0.6 on average over 8–20 s.

Noise: the false-alarm counts are small (3 to 11), so differences of about 2 are within chance; the held-out recall of siren rests on 2 loud and 7 mid events.
