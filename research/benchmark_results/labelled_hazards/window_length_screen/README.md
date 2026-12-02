# Window length screen (FP32, GPU): 2 s vs 4 s vs 5 s

Produced by `scripts/window_length_screen.py` (2026-12-01, user request). MN04 FP32 features (pooled blocks + the
19 direct AudioSet logits: the FP32 counterpart of the Strix int8 features), per window length the same recipe: a
7-hazard head, an adult crying head (+ the 4 AudioSet crying logits, one window, no extra context), k-of-n rules chosen
per length on the held-out mixtures, Strix 3.1 fallback, hop 1 s. Several false-alarm budgets; no length is chosen
here. CochlScene Test not used. Real life: the user's labelled recordings, events detected within 5 s, right hazard
(alarm / siren and scream / adult crying swaps when both >= 0.9) or any hazard. These are FP32 numbers: the chosen
length is then exported to int8 and checked again.

| Window | FA per hazard per day | SINS test 8 hazards loud / mid | SINS test adult crying loud / mid | SINS FA, 9 hazards (13.6 h) | Held-out 9 hazards loud / mid | Val FA, 9 hazards (6.5 h) | Real life hospital: right / any | Real life home: right / any |
|---|---|---|---|---|---|---|---|---|
| 2 s | 1 | 77.9% / 35.2% | 53% / 17% | 7 | 67.7% / 37.9% | 6 | 108 / 122 (of 223) | 146 / 164 |
| 2 s | 2 | 81.8% / 41.9% | 58% / 17% | 12 | 72.9% / 44.1% | 12 | 117 / 135 (of 223) | 153 / 173 |
| 2 s | 4 | 84.7% / 47.8% | 72% / 31% | 24 | 81.0% / 51.0% | 20 | 130 / 154 (of 223) | 162 / 182 |
| 2 s | 8 | 88.8% / 53.4% | 75% / 50% | 46 | 86.5% / 58.4% | 39 | 150 / 170 (of 223) | 171 / 195 |
| 4 s | 1 | 74.8% / 33.4% | 53% / 25% | 12 | 69.8% / 39.1% | 8 | 92 / 114 (of 223) | 145 / 167 |
| 4 s | 2 | 79.8% / 40.3% | 56% / 25% | 21 | 75.4% / 45.4% | 14 | 108 / 130 (of 223) | 151 / 176 |
| 4 s | 4 | 82.9% / 45.8% | 64% / 28% | 27 | 80.0% / 54.1% | 21 | 119 / 143 (of 223) | 159 / 181 |
| 4 s | 8 | 87.5% / 52.4% | 67% / 33% | 44 | 84.7% / 60.4% | 37 | 138 / 169 (of 223) | 167 / 195 |
| 5 s | 1 | 78.7% / 37.4% | 53% / 19% | 12 | 71.5% / 44.7% | 3 | 81 / 97 (of 223) | 140 / 164 |
| 5 s | 2 | 81.2% / 41.4% | 56% / 22% | 21 | 75.0% / 48.6% | 6 | 98 / 114 (of 223) | 147 / 170 |
| 5 s | 4 | 86.4% / 47.7% | 61% / 25% | 38 | 80.5% / 55.6% | 11 | 114 / 134 (of 223) | 159 / 182 |
| 5 s | 8 | 89.6% / 54.8% | 61% / 25% | 58 | 85.2% / 62.9% | 30 | 127 / 151 (of 223) | 165 / 189 |

Rules chosen per length: 2 s: explosion 2/3, glass_break 1/1, scream 2/2, alarm 3/4, baby_cry 1/1, siren 3/4, fireworks 2/2, dog_bark 2/3, adult_cry 2/3; 4 s: explosion 2/2, glass_break 1/1, scream 2/2, alarm 3/4, baby_cry 1/1, siren 1/1, fireworks 2/3, dog_bark 2/2, adult_cry 2/3; 5 s: explosion 2/2, glass_break 2/3, scream 1/1, alarm 3/4, baby_cry 1/1, siren 3/4, fireworks 2/3, dog_bark 2/3, adult_cry 2/3.

Per hazard at 1 false alarm per hazard per day, loud: SINS test · held-out · real life within 5 s, right hazard (hospital)

| Window | explosion | glass_break | scream | alarm | baby_cry | siren | fireworks | dog_bark | adult_cry |
|---|---|---|---|---|---|---|---|---|---|
| 2 s | 92% · 74% · 25/38 | 66% · 70% · 3/44 | 76% · 63% · 22/42 | 71% · 79% · 5/6 | 85% · nan% · 9/13 | 87% · 100% · 14/16 | 76% · 47% · 2/2 | 88% · 83% · 5/6 | 53% · 69% · 23/56 |
| 4 s | 100% · 83% · 26/38 | 61% · 72% · 5/44 | 75% · 84% · 16/42 | 88% · 68% · 5/6 | 80% · nan% · 10/13 | 77% · 60% · 15/16 | 71% · 61% · 2/2 | 86% · 83% · 5/6 | 53% · 47% · 8/56 |
| 5 s | 100% · 79% · 26/38 | 69% · 81% · 4/44 | 86% · 79% · 10/42 | 85% · 75% · 5/6 | 82% · nan% · 9/13 | 67% · 100% · 8/16 | 74% · 59% · 2/2 | 88% · 84% · 6/6 | 53% · 51% · 11/56 |
