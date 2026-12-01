# Adult crying: the whole training clips instead of their loudest 8 s

Produced by `scripts/adult_cry_segments.py` (2026-12-01, user request). Each crying training clip was cut to its
loudest 8 s; the new part adds the rest of the clips as extra events of at most 8 s (197 s of crying used
before, +120 s, 28 segments of 13 clips). Clips excluded after the user's
review: dev/277562 (too short (user review 2026-12-01)), dev/180315 (scream or crying: the user could not decide; also a scream training clip). Only the adult crying head and its thresholds change;
the rest is Strix 3.1. No variant is chosen here. CochlScene Test is not used.

- Home: SINS test crying mixtures (90 events of the FSD50K eval clips, crops unchanged), thresholds from SINS 24 h.
- Held-out: the same 180 crying events of the 5 held-out clips (segments included) for every variant,
  heads refitted without them, thresholds of the five calibration-user draws (mean). Few clips: a coarse number.
- Home threshold (SINS 24 h, budget 0.0625 false alarms per hour): shows how the head scores ordinary home background.
- Val: CochlScene Val hospital-like, final heads, median of the draws.
- Real life: the adult crying column alone (no relabelling), on the recordings the user labelled; illustration only.

| Variant | Home threshold | Home (SINS test) crying recall loud / mid / 0 dB | Home crying FA (13.6 h) | Held-out crying recall loud / mid | Val crying FA (6.5 h) | Real life: crying events within 5 s / any (hospital; home) | Real-life crying alerts not on a hazard label (hospital; home) |
|---|---|---|---|---|---|---|---|
| frozen | 0.9821 | 64% / 28% / 11% | 2 | 69% / 36% | 0 | 11/37 / 17; 19/37 / 26 | 21; 40 |
| exclusions only | 0.9846 | 64% / 25% / 6% | 2 | 73% / 42% | 0 | 11/37 / 17; 21/37 / 27 | 20; 42 |
| segments + exclusions | 0.9959 | 53% / 25% / 11% | 2 | 74% / 38% | 0 | 8/37 / 14; 9/37 / 15 | 8; 9 |

## Adult crying at other false-alarm budgets

`adult_cry_segments.py curve`: the crying thresholds calibrated for budgets other than 0.0625 per hour (the frozen systems' share, 0.5 / 8); measured false alarms of the crying alerts alone. Real life: labelled crying events detected within 5 s ; crying alerts on no hazard label (48 min of film / TV audio).

| Budget (crying, per h) | Variant | Home threshold | SINS test recall loud / mid | SINS test FA (13.6 h) | Held-out (5 clips) loud / mid | Val FA (6.5 h) | Real life hospital | Real life home |
|---|---|---|---|---|---|---|---|---|
| 0.0625 | frozen | 0.9821 | 64% / 28% | 2 | 69% / 36% | 0 | 11/37 ; 21 | 19/37 ; 40 |
| 0.0625 | exclusions only | 0.9846 | 64% / 25% | 2 | 73% / 42% | 0 | 11/37 ; 20 | 21/37 ; 42 |
| 0.0625 | segments + exclusions | 0.9959 | 53% / 25% | 2 | 74% / 38% | 0 | 8/37 ; 8 | 9/37 ; 9 |
| 0.125 | frozen | 0.9810 | 64% / 28% | 2 | 72% / 40% | 0 | 11/37 ; 23 | 19/37 ; 42 |
| 0.125 | exclusions only | 0.9808 | 64% / 28% | 2 | 73% / 44% | 0 | 11/37 ; 21 | 22/37 ; 45 |
| 0.125 | segments + exclusions | 0.9957 | 56% / 28% | 2 | 76% / 41% | 0 | 9/37 ; 12 | 9/37 ; 11 |
| 0.25 | frozen | 0.9713 | 69% / 36% | 3 | 83% / 46% | 3 | 15/37 ; 32 | 24/37 ; 51 |
| 0.25 | exclusions only | 0.9744 | 72% / 44% | 3 | 80% / 56% | 0 | 14/37 ; 36 | 28/37 ; 66 |
| 0.25 | segments + exclusions | 0.9899 | 72% / 42% | 5 | 82% / 53% | 0 | 9/37 ; 24 | 14/37 ; 27 |
| 0.5 | frozen | 0.9604 | 72% / 47% | 3 | 96% / 61% | 2 | 21/37 ; 44 | 28/37 ; 62 |
| 0.5 | exclusions only | 0.9647 | 78% / 50% | 3 | 90% / 66% | 0 | 21/37 ; 48 | 31/37 ; 79 |
| 0.5 | segments + exclusions | 0.9821 | 72% / 47% | 6 | 88% / 66% | 1 | 14/37 ; 31 | 14/37 ; 34 |
| 1 | frozen | 0.9393 | 75% / 56% | 7 | 96% / 71% | 10 | 24/37 ; 56 | 31/37 ; 64 |
| 1 | exclusions only | 0.9282 | 78% / 56% | 5 | 94% / 77% | 6 | 28/37 ; 61 | 32/37 ; 90 |
| 1 | segments + exclusions | 0.9769 | 75% / 53% | 11 | 91% / 72% | 5 | 25/37 ; 45 | 21/37 ; 43 |
| 2 | frozen | 0.9058 | 83% / 64% | 15 | 97% / 82% | 22 | 31/37 ; 67 | 32/37 ; 86 |
| 2 | exclusions only | 0.8944 | 92% / 58% | 15 | 100% / 81% | 17 | 32/37 ; 84 | 34/37 ; 105 |
| 2 | segments + exclusions | 0.9686 | 83% / 61% | 19 | 97% / 82% | 11 | 29/37 ; 58 | 26/37 ; 51 |
