# AudioSet baseline before and after home calibration

FP32 v6 caches, 2 s windows, 1 s hop, no supervised hazard head. At 0h, ASC supplies thresholds and class mappings. One-shot uses one threshold crossing. N-shots selects a k-of-n rule per hazard on ASC. At 24h, only thresholds are recalibrated on the first SINS day. Each operating point targets 0.5 FA/h on its calibration set. All results use the same held-out SINS mixtures and 13.58 background hours. Fire contributes to false alarms only.

| Backbone | Rule | Site calibration | Loud | Mid | 0 dB | FA/h |
|---|---|---|---:|---:|---:|---:|
| MN01 | one-shot | 0h | 35.2% | 8.0% | 3.4% | 3.61 |
| MN01 | one-shot | 24h | 33.8% | 9.5% | 2.3% | 0.74 |
| MN01 | n-shots | 0h | 38.4% | 8.6% | 3.7% | 2.95 |
| MN01 | n-shots | 24h | 33.8% | 8.6% | 4.0% | 0.88 |
| MN02 | one-shot | 0h | 58.2% | 20.4% | 7.9% | 1.25 |
| MN02 | one-shot | 24h | 38.9% | 8.0% | 2.0% | 0.00 |
| MN02 | n-shots | 0h | 58.1% | 21.1% | 6.8% | 1.40 |
| MN02 | n-shots | 24h | 39.9% | 8.3% | 1.7% | 0.07 |
| MN04 | one-shot | 0h | 58.2% | 20.7% | 7.9% | 1.03 |
| MN04 | one-shot | 24h | 40.0% | 13.9% | 8.5% | 0.07 |
| MN04 | n-shots | 0h | 65.3% | 25.8% | 8.8% | 0.74 |
| MN04 | n-shots | 24h | 58.8% | 25.1% | 13.6% | 0.07 |

Computed using `site_calibration` with the ASC 8 kHz tune mix and stream, SINS first24h tune stream and SINS test mix and stream. Select budget 0.5, window 2 s and the global or site 24h result for each rule. Aggregate the scored hazards with the bands in `scripts/site_window_report.py`.
