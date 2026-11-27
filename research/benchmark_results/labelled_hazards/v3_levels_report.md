# Branch A after the DC fix, per-hazard mixing levels (MN04 int8, neutral calibration)

## Summary (2026-11-27)
- First results after the DC fix (render v3): every SINS number before this report described events 37-50 dB above
  the background. Gunshot is **disabled** (Viet Nam; kitchen impacts), so 10 hazards are scored and gunshot test
  events are left out. Explosion is scored with its own classes (Explosion, Boom); explosion has only 6 test clips
  (30 mixtures), so its numbers are rough.
- **Unseen sites (ASC, full band), 3/h budget:** 58.5 % recall (far 49 %, near 72 %) at 1.85 FA/h (5 s);
  60.9 % at 3.08 FA/h (3 s).
- **Home with 24 h site calibration (SINS, 8 kHz), 1/h budget:** 36.9 % (far 18 %, near 65 %) at 1.33 FA/h (5 s);
  36.7 % at 1.62 FA/h (3 s). With the higher of the generic and site thresholds: 26.3 % at 0.81 FA/h (5 s) and
  28.5 % at **0.15 FA/h (2 false alarms in 13.6 h)** (3 s).
- Far events in the quiet home (-6..+6 dB, 8 kHz) are mostly missed (11-23 %); near ones are caught at 50-65 %.
- Per hazard at home (near): siren 93-97 %, dog bark 82-85 %, fireworks 75-85 %, baby cry 65-82 %; glass break
  40-54 %, scream 51-59 %; shout/yell (4-15 %) and fire (25-42 %) stay weak.
- Compared with merging gunshot into explosion (same caches): unchanged recall for the other hazards, explosion at
  home 4 % -> 53 % (all levels), system at home 32.1 % -> 36.9 % (5 s).

Model: MN04 int8 with neutral calibration (exports/calib_neutral), cache/v3. Three settings:
  generic  thresholds tuned on TUT ASC 2016 dev (full band), scored on ASC eval (unseen sites)
  SINS     thresholds tuned on the SINS tune days (every 6th minute), scored on the SINS test days (same home)
  site 24h classes/rules from ASC dev 8 kHz; thresholds from the first 24 h at the SINS home (also: global ASC 8 kHz
           thresholds, and the higher of the two)

Mixing levels (event-to-background ratio, dB; near = at least 15 dB): explosion -6, +0, +6, +20, +30; glass_break -6, +0, +6, +20, +30; scream +6, +12, +20, +30; alarm -6, +0, +6, +20, +30; baby_cry -6, +0, +6, +20; siren -6, +0, +6, +20, +30; shout_yell -6, +0, +6, +20, +30; fire -6, +0, +6, +20, +30; fireworks -6, +0, +6, +20, +30; dog_bark -6, +0, +6, +20, +30.

Cells: **system recall (far, near) / false alarms per hour on test (episodes)**.

## 5 s windows

| setting | budget | result |
|---|---|---|
| generic (ASC, unseen sites) | 0.5/h | 45.0% (xa 33%, gần 62%) / 0.62 (2) |
| generic (ASC, unseen sites) | 1/h | 45.0% (xa 33%, gần 62%) / 0.62 (2) |
| generic (ASC, unseen sites) | 3/h | 58.5% (xa 49%, gần 72%) / 1.85 (6) |
| generic (ASC, unseen sites) | 6/h | 64.8% (xa 56%, gần 78%) / 4.62 (15) |
| SINS (tuned on the same home) | 0.5/h | 32.3% (xa 14%, gần 59%) / 0.74 (10) |
| SINS (tuned on the same home) | 1/h | 34.5% (xa 16%, gần 62%) / 1.18 (16) |
| SINS (tuned on the same home) | 3/h | 39.7% (xa 21%, gần 67%) / 2.95 (40) |
| SINS (tuned on the same home) | 6/h | 46.2% (xa 29%, gần 72%) / 6.26 (85) |
| home, no site calibration (ASC 8 kHz thresholds) | 3/h | 40.8% (xa 23%, gần 67%) / 4.05 (55) |
| home, 24 h site calibration | 3/h | 42.0% (xa 23%, gần 69%) / 3.46 (47) |
| home, higher of the two | 3/h | 35.3% (xa 18%, gần 61%) / 1.55 (21) |
| home, no site calibration (ASC 8 kHz thresholds) | 1/h | 31.3% (xa 15%, gần 55%) / 2.36 (32) |
| home, 24 h site calibration | 1/h | 36.9% (xa 18%, gần 65%) / 1.33 (18) |
| home, higher of the two | 1/h | 26.3% (xa 11%, gần 50%) / 0.81 (11) |
| home, no site calibration (ASC 8 kHz thresholds) | 0.5/h | 31.3% (xa 15%, gần 55%) / 2.36 (32) |
| home, 24 h site calibration | 0.5/h | 32.5% (xa 14%, gần 59%) / 0.52 (7) |
| home, higher of the two | 0.5/h | 23.8% (xa 9%, gần 46%) / 0.15 (2) |

### Per hazard (5 s): generic at 3/h and home with 24 h site calibration at 1/h

| hazard | rule | generic far | generic near | delay | generic FA | home 24 h far | home 24 h near | home FA |
|---|---|---|---|---|---|---|---|---|
| explosion | [1, 1] | 17% | 50% | 3.0 s | 0 | 22% | 100% | 0 |
| glass_break | [1, 1] | 59% | 88% | 2.3 s | 2 | 8% | 54% | 0 |
| scream | [1, 1] | 70% | 88% | 2.6 s | 0 | 20% | 59% | 2 |
| alarm | [1, 1] | 31% | 76% | 4.0 s | 0 | 33% | 65% | 2 |
| baby_cry | [2, 2] | 39% | 57% | 6.0 s | 0 | 35% | 65% | 4 |
| siren | [2, 2] | 72% | 90% | 5.9 s | 0 | 73% | 93% | 0 |
| shout_yell | [1, 1] | 1% | 11% | 5.6 s | 0 | 3% | 15% | 10 |
| fire | [1, 1] | 5% | 9% | 4.3 s | 1 | 8% | 42% | 1 |
| fireworks | [2, 2] | 57% | 90% | 5.0 s | 2 | 8% | 85% | 0 |
| dog_bark | [1, 1] | 72% | 98% | 3.1 s | 1 | 8% | 85% | 0 |

## 3 s windows

| setting | budget | result |
|---|---|---|
| generic (ASC, unseen sites) | 0.5/h | 46.7% (xa 35%, gần 64%) / 0.31 (1) |
| generic (ASC, unseen sites) | 1/h | 46.7% (xa 35%, gần 64%) / 0.31 (1) |
| generic (ASC, unseen sites) | 3/h | 60.9% (xa 52%, gần 74%) / 3.08 (10) |
| generic (ASC, unseen sites) | 6/h | 63.3% (xa 55%, gần 75%) / 5.23 (17) |
| SINS (tuned on the same home) | 0.5/h | 32.8% (xa 17%, gần 56%) / 1.40 (19) |
| SINS (tuned on the same home) | 1/h | 35.3% (xa 19%, gần 59%) / 1.69 (23) |
| SINS (tuned on the same home) | 3/h | 42.8% (xa 26%, gần 67%) / 2.72 (37) |
| SINS (tuned on the same home) | 6/h | 47.8% (xa 32%, gần 71%) / 5.38 (73) |
| home, no site calibration (ASC 8 kHz thresholds) | 3/h | 43.5% (xa 27%, gần 67%) / 4.49 (61) |
| home, 24 h site calibration | 3/h | 40.9% (xa 24%, gần 66%) / 3.46 (47) |
| home, higher of the two | 3/h | 36.2% (xa 20%, gần 60%) / 1.84 (25) |
| home, no site calibration (ASC 8 kHz thresholds) | 1/h | 35.1% (xa 19%, gần 59%) / 2.28 (31) |
| home, 24 h site calibration | 1/h | 36.7% (xa 23%, gần 57%) / 1.62 (22) |
| home, higher of the two | 1/h | 28.5% (xa 14%, gần 50%) / 0.15 (2) |
| home, no site calibration (ASC 8 kHz thresholds) | 0.5/h | 35.1% (xa 19%, gần 59%) / 2.28 (31) |
| home, 24 h site calibration | 0.5/h | 33.0% (xa 19%, gần 53%) / 0.74 (10) |
| home, higher of the two | 0.5/h | 26.9% (xa 13%, gần 47%) / 0.15 (2) |

### Per hazard (3 s): generic at 3/h and home with 24 h site calibration at 1/h

| hazard | rule | generic far | generic near | delay | generic FA | home 24 h far | home 24 h near | home FA |
|---|---|---|---|---|---|---|---|---|
| explosion | [2, 3] | 11% | 58% | 3.1 s | 0 | 28% | 92% | 1 |
| glass_break | [1, 1] | 64% | 92% | 1.3 s | 1 | 5% | 40% | 0 |
| scream | [1, 1] | 65% | 86% | 1.5 s | 0 | 16% | 51% | 1 |
| alarm | [2, 3] | 43% | 85% | 3.6 s | 2 | 22% | 62% | 0 |
| baby_cry | [2, 2] | 66% | 82% | 3.8 s | 0 | 40% | 82% | 3 |
| siren | [2, 2] | 77% | 90% | 3.4 s | 2 | 83% | 97% | 14 |
| shout_yell | [1, 1] | 4% | 20% | 3.0 s | 0 | 0% | 4% | 1 |
| fire | [2, 2] | 3% | 7% | 4.9 s | 2 | 11% | 25% | 2 |
| fireworks | [2, 2] | 51% | 90% | 2.9 s | 2 | 6% | 75% | 0 |
| dog_bark | [1, 1] | 78% | 98% | 1.6 s | 1 | 39% | 82% | 0 |

