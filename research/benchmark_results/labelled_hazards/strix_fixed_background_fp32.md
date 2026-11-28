# Strix with fixed background gain across hazard levels

Paired fp32 test using the published 2 s Strix heads, 1 s hop and 0.5 false alarms/hour calibration budget. The experimental renderer keeps the same background waveform and applies only the requested event gain. Floating-point samples can exceed full scale and pass directly into the existing front end. The original mixer remains the default.

The same test manifests, window indices, event boundaries, model weights, classes, thresholds, and temporal rules were used for each pair. SINS uses the first 24 hours for calibration. ASC uses ASC tune thresholds; CochlScene uses validation backgrounds for the corresponding scene group. False alarms are scored on identical background streams. The hospital-like subset overlaps the CochlScene all-scenes result.

## Recall and false alarms

Recall cells show original → experimental. Loud includes +20/+30 dB and mid includes +6/+10 dB plus +12 dB for scream. Gained/lost counts compare individual scored event mixtures across all levels. Fire is a bonus excluded from scored recall. FA counts, exposure and rates apply to both renderers.

| Setting | Strix | Loud | Mid | 0 dB | Gained / lost | FA / hours (FA/h) |
|---|---|---:|---:|---:|---:|---:|
| SINS home | MN02 | 49.2% → 49.5% | 10.2% → 10.3% | 1.7% → 2.0% | 6 / 1 | 1 / 13.58 (0.07) |
| SINS home | MN04 | 74.8% → 74.7% | 38.1% → 38.1% | 14.4% → 14.4% | 3 / 4 | 2 / 13.58 (0.15) |
| Unseen ASC | MN02 | 79.9% → 80.0% | 49.2% → 49.2% | 23.2% → 23.2% | 2 / 1 | 5 / 3.25 (1.54) |
| Unseen ASC | MN04 | 84.5% → 84.1% | 61.1% → 61.1% | 37.9% → 37.9% | 1 / 4 | 3 / 3.25 (0.92) |
| CochlScene all | MN02 | 45.9% → 46.7% | 18.1% → 18.1% | 5.9% → 5.9% | 40 / 33 | 12 / 21.35 (0.56) |
| CochlScene all | MN04 | 49.2% → 49.2% | 20.1% → 20.0% | 7.9% → 8.2% | 38 / 38 | 15 / 21.35 (0.70) |
| Hospital-like subset | MN02 | 62.4% → 62.9% | 22.9% → 22.9% | 6.9% → 6.9% | 10 / 8 | 17 / 6.61 (2.57) |
| Hospital-like subset | MN04 | 71.7% → 73.0% | 47.0% → 46.7% | 15.8% → 15.8% | 7 / 4 | 12 / 6.61 (1.82) |

## SINS per hazard

Each cell shows original → experimental recall.

| Hazard | MN02 loud | MN02 mid | MN04 loud | MN04 mid |
|---|---:|---:|---:|---:|
| explosion | 58.3% → 58.3% | 0.0% → 0.0% | 66.7% → 66.7% | 16.7% → 16.7% |
| glass_break | 12.9% → 13.4% | 1.6% → 1.6% | 66.7% → 66.1% | 22.6% → 22.6% |
| scream | 68.7% → 69.2% | 16.8% → 16.8% | 78.6% → 79.7% | 45.8% → 45.8% |
| alarm | 29.4% → 29.4% | 5.9% → 5.9% | 41.2% → 41.2% | 35.3% → 35.3% |
| baby_cry | 45.0% → 45.0% | 17.5% → 17.5% | 82.5% → 82.5% | 50.0% → 50.0% |
| siren | 71.3% → 71.3% | 19.1% → 19.1% | 90.4% → 89.4% | 77.7% → 77.7% |
| fireworks | 65.0% → 66.4% | 7.9% → 8.6% | 70.7% → 70.7% | 8.6% → 8.6% |
| dog_bark | 46.9% → 46.3% | 3.7% → 3.7% | 80.2% → 79.6% | 42.0% → 42.0% |

## Waveform check and reproduction

For the reviewed SINS fireworks example the background prefix was sample-identical at +6, +10 and +20 dB. After the 8 kHz filter, subtracting the common background gave foreground RMS steps of +4.000 and +10.000 dB. Full-band float peaks were 0.798, 1.267 and 4.019. Values above 1 represent an idealized signal with extra headroom. A real microphone or converter can saturate. These results measure sensitivity to synthetic test rendering with the existing trained models.

From the repository root with the v6 caches, original audio and Strix heads available:

```bash
.venv/bin/python scripts/strix_mixer_experiment.py --extract
.venv/bin/python scripts/strix_mixer_experiment.py
```
