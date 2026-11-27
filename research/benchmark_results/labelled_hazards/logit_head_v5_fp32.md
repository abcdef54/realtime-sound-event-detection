# Supervised linear head on the AudioSet logits vs baseline v2 (MN04 fp32, 2 s windows, N-shots)

Training data: CochlScene **Train** only (hazard tune events mixed into Train backgrounds, 3 mixtures per event, and
Train background windows as negatives). Nothing of SINS, TUT ASC or CochlScene Val / Test is used for training, so:
  home     SINS: classes/rules from ASC dev 8 kHz, thresholds re-chosen on the first 24 h at the home (as baseline v2)
  unseen   ASC: generic thresholds from ASC dev (full band), scored on ASC eval
  cochl    CochlScene: thresholds re-chosen on CochlScene **Val** (all scenes / hospital-like), scored on Test
           (calibrating on Train would reuse the head's training negatives)

Head: 9 outputs (explosion, glass_break, scream, alarm, baby_cry, siren, fire, fireworks, dog_bark), 527 inputs; 164725 training windows; weight decay 0.01 (validation mean AP 0.510). Fire is trained but stays a bonus.

## Summary (2026-11-27)
- **Baby cry has no training positives** (FSD50K has no baby-cry label; ESC-50 crying baby is test only), so the
  head's baby-cry output is untrained (0 %). The hybrid keeps the AudioSet classes for it; every other hazard uses
  the head (higher validation AP on held-out CochlScene Train users / clips).
- **Hybrid vs baseline v2, near recall / FA per hour:** home 1/h 69 % / 0.07 vs 61 % / 0.44; home 0.5/h 61 % / 0.22
  vs 59 % / 0.07; unseen 0.5/h 79 % / 0.62 vs 75 % / 0.31; CochlScene all scenes 0.5/h 52 % / 0.75 vs 41 % / 0.66;
  hospital-like 0.5/h 69 % / 1.97 vs 66 % / 1.51.
- **The head helps** glass break (home 29 -> 62 %), scream (42 -> 57 %), explosion (67 -> 92 %), fire on ASC
  (2 -> 49 %) and siren on CochlScene; **it hurts** alarm (unseen 47 -> 3 %, hospital-like 83 -> 42 %) and fireworks
  (home 71 -> 41 %): validation chose the head for them, but the validation data (CochlScene backgrounds) differs
  from where those test events sit.
- Calibrating CochlScene on Val (21 h; hospital-like 6.5 h) instead of Train gives noisier thresholds: more false
  alarms than with Train calibration, for both the baseline and the head.

Cells: **near recall** (+20/+30 dB) / mid (+6/+10 dB) / false alarms per hour (count).

| setting | budget | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) |
|---|---|---|---|---|
| home (SINS, 24 h site calibration) | 1/h | **61%** / 23% / 0.44 (6) | **65%** / 24% / 0.59 (8) | **69%** / 28% / 0.07 (1) |
| home (SINS, 24 h site calibration) | 0.5/h | **59%** / 25% / 0.07 (1) | **57%** / 20% / 0.74 (10) | **61%** / 24% / 0.22 (3) |
| unseen site (ASC, no calibration) | 1/h | **81%** / 51% / 0.92 (3) | **80%** / 55% / 1.54 (5) | **84%** / 61% / 0.92 (3) |
| unseen site (ASC, no calibration) | 0.5/h | **75%** / 45% / 0.31 (1) | **76%** / 48% / 1.23 (4) | **79%** / 54% / 0.62 (2) |
| CochlScene all scenes (calibrated on Val) | 1/h | **52%** / 20% / 1.17 (25) | **64%** / 29% / 1.12 (24) | **68%** / 33% / 1.31 (28) |
| CochlScene all scenes (calibrated on Val) | 0.5/h | **41%** / 13% / 0.66 (14) | **49%** / 22% / 0.56 (12) | **52%** / 25% / 0.75 (16) |
| CochlScene hospital-like (calibrated on Val) | 1/h | **54%** / 27% / 1.36 (9) | **61%** / 36% / 1.51 (10) | **65%** / 40% / 2.42 (16) |
| CochlScene hospital-like (calibrated on Val) | 0.5/h | **66%** / 34% / 1.51 (10) | **64%** / 37% / 1.06 (7) | **69%** / 41% / 1.97 (13) |

## Per hazard: home (SINS, 24 h site calibration), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) |
|---|---|---|---|
| explosion | 67% (0) | 92% (0) | 92% (0) |
| glass_break | 29% (0) | 62% (2) | 62% (2) |
| scream | 42% (0) | 57% (0) | 57% (0) |
| alarm | 41% (0) | 44% (0) | 44% (0) |
| baby_cry | 82% (0) | 0% (7) | 82% (0) |
| siren | 90% (0) | 80% (0) | 80% (0) |
| fire (bonus) | 18% (1) | 0% (0) | 0% (0) |
| fireworks | 71% (0) | 41% (0) | 41% (0) |
| dog_bark | 80% (0) | 66% (1) | 66% (1) |

## Per hazard: unseen site (ASC, no calibration), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) |
|---|---|---|---|
| explosion | 42% (0) | 92% (0) | 92% (0) |
| glass_break | 82% (0) | 93% (1) | 93% (1) |
| scream | 55% (0) | 79% (0) | 79% (0) |
| alarm | 47% (0) | 3% (0) | 3% (0) |
| baby_cry | 78% (0) | 0% (2) | 78% (0) |
| siren | 87% (0) | 76% (0) | 76% (0) |
| fire (bonus) | 2% (0) | 49% (0) | 49% (0) |
| fireworks | 86% (1) | 82% (1) | 82% (1) |
| dog_bark | 81% (0) | 79% (0) | 79% (0) |

## Per hazard: CochlScene all scenes (calibrated on Val), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) |
|---|---|---|---|
| explosion | 50% (0) | 100% (1) | 100% (1) |
| glass_break | 47% (1) | 78% (6) | 78% (6) |
| scream | 31% (0) | 43% (0) | 43% (0) |
| alarm | 35% (0) | 12% (0) | 12% (0) |
| baby_cry | 82% (6) | 0% (2) | 82% (6) |
| siren | 44% (2) | 70% (3) | 70% (3) |
| fire (bonus) | 5% (4) | 1% (0) | 1% (0) |
| fireworks | 35% (1) | 19% (0) | 19% (0) |
| dog_bark | 39% (0) | 49% (0) | 49% (0) |

## Per hazard: CochlScene hospital-like (calibrated on Val), budget 0.5/h — near recall, baseline → head (false alarms)

| hazard | baseline v2 (AudioSet classes) | linear head on AudioSet logits | hybrid (source per hazard chosen on validation) |
|---|---|---|---|
| explosion | 100% (1) | 100% (0) | 100% (0) |
| glass_break | 72% (0) | 82% (3) | 82% (3) |
| scream | 63% (1) | 77% (0) | 77% (0) |
| alarm | 83% (0) | 42% (0) | 42% (0) |
| baby_cry | 92% (7) | 0% (1) | 92% (7) |
| siren | 72% (0) | 89% (2) | 89% (2) |
| fire (bonus) | 4% (0) | 2% (0) | 2% (0) |
| fireworks | 40% (1) | 22% (0) | 22% (0) |
| dog_bark | 68% (0) | 69% (1) | 69% (1) |
