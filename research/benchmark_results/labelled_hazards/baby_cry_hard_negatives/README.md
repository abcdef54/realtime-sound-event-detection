# Baby cry head with adult crying and scream as up-weighted hard negatives

Produced by `scripts/baby_cry_hard_negatives.py` (2026-12-01, user request). The Strix 3.1 baby cry head retrained with
the frozen recipe, the adult crying and scream windows of its training set repeated r times (r = 1 is the frozen head,
checked). Only the baby cry thresholds are recalibrated; the Strix 3.1 fallback and every other hazard are unchanged.
No variant is chosen here. CochlScene Test is not used.

- Home: SINS test, thresholds from SINS 24 h. Baby cry recall; baby cry false alarms (13.6 h); share of the
  90 adult crying test events and 455 scream test events on which baby cry alerts.
- Held-out: CochlScene user / event-clip hold-out, head refitted without it, thresholds of the five calibration-user
  draws (mean): 546 baby cry, 214 adult crying and 209 scream events. "Scream label
  taken": share of the detected scream events whose label the scream -> baby cry relabelling (baby >= 0.99) would take.
- Val: baby cry false alarms on CochlScene Val hospital-like (6.5 h, median of the draws).
- Real life: windows the user labelled adult crying (300), scream (120) and other
  (83) on which the baby cry head alone fires (no relabelling), home and hospital draw-2 thresholds;
  illustration only.

| Variant | Home baby recall loud / mid | Home baby FA | Home: baby on adult crying / scream events | Held-out baby recall loud / mid | Held-out: baby on adult crying / scream events | Scream label taken (θ 0.99) | Val baby FA | Real life baby windows on adult crying / scream / other (home; hospital) |
|---|---|---|---|---|---|---|---|---|---|
| r = 1 (Strix 3.1 now) | 92% / 71% | 1 | 12% / 16% | 55% / 48% | 6% / 3% | 1% | 0 | 68 / 41 / 33; 4 / 2 / 0 |
| hard negatives x5 | 90% / 64% | 0 | 3% / 2% | 43% / 47% | 1% / 1% | 0% | 0 | 33 / 12 / 32; 0 / 0 / 0 |
| hard negatives x10 | 90% / 68% | 0 | 1% / 1% | 41% / 43% | 0% / 0% | 0% | 0 | 19 / 3 / 10; 0 / 0 / 0 |
| hard negatives x20 | 75% / 54% | 0 | 0% / 1% | 43% / 44% | 0% / 1% | 0% | 0 | 8 / 0 / 10; 0 / 0 / 0 |

Loud = 20-30 dB, mid = 6-12 dB event-to-background ratio. Counts are small: the false alarms are a few per run, and
the held-out baby cry recall rests on 546 events.

## Every variant at other false-alarm budgets

Baby cry thresholds calibrated for n false alarms per 24 h calibration day (the frozen systems: 1); measured false alarms of baby cry alone. Columns as above.

| Baby cry FA per day | Variant | Home baby recall loud / mid | Home baby FA (13.6 h) | Home: baby on adult crying / scream | Held-out baby recall loud / mid | Held-out: baby on adult crying / scream | Val baby FA (6.5 h) | Real life adult crying / scream / other (home; hospital) |
|---|---|---|---|---|---|---|---|---|
| 1 | r = 1 (now) | 92% / 71% | 1 | 12% / 16% | 55% / 48% | 6% / 3% | 0 | 68 / 41 / 33; 4 / 2 / 0 |
| 1 | x5 | 90% / 64% | 0 | 3% / 2% | 43% / 47% | 1% / 1% | 0 | 33 / 12 / 32; 0 / 0 / 0 |
| 1 | x10 | 90% / 68% | 0 | 1% / 1% | 41% / 43% | 0% / 0% | 0 | 19 / 3 / 10; 0 / 0 / 0 |
| 1 | x20 | 75% / 54% | 0 | 0% / 1% | 43% / 44% | 0% / 1% | 0 | 8 / 0 / 10; 0 / 0 / 0 |
| 2 | r = 1 (now) | 95% / 78% | 2 | 18% / 20% | 70% / 57% | 11% / 6% | 0 | 75 / 45 / 35; 5 / 3 / 1 |
| 2 | x5 | 90% / 64% | 0 | 3% / 2% | 53% / 57% | 2% / 2% | 0 | 39 / 12 / 35; 2 / 0 / 0 |
| 2 | x10 | 90% / 72% | 0 | 1% / 2% | 51% / 48% | 0% / 1% | 0 | 21 / 4 / 12; 0 / 0 / 0 |
| 2 | x20 | 75% / 56% | 0 | 0% / 1% | 44% / 44% | 0% / 1% | 0 | 9 / 0 / 10; 0 / 0 / 0 |
| 4 | r = 1 (now) | 98% / 85% | 3 | 24% / 31% | 75% / 63% | 18% / 9% | 0 | 101 / 59 / 46; 6 / 7 / 2 |
| 4 | x5 | 92% / 75% | 2 | 4% / 4% | 58% / 60% | 2% / 2% | 0 | 63 / 22 / 48; 2 / 0 / 0 |
| 4 | x10 | 92% / 80% | 2 | 3% / 3% | 56% / 53% | 1% / 1% | 0 | 32 / 9 / 20; 0 / 0 / 0 |
| 4 | x20 | 75% / 61% | 2 | 0% / 1% | 53% / 51% | 1% / 1% | 0 | 12 / 2 / 12; 0 / 0 / 0 |
| 8 | r = 1 (now) | 98% / 90% | 6 | 32% / 37% | 83% / 72% | 28% / 15% | 1 | 118 / 63 / 52; 12 / 14 / 10 |
| 8 | x5 | 92% / 80% | 3 | 6% / 7% | 71% / 66% | 6% / 4% | 1 | 73 / 28 / 56; 2 / 0 / 2 |
| 8 | x10 | 92% / 84% | 7 | 4% / 5% | 61% / 61% | 5% / 2% | 0 | 41 / 12 / 27; 0 / 0 / 0 |
| 8 | x20 | 90% / 70% | 4 | 2% / 2% | 60% / 57% | 3% / 1% | 0 | 19 / 2 / 19; 0 / 0 / 0 |
| 16 | r = 1 (now) | 100% / 92% | 9 | 38% / 43% | 88% / 79% | 40% / 24% | 1 | 126 / 65 / 60; 19 / 21 / 13 |
| 16 | x5 | 98% / 84% | 7 | 9% / 10% | 79% / 72% | 11% / 6% | 1 | 84 / 33 / 64; 2 / 0 / 4 |
| 16 | x10 | 95% / 90% | 14 | 6% / 9% | 69% / 67% | 6% / 2% | 2 | 58 / 17 / 39; 3 / 0 / 0 |
| 16 | x20 | 92% / 80% | 7 | 3% / 2% | 66% / 66% | 5% / 3% | 4 | 28 / 6 / 30; 0 / 0 / 0 |
| 32 | r = 1 (now) | 100% / 95% | 13 | 47% / 57% | 92% / 86% | 50% / 34% | 6 | 158 / 73 / 68; 46 / 36 / 28 |
| 32 | x5 | 100% / 90% | 11 | 13% / 16% | 84% / 81% | 21% / 11% | 4 | 105 / 45 / 72; 7 / 1 / 12 |
| 32 | x10 | 98% / 95% | 18 | 10% / 17% | 78% / 76% | 12% / 4% | 6 | 75 / 25 / 54; 6 / 0 / 4 |
| 32 | x20 | 95% / 84% | 15 | 4% / 4% | 71% / 71% | 7% / 3% | 6 | 42 / 13 / 40; 1 / 0 / 1 |
