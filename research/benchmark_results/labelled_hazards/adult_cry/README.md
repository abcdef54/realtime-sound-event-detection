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

## Crying vs dog bark / scream (VTV 6:07–6:36 called "dog bark")

Three follow-ups (2026-11-30), numbers in `arbitration.json`, `context.json`, `strix21/results.json`.

**1. Label arbitration** (`scripts/adult_cry_arbitration.py`): a dog bark / scream window is renamed "adult crying" when the crying head (v2) scores ≥ θ there; Strix 2 thresholds and alerts unchanged. At θ = 0.9: crying test events with a dog/scream alert renamed 10/14 (quiet), 5/7 (crowded); real dog barks renamed 1/217 (quiet), 3/61 (crowded); real screams renamed 13/306 (quiet), 13/72 (crowded). VTV: the 6:24 dog bark (windows at 384/385 s) and the 5:53 scream become crying. Dog bark arbitration is cheap; scream arbitration costs 18 % of the crowded scream labels.

**2. Longer context** (`scripts/adult_cry_context.py`): the crying head gets the current window's features plus their mean over the last k windows (k + 1 s of audio, no new backbone run). Same data for every k (background negatives = all hospital-like CochlScene Train windows). Medians over the hospital-like draws.

| Context | Hold-out AP | Rule | Quiet loud / mid | Crowded loud / mid | FA quiet / crowded | VTV hospital / home (segments) |
|---|---:|---|---:|---:|---:|---|
| 2 s | 0.501 | 3-of-4 | 50% / 14% | 36% / 14% | 2 / 0 | 1/7 / 5/7 |
| 3 s | 0.508 | 2-of-2 | 61% / 25% | 44% / 19% | 2 / 0 | 2/7 / 4/7 |
| 4 s | 0.516 | 3-of-4 | 56% / 17% | 42% / 14% | 2 / 0 | 1/7 / 5/7 |
| 5 s | 0.522 | 2-of-3 | 58% / 25% | 36% / 11% | 3 / 0 | 1/7 / 5/7 |

AP rises slowly with context; recall gains of 2–4 test clips (one clip = 2.8 points at loud), not monotonic.

**3. Strix 2.1** (`scripts/strix21_crying_negatives.py`): the Strix 2 int8 head retrained with the same recipe and weight decay plus the crying training mixtures as negatives; all thresholds recalibrated. The frozen Strix 2 scored the same way reproduces its published numbers.

| | Home loud / mid, FA | Hospital loud / mid, FA (5 draws) | Scream fires on crying, loud: quiet / crowded | Dog bark fires on crying, loud | VTV hospital dog / scream windows |
|---|---|---|---|---|---|
| Strix 2 | 76.2% / 36.7%, 5 | 70.5% / 41.8%, 5 (3, 4, 5, 19, 5) | 33% / 14% | 3% / 6% | 364, 384, 385 / 353 |
| Strix 2.1 | 76.6% / 37.5%, 3 | 72.3% / 44.7%, 7 (5, 6, 8, 13, 7) | 19% / 6% | 3% / 6% | 384, 538 / – |

Crying negatives cut scream-on-crying, not dog-bark-on-crying. With the home thresholds Strix 2.1's scream head fires in the VTV siren minutes (17 windows, Strix 2: 7).

## Whole system: Strix 2.1 + crying head with 3 s context + dog bark arbitration

`scripts/strix21_cry3s_system.py`, numbers in `system_strix21_cry3s.json`; every piece was chosen before (nothing tuned here). Arbitration: a Strix 2.1 dog bark window is renamed crying when the 3 s crying score is ≥ 0.9 (scream is not arbitrated). Medians over the five hospital-like draws.

| Environment | 8 hazards loud / mid | Crying loud / mid | Any alert on loud crying | System FA, 8 → 9 hazards | Real dog barks renamed |
|---|---:|---:|---:|---:|---:|
| Home (SINS test, 13.58 h) | 76.6% / 37.5% | 61% / 25% | 75% | 3 → 5 | 1/215 |
| Hospital-like (CochlScene Test, 6.61 h) | 72.3% / 44.7% | 44% / 19% | 50% | 7 → 7 (5, 6, 8, 13, 7) | 3/69 |

VTV, hospital-like thresholds (draw 2): 15 alerts — sirens / alarms 0:03–3:26, crying at 5:38, 5:54, 6:24 and 8:58 (4 of the 7 crying segments, all labelled crying, no dog bark or scream on crying), the 6:58 explosion (music ending) and the 0:38 siren that the user judged background. With the home thresholds: 33 alerts, crying in 5/7 segments, scream also on 3 crying alerts, glass break alerts in 1:35–8:11.

## AudioSet crying / moaning outputs as extra head inputs (FP32 stand-in)

`scripts/adult_cry_audioset_inputs.py`, numbers in `audioset_inputs.json`. The Strix 2.1 crying head (3 s context, same data) trained with and without the FP32 MN04 logits of Crying, sobbing (22), Whimper (24), Wail, moan (25) and Groan (38) as 4 extra inputs, which the deployed int8 feature model does not output yet; each variant gets its own rule and thresholds. The first row reproduces the frozen Strix 2.1 crying head.

| Head inputs | Hold-out AP | Rule | Quiet loud / mid | Crowded loud / mid | FA quiet / crowded | VTV hospital / home (segments, + alerts elsewhere) |
|---|---:|---|---:|---:|---:|---|
| int8 features (Strix 2.1) | 0.508 | 2-of-2 | 61% / 25% | 44% / 19% | 2 / 0 | 2/7 +0 / 4/7 +5 |
| + 4 AudioSet logits (FP32) | 0.518 | 2-of-2 | 67% / 39% | 47% / 17% | 2 / 0 | 3/7 +2 / 6/7 +8 |

The gain is mostly quiet mid-level crying (+14 points, 5 of 36 mixtures); crowded results are within one or two clips. An int8 output for these classes would need a re-export of the feature model with a separate output tensor (the 19 existing outputs kept bit-exact) and a re-extraction of every training, calibration and test window.

## The same comparison with the real int8 outputs (cry4 export)

`scripts/adult_cry_audioset_inputs.py compare_int8`, numbers in `audioset_inputs_int8.json`. Same as above, but the 4 extra inputs are the int8 outputs of the re-exported feature model (`exports/features/strix_w2s_int8_cry4.tflite`; its 211 old outputs are byte-identical to Strix 2), extracted for every window by `scripts/gen3_features.py`. Adoption rule, fixed before running: the 4-input head replaces the Strix 2.1 crying head only if both its hold-out AP and its held-out recall are higher. The test numbers below were reported only, not used to choose.

| Head inputs | Hold-out AP | Held-out recall | Rule | Quiet loud / mid | Crowded loud / mid | FA quiet / crowded | VTV hospital / home |
|---|---:|---:|---|---:|---:|---:|---|
| int8 features (Strix 2.1) | 0.508 | 0.424 | 2-of-2 | 61% / 25% | 44% / 19% | 2 / 0 | 2/7 / 4/7 |
| + 4 int8 outputs (cry4) | 0.519 | 0.467 | 2-of-2 | 64% / 31% | 53% / 19% | 2 / 0 | 3/7 / 5/7 |

The first row reproduces the frozen Strix 2.1 crying head exactly. The 4-input head wins on both selection numbers, so it became the crying head of Strix 3 (`src/rsed/metadata/hazard_models/strix3_int8_site24h.json`).

## One head for all hazards (8 outputs) vs Strix 2.1's two heads

`scripts/unified_head.py`, numbers in `unified/results.json`. One linear head with 8 outputs (the 7 trainable hazards + adult crying) on one data set: the other hazards' mixtures, crying and laughter mixtures, and every window of the hospital-like CochlScene Train background (contiguous, so 3 s context can be pooled; Strix 2.1's 7-output head used 150,000 random windows of all 13 scenes instead). 2 s = the window only; 3 s = context for every output. Rules and head choices of Strix 2.1, all thresholds recalibrated. Medians over the hospital-like draws.

| Model | Home 8 hazards loud / mid, FA 8 → 9 | Home crying loud / mid | Hospital 8 hazards loud / mid, FA 8 → 9 | Hospital crying loud / mid |
|---|---|---|---|---|
| Strix 2.1 (two heads) | 76.6% / 37.5%, 3 → 5 | 61% / 25% | 72.3% / 44.7%, 7 → 7 | 44% / 19% |
| one head, 2 s | 75.8% / 40.7%, 9 → 10 | 58% / 14% | 73.1% / 39.1%, 8 → 8 | 42% / 17% |
| one head, 3 s | 68.5% / 36.3%, 2 → 3 | 61% / 22% | 72.3% / 37.5%, 9 → 9 | 42% / 19% |

The 3 s context raises every hold-out AP (glass break 0.685 → 0.727, alarm 0.617 → 0.686, siren 0.535 → 0.619), but the system is not better: with only the 4 hospital-like scenes as background the home false alarms rise (2 s) or the home recall falls (3 s; glass break 37 %, alarm 50 %), and hospital mid recall drops. Strix 2.1's separate heads stay.

## Baby cry head

`scripts/baby_cry_data.py` (mixtures), `scripts/baby_cry_head.py`, numbers in `baby_cry/results.json`. The 96 baby cries found by ear in FSD50K Crying_and_sobbing: 69 dev clips train (4 dropped: Freesound ID also in the ESC-50 test source), 20 mixtures each on CochlScene Train. A one-output head on the Strix 2.1 training set + these mixtures, same recipe and weight decay. Hold-out AP: head 0.718 vs AudioSet Baby cry 0.620 → head. Only baby cry's thresholds recalibrated; test = the benchmark's own ESC-50 baby cry mixtures (home 40 per level, hospital-like 12–15 per level). Loud = +20 dB for baby cry.

| Model | Home baby cry loud / mid / 0 dB (FA) | Home 8 hazards loud / mid, FA | Hospital baby cry loud / mid / 0 dB (FA) | Hospital 8 hazards loud / mid, FA (5 draws) |
|---|---|---|---|---|
| Strix 2.1 (AudioSet) | 57% / 31% / 12% (0) | 76.6% / 37.5%, 3 | 92% / 43% / 21% (3) | 72.3% / 44.7%, 7 (5, 6, 8, 13, 7) |
| + baby cry head | 92% / 71% / 25% (1) | 78.2% / 40.8%, 4 | 83% / 79% / 57% (1) | 72.3% / 48.0%, 5 (5, 6, 6, 5, 4) |

Hospital loud baby cry is 12 events (92 % → 83 % = one event); every other baby cry number improves and the hospital false alarms fall (baby cry's AudioSet threshold was a false-alarm source).
