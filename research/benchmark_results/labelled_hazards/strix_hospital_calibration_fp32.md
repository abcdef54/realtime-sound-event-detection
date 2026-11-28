# Strix threshold calibration on 24 or 48 hours of hospital-like background

Both fp32 Strix backbones used frozen supervised heads and the existing 2-second windows, 1-second hop and N-shots procedure. Classes and rules were selected on full-band ASC dev. Only thresholds were calibrated on CochlScene Train, at a system target of 0.5 false alarms/hour split equally across nine hazards. The default mixer was used.

Each draw sampled 10-second clips without replacement from Cafe, CrowdedIndoor, Elevator and Restaurant. Each scene contributed 6 hours in the smaller set and 12 in the larger. The 24-hour set was nested inside the 48-hour set for each of five seeds (0–4). Both models used identical clips. Test event mixtures and 2,379 background clips (6.61 hours) from CochlScene Test were identical across all runs. Background keys were checked for separation. Fire contributes false alarms only. Near includes +20/+30 dB, mid includes +6/+10 dB and the +12 dB scream condition.

These are pooled crowdsourced scenes. They approximate the amount of calibration audio available, with no chronological day/night or single-ward interpretation. Strix previously trained on CochlScene Train and the test set has been used in earlier comparisons. The five draws share test audio and overlap heavily on calibration audio (48 hours out of 52.21 available). Differences across draws describe sensitivity to calibration selection.

## Generic thresholds before site calibration

The frozen Strix heads and full-band ASC dev thresholds run directly on the same 6.61 hours of hospital-like test background and the same test mixtures. Each backbone has one deterministic zero-hour result.

| Backbone | Near | Mid | 0 dB | False alarms | FA/hour |
|---|---:|---:|---:|---:|---:|
| MN02 | 82.9% | 46.7% | 14.1% | 59 | 8.93 |
| MN04 | 82.4% | 60.8% | 20.6% | 35 | 5.30 |

## Median across five draws

| Backbone | Hours | Near | Mid | 0 dB | FA count (range) | FA/hour |
|---|---:|---:|---:|---:|---:|---:|
| MN02 | 24 | 47.1% | 15.5% | 5.5% | 5 (3–6) | 0.76 |
| MN02 | 48 | 48.4% | 16.2% | 5.5% | 4 (4–5) | 0.61 |
| MN04 | 24 | 69.2% | 35.4% | 10.8% | 7 (5–8) | 1.06 |
| MN04 | 48 | 66.9% | 34.2% | 10.0% | 5 (5–8) | 0.76 |

## Paired results

| Backbone | Seed | Near, 24 → 48 h | Mid, 24 → 48 h | False alarms, 24 → 48 h |
|---|---:|---:|---:|---:|
| MN02 | 0 | 41.8% → 48.4% | 14.0% → 16.5% | 5 → 4 |
| MN02 | 1 | 47.6% → 48.4% | 16.2% → 16.2% | 4 → 4 |
| MN02 | 2 | 48.6% → 48.4% | 17.5% → 16.2% | 3 → 4 |
| MN02 | 3 | 41.4% → 48.4% | 13.7% → 16.2% | 6 → 4 |
| MN02 | 4 | 47.1% → 52.4% | 15.5% → 18.7% | 5 → 5 |
| MN04 | 0 | 71.4% → 69.3% | 35.5% → 35.7% | 8 → 8 |
| MN04 | 1 | 69.2% → 66.9% | 33.3% → 34.2% | 6 → 5 |
| MN04 | 2 | 67.2% → 66.5% | 35.4% → 34.2% | 5 → 5 |
| MN04 | 3 | 69.5% → 66.9% | 38.8% → 34.9% | 8 → 5 |
| MN04 | 4 | 66.4% → 66.9% | 33.4% → 34.2% | 7 → 5 |

## Per-hazard medians

Each cell shows near recall / mid recall / false alarms on test. Per-hazard medians need not sum to the median system episode count.

| Hazard | MN02 24 h | MN02 48 h | MN04 24 h | MN04 48 h |
|---|---:|---:|---:|---:|
| explosion | 100.0% / 50.0% / 1 | 100.0% / 50.0% / 1 | 100.0% / 50.0% / 0 | 100.0% / 50.0% / 0 |
| glass_break | 58.8% / 28.9% / 0 | 54.3% / 22.8% / 0 | 76.1% / 42.7% / 0 | 76.1% / 39.7% / 0 |
| scream | 46.2% / 11.8% / 0 | 62.2% / 26.3% / 1 | 72.3% / 40.1% / 0 | 76.0% / 46.3% / 0 |
| alarm | 33.3% / 16.7% / 1 | 33.3% / 16.7% / 1 | 83.3% / 33.3% / 0 | 75.0% / 16.7% / 0 |
| baby_cry | 83.3% / 18.2% / 1 | 83.3% / 18.2% / 1 | 91.7% / 42.6% / 3 | 91.7% / 42.6% / 3 |
| siren | 50.0% / 12.5% / 0 | 50.0% / 12.5% / 0 | 66.7% / 37.5% / 0 | 66.7% / 37.5% / 0 |
| fire | 0 | 0 | 2 | 2 |
| fireworks | 26.3% / 2.9% / 0 | 26.3% / 2.9% / 0 | 30.3% / 4.3% / 0 | 30.3% / 4.3% / 0 |
| dog_bark | 20.2% / 0.0% / 0 | 32.8% / 0.0% / 0 | 68.0% / 29.9% / 0 | 68.0% / 29.9% / 0 |

Reproduce from the project root with the v6 caches and frozen Strix heads using `OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_hospital_calibration.py`. Per-draw results are written to `results/hazards/strix_hospital_calibration.json`.
