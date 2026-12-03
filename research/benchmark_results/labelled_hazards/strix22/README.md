# Strix 2.2: scream → baby cry relabelling threshold

Produced by `scripts/freeze_strix22.py`. This sets the label rule of Strix 2.2: when scream fires in a window and the baby cry head's score there is ≥ θ, the window is reported as baby cry. Alerts are unchanged; only the label changes.

θ was chosen by a rule fixed before computing: smallest theta of [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99] with <= 2% of the detected held-out screams relabelled (home and hospital-like). It was measured on the CochlScene user / event-clip hold-out (209 scream mixtures from the Generation 2 training set, 546 FSD50K baby cry mixtures), with the Strix 2.1 head and the baby cry head refitted without the hold-out and the scream thresholds recalibrated for them (home SINS 24 h; hospital-like: median of the five calibration-user draws).

| θ | Real screams relabelled baby cry (home / hospital-like) | Baby cries whose scream label is removed (home / hospital-like) |
|---|---|---|
| 0.5 | 31.9% / 32.8% | 81.9% / 73.4% |
| 0.6 | 27.6% / 28.4% | 79.7% / 71.9% |
| 0.7 | 22.7% / 21.6% | 77.5% / 71.2% |
| 0.8 | 17.2% / 17.2% | 69.7% / 64.7% |
| 0.9 | 12.3% / 11.9% | 62.4% / 58.3% |
| 0.95 | 7.4% / 6.0% | 51.7% / 44.6% |
| **0.99** | 1.2% / 0.7% | 32.1% / 27.3% |

Chosen θ = 0.99. On the test mixtures (reported only; final heads, frozen thresholds), loud baby cries that also carry a scream label: home 55% → 42%, hospital-like 67% → 42%. Real screams relabelled: 1/325 (home), 2/86 (hospital-like).

This is a partial fix. The baby cry head also scores high on many real screams (at θ = 0.5, about 32 % of the detected held-out screams would be relabelled), so a lower θ would mislabel real screams. The jointly trained 9-output heads of the Generation 3 comparison (D3) cut the scream label on loud baby cries to 0–10 %, because their scream output is trained with baby cries as negatives; they did not match Strix 2.1 + baby head on recall.
