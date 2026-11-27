# Step (b): heads on the backbone embeddings (MN04 fp32, 2 s windows, N-shots)

Heads (all trained on CochlScene Train only, as in scripts/logit_head_experiment.py; 20 % of users / event clips held
out for the weight decay): linear on the AudioSet logits (detector v3's head, retrained here), linear and MLP-128 on
`blocks` (pooled outputs of blocks 5/11/13/15, 192-d), linear on `clf1` (384-d), linear on blocks + logits.
Each head is used in two ways: for the three hazards the AudioSet classes are weak on (glass break, scream, fire;
detector v3's rule), and for every hazard with training positives (baby cry keeps its AudioSet classes).
Evaluation: SINS home (24 h site calibration), unseen ASC sites, CochlScene calibrated on Val, tested on Test.

## Summary (2026-11-27)
- **Best for the use case (site-calibrated home): linear head on blocks + AudioSet logits, used for glass break,
  scream and fire** (6.5k parameters): 75 % of near events with 2 false alarms in 13.6 h, vs 69 % / 2 for detector
  v3 (head on logits) and 59 % / 1 for baseline v2. At home: scream 57 -> 79 %, glass break 62 -> 67 %.
  Unseen ASC 84 % / 0.92 FA/h; CochlScene hospital-like 72 % / 1.82 (v3: 71 % / 1.82).
- Linear on blocks alone (1.7k parameters) gives **no false alarm at home** (70 %); MLP-128 on blocks reaches 74 %
  at home but more false alarms on CochlScene hospital-like (3.0/h; glass break 8).
- Using the head for every hazard (baby cry excepted) helps CochlScene (all scenes up to 63 %) but hurts the home
  (alarm and fireworks fall), as with the logits head.
- Ten variants were compared on these same sets, so the best numbers are optimistic; CochlScene Test has been looked
  at many times. A fresh dataset is needed to confirm the choice.

Budget 0.5 false alarms/h. Cells: **near recall** (+20/+30 dB) / mid (+6/+10 dB) / false alarms per hour (count). Main recall excludes fire (bonus); fire's false alarms are counted.

| detector | validation mean AP | parameters | SINS home, 24 h site calibration | unseen site (ASC) | CochlScene all scenes (Val-calibrated) | CochlScene hospital-like (Val-calibrated) |
|---|---|---|---|---|---|---|
| baseline v2 | — | — | **59%** / 25% / 0.07 (1) | **75%** / 45% / 0.31 (1) | **41%** / 13% / 0.66 (14) | **66%** / 34% / 1.51 (10) |
| linear on logits — 3 weak hazards | 0.510 | 4752 | **69%** / 31% / 0.15 (2) | **83%** / 57% / 0.62 (2) | **50%** / 20% / 0.70 (15) | **71%** / 43% / 1.82 (12) |
| linear on logits — all but baby cry | 0.510 | 4752 | **61%** / 24% / 0.22 (3) | **79%** / 54% / 0.62 (2) | **52%** / 25% / 0.75 (16) | **69%** / 41% / 1.97 (13) |
| linear on blocks — 3 weak hazards | 0.553 | 1737 | **70%** / 34% / 0.00 (0) | **83%** / 58% / 0.62 (2) | **48%** / 22% / 0.52 (11) | **65%** / 38% / 1.36 (9) |
| linear on blocks — all but baby cry | 0.553 | 1737 | **69%** / 33% / 0.00 (0) | **81%** / 61% / 0.31 (1) | **60%** / 29% / 1.12 (24) | **77%** / 44% / 1.66 (11) |
| MLP-128 on blocks — 3 weak hazards | 0.592 | 25865 | **74%** / 38% / 0.22 (3) | **84%** / 57% / 0.62 (2) | **59%** / 34% / 0.75 (16) | **75%** / 49% / 3.03 (20) |
| MLP-128 on blocks — all but baby cry | 0.592 | 25865 | **71%** / 34% / 0.66 (9) | **72%** / 44% / 0.31 (1) | **58%** / 38% / 1.08 (23) | **88%** / 55% / 3.48 (23) |
| linear on clf1 — 3 weak hazards | 0.529 | 3465 | **72%** / 37% / 0.07 (1) | **82%** / 55% / 0.31 (1) | **50%** / 21% / 0.47 (10) | **70%** / 46% / 2.57 (17) |
| linear on clf1 — all but baby cry | 0.529 | 3465 | **47%** / 24% / 0.07 (1) | **77%** / 45% / 0.00 (0) | **57%** / 26% / 0.75 (16) | **75%** / 43% / 3.33 (22) |
| linear on blocks+logits — 3 weak hazards | 0.593 | 6480 | **75%** / 38% / 0.15 (2) | **84%** / 61% / 0.92 (3) | **49%** / 20% / 0.70 (15) | **72%** / 47% / 1.82 (12) |
| linear on blocks+logits — all but baby cry | 0.593 | 6480 | **73%** / 39% / 0.22 (3) | **83%** / 63% / 0.62 (2) | **63%** / 30% / 1.17 (25) | **74%** / 51% / 2.12 (14) |

## Per hazard, near recall (false alarms): SINS home, 24 h site calibration

| hazard | baseline v2 | linear on logits — 3 weak hazards | linear on logits — all but baby cry | linear on blocks — 3 weak hazards | linear on blocks — all but baby cry | MLP-128 on blocks — 3 weak hazards | MLP-128 on blocks — all but baby cry | linear on clf1 — 3 weak hazards | linear on clf1 — all but baby cry | linear on blocks+logits — 3 weak hazards | linear on blocks+logits — all but baby cry |
|---|---|---|---|---|---|---|---|---|---|---|---|
| explosion | 67% (0) | 67% (0) | 92% (0) | 67% (0) | 33% (0) | 67% (0) | 75% (4) | 67% (0) | 92% (0) | 67% (0) | 83% (1) |
| glass_break | 29% (0) | 62% (2) | 62% (2) | 53% (0) | 53% (0) | 58% (0) | 58% (0) | 51% (0) | 51% (0) | 67% (2) | 67% (2) |
| scream | 42% (0) | 57% (0) | 57% (0) | 69% (0) | 69% (0) | 85% (3) | 85% (3) | 84% (1) | 84% (1) | 79% (0) | 79% (0) |
| alarm | 41% (0) | 41% (0) | 44% (0) | 41% (0) | 26% (0) | 41% (0) | 32% (0) | 41% (0) | 50% (0) | 41% (0) | 56% (0) |
| baby_cry | 82% (0) | 82% (0) | 82% (0) | 82% (0) | 82% (0) | 82% (0) | 82% (0) | 82% (0) | 82% (0) | 82% (0) | 82% (0) |
| siren | 90% (0) | 90% (0) | 80% (0) | 90% (0) | 91% (0) | 90% (0) | 78% (0) | 90% (0) | 52% (0) | 90% (0) | 84% (0) |
| fire (bonus) | 18% (1) | 0% (0) | 0% (0) | 1% (0) | 1% (0) | 0% (0) | 0% (0) | 30% (0) | 30% (0) | 1% (0) | 1% (0) |
| fireworks | 71% (0) | 71% (0) | 41% (0) | 71% (0) | 64% (0) | 71% (0) | 51% (2) | 71% (0) | 7% (0) | 71% (0) | 45% (0) |
| dog_bark | 80% (0) | 80% (0) | 66% (1) | 80% (0) | 86% (0) | 80% (0) | 90% (0) | 80% (0) | 22% (0) | 80% (0) | 94% (0) |

## Per hazard, near recall (false alarms): unseen site (ASC)

| hazard | baseline v2 | linear on logits — 3 weak hazards | linear on logits — all but baby cry | linear on blocks — 3 weak hazards | linear on blocks — all but baby cry | MLP-128 on blocks — 3 weak hazards | MLP-128 on blocks — all but baby cry | linear on clf1 — 3 weak hazards | linear on clf1 — all but baby cry | linear on blocks+logits — 3 weak hazards | linear on blocks+logits — all but baby cry |
|---|---|---|---|---|---|---|---|---|---|---|---|
| explosion | 42% (0) | 42% (0) | 92% (0) | 42% (0) | 42% (0) | 42% (0) | 42% (0) | 42% (0) | 83% (0) | 42% (0) | 67% (0) |
| glass_break | 82% (0) | 93% (1) | 93% (1) | 96% (1) | 96% (1) | 91% (0) | 91% (0) | 87% (0) | 87% (0) | 94% (0) | 94% (0) |
| scream | 55% (0) | 79% (0) | 79% (0) | 79% (0) | 79% (0) | 88% (1) | 88% (1) | 82% (0) | 82% (0) | 87% (2) | 87% (2) |
| alarm | 47% (0) | 47% (0) | 3% (0) | 47% (0) | 18% (0) | 47% (0) | 44% (0) | 47% (0) | 50% (0) | 47% (0) | 29% (0) |
| baby_cry | 78% (0) | 78% (0) | 78% (0) | 78% (0) | 78% (0) | 78% (0) | 78% (0) | 78% (0) | 78% (0) | 78% (0) | 78% (0) |
| siren | 87% (0) | 87% (0) | 76% (0) | 87% (0) | 90% (0) | 87% (0) | 33% (0) | 87% (0) | 54% (0) | 87% (0) | 85% (0) |
| fire (bonus) | 2% (0) | 49% (0) | 49% (0) | 18% (0) | 18% (0) | 0% (0) | 0% (0) | 72% (0) | 72% (0) | 44% (0) | 44% (0) |
| fireworks | 86% (1) | 86% (1) | 82% (1) | 86% (1) | 68% (0) | 86% (1) | 64% (0) | 86% (1) | 86% (0) | 86% (1) | 75% (0) |
| dog_bark | 81% (0) | 81% (0) | 79% (0) | 81% (0) | 91% (0) | 81% (0) | 68% (0) | 81% (0) | 72% (0) | 81% (0) | 88% (0) |

## Per hazard, near recall (false alarms): CochlScene all scenes (Val-calibrated)

| hazard | baseline v2 | linear on logits — 3 weak hazards | linear on logits — all but baby cry | linear on blocks — 3 weak hazards | linear on blocks — all but baby cry | MLP-128 on blocks — 3 weak hazards | MLP-128 on blocks — all but baby cry | linear on clf1 — 3 weak hazards | linear on clf1 — all but baby cry | linear on blocks+logits — 3 weak hazards | linear on blocks+logits — all but baby cry |
|---|---|---|---|---|---|---|---|---|---|---|---|
| explosion | 50% (0) | 50% (0) | 100% (1) | 50% (0) | 83% (2) | 50% (0) | 83% (2) | 50% (0) | 92% (0) | 50% (0) | 92% (0) |
| glass_break | 47% (1) | 78% (6) | 78% (6) | 57% (0) | 57% (0) | 76% (3) | 76% (3) | 74% (1) | 74% (1) | 81% (6) | 81% (6) |
| scream | 31% (0) | 43% (0) | 43% (0) | 56% (0) | 56% (0) | 84% (3) | 84% (3) | 45% (0) | 45% (0) | 35% (0) | 35% (0) |
| alarm | 35% (0) | 35% (0) | 12% (0) | 35% (0) | 76% (4) | 35% (0) | 68% (4) | 35% (0) | 18% (0) | 35% (0) | 74% (3) |
| baby_cry | 82% (6) | 82% (6) | 82% (6) | 82% (6) | 82% (6) | 82% (6) | 82% (6) | 82% (6) | 82% (6) | 82% (6) | 82% (6) |
| siren | 44% (2) | 44% (2) | 70% (3) | 44% (2) | 73% (5) | 44% (2) | 61% (4) | 44% (2) | 91% (9) | 44% (2) | 84% (6) |
| fire (bonus) | 5% (4) | 1% (0) | 1% (0) | 36% (2) | 36% (2) | 35% (1) | 35% (1) | 12% (0) | 12% (0) | 8% (0) | 8% (0) |
| fireworks | 35% (1) | 35% (1) | 19% (0) | 35% (1) | 73% (5) | 35% (1) | 56% (0) | 35% (1) | 49% (0) | 35% (1) | 73% (4) |
| dog_bark | 39% (0) | 39% (0) | 49% (0) | 39% (0) | 41% (0) | 39% (0) | 0% (0) | 39% (0) | 38% (0) | 39% (0) | 44% (0) |

## Per hazard, near recall (false alarms): CochlScene hospital-like (Val-calibrated)

| hazard | baseline v2 | linear on logits — 3 weak hazards | linear on logits — all but baby cry | linear on blocks — 3 weak hazards | linear on blocks — all but baby cry | MLP-128 on blocks — 3 weak hazards | MLP-128 on blocks — all but baby cry | linear on clf1 — 3 weak hazards | linear on clf1 — all but baby cry | linear on blocks+logits — 3 weak hazards | linear on blocks+logits — all but baby cry |
|---|---|---|---|---|---|---|---|---|---|---|---|
| explosion | 100% (1) | 100% (1) | 100% (0) | 100% (1) | 100% (0) | 100% (1) | 100% (3) | 100% (1) | 100% (0) | 100% (1) | 75% (0) |
| glass_break | 72% (0) | 82% (3) | 82% (3) | 61% (0) | 61% (0) | 93% (8) | 93% (8) | 75% (3) | 75% (3) | 85% (2) | 85% (2) |
| scream | 63% (1) | 77% (0) | 77% (0) | 72% (0) | 72% (0) | 81% (3) | 81% (3) | 82% (5) | 82% (5) | 76% (1) | 76% (1) |
| alarm | 83% (0) | 83% (0) | 42% (0) | 83% (0) | 100% (0) | 83% (0) | 83% (0) | 83% (0) | 42% (1) | 83% (0) | 100% (1) |
| baby_cry | 92% (7) | 92% (7) | 92% (7) | 92% (7) | 92% (7) | 92% (7) | 92% (7) | 92% (7) | 92% (7) | 92% (7) | 92% (7) |
| siren | 72% (0) | 72% (0) | 89% (2) | 72% (0) | 89% (0) | 72% (0) | 81% (0) | 72% (0) | 89% (4) | 72% (0) | 92% (3) |
| fire (bonus) | 4% (0) | 2% (0) | 2% (0) | 5% (0) | 5% (0) | 0% (0) | 0% (0) | 0% (0) | 0% (0) | 4% (0) | 4% (0) |
| fireworks | 40% (1) | 40% (1) | 22% (0) | 40% (1) | 79% (3) | 40% (1) | 79% (1) | 40% (1) | 51% (0) | 40% (1) | 26% (0) |
| dog_bark | 68% (0) | 68% (0) | 69% (1) | 68% (0) | 85% (1) | 68% (0) | 100% (1) | 68% (0) | 83% (2) | 68% (0) | 83% (0) |
