# Branch A: labelled hazards from the AudioSet head (MN04 fp32 (PyTorch))

## How to read this report
**Where the device is installed** (two situations):
- **Unseen site** (TUT ASC: streets, offices, cafes, home...): one generic threshold set, chosen on other places;
  no calibration at the site. Full band.
- **Home with 24 h calibration** (SINS, a real home recorded for days; 8 kHz): the device listens for its first
  24 h, then re-chooses its thresholds. Closest to a fixed install in a hospital room.

**How loud the hazard is**, as the event-to-background ratio (EBR) in dB, chosen by ear:
- 0 dB "the neighbour's dog": reference only (a miss is acceptable), except baby cry;
- +6 dB "a dog in the back yard while watching TV", +10 dB, +20 / +30 dB "4-5 m away": an alert is required.

**Main number** = recall over the levels where an alert is required. False alarms are counted on long recordings
of ordinary sound (no hazards) at the same place: per hour and as a count (episodes).

## Summary (2026-11-27)
Model MN04 **fp32** (int8 not yet run with this mixing; earlier int8 cost about 2-3 recall points). Mixing: DC
removed, levels in perceived loudness (BS.1770, loudest 0.4 s of the event), gunshot disabled, 10 hazards.
- **Unseen site, 3/h:** 60.8 % recall at 1.54 FA/h (5 s); 61.6 % at 3.38 FA/h (3 s).
- **Home with 24 h calibration, 1/h:** 34.6 % at 1.18 FA/h (5 s); 32.5 % at 1.03 FA/h (3 s).
  Without calibration the home recall is about the same (33.7 %) but with 3.09 FA/h: calibration mainly cuts
  false alarms (42 -> 16 in 13.6 h).
- **Recall grows with loudness:** unseen site 44 % at +6 dB to 76 % at +30 dB; home 16 % at +6 dB to 60 % at +30 dB.
- **Per hazard at home (5 s):** siren 92 %, explosion 71 % (few clips), alarm 49 %, dog bark 52 %, baby cry 44 %,
  fireworks 34 %; weak: glass break 23 %, scream 19 %, fire 19 %, shout/yell 2 %.

## 1. Main results

| situation | 5 s: recall / FA per hour (count) | 3 s: recall / FA per hour (count) |
|---|---|---|
| unseen site, budget 3/h | **60.8%** / 1.54 (5) | **61.6%** / 3.38 (11) |
| unseen site, budget 1/h | **48.8%** / 0.92 (3) | **47.4%** / 0.62 (2) |
| home, 24 h calibration, budget 1/h | **34.6%** / 1.18 (16) | **32.5%** / 1.03 (14) |
| home, 24 h calibration, budget 0.5/h | **31.4%** / 1.03 (14) | **29.4%** / 0.59 (8) |
| home, higher of generic and site thresholds, 1/h | **25.7%** / 0.44 (6) | **26.3%** / 0.44 (6) |
| home, no calibration (generic 8 kHz thresholds), 1/h | **33.7%** / 3.09 (42) | **33.1%** / 1.69 (23) |

## 2. Recall per level, 5 s windows

| situation | +0 dB | +6 dB | +10 dB | +12 dB (scream only) | +20 dB | +30 dB |
|---|---|---|---|---|---|---|
| unseen site, budget 3/h | 29% | 44% | 56% | 64% | 70% | 76% |
| unseen site, budget 1/h | 21% | 29% | 41% | 56% | 58% | 70% |
| home, 24 h calibration, budget 1/h | 10% | 16% | 23% | 8% | 48% | 60% |
| home, 24 h calibration, budget 0.5/h | 9% | 14% | 19% | 8% | 42% | 57% |

## 2. Recall per level, 3 s windows

| situation | +0 dB | +6 dB | +10 dB | +12 dB (scream only) | +20 dB | +30 dB |
|---|---|---|---|---|---|---|
| unseen site, budget 3/h | 32% | 47% | 56% | 57% | 71% | 75% |
| unseen site, budget 1/h | 20% | 30% | 39% | 47% | 57% | 67% |
| home, 24 h calibration, budget 1/h | 10% | 16% | 22% | 27% | 42% | 55% |
| home, 24 h calibration, budget 0.5/h | 8% | 14% | 19% | 24% | 37% | 52% |

## 3. Per hazard, 5 s windows (unseen site at 3/h, home with 24 h calibration at 1/h)

Main recall over the levels from 'alert from'; then home recall per level (— = level not used for that hazard).

| hazard | alert from | unseen: recall | unseen: delay | unseen: FA | home: recall | home: FA | home +0 dB | home +6 dB | home +10 dB | home +12 dB | home +20 dB | home +30 dB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| explosion | +6 dB | 71% | 2.4 s | 0 | 71% | 0 | 0% | 33% | 50% | — | 100% | 100% |
| glass_break | +6 dB | 80% | 2.3 s | 4 | 23% | 2 | 0% | 4% | 9% | — | 34% | 46% |
| scream | +6 dB | 68% | 2.6 s | 0 | 19% | 0 | — | 5% | 10% | 8% | 25% | 47% |
| alarm | +6 dB | 44% | 4.0 s | 0 | 49% | 2 | 18% | 18% | 41% | — | 53% | 82% |
| baby_cry | +0 dB | 63% | 5.9 s | 0 | 44% | 6 | 20% | 45% | 38% | — | 72% | — |
| siren | +6 dB | 85% | 5.8 s | 0 | 92% | 0 | 70% | 87% | 91% | — | 96% | 94% |
| shout_yell | +6 dB | 9% | 3.6 s | 0 | 2% | 3 | 0% | 0% | 0% | — | 4% | 4% |
| fire | +6 dB | 7% | 4.5 s | 1 | 19% | 2 | 1% | 9% | 15% | — | 22% | 28% |
| fireworks | +6 dB | 70% | 2.9 s | 0 | 34% | 0 | 1% | 1% | 4% | — | 51% | 80% |
| dog_bark | +6 dB | 79% | 3.1 s | 0 | 52% | 1 | 1% | 6% | 30% | — | 78% | 93% |

## 3. Per hazard, 3 s windows (unseen site at 3/h, home with 24 h calibration at 1/h)

Main recall over the levels from 'alert from'; then home recall per level (— = level not used for that hazard).

| hazard | alert from | unseen: recall | unseen: delay | unseen: FA | home: recall | home: FA | home +0 dB | home +6 dB | home +10 dB | home +12 dB | home +20 dB | home +30 dB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| explosion | +6 dB | 62% | 1.6 s | 0 | 54% | 0 | 0% | 17% | 33% | — | 83% | 83% |
| glass_break | +6 dB | 76% | 1.3 s | 1 | 23% | 0 | 0% | 3% | 10% | — | 32% | 47% |
| scream | +6 dB | 65% | 2.7 s | 0 | 32% | 1 | — | 15% | 21% | 27% | 41% | 57% |
| alarm | +6 dB | 69% | 5.1 s | 1 | 49% | 0 | 18% | 29% | 47% | — | 47% | 71% |
| baby_cry | +0 dB | 66% | 3.5 s | 0 | 44% | 0 | 12% | 35% | 45% | — | 85% | — |
| siren | +6 dB | 86% | 4.8 s | 4 | 94% | 5 | 74% | 89% | 91% | — | 96% | 98% |
| shout_yell | +6 dB | 4% | 3.1 s | 0 | 1% | 6 | 0% | 0% | 0% | — | 0% | 4% |
| fire | +6 dB | 7% | 3.2 s | 1 | 18% | 2 | 1% | 6% | 14% | — | 24% | 28% |
| fireworks | +6 dB | 70% | 2.9 s | 3 | 32% | 0 | 1% | 4% | 7% | — | 44% | 74% |
| dog_bark | +6 dB | 89% | 1.6 s | 1 | 22% | 1 | 0% | 1% | 5% | — | 25% | 56% |
