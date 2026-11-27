# Window length and one-shot / N-shots at an unseen site (MN04 fp32)

Window length and one-shot / N-shots at an UNSEEN site (no calibration at the site): generic thresholds tuned on
TUT ASC 2016 dev (full band), scored on ASC eval (other recording locations). Same bands and bonus as
scripts/site_window_report.py. Model MN04 fp32, cache/v5 (render v4).

Cells: recall per loudness band, and false alarms per hour on ASC eval backgrounds (count).

## 1. By loudness band

| window | rule | budget | near (+20/+30 dB) | mid (+6/+10 dB) | very far (0 dB) | FA per hour (count) |
|---|---|---|---|---|---|---|
| 1 s | one-shot | 3/h | 76% | 45% | 24% | 4.00 (13) |
| 1 s | one-shot | 1/h | 59% | 32% | 19% | 1.54 (5) |
| 1 s | one-shot | 0.5/h | 48% | 24% | 12% | 1.54 (5) |
| 1 s | n-shots | 3/h | 80% | 53% | 27% | 2.77 (9) |
| 1 s | n-shots | 1/h | 76% | 52% | 30% | 1.85 (6) |
| 1 s | n-shots | 0.5/h | 68% | 45% | 24% | 0.62 (2) |
| 2 s | one-shot | 3/h | 88% | 60% | 35% | 3.69 (12) |
| 2 s | one-shot | 1/h | 70% | 36% | 22% | 0.31 (1) |
| 2 s | one-shot | 0.5/h | 63% | 33% | 21% | 0.31 (1) |
| 2 s | n-shots | 3/h | 88% | 60% | 36% | 3.69 (12) |
| 2 s | n-shots | 1/h | 81% | 51% | 33% | 0.92 (3) |
| 2 s | n-shots | 0.5/h | 75% | 45% | 29% | 0.31 (1) |
| 3 s | one-shot | 3/h | 90% | 64% | 43% | 2.46 (8) |
| 3 s | one-shot | 1/h | 81% | 47% | 27% | 0.00 (0) |
| 3 s | one-shot | 0.5/h | 75% | 42% | 24% | 0.00 (0) |
| 3 s | n-shots | 3/h | 90% | 65% | 43% | 3.69 (12) |
| 3 s | n-shots | 1/h | 85% | 52% | 33% | 1.85 (6) |
| 3 s | n-shots | 0.5/h | 76% | 43% | 25% | 0.62 (2) |
| 5 s | one-shot | 3/h | 90% | 65% | 43% | 1.54 (5) |
| 5 s | one-shot | 1/h | 84% | 50% | 29% | 0.92 (3) |
| 5 s | one-shot | 0.5/h | 78% | 44% | 25% | 0.92 (3) |
| 5 s | n-shots | 3/h | 90% | 65% | 42% | 1.54 (5) |
| 5 s | n-shots | 1/h | 85% | 52% | 32% | 1.54 (5) |
| 5 s | n-shots | 0.5/h | 78% | 44% | 27% | 0.92 (3) |

## 2. Per hazard, N-shots, budget 0.5/h: near recall / false alarms

| hazard | 1 s | 2 s | 3 s | 5 s |
|---|---|---|---|---|
| explosion | 17% / 0 | 42% / 0 | 75% / 0 | 58% / 0 |
| glass_break | 40% / 0 | 82% / 0 | 90% / 0 | 93% / 2 |
| scream | 77% / 0 | 55% / 0 | 75% / 0 | 81% / 0 |
| alarm | 44% / 0 | 47% / 0 | 38% / 0 | 47% / 0 |
| baby_cry | 70% / 0 | 78% / 0 | 70% / 0 | 50% / 0 |
| siren | 81% / 0 | 87% / 0 | 86% / 0 | 88% / 0 |
| fire (bonus) | 10% / 2 | 2% / 0 | 6% / 0 | 5% / 1 |
| fireworks | 80% / 0 | 86% / 1 | 86% / 2 | 80% / 0 |
| dog_bark | 81% / 0 | 81% / 0 | 54% / 0 | 65% / 0 |
