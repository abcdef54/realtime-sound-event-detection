# Strix base and Strix 1

Strix base uses the original alert rules. Strix 1 adds evidence accumulation as a fallback. The experiment uses frozen fp32 heads and the SINS first 24 hours for calibration, identical held-out mixtures and 13.58 background hours. Each original primary threshold and k-of-n rule stays active at every hop. A primary hit clears auxiliary history. After two consecutive primary misses in a clip, the auxiliary can alert using the last three missed windows with weights 1, 0.7 and 0.49. This is causal, including for 1-of-1 classes. No event label is available to the decision rule.

Each auxiliary threshold is the lowest candidate that keeps the combined active-window episodes on calibration within the original per-hazard budget (0.5/h divided by nine). Both branches emit independent onset triggers. Event credit uses the earliest valid trigger from either branch with identical timing tolerance. Background episode counts follow the existing system metric, merging contiguous active windows across branches and classes. No refractory period suppresses a later primary trigger.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix base | 49.2% | 10.2% | 1.7% | 1 | 0.07 |
| MN02 | Strix 1 | 49.6% | 11.0% | 2.5% | 2 | 0.15 |
| MN04 | Strix base | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| MN04 | Strix 1 | 74.8% | 38.1% | 14.4% | 2 | 0.15 |

## Additional detected mixtures by hazard

Mid includes +12 dB for scream. Delay is measured from annotated onset to the end of the first matching window, for newly detected mixtures only. Fire contributes false alarms only to the system metrics.

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | glass_break | 2/2 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | scream | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | alarm | 3/4 | 1 / 4 / 1 | 3.44 | 0 → 1 |
| MN02 | baby_cry | 2/3 | 3 / 4 / 2 | 2.96 | 1 → 1 |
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
| MN04 | fire | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | fireworks | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | dog_bark | 3/4 | 0 / 0 / 0 | — | 0 → 0 |

## Sensitivity to auxiliary calibration

Same primary-first logic and reset conditions. Here the auxiliary alone may use the full per-hazard allowance, in addition to the frozen primary. The combined calibration rate is unconstrained. These are exploratory operating points.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix 1 | 60.2% | 20.3% | 5.9% | 3 | 0.22 |
| MN04 | Strix 1 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |

Combined calibration FA/h (shared / independent): MN02 0.38 / 0.67, MN04 0.38 / 0.75

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 4 / 4 / 0 | 1.28 | 0 → 0 |
| MN02 | glass_break | 2/2 | 7 / 1 / 0 | 3.58 | 0 → 0 |
| MN02 | scream | 1/1 | 18 / 44 / 0 | 2.65 | 0 → 0 |
| MN02 | alarm | 3/4 | 1 / 4 / 1 | 3.44 | 0 → 1 |
| MN02 | baby_cry | 2/3 | 3 / 4 / 2 | 2.96 | 1 → 1 |
| MN02 | siren | 1/1 | 12 / 26 / 10 | 3.38 | 0 → 0 |
| MN02 | fire | 1/1 | 11 / 2 / 0 | 3.74 | 0 → 0 |
| MN02 | fireworks | 1/1 | 13 / 6 / 1 | 2.65 | 0 → 1 |
| MN02 | dog_bark | 1/1 | 36 / 10 / 1 | 2.50 | 0 → 0 |
| MN04 | explosion | 1/1 | 2 / 1 / 0 | 0.74 | 0 → 0 |
| MN04 | glass_break | 2/3 | 1 / 0 / 0 | 2.39 | 2 → 3 |
| MN04 | scream | 2/3 | 6 / 17 / 0 | 2.61 | 0 → 0 |
| MN04 | alarm | 3/4 | 0 / 0 / 1 | 8.39 | 0 → 0 |
| MN04 | baby_cry | 2/3 | 1 / 2 / 0 | 2.42 | 0 → 0 |
| MN04 | siren | 1/1 | 4 / 10 / 10 | 2.81 | 0 → 2 |
| MN04 | fire | 1/1 | 1 / 0 / 0 | 8.52 | 0 → 0 |
| MN04 | fireworks | 1/1 | 5 / 0 / 0 | 2.09 | 0 → 0 |
| MN04 | dog_bark | 3/4 | 4 / 0 / 0 | 5.07 | 0 → 1 |

One home and a previously used evaluation split. Reproduce with `OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_fallback.py`.
