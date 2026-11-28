# Tyto and Strix with MN02 and MN04

Both backbones ran in fp32 on 2-second windows with a 1-second hop. Each backbone used its own linear heads trained on CochlScene Train. Tyto uses AudioSet logits. Strix adds pooled backbone features. Both heads score glass break, scream and fire. Other hazards use the backbone’s AudioSet classes. Fire contributes to false-alarm counts and is excluded from aggregate recall.

Calibration targeted 0.5 false alarms per hour across the system. SINS thresholds used the first 24 hours of the home recording. Unseen ASC used ASC tune thresholds. CochlScene used validation backgrounds from the corresponding scene group. Both backbones used identical mixtures, event onset and offset times, and background windows, verified against the feature caches.

Near events were mixed at +20 or +30 dB relative to background loudness, mid at +6 or +10 dB (also +12 dB for scream, as in the original Strix benchmark). The 0 dB column is exploratory recall over hazards tested at that level. Only baby cry requires an alert at 0 dB.

## SINS home (13.58 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 46.6% | 9.0% | 1.7% | 1 | 0.07 |
| Tyto | MN04 | 69.3% | 31.2% | 14.4% | 2 | 0.15 |
| Strix | MN02 | 49.2% | 10.2% | 1.7% | 1 | 0.07 |
| Strix | MN04 | 74.8% | 38.1% | 14.4% | 2 | 0.15 |

## Unseen ASC (3.25 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 75.4% | 41.3% | 16.9% | 7 | 2.15 |
| Tyto | MN04 | 82.6% | 57.3% | 37.6% | 2 | 0.62 |
| Strix | MN02 | 79.9% | 49.2% | 23.2% | 5 | 1.54 |
| Strix | MN04 | 84.5% | 61.1% | 37.9% | 3 | 0.92 |

## CochlScene hospital-like subset (6.61 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 65.7% | 31.7% | 6.9% | 21 | 3.18 |
| Tyto | MN04 | 71.0% | 42.7% | 17.0% | 12 | 1.82 |
| Strix | MN02 | 62.4% | 22.9% | 6.9% | 17 | 2.57 |
| Strix | MN04 | 71.7% | 47.0% | 15.8% | 12 | 1.82 |

## CochlScene all scenes (21.35 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 46.6% | 17.3% | 5.1% | 10 | 0.47 |
| Tyto | MN04 | 50.5% | 20.5% | 7.9% | 15 | 0.70 |
| Strix | MN02 | 45.9% | 18.1% | 5.9% | 12 | 0.56 |
| Strix | MN04 | 49.2% | 20.1% | 7.9% | 15 | 0.70 |

## Per-hazard results in the SINS home

Each cell gives near recall, mid recall and the number of false alarms. Fire is shown separately as a bonus hazard.

| Hazard | Tyto MN02 | Tyto MN04 | Strix MN02 | Strix MN04 |
|---|---|---|---|---|
| explosion | 58.3% / 0.0% / 0 | 66.7% / 16.7% / 0 | 58.3% / 0.0% / 0 | 66.7% / 16.7% / 0 |
| glass_break | 19.9% / 1.1% / 0 | 62.4% / 19.9% / 2 | 12.9% / 1.6% / 0 | 66.7% / 22.6% / 2 |
| scream | 49.5% / 12.8% / 0 | 57.1% / 22.7% / 0 | 68.7% / 16.8% / 0 | 78.6% / 45.8% / 0 |
| alarm | 29.4% / 5.9% / 0 | 41.2% / 35.3% / 0 | 29.4% / 5.9% / 0 | 41.2% / 35.3% / 0 |
| baby_cry | 45.0% / 17.5% / 1 | 82.5% / 50.0% / 0 | 45.0% / 17.5% / 1 | 82.5% / 50.0% / 0 |
| siren | 71.3% / 19.1% / 0 | 90.4% / 77.7% / 0 | 71.3% / 19.1% / 0 | 90.4% / 77.7% / 0 |
| fire | 4.7% / 0.0% / 0 | 0.0% / 0.0% / 0 | 4.1% / 0.0% / 0 | 1.2% / 0.0% / 0 |
| fireworks | 65.0% / 7.9% / 0 | 70.7% / 8.6% / 0 | 65.0% / 7.9% / 0 | 70.7% / 8.6% / 0 |
| dog_bark | 46.9% / 3.7% / 0 | 80.2% / 42.0% / 0 | 46.9% / 3.7% / 0 | 80.2% / 42.0% / 0 |

The home comparison covers one installation and a short background test. CochlScene has been used in earlier model comparisons and its hospital-like subset contains proxy scenes. Device latency and quantized accuracy require separate measurements.
