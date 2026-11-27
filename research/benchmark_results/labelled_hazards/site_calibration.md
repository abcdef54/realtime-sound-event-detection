# Site calibration on SINS (MN04, 5 s windows, hop 2.5 s, 8 kHz)

Test: SINS test days (2-5 Feb 2017, every 6th minute, 13.6 h of background; hazard mixtures in the same days).
Thresholds per hazard under the system budget, three ways (classes and k-of-n rules stay those chosen on ASC):
- **global**: chosen on TUT ASC 2016 dev at 8 kHz (another place, no site data)
- **site N h**: chosen on the first N contiguous hours at the site (SINS from 30 Jan 04:38, i.e. starting at night)
- **max N h**: the higher of the two thresholds (never more sensitive than the global detector)

Cells: system recall (own detector) / false alarms per hour on the test days (episodes).

## mn04-int8

| budget | global | site 1h | site 3h | site 6h | site 12h | site 24h | max 1h | max 3h | max 6h | max 12h | max 24h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3/h | 69.0% / 2.58 (35) | 87.6% / 60.08 (816) | 87.3% / 67.89 (922) | 73.0% / 15.83 (215) | 73.7% / 15.02 (204) | 71.1% / 1.62 (22) | 68.1% / 2.50 (34) | 68.1% / 2.50 (34) | 64.3% / 2.21 (30) | 63.6% / 2.28 (31) | 62.7% / 1.03 (14) |
| 1/h | 61.6% / 1.18 (16) | 87.7% / 61.85 (840) | 87.4% / 72.53 (985) | 70.5% / 9.13 (124) | 68.6% / 8.25 (112) | 65.4% / 0.66 (9) | 61.3% / 1.18 (16) | 61.3% / 1.18 (16) | 57.5% / 0.96 (13) | 55.4% / 0.88 (12) | 54.2% / 0.44 (6) |
| 0.5/h | 61.6% / 1.18 (16) | 87.7% / 61.85 (840) | 87.4% / 72.53 (985) | 70.5% / 9.13 (124) | 66.3% / 6.77 (92) | 62.9% / 0.66 (9) | 61.3% / 1.18 (16) | 61.3% / 1.18 (16) | 57.5% / 0.96 (13) | 55.2% / 0.88 (12) | 53.1% / 0.44 (6) |

## mn04

| budget | global | site 1h | site 3h | site 6h | site 12h | site 24h | max 1h | max 3h | max 6h | max 12h | max 24h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3/h | 73.7% / 6.04 (82) | 87.6% / 73.48 (998) | 87.4% / 78.12 (1061) | 73.8% / 17.01 (231) | 73.7% / 14.43 (196) | 71.3% / 2.65 (36) | 68.9% / 5.38 (73) | 68.9% / 5.38 (73) | 65.2% / 5.01 (68) | 65.1% / 4.93 (67) | 64.3% / 1.47 (20) |
| 1/h | 64.3% / 3.68 (50) | 86.8% / 73.48 (998) | 86.6% / 78.12 (1061) | 70.9% / 14.06 (191) | 68.9% / 10.82 (147) | 66.2% / 0.66 (9) | 62.1% / 3.39 (46) | 62.1% / 3.39 (46) | 57.1% / 2.72 (37) | 57.0% / 2.72 (37) | 55.3% / 0.29 (4) |
| 0.5/h | 64.3% / 3.68 (50) | 86.8% / 73.48 (998) | 86.6% / 78.12 (1061) | 70.9% / 14.06 (191) | 68.4% / 10.38 (141) | 59.5% / 0.52 (7) | 62.1% / 3.39 (46) | 62.1% / 3.39 (46) | 57.1% / 2.72 (37) | 57.0% / 2.72 (37) | 50.7% / 0.29 (4) |

