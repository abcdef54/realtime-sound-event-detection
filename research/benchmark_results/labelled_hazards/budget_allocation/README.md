# Strix 3.1 at other false-alarm budgets and splits

Produced by `scripts/budget_allocation_experiment.py` (2026-12-01, user request). The Strix 3.1 heads, rules and fallback
are unchanged; only the per-hazard false-alarm budgets (and so the thresholds) change. The frozen systems use 0.0625
per hour for each hazard, a level chosen by Claude when baseline v2 was frozen (2026-11-27), not by the user. No
configuration is chosen here. CochlScene Test is not used.

- Home: SINS test (13.6 h), thresholds from SINS 24 h; recall of the 8 hazards and of adult crying (loud / mid);
  false alarms of the 9 hazards (count, per hour).
- Held-out: mixtures of the CochlScene user / event-clip hold-out, heads refitted without them, thresholds of the five
  calibration-user draws (mean), pooled over the events of the 9 hazards. A2's split was chosen on these numbers, so
  A2's held-out figure is optimistic; judge A2 on SINS test, Val and real life.
- Val: false alarms of the 9 hazards on CochlScene Val hospital-like (6.5 h), final heads, median of the draws.
- Real life: the user's labelled recordings (8 hazards labelled), labelled
  hazard events detected within 5 s ; alerts that start on no hazard label (film / TV audio full of emotional speech and music).

| Configuration | Total budget (per h) | Home 8 hazards loud / mid | Home adult crying loud / mid | Home FA, 9 hazards (per h) | Held-out 9 hazards loud / mid | Val FA, 9 hazards (per h) | Real life hospital: within 5 s ; off-label alerts | Real life home |
|---|---|---|---|---|---|---|---|---|
| C: current (0.0625 each) | 0.56 | 79.8% / 40.5% | 64% / 28% | 6 (0.44) | 64.9% / 43.7% | 8 (1.23) | 39/81 ; 32 | 50/81 ; 67 |
| A1: same total, crying 0.16 | 0.56 | 79.8% / 40.5% | 64% / 31% | 7 (0.52) | 66.0% / 44.4% | 8 (1.23) | 40/81 ; 36 | 52/81 ; 72 |
| A2: same total, split for held-out recall | 0.56 | 81.2% / 42.0% | 64% / 28% | 7 (0.52) | 71.4% / 48.2% | 9 (1.39) | 39/81 ; 37 | 50/81 ; 68 |
| B1: 1 per hour, even | 1.00 | 84.7% / 46.0% | 64% / 28% | 13 (0.96) | 72.8% / 49.5% | 10 (1.54) | 39/81 ; 41 | 53/81 ; 77 |
| B2: 2 per hour, even | 2.00 | 88.5% / 54.4% | 69% / 36% | 27 (1.99) | 79.6% / 57.5% | 23 (3.55) | 48/81 ; 61 | 59/81 ; 96 |
| B3: 3 per hour, even | 3.00 | 88.9% / 56.4% | 69% / 39% | 36 (2.65) | 80.8% / 60.9% | 33 (5.09) | 49/81 ; 68 | 61/81 ; 111 |

Budget per hazard (false alarms per hour):

| Configuration | explosion | glass_break | scream | alarm | baby_cry | siren | fireworks | dog_bark | adult_cry |
|---|---|---|---|---|---|---|---|---|---|
| C: current (0.0625 each) | 0.062 | 0.062 | 0.062 | 0.062 | 0.062 | 0.062 | 0.062 | 0.062 | 0.062 |
| A1: same total, crying 0.16 | 0.050 | 0.050 | 0.050 | 0.050 | 0.050 | 0.050 | 0.050 | 0.050 | 0.162 |
| A2: same total, split for held-out recall | 0.047 | 0.047 | 0.047 | 0.047 | 0.094 | 0.047 | 0.094 | 0.094 | 0.047 |
| B1: 1 per hour, even | 0.111 | 0.111 | 0.111 | 0.111 | 0.111 | 0.111 | 0.111 | 0.111 | 0.111 |
| B2: 2 per hour, even | 0.222 | 0.222 | 0.222 | 0.222 | 0.222 | 0.222 | 0.222 | 0.222 | 0.222 |
| B3: 3 per hour, even | 0.333 | 0.333 | 0.333 | 0.333 | 0.333 | 0.333 | 0.333 | 0.333 | 0.333 |

Per hazard: held-out recall loud/mid · real-life events detected within 5 s (hospital-like thresholds):

| Configuration | explosion | glass_break | scream | alarm | baby_cry | siren | fireworks | dog_bark | adult_cry |
|---|---|---|---|---|---|---|---|---|---|
| C: current (0.0625 each) | 64%/15% · 2/3 | 79%/45% · 0/1 | 76%/56% · 11/21 | 69%/50% · 4/5 | 55%/48% · 0/1 | 100%/100% · 8/10 | 49%/14% | 68%/37% · 3/3 | 66%/42% · 11/37 |
| A1: same total, crying 0.16 | 64%/15% · 2/3 | 79%/45% · 0/1 | 76%/56% · 11/21 | 69%/50% · 4/5 | 55%/48% · 0/1 | 100%/100% · 8/10 | 49%/14% | 68%/37% · 3/3 | 73%/48% · 12/37 |
| A2: same total, split for held-out recall | 64%/15% · 2/3 | 79%/45% · 0/1 | 76%/56% · 11/21 | 69%/50% · 4/5 | 70%/57% · 0/1 | 100%/100% · 8/10 | 59%/24% | 84%/41% · 3/3 | 66%/42% · 11/37 |
| B1: 1 per hour, even | 67%/15% · 2/3 | 80%/47% · 0/1 | 78%/61% · 11/21 | 79%/50% · 4/5 | 70%/57% · 0/1 | 100%/100% · 8/10 | 59%/24% | 84%/41% · 3/3 | 69%/44% · 11/37 |
| B2: 2 per hour, even | 74%/15% · 3/3 | 84%/52% · 0/1 | 82%/67% · 14/21 | 79%/50% · 4/5 | 82%/67% · 0/1 | 100%/100% · 9/10 | 62%/30% | 88%/52% · 3/3 | 81%/54% · 15/37 |
| B3: 3 per hour, even | 75%/16% · 3/3 | 86%/57% · 0/1 | 85%/70% · 14/21 | 79%/50% · 4/5 | 82%/70% · 0/1 | 100%/100% · 9/10 | 63%/35% | 91%/56% · 3/3 | 81%/58% · 16/37 |

Held-out events per hazard (loud, mid, 0 dB): explosion 42/26/17, glass_break 98/85/48, scream 82/127/0, alarm 19/14/7, baby_cry 138/281/127, siren 2/7/1, fireworks 85/71/42, dog_bark 77/52/38, adult_cry 94/81/39.
Noise: false-alarm counts are small; differences of 2 to 3 are within chance.
