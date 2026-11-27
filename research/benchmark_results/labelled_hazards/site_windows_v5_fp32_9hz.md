# Window length and one-shot / N-shots for a site-calibrated install (MN04 fp32)

The device listens to its first 24 h at the site (SINS home, 8 kHz), then re-chooses each hazard's threshold;
AudioSet classes and k-of-n rules come from TUT ASC dev at 8 kHz. Scored on the SINS test days (13.6 h of
ordinary home sound for false alarms; hazard mixtures in the same days). Main recall = levels where an alert is
required (from +6 dB, baby cry from 0 dB). Model MN04 fp32, cache/v5 (render v4).

Cells: **recall where an alert is required / false alarms per hour (count in 13.6 h)**. N-shots: each hazard's k-of-n rule is chosen on tune (one-shot stays when a longer rule does not help).

## Summary (2026-11-27)
9 hazards: shout/yell disabled (reviewed clips were mostly ordinary speech), fire detector on but its recall not
scored (reviewed fire clips were mostly ambiguous; its false alarms still count). Gunshot disabled earlier.
- **Best trade-off: 2 s windows, N-shots, budget 0.5/h**: near 59 %, mid 25 %, very far 14 %, with **1 false alarm
  in 13.6 h** (0.07/h). At 1/h: near 61 %, 6 false alarms (0.44/h).
- 3 s N-shots at 1/h reaches near 63 % with 9 false alarms; 5 s is similar in recall with more false alarms.
- 2 s, near, per hazard (1/h): siren 96 %, explosion 92 % (few clips), baby cry 85 %, dog bark 73 %, fireworks 72 %,
  alarm 53 %, scream 45 %, glass break 33 %.
- One home, 13.6 h of test audio; to be confirmed on other sites.

## 0. By loudness band (site thresholds, 24 h)

| window | rule | budget | near (+20/+30 dB) | mid (+6/+10 dB) | very far (0 dB) | FA per hour (count) |
|---|---|---|---|---|---|---|
| 1 s | one-shot | 1/h | 51% | 18% | 8% | 0.88 (12) |
| 1 s | one-shot | 0.5/h | 40% | 13% | 5% | 0.37 (5) |
| 1 s | n-shots | 1/h | 55% | 25% | 14% | 0.81 (11) |
| 1 s | n-shots | 0.5/h | 50% | 24% | 15% | 0.59 (8) |
| 2 s | one-shot | 1/h | 55% | 18% | 11% | 0.22 (3) |
| 2 s | one-shot | 0.5/h | 40% | 14% | 8% | 0.07 (1) |
| 2 s | n-shots | 1/h | 61% | 23% | 15% | 0.44 (6) |
| 2 s | n-shots | 0.5/h | 59% | 25% | 14% | 0.07 (1) |
| 3 s | one-shot | 1/h | 54% | 20% | 14% | 0.88 (12) |
| 3 s | one-shot | 0.5/h | 51% | 17% | 9% | 0.22 (3) |
| 3 s | n-shots | 1/h | 63% | 24% | 13% | 0.66 (9) |
| 3 s | n-shots | 0.5/h | 53% | 20% | 11% | 0.22 (3) |
| 5 s | one-shot | 1/h | 62% | 20% | 13% | 0.88 (12) |
| 5 s | one-shot | 0.5/h | 58% | 18% | 12% | 0.74 (10) |
| 5 s | n-shots | 1/h | 61% | 21% | 14% | 1.25 (17) |
| 5 s | n-shots | 0.5/h | 58% | 18% | 12% | 0.81 (11) |

## 1. Site thresholds (24 h), per budget: recall where an alert is required

| window | rule | budget 3/h | budget 1/h | budget 0.5/h | higher of generic and site, 1/h |
|---|---|---|---|---|---|
| 1 s | one-shot | **41.2%** / 2.14 (29) | **32.7%** / 0.88 (12) | **24.9%** / 0.37 (5) | **25.6%** / 0.44 (6) |
| 1 s | n-shots | **48.2%** / 2.36 (32) | **38.5%** / 0.81 (11) | **35.7%** / 0.59 (8) | **34.7%** / 0.07 (1) |
| 2 s | one-shot | **45.9%** / 2.43 (33) | **34.9%** / 0.22 (3) | **25.7%** / 0.07 (1) | **33.6%** / 0.07 (1) |
| 2 s | n-shots | **46.1%** / 2.65 (36) | **40.4%** / 0.44 (6) | **40.4%** / 0.07 (1) | **36.2%** / 0.15 (2) |
| 3 s | one-shot | **50.6%** / 3.09 (42) | **35.9%** / 0.88 (12) | **32.2%** / 0.22 (3) | **32.4%** / 0.22 (3) |
| 3 s | n-shots | **50.6%** / 2.72 (37) | **41.6%** / 0.66 (9) | **34.5%** / 0.22 (3) | **39.2%** / 0.15 (2) |
| 5 s | one-shot | **50.9%** / 2.50 (34) | **39.4%** / 0.88 (12) | **36.2%** / 0.74 (10) | **35.9%** / 0.29 (4) |
| 5 s | n-shots | **50.2%** / 2.21 (30) | **39.2%** / 1.25 (17) | **35.9%** / 0.81 (11) | **37.1%** / 0.74 (10) |

## 2. Recall per level, site thresholds at 1/h, N-shots

| window | +0 dB | +6 dB | +10 dB | +20 dB | +30 dB |
|---|---|---|---|---|---|
| 1 s | 14% | 24% | 29% | 50% | 60% |
| 2 s | 15% | 20% | 27% | 54% | 67% |
| 3 s | 13% | 19% | 29% | 57% | 70% |
| 5 s | 14% | 19% | 25% | 54% | 69% |

## 3. Per hazard, site thresholds at 1/h, N-shots: near recall / false alarms

Recall over the near levels (+20/+30 dB); fire: detector on, recall not scored (ambiguous test clips).

| hazard | 1 s | 2 s | 3 s | 5 s |
|---|---|---|---|---|
| explosion | 25% / 0 | 92% / 0 | 92% / 0 | 100% / 0 |
| glass_break | 13% / 1 | 33% / 0 | 40% / 0 | 40% / 2 |
| scream | 46% / 0 | 45% / 1 | 49% / 1 | 36% / 0 |
| alarm | 47% / 0 | 53% / 0 | 59% / 0 | 68% / 2 |
| baby_cry | 92% / 1 | 85% / 0 | 85% / 0 | 72% / 6 |
| siren | 94% / 7 | 96% / 3 | 97% / 5 | 96% / 4 |
| fire | — / 2 | — / 1 | — / 2 | — / 2 |
| fireworks | 64% / 0 | 72% / 0 | 59% / 0 | 64% / 0 |
| dog_bark | 77% / 0 | 73% / 1 | 83% / 1 | 85% / 1 |
