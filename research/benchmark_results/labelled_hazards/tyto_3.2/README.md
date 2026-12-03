# Tyto 3.2

Numbers from `results.json` in this folder, written by `rsed build freeze --recipe tyto_3.2` (2026-12-03). The Strix 3.2 recipe on the MN02 backbone. Bundle: `src/rsed/metadata/detectors/tyto_3.2/`. Relabelling: dog_bark -> adult_cry at 0.95 (not applied, no threshold passes: scream_to_baby_cry). Decisions are counted after relabelling. CochlScene Test is not used.

| | Quiet hospital (SINS test) | Crowded hospital (CochlScene held-out / Val) |
|---|---|---|
| 8 classes, loud / mid / 0 dB | 63.9% / 27.8% / 6.5% | 53.6% / 27.3% / 6.3% |
| False alarms (8 classes) | 5 in 13.6 h (0.37 / h) | 8 in 6.5 h (1.23 / h; draws [8, 8, 8, 8, 8]) |

Recall at the loud level with a delay limit (pooled over the 8 classes):

| | class-aware @5s / @10s / @any (median, max delay) | class-agnostic @5s / @10s / @any (median, max delay) |
|---|---|---|
| Quiet (SINS) | 62.3% / 63.9% / 63.9% (2.2 s, 9.1 s) | 65.5% / 67.0% / 67.0% (2.1 s, 8.5 s) |
| Crowded (CochlScene) | 49.5% / 53.6% / 53.6% (2.6 s, 9.4 s) | 54.7% / 59.3% / 59.3% (2.4 s, 9.5 s) |

Per class, loud / mid / 0 dB (no delay limit):

| Class | Quiet | Crowded |
|---|---|---|
| explosion | 69.1% / 5.9% / 1.3% | 35.9% / 13.4% / 0.3% |
| glass_break | 30.6% / 2.7% / 0.0% | 44.9% / 14.1% / 4.2% |
| scream | 87.4% / 48.4% / - | 62.9% / 35.0% / - |
| alarm | 50.0% / 14.7% / 11.8% | 47.4% / 28.6% / 28.6% |
| baby_cry | 77.5% / 48.8% / 17.5% | 60.1% / 32.0% / 8.7% |
| siren | 43.6% / 9.6% / 4.3% | 100.0% / 100.0% / 100.0% |
| dog_bark | 85.2% / 49.4% / 14.8% | 42.9% / 15.4% / 7.9% |
| adult_cry | 50.0% / 11.1% / 0.0% | 77.7% / 30.9% / 2.6% |

False alarms per hour of each site's thresholds on each background:

| Thresholds | SINS test (quiet) | CochlScene Val hospital-like (crowded) |
|---|---|---|
| home | 0.37 | 7.09 |
| hospital | 0.07 | 1.23 |
