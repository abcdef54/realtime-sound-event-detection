# Adult crying add-on (Strix 2 / Tyto 2, int8)

The tables below the title are **v1** (no laughter negatives); the current files are **v2**, compared in the last section.

A ninth hazard, adult crying, as a separate linear head on the int8 board features. The 8 frozen hazards keep their heads, rules and thresholds; crying gets its own share of the false-alarm budget (0.5/8 per hour), so the system budget becomes 0.5625 per hour (user decision 2026-11-30). Events: by-ear review of every FSD50K Crying_and_sobbing clip (`src/rsed/metadata/fsd50k_crying_review.csv`): 33 dev clips train, 18 eval clips test. Produced by `scripts/adult_cry_head.py` (stages mix, extract, train, calibrate, evaluate).

## Head and calibration

| | Strix | Tyto |
|---|---:|---:|
| Hold-out AP, head (CochlScene Train users/clips) | 0.584 | 0.507 |
| Hold-out AP, FP32 AudioSet max(crying, whimper, wail), reference | 0.411 | 0.411 |
| Rule (chosen on hold-out mixtures, hospital-like 24 h thresholds) | 2-of-2 | 2-of-3 |
| Home thresholds (SINS 24 h), primary / fallback | 0.9922 / 2.134 | 0.9687 / 2.044 |
| Hospital-like thresholds (draw 2, the board build) | 0.9990 / 2.188 | 0.9963 / 2.171 |

## Test

Home: SINS test (13.58 h background, 90 crying mixtures, 8 kHz band limit). Hospital-like: CochlScene Test Cafe / CrowdedIndoor / Elevator / Restaurant (6.61 h background, 90 crying mixtures), thresholds from the five 24 h CochlScene Train draws, medians (CochlScene Test used with the user's permission, 2026-11-30; nothing chosen on it). System false alarms = alert episodes of the 8 frozen hazards, then with crying added.

| Model | Environment | Loud | Mid | 0 dB | +0 / +6 / +10 / +20 / +30 dB | Crying FA | System FA, 8 → 9 hazards |
|---|---|---:|---:|---:|---|---:|---|
| Strix | home (SINS test) | 52.8% | 11.1% | 5.6% | 6% / 6% / 17% / 56% / 50% | 1 in 13.58 h | 5 → 6 |
| Strix | hospital-like (CochlScene Test) | 38.9% | 11.1% | 0.0% | 0% / 6% / 17% / 33% / 44% | 0 in 6.61 h | 5 → 5 |
| Tyto | home (SINS test) | 66.7% | 13.9% | 5.6% | 6% / 6% / 22% / 61% / 72% | 0 in 13.58 h | 8 → 8 |
| Tyto | hospital-like (CochlScene Test) | 44.4% | 11.1% | 5.6% | 6% / 11% / 11% / 33% / 56% | 0 in 6.61 h | 7 → 7 |

Crying detector firing on the other hazards' test events (all levels):

| Model | Environment | explosion | glass_break | scream | alarm | baby_cry | siren | fireworks | dog_bark |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Strix | home (SINS test) | 0% | 0% | 4% | 0% | 28% | 0% | 0% | 1% |
| Strix | hospital-like (CochlScene Test) | 0% | 0% | 3% | 0% | 19% | 0% | 0% | 2% |
| Tyto | home (SINS test) | 0% | 0% | 9% | 0% | 32% | 2% | 0% | 5% |
| Tyto | hospital-like (CochlScene Test) | 0% | 0% | 4% | 0% | 30% | 0% | 0% | 3% |

## Real recording (final test)

VTV fire-rescue news clip (10:13, YouTube rnPlQGqX6u8, not redistributed), the user's 7 crying segments (68 s, labels in `research/real_life_labels/`). Strix head on the PC int8 features (same features as the board).

| Thresholds | Crying segments detected | Crying alerts | On crying | Elsewhere (s) |
|---|---:|---:|---:|---|
| hospital | 0/7 | 0 | 0 | – |
| home | 6/7 | 12 | 7 | 150, 431, 433, 438, 453 |

## v1 → v2: laughter as hard negatives

v2 (current files) adds 1,202 mixtures of 601 FSD50K dev laughter clips (Laughter / Giggle / Chuckle rated present-and-predominant, no crying or music) on CochlScene Train as negatives, after the by-ear review of the clips that set the v1 hospital-like threshold found laughter at the top (`src/rsed/metadata/cochlscene_cry_calibration_review.csv`). Test laughter: 86 FSD50K eval clips × 5 levels on CochlScene Test hospital-like. v1 files are in `v1/`. The v2 hold-out also contains laughter, so its AP is lower for every scorer (AudioSet reference included) and is not comparable with v1.

| | Strix v1 | Strix v2 | Tyto v1 | Tyto v2 |
|---|---:|---:|---:|---:|
| Hold-out AP head / AudioSet ref | 0.584 / 0.411 | 0.480 / 0.356 | 0.507 / 0.411 | 0.418 / 0.356 |
| Rule | 2-of-2 | 2-of-3 | 2-of-3 | 2-of-3 |
| Hospital threshold, draw 2 | 0.9990 | 0.9974 | 0.9963 | 0.9935 |
| Home threshold | 0.9922 | 0.9855 | 0.9687 | 0.9695 |
| Home loud / mid recall | 52.8% / 11.1% | 41.7% / 5.6% | 66.7% / 13.9% | 55.6% / 8.3% |
| Home crying FA; system FA 8 → 9 | 1; 5 → 6 | 2; 5 → 7 | 0; 8 → 8 | 0; 8 → 8 |
| Hospital loud / mid recall | 38.9% / 11.1% | 38.9% / 13.9% | 44.4% / 11.1% | 41.7% / 5.6% |
| Hospital crying FA; system FA 8 → 9 | 0; 5 → 5 | 0; 5 → 5 | 0; 7 → 7 | 0; 7 → 7 |
| Fires on laughter (hospital) | 5.8% | 5.1% | 11.2% | 7.7% |
| VTV hospital: segments / alerts elsewhere (Strix) | 0/7; 0 | 2/7; 0 | – | – |
| VTV home: segments / alerts elsewhere (Strix) | 6/7; 5 | 6/7; 8 | – | – |

With 18 test clips one clip is 5.6 recall points (2.8 at loud, 36 mixtures): the v1/v2 differences on the test sets are within 2-4 clips.

## Quiet gate (frozen quiet thresholds, crying only while the surroundings are quiet)

User decision 2026-11-30: an adult who cries and needs help is mostly alone somewhere quiet. The crying head keeps its SINS 24 h thresholds (never re-tuned on site) and alerts only while a gate says the surroundings are quiet. Gate a: 20th percentile of the 0.5 s frame levels over the last 10 s (dBFS). Gate b: a linear crowd head on the same int8 features (quiet = TUT ASC 2016 home/office/library, crowded = CochlScene Train hospital-like + TUT ASC cafe/restaurant), mean probability over the last 10 windows. Both gates are open on 95 % of the 24 h SINS calibration windows. History is limited to the clip (10 s CochlScene clips and mixtures), so a long crying bout can close its own gate. Produced by `scripts/adult_cry_gate.py`; numbers in `gate.json`.

| Model | Gate | Crowded windows with gate open | Crowded crying FA (6.61 h) | Quiet recall loud / mid | Crowded recall loud / mid |
|---|---|---:|---:|---:|---:|
| Strix | none (quiet thresholds everywhere) | 100% | 5 (0.76/h) | 42% / 6% | 56% / 31% |
| Strix | a: noise floor | 27% | 0 (0.00/h) | 39% / 3% | 19% / 6% |
| Strix | b: crowd head | 12% | 0 (0.00/h) | 33% / 3% | 17% / 3% |
| Tyto | none (quiet thresholds everywhere) | 100% | 18 (2.72/h) | 56% / 8% | 67% / 33% |
| Tyto | a: noise floor | 27% | 5 (0.76/h) | 47% / 3% | 25% / 6% |
| Tyto | b: crowd head | 6% | 8 (1.21/h) | 36% / 6% | 6% / 0% |

Thresholds: gate a -40.4 dBFS; gate b 0.982 (Strix), 0.838 (Tyto). Crowd head hold-out: 100% / 99% (Strix quiet / crowded correct). Gate a depends on the absolute level, i.e. on the microphone gain: SINS and CochlScene were recorded with different devices, so on a real device its threshold would be set from the site's own quiet hours.
