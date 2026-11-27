# Supervised linear head on the AudioSet logits vs baseline v2 (MN04 fp32, 2 s windows, N-shots)

Training data: CochlScene **Train** only (hazard tune events mixed into Train backgrounds, 3 mixtures per event, and
Train background windows as negatives). Nothing of SINS, TUT ASC or CochlScene Val / Test is used for training, so:
  home     SINS: classes/rules from ASC dev 8 kHz, thresholds re-chosen on the first 24 h at the home (as baseline v2)
  unseen   ASC: generic thresholds from ASC dev (full band), scored on ASC eval
  cochl    CochlScene: thresholds re-chosen on CochlScene **Val** (all scenes / hospital-like), scored on Test
           (calibrating on Train would reuse the head's training negatives)

Head: 9 outputs (explosion, glass_break, scream, alarm, baby_cry, siren, fire, fireworks, dog_bark), 527 inputs; 164725 training windows; weight decay 0.01 (validation mean AP 0.510). Fire is trained but stays a bonus.

Cells: **near recall** (+20/+30 dB) / mid (+6/+10 dB) / false alarms per hour (count).

| setting | budget | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) | head only for glass_break, scream, fire |
|---|---|---|---|---|---|
| home (SINS, 24 h site calibration) | 1/h | **61%** / 23% / 0.44 (6) | **65%** / 24% / 0.59 (8) | **69%** / 28% / 0.07 (1) | **71%** / 28% / 0.37 (5) |
| home (SINS, 24 h site calibration) | 0.5/h | **59%** / 25% / 0.07 (1) | **57%** / 20% / 0.74 (10) | **61%** / 24% / 0.22 (3) | **69%** / 31% / 0.15 (2) |
| unseen site (ASC, no calibration) | 1/h | **81%** / 51% / 0.92 (3) | **80%** / 55% / 1.54 (5) | **84%** / 61% / 0.92 (3) | **85%** / 60% / 0.92 (3) |
| unseen site (ASC, no calibration) | 0.5/h | **75%** / 45% / 0.31 (1) | **76%** / 48% / 1.23 (4) | **79%** / 54% / 0.62 (2) | **83%** / 57% / 0.62 (2) |
| CochlScene all scenes (calibrated on Val) | 1/h | **52%** / 20% / 1.17 (25) | **64%** / 29% / 1.12 (24) | **68%** / 33% / 1.31 (28) | **59%** / 26% / 0.94 (20) |
| CochlScene all scenes (calibrated on Val) | 0.5/h | **41%** / 13% / 0.66 (14) | **49%** / 22% / 0.56 (12) | **52%** / 25% / 0.75 (16) | **50%** / 20% / 0.70 (15) |
| CochlScene hospital-like (calibrated on Val) | 1/h | **54%** / 27% / 1.36 (9) | **61%** / 36% / 1.51 (10) | **65%** / 40% / 2.42 (16) | **64%** / 38% / 1.82 (12) |
| CochlScene hospital-like (calibrated on Val) | 0.5/h | **66%** / 34% / 1.51 (10) | **64%** / 37% / 1.06 (7) | **69%** / 41% / 1.97 (13) | **71%** / 43% / 1.82 (12) |

## Per hazard: home (SINS, 24 h site calibration), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) | head only for glass_break, scream, fire |
|---|---|---|---|---|
| explosion | 67% (0) | 92% (0) | 92% (0) | 67% (0) |
| glass_break | 29% (0) | 62% (2) | 62% (2) | 62% (2) |
| scream | 42% (0) | 57% (0) | 57% (0) | 57% (0) |
| alarm | 41% (0) | 44% (0) | 44% (0) | 41% (0) |
| baby_cry | 82% (0) | 0% (7) | 82% (0) | 82% (0) |
| siren | 90% (0) | 80% (0) | 80% (0) | 90% (0) |
| fire (bonus) | 18% (1) | 0% (0) | 0% (0) | 0% (0) |
| fireworks | 71% (0) | 41% (0) | 41% (0) | 71% (0) |
| dog_bark | 80% (0) | 66% (1) | 66% (1) | 80% (0) |

## Per hazard: unseen site (ASC, no calibration), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) | head only for glass_break, scream, fire |
|---|---|---|---|---|
| explosion | 42% (0) | 92% (0) | 92% (0) | 42% (0) |
| glass_break | 82% (0) | 93% (1) | 93% (1) | 93% (1) |
| scream | 55% (0) | 79% (0) | 79% (0) | 79% (0) |
| alarm | 47% (0) | 3% (0) | 3% (0) | 47% (0) |
| baby_cry | 78% (0) | 0% (2) | 78% (0) | 78% (0) |
| siren | 87% (0) | 76% (0) | 76% (0) | 87% (0) |
| fire (bonus) | 2% (0) | 49% (0) | 49% (0) | 49% (0) |
| fireworks | 86% (1) | 82% (1) | 82% (1) | 86% (1) |
| dog_bark | 81% (0) | 79% (0) | 79% (0) | 81% (0) |

## Per hazard: CochlScene all scenes (calibrated on Val), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) | head only for glass_break, scream, fire |
|---|---|---|---|---|
| explosion | 50% (0) | 100% (1) | 100% (1) | 50% (0) |
| glass_break | 47% (1) | 78% (6) | 78% (6) | 78% (6) |
| scream | 31% (0) | 43% (0) | 43% (0) | 43% (0) |
| alarm | 35% (0) | 12% (0) | 12% (0) | 35% (0) |
| baby_cry | 82% (6) | 0% (2) | 82% (6) | 82% (6) |
| siren | 44% (2) | 70% (3) | 70% (3) | 44% (2) |
| fire (bonus) | 5% (4) | 1% (0) | 1% (0) | 1% (0) |
| fireworks | 35% (1) | 19% (0) | 19% (0) | 35% (1) |
| dog_bark | 39% (0) | 49% (0) | 49% (0) | 39% (0) |

## Per hazard: CochlScene hospital-like (calibrated on Val), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) | head only for glass_break, scream, fire |
|---|---|---|---|---|
| explosion | 100% (1) | 100% (0) | 100% (0) | 100% (1) |
| glass_break | 72% (0) | 82% (3) | 82% (3) | 82% (3) |
| scream | 63% (1) | 77% (0) | 77% (0) | 77% (0) |
| alarm | 83% (0) | 42% (0) | 42% (0) | 83% (0) |
| baby_cry | 92% (7) | 0% (1) | 92% (7) | 92% (7) |
| siren | 72% (0) | 89% (2) | 89% (2) | 72% (0) |
| fire (bonus) | 4% (0) | 2% (0) | 2% (0) | 2% (0) |
| fireworks | 40% (1) | 22% (0) | 22% (0) | 40% (1) |
| dog_bark | 68% (0) | 69% (1) | 69% (1) | 68% (0) |
