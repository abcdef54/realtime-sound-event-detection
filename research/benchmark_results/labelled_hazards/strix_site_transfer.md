# MN04 Strix cross-environment threshold transfer

Both 24-hour calibrations use the same frozen fp32 head, 2 s windows, 1 s hop, original mixer and 0.5 FA/h system budget. Each fitted detector is evaluated unchanged on both test sets. SINS uses its first 1,440 minute files (23.97 measured hours). CochlScene uses five seeded samples with 6 hours each of Cafe, CrowdedIndoor, Elevator and Restaurant. CochlScene Train also contributed to original head training. Test background keys are disjoint from calibration. SINS is band-limited to 8 kHz; CochlScene is full-band and pooled across sites. These comparisons include this recording-domain difference.

The first table transfers the published configurations directly. Their fixed class groups and temporal rules were chosen on different ASC bandwidths. The next tables hold those choices constant across calibration sites to isolate threshold adaptation. Hospital calibration rows show separate medians across seeds 0–4 and the range of false-alarm counts. The hospital-like test is 6.61 hours; SINS is 13.58 hours. Near and mid recall follow the existing benchmark bands.

## Published configurations

| Calibration | Test | Near | Mid | 0 dB | FA (range) | FA/hour |
|---|---|---:|---:|---:|---:|---:|
| home | home | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| home | hospital | 84.1% | 53.7% | 27.7% | 40 | 6.05 |
| hospital | home | 57.8% | 22.3% | 4.2% | 2 (1–3) | 0.15 |
| hospital | hospital | 69.2% | 35.4% | 10.8% | 7 (5–8) | 1.06 |

## Fixed ASC 8 kHz rules

| Calibration | Test | Near | Mid | 0 dB | FA (range) | FA/hour |
|---|---|---:|---:|---:|---:|---:|
| home | home | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| home | hospital | 84.1% | 53.7% | 27.7% | 40 | 6.05 |
| hospital | home | 55.5% | 23.6% | 4.0% | 2 (2–4) | 0.15 |
| hospital | hospital | 64.0% | 31.6% | 10.9% | 7 (6–9) | 1.06 |

## Fixed ASC full-band rules

| Calibration | Test | Near | Mid | 0 dB | FA (range) | FA/hour |
|---|---|---:|---:|---:|---:|---:|
| home | home | 70.0% | 30.6% | 14.4% | 2 | 0.15 |
| home | hospital | 80.4% | 50.3% | 30.1% | 67 | 10.14 |
| hospital | home | 57.8% | 22.3% | 4.2% | 2 (1–3) | 0.15 |
| hospital | hospital | 69.2% | 35.4% | 10.8% | 7 (5–8) | 1.06 |

Reproduce with `OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_site_transfer.py`. Per-draw metrics are written to `results/hazards/strix_site_transfer.json`.
