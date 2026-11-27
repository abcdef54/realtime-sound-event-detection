# Window length and one-shot / N-shots for a site-calibrated install (MN04 fp32)

The device listens to its first 24 h at the site (SINS home, 8 kHz), then re-chooses each hazard's threshold;
AudioSet classes and k-of-n rules come from TUT ASC dev at 8 kHz. Scored on the SINS test days (13.6 h of
ordinary home sound for false alarms; hazard mixtures in the same days). Main recall = levels where an alert is
required (from +6 dB, baby cry from 0 dB). Model MN04 fp32, cache/v5 (render v4).

Cells: **recall where an alert is required / false alarms per hour (count in 13.6 h)**. N-shots: each hazard's k-of-n rule is chosen on tune (one-shot stays when a longer rule does not help).

## Summary (2026-11-27)
Site-calibrated install (the goal: a fixed device tuned at its site). Near = +20/+30 dB, mid = +6/+10 dB, very far
= 0 dB (by-ear descriptions: "dog barking 4-5 m away", "dog in the back yard while watching TV", "the neighbour's
dog").

| window | rule | near | mid | very far | FA per hour (count in 13.6 h), budget 1/h |
|---|---|---|---|---|---|
| 1 s | N-shots | 48 % | 24 % | 13 % | 1.40 (19) |
| **2 s** | **N-shots** | **54 %** | **24 %** | **13 %** | **0.29 (4)** |
| 3 s | N-shots | 48 % | 19 % | 10 % | 1.03 (14) |
| 5 s | N-shots | 53 % | 18 % | 10 % | 1.18 (16) |

- **2 s with N-shots is the best point**: highest recall at every loudness and a quarter of the false alarms
  (4 vs 14-19). N-shots matters at short windows (2 s: near 40 % one-shot -> 54 %); at 5 s it changes nothing.
- 2 s, near, per hazard: siren 94 %, baby cry 85 %, dog bark 80 %, explosion 75 % (few clips), fireworks 72 %,
  alarm 53 %, scream 48 %, glass break 33 %, fire 25 %, shout/yell 7 %.
- One home, 13.6 h of test audio: 4 vs 16 false alarms is a real difference (exact binomial p = 0.01) but must be
  confirmed on other sites (CochlScene hospital-like scenes).

## 1. Site thresholds (24 h), per budget

| window | rule | budget 3/h | budget 1/h | budget 0.5/h | higher of generic and site, 1/h |
|---|---|---|---|---|---|
| 1 s | one-shot | **36.6%** / 2.50 (34) | **28.6%** / 1.47 (20) | **21.5%** / 0.81 (11) | **20.5%** / 0.88 (12) |
| 1 s | n-shots | **44.5%** / 2.80 (38) | **35.1%** / 1.40 (19) | **32.6%** / 1.03 (14) | **27.3%** / 0.52 (7) |
| 2 s | one-shot | **41.7%** / 3.02 (41) | **26.9%** / 0.29 (4) | **22.6%** / 0.22 (3) | **23.4%** / 0.15 (2) |
| 2 s | n-shots | **41.5%** / 3.17 (43) | **37.9%** / 0.29 (4) | **34.6%** / 0.22 (3) | **32.0%** / 0.15 (2) |
| 3 s | one-shot | **44.7%** / 3.98 (54) | **31.8%** / 1.18 (16) | **27.6%** / 0.52 (7) | **26.5%** / 0.52 (7) |
| 3 s | n-shots | **44.4%** / 4.05 (55) | **32.5%** / 1.03 (14) | **29.4%** / 0.59 (8) | **26.3%** / 0.44 (6) |
| 5 s | one-shot | **45.4%** / 3.53 (48) | **34.9%** / 1.10 (15) | **31.7%** / 0.96 (13) | **26.4%** / 0.44 (6) |
| 5 s | n-shots | **44.8%** / 3.17 (43) | **34.6%** / 1.18 (16) | **31.4%** / 1.03 (14) | **25.7%** / 0.44 (6) |

## 2. Recall per level, site thresholds at 1/h, N-shots

| window | +0 dB | +6 dB | +10 dB | +20 dB | +30 dB |
|---|---|---|---|---|---|
| 1 s | 13% | 22% | 27% | 44% | 53% |
| 2 s | 13% | 20% | 28% | 50% | 58% |
| 3 s | 10% | 16% | 22% | 42% | 55% |
| 5 s | 10% | 16% | 23% | 48% | 60% |

## 3. Per hazard, site thresholds at 1/h, N-shots: recall / false alarms

| hazard | 1 s | 2 s | 3 s | 5 s |
|---|---|---|---|---|
| explosion | 12% / 0 | 50% / 0 | 54% / 0 | 71% / 0 |
| glass_break | 7% / 1 | 19% / 0 | 23% / 0 | 23% / 2 |
| scream | 26% / 0 | 29% / 0 | 32% / 1 | 19% / 0 |
| alarm | 37% / 0 | 46% / 0 | 49% / 0 | 49% / 2 |
| baby_cry | 49% / 1 | 52% / 0 | 44% / 0 | 44% / 6 |
| siren | 78% / 5 | 88% / 1 | 94% / 5 | 92% / 0 |
| shout_yell | 4% / 8 | 3% / 2 | 1% / 6 | 2% / 3 |
| fire | 24% / 2 | 18% / 1 | 18% / 2 | 19% / 2 |
| fireworks | 39% / 0 | 40% / 0 | 32% / 0 | 34% / 0 |
| dog_bark | 67% / 2 | 62% / 0 | 22% / 1 | 52% / 1 |
