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
| hard negatives x50 | 68% / 49% | 2 | 0% / 0% | 38% / 39% | 0% / 0% | 0% | 0 | 4 / 0 / 5; 0 / 0 / 0 |
| hard negatives x100 | 35% / 15% | 1 | 0% / 0% | 22% / 23% | 0% / 0% | 0% | 0 | 0 / 0 / 0; 0 / 0 / 0 |

Loud = 20-30 dB, mid = 6-12 dB event-to-background ratio. Counts are small: the false alarms are a few per run, and
the held-out baby cry recall rests on 546 events.
