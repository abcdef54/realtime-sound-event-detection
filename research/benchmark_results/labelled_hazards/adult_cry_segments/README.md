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
