# Strix 3.2

Numbers from `results.json` in this folder, written by `rsed build freeze --recipe strix_3.2` (2026-12-03). MN04 int8 features; 7-output linear head (adult crying mixtures as negatives), baby cry head, adult crying head on [features, 4 crying-like AudioSet outputs] with 2-window context; explosion and fireworks merged by a calibrated OR. Bundle: `src/rsed/metadata/detectors/strix_3.2/`. Relabelling: dog_bark -> adult_cry at 0.9, scream -> baby_cry at 0.99. Decisions are counted after relabelling. CochlScene Test is not used.

| | Quiet hospital (SINS test) | Crowded hospital (CochlScene held-out / Val) |
|---|---|---|
| 8 classes, loud / mid / 0 dB | 79.3% / 39.9% / 9.7% | 66.7% / 44.6% / 20.8% |
| False alarms (8 classes) | 4 in 13.6 h (0.29 / h) | 8 in 6.5 h (1.23 / h; draws [8, 8, 8, 8, 8]) |

Recall at the loud level with a delay limit (pooled over the 8 classes):

| | class-aware @5s / @10s / @any (median, max delay) | class-agnostic @5s / @10s / @any (median, max delay) |
|---|---|---|
| Quiet (SINS) | 77.3% / 79.3% / 79.3% (2.1 s, 9.5 s) | 79.7% / 81.8% / 81.8% (2.0 s, 8.2 s) |
| Crowded (CochlScene) | 63.1% / 66.7% / 66.7% (2.3 s, 9.1 s) | 68.4% / 72.3% / 72.3% (2.2 s, 9.4 s) |

Per class, loud / mid / 0 dB (no delay limit):

| Class | Quiet | Crowded |
|---|---|---|
| explosion | 75.0% / 9.9% / 1.3% | 55.9% / 17.5% / 5.1% |
| glass_break | 62.4% / 16.1% / 1.1% | 79.0% / 44.7% / 16.7% |
| scream | 90.1% / 57.9% / - | 75.6% / 55.1% / - |
| alarm | 73.5% / 29.4% / 0.0% | 69.5% / 50.0% / 74.3% |
| baby_cry | 92.5% / 71.2% / 25.0% | 61.6% / 49.5% / 26.8% |
| siren | 84.0% / 57.4% / 29.8% | 100.0% / 100.0% / 100.0% |
| dog_bark | 89.5% / 44.4% / 9.9% | 67.5% / 37.3% / 23.7% |
| adult_cry | 63.9% / 27.8% / 11.1% | 66.2% / 42.0% / 15.4% |

False alarms per hour of each site's thresholds on each background:

| Thresholds | SINS test (quiet) | CochlScene Val hospital-like (crowded) |
|---|---|---|
| home | 0.29 | 9.56 |
| hospital | 0.22 | 1.23 |
