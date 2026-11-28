# Strix 1 with 48 hours of SINS calibration

The 48-hour calibration contains the original 24-hour score stream followed by the second day. Both thresholds are recalibrated with the frozen weights and decision rules. The test split matches the [24-hour benchmark](strix_sins_fallback.md) and occurs after both calibration days.

Strix base uses the original alert rules. Strix 1 adds evidence accumulation as a fallback. The experiment uses frozen fp32 heads and the first 48 hours of SINS for calibration, identical held-out mixtures and 13.58 background hours. Each original primary threshold and k-of-n rule stays active at every hop. A primary hit clears auxiliary history. After two consecutive primary misses in a clip, the auxiliary can alert using the last three missed windows with weights 1, 0.7 and 0.49. This is causal, including for 1-of-1 classes. No event label is available to the decision rule.

Each auxiliary threshold is the lowest candidate that keeps the combined active-window episodes on calibration within the original per-hazard budget (0.5/h divided by nine). Both branches emit independent onset triggers. Event credit uses the earliest valid trigger from either branch with identical timing tolerance. Background episode counts follow the existing system metric, merging contiguous active windows across branches and classes. No refractory period suppresses a later primary trigger.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix base | 52.0% | 13.3% | 2.8% | 7 | 0.52 |
| MN02 | Strix 1 | 52.4% | 13.4% | 2.8% | 7 | 0.52 |
| MN04 | Strix base | 72.9% | 34.6% | 11.6% | 2 | 0.15 |
| MN04 | Strix 1 | 72.9% | 34.6% | 11.6% | 2 | 0.15 |

## Additional detected mixtures by hazard

Mid includes +12 dB for scream. Delay is measured from annotated onset to the end of the first matching window, for newly detected mixtures only. Fire contributes false alarms only to the system metrics.

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | glass_break | 2/2 | 3 / 1 / 0 | 4.10 | 0 → 0 |
| MN02 | scream | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | alarm | 3/4 | 0 / 0 / 0 | — | 6 → 6 |
| MN02 | baby_cry | 2/3 | 0 / 0 / 0 | — | 1 → 1 |
| MN02 | siren | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | fire | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | fireworks | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | dog_bark | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | explosion | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | glass_break | 2/3 | 0 / 0 / 0 | — | 2 → 2 |
| MN04 | scream | 2/3 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | alarm | 3/4 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | baby_cry | 2/3 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | siren | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | fire | 1/1 | 1 / 0 / 0 | 7.52 | 0 → 0 |
| MN04 | fireworks | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | dog_bark | 3/4 | 0 / 0 / 0 | — | 0 → 0 |

## Sensitivity to auxiliary calibration

Same primary-first logic and reset conditions. Here the auxiliary alone may use the full per-hazard allowance, in addition to the frozen primary. The combined calibration rate is unconstrained. These are exploratory operating points.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix 1 | 62.9% | 20.9% | 7.3% | 10 | 0.74 |
| MN04 | Strix 1 | 75.2% | 37.3% | 16.1% | 6 | 0.44 |

Combined calibration FA/h (shared / independent): MN02 0.38 / 0.73, MN04 0.38 / 0.65

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 4 / 5 / 0 | 0.87 | 0 → 0 |
| MN02 | glass_break | 2/2 | 5 / 1 / 0 | 3.45 | 0 → 0 |
| MN02 | scream | 1/1 | 17 / 25 / 0 | 2.67 | 0 → 0 |
| MN02 | alarm | 3/4 | 0 / 2 / 1 | 1.63 | 6 → 6 |
| MN02 | baby_cry | 2/3 | 1 / 1 / 1 | 3.04 | 1 → 1 |
| MN02 | siren | 1/1 | 13 / 23 / 12 | 2.78 | 0 → 1 |
| MN02 | fire | 1/1 | 16 / 3 / 0 | 3.74 | 0 → 0 |
| MN02 | fireworks | 1/1 | 9 / 7 / 1 | 2.44 | 0 → 2 |
| MN02 | dog_bark | 1/1 | 44 / 11 / 1 | 2.28 | 0 → 0 |
| MN04 | explosion | 1/1 | 1 / 0 / 0 | 2.09 | 0 → 0 |
| MN04 | glass_break | 2/3 | 2 / 1 / 0 | 2.39 | 2 → 4 |
| MN04 | scream | 2/3 | 3 / 9 / 0 | 2.58 | 0 → 0 |
| MN04 | alarm | 3/4 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | baby_cry | 2/3 | 1 / 2 / 0 | 2.42 | 0 → 0 |
| MN04 | siren | 1/1 | 4 / 12 / 16 | 2.62 | 0 → 1 |
| MN04 | fire | 1/1 | 1 / 0 / 0 | 7.52 | 0 → 0 |
| MN04 | fireworks | 1/1 | 4 / 3 / 0 | 2.09 | 0 → 0 |
| MN04 | dog_bark | 3/4 | 4 / 0 / 0 | 5.07 | 0 → 1 |

One home and a previously used evaluation split. Reproduce with `OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_fallback.py --hours 48`.
