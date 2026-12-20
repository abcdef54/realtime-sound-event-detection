var e=`# Adult crying add-on (Strix 2 / Tyto 2, int8)

The tables below the title are **v1** (no laughter negatives); the current files are **v2**, compared in the last section.

A ninth hazard, adult crying, as a separate linear head on the int8 board features. The 8 frozen hazards keep their heads, rules and thresholds; crying gets its own share of the false-alarm budget (0.5/8 per hour), so the system budget becomes 0.5625 per hour (user decision 2026-11-30). Events: by-ear review of every FSD50K Crying_and_sobbing clip (\`src/rsed/metadata/fsd50k_crying_review.csv\`): 33 dev clips train, 18 eval clips test. Produced by \`scripts/adult_cry_head.py\` (stages mix, extract, train, calibrate, evaluate).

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

VTV fire-rescue news clip (10:13, YouTube rnPlQGqX6u8, not redistributed), the user's 7 crying segments (68 s, labels in \`research/real_life_labels/\`). Strix head on the PC int8 features (same features as the board).

| Thresholds | Crying segments detected | Crying alerts | On crying | Elsewhere (s) |
|---|---:|---:|---:|---|
| hospital | 0/7 | 0 | 0 | – |
| home | 6/7 | 12 | 7 | 150, 431, 433, 438, 453 |

## v1 → v2: laughter as hard negatives

v2 (current files) adds 1,202 mixtures of 601 FSD50K dev laughter clips (Laughter / Giggle / Chuckle rated present-and-predominant, no crying or music) on CochlScene Train as negatives, after the by-ear review of the clips that set the v1 hospital-like threshold found laughter at the top (\`src/rsed/metadata/cochlscene_cry_calibration_review.csv\`). Test laughter: 86 FSD50K eval clips × 5 levels on CochlScene Test hospital-like. v1 files are in \`v1/\`. The v2 hold-out also contains laughter, so its AP is lower for every scorer (AudioSet reference included) and is not comparable with v1.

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

User decision 2026-11-30: an adult who cries and needs help is mostly alone somewhere quiet. The crying head keeps its SINS 24 h thresholds (never re-tuned on site) and alerts only while a gate says the surroundings are quiet. Gate a: 20th percentile of the 0.5 s frame levels over the last 10 s (dBFS). Gate b: a linear crowd head on the same int8 features (quiet = TUT ASC 2016 home/office/library, crowded = CochlScene Train hospital-like + TUT ASC cafe/restaurant), mean probability over the last 10 windows. Both gates are open on 95 % of the 24 h SINS calibration windows. History is limited to the clip (10 s CochlScene clips and mixtures), so a long crying bout can close its own gate. Produced by \`scripts/adult_cry_gate.py\`; numbers in \`gate.json\`.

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

Three follow-ups (2026-11-30), numbers in \`arbitration.json\`, \`context.json\`, \`strix21/results.json\`.

**1. Label arbitration** (\`scripts/adult_cry_arbitration.py\`): a dog bark / scream window is renamed "adult crying" when the crying head (v2) scores ≥ θ there; Strix 2 thresholds and alerts unchanged. At θ = 0.9: crying test events with a dog/scream alert renamed 10/14 (quiet), 5/7 (crowded); real dog barks renamed 1/217 (quiet), 3/61 (crowded); real screams renamed 13/306 (quiet), 13/72 (crowded). VTV: the 6:24 dog bark (windows at 384/385 s) and the 5:53 scream become crying. Dog bark arbitration is cheap; scream arbitration costs 18 % of the crowded scream labels.

**2. Longer context** (\`scripts/adult_cry_context.py\`): the crying head gets the current window's features plus their mean over the last k windows (k + 1 s of audio, no new backbone run). Same data for every k (background negatives = all hospital-like CochlScene Train windows). Medians over the hospital-like draws.

| Context | Hold-out AP | Rule | Quiet loud / mid | Crowded loud / mid | FA quiet / crowded | VTV hospital / home (segments) |
|---|---:|---|---:|---:|---:|---|
| 2 s | 0.501 | 3-of-4 | 50% / 14% | 36% / 14% | 2 / 0 | 1/7 / 5/7 |
| 3 s | 0.508 | 2-of-2 | 61% / 25% | 44% / 19% | 2 / 0 | 2/7 / 4/7 |
| 4 s | 0.516 | 3-of-4 | 56% / 17% | 42% / 14% | 2 / 0 | 1/7 / 5/7 |
| 5 s | 0.522 | 2-of-3 | 58% / 25% | 36% / 11% | 3 / 0 | 1/7 / 5/7 |

AP rises slowly with context; recall gains of 2–4 test clips (one clip = 2.8 points at loud), not monotonic.

**3. Strix 2.1** (\`scripts/strix21_crying_negatives.py\`): the Strix 2 int8 head retrained with the same recipe and weight decay plus the crying training mixtures as negatives; all thresholds recalibrated. The frozen Strix 2 scored the same way reproduces its published numbers.

| | Home loud / mid, FA | Hospital loud / mid, FA (5 draws) | Scream fires on crying, loud: quiet / crowded | Dog bark fires on crying, loud | VTV hospital dog / scream windows |
|---|---|---|---|---|---|
| Strix 2 | 76.2% / 36.7%, 5 | 70.5% / 41.8%, 5 (3, 4, 5, 19, 5) | 33% / 14% | 3% / 6% | 364, 384, 385 / 353 |
| Strix 2.1 | 76.6% / 37.5%, 3 | 72.3% / 44.7%, 7 (5, 6, 8, 13, 7) | 19% / 6% | 3% / 6% | 384, 538 / – |

Crying negatives cut scream-on-crying, not dog-bark-on-crying. With the home thresholds Strix 2.1's scream head fires in the VTV siren minutes (17 windows, Strix 2: 7).

## Whole system: Strix 2.1 + crying head with 3 s context + dog bark arbitration

\`scripts/strix21_cry3s_system.py\`, numbers in \`system_strix21_cry3s.json\`; every piece was chosen before (nothing tuned here). Arbitration: a Strix 2.1 dog bark window is renamed crying when the 3 s crying score is ≥ 0.9 (scream is not arbitrated). Medians over the five hospital-like draws.

| Environment | 8 hazards loud / mid | Crying loud / mid | Any alert on loud crying | System FA, 8 → 9 hazards | Real dog barks renamed |
|---|---:|---:|---:|---:|---:|
| Home (SINS test, 13.58 h) | 76.6% / 37.5% | 61% / 25% | 75% | 3 → 5 | 1/215 |
| Hospital-like (CochlScene Test, 6.61 h) | 72.3% / 44.7% | 44% / 19% | 50% | 7 → 7 (5, 6, 8, 13, 7) | 3/69 |

VTV, hospital-like thresholds (draw 2): 15 alerts — sirens / alarms 0:03–3:26, crying at 5:38, 5:54, 6:24 and 8:58 (4 of the 7 crying segments, all labelled crying, no dog bark or scream on crying), the 6:58 explosion (music ending) and the 0:38 siren that the user judged background. With the home thresholds: 33 alerts, crying in 5/7 segments, scream also on 3 crying alerts, glass break alerts in 1:35–8:11.

## AudioSet crying / moaning outputs as extra head inputs (FP32 stand-in)

\`scripts/adult_cry_audioset_inputs.py\`, numbers in \`audioset_inputs.json\`. The Strix 2.1 crying head (3 s context, same data) trained with and without the FP32 MN04 logits of Crying, sobbing (22), Whimper (24), Wail, moan (25) and Groan (38) as 4 extra inputs, which the deployed int8 feature model does not output yet; each variant gets its own rule and thresholds. The first row reproduces the frozen Strix 2.1 crying head.

| Head inputs | Hold-out AP | Rule | Quiet loud / mid | Crowded loud / mid | FA quiet / crowded | VTV hospital / home (segments, + alerts elsewhere) |
|---|---:|---|---:|---:|---:|---|
| int8 features (Strix 2.1) | 0.508 | 2-of-2 | 61% / 25% | 44% / 19% | 2 / 0 | 2/7 +0 / 4/7 +5 |
| + 4 AudioSet logits (FP32) | 0.518 | 2-of-2 | 67% / 39% | 47% / 17% | 2 / 0 | 3/7 +2 / 6/7 +8 |

The gain is mostly quiet mid-level crying (+14 points, 5 of 36 mixtures); crowded results are within one or two clips. An int8 output for these classes would need a re-export of the feature model with a separate output tensor (the 19 existing outputs kept bit-exact) and a re-extraction of every training, calibration and test window.

## The same comparison with the real int8 outputs (cry4 export)

\`scripts/adult_cry_audioset_inputs.py compare_int8\`, numbers in \`audioset_inputs_int8.json\`. Same as above, but the 4 extra inputs are the int8 outputs of the re-exported feature model (\`exports/features/strix_w2s_int8_cry4.tflite\`; its 211 old outputs are byte-identical to Strix 2), extracted for every window by \`scripts/gen3_features.py\`. Adoption rule, fixed before running: the 4-input head replaces the Strix 2.1 crying head only if both its hold-out AP and its held-out recall are higher. The test numbers below were reported only, not used to choose.

| Head inputs | Hold-out AP | Held-out recall | Rule | Quiet loud / mid | Crowded loud / mid | FA quiet / crowded | VTV hospital / home |
|---|---:|---:|---|---:|---:|---:|---|
| int8 features (Strix 2.1) | 0.508 | 0.424 | 2-of-2 | 61% / 25% | 44% / 19% | 2 / 0 | 2/7 / 4/7 |
| + 4 int8 outputs (cry4) | 0.519 | 0.467 | 2-of-2 | 64% / 31% | 53% / 19% | 2 / 0 | 3/7 / 5/7 |

The first row reproduces the frozen Strix 2.1 crying head exactly. The 4-input head wins on both selection numbers, so it became the crying head of Strix 3 (\`src/rsed/metadata/hazard_models/strix3_int8_site24h.json\`).

## One head for all hazards (8 outputs) vs Strix 2.1's two heads

\`scripts/unified_head.py\`, numbers in \`unified/results.json\`. One linear head with 8 outputs (the 7 trainable hazards + adult crying) on one data set: the other hazards' mixtures, crying and laughter mixtures, and every window of the hospital-like CochlScene Train background (contiguous, so 3 s context can be pooled; Strix 2.1's 7-output head used 150,000 random windows of all 13 scenes instead). 2 s = the window only; 3 s = context for every output. Rules and head choices of Strix 2.1, all thresholds recalibrated. Medians over the hospital-like draws.

| Model | Home 8 hazards loud / mid, FA 8 → 9 | Home crying loud / mid | Hospital 8 hazards loud / mid, FA 8 → 9 | Hospital crying loud / mid |
|---|---|---|---|---|
| Strix 2.1 (two heads) | 76.6% / 37.5%, 3 → 5 | 61% / 25% | 72.3% / 44.7%, 7 → 7 | 44% / 19% |
| one head, 2 s | 75.8% / 40.7%, 9 → 10 | 58% / 14% | 73.1% / 39.1%, 8 → 8 | 42% / 17% |
| one head, 3 s | 68.5% / 36.3%, 2 → 3 | 61% / 22% | 72.3% / 37.5%, 9 → 9 | 42% / 19% |

The 3 s context raises every hold-out AP (glass break 0.685 → 0.727, alarm 0.617 → 0.686, siren 0.535 → 0.619), but the system is not better: with only the 4 hospital-like scenes as background the home false alarms rise (2 s) or the home recall falls (3 s; glass break 37 %, alarm 50 %), and hospital mid recall drops. Strix 2.1's separate heads stay.

## Baby cry head

\`scripts/baby_cry_data.py\` (mixtures), \`scripts/baby_cry_head.py\`, numbers in \`baby_cry/results.json\`. The 96 baby cries found by ear in FSD50K Crying_and_sobbing: 69 dev clips train (4 dropped: Freesound ID also in the ESC-50 test source), 20 mixtures each on CochlScene Train. A one-output head on the Strix 2.1 training set + these mixtures, same recipe and weight decay. Hold-out AP: head 0.718 vs AudioSet Baby cry 0.620 → head. Only baby cry's thresholds recalibrated; test = the benchmark's own ESC-50 baby cry mixtures (home 40 per level, hospital-like 12–15 per level). Loud = +20 dB for baby cry.

| Model | Home baby cry loud / mid / 0 dB (FA) | Home 8 hazards loud / mid, FA | Hospital baby cry loud / mid / 0 dB (FA) | Hospital 8 hazards loud / mid, FA (5 draws) |
|---|---|---|---|---|
| Strix 2.1 (AudioSet) | 57% / 31% / 12% (0) | 76.6% / 37.5%, 3 | 92% / 43% / 21% (3) | 72.3% / 44.7%, 7 (5, 6, 8, 13, 7) |
| + baby cry head | 92% / 71% / 25% (1) | 78.2% / 40.8%, 4 | 83% / 79% / 57% (1) | 72.3% / 48.0%, 5 (5, 6, 6, 5, 4) |

Hospital loud baby cry is 12 events (92 % → 83 % = one event); every other baby cry number improves and the hospital false alarms fall (baby cry's AudioSet threshold was a false-alarm source).
`,t=`# Adult crying: the whole training clips instead of their loudest 8 s

Produced by \`scripts/adult_cry_segments.py\` (2026-12-01, user request). Each crying training clip was cut to its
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

## Adult crying at other false-alarm budgets

\`adult_cry_segments.py curve\`: the crying thresholds calibrated for budgets other than 0.0625 per hour (the frozen systems' share, 0.5 / 8); measured false alarms of the crying alerts alone. Real life: labelled crying events detected within 5 s ; crying alerts on no hazard label (48 min of film / TV audio).

| Budget (crying, per h) | Variant | Home threshold | SINS test recall loud / mid | SINS test FA (13.6 h) | Held-out (5 clips) loud / mid | Val FA (6.5 h) | Real life hospital | Real life home |
|---|---|---|---|---|---|---|---|---|
| 0.0625 | frozen | 0.9821 | 64% / 28% | 2 | 69% / 36% | 0 | 11/37 ; 21 | 19/37 ; 40 |
| 0.0625 | exclusions only | 0.9846 | 64% / 25% | 2 | 73% / 42% | 0 | 11/37 ; 20 | 21/37 ; 42 |
| 0.0625 | segments + exclusions | 0.9959 | 53% / 25% | 2 | 74% / 38% | 0 | 8/37 ; 8 | 9/37 ; 9 |
| 0.125 | frozen | 0.9810 | 64% / 28% | 2 | 72% / 40% | 0 | 11/37 ; 23 | 19/37 ; 42 |
| 0.125 | exclusions only | 0.9808 | 64% / 28% | 2 | 73% / 44% | 0 | 11/37 ; 21 | 22/37 ; 45 |
| 0.125 | segments + exclusions | 0.9957 | 56% / 28% | 2 | 76% / 41% | 0 | 9/37 ; 12 | 9/37 ; 11 |
| 0.25 | frozen | 0.9713 | 69% / 36% | 3 | 83% / 46% | 3 | 15/37 ; 32 | 24/37 ; 51 |
| 0.25 | exclusions only | 0.9744 | 72% / 44% | 3 | 80% / 56% | 0 | 14/37 ; 36 | 28/37 ; 66 |
| 0.25 | segments + exclusions | 0.9899 | 72% / 42% | 5 | 82% / 53% | 0 | 9/37 ; 24 | 14/37 ; 27 |
| 0.5 | frozen | 0.9604 | 72% / 47% | 3 | 96% / 61% | 2 | 21/37 ; 44 | 28/37 ; 62 |
| 0.5 | exclusions only | 0.9647 | 78% / 50% | 3 | 90% / 66% | 0 | 21/37 ; 48 | 31/37 ; 79 |
| 0.5 | segments + exclusions | 0.9821 | 72% / 47% | 6 | 88% / 66% | 1 | 14/37 ; 31 | 14/37 ; 34 |
| 1 | frozen | 0.9393 | 75% / 56% | 7 | 96% / 71% | 10 | 24/37 ; 56 | 31/37 ; 64 |
| 1 | exclusions only | 0.9282 | 78% / 56% | 5 | 94% / 77% | 6 | 28/37 ; 61 | 32/37 ; 90 |
| 1 | segments + exclusions | 0.9769 | 75% / 53% | 11 | 91% / 72% | 5 | 25/37 ; 45 | 21/37 ; 43 |
| 2 | frozen | 0.9058 | 83% / 64% | 15 | 97% / 82% | 22 | 31/37 ; 67 | 32/37 ; 86 |
| 2 | exclusions only | 0.8944 | 92% / 58% | 15 | 100% / 81% | 17 | 32/37 ; 84 | 34/37 ; 105 |
| 2 | segments + exclusions | 0.9686 | 83% / 61% | 19 | 97% / 82% | 11 | 29/37 ; 58 | 26/37 ; 51 |
`,n=`# Baby cry head with adult crying and scream as up-weighted hard negatives

Produced by \`scripts/baby_cry_hard_negatives.py\` (2026-12-01, user request). The Strix 3.1 baby cry head retrained with
the frozen recipe, the adult crying and scream windows of its training set repeated r times (r = 1 is the frozen head,
checked). Only the baby cry thresholds are recalibrated; the Strix 3.1 fallback and every other hazard are unchanged.
No variant is chosen here. CochlScene Test is not used.

- Home: SINS test, thresholds from SINS 24 h. Baby cry recall; baby cry false alarms (13.6 h); share of the
  90 adult crying test events and 455 scream test events on which baby cry alerts.
- Held-out: CochlScene user / event-clip hold-out, head refitted without it, thresholds of the five calibration-user
  draws (mean): 546 baby cry, 214 adult crying and 209 scream events. "Scream label
  taken": share of the detected scream events whose label the scream -> baby cry relabelling (baby >= 0.99) would take.
- Val: baby cry false alarms on CochlScene Val hospital-like (6.5 h, median of the draws).
- Real life: windows the user labelled adult crying (300), scream (120) and other
  (83) on which the baby cry head alone fires (no relabelling), home and hospital draw-2 thresholds;
  illustration only.

| Variant | Home baby recall loud / mid | Home baby FA | Home: baby on adult crying / scream events | Held-out baby recall loud / mid | Held-out: baby on adult crying / scream events | Scream label taken (θ 0.99) | Val baby FA | Real life baby windows on adult crying / scream / other (home; hospital) |
|---|---|---|---|---|---|---|---|---|---|
| r = 1 (Strix 3.1 now) | 92% / 71% | 1 | 12% / 16% | 55% / 48% | 6% / 3% | 1% | 0 | 68 / 41 / 33; 4 / 2 / 0 |
| hard negatives x5 | 90% / 64% | 0 | 3% / 2% | 43% / 47% | 1% / 1% | 0% | 0 | 33 / 12 / 32; 0 / 0 / 0 |
| hard negatives x10 | 90% / 68% | 0 | 1% / 1% | 41% / 43% | 0% / 0% | 0% | 0 | 19 / 3 / 10; 0 / 0 / 0 |
| hard negatives x20 | 75% / 54% | 0 | 0% / 1% | 43% / 44% | 0% / 1% | 0% | 0 | 8 / 0 / 10; 0 / 0 / 0 |

Loud = 20-30 dB, mid = 6-12 dB event-to-background ratio. Counts are small: the false alarms are a few per run, and
the held-out baby cry recall rests on 546 events.

## Every variant at other false-alarm budgets

Baby cry thresholds calibrated for n false alarms per 24 h calibration day (the frozen systems: 1); measured false alarms of baby cry alone. Columns as above.

| Baby cry FA per day | Variant | Home baby recall loud / mid | Home baby FA (13.6 h) | Home: baby on adult crying / scream | Held-out baby recall loud / mid | Held-out: baby on adult crying / scream | Val baby FA (6.5 h) | Real life adult crying / scream / other (home; hospital) |
|---|---|---|---|---|---|---|---|---|
| 1 | r = 1 (now) | 92% / 71% | 1 | 12% / 16% | 55% / 48% | 6% / 3% | 0 | 68 / 41 / 33; 4 / 2 / 0 |
| 1 | x5 | 90% / 64% | 0 | 3% / 2% | 43% / 47% | 1% / 1% | 0 | 33 / 12 / 32; 0 / 0 / 0 |
| 1 | x10 | 90% / 68% | 0 | 1% / 1% | 41% / 43% | 0% / 0% | 0 | 19 / 3 / 10; 0 / 0 / 0 |
| 1 | x20 | 75% / 54% | 0 | 0% / 1% | 43% / 44% | 0% / 1% | 0 | 8 / 0 / 10; 0 / 0 / 0 |
| 2 | r = 1 (now) | 95% / 78% | 2 | 18% / 20% | 70% / 57% | 11% / 6% | 0 | 75 / 45 / 35; 5 / 3 / 1 |
| 2 | x5 | 90% / 64% | 0 | 3% / 2% | 53% / 57% | 2% / 2% | 0 | 39 / 12 / 35; 2 / 0 / 0 |
| 2 | x10 | 90% / 72% | 0 | 1% / 2% | 51% / 48% | 0% / 1% | 0 | 21 / 4 / 12; 0 / 0 / 0 |
| 2 | x20 | 75% / 56% | 0 | 0% / 1% | 44% / 44% | 0% / 1% | 0 | 9 / 0 / 10; 0 / 0 / 0 |
| 4 | r = 1 (now) | 98% / 85% | 3 | 24% / 31% | 75% / 63% | 18% / 9% | 0 | 101 / 59 / 46; 6 / 7 / 2 |
| 4 | x5 | 92% / 75% | 2 | 4% / 4% | 58% / 60% | 2% / 2% | 0 | 63 / 22 / 48; 2 / 0 / 0 |
| 4 | x10 | 92% / 80% | 2 | 3% / 3% | 56% / 53% | 1% / 1% | 0 | 32 / 9 / 20; 0 / 0 / 0 |
| 4 | x20 | 75% / 61% | 2 | 0% / 1% | 53% / 51% | 1% / 1% | 0 | 12 / 2 / 12; 0 / 0 / 0 |
| 8 | r = 1 (now) | 98% / 90% | 6 | 32% / 37% | 83% / 72% | 28% / 15% | 1 | 118 / 63 / 52; 12 / 14 / 10 |
| 8 | x5 | 92% / 80% | 3 | 6% / 7% | 71% / 66% | 6% / 4% | 1 | 73 / 28 / 56; 2 / 0 / 2 |
| 8 | x10 | 92% / 84% | 7 | 4% / 5% | 61% / 61% | 5% / 2% | 0 | 41 / 12 / 27; 0 / 0 / 0 |
| 8 | x20 | 90% / 70% | 4 | 2% / 2% | 60% / 57% | 3% / 1% | 0 | 19 / 2 / 19; 0 / 0 / 0 |
| 16 | r = 1 (now) | 100% / 92% | 9 | 38% / 43% | 88% / 79% | 40% / 24% | 1 | 126 / 65 / 60; 19 / 21 / 13 |
| 16 | x5 | 98% / 84% | 7 | 9% / 10% | 79% / 72% | 11% / 6% | 1 | 84 / 33 / 64; 2 / 0 / 4 |
| 16 | x10 | 95% / 90% | 14 | 6% / 9% | 69% / 67% | 6% / 2% | 2 | 58 / 17 / 39; 3 / 0 / 0 |
| 16 | x20 | 92% / 80% | 7 | 3% / 2% | 66% / 66% | 5% / 3% | 4 | 28 / 6 / 30; 0 / 0 / 0 |
| 32 | r = 1 (now) | 100% / 95% | 13 | 47% / 57% | 92% / 86% | 50% / 34% | 6 | 158 / 73 / 68; 46 / 36 / 28 |
| 32 | x5 | 100% / 90% | 11 | 13% / 16% | 84% / 81% | 21% / 11% | 4 | 105 / 45 / 72; 7 / 1 / 12 |
| 32 | x10 | 98% / 95% | 18 | 10% / 17% | 78% / 76% | 12% / 4% | 6 | 75 / 25 / 54; 6 / 0 / 4 |
| 32 | x20 | 95% / 84% | 15 | 4% / 4% | 71% / 71% | 7% / 3% | 6 | 42 / 13 / 40; 1 / 0 / 1 |
`,r=`# AudioSet baseline before and after home calibration

FP32 v6 caches, 2 s windows, 1 s hop, no supervised hazard head. At 0h, ASC supplies thresholds and class mappings. One-shot uses one threshold crossing. N-shots selects a k-of-n rule per hazard on ASC. At 24h, only thresholds are recalibrated on the first SINS day. Each operating point targets 0.5 FA/h on its calibration set. All results use the same held-out SINS mixtures and 13.58 background hours. Fire contributes to false alarms only.

| Backbone | Rule | Site calibration | Loud | Mid | 0 dB | FA/h |
|---|---|---|---:|---:|---:|---:|
| MN01 | one-shot | 0h | 35.2% | 8.0% | 3.4% | 3.61 |
| MN01 | one-shot | 24h | 33.8% | 9.5% | 2.3% | 0.74 |
| MN01 | n-shots | 0h | 38.4% | 8.6% | 3.7% | 2.95 |
| MN01 | n-shots | 24h | 33.8% | 8.6% | 4.0% | 0.88 |
| MN02 | one-shot | 0h | 58.2% | 20.4% | 7.9% | 1.25 |
| MN02 | one-shot | 24h | 38.9% | 8.0% | 2.0% | 0.00 |
| MN02 | n-shots | 0h | 58.1% | 21.1% | 6.8% | 1.40 |
| MN02 | n-shots | 24h | 39.9% | 8.3% | 1.7% | 0.07 |
| MN04 | one-shot | 0h | 58.2% | 20.7% | 7.9% | 1.03 |
| MN04 | one-shot | 24h | 40.0% | 13.9% | 8.5% | 0.07 |
| MN04 | n-shots | 0h | 65.3% | 25.8% | 8.8% | 0.74 |
| MN04 | n-shots | 24h | 58.8% | 25.1% | 13.6% | 0.07 |

Computed using \`site_calibration\` with the ASC 8 kHz tune mix and stream, SINS first24h tune stream and SINS test mix and stream. Select budget 0.5, window 2 s and the global or site 24h result for each rule. Aggregate the scored hazards with the bands in \`scripts/site_window_report.py\`.
`,i=`# Strix 3.1 at other false-alarm budgets and splits

Produced by \`scripts/budget_allocation_experiment.py\` (2026-12-01, user request). The Strix 3.1 heads, rules and fallback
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
`,a=`# CochlScene: baseline v2's method on many places, full band (MN04 fp32, 2 s, N-shots)

CochlScene check of baseline v2's method (MN04 fp32, 2 s windows, N-shots), full band. The 2x2 experiment:
thresholds re-chosen on CochlScene Train {all 13 scenes, hospital-like scenes} and scored on CochlScene Test
{all, hospital-like}; plus no calibration (generic thresholds from TUT ASC dev). AudioSet classes and k-of-n rules
always come from TUT ASC dev (full band). CochlScene Test is the project's final test set: nothing is chosen on it.

Cells: recall per loudness band (near +20/+30 dB, mid +6/+10 dB, very far 0 dB) and false alarms per hour on CochlScene Test backgrounds (count, hours). Fire is a bonus (not in the recall).

## Summary (2026-11-27)
- **Without calibration the generic thresholds do not hold on CochlScene:** about 80 % near recall but 4.4-7.5
  false alarms per hour (fireworks 54, siren 34 in 21 h; worst scene SubwayStation 16/h). Calibrating to the
  environment is required, as on SINS.
- **2x2 at 1/h (near recall / FA per hour):** tuned on hospital-like -> tested on hospital-like **60 % / 0.76**;
  tuned on all scenes -> hospital-like 54 % / 0.76; hospital-like -> all scenes 57 % / 2.58; all -> all 51 % / 1.03.
  Tuning on the target environment gains about 6 points at the same false-alarm rate; thresholds tuned on the
  hospital-like scenes do not transfer to other places (2.5x the false alarms elsewhere).
- At 0.5/h: hospital-like -> hospital-like 54 % near, 0.45 FA/h (3 in 6.6 h).
- Per hazard (hospital-like -> hospital-like, 1/h, near): explosion 100 % (few clips), baby cry 92 %, alarm 83 %,
  dog bark 67 %, siren 67 %, glass break 57 %, fireworks 51 %, scream 45 %; fire (bonus) 12 %.
- Calibrating on all scenes costs siren (47 %) and dog bark (29 %): streets contain sirens and dogs, which push
  those thresholds up.
- Caveats: CochlScene is 10 s clips from many recorders, so this is calibration to an environment type, not to one
  install; only 6.6 h of hospital-like test background (a handful of false alarms).

## Results

| budget | thresholds chosen on | tested on | near | mid | very far | FA per hour (count) | worst scene FA/h | fire near (bonus) |
|---|---|---|---|---|---|---|---|---|
| 1/h | none (generic ASC thresholds) | all scenes | **79%** | 47% | 23% | 7.49 (160, 21.4 h) | SubwayStation 16.31 | 7% |
| 1/h | none (generic ASC thresholds) | hospital-like | **81%** | 49% | 19% | 6.66 (44, 6.6 h) | CrowdedIndoor 13.38 | 6% |
| 1/h | CochlScene Train, all scenes (169 h) | all scenes | **51%** | 21% | 9% | 1.03 (22, 21.4 h) | CrowdedIndoor 3.04 | 10% |
| 1/h | CochlScene Train, all scenes (169 h) | hospital-like | **54%** | 24% | 6% | 0.76 (5, 6.6 h) | CrowdedIndoor 3.04 | 6% |
| 1/h | CochlScene Train, hospital-like (52 h) | all scenes | **57%** | 26% | 14% | 2.58 (55, 21.4 h) | ResidentialArea 6.20 | 19% |
| 1/h | CochlScene Train, hospital-like (52 h) | hospital-like | **60%** | 27% | 9% | 0.76 (5, 6.6 h) | CrowdedIndoor 3.04 | 12% |
| 0.5/h | none (generic ASC thresholds) | all scenes | **75%** | 42% | 22% | 5.43 (116, 21.4 h) | SubwayStation 14.50 | 5% |
| 0.5/h | none (generic ASC thresholds) | hospital-like | **76%** | 44% | 18% | 4.39 (29, 6.6 h) | CrowdedIndoor 7.30 | 2% |
| 0.5/h | CochlScene Train, all scenes (169 h) | all scenes | **49%** | 19% | 5% | 0.47 (10, 21.4 h) | Street 1.87 | 6% |
| 0.5/h | CochlScene Train, all scenes (169 h) | hospital-like | **53%** | 19% | 4% | 0.30 (2, 6.6 h) | CrowdedIndoor 1.22 | 6% |
| 0.5/h | CochlScene Train, hospital-like (52 h) | all scenes | **53%** | 22% | 10% | 0.94 (20, 21.4 h) | Street 1.87 | 5% |
| 0.5/h | CochlScene Train, hospital-like (52 h) | hospital-like | **54%** | 22% | 7% | 0.45 (3, 6.6 h) | CrowdedIndoor 1.82 | 4% |

## Per hazard, budget 1/h: near recall / false alarms

| hazard | none → all scenes | none → hospital-like | CochlScene Train, all scenes → all scenes | CochlScene Train, all scenes → hospital-like | CochlScene Train, hospital-like → all scenes | CochlScene Train, hospital-like → hospital-like |
|---|---|---|---|---|---|---|
| explosion | 50% / 0 | 100% / 0 | 58% / 0 | 100% / 0 | 92% / 11 | 100% / 0 |
| glass_break | 71% / 13 | 77% / 5 | 59% / 4 | 64% / 0 | 54% / 1 | 57% / 0 |
| scream | 71% / 19 | 69% / 12 | 49% / 1 | 46% / 0 | 43% / 1 | 45% / 0 |
| alarm | 56% / 15 | 92% / 0 | 41% / 1 | 83% / 0 | 47% / 6 | 83% / 0 |
| baby_cry | 92% / 11 | 100% / 7 | 82% / 6 | 92% / 4 | 82% / 6 | 92% / 4 |
| siren | 83% / 34 | 83% / 1 | 50% / 2 | 47% / 0 | 74% / 12 | 67% / 0 |
| fire (bonus) | 7% / 2 | 6% / 0 | 10% / 4 | 6% / 0 | 19% / 14 | 12% / 0 |
| fireworks | 89% / 54 | 87% / 17 | 56% / 1 | 56% / 1 | 48% / 1 | 51% / 1 |
| dog_bark | 88% / 17 | 83% / 4 | 35% / 3 | 29% / 0 | 68% / 3 | 67% / 0 |

## Per hazard, budget 0.5/h: near recall / false alarms

| hazard | none → all scenes | none → hospital-like | CochlScene Train, all scenes → all scenes | CochlScene Train, all scenes → hospital-like | CochlScene Train, hospital-like → all scenes | CochlScene Train, hospital-like → hospital-like |
|---|---|---|---|---|---|---|
| explosion | 50% / 0 | 100% / 0 | 50% / 0 | 100% / 0 | 75% / 2 | 100% / 0 |
| glass_break | 70% / 13 | 77% / 5 | 51% / 1 | 52% / 0 | 47% / 1 | 52% / 0 |
| scream | 63% / 4 | 64% / 2 | 42% / 0 | 46% / 0 | 37% / 0 | 42% / 0 |
| alarm | 50% / 10 | 83% / 0 | 35% / 0 | 75% / 0 | 35% / 1 | 75% / 0 |
| baby_cry | 88% / 9 | 92% / 6 | 65% / 1 | 83% / 1 | 82% / 5 | 92% / 3 |
| siren | 79% / 22 | 72% / 0 | 36% / 2 | 33% / 0 | 73% / 6 | 67% / 0 |
| fire (bonus) | 5% / 2 | 2% / 0 | 6% / 4 | 6% / 0 | 5% / 4 | 4% / 0 |
| fireworks | 89% / 54 | 87% / 17 | 36% / 1 | 44% / 1 | 29% / 0 | 30% / 0 |
| dog_bark | 82% / 4 | 71% / 0 | 74% / 1 | 65% / 0 | 79% / 1 | 68% / 0 |
`,o=`# Step (b): heads on the backbone embeddings (MN04 fp32, 2 s windows, N-shots)

Heads (all trained on CochlScene Train only, as in scripts/logit_head_experiment.py; 20 % of users / event clips held
out for the weight decay): linear on the AudioSet logits (detector v3's head, retrained here), linear and MLP-128 on
\`blocks\` (pooled outputs of blocks 5/11/13/15, 192-d), linear on \`clf1\` (384-d), linear on blocks + logits.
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
`,s=`# Strix 3: longer evidence accumulation (fallback)

Produced by \`scripts/fallback_length_experiment.py\` (2026-12-01, user request). The fallback of Strix 2 / 3 alerts after primary misses when s_t + 0.7 s_(t-1) + 0.49 s_(t-2) crosses its own threshold. Here its length (3, 5, 8, 12 windows), weights (decay 0.7 per window, or equal) and values (probabilities, or log-odds) are varied; everything else of Strix 3 is fixed (heads, primary rules and thresholds, budget), and the fallback threshold is recalibrated for each variant with the same budget. "no fallback" = primary rule only. No variant is chosen here.

- Home: SINS test (13.6 h), thresholds from SINS 24 h; recall of the 8 hazards and of adult crying (loud / mid), false alarms of the 9 hazards (count and per hour). The current row reproduces the frozen Strix 3 numbers.
- Hospital-like: recall on the held-out mixtures (CochlScene user / event-clip hold-out) with heads refitted without them and thresholds recalibrated for them (calibration-user draws, mean), pooled over the events of the 9 hazards (counts in \`results.json\`); false alarms on CochlScene Val hospital-like (6.5 h, final heads, median of the draws). CochlScene Test is not used.
- Real life: alerts over the 30 YouTube recordings in use (the user removed 8 in the review app before this run) and the delay of the alarm in the VTV clip "Người phụ nữ mất con…" (label 0:08.1), hospital-like draw-2 thresholds; illustration only.

| Fallback | Home 8 hazards loud / mid | Home adult crying loud / mid | Home false alarms (per h) | Held-out 9 hazards loud / mid | Val false alarms (per h) | Real-life alerts (30 recordings) | VTV alarm delay |
|---|---|---|---|---|---|---|---|
| no fallback | 75.1% / 36.1% | 64% / 28% | 3 (0.22) | 55.8% / 33.8% | 6 (0.93) | 93 | 17 s |
| **3 windows, decay0.7, prob** (Strix 3 now) | 78.2% / 40.8% | 64% / 31% | 6 (0.44) | 62.2% / 43.8% | 8 (1.23) | 110 | 17 s |
| 5 windows, decay0.7, prob | 78.0% / 38.9% | 64% / 31% | 5 (0.37) | 61.4% / 41.0% | 6 (0.93) | 108 | 17 s |
| 8 windows, decay0.7, prob | 77.9% / 38.4% | 64% / 31% | 3 (0.22) | 61.6% / 40.5% | 6 (0.93) | 127 | 17 s |
| 12 windows, decay0.7, prob | 77.3% / 38.2% | 64% / 31% | 5 (0.37) | 61.3% / 40.3% | 7 (1.08) | 141 | 17 s |
| 3 windows, equal, prob | 77.2% / 40.0% | 64% / 31% | 6 (0.44) | 64.5% / 45.1% | 7 (1.08) | 106 | 17 s |
| 5 windows, equal, prob | 77.1% / 38.2% | 67% / 31% | 8 (0.59) | 62.2% / 40.8% | 8 (1.23) | 111 | 17 s |
| 8 windows, equal, prob | 76.5% / 37.2% | 64% / 31% | 4 (0.29) | 61.6% / 38.8% | 8 (1.23) | 112 | 17 s |
| 12 windows, equal, prob | 75.8% / 36.3% | 64% / 28% | 9 (0.66) | 61.1% / 38.6% | 11 (1.70) | 119 | 16 s |
| 3 windows, decay0.7, logit | 79.1% / 40.3% | 64% / 28% | 8 (0.59) | 64.6% / 39.7% | 7 (1.08) | 108 | 17 s |
| 5 windows, decay0.7, logit | 79.2% / 41.2% | 64% / 31% | 9 (0.66) | 64.5% / 43.1% | 6 (0.93) | 102 | 17 s |
| 8 windows, decay0.7, logit | 79.9% / 41.7% | 64% / 31% | 8 (0.59) | 63.9% / 42.9% | 6 (0.93) | 99 | 16 s |
| 12 windows, decay0.7, logit | 79.9% / 41.9% | 64% / 31% | 8 (0.59) | 64.0% / 42.9% | 6 (0.93) | 103 | 16 s |
| 3 windows, equal, logit | 79.8% / 40.5% | 64% / 28% | 6 (0.44) | 64.9% / 43.7% | 8 (1.23) | 107 | 17 s |
| 5 windows, equal, logit | 78.6% / 40.1% | 64% / 31% | 6 (0.44) | 61.3% / 40.7% | 6 (0.93) | 105 | 17 s |
| 8 windows, equal, logit | 78.5% / 38.6% | 64% / 31% | 6 (0.44) | 60.8% / 38.9% | 6 (0.93) | 114 | 17 s |
| 12 windows, equal, logit | 78.2% / 38.8% | 64% / 31% | 7 (0.52) | 61.1% / 39.6% | 8 (1.23) | 117 | 17 s |

Why the VTV alarm is not earlier with a longer memory: the fallback threshold is recalibrated for each variant, and the 24 h background has long alarm-like stretches, so a longer memory gets a higher threshold. As the average alarm probability per window the fallback needs (home thresholds): 3 windows, decay0.7 0.998; 5 windows, decay0.7 0.988; 8 windows, decay0.7 0.974; 12 windows, decay0.7 0.975; 3 windows, equal 0.998; 5 windows, equal 0.988; 8 windows, equal 0.965; 12 windows, equal 0.942. In the VTV clip the alarm score is 0.7–0.97 in 8–13 s but drops to 0.08–0.44 in 13–20 s, about 0.6 on average over 8–20 s.

Noise: the false-alarm counts are small (3 to 11), so differences of about 2 are within chance; the held-out recall of siren rests on 2 loud and 7 mid events.
`,c=`# frame_mn06 versus Strix and Bubo at 2 s / 1 s

This study checks whether the model order on dataset mixtures also holds on labelled real recordings. Strix 3.5 (MN04) and Bubo 3.5 (MN05) are the controls. The MN06 candidate is PretrainedSED's \`frame_mn06_strong_1.pt\` at the same 2 s audio window and 1 s hop used in the ESP32-S3 timing screen. [ESP32-S3 timings](../../esp32s3_latency/candidates/README.md)

## Result

A follow-up investigates calibration clips, score rankings and alternate MN06 feature readouts. [Diagnostic experiments](diagnostics/README.md)

The tested frame_mn06 configuration trails Strix on both dataset mixtures and real recordings at both budgets and sites. Bubo comes much closer to Strix on the hospital mixtures and leads on the SINS mixtures, while its recall on real recordings drops under the hospital thresholds. The frame_mn06 gap is already visible on the mixtures.

### Hospital-like thresholds

Dataset recall is class-aware over 1,700 held-out mixture events. False alarms are the median count on 6.475 hours of reviewed CochlScene Val background. Real recall is class-aware within 5 seconds on 353 events from 98 labelled recordings (99.8 minutes).

| Nominal budget per hazard | Model | Dataset recall | Val false alarms | Real recall @5 s |
|---|---|---:|---:|---:|
| 1/day | Strix 3.5 | 56.9% | 8 | 227/353 (64.3%) |
| 1/day | Bubo 3.5 | 56.2% | 3 | 178/353 (50.4%) |
| 1/day | frame_mn06 | 36.8% | 6 | 154/353 (43.6%) |
| 2/day | Strix 3.5 | 60.6% | 16 | 243/353 (68.8%) |
| 2/day | Bubo 3.5 | 61.0% | 8 | 207/353 (58.6%) |
| 2/day | frame_mn06 | 43.8% | 8 | 178/353 (50.4%) |

At the 1/day budget, frame_mn06 trails Strix by 20.1 percentage points on the mixtures and 20.7 points on real recordings. The paired recording bootstrap gives a 95% interval of −30.5 to −11.8 points for the real gap. Across all five hospital threshold draws, frame_mn06 detects 154–159 events and Strix detects 227 events in each draw. Exact-label recall within 5 seconds, with the swap allowances removed, is 41.1% for frame_mn06 and 61.5% for Strix.

At the same observed median of eight Val false alarms, frame_mn06 at 2/day scores 43.8% on the mixtures and 50.4% on real recordings. Strix at 1/day scores 56.9% and 64.3%. Those thresholds come from the preselected 1/day and 2/day budgets on CochlScene Train.

#### Real events with the 1/day hospital thresholds

| Hazard | Strix 3.5 | Bubo 3.5 | frame_mn06 |
|---|---:|---:|---:|
| Explosion / fireworks | 46/66 | 43/66 | 27/66 |
| Glass break | 7/44 | 7/44 | 0/44 |
| Scream | 35/50 | 17/50 | 27/50 |
| Alarm | 5/6 | 5/6 | 1/6 |
| Baby cry | 41/56 | 41/56 | 25/56 |
| Siren | 15/16 | 11/16 | 7/16 |
| Dog bark | 45/52 | 46/52 | 44/52 |
| Adult cry | 33/63 | 8/63 | 23/63 |

Relative to Bubo, frame_mn06 recovers more screams and adult cries. It detects fewer explosions, baby cries and sirens, and its overall recall is lower. The largest drops in detection counts relative to Strix are explosion/fireworks (19 events) and baby crying (16).

### Home thresholds

At 1/day, frame_mn06 scores 47.7% on the 2,275 SINS mixture events and 57.2% on real recordings within 5 seconds. Strix scores 52.4% and 75.6%. There are seven alarms on the 13.58-hour SINS test background for frame_mn06 and five for Strix. At 2/day, frame_mn06 scores 51.6% and 61.8% with 14 background alarms. Strix scores 55.4% and 80.5% with eight background alarms. [Exact counts and per-hazard results](results.json)

## Protocol

- **Models.** The candidate uses the timing screen's INT8 graph and native 16 kHz frontend configuration. The study exposes the existing 50-by-576 intermediate frame embeddings as an additional output. It averages each embedding channel in time and rounds back to INT8. It also takes the temporal maximum of each selected native strong logit. The same 19 direct and four crying-related classes as Strix are matched by exact AudioSet label name, yielding 599 input values for the experiment's heads.
- **Heads and decisions.** Each model uses the 3.5 training recipe, weight-decay selection rules, k-of-n confirmation, fallback and relabelling protocol. Strix and Bubo use their released final heads, their corresponding held-out build artifacts and their original feature models and frontends. The script checks the cached final head parameters against the release. Thresholds are fitted independently for every model and site using the same nominal budgets of one and two false alarms per day per hazard. Primary and fallback thresholds follow the existing calibration rules.
- **Dataset.** The home metric uses the SINS test mixtures with thresholds calibrated on the first 24 hours. The hospital-like metric averages held-out mixture recall over the same five CochlScene Train background draws with held-out heads. False alarms are counted on the SINS test background and reviewed hospital-like CochlScene Val background using final heads. [3.5 calibration protocol](../../../../src/rsed/build/sites.py)
- **Real recordings.** The final heads and their home or hospital thresholds replay the same labelled recordings and windows. The 3.5 recall rule counts a correct hazard within 5 s or 10 s. A scream/adult-cry or alarm/siren swap counts only if the labelled class also scores at least 0.9. The results include exact-label recall and any-alert recall separately. The report includes the default hospital threshold draw and recall across all five draws. Paired 95% intervals resample whole recordings 3,000 times at the frozen thresholds. Unreviewed alert episodes on these recordings are counted as alerts.
- **Scope.** These results apply to the tested detector configurations. The pretrained checkpoint, frontend and window representation all vary between the candidate and the controls. They measure accuracy in PC replay using the ESP32-compatible INT8 graph.

## Reproduce

Use the repository's prepared SINS, CochlScene and crying mixtures, the Strix and Bubo 3.5 feature caches and head build artifacts, and the 3.5 real-life PCM and cached features. Run from the repository root in the export environment. Build or locate the [exact host INT8 delegate](../../../../rsed_c/host/int8/README.md) to speed up extraction. The script checks candidate feature bytes against TFLite Micro on a fixed random sample of rows from each dataset part and windows from every real recording. The 582,046 dataset windows included 5,894 byte-exact checks, and the 5,909 real recording windows included 135 byte-exact checks.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/frame_mn06/experiment.py
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export MALLOC_ARENA_MAX=2
export RSED_INT8_DELEGATE="$PWD/build/host-int8/librsed_int8.so"
.venv-export/bin/python "$study" stage --strong-model exports/speed_test/frame_mn06_strong_int8.tflite
.venv-export/bin/python "$study" dataset --workers 12
.venv-export/bin/python "$study" real --workers 8
CUDA_VISIBLE_DEVICES= .venv/bin/python "$study" evaluate
\`\`\`

The stage command expects the exported strong-head model from the timing screen. Intermediate features and the default results file are stored under \`results/frame_mn06_accuracy/\`. [Strong-head export instructions](../../esp32s3_latency/candidates/README.md#reproduce)
`,l=`# Why the larger models can trail Strix 3.5

EfficientAT's published AudioSet mAP increases from 43.2 for MN04 to 44.3 for MN05. This is an average over the AudioSet tagging task. The project measures eight hazards in overlapping 2 s windows, with confirmed alert episodes and thresholds calibrated for roughly one or two false alarms per day per hazard. The tested \`frame_mn06_strong_1.pt\` checkpoint is a separate frame-level model with different strides, AudioSet Strong training and a native 16 kHz front end. Its upstream inference uses 10 s chunks. Width, pretraining and the downstream representation vary in this comparison. [EfficientAT results](https://github.com/fschmid56/EfficientAT#pre-trained-models) · [PretrainedSED checkpoints](https://github.com/fschmid56/PretrainedSED/releases/tag/v0.0.1) · [PretrainedSED inference](https://github.com/fschmid56/PretrainedSED/blob/main/inference.py) · [Full project accuracy comparison](../README.md)

## MN05 and the hospital calibration tail

With the frozen hospital settings, Bubo recognised 178 of 353 real events within 5 s and Strix recognised 227. Screams and adult cries account for 43 of that 49-event net gap. A prior FP32 replay still put Bubo at 48.2% and Strix at 64.9%, compared with 50.4% and 64.3% in INT8. The study that trained the Bubo heads with an extra native Screaming output moved real hospital scream recall from 34% to 38%. [FP32 results](../../../bubo_real_life/results.csv) · [Screaming-output study](../../../bubo_real_life/screaming_output_int8.csv)

The four hospital-calibration clips identified in the earlier analysis were removed from the same calibration draw for each model. Each replay uses the original final heads and relabelling, the same 98 evaluation recordings and the same CochlScene Val background. Removing the clips let Bubo recognise 24 more events, recovering 49% of its gap to Strix. The Bubo scream and adult-cry counts rose from 17 to 25 and from 8 to 24 respectively. The recovered recall came with three additional background alarms. The counterfactual uses clips selected in the earlier diagnostic and estimates their influence on this particular draw. [Original diagnosis](https://github.com/abcdef54/realtime-sound-event-detection/commit/65559b73b5151bf5847d62620e5e27aba57fea4e) · [Replayed measurements](operating_point.json)

| Model | Real hits with frozen draw | After removal | Val alarm episodes before / after |
|---|---:|---:|---:|
| Tyto 3.5 | 144/353 | 150/353 | 8 / 8 |
| Strix 3.5 | 227/353 | 227/353 | 8 / 8 |
| Bubo 3.5 | 178/353 | 202/353 | 2 / 5 |
| frame_mn06 | 154/353 | 159/353 | 5 / 6 |

Before alert confirmation, the released Bubo scream score orders held-out events about as well as Strix against hospital Val clip peaks (ROC-AUC 0.990 versus 0.988). On real screams the order reverses (0.939 versus 0.978). For adult crying, 68.3% of real events beat the top 1% background cutoff with Bubo, versus 84.1% with Strix. The ranking diagnostic uses final heads for real audio and held-out heads for mixtures. The calibration intervention and ranking measurements indicate two sources of degradation for Bubo. It assigns high scores to some benign calibration clips, and the relative scores of real vocal events also change. [Score-ranking measurements](operating_point.json)

## MN06 and the choice of features

Identical linear probe recipes were fitted on 31,367 windows of the same mixtures and benign training audio, with the original held-out split. They were applied to 1,700 held-out mixture events and 353 real events. For each hazard and event, the score is the maximum of eligible 2 s windows in the first 5 s. Negatives are maximum scores from 600 reviewed hospital-like CochlScene Val clips. ROC-AUC measures ordering across those positives and negatives. The stricter diagnostic counts events scoring above the 99th-percentile background cutoff for each hazard. The latter cutoff serves the probe and has a different operating point from deployed alarms. The table averages the eight hazards equally. [Per-hazard probe scores](pooling.json)

| Frozen feature source and readout | Held-mixture recall at 1% background clips | Real recall at 1% background clips | Real ROC-AUC |
|---|---:|---:|---:|
| Tyto 3.5 | 66.9% | 49.8% | 0.9381 |
| Strix 3.5 | 74.6% | 70.7% | 0.9512 |
| Bubo 3.5 | 78.7% | 69.2% | 0.9546 |
| frame_mn06 final time mean | 67.0% | 60.1% | 0.9536 |
| frame_mn06 final time max | 65.3% | 61.5% | 0.9546 |
| frame_mn06 four block means | 73.4% | 65.5% | 0.9302 |

For frame_mn06, the time-mean and time-max variants each read the same final 50-by-576 activation. The four-block variant reads the mean of outputs from blocks 5, 11, 13 and 15, the block positions used by Strix. All three carry the same 23 native strong logits. The experiment exposes existing INT8 tensors in the same graph. The original mean readout matched every byte on all 56,466 dataset windows and 5,909 recording windows used here. A subset also matched TFLite Micro for the three readouts.

The final mean representation orders ordinary events and background well, with real macro ROC-AUC close to Strix. Event sensitivity drops more strongly near the high-scoring background tail. Switching to the four intermediate blocks raises real sensitivity at the diagnostic cutoff by 5.4 points and mixture sensitivity by 6.5 points, while real ROC-AUC falls. Time max produces a smaller and mixed change. The choices affect which sounds stand out from background and which classes benefit. The results isolate the readout within the same MN06 checkpoint. The probes estimate feature transfer at a fixed clip-level cutoff. The effect of these alternate readouts on the complete calibrated detector, and the separate effects of frontend bandwidth and pretraining data, remain unmeasured.

Under the actual hospital calibration, removing the four Bubo-sensitive clips recovers five hits for MN06. The remaining gap to Strix is 68 events. In the native MN06 pipeline the explosion/fireworks readout is one large contributor to the misses. Before applying the alert rules, 74.2% of real explosions/fireworks beat the top 1% of Val clip scores for MN06, versus 89.4% for Strix. Substituting the already fitted explosion and fireworks linear heads, and recalibrating them with the same rules, reduces real detections from 27 to 22 out of 66 at three explosion false alarms on Val. That result covers the specific head swap and its matched observed alarm count. [Score-ranking and head intervention](operating_point.json)

## Reproduce

Run from the repo root with the caches and staged model described in the [full accuracy study](../README.md#reproduce). The operating-point script also reads the released Tyto 3.5 bundle and its matching held-out head and feature caches.

\`\`\`bash
scripts=research/benchmark_results/labelled_hazards/frame_mn06/diagnostics
export PYTHONPATH=src OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 MALLOC_ARENA_MAX=2
CUDA_VISIBLE_DEVICES= .venv/bin/python "$scripts/operating_point.py"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export RSED_INT8_DELEGATE="$PWD/build/host-int8/librsed_int8.so"
.venv-export/bin/python "$scripts/pooling.py" extract --workers 12
env OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/bin/python "$scripts/pooling.py" evaluate
\`\`\`

The scripts use local caches and write results under \`results/frame_mn06_diagnostics/\`.
`,u=`# Generation 2 heads: a linear head for every hazard, FP32 vs int8 (ESP32-S3)

Fire disabled (8 hazards). Heads: linear, on the pooled block features + the detectors' AudioSet logits, trained on CochlScene Train (strix_compact_train recipe) for the 7 hazards with training events; baby cry always uses its AudioSet output (no training events). int8 = the exact board feature models (\`exports/features\`, TFLite Micro reference kernels, bit-exact with the board), heads in float on the dequantised int8 features. Every variant recalibrates all thresholds on its own scores over the first 24 h of SINS (0.5 false alarms per hour per branch, split over 8 hazards) and keeps the k-of-n rules and fallback of Strix 1 / Tyto 1. Test: 13.58 h of home background and the SINS mixtures. Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream).

| Model | Variant | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | FP32, heads: glass break, scream | 63.6% | 20.9% | 5.9% | 5 | 0.37 |
| Tyto | FP32, heads: all 7 | 59.9% | 21.7% | 5.6% | 3 | 0.22 |
| Tyto | int8, heads: glass break, scream | 59.9% | 20.1% | 7.9% | 10 | 0.74 |
| Tyto | int8, heads: all 7 | 59.4% | 19.5% | 4.2% | 4 | 0.29 |
| Tyto | int8, heads: glass break, scream (heads trained on int8) | 60.2% | 20.1% | 7.9% | 13 | 0.96 |
| Tyto | int8, heads: all 7 (heads trained on int8) | 61.6% | 22.1% | 6.5% | 7 | 0.52 |
| Strix | FP32, heads: glass break, scream | 77.3% | 39.8% | 17.2% | 7 | 0.52 |
| Strix | FP32, heads: all 7 | 76.9% | 39.3% | 10.7% | 7 | 0.52 |
| Strix | int8, heads: glass break, scream | 74.0% | 35.7% | 13.0% | 7 | 0.52 |
| Strix | int8, heads: all 7 | 73.5% | 36.2% | 7.3% | 6 | 0.44 |
| Strix | int8, heads: glass break, scream (heads trained on int8) | 75.1% | 36.2% | 13.6% | 7 | 0.52 |
| Strix | int8, heads: all 7 (heads trained on int8) | 72.8% | 35.6% | 8.8% | 5 | 0.37 |

## Loud recall per hazard (false alarms in brackets)

| Model | Hazard | FP32, heads: glass break, scream | FP32, heads: all 7 | int8, heads: glass break, scream | int8, heads: all 7 | int8, heads: glass break, scream (heads trained on int8) | int8, heads: all 7 (heads trained on int8) |
|---|---|---:|---:|---:|---:|---:|---:|
| Tyto | explosion | 91.7% (0) | 83.3% (0) | 83.3% (0) | 66.7% (0) | 83.3% (0) | 66.7% (0) |
| Tyto | glass_break | 31.7% (1) | 31.7% (1) | 35.5% (1) | 35.5% (1) | 39.2% (1) | 39.2% (1) |
| Tyto | scream | 79.1% (1) | 79.1% (1) | 75.3% (1) | 75.3% (1) | 73.1% (4) | 73.1% (4) |
| Tyto | alarm | 32.4% (1) | 50.0% (0) | 35.3% (4) | 52.9% (0) | 35.3% (4) | 50.0% (0) |
| Tyto | baby_cry (no head) | 52.5% (1) | 52.5% (1) | 52.5% (2) | 52.5% (2) | 52.5% (2) | 52.5% (2) |
| Tyto | siren | 84.0% (0) | 50.0% (0) | 89.4% (0) | 52.1% (0) | 89.4% (0) | 61.7% (0) |
| Tyto | fireworks | 74.3% (1) | 66.4% (0) | 68.6% (1) | 57.9% (0) | 68.6% (1) | 56.4% (0) |
| Tyto | dog_bark | 69.1% (0) | 72.8% (0) | 51.2% (1) | 77.2% (0) | 51.2% (1) | 83.3% (0) |
| Strix | explosion | 83.3% (0) | 58.3% (1) | 100.0% (0) | 75.0% (0) | 100.0% (0) | 41.7% (0) |
| Strix | glass_break | 67.2% (3) | 67.2% (3) | 58.1% (1) | 58.1% (1) | 65.6% (1) | 65.6% (1) |
| Strix | scream | 80.8% (1) | 80.8% (1) | 89.0% (2) | 89.0% (2) | 86.3% (2) | 86.3% (2) |
| Strix | alarm | 41.2% (0) | 58.8% (0) | 52.9% (0) | 64.7% (0) | 52.9% (0) | 73.5% (1) |
| Strix | baby_cry (no head) | 85.0% (0) | 85.0% (0) | 57.5% (0) | 57.5% (0) | 57.5% (0) | 57.5% (0) |
| Strix | siren | 94.7% (2) | 92.6% (2) | 95.7% (4) | 90.4% (3) | 95.7% (4) | 78.7% (1) |
| Strix | fireworks | 74.3% (0) | 72.9% (0) | 72.1% (0) | 60.7% (0) | 72.1% (0) | 56.4% (0) |
| Strix | dog_bark | 82.7% (1) | 81.5% (0) | 71.0% (0) | 80.9% (0) | 71.0% (0) | 82.7% (0) |

Loud events per hazard: explosion 12, glass break 186, scream 182, alarm 34, baby cry 40, siren 94, fireworks 140, dog bark 162. Hazards with few events (explosion, alarm, baby cry) swing by several points for one or two events.

## What it shows

- **Heads for all 7 hazards do not help overall,** in FP32 or in int8. Loud recall is about the same or 0.5–2 points lower, 0 dB recall drops (Strix 17.2 → 10.7% in FP32), and false alarms fall slightly. Per hazard the effect is mixed:
  - heads help **alarm** (Strix FP32 41 → 59%, int8 53 → 65–74%) and recover **dog bark** in int8 (71 → 81–83%);
  - they hurt **siren** (int8-trained: 96 → 79%), **fireworks** (72 → 56–61%) and **explosion** (only 12 events).
  - Choosing a head per hazard from these SINS numbers would tune on the test set, so any per-hazard choice must be made on CochlScene Val, as it was for Generation 1.
- **Training the heads on the int8 features helps a little, where heads are used.** Strix glass break recovers from 58.1% to 65.6% (FP32 67.2%). The glass break + scream variant goes from 74.0 to 75.1% loud with the same 7 false alarms. Tyto glass break goes from 35.5 to 39.2%.
- **The best int8 Strix here is heads for glass break + scream, trained on int8: 75.1 / 36.2 / 13.6% with 7 false alarms (0.52/h).** The same variant in FP32 gives 77.3 / 39.8 / 17.2% with 7 false alarms. So int8 costs about 2 / 4 / 4 points and no false alarms.
- **The int8 calibration set moves the trade-off between hazards.** Compared with the first int8 run (\`strix_int8_board_24h.md\`: neutral calibration, heads inside the int8 graph, fire still on), the new calibration with hazard sounds:
  - cuts Strix's false alarms from 13 to 7;
  - but raises the int8 background scores of baby cry, dog bark and alarm. Their 24 h thresholds rise (baby cry 0.086 → 0.245) and their recall falls (baby cry 77.5 → 57.5%, dog bark 79.6 → 71.0%, alarm 61.8 → 52.9%).
  - The two runs also differ in the fire budget and where the heads run, so this comparison is indicative. Choosing the calibration set is itself a lever, and could be selected on CochlScene Val.
- **Baby cry (no head, 40 events) is the largest single int8 loss for Strix:** 85.0% in FP32 against 57.5% in int8 with this calibration.

## Choosing heads per hazard on validation

The Generation 1 rule keeps a hazard's head when its average precision on the CochlScene user hold-out beats the hazard's AudioSet columns (\`select\` stage, heads refit on the training users only; \`gen2_heads/validation_selection.json\`). **On that hold-out the head wins for every hazard,** in FP32 and in int8, for both models. For Strix int8 the AP of head vs AudioSet is: explosion 0.320 vs 0.277, alarm 0.558 vs 0.202, siren 0.507 vs 0.201, fireworks 0.571 vs 0.482, dog bark 0.743 vs 0.574. So the rule selects "heads: all 7", which is worse on the SINS home test than heads for glass break and scream only.

The heads are trained and validated on the same kind of data (FSD50K dev events mixed into CochlScene scenes), so the hold-out cannot show where they fail on a home recording. Adding only the heads that look better on SINS (alarm, dog bark) would be a choice made on the test set. A fair per-hazard choice needs validation data that resembles the deployment site, for example training events mixed into the site's own first 24 h.

## Heads for glass break, scream, alarm and dog bark (chosen with knowledge of the SINS test)

At the user's request, heads for alarm and dog bark were added to glass break and scream; the other four hazards use their AudioSet outputs. Heads were trained on the matching features (FP32 or int8), with the same protocol as above (\`scripts/hazard_heads_alarm_dogbark.py\`).

| Model | Variant | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | FP32, heads: glass break, scream, alarm, dog bark | 65.1% | 25.8% | 7.6% | 4 | 0.29 |
| Tyto | int8, heads: glass break, scream, alarm, dog bark (trained on int8) | 66.9% | 27.1% | 10.7% | 8 | 0.59 |
| Strix | FP32, heads: glass break, scream, alarm, dog bark | 77.8% | 40.0% | 16.1% | 6 | 0.44 |
| Strix | int8, heads: glass break, scream, alarm, dog bark (trained on int8) | 78.1% | 40.2% | 15.3% | 8 | 0.59 |

Strix int8 loud recall per hazard: alarm 73.5%, dog bark 82.7%, siren 95.7%, baby cry 57.5%.

**These numbers are optimistic.** Alarm and dog bark were chosen because their heads looked better on this SINS test. The CochlScene hold-out would have chosen heads for all 7 hazards, which is worse on SINS. The choice should be confirmed on separate data, for example training events mixed into a site's own first 24 h, before it is reported as a result.

Produced by \`scripts/hazard_heads_int8_experiment.py\`; numbers in \`gen2_heads_int8.json\`, heads in \`gen2_heads/\`.
`,d=`# Generation 2 on hospital-like CochlScene (frozen models, reporting only)

Strix 2 / Tyto 2 (heads for glass break, scream, alarm, siren, dog bark) and their All variants (heads for all 7 trainable hazards), frozen in \`src/rsed/metadata/hazard_models/gen2_int8_site24h.json\`. int8 = the board feature model + int8-trained heads; FP32 reference = same backbone in FP32 + FP32-trained heads with the same head choices. Thresholds recalibrated on 24 h of hospital-like CochlScene Train background (6 h each of Cafe, CrowdedIndoor, Elevator, Restaurant; 5 seeded draws; medians, false-alarm range in brackets), as in \`strix_hospital_calibration_fp32.md\`. Test: hospital-like CochlScene Test, 6.61 h of background and the hazard mixtures. **CochlScene Test was used with the user's permission (2026-11-29) only to report these frozen models; nothing was chosen on it.** Rules, fallback and budget (0.5 false alarms per hour per branch, split over 8 hazards) are the frozen models'. Fire is disabled. Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream).

| Model | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---:|---:|---:|---:|---:|
| Tyto 2 FP32 reference | 57.6% | 21.4% | 8.2% | 10 (8–12) | 1.51 |
| Tyto 2 int8 | 59.1% | 22.4% | 7.3% | 7 (6–8) | 1.06 |
| Tyto 2 int8, SINS home thresholds (no recalibration) | 86.4% | 58.6% | 22.7% | 124 | 18.76 |
| Tyto 2 All FP32 reference | 59.1% | 20.4% | 8.2% | 5 (2–6) | 0.76 |
| Tyto 2 All int8 | 61.0% | 24.0% | 7.3% | 4 (4–5) | 0.61 |
| Strix 2 FP32 reference | 71.6% | 44.7% | 20.0% | 7 (6–12) | 1.06 |
| Strix 2 int8 | 70.5% | 41.8% | 18.2% | 5 (3–19) | 0.76 |
| Strix 2 int8, SINS home thresholds (no recalibration) | 86.7% | 63.2% | 31.8% | 93 | 14.07 |
| Strix 2 All FP32 reference | 73.5% | 45.4% | 20.9% | 8 (7–16) | 1.21 |
| Strix 2 All int8 | 72.3% | 43.4% | 19.1% | 6 (4–19) | 0.91 |

## Loud recall per hazard (median over the 5 draws)

| Hazard | Tyto 2 FP32 reference | Tyto 2 int8 | Tyto 2 All FP32 reference | Tyto 2 All int8 | Strix 2 FP32 reference | Strix 2 int8 | Strix 2 All FP32 reference | Strix 2 All int8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| explosion | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| glass_break | 32.3% | 32.3% | 32.3% | 32.3% | 63.1% | 56.9% | 63.1% | 56.9% |
| scream | 54.5% | 65.5% | 54.5% | 65.5% | 67.3% | 72.7% | 67.3% | 72.7% |
| alarm | 100.0% | 71.4% | 100.0% | 71.4% | 100.0% | 100.0% | 100.0% | 100.0% |
| baby_cry | 83.3% | 83.3% | 83.3% | 83.3% | 91.7% | 91.7% | 91.7% | 91.7% |
| siren | 92.6% | 88.9% | 92.6% | 88.9% | 88.9% | 85.2% | 88.9% | 85.2% |
| fireworks | 58.8% | 60.8% | 60.8% | 64.7% | 60.8% | 58.8% | 66.7% | 68.6% |
| dog_bark | 58.1% | 65.1% | 58.1% | 65.1% | 79.1% | 76.7% | 79.1% | 76.7% |

Loud test events per hazard (hospital-like scenes): explosion 4, glass break 65, scream 55, alarm 7, baby cry 12, siren 27, fireworks 51, dog bark 43. Explosion, alarm and baby cry rest on a handful of events.

## What it shows

- **Strix 2 int8 in hospital-like scenes: 70.5 / 41.8 / 18.2% recall with 5 false alarms in 6.6 h (0.76 per hour).** Strix 2 All int8: 72.3 / 43.4 / 19.1% with 6 (0.91 per hour).
- **int8 costs little in hospital-like scenes.** Against the FP32 references it loses about 1 point loud, 2–3 mid and 2 at 0 dB, with the same or fewer false alarms. Tyto 2 int8 is even slightly above its FP32 reference.
- **The All variants are slightly better here** (+1.8 points loud for Strix, +1.9 for Tyto), mostly through fireworks. On the SINS home test, the main models were better. This agrees with the CochlScene hold-out, which preferred heads for every hazard.
- **Calibrating on the deployment environment is required.** With the frozen SINS home thresholds, Strix 2 int8 gives 93 false alarms in 6.6 h (14 per hour) and Tyto 2 int8 gives 124. This confirms \`strix_site_transfer.md\`.
- **One calibration draw (seed 3) is much worse:** 19 false alarms, 8 from glass break and 9 from baby cry. The median hides it. With 24 h of pooled crowdsourced clips, the choice of calibration audio matters; a real site's own first day may behave differently.
- **Compared with Generation 1:** MN04 Strix base (FP32, 9 hazards, ASC rules; \`strix_site_transfer.md\`) gave 69.2 / 35.4 / 10.8% with 7 false alarms on the same test. Strix 2 int8 is higher on every band with fewer false alarms. The protocols differ in rules and hazard list, so this is indicative only.

Produced by \`scripts/gen2_hospital_report.py\`; per-draw numbers in \`gen2_hospital_cochlscene.json\`.
`,f=`# Generation 3 heads: 7 hazards + baby cry + adult crying, 2 s / 3 s context, 4 new AudioSet inputs

Produced by \`scripts/gen3_heads.py\` on the features of \`scripts/gen3_features.py\` (protocol in its docstring). Medians over the five hospital-like calibration draws; home = SINS 24 h. Loud = +20/+30 dB, mid = +6/+10 dB (+12 scream), FA = alert episodes of the 8 hazards → with adult crying (9). Test numbers (SINS test, CochlScene Test hospital-like, VTV) are reported, never used to choose.

Test events (loud / mid): home 8 hazards 850 / 981, baby cry 40 / 80, adult crying 36 / 36 (13.6 h of background); hospital-like 8 hazards 264 / 304, baby cry 12 / 28, adult crying 36 / 36 (6.6 h). With a few dozen events per class one event moves a class's recall by several points; false alarm counts are Poisson (about 3.7 expected per 6.5 h at the budget).

**Selection rule (fixed before run 2):** among the trained variants with their own rules, the highest held-out recall mean 9 with CochlScene Val hospital-like FA ≤ 7. Selected: **D3-3s_all**. The frozen-rules table is a diagnostic (same heads, the Strix 2.1 rules and sources), not used to choose.

The same rule inside each direction picks: D0 → D0-2s, D1 → D1-3s_long, D2 → D2-3s_long, D3 → D3-3s_all.
## One variant per direction (same rule inside each direction) next to the baselines

| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |
|---|---|---|---|---|---|---|---|---|---|
| D0-2s | 72.6% / 32.4% | 3 → 5 | 80.3% / 47.0% | 7 → 7 | 7 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D1-3s_long | 73.3% / 34.6% | 4 → 6 | 78.8% / 46.4% | 4 → 4 | 3 | 85%, 40% / 83%, 57% | 61%, 25% / 44%, 14% | 20% / 33% | 6/7 |
| D2-3s_long | 74.8% / 39.7% | 7 → 8 | 82.2% / 49.0% | 10 → 10 | 4 | 60%, 41% / 92%, 54% | 58%, 11% / 44%, 22% | 75% / 75% | 5/7 |
| D3-3s_all | 71.8% / 31.5% | 1 → 3 | 78.0% / 46.1% | 7 → 7 | 5 | 85%, 41% / 75%, 46% | 61%, 19% / 31%, 8% | 8% / 0% | 3/7 |
| baseline-Strix 2.1 | 76.6% / 37.5% | 3 → 5 | 80.7% / 49.0% | 9 → 9 | 8 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 64%, 31% / 53%, 19% | 55% / 67% | 5/7 |

Notes:

* The baselines' heads (Generation 2 / Strix 2.1) were trained on 150,000 random CochlScene Train windows of every user, including this protocol's calibration users, and on mixtures of every user: their hospital-like thresholds are calibrated on audio the heads were trained on, which tilts the hospital-like columns toward them. Home (SINS) is the clean baseline vs Generation 3 comparison.
* Every output is an independent logistic regression on the same inputs; each head's standardisation folds into its weights (W/std, b - (mean/std)·W). Any set of outputs (separately or jointly trained, 2 s or 3 s) ships as one linear layer over [x_t, mean(x_t-1, x_t)] with zero rows for the 2 s columns (checked on D3-3s_long: 430 × 9, max logit difference 1e-5). Joint training only changes which negatives each column sees.
* The frozen-rules diagnostic shows that re-choosing the rules on the hospital-like hold-out costs recall at home (D0-2s 72.6 % own rules vs 75.4 % frozen, D0-3s_long 72.4 % vs 76.9 %, baseline 76.6 %); the remaining head gap is mostly at mid level.
* Weight decay: with the grid extended the hold-out AP picks the new top value (0.1) for most outputs, but D0-2s home recall fell from 74.2 % (run 1, 0.01) to 72.6 %: hold-out AP does not track SINS here.
* pos_weight hits its 200 clamp on every output (negative/positive ratios about 290-1700 with all 517k background windows); the Generation 2 trainer, with 150k background windows, was clamped less.
* The same variant moved by up to about 3 points between run 1 and run 2 (e.g. D3-3s_long home 72.5 % → 75.4 %), so 2-3 point gaps between variants are within training / choice noise.

## Each variant with its own rules and sources (chosen on the hold-out)

| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |
|---|---|---|---|---|---|---|---|---|---|
| D0-2s | 72.6% / 32.4% | 3 → 5 | 80.3% / 47.0% | 7 → 7 | 7 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D0-3s_all | 70.2% / 31.1% | 1 → 3 | 79.9% / 44.4% | 5 → 5 | 6 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 72% / 75% | 5/7 |
| D0-3s_long | 72.4% / 32.5% | 2 → 4 | 80.3% / 46.4% | 6 → 6 | 5 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D1-2s | 72.8% / 34.6% | 6 → 8 | 79.2% / 45.7% | 4 → 4 | 5 | 90%, 50% / 75%, 46% | 61%, 25% / 44%, 14% | 20% / 33% | 5/7 |
| D1-3s_all | 70.7% / 36.2% | 1 → 3 | 82.6% / 45.7% | 6 → 6 | 1 | 85%, 40% / 83%, 57% | 61%, 25% / 44%, 14% | 20% / 8% | 6/7 |
| D1-3s_long | 73.3% / 34.6% | 4 → 6 | 78.8% / 46.4% | 4 → 4 | 3 | 85%, 40% / 83%, 57% | 61%, 25% / 44%, 14% | 20% / 33% | 6/7 |
| D2-2s | 74.9% / 37.0% | 6 → 8 | 83.3% / 50.0% | 12 → 12 | 9 | 60%, 41% / 92%, 54% | 58%, 19% / 33%, 19% | 75% / 75% | 4/7 |
| D2-3s_all | 74.6% / 37.0% | 4 → 5 | 81.8% / 47.7% | 9 → 9 | 3 | 60%, 41% / 92%, 54% | 58%, 11% / 42%, 19% | 68% / 83% | 5/7 |
| D2-3s_long | 74.8% / 39.7% | 7 → 8 | 82.2% / 49.0% | 10 → 10 | 4 | 60%, 41% / 92%, 54% | 58%, 11% / 44%, 22% | 75% / 75% | 5/7 |
| D3-2s | 76.6% / 37.9% | 7 → 9 | 82.6% / 52.0% | 6 → 6 | 10 | 90%, 56% / 75%, 46% | 67%, 19% / 31%, 11% | 10% / 8% | 3/7 |
| D3-3s_all | 71.8% / 31.5% | 1 → 3 | 78.0% / 46.1% | 7 → 7 | 5 | 85%, 41% / 75%, 46% | 61%, 19% / 31%, 8% | 8% / 0% | 3/7 |
| D3-3s_long | 75.4% / 35.7% | 3 → 5 | 81.8% / 50.3% | 3 → 3 | 7 | 85%, 41% / 75%, 46% | 61%, 19% / 31%, 8% | 10% / 8% | 3/7 |
| D3-2s-no4 | 74.7% / 36.7% | 5 → 8 | 83.0% / 51.3% | 7 → 7 | 7 | 90%, 56% / 75%, 46% | 58%, 22% / 28%, 11% | 10% / 8% | 2/7 |
| D3-3s_all-no4 | 71.2% / 32.4% | 2 → 4 | 78.8% / 46.7% | 7 → 7 | 6 | 80%, 35% / 75%, 50% | 58%, 22% / 28%, 8% | 8% / 0% | 3/7 |
| D3-3s_long-no4 | 73.2% / 34.3% | 4 → 7 | 81.4% / 50.3% | 4 → 4 | 5 | 80%, 35% / 75%, 50% | 58%, 22% / 28%, 8% | 10% / 8% | 5/7 |
| baseline-Strix 2.1 | 76.6% / 37.5% | 3 → 5 | 80.7% / 49.0% | 9 → 9 | 8 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 64%, 31% / 53%, 19% | 55% / 67% | 5/7 |

## Diagnostic: the same heads with the frozen Strix 2.1 rules and sources (explosion, fireworks = AudioSet), thresholds recalibrated; baselines repeated for comparison

| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |
|---|---|---|---|---|---|---|---|---|---|
| D0-2s | 75.4% / 33.9% | 3 → 5 | 78.4% / 47.0% | 6 → 6 | 7 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 70% / 75% | 5/7 |
| D0-3s_all | 70.2% / 30.5% | 0 → 2 | 80.3% / 44.4% | 9 → 9 | 6 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 70% / 75% | 6/7 |
| D0-3s_long | 76.9% / 35.3% | 3 → 5 | 78.0% / 46.1% | 7 → 7 | 5 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 70% / 75% | 6/7 |
| D1-2s | 71.4% / 32.3% | 3 → 5 | 77.7% / 45.4% | 5 → 5 | 4 | 92%, 51% / 75%, 50% | 61%, 25% / 44%, 14% | 15% / 33% | 5/7 |
| D1-3s_all | 72.8% / 36.6% | 2 → 4 | 79.2% / 45.1% | 6 → 6 | 4 | 90%, 48% / 75%, 54% | 61%, 25% / 44%, 14% | 18% / 8% | 6/7 |
| D1-3s_long | 72.0% / 33.3% | 3 → 5 | 78.0% / 46.4% | 4 → 4 | 5 | 90%, 48% / 75%, 54% | 61%, 25% / 44%, 14% | 15% / 33% | 6/7 |
| D2-2s | 76.8% / 37.5% | 6 → 8 | 79.5% / 47.4% | 11 → 11 | 7 | 57%, 31% / 92%, 43% | 58%, 19% / 33%, 19% | 75% / 75% | 4/7 |
| D2-3s_all | 72.4% / 33.1% | 2 → 3 | 79.9% / 43.1% | 10 → 10 | 3 | 57%, 31% / 92%, 43% | 58%, 11% / 42%, 19% | 68% / 83% | 5/7 |
| D2-3s_long | 76.4% / 37.6% | 6 → 7 | 79.5% / 47.0% | 10 → 10 | 4 | 57%, 31% / 92%, 43% | 58%, 11% / 44%, 22% | 75% / 75% | 5/7 |
| D3-2s | 75.9% / 36.7% | 4 → 8 | 78.4% / 49.3% | 4 → 4 | 7 | 92%, 60% / 75%, 50% | 69%, 25% / 36%, 11% | 10% / 8% | 4/7 |
| D3-3s_all | 73.8% / 31.3% | 1 → 3 | 75.8% / 43.8% | 7 → 7 | 8 | 90%, 49% / 67%, 43% | 61%, 19% / 31%, 8% | 8% / 0% | 3/7 |
| D3-3s_long | 76.8% / 35.7% | 4 → 6 | 77.7% / 48.0% | 3 → 3 | 6 | 90%, 49% / 67%, 43% | 61%, 19% / 31%, 8% | 10% / 8% | 3/7 |
| D3-2s-no4 | 74.4% / 36.3% | 4 → 8 | 78.0% / 48.4% | 5 → 5 | 5 | 92%, 57% / 75%, 50% | 58%, 22% / 28%, 11% | 10% / 8% | 3/7 |
| D3-3s_all-no4 | 73.2% / 32.4% | 1 → 3 | 76.1% / 43.1% | 7 → 7 | 8 | 90%, 42% / 67%, 43% | 56%, 25% / 25%, 8% | 8% / 0% | 2/7 |
| D3-3s_long-no4 | 74.9% / 34.9% | 4 → 6 | 76.9% / 47.4% | 4 → 4 | 5 | 90%, 42% / 67%, 43% | 56%, 25% / 25%, 8% | 10% / 8% | 2/7 |
| baseline-Strix 2.1 | 76.6% / 37.5% | 3 → 5 | 80.7% / 49.0% | 9 → 9 | 8 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 64%, 31% / 53%, 19% | 55% / 67% | 5/7 |

## Per-hazard loud recall (home / hospital), own rules

| Variant | explosion | glass_break | scream | alarm | baby_cry | siren | fireworks | dog_bark |
|---|---|---|---|---|---|---|---|---|
| D0-2s | 100% / 100% | 51% / 83% | 79% / 69% | 56% / 100% | 60% / 92% | 78% / 85% | 68% / 63% | 96% / 100% |
| D0-3s_all | 25% / 100% | 46% / 72% | 85% / 67% | 59% / 100% | 60% / 92% | 76% / 89% | 60% / 76% | 96% / 98% |
| D0-3s_long | 100% / 100% | 51% / 83% | 79% / 69% | 59% / 100% | 60% / 92% | 74% / 89% | 68% / 63% | 96% / 98% |
| D1-2s | 100% / 100% | 39% / 78% | 85% / 76% | 62% / 100% | 90% / 75% | 82% / 89% | 67% / 57% | 94% / 100% |
| D1-3s_all | 75% / 75% | 41% / 83% | 82% / 73% | 71% / 86% | 85% / 83% | 81% / 89% | 58% / 76% | 93% / 98% |
| D1-3s_long | 100% / 100% | 39% / 78% | 85% / 76% | 85% / 86% | 85% / 83% | 81% / 89% | 67% / 57% | 93% / 98% |
| D2-2s | 100% / 100% | 50% / 82% | 86% / 80% | 71% / 100% | 60% / 92% | 81% / 89% | 69% / 67% | 95% / 100% |
| D2-3s_all | 100% / 100% | 61% / 78% | 79% / 76% | 59% / 100% | 60% / 92% | 85% / 85% | 64% / 73% | 94% / 95% |
| D2-3s_long | 100% / 100% | 50% / 82% | 86% / 80% | 59% / 100% | 60% / 92% | 85% / 85% | 69% / 67% | 94% / 95% |
| D3-2s | 100% / 100% | 58% / 80% | 81% / 76% | 74% / 100% | 90% / 75% | 87% / 81% | 62% / 80% | 94% / 95% |
| D3-3s_all | 67% / 75% | 61% / 78% | 66% / 69% | 65% / 100% | 85% / 75% | 88% / 78% | 58% / 73% | 91% / 93% |
| D3-3s_long | 100% / 100% | 58% / 80% | 81% / 76% | 65% / 100% | 85% / 75% | 88% / 78% | 62% / 80% | 91% / 93% |
| D3-2s-no4 | 100% / 100% | 54% / 80% | 78% / 75% | 71% / 100% | 90% / 75% | 85% / 89% | 61% / 78% | 95% / 98% |
| D3-3s_all-no4 | 67% / 75% | 63% / 78% | 66% / 71% | 62% / 100% | 80% / 75% | 86% / 78% | 55% / 73% | 91% / 95% |
| D3-3s_long-no4 | 100% / 100% | 54% / 80% | 78% / 75% | 62% / 100% | 80% / 75% | 86% / 78% | 61% / 78% | 91% / 95% |
| baseline-Strix 2.1 | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 57% / 92% | 83% / 93% | 72% / 67% | 85% / 84% |
| baseline-Strix 2.1 + baby head | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 92% / 83% | 83% / 93% | 72% / 67% | 85% / 84% |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 92% / 83% | 83% / 93% | 72% / 67% | 85% / 84% |

## Selection numbers (no test data)

Hold-out average precision of the head outputs (CochlScene user / event-clip hold-out, head refitted without it); held-out recall = recall of the held-out mixtures (all levels, 0 to +30 dB) at the thresholds of the five calibration draws (held-out head), with the rule chosen on it (own) or the frozen Strix 2.1 rules; CochlScene Val hospital-like false alarms (9 hazards). AP mean 7 = the 7 hazards every variant trains, on the variant's own hold-out windows (D1-D3 add their crying mixtures' hold-out as extra negatives), so it compares contexts within a direction, not directions; the held-out recall uses the same mixtures, thresholds and calibration windows in every variant. Where a variant has no head for baby cry (AudioSet output 23) or adult crying (the frozen Strix 2.1 crying head, trained on every crying clip, so its held-out recall is optimistic) the AP column is empty. Baselines use their frozen rules and were trained on the hold-out, so they have no held-out numbers.

| Variant | AP mean 7 | AP baby cry | AP adult crying | Held-out recall mean 9 (own rules) | baby cry | adult crying | Held-out recall mean 9 (frozen rules) | Val FA own / frozen |
|---|---|---|---|---|---|---|---|---|
| D0-2s | 0.516 |  |  | 0.495 | 0.337 | 0.458 | 0.435 | 7 / 7 |
| D0-3s_all | 0.547 |  |  | 0.484 | 0.337 | 0.458 | 0.434 | 6 / 6 |
| D0-3s_long | 0.526 |  |  | 0.480 | 0.337 | 0.458 | 0.418 | 5 / 5 |
| D1-2s | 0.484 | 0.710 |  | 0.497 | 0.394 | 0.458 | 0.472 | 5 / 4 |
| D1-3s_all | 0.537 | 0.734 |  | 0.488 | 0.501 | 0.458 | 0.465 | 1 / 4 |
| D1-3s_long | 0.516 | 0.734 |  | 0.515 | 0.503 | 0.458 | 0.487 | 3 / 5 |
| D2-2s | 0.509 |  | 0.425 | 0.527 | 0.337 | 0.388 | 0.414 | 9 / 7 |
| D2-3s_all | 0.521 |  | 0.434 | 0.477 | 0.337 | 0.425 | 0.434 | 3 / 3 |
| D2-3s_long | 0.515 |  | 0.434 | 0.500 | 0.337 | 0.425 | 0.440 | 4 / 4 |
| D3-2s | 0.468 | 0.612 | 0.324 | 0.502 | 0.432 | 0.463 | 0.419 | 10 / 7 |
| **D3-3s_all** | 0.491 | 0.659 | 0.331 | 0.516 | 0.500 | 0.477 | 0.468 | 5 / 8 |
| D3-3s_long | 0.479 | 0.660 | 0.330 | 0.501 | 0.502 | 0.474 | 0.470 | 7 / 6 |
| D3-2s-no4 | 0.469 | 0.617 | 0.292 | 0.482 | 0.429 | 0.341 | 0.420 | 7 / 5 |
| D3-3s_all-no4 | 0.486 | 0.660 | 0.286 | 0.514 | 0.476 | 0.472 | 0.476 | 6 / 8 |
| D3-3s_long-no4 | 0.474 | 0.660 | 0.286 | 0.499 | 0.476 | 0.467 | 0.475 | 5 / 5 |
| baseline-Strix 2.1 |  |  |  |  |  |  |  | 8 |
| baseline-Strix 2.1 + baby head |  |  |  |  |  |  |  | 8 |
| baseline-Strix 2.1 + baby head + 4-logit crying head |  |  |  |  |  |  |  | 8 |

Weight decay grid [0.0, 0.0001, 0.001, 0.01, 0.03, 0.1]; per output choices, positives and pos_weight (clamped at 200) are in results.json and heads/<variant>.npz (meta).
`,p=`# Strix 3.6 glass retraining after interval review

Keep Strix 3.6 as the reference. None of the three changes reliably gained five percentage points of timely
glass recall at a matched calibration budget. Adding positives helped on isolated shatters. Adding negatives
and ordinary audio together reduced some false alerts at home, with a substantial loss on real events.
The [follow-up experiment](separate.md) separates these additions and tests all eight hazards.
A [matched training study](hospital.md) compares A and B on four versus 13 scenes with separate calibration users.
The [normal head study](normal.md) uses B on 13 scenes for Hospital and evaluates SINS and CochlScene backgrounds.
The [combined experiment](combined.md) tests normal negatives and N1 together after separating background users.
The [Strix 3.8 candidate comparison](components.md) evaluates eight combinations of frozen heads in both profiles.

## What changed

Only the glass linear head was fitted. All arms use the shipping MN04 INT8 features, the same 221 inputs,
222 parameters, training recipe and 2 s windows at 1 s hops. Other hazards and shipped bundles are unchanged.
The experimental [heads](heads/) store the fitted parameters before calibration.

| Arm | Training data | Windows | Glass positives |
|---|---|---:|---:|
| A | Original recipe, exact reproduction of the shipped head | 218,419 | 2,145 |
| B | A with reviewed timing and labels | 218,368 | 1,669 |
| C | B plus 72 new shattering intervals | 219,088 | 2,389 |
| D | C plus 83 hard negatives and 109 ordinary intervals | 221,449 | 2,389 |

[The review snapshot](segments.csv) has 555 train and 83 validation intervals. The split groups intervals
by original recording. Each row carries its own label. Unflagged clips retain their original bounds.
The earlier [audit](../glass_sources/README.md) counted 540 positive windows from clips first marked negative.
The second pass changed the verdict on 15 FSD50K clips, including two with both kinds of sound.
For B, map each old positive back through the original crop on the 232 FSD50K files. Retain 1,669 with
at least 200 ms of reviewed glass, flip 425 with no glass and at least 200 ms of confirmed negative sound,
and omit 51 ambiguous windows. Do not add the same old audio again.

C adds 68 DataSED and four FSDKaggle2019 intervals from 13 recordings. D adds 50 DataSED and 33 Kaggle
hard negatives, plus 109 Kaggle normal intervals. For each new glass or hard negative interval, cut to its
reviewed bounds first, trim silence and retain up to the loudest four seconds. Insert it into three sampled
10 s CochlScene Train backgrounds outside the calibration users, drawing levels from 0, 6, 10, 20 and 30 dB
relative to background. Keep windows overlapping the insertion by at least 200 ms. These contribute
720 positive and 859 negative windows. Ordinary sounds contribute 1,502 original-level negative windows.

## Real events and held-out audio

Each row uses the full glass decision logic with the indicated number of glass episodes on the calibration
stream. Real counts use the project's 5 s deadline and 2 s trailing allowance. Fresh counts require a new
glass episode with a window touching the event, with one credit per onset. Both use the same 44 events.
Background counts cover 13.58 h of SINS Test at home and 6.475 h of reviewed hospital-like CochlScene Val.
They are too sparse for a precise daily rate. CochlScene Test stays untouched.

| Profile | Budget | Arm | Real /44 | Fresh /44 | Isolated glass /175 | Hard false /110 | Normal false /26 | Background episodes |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Home | 1 | A | 23 | 22 | 107 | 37 | 5 | 2 |
| Home | 1 | B | 21 | 20 | 110 | 39 | 6 | 3 |
| Home | 1 | C | 21 | 21 | 114 | 38 | 4 | 1 |
| Home | 1 | D | 17 | 17 | 108 | 30 | 4 | 0 |
| Home | 2 | A | 23 | 22 | 108 | 38 | 5 | 2 |
| Home | 2 | B | 22 | 21 | 114 | 40 | 7 | 3 |
| Home | 2 | C | 24 | 24 | 116 | 39 | 5 | 2 |
| Home | 2 | D | 19 | 19 | 118 | 37 | 6 | 1 |
| Hospital | 1 | A | 13 | 13 | 97 | 14 | 0 | 2 |
| Hospital | 1 | B | 16 | 16 | 97 | 15 | 1 | 4 |
| Hospital | 1 | C | 15 | 15 | 103 | 16 | 0 | 1 |
| Hospital | 1 | D | 15 | 15 | 97 | 14 | 0 | 1 |
| Hospital | 2 | A | 14 | 14 | 100 | 14 | 1 | 2 |
| Hospital | 2 | B | 16 | 16 | 101 | 17 | 2 | 4 |
| Hospital | 2 | C | 15 | 15 | 107 | 19 | 0 | 2 |
| Hospital | 2 | D | 15 | 15 | 97 | 16 | 0 | 1 |

- At hospital budget 1, B gained 3 events (+6.82 points, paired 95% interval 0 to +7.83) and doubled
  the observed background count from 2 to 4. All gains were from one video. The 44 events come from just
  seven source videos, with 37 from one. The intervals use 10,000 paired bootstrap draws of videos and
  are sensitive to that imbalance.
- At home budget 1, D reduced hard false alerts from 37 to 30 but lost six real events. Counting the
  whole negative interval, including late alerts, gives 44 versus 34. At budget 2, C caught one more
  real event than A, with the same background count and one additional hard false alert.
- With unchanged shipped thresholds C caught 29 versus 23 real events at home. Calibration counts rose
  from 1 to 4. The apparent improvement largely disappeared after matching the budget.
- A useful follow-up would separate hard negatives from ordinary sounds and test on more independent
  recordings of shattering and clinks. The small number of distinct sources limits model selection.

## How to interpret the comparison

For each head and profile, calibrate one additive shift on glass logits before the original primary,
fallback and early rules. Use only SINS Tune (23.97 h) or hospital-like CochlScene Train draw 2 (23.85 h).
Search the low-rate boundary and verify the exact episode count. Equal counts there do not guarantee
equal rates on held-out backgrounds. [Detailed results](results.json) also include the shipped thresholds
without shifts (\`fixed\`) and the earlier zero-shot study's primary-only 2-of-3 method (\`primary_1\`,
\`primary_2\`). The latter gives 13/44 for A and 15/44 for B, C and D at both hospital budgets.

Reset state at every recording, background row, trial and control. Each isolated 30 s stream contains one
reviewed interval after at least 10 s of background. Use a paired background-only control with identical gain.
Require a fresh onset in a window touching the interval within 5 s, with no prior alert or eligible control
alert. Neither exclusion occurred. Each profile repeats 35 positive intervals from four recordings and 22
hard negatives from nine recordings at five levels on a fixed background per interval. Two positive and six
negative intervals exceed 5 s. The JSON includes counts by dB as [glass, hard false], whole-interval negative
counts and averages weighting each source equally. Normal false alerts count original-level clips with any
glass decision. Use the background streams to estimate daily rates.

## Reproduction

Run at repository root with the review WAVs, CochlScene, SINS, original window tables, Strix full AudioSet
cache, zero-shot hospital draws and the labelled real recording store with saved Strix decisions and features.
The scripts write to \`results/glass_retrain/\`. Verification compares those outputs with this snapshot.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/extract.py"
.venv/bin/python "$study/fit.py"
.venv/bin/python "$study/evaluate.py"
.venv/bin/python "$study/verify.py"
\`\`\`

The host INT8 path spot-checks against TFLite Micro. A reproduced the shipping mean, standard deviation,
weight and bias exactly and matched all 5,909 glass decisions per site across 98 real recordings.
Independent full-detector replay of all 4,560 trial and control streams across the four heads matched
the batched glass implementation at shipped thresholds.
`,m=`# Combining Hospital B, normal negatives and N1

**Keep B and N1 as the reference for the next disjoint experiment.** Adding labelled ordinary audio
to the other hazard heads reduced timely detections from 229 to 227 at budget 2. The combined version
triggered on one fewer ordinary clip. Both produced five episodes on the screened background.

The [follow-up study](restored.md) restores the original training counts with additional real backgrounds.

## Matched Hospital comparison

All rows use the same 98 recordings and 355 events, a five-second deadline, the same calibration draw
and disjoint recording users. Budget 1 or 2 sets the calibration count for each learned class over
23.85 hours. The system totals were 8 and 15 respectively. All remaining columns use budget 2.
Background counts exclude known hazards and uncertain clips. The original 6.475 h protocol, which
keeps uncertain clips, gives one more episode in each row.

| Glass | Normal negatives on other heads | N1 | Real at 1 | Real at 2 | Glass /44 | Background | Ordinary /26 | Glass confusers /110 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| B | No | No | 212 | 221 | 14 | 5 | 1 | 8 |
| B | No | Yes | 224 | 229 | 15 | 5 | 2 | 9 |
| B | Yes | No | 200 | 206 | 14 | 5 | 1 | 8 |
| **B** | **Yes** | **Yes** | **213** | **227** | **15** | **5** | **1** | **9** |
| B refit with normal negatives | Yes | No | 196 | 203 | 11 | 7 | 1 | 9 |
| B refit with normal negatives | Yes | Yes | 211 | 223 | 11 | 7 | 1 | 9 |
| N_all refit | Yes | No | 198 | 204 | 12 | 5 | 1 | 12 |
| N_all refit | Yes | Yes | 212 | 224 | 12 | 5 | 1 | 12 |

- Adding N1 to B with normal negatives on the other heads gained 21 events and lost none after
  recalibration. This included eight adult cries, seven screams, five baby cries and one glass break.
  The paired gain was 5.92 points (95% interval +3.04 to +9.97).
- Holding N1 and B fixed, adding normal negatives gained seven events and lost nine. Scream detections
  fell by two, adult cries by two and baby cries rose by two. The difference was −0.56 points
  (−3.21 to +1.89). At budget 1 the same comparison lost 11 net events.
- The [results](combined.json) record shifts, calibration counts, per-class outcomes, isolated trials
  and paired comparisons with 10,000 draws over 54 source groups. Training used one seed. Adding
  examples also changes minibatch order.

## Historical replay

The [old N_all](separate.md) scored 247/355 and the [previous N1](gain.md) scored 242/355 at budget 2.
Keeping the old N_all non-glass weights and replacing glass with B gave 246 without N1 and 245 with N1.
The latter produced four screened background episodes and nine glass confuser alerts. Those historical
heads used training backgrounds shared with calibration. The original sample included 21,283 calibration
windows. The new split also changes mixture backgrounds and reduces shared-head training from 219,921
to 111,297 windows with the same normal additions. The score gap cannot be attributed to overlap alone.

The [quiet benchmark](quiet_transfer.md#hospital-candidates-with-the-original-n_all-heads)
compares these three variants with Strix 3.7 Quiet on SINS.

## Training and reproduction

- Keep [B on 13 scenes](hospital.md), seed 0, and the [gain-augmented N1](gain.md) fixed. Refit the
  shared, baby and adult heads with the Strix 3.6 features, context and weight decay. The shared head
  supplies scream, alarm, siren and dog bark. Explosion stays fixed. Add 1,502 negative windows from
  109 original-level ordinary training intervals to each refit in the normal arms. Only the N_all
  glass comparison also adds 720 reviewed positive windows.
- Reuse the 4,488 disjoint mixtures and render 1,380 baby and 1,202 laughter mixtures with new
  backgrounds. The 215 CochlScene training users are separate from 159 calibration and 118 Val users.
  Adult crying keeps its four-scene background stream and internal hold-out for standardization.
  CochlScene Test stays untouched. The [eight fitted heads](combined_heads/) are pre-calibration.
- Run after the [Hospital extraction](hospital.md#reproduction) and [gain study](gain.md#reproduction)
  with the local 355-event labels. Generated files go to \`results/glass_retrain/combined/\` and the
  extra rendered features to \`results/glass_retrain/hospital/\`.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/combined_mix.py"
.venv/bin/python "$study/fit_combined.py"
.venv/bin/python "$study/combined.py"
diff -u "$study/combined.json" results/glass_retrain/combined/combined.json
\`\`\`
`,h=`# Strix 3.8 candidates with one set of weights for two profiles

**Keep original N_all as the reference if detections on the 98 real recordings take priority.**
It led Hospital with 247/355 and tied for first in Quiet with 287/355. Replacing only glass
won both mixture comparisons. It lost two real detections in Quiet and one in Hospital and
produced one additional background alert per profile. No configuration led every measure.
The shipped model is unchanged.

## The eight combinations

Each row starts with [original N_all](separate.md), including the labelled ordinary negatives.
G replaces its glass head with Strix 3.7 Quiet's glass head, A replaces adult crying with
3.7's two-window head using Speech and Laughter, and N adds the [gain-augmented N1](gain.md)
trained with CochlScene backgrounds, seed 0. For example, GN changes glass and adds N1.
N1 subtracts up to one logit from each learned output before calibration. Explosion stays fixed
within each profile. Every candidate keeps the same weights across both profiles. The two
profiles use their own Strix 3.6 site settings and fitted offsets. The released 3.7 Quiet
detector is a separate comparator with its shipping thresholds.

Both profiles score the **same** 355 events on 98 varied recordings within five seconds using
the project's class-aware rule. Background alerts come from 21.57 hours of SINS for Quiet
and 6.47 hours of screened CochlScene Val for Hospital. The SINS sample includes unreviewed
audio. The last two columns count ordinary validation clips with at least one alert.

| Candidate | Quiet real /355 | Hospital real /355 | Quiet alerts | Hospital alerts | Quiet ordinary /26 | Hospital ordinary /26 |
|---|---:|---:|---:|---:|---:|---:|
| N_all | 287 | 247 | 12 | 4 | 9 | 1 |
| G | 285 | 246 | 13 | 5 | 7 | 2 |
| A | 287 | 239 | 10 | 4 | 10 | 1 |
| N | 279 | 245 | 10 | 4 | 8 | 1 |
| GA | 285 | 238 | 11 | 5 | 8 | 2 |
| GN | 273 | 244 | 11 | 5 | 5 | 1 |
| AN | 280 | 237 | 9 | 4 | 9 | 1 |
| GAN | 274 | 236 | 10 | 5 | 6 | 1 |
| Strix 3.7 Quiet | 283 | — | 7 | — | 8 | — |

- N_all gained 15 real events and lost 11 against shipped Quiet. Its +1.13 percentage point
  difference has a 95% interval of −2.11 to +4.86. All eight candidates had more SINS background
  alerts than shipped Quiet.
- A gained one adult cry and lost one scream in Quiet. In Hospital it lost six adult cries and
  two screams on balance. The 3.7 weights use the common candidate calibration procedure here,
  so replacing a head does not import its shipping thresholds.
- N lost eight Quiet events and gained none. GAN lost 13 net Quiet and 11 net Hospital events.
  Automatic counts of episodes away from real labels fell from 94 to 79 and 61 to 54 respectively.
  These inferred counts depend on annotation completeness.

## Mixtures and glass challenge

Each profile uses the same 460 source clips and 2,275 trials. Levels are loud (+20 and +30 dB),
medium (+6, +10 and +12 dB) and equal to the background (0 dB). Each cell gives **Quiet / Hospital**
hit counts. The last column counts glass alerts triggered by non-glass sounds in separate trials.

| Candidate | Loud /886 | Medium /1,017 | 0 dB /372 | All /2,275 | Isolated glass /175 | Confusers /110 |
|---|---:|---:|---:|---:|---:|---:|
| N_all | 714 / 727 | 446 / 555 | 38 / 87 | 1198 / 1369 | 115 / 108 | 39 / 13 |
| G | 723 / 741 | 451 / 560 | 38 / 87 | 1212 / 1388 | 107 / 100 | 37 / 14 |
| A | 714 / 725 | 443 / 553 | 37 / 87 | 1194 / 1365 | 115 / 108 | 39 / 13 |
| N | 716 / 733 | 447 / 544 | 39 / 85 | 1202 / 1362 | 116 / 105 | 38 / 13 |
| GA | 723 / 739 | 448 / 558 | 37 / 87 | 1208 / 1384 | 107 / 100 | 37 / 14 |
| GN | 725 / 739 | 448 / 547 | 38 / 82 | 1211 / 1368 | 106 / 96 | 37 / 13 |
| AN | 716 / 730 | 444 / 542 | 38 / 85 | 1198 / 1357 | 116 / 105 | 38 / 13 |
| GAN | 725 / 736 | 445 / 545 | 37 / 82 | 1207 / 1363 | 106 / 96 | 37 / 13 |

G gained 14 Quiet and 19 Hospital mixture detections over N_all, all glass. The paired gains
were +0.62 points (95% interval +0.18 to +1.10) and +0.84 (+0.22 to +1.50). On the isolated
glass challenge it lost eight detections in each profile. Those trials use 35 glass and
22 confuser intervals at five levels with matched background controls and fresh glass onsets.

Quiet uses the existing SINS mixtures. Hospital places the same events at the same levels and
times on 2,275 distinct ten-second Val clips from Cafe, CrowdedIndoor, Elevator and Restaurant
(seed 3801). SINS is band-limited and the Hospital audio uses full bandwidth. Backgrounds,
bandwidth and profile settings differ across columns. Compare candidates within each column.
Mixture scoring requires the correct class within five seconds. The paired bootstrap uses
10,000 draws over 54 source groups for real events and 460 clips for mixtures. Intervals
describe individual comparisons on these recordings without multiple-comparison correction.

## Calibration and recording users

Quiet matches the shipped per-class counts and 12 total episodes on 23.97 hours of SINS Tune.
Hospital uses two episodes per learned class and 15 total on the original 23.85-hour Train
draw (index 2). All offsets are set on background alone. The original shared training sample
contains 21,283 windows from that draw. Every one of the 423 Train users contributed to this
sample. Repeating the offset fit on the other four draws checks stability under resampling.
All five draws overlap training and each other.

The second check uses only the 70 recording users in the four screened Val scenes. We split
them into five groups of 14 (seed 3802). For each group, the other four supply 4.83–5.48 hours
to set the seven learned offsets. The held-out group supplies the background and event mixtures
to score. Each Val clip contributes to evaluation in one fold. The five sets of offsets are
also replayed on the same real recordings. The original 3.6 site rules and explosion settings
remain fixed. One episode per learned class on about five hours is a higher rate than two on
24 hours. This diagnostic cannot establish performance at an independent 24-hour operating point.

| Arm | Real range, five Train draws | Real range, five Val fits | Held-out Val mixtures /2,275 | Held-out Val alerts |
|---|---:|---:|---:|---:|
| N_all | 247–248 | 262–274 | 1503 | 19 |
| G | 246–247 | 260–272 | 1497 | 17 |
| A | 239–240 | 264–270 | 1500 | 19 |
| N | 245–250 | 267–278 | 1504 | 23 |
| GA | 238–239 | 262–268 | 1494 | 17 |
| GN | 244–249 | 264–277 | 1501 | 22 |
| AN | 237–242 | 268–269 | 1499 | 22 |
| GAN | 236–241 | 265–268 | 1496 | 21 |

The mixture advantage of replacing glass reversed in the shorter Val check. N gained one
mixture detection and four background alerts over N_all. The main comparison and the five-fold
check reuse Val audio. CochlScene Test remains reserved. All results are exploratory.

## Reproduction

See the [CSV summary](components.csv) and [complete results](components.json), including
counts by class, shifts, paired differences and fold results. Run after the
[Quiet replay](quiet_transfer.md) with the local 355 labels, the SINS source events, CochlScene
Val audio and the existing gain and glass outputs. The extra feature extraction uses the
3.7 Quiet graph. The 221 shared columns match on all 358 ordinary windows and 5,909 real windows.
The isolated glass comparison uses the shared columns because the extra two weights are zero.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="src:$study"
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/component_normal.py"
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/component_mix.py"
.venv/bin/python "$study/components.py"
diff -u "$study/components.json" results/glass_retrain/components.json
diff -u "$study/components.csv" results/glass_retrain/components.csv
\`\`\`
`,g=`# Volume augmentation for the separate normal head

The Hospital recipe with 5% synthetic quiet, 85% CochlScene and 10% labelled normal audio (N1)
detected one additional scream after augmentation. It also triggered on one more glass confuser.
The difference in real detections was +0.28 percentage points (paired 95% interval 0 to +1.05).
Keep both variants for further testing. No deployment settings changed.
The [quiet transfer comparison](quiet_transfer.md) tests Hospital N1 against Strix 3.7 Quiet on SINS.

## Replay

Each pair shows original training → training at three volume levels. Use the same
[normal head protocol](normal.md), including Hospital glass B on 13 scenes, seed 0, and shipped
Home glass A. Hospital targets two calibration episodes per learned class and Home targets one.
The screened background column counts episodes after excluding known hazards and uncertain rows.
The hard negatives are 110 isolated glass confuser trials. Real counts include all eight hazards.

| Recipe | Quiet / ambient / labels (%) | Hospital real /355 | Hospital background | Hospital hard false /110 | Home real /355 |
|---|---|---|---|---|---|
| Head off | — | 238 | 6 | 8 | 275 |
| N0 | 0 / 100 / 0 | 241 → 241 | 6 → 6 | 8 → 9 | 278 → 278 |
| N1 | 5 / 85 / 10 | 241 → 242 | 5 → 5 | 8 → 9 | 272 → 272 |
| N2 | 5 / 75 / 20 | 240 → 241 | 6 → 6 | 8 → 9 | 268 → 268 |
| N3 | 5 / 65 / 30 | 238 → 239 | 6 → 6 | 8 → 9 | 264 → 265 |
| N4 | 5 / 45 / 50 | 235 → 236 | 6 → 6 | 8 → 9 | 263 → 263 |
| N5 | 0 / 80 / 20 | 240 → 240 | 6 → 6 | 9 → 9 | 269 → 270 |
| Labels | 0 / 0 / 100 | 230 → 230 | 7 → 6 | 9 → 8 | 256 → 257 |

- The calibration counts match per class. Overlapping alerts merged into 14 or 15 Hospital
  episodes (14 → 15 for N1, 14 → 14 for N2). With the lower Hospital budget N1 detected 235
  events in both arms. All three quiet draws agreed on the table counts.
- N1 on Hospital detected 15/44 glass events in both arms and triggered on 2/26 ordinary clips.
  N2 gained one glass detection (14 → 15). At Home, N0 kept 278 hits but triggered on 9 of
  26 ordinary clips after augmentation versus 8 before.
- [Hospital](gain_hospital.csv) and [Home](gain_home.csv) include both budgets and each seed.
  The paired columns compare each augmented fit to its original and each original to head off.
  Independent normal ROC AUC compares the 26 ordinary intervals (equal mass per interval) with
  the first maximum-overlap window of each real event. Source differences can influence this metric.

## Method

- Apply −6 dB, original gain and +6 dB to the waveform before PCM16 conversion and INT8 extraction.
  On the boosted version, compress peaks above 0.9 smoothly to stay below full scale. On 109 labelled
  training intervals the measured increase in RMS ranged from 4.54 to 6.00 dB (median 5.97).
  The augmentation changes the whole mixture, including its background. Nonlinear peak limiting
  can also change its spectrum. Original features matched all 1,502 labelled windows, 1,502
  backgrounds and 1,502 event mixtures exactly.
- Ambient uses CochlScene for Hospital and SINS for Home. Both profiles retain events mixed onto
  both sources. Divide each sample's weight equally among versions, preserving regularization
  and class balance. Calibration and evaluation use the original audio only.
- Quiet contains digital silence plus four white and four pink noise samples at each RMS level
  from −90 to −50 dBFS in 5 dB steps. Silence has identical copies and unchanged total weight.
  Seeds 0–2 vary only the synthetic noise. The logistic fit is deterministic. N0, N5 and labels
  have no synthetic noise and are fitted once per condition. All variants reuse the same real audio.

## Reproduction

After the [normal study](normal.md#reproduction), run from the repository root. The optional export
creates three local WAVs for each labelled training interval with a CSV index. Generated audio stays
under \`results/glass_retrain/normal_head/gain/audio/\`. The full reports and fitted heads are in the
adjacent site directories.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/gain_audio.py"
.venv-export/bin/python "$study/gain_audio.py" --export-labels
.venv/bin/python "$study/gain_study.py" hospital
.venv/bin/python "$study/gain_study.py" home
\`\`\`
`,_=`# Training the Strix 3.6 glass head on hospital-like scenes

**Advance B trained on all 13 scenes for Hospital validation.** Its real detections varied less between
seeds and it triggered less often on confusers than B on four scenes. Keep shipped A as the shared
reference. At Home, B on 13 scenes detected 19/44 real events against shipped A’s 23/44 at budget 1.

## Why compare A and B again?

[Strix 3.6](../strix_3.6/README.md) shares one glass head between Home and Hospital. Its training data
includes all 13 CochlScene scenes. The Hospital calibration stream uses only Cafe, CrowdedIndoor,
Elevator and Restaurant. These approximate indoor activity. They contain no verified hospital recordings.
The adult crying head already restricts its background stream to those four scenes.

In the [original experiment](README.md), B corrected glass labels and timing. At one calibration episode,
it detected 16/44 real events in Hospital against A's 13/44, with four versus two alerts on validation
backgrounds. All three gains came from one video. At Home, B fell from 23 to 21 detections and raised
background alerts from two to three. Also, 21,283 of the original 150,000 sampled background windows
occurred in the Hospital calibration draw. This count excludes additional reuse of backgrounds in mixtures.
The old results provide context. Use the new matched fits below to compare training scenes.

## Protocol

- Cross original labels (A) and reviewed labels (B) with four hospital-like scenes and all 13 scenes.
  Exclude all users assigned to calibration from every source of training backgrounds. The four-scene
  set uses 162 recording users and the full set uses 215. Both are disjoint from the 159 users in
  calibration draw 2 and all 118 CochlScene Val users.
- Re-render the same 3,828 event mixtures including 696 glass inserts, plus 660 adult cry negatives,
  once per scene set. Preserve the event clips, crop, placement and relative levels. Sample backgrounds
  without replacement within each set. Use the same INT8 features, label corrections and optimizer
  as before. Replace both old sources of background-only negatives with one sample of 75,828 windows
  per set. This is the original random stream sample after excluding calibration users for the full set,
  and an equal-sized random draw without replacement for the four scenes.
- A has 109,795 windows with 2,145 positives. B has 109,744 with 1,669 positives after relabelling 425
  and masking 51. The two scene sets have identical labels and minibatch order within each arm and seed.
  A and B differ in sample count, so their minibatches can differ. Seeds 0, 1 and 2 vary optimization
  on a single background draw per set.
- Use the [same replay and calibration](README.md#how-to-interpret-the-comparison) for every fit.
  Each budget counts glass episodes on 23.85 h of Hospital calibration or 23.97 h of Home calibration.
  The same 44 real events are replayed with each profile. CochlScene Test was left untouched.

## Results

Triples give counts for seeds 0, 1 and 2 in that order. Each row uses the same 44 events from seven
videos. Fresh counts require a new alert touching the event. Background counts cover 6.475 h in Hospital
and 13.58 h at Home. Hard and normal count false alerts on confusers and ordinary clips respectively.

| Profile | Budget | Labels | Scenes | Real /44 | Fresh /44 | Background | Isolated /175 | Hard /110 | Normal /26 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Hospital | 1 | A | 4 | 8, 10, 10 | 8, 10, 10 | 0, 0, 0 | 88, 87, 91 | 10, 9, 10 | 0, 0, 0 |
| Hospital | 1 | B | 4 | 13, 12, 19 | 13, 12, 18 | 0, 0, 0 | 92, 91, 96 | 11, 10, 12 | 1, 2, 3 |
| Hospital | 1 | A | 13 | 12, 10, 13 | 12, 10, 13 | 0, 1, 0 | 88, 91, 91 | 8, 9, 7 | 0, 0, 0 |
| Hospital | 1 | B | 13 | 14, 14, 13 | 14, 14, 13 | 0, 0, 0 | 90, 90, 87 | 8, 6, 7 | 0, 0, 0 |
| Hospital | 2 | A | 4 | 9, 10, 10 | 9, 10, 10 | 0, 0, 0 | 93, 88, 92 | 13, 9, 10 | 1, 0, 1 |
| Hospital | 2 | B | 4 | 13, 13, 19 | 13, 13, 18 | 1, 0, 0 | 93, 93, 98 | 11, 11, 13 | 2, 2, 3 |
| Hospital | 2 | A | 13 | 13, 10, 14 | 13, 10, 14 | 2, 1, 0 | 96, 92, 92 | 10, 11, 8 | 1, 0, 0 |
| Hospital | 2 | B | 13 | 14, 15, 14 | 14, 15, 14 | 0, 0, 0 | 90, 93, 90 | 8, 10, 8 | 0, 0, 0 |
| Home | 1 | A | 4 | 19, 20, 20 | 18, 20, 20 | 1, 1, 2 | 101, 98, 98 | 27, 26, 26 | 3, 5, 4 |
| Home | 1 | B | 4 | 21, 15, 20 | 20, 15, 19 | 2, 0, 2 | 94, 83, 86 | 23, 17, 19 | 8, 4, 4 |
| Home | 1 | A | 13 | 16, 15, 16 | 16, 15, 16 | 0, 0, 0 | 99, 101, 85 | 22, 22, 15 | 1, 3, 1 |
| Home | 1 | B | 13 | 19, 19, 19 | 18, 18, 18 | 0, 0, 0 | 90, 88, 94 | 17, 17, 22 | 1, 1, 2 |
| Home | 2 | A | 4 | 20, 22, 21 | 19, 21, 21 | 1, 2, 2 | 101, 102, 103 | 27, 28, 29 | 3, 6, 6 |
| Home | 2 | B | 4 | 22, 19, 20 | 21, 18, 19 | 2, 2, 2 | 96, 100, 87 | 23, 25, 20 | 8, 8, 4 |
| Home | 2 | A | 13 | 17, 16, 16 | 17, 16, 16 | 0, 0, 0 | 100, 102, 89 | 23, 22, 17 | 1, 3, 1 |
| Home | 2 | B | 13 | 19, 19, 19 | 18, 18, 18 | 0, 0, 1 | 96, 90, 97 | 21, 18, 25 | 2, 1, 4 |

At Home, B on four scenes with seed 2 fired before insertion in three isolated trials at each budget.
The scoring rule gives no credit for those trials. No paired control fired in an eligible window.
The full detector agreed with glass-only replay on all 5,909 real windows for every fit, site and
budget. The [results](hospital.json) include paired changes relative to shipped A in each arm and
direct comparisons of the refits under \`paired_real\`.

## Interpretation

- Reviewed labels helped Hospital recall. At budget 1 on four scenes, B gained 5, 2 and 9 events over
  its matched A without losing any. It also triggered on more ordinary clips. On 13 scenes, B matched
  or improved real counts over the refitted A for every seed at both budgets.
- With B, restricting training to four scenes gained 1–9 isolated detections at budget 1, but cost
  3–5 more false alerts on the 110 confuser trials. Real counts changed by −1, −2 and +6 relative
  to B on 13 scenes. Only one seed drove the higher average. Its 19 hits included 18 distinct onsets.
- Zero observed alerts over 6.475 hours gives little information about rare alarms. The three seeds
  reuse the same validation audio. One video supplies 37 of 44 events. Validate the preferred candidate
  on independent recordings of glass breaking and ordinary activity in the intended setting before
  changing the shared model.

## Reproduction

Use the [original study prerequisites](README.md#reproduction), including the validation and normal
features from \`extract.py\`, and the FSD50K development audio at \`data/fsd50k/downloads\`. The
[experimental heads](hospital_heads/) store the fits before calibration. The JSON records the
additive shifts by site and budget.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/hospital_mix.py"
.venv/bin/python "$study/fit_hospital.py" four
.venv/bin/python "$study/fit_hospital.py" full
.venv/bin/python "$study/hospital.py"
diff -u "$study/hospital.json" results/glass_retrain/hospital/hospital.json
\`\`\`
`,v=`# A separate normal head for Strix

**Use B trained on 13 scenes as the Hospital glass reference.** This study uses the default training
seed 0 ([B_full_0](hospital_heads/B_full_0.npz)) from the [matched comparison](hospital.md).
Home keeps the shipped glass head. The other Strix 3.6 heads are frozen. These are research profiles.
No deployment bundle changed.

CochlScene backgrounds are a promising source of normal examples for Hospital. SINS worked better at
Home. Keep the labelled normal clips as a distinct source. Giving them half the positive training
weight reduced alerts on the 26 ordinary clips in both profiles, at the cost of missed real events.

## Replay

The rows vary only the positive training pool for the normal head. The negative pool always includes
events on **both** backgrounds. Real counts use the same 355 events from 98 recordings, with the
project's five-second deadline and class-aware scoring. Normal counts give the number of 26 held-out
ordinary clips with any alert. Background counts are system episodes after removing rows marked as
hazards or uncertain during prior review. Other rows can contain unreviewed events.

Each column uses a matched calibration budget per learned hazard, two episodes for Hospital and one
for Home. This matches the glass targets of the two profiles. Total calibration counts were 15 and
8 respectively. Compare rows within a column.

| Normal examples | Hospital real | Glass /44 | Normal /26 | Background | Home real | Glass /44 | Normal /26 | Background |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Head off | 238 | 14 | 2 | 6 | 275 | 23 | 8 | 4 |
| Labels | 230 | 13 | 1 | 7 | 256 | 15 | 4 | 3 |
| SINS | 238 | 14 | 2 | 6 | 278 | 23 | 8 | 2 |
| CochlScene | 241 | 15 | 2 | 6 | 268 | 19 | 8 | 3 |
| SINS + CochlScene | 241 | 15 | 2 | 6 | 275 | 21 | 9 | 3 |
| Labels + SINS | 235 | 13 | 1 | 6 | 263 | 17 | 5 | 3 |
| Labels + CochlScene | 235 | 14 | 2 | 6 | 259 | 15 | 4 | 3 |
| Labels + both | 235 | 14 | 1 | 5 | 260 | 16 | 4 | 3 |

- Hospital with CochlScene gained one glass break, one scream and one baby cry without losing a
  previously detected event. The difference was +0.85 percentage points, with a paired 95% interval
  of 0 to +1.99. Mixing the two backgrounds gained four and lost one. At the lower budget CochlScene
  also gained three net events (234 to 237).
- Home with SINS gained four events and lost one baby cry. The difference was +0.85 points
  (−0.43 to +2.53). At budget two, detections rose from 279 to 283 and screened background counts
  stayed at five. Automatic counts of episodes away from labels on the real recordings rose from
  84 to 88 for Home with SINS and from 72 to 76 for Hospital with CochlScene at the displayed budgets.
  Those judgments need listening review.
- The [full results](normal.json) include both budgets, per-class decisions, 10,000 paired bootstrap
  draws over 54 source groups and isolated glass trials. The original background protocol counts 7
  versus 7 for Hospital off versus CochlScene on 6.475 h, and 7 versus 4 for Home off versus SINS on
  13.58 h. The table further excludes three CochlScene Val clips and ten SINS Test minute files.
  Counts are sparse and reuse the same audio across arms. These are exploratory comparisons.

## Training and scoring

1. Reuse 109 labelled normal training intervals (1,502 windows) from the [review](segments.csv).
   Keep all validation recordings out of training. Intervals marked negative only for glass cannot
   establish the absence of other hazards.
2. Draw 751 different SINS Tune minute files from January 31 after 05:00, outside calibration and
   the February 1 isolated trials. Draw 751 CochlScene Train clips across all 13 scenes, excluding
   calibration and Val users. Exclude known hazard and unsure background keys. The remaining backgrounds
   are weak normal labels. SINS still represents a single home and microphone.
3. For each source, pair each background with the same audio plus a training event. Reuse the same
   751 FSD50K development rows (473 clips) across sources, 100 per class except 51 for siren.
   Use reviewed glass bounds. Keep the two-second window around the event's highest-energy 400 ms,
   with identical gain and timing for its background control. Limit SINS mixtures to 8 kHz.
4. Fit one logistic output on 221 standardized Strix features with L2 regularization (C = 0.01).
   Give normal and event windows equal total weight. Two-source arms split positive mass equally.
   Labels plus both uses 50% labels and 25% per background. Single-source arms can learn recording
   conditions because the negative pool is fixed. Check transfer with fresh recordings before deployment.
5. Subtract the normal sigmoid score from each learned hazard logit before decision rules. The maximum
   reduction is one logit. Keep explosion unchanged. Recalibrate each learned output on the original
   site stream at each budget. The normal score is a relative signal and has no calibrated probability
   interpretation. Both the positive weighting and the size of this adjustment are experimental choices.

The [volume augmentation study](gain.md) compares the original samples with quieter and louder versions.

## Digital silence check

The [30-second WAV](silence_30s_32k.wav) contains 960,000 zero-valued mono PCM16 samples at 32 kHz.
All 29 overlapping windows produced the same Strix feature vector. The shipped detector and every
study arm produced zero alerts on both profiles at the tested settings. Normal scores varied from
0.011 for labels alone to 0.682 for CochlScene and 0.982 for SINS. Use this clip to check a silent
input. A quiet microphone recording will also contain noise. Repeating this clip in training only
increases the weight of one example.

## Reproduction

Run after the [original extraction](README.md#reproduction) with SINS, CochlScene, FSD50K development
audio, the [Hospital head](hospital_heads/B_full_0.npz), the real recording store and the labels from
the [eight-class study](separate.md). The scripts reproduce the [heads](normal_heads/) and report
under \`results/glass_retrain/normal_head/\`.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/normal_pairs.py"
.venv/bin/python "$study/normal_head.py"
diff -u "$study/normal.json" results/glass_retrain/normal_head/normal.json
\`\`\`
`,y=`# Hospital N1 on the Strix 3.7 Quiet benchmark

**Keep [Strix 3.7 Quiet](../strix_3.7_quiet/README.md) for the quiet profile.** It detected 139
more events than the unchanged Hospital model on SINS mixtures and produced 21 fewer alerts over
21.57 hours of SINS background. Moving the Hospital weights to Home rules and matching the quiet
calibration counts narrowed the recall gap to 37 events.

| Measure | Hospital N1 | N1 with Home rules and SINS calibration | Strix 3.7 Quiet |
|---|---:|---:|---:|
| SINS mixtures, correct class within 5 s | 1,046/2,275 (45.98%) | 1,148/2,275 (50.46%) | 1,185/2,275 (52.09%) |
| SINS Test background episodes, 13.58 h | 19 | 4 | 6 |
| Additional SINS background episodes, 7.99 h | 9 | 4 | 1 |
| SINS Tune calibration episodes, 23.97 h | 36 | 12 | 12 |
| Real recordings, original release labels | 241/353 | 266/353 | 282/353 |
| Real recordings, current labels | 242/355 | 266/355 | 283/355 |

SINS is a home recording series. The mixture test places 460 event clips at different levels over
these backgrounds and includes the adult-cry supplement. It follows the original exact-class timing
rule. After quiet calibration N1 detected 132/465 glass breaks against Quiet's 189/465. Across the other
seven classes combined it detected 20 more events than Quiet. With unchanged Hospital rules, the alarm
class alone produced 23 episodes across the two background streams. Background counts include unreviewed
audio and cannot all be called false alarms.

The 98 real recordings span varied environments. Both label sets use the same 5,909 windows and the
project's class-aware five-second metric. Two locally added labels cover a scream and an adult cry.
On 355 events, recalibrated N1 gained three detections and lost 20 against Quiet (−4.79 percentage
points, paired 95% interval −8.00 to −2.17 across source videos).

## Protocol and reproduction

- Use [Hospital B on 13 scenes with augmented N1](gain.md), seed 0 and budget 2. Freeze its original
  offsets for the first column. For the second, retain all weights, switch to Strix 3.6 Home rules
  and fit one shift per learned class on SINS Tune. Verify the shipped Quiet calibration count for
  every class and the merged total. Leave the fixed explosion output unchanged within each profile.
- The last column runs the shipped 3.7 Quiet bundle. Check the shared 221 features on every real
  window, the original 353-event class counts, the published background counts and adult-cry mixtures.
  All thresholds are fixed before scoring test audio.
- Use the Hospital gain outputs, the 355-label working set, the wide Strix caches and the extra
  background cache from the [quiet study](../strix_adult_cry_logits/quiet.md). Run from the repository
  root and compare with the [saved results](quiet_transfer.json).

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$study/quiet_transfer.py"
diff -u "$study/quiet_transfer.json" results/glass_retrain/normal_head/gain/hospital/quiet_transfer.json
\`\`\`

## Hospital candidates with the original N_all heads

The [245 and 246 candidates](combined.md#historical-replay) keep the original N_all shared,
baby and adult heads and replace glass with B. Only the 245 candidate adds N1. The numbers
refer to Hospital detections on 355 events in mixed environments. The quiet benchmark below
uses the same 2,275 SINS mixtures and 21.57 background hours for every row.

| Weights | Profile | Timely hits | Recall | Glass /465 | Background alerts |
|---|---|---:|---:|---:|---:|
| Strix 3.7 Quiet | Shipped | 1,185 | 52.09% | 189 | 7 |
| B + N1 (245) | Hospital | 1,017 | 44.70% | 109 | 5 |
| B (246) | Hospital | 986 | 43.34% | 98 | 2 |
| Original N_all (247) | Hospital | 993 | 43.65% | 105 | 2 |
| B + N1 (245) | Home, SINS calibration | 1,154 | 50.73% | 132 | 9 |
| B (246) | Home, SINS calibration | 1,154 | 50.73% | 131 | 11 |
| Original N_all (247) | Home, SINS calibration | 1,198 | 52.66% | 175 | 12 |

With Home rules and the same calibration counts as Quiet, B + N1 detected 57 fewer glass breaks
and 26 more events across the other classes. The net difference was −1.36 percentage points
(95% interval −2.57 to −0.18). With N1 off, replacing B with the original N_all glass head gained
44 glass detections and left all other class counts unchanged. Original N_all exceeded Quiet by
0.57 points (−0.39 to +1.54) with five more background alerts. These alerts include unreviewed audio.

The [comparison](quiet_combined.json) uses the protocol above, with budget 2 offsets from
[the combined study](combined.json). SINS Tune alone sets Home offsets. The original Hospital
offsets retain the historical overlap described in that study. Mixture intervals use 10,000
paired bootstrap draws over 460 event clips, keeping all variants of a clip together. They
describe uncertainty over event clips within this home recording series. Run after the steps above.

\`\`\`bash
.venv/bin/python "$study/quiet_combined.py"
diff -u "$study/quiet_combined.json" results/glass_retrain/normal_head/gain/hospital/quiet_combined.json
\`\`\`

## What the November headline measured

The [30 November report](../../../model_timeline/web-reports/2026-11-30/Report.jsx)
displayed Strix 2's **loud** SINS result, 648/850 (76.2%). Its three bands together give
1,041/2,185 (47.64%). The current Quiet headline, 1,185/2,275 (52.09%), includes all three
bands and 90 additional adult crying trials. These mixtures are separate from the 98 real recordings.

| SINS scoring | Loud (+20, +30 dB) | Medium (+6, +10, +12 dB) | 0 dB | All levels |
|---|---:|---:|---:|---:|
| Strix 2, November scoring | 648/850 | 360/981 | 33/354 | 1,041/2,185 |
| Strix 2, five seconds, original classes | 632/850 | 340/981 | 29/354 | 1,001/2,185 |
| Strix 2, five seconds, merged explosion class | 634/850 | 340/981 | 29/354 | 1,003/2,185 |
| Strix 3.7 Quiet, same 2,185 trials | 704/850 | 417/981 | 39/354 | 1,160/2,185 |
| B with or without N1, same 2,185 trials | 671/850 | 420/981 | 35/354 | 1,126/2,185 |
| Original N_all, same 2,185 trials | 695/850 | 438/981 | 37/354 | 1,170/2,185 |
| Strix 3.7 Quiet, current set | 723/886 | 422/1,017 | 40/372 | 1,185/2,275 |
| B with or without N1, current set | 690/886 | 428/1,017 | 36/372 | 1,154/2,275 |
| Original N_all, current set | 714/886 | 446/1,017 | 38/372 | 1,198/2,275 |

The November scorer counted primary and fallback episode starts separately, allowed confirmation
time based on each class rule and had no fixed five-second deadline. The current scorer checks
class activity within five seconds, with a two-second allowance after the event ends. To match the
current label map on the same trials, the third row accepts either Strix 2 explosion or fireworks
output for both labels. Each model retains its own quiet calibration. B and N_all use the fixed
Home offsets from the comparison above.

The [replay](quiet_levels.py) reads the frozen Strix 2 head and metadata from Git revision
\`e14d6b0\`, checks its hash and feature layout, and reproduces all three published band scores
and all eight loud class scores. The [results](quiet_levels.json) give hits and trials in that order.
Run after the quiet comparison above with the November revision available locally.

\`\`\`bash
.venv/bin/python "$study/quiet_levels.py"
diff -u "$study/quiet_levels.json" results/glass_retrain/normal_head/gain/hospital/quiet_levels.json
\`\`\`
`,b=`# Restoring Hospital training counts on separate recording users

**B + N1 reached 240/355 timely detections (67.61%) after expanding the shared and baby heads.**
Keeping the four-scene adult head gave the highest observed recall in this comparison. Restoring
the adult head's training count as well gave 236/355 and one fewer ordinary clip with an alert.
The shipped detector is unchanged.

## Matched replay

Each row uses [B trained on 13 scenes](hospital.md) and [N1 with gain augmentation](gain.md).
The [previous comparison](combined.md) supplies the small controls. Partial expands the shared
and baby heads. Full also expands the adult head. The normal rows add 1,502 ordinary windows
from 109 labelled intervals as negatives for those three heads. The base rows omit this addition.

Timely detections use a five-second deadline on the same 355 events from 98 recordings.
Budgets 1 and 2 set the calibration episode count per learned class over 23.85 hours.
The last three columns use budget 2.

| Training | Timely at 1 | Timely at 2 | Adult cries /64 | Screened background episodes | Ordinary clips with alerts /26 |
|---|---:|---:|---:|---:|---:|
| Base, small | 224 | 229 | 35 | 5 | 2 |
| **Base, partial** | **234** | **240** | **38** | 5 | 2 |
| Base, full | 232 | 236 | 34 | 5 | 1 |
| Normal, small | 213 | 227 | 33 | 5 | 1 |
| Normal, partial | 223 | 236 | 36 | 5 | 1 |
| Normal, full | 222 | 228 | 28 | 5 | 1 |

- At budget 2, partial expansion gained 15 events and lost four for base. Baby cries rose from
  39 to 50 and adult cries from 35 to 38. Screams fell from 29 to 27 and dog barks from 45 to 44.
  The net gain was 3.10 percentage points (paired 95% interval −0.26 to +8.40). For normal the
  change was +2.54 points (+0.27 to +5.81). These intervals resample 54 source groups 10,000 times.
- Expanding the adult head cost four net detections for base and eight for normal, all in adult
  crying. This step changes both scene mix and sample count. The data cannot isolate their effects.
- Each row had six background episodes on the original 6.475 h protocol and five after screening.
  Glass stayed at 15/44 with nine alerts on 110 confuser trials. On the real recordings the automatic
  count of episodes marked \`bad\` rose from 49 to 57 for base partial and 56 for base full.
  This separate measure depends on event annotation coverage.
- Without N1 the budget 2 counts for small, partial and full were 221, 226 and 231 for base,
  and 206, 232 and 227 for normal. The [results](restored.json) include all arms, per-class counts,
  calibration offsets, paired comparisons and training metadata. The historical 242 and 247 scores
  used heads with [overlapping calibration backgrounds](combined.md#historical-replay).

## Training and reproduction

The full CochlScene Train cache has 277,596 windows from eligible users. The split keeps 215
training users separate from 159 calibration and 118 Val users. CochlScene Test stays untouched.
The code verifies manifest identity and matches all 215 feature columns on the existing background
windows. New draws use seed 3617 without replacement within each pool, excluding known hazard clips,
7,070 mixture backgrounds and 751 N1 background clips. The original event mixtures stay fixed.

| Head | Existing background | Added background | Total base training | Total normal training |
|---|---:|---:|---:|---:|
| Shared | 75,828 | 108,624 | 218,419 | 219,921 |
| Baby cry | 75,828 | 108,624 | 230,593 | 232,095 |
| Adult cry | 85,437 | 118,170 | 254,646 | 256,148 |

Shared and baby use the same additional windows from 13 scenes. Adult already uses all eligible
windows from Cafe, CrowdedIndoor, Elevator and Restaurant. Its expansion adds 13,130 whole clips
from the other nine scenes to preserve temporal context. Adult totals include the internal hold-out
used in the final refit. Training uses seed 0. Changing sample count also changes minibatch order.

The [six fitted heads](restored_heads/) precede calibration. For the best row use \`base_main\` and
\`base_baby_cry\` from that directory and \`base_adult_cry\` from [the small controls](combined_heads/).
The replay loads the fixed B and N1 and recalibrates each configuration.

Run after the [combined study](combined.md#training-and-reproduction) with the same local labels,
\`results/gen3/feat_cochl_full_tune_stream_w2_h1.npz\` and \`exports/features/strix_w2s_int8_cry4.json\`.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="src:$study"
.venv/bin/python "$study/fit_combined.py" --restore
.venv/bin/python "$study/restored.py"
diff -u "$study/restored.json" results/glass_retrain/restored/restored.json
\`\`\`
`,x=`# Testing ordinary sound across Strix 3.6 and separating glass confusers

**Keep the normal audio as a separate pool.** Adding it to every trainable output reduced the number of
ordinary clips triggering Strix 3.6, with little overall change in timely recall at the lower budget.
The outcome changed with the starting glass head. No experimental weights were deployed.

## Glass experiment

C uses corrected timing and new shatters from the [first experiment](README.md). H adds 83 confusers
(859 windows) to C. N adds 109 ordinary intervals (1,502 windows) to C. D adds both. These changes apply to
the glass head only. The table gives real glass detections and glass alerts on hard negatives at budget 1.
Each profile has 22 held-out hard negatives repeated at five levels, with fresh state and paired controls.

| Arm | Home real /44 | Home false /110 | Hospital real /44 | Hospital false /110 |
|---|---:|---:|---:|---:|
| C | 21 | 38 | 15 | 16 |
| H | 21 | 32 | 15 | 13 |
| N | 25 | 39 | 15 | 13 |
| D | 17 | 30 | 15 | 14 |

H reduced false responses on the challenge set at unchanged real counts. In Home, H gained two events
and lost two. Adding ordinary audio to C gained four glass events, all from one video. Adding the same
audio to H lost four. A single training seed and a change in minibatch order with training set size
limit how confidently we can attribute these differences to the sounds themselves.

## Whole system

A is the original detector. The suffix **all** means the same normal pool was added as negatives for all
seven trainable hazards. A_all starts from the original training data, N_all from C and D_all from H.
The shared, baby and adult crying heads keep their original features, context, loss and weight decay.
Explosion uses a fixed combination of AudioSet scores. Confusers were reviewed for glass only, so we
did not treat them as negatives for other hazards. We assumed clips marked normal were safe negatives
across classes. This study does not train a separate normal output.

At budget 1, each entry below counts real events detected within five seconds. The same 98 recordings
were replayed under both profiles. The 355 working-tree labels include one scream and one adult cry
added locally. Home and Hospital both had eight total calibration episodes per arm.

| Hazard | Events | Home A | Home A_all | Home C | Home N_all | Hospital A | Hospital A_all | Hospital C | Hospital N_all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Explosion | 66 | 58 | 58 | 58 | 58 | 46 | 46 | 46 | 46 |
| Glass | 44 | 23 | 17 | 21 | 25 | 13 | 13 | 15 | 15 |
| Scream | 51 | 37 | 41 | 37 | 41 | 36 | 31 | 36 | 31 |
| Alarm | 6 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| Baby cry | 56 | 50 | 52 | 50 | 52 | 41 | 43 | 41 | 43 |
| Siren | 16 | 15 | 15 | 15 | 15 | 15 | 15 | 15 | 15 |
| Dog bark | 52 | 48 | 44 | 48 | 44 | 45 | 45 | 45 | 45 |
| Adult cry | 64 | 39 | 44 | 39 | 44 | 32 | 33 | 32 | 33 |
| Total | 355 | 275 | 276 | 273 | 284 | 233 | 231 | 235 | 233 |

Each pair in this table shows budget 1 / budget 2. Normal counts are distinct held-out clips with any
hazard firing. Background counts are system episodes after merging concurrent alerts across classes.
The test backgrounds lasted 13.58 h at home and 6.475 h for hospital-like scenes.

| Arm | Home real | Hospital real | Home normal /26 | Hospital normal /26 | Home background | Hospital background | Home mixtures /2275 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 275 / 279 | 233 / 238 | 8 / 8 | 2 / 3 | 7 / 9 | 8 / 9 | 1187 / 1220 |
| A_all | 276 / 281 | 231 / 245 | 4 / 5 | 1 / 1 | 8 / 9 | 6 / 10 | 1181 / 1219 |
| C | 273 / 280 | 235 / 239 | 8 / 9 | 2 / 2 | 6 / 9 | 7 / 9 | 1172 / 1217 |
| N_all | 284 / 290 | 233 / 247 | 9 / 10 | 1 / 1 | 6 / 8 | 6 / 6 | 1167 / 1211 |
| H | 273 / 279 | 235 / 239 | 9 / 11 | 4 / 4 | 5 / 7 | 6 / 7 | 1174 / 1222 |
| D_all | 276 / 283 | 233 / 247 | 6 / 8 | 1 / 1 | 6 / 8 | 6 / 6 | 1160 / 1226 |

In Home, N_all versus C gained 16 real events and lost five at budget 1. The paired difference was
+3.10 points (95% interval −0.79 to +7.26). In Hospital the difference was −0.56 (−3.14 to +1.85).
On the real recordings the inferred count of episodes away from all labels went from 78 to 92 at home
and 69 to 55 in Hospital. These are automatic judgments. Keep them separate from measured background
counts and from manual verdicts.

## Measurement and reproduction

- Calibrate before evaluation. For each trainable class, adjust one logit offset on SINS Tune or CochlScene
  Train draw 2 to reach one or two episodes before relabelling in about 24 h. Leave explosion fixed.
  Observed calibration totals were 8 and 15. The [results](separate.json) include original thresholds
  (\`fixed\`), per-class counts, exact and class-aware real scores, offsets and 10,000 paired bootstrap
  resamples of the 54 source groups with events. Real scoring follows the repository's class-aware
  rules including the two confusable pairs and 2 s trailing allowance.
- SINS Test mixtures use exact class decisions on 2,275 trials derived from 460 event clips across FSD50K
  Eval, AOB and ESC-50. The FSD50K-only subset covers 1,080 trials from 213 clips and lacks baby crying.
  Counts there for C versus N_all were 590 versus 586 at budget 1. The legacy mixtures use their original
  labels. The CochlScene final test set was left untouched.
- Run after [extract.py](extract.py) with the original caches, reviewed media and real labels available.
  Training checks the reference parameters within 0.00001. Evaluation checks all baseline decisions against
  the 5,909 saved windows per profile and the original glass results. The [experimental heads](separate_heads/)
  are copies of the new fits before calibration. Generated files go to \`results/glass_retrain/separate/\`.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$study/fit_separate.py" glass
.venv/bin/python "$study/fit_separate.py" others
.venv/bin/python "$study/separate.py"
\`\`\`
`,S=`# Glass training candidates for Strix 3.6

At the one-alarm-per-day hospital budget, [the audit](../training_data_audit/results.json)
found 13 timely detections in 44 glass events. The 25 misses grouped as
silent warrant a coverage experiment. That grouping alone cannot establish
why they were missed.

## What to review

1. [DataSED v1](https://zenodo.org/records/15346092) provides expert timings
   in outdoor recordings. Its polyphonic CSV has 120 glass intervals totalling
   409.3 seconds in 17 WAVs (71.55 MB compressed). Four WAVs account for 76
   intervals. Keep recordings together across splits and cap repeats per
   recording. Check actual impacts before cutting training windows because
   61 intervals exceed two seconds. The monophonic table covers the same
   collection. Its extra file S-0026.wav labels 2.16–3.23 s as glass where
   the polyphonic table says voices. Exclude pending review.
2. [FSDKaggle2019](https://zenodo.org/records/3612637) noisy training metadata
   lists Shatter on 300 distinct Flickr URLs (337.67 MB compressed).
   Of these, 201 have only that tag. Sample across both single and multiple
   tags and verify audible breakage and timing before training. Save confirmed
   clinks without breaks as possible negatives. Retain original per-file licenses
   from train_noisy_post_competition.csv.
3. Joining curated Shatter by Freesound ID against [FSD50K](https://zenodo.org/records/4060432)
   dev.csv matches all 75. The two repository fsd50k_glass*_review.csv files
   identify 28 positives and 12 negatives. The other 35 are listed for local
   review. Check existing split assignments and training use before inclusion.

The candidate CSV indexes metadata only. DataSED rows use polyphonic timestamps.
Flickr rows use the noisy training archive. Volume is the ZIP extension,
offset is the local header position in that volume, and compressed_bytes
excludes the header. Parse the header and verify CRC when fetching. Count
each WAV once for transfer estimates. FSD50K rows reference the corresponding
curated Kaggle filename. Audio quality and cross-source duplicates remain
unchecked. Compare each source separately with the frozen baseline recipe
at matched alarm budgets, keeping the real recordings out of training.

Secondary options include 271 dog bark/howl intervals and 129 combined
siren/alarm intervals in DataSED polyphonic labels. Separate mixed classes
before use. Kaggle noisy training has 300 tags each for Bark and Screaming.
Neither vocabulary explicitly labels adult crying.

## Local glass subset

The complete releases are in \`data/glass_sources/\` with the Zenodo record
JSON files (15346092.json and 3612637.json). From the repository root, run
\`.venv/bin/python research/benchmark_results/labelled_hazards/glass_sources/prepare.py\`
to verify all archive checksums and rebuild \`data/glass_review/\`. Rerunning
overwrites generated WAVs and manifest.csv. Keep listening decisions separately.

| Folder | WAVs | Purpose |
|---|---:|---|
| review/datased | 120 | Polyphonic glass intervals from 17 recordings |
| review/train_noisy | 300 | Whole Flickr clips tagged Shatter |
| fsd50k_overlap/train_curated | 75 | Check prior reviews and split assignments by Freesound ID |
| held_out/test | 63 | Kaggle evaluation only |
| conflict/datased | 1 | Disputed S-0026 interval |

The 420 primary candidates span about 80 minutes. Use manifest.csv for
source IDs, labels and time bounds. Listen for physical breakage and mark
the shattering onset before training. Keep verified clinks, dishes and
rattling without breakage as hard negatives. Set uncertain examples aside.
The labels alone do not certify shattering. Keep clips from the same
recording together and check for duplicates across sources before splitting.

Open the existing training listening app with
\`.venv/bin/python -m rsed review training --hazard glass_break --source glass-review\`.
Visit http://127.0.0.1:8766 and press Space for the whole clip. Keys 1, 2
and 3 mark shattering, a hard negative or drop. Key 4 marks a normal sound (normal).
Optionally describe it in the note before voting. Record any shattering
onset in the note relative to the displayed clip. The app keeps source
times in \`src/rsed/metadata/glass_candidates_review.csv\` alongside the
verdict and note. The default FSD50K queue and verdicts stay separate.

## Second listening pass and grouped split

Open the existing training app in timing mode at http://127.0.0.1:8769/.
The second pass combines the 286 retained clips and the original 232
FSD50K training clips. The first-pass reviews stay unchanged.

1. Listen to the full clip with Space. Drag on the spectrogram to select
   one sound or type its clip-relative start and end in seconds. R previews
   the selection. Choose the label for this selection with 1–4 and click
   **Thêm đoạn**. Each interval stores its own label. Use the selector
   beside a saved interval to change just its label.
2. Choose 3 to exclude a selected interval. With no intervals or selection,
   3 discards the whole clip. For clips up to five seconds,
   **Chọn cả đoạn** selects the whole clip.
3. Press Enter or click **Lưu và tiếp tục** to save. Existing saved intervals
   have separate play and remove controls. Use the filter to return to them.
   When reviewing misses, keep actual shattering even if Strix stayed silent.
   For false alerts, mark the confusable sound. Displayed model times are
   window ends, never authoritative event boundaries.

Older multi-interval saves contain only the final clip label. The
**Xác nhận nhãn cũ** filter lists these clips first. Existing times and
notes are preserved. Check each label and confirm before export. Single
intervals from older saves inherit their original label automatically.
The version 2 JSON stores each interval as [start, end, label]. The CSV
exports individual labels and omits dropped or unconfirmed intervals.

### Findings before the second pass

The [old data audit](fsd50k_audit.csv) reconstructs glass supervision from
the original training window table with the main head’s overlap rule.
The 2,145 positive windows match the count in the packaged Strix 3.6 glass
head. Of 232 source clips, 77 were subsequently marked negative. Of those,
73 contributed 540 positive windows (25.2% of all glass positives), and
four had no qualifying windows. The other 155 clips contributed 1,605.
Original-level standalone replay of the 77 negatives triggered glass on
27 at home and 23 at hospital settings. Strix saw this source pool during
training. Treat these counts as diagnostics only.

The [inventory](audit_index.csv) keeps each recording on one side of the
split. All original FSD50K clips remain on the training side. Four of the
17 DataSED recordings were chosen by matching the positive and negative
counts to 20% without consulting predictions. For the new Kaggle pool,
a deterministic hash ranks recording IDs within each label. Exact duplicate
mono 32 kHz PCM was checked across all 518 retained clips. This does not
rule out edited copies. The table gives assigned counts before time review.

| Partition | Glass | Hard negative | Normal |
|---|---:|---:|---:|
| Train | 224 | 128 | 109 |
| Validation | 18 | 12 | 27 |

The initial priority queue covers 18 long new positives, three misses in all
ten isolated trials, and 20 repeated false alarms (14 hard negatives and
six normal clips). The last group combines the 19 consistent replay errors
with clips triggering at least eight of ten isolated trials, counting each
clip once. The full pending queue has 227 clips including these 41.
Other reasons include long negatives, individual replay errors and older
training clips needing timing review.

### Rebuild and local files

Run from the repository root after extracting the WAVs. The first command
needs the original cached training window table and FSD50K dev volumes.
The second uses the checked-in replay tables and local media. It creates
the existing app's preview files when absent.

\`\`\`bash
OMP_NUM_THREADS=1 .venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/audit_old.py
OMP_NUM_THREADS=1 .venv/bin/python research/benchmark_results/labelled_hazards/glass_sources/prepare_audit.py
.venv/bin/python -m rsed review training --hazard glass_break --source glass-audit --port 8769
\`\`\`

Under \`results/training_audio_review/\` the app keeps local second-pass edits
in \`glass_labels/reviews.json\` and rebuilds \`glass_labels/segments.csv\`
after saves. This CSV refers to original-level WAVs and includes clip and
source recording times. Unflagged clips retain the first-pass bounds.
Pending clips and drops are excluded. At launch only 291 unflagged clips
are eligible. Do not report validation performance on this partial export,
since selection depends on Strix errors. The original three normal audio
cutoffs still apply. Use the split assigned to the recording for every crop.

The \`glass_confusions/windows.csv\` index covers 322 firing windows on 55
hard negatives and 29 normal clips in standalone replay. Each WAV contains
the window's intersection with the reviewed audio, without synthetic padding.
Matching decisions from both profiles share one WAV. These overlapping
windows are diagnostic excerpts, not independent labelled events.
`,C=`# One reviewed interval per trial with Strix 3.6

This diagnostic measures whether a fresh glass alert follows an isolated
insertion. The unit is one reviewed interval, which may contain several
impacts. No model or threshold was fitted.

## Results

Each level has 69 positives and 29 hard negatives per profile. Counts are
new glass decisions within the matched window. There were no glass alerts
before insertion and no eligible glass alerts in the paired controls.

| dB | Hospital hits | Hospital false alerts | Home hits | Home false alerts |
|---:|---:|---:|---:|---:|
| 0 | 7 | 3 | 11 | 2 |
| 6 | 16 | 5 | 23 | 7 |
| 10 | 20 | 5 | 37 | 11 |
| 20 | 39 | 10 | 54 | 18 |
| 30 | 51 | 17 | 62 | 23 |

Averaging the five levels equally gives 133/345 (38.6%) hospital and
187/345 (54.2%) home on positives. Glass decisions on hard negatives
also rise with level, reaching 40/145 (27.6%) and 61/145 (42.1%) overall.
These are stress-test proportions. They cannot estimate alerts per day.

The 980 trial rows reuse 98 sounds. Positives come from only 13 recordings
and negatives from seven. The home and hospital measurements also differ
in background and bandwidth. Each sound has only one background per site.
At +10 dB, giving equal weight to each recording instead of each interval
yields hospital 26.6% hits, 24.5% false alerts and home 58.8% hits, 21.2%
false alerts. In particular, three recordings supply 23 of the 29 negatives.
Keep all intervals of each recording together when comparing training runs.

### Listening priorities (recording times in seconds)

- Three positive clips missed across both profiles at every level are
  S-0087 48.67–52.18, S-0407 2.02–3.30 and S-0408 37.70–41.60.
- Three negative clips triggered eight of ten times each. These are
  S-0090 32.79–34.14 and 69.49–71.63, and S-0408 9.52–10.71.
  Verify the precise impact bounds before using them for training.

## Protocol

- Select all 69 positive and 29 hard-negative DataSED clips up to 5 seconds
  from the [review](strix_3.6_review.md). Use the reviewed bounds without
  searching for a high-scoring subclip. Exclude all longer clips, including
  the three Kaggle positives, until the actual shattering times are marked.
- Mix one clip into 21 seconds of continuous background, starting between
  10.01 and 10.99 s. Give each clip a separate background per profile.
  Reuse that pair and placement for the five levels. Reset the detector at
  the beginning of every trial. No earlier inserted glass is in its history.
- Home uses SINS Node1 minute files from 2017-02-01, after first-day
  calibration. Each background starts at second 15. Limit the inserted
  sound to 8 kHz to match SINS. Hospital uses CochlScene Val cafe,
  crowded indoor, elevator and restaurant recordings outside CochlScene
  Train. Join three consecutive segments of one recording before resampling
  and take seconds 2–23. Exclude segments reviewed as hazardous or unsure.
  Neither profile uses the project’s final test split for this diagnostic.
- Remove DC, taper the inserted edges over 5 ms and set the difference
  between the loudest 400 ms of the inserted sound and integrated background
  loudness using the repository's K-weighted meters. The original clip's own
  ambient noise is scaled along with the sound. Use identical peak limiting
  for each mixture and its background-only control.
- Run the shipped INT8 bundle on 2 s windows at 1 s hops. A new glass
  decision must follow a non-glass decision, overlap the inserted interval
  and arrive within 5 s of its start. Reject credit if glass fired anywhere
  before insertion or on the control in any eligible window. These trials
  stay in the denominator. Timing is relative to the annotated interval,
  not an independently measured impact onset.
- In [isolated.csv](isolated.csv), start and end give inserted bounds in
  seconds, ebr is the target dB difference, and new_at is the first
  qualifying decision time before the two exclusions. The pre and control
  flags record those exclusions. A clean value of 1 counts as a detection
  on a positive and a false glass alert on a hard negative.

## Reproduction

Run from the repository root with the extracted review WAVs, SINS Node1,
CochlScene volumes and the export environment. The measured run used the
optional host delegate with TFLite Micro checks. The reference kernels
work without the delegate variable.

\`\`\`bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \\
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so \\
.venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/isolated.py
\`\`\`
`,w=`# Strix 3.6 on the 286 retained glass review clips

The primary result is a clip screen. A glass alert anywhere in a positive clip
does **not** establish that the alert coincided with shattering. The separate
continuous replay below checks timing against the original DataSED intervals.
No thresholds or weights were fitted. Both profiles use the shipped bundle,
including its early alerts, fallback and relabelling. The hospital profile
here differs from the matched one-alarm/day setting of the earlier miss audit.

## Independent WAV replay

Each cell counts distinct clips with at least one final decision of the stated
kind. History resets between clips. All 134 drops, the Kaggle test set, curated
overlaps and disputed annotation were excluded. Three normal clips were cut
at the limit in the review note (20cf9968 and 3056405a at 10 s, 23c1e666 at 11 s).

| Selection | Hospital | Home |
|---|---:|---:|
| Glass alerts on positive clips, up to 2 s | 10/33 | 11/33 |
| Glass alerts on positive clips, over 2 through 5 s | 26/36 | 29/36 |
| Glass alerts on positive clips, over 5 s | 11/18 | 16/18 |
| Glass alerts on all positives | 47/87 | 56/87 |
| Glass alerts on hard negatives | 14/63 | 28/63 |
| Any alert on hard negatives | 17/63 | 31/63 |
| Glass alerts on normal clips | 6/136 | 29/136 |
| Any alert on normal clips | 15/136 | 43/136 |

Hard negatives are labelled against glass only. Other hazards on those clips
need independent verification. The 136 normal clips contain 33.46 minutes
selected from noisy Shatter tags. They cannot estimate daily false alarms in
an ordinary environment. A clip can trigger more than one class.

| Normal clips by decision | Hospital | Home |
|---|---:|---:|
| Glass break | 6 | 29 |
| Alarm | 5 | 1 |
| Scream | 3 | 4 |
| Explosion | 2 | 9 |
| Adult cry | 0 | 3 |
| Dog bark | 0 | 2 |
| Baby cry | 0 | 0 |
| Siren | 0 | 0 |

## Alignment and short clips

The file replay uses the repository's standard two-second windows at 1 s
hops, with a final window aligned to the end and short clips zero-padded.
One window cannot satisfy the primary glass rule (2 of 3). Two sensitivity
checks instead include every window touching the clip on a fixed 1 s grid
with silence outside it, first on whole seconds and then shifted by 0.5 s.

| Glass decisions (positive / hard negative / normal clip counts) | Hospital | Home |
|---|---:|---:|
| File | 47 / 14 / 6 | 56 / 28 / 29 |
| Padded | 51 / 19 / 6 | 69 / 38 / 29 |
| Shifted | 54 / 17 / 7 | 70 / 32 / 25 |

Across **both profiles and all three alignments**, 13 hard negatives and
6 normal clips consistently produced glass alerts. These 19 clips are good
candidates for checking the exact confusing windows before training.
The six normal Kaggle IDs are 0151c25a, 02dc3b7c, 31c89330, 4d0c1e3a,
59430ee6 and 9d998b00. The first two were described as walking with a
bell and music with a bell. The fifth was described as paper tearing.
The descriptions apply to recordings and cannot identify a causal sound
on their own. Avoid assigning the clip verdict to every window.

## Timing check against the 17 original DataSED recordings

The 69 positives up to 5 s are all DataSED intervals. In continuous replay
a qualifying window must overlap the interval, overlap no other reviewed
interval, and end within 5 s of the annotated start. The stricter column
requires a new glass decision after a non-glass window or at stream start.
These are different questions. An active decision may carry over from a
previous sound. Requiring a new decision can miss consecutive breaks in a
single sustained episode. Neither measure proves the exact instant of impact.

| Interval type | Hospital active | Hospital new | Home active | Home new |
|---|---:|---:|---:|---:|
| Positive up to 5 s | 51/69 | 30/69 | 62/69 | 31/69 |
| Positive over 5 s | 8/15 | 5/15 | 10/15 | 7/15 |
| Hard negative with eligible windows | 17/33 | 7/33 | 24/33 | 10/33 |

Three of 36 negative intervals have no unshared qualifying windows.
For example, 33 short positives give the primary rule only one window
when replayed independently. In continuous audio, 24/33 (hospital) and
30/33 (home) overlap an eligible active glass decision, but only 9/33
in each profile overlap a qualifying new decision. Repeated intervals
from one recording are correlated. Keep source recordings together in splits.

Four short intervals had no glass decision in either profile on any isolated
grid or on **any** overlapping window of the continuous recording, even
allowing shared windows. Prioritize these for checking missed shattering.

| DataSED recording | Original time (s) |
|---|---|
| S-0087 | 48.67–52.18 |
| S-0394 | 10.74–12.04 |
| S-0408 | 37.70–41.60 and 83.52–86.58 |

Keep all 18 long positives separate pending precise time labels. The 15
DataSED intervals have broad bounds. The three Kaggle clips have only
whole-clip verdicts. For 2e9eb567 the first file alert arrives at 8 s for
hospital and 3 s for home. Both first alert at 3 s for e2a54d79. Neither
alerts for 01cc2670. Do not use these predictions as ground truth for
cutting training examples.

## Reproduction

From the repository root with the original archives and extracted WAVs,
run the following in order. The first script uses the local review CSV if
available, otherwise the retained labels in the checked-in clip table.

\`\`\`bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
.venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/replay.py
.venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/context.py
\`\`\`

The run used the optional [host INT8 delegate](../../../../rsed_c/host/int8/)
with TFLite Micro spot checks per stream. Replaying all 2,619 file windows
with reference kernels independently matched the first firing time of
each hazard and glass primary-rule status per clip for both profiles.

- [Clip table](strix_3.6_clips.csv) uses original WAV levels, mono 32 kHz.
  File, padded and shifted fields list each fired class and its first
  decision time in seconds relative to the clip. Glass ends lists all firing
  window ends for the file replay. Subtract 2 s for the window start.
  Primary indicates any primary-rule hit. Peak is the maximum glass score.
- [Continuous table](strix_3.6_context.csv) gives **window starts** in seconds
  relative to the original recording. Add 2 s for decision time. Window,
  matched and new columns cover any overlap, qualifying overlap and a
  qualifying new glass decision respectively. Empty cells mean no such firing.
`,T=`# int8 re-export with neutral calibration data

## Summary (2026-11-27)
**Why:** the int8 models used so far were calibrated on ESC-50 windows, and ESC-50 clips are also hazard test
events, so the quantisation ranges had seen test audio. The new export uses data that is in no evaluation set.

**How to reproduce:**
\`.venv-export/bin/python -m rsed.export --models mn04 --window-seconds 5 --hop-seconds 2.5 --quant int8
--calib-source neutral --calib-windows 400 --out-dir exports/calib_neutral\` (one model per run; mn02/mn04, 3 s/5 s),
then \`rsed hazards extract --backends int8 --export-dir exports/calib_neutral --cache-dir cache/calib_neutral ...\`
and \`python scripts/compare_int8_calibration.py\`.

### Fidelity to fp32 (ESC-50 fold 1, AudioSet head)
| model | window | embedding cosine mean (min), old -> new | AudioSet top-1 agreement | ESC-50 mAP old -> new (fp32) | TFLM arena |
|---|---|---|---|---|---|
| MN04 | 5 s | 0.921 (0.66) -> **0.959 (0.82)** | 0.75 -> **0.82** | 0.863 -> **0.876** (0.888) | 845 KB (unchanged) |
| MN04 | 3 s | 0.900 (0.52) -> 0.920 (0.59) | 0.67 -> 0.68 | 0.849 -> 0.848 (0.860) | 540 KB |
| MN02 | 5 s | 0.948 (0.78) -> 0.946 (0.78) | 0.68 -> 0.70 | 0.808 -> 0.800 (0.827) | 563 KB |
| MN02 | 3 s | 0.951 (0.72) -> 0.959 (0.79) | 0.69 -> 0.71 | 0.782 -> 0.775 (0.790) | 360 KB |

The old models were calibrated on ESC-50 (other folds), so this comparison favours them, and the new ones still
match or beat them. On the hazard background streams, the mean |log p_int8 - log p_fp32| over the 42 hazard
classes is equal for MN04 (0.46 vs 0.46 ASC, 0.35 vs 0.36 SINS) and lower for MN02 with the new calibration
(0.72 -> 0.61 ASC, 0.74 -> 0.65 SINS). For MN04 5 s, TFLite Micro (the device runtime) vs fp32 embedding cosine
rises from 0.912 to 0.958.

### Hazard benchmark
- Recall: no consistent difference (within about 3 points either way).
- False alarms on test: at 5 s the new model has more FA at the 3/h and 6/h budgets (MN04 ASC 5 -> 11, SINS 29 -> 42
  at 3/h), at 3 s it has fewer (MN04 ASC n-shots 9 -> 4 at 3/h, 3 -> 0 at 1/h). None of these differences is
  significant (exact binomial test on equal test hours: p = 0.15-0.27), and the direction flips between windows.
- The old baseline v1 numbers (MN04 int8 5 s, n-shots, 3/h: 47.1 % / 1.54 FA/h on ASC) are reproduced exactly
  from the old cache, so all variants are evaluated on identical audio.

### Why the new model has more false alarms on SINS at 5 s (MN04, n-shots, 3/h)
- Both models use the tune budget alike (31 vs 32 per-hazard episodes on the 11.2 h of SINS tune days).
- The increase on the test days is almost all **siren (6 -> 14)**, plus explosion (4 -> 8) and alarm (0 -> 3).
  The siren threshold is practically unchanged (0.0117 vs 0.0114).
- **Every siren false alarm of both models happens while the TV is on** (SINS label \`watching tv\`); the explosion
  ones happen mostly while cooking. On the test days the new model scores the TV audio slightly higher in the far tail:
  99.9th percentile of the siren score 0.0071 -> 0.0097, so 16 instead of 7 of the 18,768 test windows cross the
  threshold.
- The 8 kHz SINS home is quiet, so the per-hazard budget (3/h / 11 hazards = 0.27/h, about 3 episodes on tune) puts
  the thresholds at the extreme tail (around 0.01). A threshold set by about 3 windows is very sensitive to small
  score shifts, and 6 vs 14 is itself not significant (exact binomial test, p = 0.12). At 3 s the new model has
  fewer SINS false alarms one-shot (37 -> 32).
- What this shows: in a home, **TV audio is the main false-alarm source for siren/alarm** (and cooking for
  explosion), whichever int8 export is used. Context (TV on / scene) or site calibration is the lever.

**Conclusion:** the neutral calibration is at least as faithful to fp32 and removes the test-data leak; it neither
helps nor hurts the hazard benchmark measurably. Use the \`calib_neutral\` exports from now on.

## Detailed tables

Old int8: calibrated on 400 ESC-50 windows (ESC-50 clips are also hazard test events).
New int8: 400 windows, CochlScene Train backgrounds (13 scenes, 400 distinct users), 1/3 of them with an
FSD50K dev event mixed in at SNR -6..12 dB; Freesound IDs of hazard test events excluded
(\`python -m rsed.export --calib-source neutral\`, src/rsed/export/calibration.py).
Same rendered mixtures and streams for every variant; thresholds and N-shots rules chosen on tune.

Each cell: **system recall / FA per hour on test (FA episodes)**.

## mn04, 5 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 36.3% / 1.23 (4) | 36.3% / 1.23 (4) | 49.7% / 2.15 (7) | 55.4% / 3.38 (11) |
| int8 old (ESC-50 calib) | 35.5% / 1.23 (4) | 35.5% / 1.23 (4) | 48.3% / 1.54 (5) | 52.9% / 3.38 (11) |
| int8 new (neutral calib) | 34.5% / 1.23 (4) | 34.5% / 1.23 (4) | 47.1% / 3.08 (10) | 52.6% / 5.23 (17) |

## mn04, 5 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 36.9% / 1.23 (4) | 36.9% / 1.23 (4) | 49.4% / 2.46 (8) | 54.3% / 3.38 (11) |
| int8 old (ESC-50 calib) | 34.3% / 1.23 (4) | 34.3% / 1.23 (4) | 47.1% / 1.54 (5) | 52.3% / 3.38 (11) |
| int8 new (neutral calib) | 34.9% / 1.23 (4) | 34.9% / 1.23 (4) | 46.0% / 3.38 (11) | 52.1% / 5.23 (17) |

## mn04, 5 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 64.1% / 0.81 (11) | 65.1% / 1.10 (15) | 73.1% / 2.72 (37) | 77.5% / 5.01 (68) |
| int8 old (ESC-50 calib) | 62.5% / 0.59 (8) | 63.9% / 0.74 (10) | 73.9% / 2.06 (28) | 79.0% / 4.49 (61) |
| int8 new (neutral calib) | 65.7% / 0.81 (11) | 67.9% / 1.25 (17) | 74.8% / 3.17 (43) | 78.7% / 5.52 (75) |

## mn04, 5 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 65.7% / 0.81 (11) | 68.6% / 1.10 (15) | 74.0% / 2.65 (36) | 77.2% / 4.93 (67) |
| int8 old (ESC-50 calib) | 66.6% / 0.74 (10) | 71.7% / 1.62 (22) | 76.7% / 2.14 (29) | 79.6% / 4.71 (64) |
| int8 new (neutral calib) | 64.3% / 0.81 (11) | 68.6% / 1.18 (16) | 75.9% / 3.09 (42) | 80.0% / 5.30 (72) |

## mn02, 5 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 30.6% / 2.77 (9) | 30.6% / 2.77 (9) | 40.7% / 3.08 (10) | 46.0% / 7.38 (24) |
| int8 old (ESC-50 calib) | 20.3% / 1.23 (4) | 20.3% / 1.23 (4) | 36.1% / 2.77 (9) | 44.1% / 7.38 (24) |
| int8 new (neutral calib) | 23.2% / 1.54 (5) | 23.2% / 1.54 (5) | 35.4% / 2.46 (8) | 44.2% / 8.00 (26) |

## mn02, 5 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 30.3% / 2.77 (9) | 30.3% / 2.77 (9) | 40.7% / 4.00 (13) | 45.3% / 9.54 (31) |
| int8 old (ESC-50 calib) | 20.7% / 1.23 (4) | 20.7% / 1.23 (4) | 35.6% / 3.08 (10) | 43.3% / 7.38 (24) |
| int8 new (neutral calib) | 23.3% / 1.54 (5) | 23.3% / 1.54 (5) | 36.9% / 3.08 (10) | 43.5% / 7.38 (24) |

## mn02, 5 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 80.9% / 1.62 (22) | 83.1% / 3.17 (43) | 86.4% / 4.64 (63) | 88.4% / 6.19 (84) |
| int8 old (ESC-50 calib) | 77.8% / 1.03 (14) | 80.7% / 1.25 (17) | 84.7% / 1.99 (27) | 87.1% / 4.79 (65) |
| int8 new (neutral calib) | 76.4% / 1.03 (14) | 77.6% / 1.18 (16) | 82.9% / 3.17 (43) | 85.6% / 4.86 (66) |

## mn02, 5 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 80.1% / 1.62 (22) | 83.1% / 3.24 (44) | 86.3% / 4.71 (64) | 87.9% / 5.96 (81) |
| int8 old (ESC-50 calib) | 77.6% / 1.03 (14) | 81.3% / 1.55 (21) | 85.0% / 2.80 (38) | 88.0% / 4.49 (61) |
| int8 new (neutral calib) | 77.2% / 1.18 (16) | 77.5% / 1.62 (22) | 83.0% / 3.68 (50) | 86.2% / 5.30 (72) |

## mn04, 3 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 35.6% / 0.00 (0) | 35.6% / 0.00 (0) | 50.0% / 1.85 (6) | 55.5% / 4.31 (14) |
| int8 old (ESC-50 calib) | 30.0% / 0.62 (2) | 30.0% / 0.62 (2) | 42.8% / 1.23 (4) | 50.7% / 4.31 (14) |
| int8 new (neutral calib) | 28.8% / 0.00 (0) | 28.8% / 0.00 (0) | 41.1% / 0.62 (2) | 52.4% / 3.08 (10) |

## mn04, 3 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 39.0% / 0.62 (2) | 39.0% / 0.62 (2) | 51.7% / 4.00 (13) | 55.2% / 5.54 (18) |
| int8 old (ESC-50 calib) | 32.7% / 0.92 (3) | 32.7% / 0.92 (3) | 45.5% / 2.77 (9) | 52.1% / 6.46 (21) |
| int8 new (neutral calib) | 37.9% / 0.00 (0) | 37.9% / 0.00 (0) | 45.3% / 1.23 (4) | 53.3% / 4.00 (13) |

## mn04, 3 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 63.5% / 0.88 (12) | 63.6% / 0.88 (12) | 73.7% / 1.69 (23) | 77.2% / 3.46 (47) |
| int8 old (ESC-50 calib) | 70.8% / 0.81 (11) | 72.6% / 1.03 (14) | 79.1% / 2.72 (37) | 82.1% / 4.27 (58) |
| int8 new (neutral calib) | 68.6% / 0.96 (13) | 69.5% / 1.10 (15) | 76.5% / 2.36 (32) | 80.7% / 4.27 (58) |

## mn04, 3 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 64.9% / 1.25 (17) | 66.5% / 1.18 (16) | 75.8% / 1.55 (21) | 79.5% / 3.76 (51) |
| int8 old (ESC-50 calib) | 72.1% / 1.33 (18) | 74.0% / 1.91 (26) | 79.6% / 2.50 (34) | 83.1% / 4.93 (67) |
| int8 new (neutral calib) | 69.7% / 1.62 (22) | 71.8% / 1.40 (19) | 77.5% / 2.43 (33) | 81.4% / 5.23 (71) |

## mn02, 3 s window, asc_full, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 27.5% / 0.92 (3) | 27.5% / 0.92 (3) | 38.1% / 1.85 (6) | 47.6% / 7.38 (24) |
| int8 old (ESC-50 calib) | 24.4% / 1.54 (5) | 24.4% / 1.54 (5) | 37.2% / 1.85 (6) | 43.7% / 4.31 (14) |
| int8 new (neutral calib) | 24.0% / 1.54 (5) | 24.0% / 1.54 (5) | 36.4% / 2.15 (7) | 46.5% / 3.38 (11) |

## mn02, 3 s window, asc_full, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 33.2% / 2.77 (9) | 33.2% / 2.77 (9) | 42.5% / 4.62 (15) | 49.3% / 11.08 (36) |
| int8 old (ESC-50 calib) | 33.2% / 1.23 (4) | 33.2% / 1.23 (4) | 39.3% / 2.15 (7) | 45.0% / 4.92 (16) |
| int8 new (neutral calib) | 30.1% / 1.85 (6) | 30.1% / 1.85 (6) | 39.5% / 2.77 (9) | 47.9% / 6.15 (20) |

## mn02, 3 s window, sins_8k, one-shot

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 81.3% / 0.74 (10) | 81.5% / 1.25 (17) | 84.6% / 3.02 (41) | 88.6% / 6.11 (83) |
| int8 old (ESC-50 calib) | 77.4% / 0.52 (7) | 80.1% / 1.18 (16) | 85.3% / 2.95 (40) | 87.9% / 4.20 (57) |
| int8 new (neutral calib) | 80.2% / 1.10 (15) | 81.1% / 1.18 (16) | 85.9% / 2.21 (30) | 88.1% / 4.27 (58) |

## mn02, 3 s window, sins_8k, n-shots

| variant | budget 0.5/h | budget 1/h | budget 3/h | budget 6/h |
|---|---|---|---|---|
| fp32 | 81.7% / 0.88 (12) | 83.6% / 2.50 (34) | 85.9% / 4.27 (58) | 89.1% / 5.89 (80) |
| int8 old (ESC-50 calib) | 79.8% / 0.81 (11) | 82.4% / 1.33 (18) | 85.5% / 3.09 (42) | 88.6% / 5.01 (68) |
| int8 new (neutral calib) | 81.0% / 1.62 (22) | 82.0% / 1.91 (26) | 86.6% / 3.17 (43) | 88.6% / 4.34 (59) |

### per-hazard recall, mn04 5 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 47% | 46% | 42% |
| explosion | 39% | 11% | 17% |
| glass_break | 68% | 67% | 66% |
| scream | 47% | 47% | 51% |
| alarm | 31% | 24% | 27% |
| baby_cry | 62% | 46% | 48% |
| siren | 72% | 77% | 71% |
| shout_yell | 6% | 0% | 3% |
| fire | 5% | 8% | 6% |
| fireworks | 52% | 52% | 49% |
| dog_bark | 74% | 67% | 63% |

### per-hazard recall, mn04 5 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 33% | 53% | 31% |
| explosion | 100% | 100% | 100% |
| glass_break | 84% | 89% | 87% |
| scream | 78% | 82% | 82% |
| alarm | 94% | 94% | 96% |
| baby_cry | 89% | 80% | 78% |
| siren | 92% | 94% | 95% |
| shout_yell | 7% | 13% | 16% |
| fire | 51% | 43% | 60% |
| fireworks | 97% | 98% | 97% |
| dog_bark | 98% | 98% | 98% |

### per-hazard recall, mn02 5 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 36% | 30% | 26% |
| explosion | 6% | 0% | 11% |
| glass_break | 38% | 35% | 39% |
| scream | 39% | 41% | 36% |
| alarm | 45% | 39% | 29% |
| baby_cry | 62% | 55% | 62% |
| siren | 72% | 62% | 62% |
| shout_yell | 0% | 1% | 1% |
| fire | 6% | 6% | 4% |
| fireworks | 45% | 41% | 39% |
| dog_bark | 67% | 48% | 65% |

### per-hazard recall, mn02 5 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 86% | 72% | 76% |
| explosion | 100% | 100% | 100% |
| glass_break | 92% | 93% | 89% |
| scream | 83% | 93% | 84% |
| alarm | 76% | 61% | 75% |
| baby_cry | 95% | 97% | 96% |
| siren | 99% | 98% | 96% |
| shout_yell | 3% | 7% | 6% |
| fire | 75% | 68% | 62% |
| fireworks | 98% | 97% | 98% |
| dog_bark | 99% | 98% | 100% |

### per-hazard recall, mn04 3 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 56% | 43% | 40% |
| explosion | 28% | 11% | 22% |
| glass_break | 66% | 59% | 57% |
| scream | 44% | 42% | 40% |
| alarm | 47% | 39% | 45% |
| baby_cry | 76% | 62% | 66% |
| siren | 78% | 72% | 70% |
| shout_yell | 4% | 6% | 3% |
| fire | 7% | 5% | 6% |
| fireworks | 54% | 50% | 50% |
| dog_bark | 74% | 65% | 70% |

### per-hazard recall, mn04 3 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 41% | 59% | 56% |
| explosion | 100% | 100% | 100% |
| glass_break | 84% | 86% | 84% |
| scream | 78% | 84% | 82% |
| alarm | 96% | 92% | 94% |
| baby_cry | 88% | 90% | 89% |
| siren | 95% | 95% | 95% |
| shout_yell | 9% | 16% | 12% |
| fire | 54% | 54% | 51% |
| fireworks | 98% | 99% | 96% |
| dog_bark | 98% | 98% | 97% |

### per-hazard recall, mn02 3 s asc_full, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 37% | 47% | 41% |
| explosion | 17% | 17% | 11% |
| glass_break | 40% | 38% | 32% |
| scream | 30% | 27% | 32% |
| alarm | 35% | 35% | 55% |
| baby_cry | 68% | 65% | 62% |
| siren | 74% | 67% | 71% |
| shout_yell | 0% | 1% | 1% |
| fire | 5% | 2% | 7% |
| fireworks | 59% | 50% | 51% |
| dog_bark | 74% | 61% | 58% |

### per-hazard recall, mn02 3 s sins_8k, n-shots, budget 3/h

| hazard | fp32 | int8 old (ESC-50 calib) | int8 new (neutral calib) |
|---|---|---|---|
| gunshot | 80% | 78% | 83% |
| explosion | 100% | 100% | 100% |
| glass_break | 92% | 92% | 93% |
| scream | 84% | 93% | 88% |
| alarm | 67% | 63% | 57% |
| baby_cry | 99% | 100% | 99% |
| siren | 99% | 99% | 100% |
| shout_yell | 3% | 3% | 6% |
| fire | 76% | 68% | 73% |
| fireworks | 100% | 98% | 100% |
| dog_bark | 98% | 98% | 99% |

`,E=`# Supervised linear head on the AudioSet logits vs baseline v2 (MN04 fp32, 2 s windows, N-shots)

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
`,D=`# Tyto MN02 block sweep at 2 s / 1 s

The study tests all 16 subsets of the four pooled feature blocks already exported by Tyto 3.5, including the logits-only and all-four controls. It uses the released INT8 model, a 2 s audio window and a 1 s hop. Every arm keeps the same 18 direct AudioSet logits and four crying-related logits. The full readout has 118 values and the logits-only readout has 22. [Shipped feature layout](../../../../src/rsed/metadata/detectors/tyto_3.5/features.json)

Tyto 3.6 packages the two-block \`b5+b11\` configuration with home and hospital thresholds at 2/day. [Tyto 3.6 release](../tyto_3.6/README.md)

## Result

**Keep all four blocks for the general Tyto 3.5 detector.** The complete readout has the highest mean mixture recall across the two sites and budgets at comparable background false alarms. The all-four refit reproduces the shipped replay and dataset results. The best eligible smaller readout by the overall selection rule is \`b5+b13\`, with a mean 5 s mixture recall of 37.62% versus 40.75% for all four. Dropping \`b13\` alone costs 3.86 percentage points in this mean, the largest loss among the four single-block removals.

In the hospital-only dataset selection, \`b5+b11+b13\` gains only 0.15 percentage points in mean mixture recall over all four. On the real recordings it detects 141 and 155 events at the two budgets, versus 144 and 167 with all four. The paired drop at 2/day is 3.40 points (95% interval −6.15 to −0.76). The small mixture gain fails to transfer to the real recordings.

### Hospital operating points

The alternative \`b5+b11\` is more interesting at the lower observed false-alarm rates. At 1/day it ties \`b5+b13\` for the most detected real events among all 16 readouts. The 8-event gain over full Tyto corresponds to +2.27 points with a paired interval of −2.84 to +7.61. It also has weaker 5 s mixture recall at that nominal budget.

| Readout | Nominal budget per hazard | Hospital mixture recall @5 s | CochlScene Val alarms, median / replay draw | Real hits @5 s |
|---|---:|---:|---:|---:|
| All four | 1/day | 40.75% | 8 / 8 | 144/353 (40.8%) |
| b5+b11 | 1/day | 36.11% | 3 / 4 | 152/353 (43.1%) |
| b5+b11 | 2/day | 41.32% | 7 / 7 | 164/353 (46.5%) |
| b5+b13+b15 | 2/day | 43.47% | 6 / 6 | 157/353 (44.5%) |
| All four | 2/day | 45.48% | 10 / 10 | 167/353 (47.3%) |

At the 2/day calibration, \`b5+b11\` detects 20 more real events than full Tyto at 1/day, with 7 versus 8 observed Val alarms. The 5.67-point gain has an exploratory paired interval of +1.02 to +10.47 points. This is a cross-budget observation from the sweep, with an interval unadjusted for comparing multiple readouts. Full Tyto at 2/day still catches three more events and has 10 observed Val alarms. Baby crying accounts for 11 of the 20 net gains over full Tyto at 1/day. The two-block readout detects fewer sirens at that comparison point, 9/16 versus 12/16.

### All readouts

Mixture recall within 5 s is averaged across the four operating points, with equal weight per site and budget. Hospital and home replay columns show real detected events at the 1/day and 2/day settings. The detailed data includes both budgets and sites, each hospital draw, per-hazard counts and paired intervals for the selected arms. [Full results](results.json)

| Blocks | Values | Mean mixture recall @5 s | Meets all background alarm limits | Real hospital @5 s | Real home @5 s |
|---|---:|---:|:---:|---:|---:|
| \`b5+b11+b13+b15\` | 118 | 40.75% | Yes | 144 / 167 | 212 / 222 |
| \`b5+b13+b15\` | 94 | 40.18% | No | 140 / 157 | 200 / 209 |
| \`b11+b13+b15\` | 110 | 39.33% | No | 136 / 163 | 196 / 210 |
| \`b5+b11+b13\` | 86 | 39.16% | No | 141 / 155 | 199 / 213 |
| \`b13+b15\` | 86 | 38.54% | No | 142 / 150 | 180 / 193 |
| \`b5+b13\` | 62 | 37.62% | Yes | 152 / 159 | 202 / 209 |
| \`b11+b13\` | 78 | 37.23% | No | 140 / 160 | 191 / 200 |
| \`b5+b11+b15\` | 86 | 36.89% | No | 149 / 161 | 201 / 218 |
| \`b13\` | 54 | 35.73% | No | 133 / 145 | 179 / 192 |
| \`b11+b15\` | 78 | 34.96% | No | 139 / 155 | 195 / 212 |
| \`b5+b15\` | 62 | 34.20% | No | 138 / 151 | 192 / 205 |
| \`b5+b11\` | 54 | 33.92% | Yes | 152 / 164 | 204 / 215 |
| \`b15\` | 54 | 32.62% | No | 136 / 145 | 163 / 173 |
| \`b11\` | 46 | 32.44% | Yes | 138 / 159 | 188 / 203 |
| \`b5\` | 30 | 28.43% | No | 129 / 146 | 171 / 187 |
| Logits only | 22 | 26.71% | No | 118 / 135 | 144 / 150 |

The INT8 cache passed byte comparisons against TFLite Micro on 380 sampled windows across all ten dataset parts. All 98 real-life caches match the shipped model hash. The build and real-life test suite passed 17 tests. Three optional full-freeze fixtures were skipped.

## Protocol

- **Training.** Each subset refits every 3.5 head from the same cached INT8 windows with the standard optimizer, weight-decay rules and held-out splits. The all-four arm is refit under the same conditions as the other 15 arms. The separately reported shipped replay uses the released final heads and default thresholds and provides a check against the existing detector.
- **Calibration.** Each arm uses the standard k-of-n, fallback, relabelling and per-site calibration. The two nominal budgets are one and two false alarms per day per hazard. The hospital-like results use the standard five reviewed CochlScene calibration draws and held-out mixture events, with false alarms counted on reviewed CochlScene Val. The quiet-site arm uses the first 24 hours of SINS for calibration and the SINS test mixtures and background for evaluation.
- **Selection.** Choose by class-aware mixture recall within 5 s, averaged equally over the two sites and two budgets. Eligible arms have at most as many observed background alarm episodes as the all-four refit at every corresponding operating point, using the median of the five hospital draws. The per-site selections use the same rule within that site. Ties favour fewer alarm episodes, then fewer feature values.
- **Real replay.** Reuse the same 98 labelled recordings, window starts and 353 events for all detector arms. Hospital replay uses the designated threshold draw. The standard class-aware metric allows the two paired class swaps when the true class also scores at least 0.9. The report also includes strict-label counts and any-hazard counts. Fixed-threshold paired intervals resample whole recordings 3,000 times. These recordings provide a retrospective comparison across the preselected variant and the all-four control.
- **Scope.** The subset is applied to the head input. Timing and firmware export remain separate measurements.

## Reproduce

Use the standard Tyto 3.5 feature caches, SINS and CochlScene manifests, crying mixtures, head build artifacts for the shipped replay and cached Tyto features for the real-life PCM. From the repo root, run the experiment with five independent one-thread workers.

\`\`\`bash
export PYTHONPATH=src CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MALLOC_ARENA_MAX=2
.venv/bin/python research/benchmark_results/labelled_hazards/mn02_block_sweep/experiment.py --workers 5
\`\`\`

The runner stores each arm atomically in \`results/mn02_block_sweep/arms/\` and writes a combined summary when the sweep finishes.
`,O="# Bubo MN05 block sweep at 2 s / 1 s\n\nThis study repeats the Tyto MN02 protocol on Bubo 3.5. It tests all 16 subsets of the exported INT8 readouts `b5`, `b11`, `b13` and `b15`. Their widths are 24, 56, 80 and 80 respectively. Every arm keeps the same 19 direct AudioSet logits and four crying-related logits, so the readouts range from 23 values with logits alone to 263 with all four blocks. The audio window is 2 s with a 1 s hop. [Tyto protocol](../mn02_block_sweep/README.md) · [Bubo feature layout](../../../../src/rsed/metadata/detectors/bubo_3.5/features.json)\n\n## Result\n\n**The four-block readout wins on the mixture selection rule for both sites together and for home alone.** Its overall score is 55.31%. The closest eligible smaller readout is `b13+b15` at 54.63%. The highest unconstrained score, 55.32% for `b11+b13+b15`, comes with more background alarms at hospital 1/day and home 2/day. Removing `b13` has the largest effect among the four single-block removals, a 2.35-point drop in mean mixture recall. The Tyto combination `b5+b11` scores 46.36% on Bubo and exceeds the control's background alarm count at all four points.\n\n**The hospital mixture selection picks `b5+b11+b13`.** It raises mean hospital mixture recall from 54.38% to 56.10% and reduces the head input from 263 to 183 values. Its median background alarms are 3 and 6 at the two budgets, compared with 3 and 8 for all four. On real recordings it gains 16 and 7 hospital events. These changes are +4.53 percentage points at 1/day (paired 95% interval +1.96 to +7.44) and +1.98 at 2/day (−0.35 to +4.24). Adult crying accounts for 11 of the 16 net gains at 1/day. At home, the same subset drops from 56.24% to 53.03% mean mixture recall and catches 249 and 280 real events, alongside 253 and 269 for all four.\n\n### Hospital operating points on real recordings\n\nThe operating-point comparisons below use the same 353 real events. The first background count is the median of five calibration draws, and the second is the count for the draw used in real replay.\n\n| Readout | Nominal budget per hazard | Mixture recall @5 s | CochlScene Val alarms, median / replay draw | Real hits @5 s |\n|---|---:|---:|---:|---:|\n| All four | 1/day | 51.93% | 3 / 2 | 178/353 (50.4%) |\n| `b5+b11+b13` | 1/day | 53.99% | 3 / 3 | 194/353 (55.0%) |\n| `b11+b15` | 1/day | 50.02% | 3 / 3 | 207/353 (58.6%) |\n| All four | 2/day | 56.84% | 8 / 8 | 207/353 (58.6%) |\n| `b5+b11+b13` | 2/day | 58.21% | 6 / 6 | 214/353 (60.6%) |\n| `b11+b13` | 2/day | 56.96% | 8 / 8 | 228/353 (64.6%) |\n\nAmong the readouts within the hospital median alarm limit for each point, `b11+b15` catches the most real events at 1/day. That gain of 29 events comes with one extra background alarm in the replay draw and 1.91 points less mixture recall. At 2/day, `b11+b13` catches the most real events. Its gain of 21 events has a paired interval of +2.76 to +10.32 percentage points. Baby crying improves from 41/56 to 51/56 and adult crying from 20/63 to 29/63.\n\nAt home, `b11+b13` at 2/day catches 269 real events with 3 SINS alarms, compared with 253 events and 4 alarms for all-four Bubo at 1/day. Mixture recall is 53.32% and 54.46% respectively. The change of +4.53 points on real recordings has a paired interval of +1.54 to +7.95. The comparisons identified by real replay are exploratory and use intervals unadjusted for the number of readouts.\n\n### All readouts\n\nThe recall score weights the two sites and two budgets equally. Each real column lists detections at 1/day and 2/day. The full data includes the five hospital draws, per-hazard counts, and paired intervals for the dataset-selected readouts. [Full results](results.json)\n\n| Blocks | Head inputs | Mean mixture recall @5 s | Meets all background alarm limits | Real hospital @5 s | Real home @5 s |\n|---|---:|---:|:---:|---:|---:|\n| `b11+b13+b15` | 239 | 55.32% | No | 187 / 209 | 249 / 262 |\n| `b5+b11+b13+b15` | 263 | 55.31% | Yes | 178 / 207 | 253 / 269 |\n| `b13+b15` | 183 | 54.63% | Yes | 190 / 217 | 233 / 247 |\n| `b5+b11+b13` | 183 | 54.57% | Yes | 194 / 214 | 249 / 280 |\n| `b5+b13+b15` | 207 | 53.50% | Yes | 184 / 213 | 248 / 259 |\n| `b11+b13` | 159 | 53.15% | No | 211 / 228 | 253 / 269 |\n| `b5+b11+b15` | 183 | 52.97% | No | 189 / 218 | 242 / 262 |\n| `b11+b15` | 159 | 52.76% | No | 207 / 213 | 234 / 249 |\n| `b5+b13` | 127 | 51.97% | No | 201 / 219 | 235 / 267 |\n| `b13` | 103 | 51.70% | No | 198 / 219 | 234 / 249 |\n| `b5+b15` | 127 | 50.33% | No | 190 / 223 | 236 / 254 |\n| `b15` | 103 | 50.06% | No | 188 / 207 | 214 / 236 |\n| `b5+b11` | 103 | 46.36% | No | 195 / 206 | 228 / 252 |\n| `b11` | 79 | 45.59% | No | 203 / 219 | 234 / 255 |\n| `b5` | 47 | 37.34% | No | 189 / 200 | 200 / 215 |\n| Logits only | 23 | 28.90% | No | 140 / 165 | 164 / 174 |\n\n## Protocol\n\n- **Training.** The sweep refits the main, baby-cry and adult-cry heads for every subset, using the same INT8 windows, optimizer, weight-decay rules and train/holdout split. The all-four refit is the control. The separate `shipped` arm uses the released final heads, the corresponding held-out heads and the release's frozen thresholds for the 1/day real replay.\n- **Calibration.** Each arm uses the standard k-of-n, fallback, relabelling and site calibration at nominal budgets of 1 and 2 false alarms per day per hazard. The home evaluation uses 2,275 SINS test mixture events and 13.58 hours of SINS test background. The hospital evaluation uses 1,700 held-out mixture events and 6.475 hours of reviewed CochlScene Val background, with five standard calibration draws.\n- **Selection.** The primary score is mean class-aware mixture recall within 5 s, with equal weight per site and budget. An eligible subset must have at most as many observed background alarm episodes as the all-four refit at every corresponding point. The hospital constraint uses the median of the five draws. Site-only rankings use the same rule within that site. Ties favour fewer observed alarms and then fewer feature values.\n- **Real replay.** The 98 committed labelled recordings contain 353 events. Both site configurations replay the same audio. Hospital replay uses the designated calibration draw. The standard metric accepts the alarm/siren and scream/adult-cry class swap when the labelled class also scores at least 0.9. The data includes strict-label and any-hazard recall, plus paired 95% intervals from resampling whole recordings 3,000 times. Real replay is a retrospective measure outside the dataset selection rule.\n- **Scope.** The sweep changes the inputs to the heads while reusing the Bubo 3.5 feature graph and cached outputs. Feature width measures the size of the head input. Measuring device latency would require exporting and benchmarking each candidate.\n\nThe all-four refit reproduced the shipped recall and alarm counts at all four operating points, including the per-event real recall decisions. The adult-cry head's held-out average precision differed by about 0.00000006. The INT8 cache was byte-identical to TFLite Micro on 372 sampled windows across all ten parts, and the real recording caches matched the shipped feature graph hash. The build and real-life tests passed 17 cases with three optional full-freeze cases skipped.\n\n## Reproduce\n\nUse the Bubo 3.5 feature caches, SINS and CochlScene manifests, crying mixtures, the released head build artifacts and the cached Bubo features for the real recordings. Run from the repo root with two independent one-thread workers.\n\n```bash\nexport PYTHONPATH=src CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MALLOC_ARENA_MAX=2\n.venv/bin/python research/benchmark_results/labelled_hazards/mn02_block_sweep/experiment.py --model bubo_3.5 --workers 2\n```\n\nThe runner stores each arm atomically in `results/mn05_block_sweep/arms/` and writes a combined summary after the sweep.\n",k=`# Pretrained glass-break detectors versus Strix 3.5

The experiment compares glass detection using the released NXP Baby Crying/Glass Breaking model, the Zalmotek Edge Impulse glass-breaking project, and the Infineon DEEPCRAFT glass-break model. All candidates keep their pretrained weights. Strix uses its released feature graph and heads on the same recordings.

## Matched background alarms

Each cell gives hits within 5 s. The candidate rows use the single-window decision at no more than the Strix glass alarm count. The two test background limits are zero episodes at home and two in the hospital-like profile. [Full measurements](results.json)

| Model or readout | Real home | SINS mixtures | Real hospital | Held-out CochlScene mixtures |
|---|---:|---:|---:|---:|
| Strix 3.5 | 16/44 | 148/465 | 7/44 | 119/231 |
| NXP INT8 | 0/44 | 0/465 | 0/44 | 0/231 |
| Edge Impulse INT8 | 0/44 | 0/465 | 0/44 | 0/231 |
| Infineon, 20 bands | 34/44 | 2/465 | 0/44 | 0/231 |
| Infineon, first 20 of 30 bands | 2/44 | 1/465 | 0/44 | 0/231 |
| NXP, scores before output quantization | 0/44 | 0/465 | 5/44 | 4/231 |

The Infineon 20-band home gain comes entirely from one source video. It detects 29/37 there versus 11/37 for Strix. Both detect 5/7 on the remaining sources. That threshold yields 2,595 glass alarm episodes when transferred to the hospital-like background. The two possible filterbank interpretations also disagree sharply. These results support keeping Strix as the reference for both environments.

The two-of-three sensitivity check at the same observed alarm limits gives 31/44 on real home audio for Infineon with 20 bands and 3/44 on real hospital audio for NXP before output quantization. The other real recall counts are the same as in the table. Both NXP and Edge Impulse saturate their exported INT8 outputs on benign windows, so their lowest feasible thresholds can lie above their maximum representable score.

On SINS background, NXP reaches its maximum on 247 windows across 125 episodes. Edge Impulse reaches its maximum on 36,352 windows across 1,341 episodes. At the nominal calibration, both models yield zero hits at both sites. Infineon with 20 bands detects 35/44 real home events with three SINS alarm episodes and detects 0/44 real hospital events with one CochlScene Val episode in the device draw.

## Audio and decisions

- SINS home uses the first 24 hours for calibration, 13.58 hours of test background and 465 test glass mixtures. The hospital-like profile uses the five standard CochlScene Train draws, 6.475 hours of reviewed CochlScene Val background and 231 held-out glass mixtures. The test includes 44 labelled glass events in 98 real recordings.
- The runner uses the repository's original render, bandwidth and window tables. Each decision uses the highest glass score from native model patches contained in a 2 s window and emits decisions every 1 s, aligned with Strix. NXP and Edge Impulse use approximately 1 s of audio per patch and a 0.5 s patch hop. Infineon uses 60 spectral frames and a 0.1 s patch hop.
- The nominal comparison applies the Strix glass rule, 2-of-3 with 3-window evidence fallback, and calibrates both thresholds on the usual calibration streams. The matched comparison chooses a threshold on the separate background evaluation stream to stay within the observed Strix glass alarm count for that profile. It reports 1-of-1 and 2-of-3 as separate exploratory operating points. Event results are evaluated after selecting thresholds from background alone.
- The real replay uses the same 5 s detection deadline and 2 s tolerance after a labelled event ends. The mixture metric follows Strix's per-event episode onset convention. An alarm here is one contiguous glass alert episode. Scores on the mixture sets may include shared source audio. In particular, 15 SINS and 14 hospital mixtures contain a Freesound ID also listed in the public Infineon training manifest.

## Model artifacts

1. **NXP.** Extract the byte array \`g_model\` from \`micro_speech_model_data.c\` inside the [official NXP patch](https://github.com/nxp-imx-support/nxp-demo-experience-assets/tree/lf-6.12.3_1.0.0/patches). It is 11,368 bytes with SHA-256 \`d050ea03150ee80f72bcef57495ccae2f6d88b4d7da9d15a8ebe5622216eb347\`. The frontend implements the published per-frame FFT magnitude, per-band peak and normalization in NumPy. Fully silent FFT frames use −128. The \`nxp_before_softmax\` arm recomputes softmax from the dequantized INT8 input of that operation to preserve score distinctions lost at the exported output.
2. **Edge Impulse.** Use the INT8 WebAssembly deployment of [Zalmotek's public project](https://studio.edgeimpulse.com/public/139844/latest). The evaluated public browser launch ID is 145856 and deployment version is 2. Extract the two files named \`edge-impulse-standalone.js\` and \`edge-impulse-standalone.wasm\` from the archive's \`node/\` directory. The public deployment implements the vendor frontend and score readout. It reports 16,000 input samples at 16 kHz. The artifact size in the results includes the WebAssembly runtime.
3. **Infineon.** Convert [the published Keras model](https://github.com/Infineon/deepcraft-studio-accelerators/tree/main/GlassBreakDetection/Models/conv2d-medium-speed-1) to FP32 TFLite. The H5 mapping assigns glass to output 1. The serialized preprocessing lists 30 mel bands and the model consumes 20. The \`infineon\` arm builds a 20-band filterbank and the \`infineon_crop20\` arm reads the first 20 bands from the configured 30. Both results are exploratory. The distributed fixture reports a shorter duration and a different stride, so it could not establish numerical parity for this frontend.

All measurements are from PC replay using the published model files.

## Reproduce

Use the repository's prepared real recordings, source datasets, Strix feature caches and held-out heads. Run from the repo root. The Edge Impulse runner requires Node.js.

\`\`\`bash
export PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/pretrained_glass
.venv-export/bin/python "$study/score.py" nxp /path/to/nxp.tflite
.venv-export/bin/python "$study/score.py" nxp_before_softmax /path/to/nxp.tflite
.venv-export/bin/python "$study/score.py" edge_impulse /path/to/edge-impulse-standalone.js
.venv-export/bin/python "$study/score.py" infineon /path/to/infineon-fp32.tflite
.venv-export/bin/python "$study/score.py" infineon_crop20 /path/to/infineon-fp32.tflite
.venv-export/bin/python "$study/compare.py" --models nxp edge_impulse infineon infineon_crop20 nxp_before_softmax
\`\`\`
`,A=`# Branch A: labelled hazards from the AudioSet head (MN04 fp32 (PyTorch))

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
`,j=`# Branch A: labelled hazards from the AudioSet head (no context) — 1 s window

Protocol (same alert logic as the TUT Rare anomaly benchmark and \`context.alerts\`):
  * one detector per enabled hazard; score of a window = max sigmoid over the hazard's AudioSet classes
  * consecutive windows above a detector's threshold form one alert episode; the system alarm is the union
  * thresholds: per hazard, the lowest threshold whose episodes on the TUNE background streams stay within
    \`budget / n_hazards\` per hour (system budgets 3 / 6 / 12 per hour); fixed on test
  * optional classes (\`Hazard.audioset_optional\`) are added greedily when they raise the TUNE recall of
    that hazard at its budget; never chosen on test
  * an event is detected when an episode of the hazard's own detector STARTS in a window overlapping it
    (\`recall\`); \`recall_any\` accepts any detector; delay = end of that window - event onset
  * false alarms per hour on the TEST background streams (whole ASC clips / SINS minutes), overall and per
    scene, with episode counts and a Poisson 95 % upper bound (few hours per scene)
  * decision rules ("shots"): one-shot = a window above threshold alerts; N-shots k-of-n = at least k of the
    last n windows (of the same stream) are above threshold. Impulsive hazards may use one-shot or 2-of-2 (the
    two overlapping windows that contain a short event); continuous hazards choose among RULES["continuous"].
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept
    ("n-shots"), or a fixed rule per kind is used without tuning ("fixed", see fixed_rule).
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 0.5/h | 9.4% | 10.7% | 0.9 (3) | city_center 4.6 (21.9) | 54.5% | 96.2% | 0.171 |
| mn02 | asc_full | one-shot | 1/h | 9.4% | 10.7% | 0.9 (3) | city_center 4.6 (21.9) | 54.5% | 96.2% | 0.171 |
| mn02 | asc_full | one-shot | 3/h | 17.4% | 20.4% | 2.8 (9) | park 13.8 (35.8) | 58.3% | 95.4% | 0.294 |
| mn02 | asc_full | one-shot | 6/h | 26.1% | 31.6% | 9.2 (30) | tram 36.9 (66.6) | 62.2% | 94.0% | 0.409 |
| mn02 | asc_full | one-shot | 12/h | 32.7% | 39.4% | 14.2 (46) | tram 41.5 (72.5) | 64.9% | 92.0% | 0.483 |
| mn02 | asc_full | n-shots | 0.5/h | 17.2% | 19.3% | 1.2 (4) | city_center 9.2 (29.1) | 58.6% | 100.0% | 0.294 |
| mn02 | asc_full | n-shots | 1/h | 17.2% | 19.3% | 1.2 (4) | city_center 9.2 (29.1) | 58.6% | 100.0% | 0.294 |
| mn02 | asc_full | n-shots | 3/h | 25.5% | 30.3% | 4.3 (14) | city_center 18.5 (42.2) | 62.4% | 97.0% | 0.404 |
| mn02 | asc_full | n-shots | 6/h | 29.9% | 34.1% | 6.8 (22) | tram 27.7 (54.7) | 64.1% | 94.5% | 0.454 |
| mn02 | asc_full | n-shots | 12/h | 34.9% | 40.5% | 15.4 (50) | city_center 41.5 (72.5) | 65.9% | 91.8% | 0.505 |
| mn02 | asc_full | fixed | 0.5/h | 14.9% | 16.9% | 0.9 (3) | city_center 9.2 (29.1) | 57.4% | 100.0% | 0.259 |
| mn02 | asc_full | fixed | 1/h | 14.9% | 16.9% | 0.9 (3) | city_center 9.2 (29.1) | 57.4% | 100.0% | 0.259 |
| mn02 | asc_full | fixed | 3/h | 22.9% | 26.6% | 2.8 (9) | city_center 13.8 (35.8) | 61.0% | 96.5% | 0.370 |
| mn02 | asc_full | fixed | 6/h | 26.2% | 31.1% | 4.9 (16) | city_center 23.1 (48.5) | 62.5% | 95.2% | 0.411 |
| mn02 | asc_full | fixed | 12/h | 31.0% | 36.4% | 11.1 (36) | cafe/restaurant 27.7 (54.7) | 64.2% | 92.6% | 0.464 |
| mn02 | sins_8k | one-shot | 0.5/h | 62.5% | 74.1% | 1.2 (16) | home 1.2 (1.8) | 81.1% | 99.5% | 0.768 |
| mn02 | sins_8k | one-shot | 1/h | 62.6% | 74.2% | 1.2 (16) | home 1.2 (1.8) | 81.1% | 99.5% | 0.768 |
| mn02 | sins_8k | one-shot | 3/h | 70.5% | 82.9% | 3.1 (42) | home 3.1 (4.0) | 84.9% | 99.1% | 0.824 |
| mn02 | sins_8k | one-shot | 6/h | 75.8% | 86.5% | 5.7 (77) | home 5.7 (6.9) | 87.4% | 98.7% | 0.858 |
| mn02 | sins_8k | one-shot | 12/h | 80.4% | 89.6% | 10.2 (139) | home 10.2 (11.8) | 89.3% | 97.8% | 0.883 |
| mn02 | sins_8k | n-shots | 0.5/h | 65.9% | 74.8% | 3.3 (45) | home 3.3 (4.2) | 82.6% | 98.9% | 0.791 |
| mn02 | sins_8k | n-shots | 1/h | 69.1% | 78.8% | 4.9 (67) | home 4.9 (6.0) | 84.0% | 98.6% | 0.812 |
| mn02 | sins_8k | n-shots | 3/h | 75.2% | 84.2% | 6.2 (84) | home 6.2 (7.4) | 87.0% | 98.5% | 0.853 |
| mn02 | sins_8k | n-shots | 6/h | 78.0% | 86.3% | 9.3 (126) | home 9.3 (10.8) | 87.9% | 97.2% | 0.865 |
| mn02 | sins_8k | n-shots | 12/h | 82.5% | 89.9% | 13.8 (188) | home 13.8 (15.6) | 89.6% | 96.1% | 0.888 |
| mn02 | sins_8k | fixed | 0.5/h | 52.0% | 59.5% | 2.1 (29) | home 2.1 (2.9) | 75.8% | 99.2% | 0.682 |
| mn02 | sins_8k | fixed | 1/h | 60.2% | 68.4% | 4.2 (57) | home 4.2 (5.2) | 79.8% | 98.9% | 0.748 |
| mn02 | sins_8k | fixed | 3/h | 64.6% | 72.6% | 6.3 (86) | home 6.3 (7.6) | 81.7% | 98.2% | 0.780 |
| mn02 | sins_8k | fixed | 6/h | 66.9% | 75.2% | 8.7 (118) | home 8.7 (10.1) | 82.4% | 97.1% | 0.792 |
| mn02 | sins_8k | fixed | 12/h | 70.8% | 78.4% | 14.6 (198) | home 14.6 (16.4) | 83.8% | 95.6% | 0.813 |
| mn04 | asc_full | one-shot | 0.5/h | 22.2% | 25.8% | 1.8 (6) | home 9.2 (29.1) | 60.9% | 97.9% | 0.362 |
| mn04 | asc_full | one-shot | 1/h | 22.2% | 25.8% | 1.8 (6) | home 9.2 (29.1) | 60.9% | 97.9% | 0.362 |
| mn04 | asc_full | one-shot | 3/h | 33.1% | 38.3% | 3.4 (11) | home 13.8 (35.8) | 66.1% | 97.2% | 0.494 |
| mn04 | asc_full | one-shot | 6/h | 44.0% | 51.2% | 7.1 (23) | home 18.5 (42.2) | 71.0% | 95.7% | 0.603 |
| mn04 | asc_full | one-shot | 12/h | 49.3% | 57.1% | 10.2 (33) | home 32.3 (60.7) | 73.2% | 94.6% | 0.648 |
| mn04 | asc_full | n-shots | 0.5/h | 33.6% | 38.1% | 0.6 (2) | park 4.6 (21.9) | 66.7% | 99.2% | 0.503 |
| mn04 | asc_full | n-shots | 1/h | 33.6% | 38.1% | 0.6 (2) | park 4.6 (21.9) | 66.7% | 99.2% | 0.503 |
| mn04 | asc_full | n-shots | 3/h | 40.6% | 45.1% | 2.2 (7) | home 9.2 (29.1) | 70.0% | 98.6% | 0.575 |
| mn04 | asc_full | n-shots | 6/h | 46.4% | 51.9% | 4.9 (16) | park 13.8 (35.8) | 72.6% | 97.6% | 0.629 |
| mn04 | asc_full | n-shots | 12/h | 50.3% | 56.8% | 10.5 (34) | tram 27.7 (54.7) | 74.0% | 95.6% | 0.659 |
| mn04 | asc_full | fixed | 0.5/h | 29.1% | 33.5% | 0.6 (2) | city_center 4.6 (21.9) | 64.5% | 99.3% | 0.450 |
| mn04 | asc_full | fixed | 1/h | 29.1% | 33.5% | 0.6 (2) | city_center 4.6 (21.9) | 64.5% | 99.3% | 0.450 |
| mn04 | asc_full | fixed | 3/h | 37.1% | 41.8% | 2.5 (8) | home 9.2 (29.1) | 68.2% | 98.1% | 0.538 |
| mn04 | asc_full | fixed | 6/h | 43.3% | 49.4% | 4.3 (14) | train 13.8 (35.8) | 71.0% | 97.2% | 0.599 |
| mn04 | asc_full | fixed | 12/h | 45.3% | 52.2% | 7.4 (24) | tram 18.5 (42.2) | 71.6% | 95.6% | 0.614 |
| mn04 | sins_8k | one-shot | 0.5/h | 51.9% | 60.0% | 0.3 (4) | home 0.3 (0.7) | 75.9% | 99.9% | 0.683 |
| mn04 | sins_8k | one-shot | 1/h | 52.5% | 61.5% | 0.5 (7) | home 0.5 (1.0) | 76.2% | 99.8% | 0.688 |
| mn04 | sins_8k | one-shot | 3/h | 69.9% | 84.3% | 2.8 (38) | home 2.8 (3.7) | 84.6% | 99.0% | 0.819 |
| mn04 | sins_8k | one-shot | 6/h | 76.1% | 89.2% | 4.0 (54) | home 4.0 (5.0) | 87.4% | 98.4% | 0.858 |
| mn04 | sins_8k | one-shot | 12/h | 81.4% | 92.8% | 8.2 (112) | home 8.2 (9.6) | 89.6% | 97.4% | 0.887 |
| mn04 | sins_8k | n-shots | 0.5/h | 58.8% | 71.7% | 1.0 (13) | home 1.0 (1.5) | 79.4% | 100.0% | 0.740 |
| mn04 | sins_8k | n-shots | 1/h | 64.5% | 80.0% | 2.1 (28) | home 2.1 (2.8) | 82.1% | 99.4% | 0.783 |
| mn04 | sins_8k | n-shots | 3/h | 74.2% | 84.4% | 2.2 (30) | home 2.2 (3.0) | 87.0% | 99.6% | 0.851 |
| mn04 | sins_8k | n-shots | 6/h | 78.5% | 88.9% | 4.0 (54) | home 4.0 (5.0) | 88.7% | 98.7% | 0.874 |
| mn04 | sins_8k | n-shots | 12/h | 82.4% | 91.9% | 8.8 (120) | home 8.8 (10.3) | 90.0% | 97.1% | 0.891 |
| mn04 | sins_8k | fixed | 0.5/h | 52.0% | 67.0% | 0.7 (9) | home 0.7 (1.2) | 76.0% | 99.9% | 0.684 |
| mn04 | sins_8k | fixed | 1/h | 62.0% | 76.6% | 2.6 (35) | home 2.6 (3.4) | 80.8% | 99.4% | 0.764 |
| mn04 | sins_8k | fixed | 3/h | 68.5% | 80.0% | 3.3 (45) | home 3.3 (4.2) | 84.0% | 99.3% | 0.810 |
| mn04 | sins_8k | fixed | 6/h | 72.1% | 82.9% | 5.8 (79) | home 5.8 (7.0) | 85.5% | 98.6% | 0.833 |
| mn04 | sins_8k | fixed | 12/h | 75.3% | 85.1% | 10.9 (148) | home 10.9 (12.5) | 86.5% | 97.0% | 0.848 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 8.0% | 9.4% | 0.3 (1) | park 4.6 (21.9) | 53.9% | 98.7% | 0.148 |
| mn02-int8 | asc_full | one-shot | 1/h | 8.0% | 9.4% | 0.3 (1) | park 4.6 (21.9) | 53.9% | 98.7% | 0.148 |
| mn02-int8 | asc_full | one-shot | 3/h | 14.5% | 16.9% | 2.8 (9) | train 18.5 (42.2) | 57.0% | 96.8% | 0.252 |
| mn02-int8 | asc_full | one-shot | 6/h | 21.0% | 25.7% | 5.5 (18) | park 27.7 (54.7) | 59.8% | 94.1% | 0.343 |
| mn02-int8 | asc_full | one-shot | 12/h | 28.1% | 35.6% | 12.0 (39) | park 46.2 (78.3) | 62.7% | 91.1% | 0.429 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 15.0% | 16.2% | 0.0 (0) | beach 0.0 (13.8) | 57.5% | 99.7% | 0.261 |
| mn02-int8 | asc_full | n-shots | 1/h | 15.0% | 16.2% | 0.0 (0) | beach 0.0 (13.8) | 57.5% | 99.7% | 0.261 |
| mn02-int8 | asc_full | n-shots | 3/h | 19.7% | 22.7% | 1.5 (5) | metro_station 4.6 (21.9) | 59.6% | 97.9% | 0.327 |
| mn02-int8 | asc_full | n-shots | 6/h | 25.4% | 29.5% | 4.0 (13) | metro_station 13.8 (35.8) | 62.2% | 96.2% | 0.402 |
| mn02-int8 | asc_full | n-shots | 12/h | 28.6% | 33.4% | 9.2 (30) | park 23.1 (48.5) | 63.2% | 93.2% | 0.438 |
| mn02-int8 | asc_full | fixed | 0.5/h | 12.5% | 13.9% | 0.0 (0) | beach 0.0 (13.8) | 56.2% | 99.6% | 0.221 |
| mn02-int8 | asc_full | fixed | 1/h | 12.5% | 13.9% | 0.0 (0) | beach 0.0 (13.8) | 56.2% | 99.6% | 0.221 |
| mn02-int8 | asc_full | fixed | 3/h | 17.2% | 19.8% | 1.5 (5) | metro_station 9.2 (29.1) | 58.5% | 98.5% | 0.294 |
| mn02-int8 | asc_full | fixed | 6/h | 22.0% | 26.1% | 3.7 (12) | metro_station 13.8 (35.8) | 60.6% | 96.3% | 0.359 |
| mn02-int8 | asc_full | fixed | 12/h | 24.8% | 29.2% | 6.5 (21) | tram 23.1 (48.5) | 61.5% | 93.5% | 0.392 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 51.1% | 65.3% | 0.7 (10) | home 0.7 (1.2) | 75.5% | 99.7% | 0.676 |
| mn02-int8 | sins_8k | one-shot | 1/h | 53.3% | 68.0% | 1.1 (15) | home 1.1 (1.7) | 76.5% | 99.5% | 0.694 |
| mn02-int8 | sins_8k | one-shot | 3/h | 65.2% | 77.9% | 3.1 (42) | home 3.1 (4.0) | 82.4% | 99.3% | 0.787 |
| mn02-int8 | sins_8k | one-shot | 6/h | 70.1% | 82.9% | 4.0 (55) | home 4.0 (5.1) | 84.6% | 98.8% | 0.820 |
| mn02-int8 | sins_8k | one-shot | 12/h | 76.0% | 87.0% | 8.8 (119) | home 8.8 (10.2) | 87.1% | 97.7% | 0.855 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 59.4% | 69.8% | 2.1 (29) | home 2.1 (2.9) | 79.5% | 99.3% | 0.743 |
| mn02-int8 | sins_8k | n-shots | 1/h | 65.2% | 75.1% | 3.2 (43) | home 3.2 (4.1) | 82.3% | 99.1% | 0.787 |
| mn02-int8 | sins_8k | n-shots | 3/h | 69.7% | 78.7% | 6.0 (81) | home 6.0 (7.2) | 84.1% | 97.9% | 0.814 |
| mn02-int8 | sins_8k | n-shots | 6/h | 74.6% | 83.9% | 8.2 (111) | home 8.2 (9.6) | 86.3% | 97.5% | 0.845 |
| mn02-int8 | sins_8k | n-shots | 12/h | 78.2% | 87.1% | 11.3 (153) | home 11.3 (12.9) | 87.8% | 96.7% | 0.865 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 48.6% | 55.1% | 2.3 (31) | home 2.3 (3.1) | 74.1% | 99.0% | 0.652 |
| mn02-int8 | sins_8k | fixed | 1/h | 55.0% | 63.1% | 3.1 (42) | home 3.1 (4.0) | 77.2% | 98.9% | 0.707 |
| mn02-int8 | sins_8k | fixed | 3/h | 57.8% | 66.7% | 5.0 (68) | home 5.0 (6.1) | 78.3% | 98.0% | 0.728 |
| mn02-int8 | sins_8k | fixed | 6/h | 61.7% | 71.4% | 8.0 (108) | home 8.0 (9.3) | 80.0% | 97.3% | 0.755 |
| mn02-int8 | sins_8k | fixed | 12/h | 64.7% | 74.4% | 10.5 (143) | home 10.5 (12.1) | 81.2% | 96.5% | 0.775 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 20.2% | 22.8% | 1.5 (5) | office 13.8 (35.8) | 59.8% | 97.0% | 0.335 |
| mn04-int8 | asc_full | one-shot | 1/h | 20.2% | 22.8% | 1.5 (5) | office 13.8 (35.8) | 59.8% | 97.0% | 0.335 |
| mn04-int8 | asc_full | one-shot | 3/h | 31.5% | 35.3% | 3.1 (10) | office 18.5 (42.2) | 65.1% | 96.2% | 0.475 |
| mn04-int8 | asc_full | one-shot | 6/h | 41.4% | 48.3% | 8.6 (28) | office 36.9 (66.6) | 69.1% | 92.9% | 0.573 |
| mn04-int8 | asc_full | one-shot | 12/h | 48.0% | 55.8% | 15.1 (49) | office 41.5 (72.5) | 71.6% | 90.8% | 0.628 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 30.7% | 34.6% | 1.2 (4) | office 13.8 (35.8) | 65.1% | 98.8% | 0.468 |
| mn04-int8 | asc_full | n-shots | 1/h | 30.7% | 34.6% | 1.2 (4) | office 13.8 (35.8) | 65.1% | 98.8% | 0.468 |
| mn04-int8 | asc_full | n-shots | 3/h | 34.9% | 38.5% | 1.8 (6) | office 18.5 (42.2) | 67.0% | 97.6% | 0.514 |
| mn04-int8 | asc_full | n-shots | 6/h | 42.8% | 49.4% | 8.0 (26) | office 41.5 (72.5) | 70.0% | 93.8% | 0.588 |
| mn04-int8 | asc_full | n-shots | 12/h | 46.8% | 54.4% | 16.3 (53) | tram 55.4 (89.7) | 70.8% | 90.2% | 0.616 |
| mn04-int8 | asc_full | fixed | 0.5/h | 24.4% | 27.9% | 0.6 (2) | office 9.2 (29.1) | 62.2% | 99.6% | 0.393 |
| mn04-int8 | asc_full | fixed | 1/h | 24.4% | 27.9% | 0.6 (2) | office 9.2 (29.1) | 62.2% | 99.6% | 0.393 |
| mn04-int8 | asc_full | fixed | 3/h | 33.8% | 38.5% | 3.1 (10) | office 27.7 (54.7) | 66.4% | 97.1% | 0.501 |
| mn04-int8 | asc_full | fixed | 6/h | 36.4% | 43.2% | 7.1 (23) | office 55.4 (89.7) | 67.3% | 95.2% | 0.526 |
| mn04-int8 | asc_full | fixed | 12/h | 39.1% | 47.2% | 10.2 (33) | office 64.6 (101.0) | 68.3% | 94.1% | 0.552 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 55.6% | 63.2% | 0.3 (4) | home 0.3 (0.7) | 77.8% | 99.9% | 0.715 |
| mn04-int8 | sins_8k | one-shot | 1/h | 57.7% | 65.6% | 0.4 (6) | home 0.4 (0.9) | 78.8% | 99.9% | 0.731 |
| mn04-int8 | sins_8k | one-shot | 3/h | 71.7% | 82.6% | 1.9 (26) | home 1.9 (2.7) | 85.6% | 99.3% | 0.832 |
| mn04-int8 | sins_8k | one-shot | 6/h | 76.9% | 89.0% | 6.3 (85) | home 6.3 (7.5) | 87.7% | 98.2% | 0.863 |
| mn04-int8 | sins_8k | one-shot | 12/h | 82.2% | 92.2% | 9.2 (125) | home 9.2 (10.7) | 89.9% | 97.2% | 0.891 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 64.9% | 76.3% | 1.2 (16) | home 1.2 (1.8) | 82.3% | 99.5% | 0.785 |
| mn04-int8 | sins_8k | n-shots | 1/h | 68.6% | 81.2% | 1.3 (17) | home 1.3 (1.9) | 84.2% | 99.7% | 0.812 |
| mn04-int8 | sins_8k | n-shots | 3/h | 76.6% | 86.4% | 2.4 (32) | home 2.4 (3.2) | 88.0% | 99.3% | 0.865 |
| mn04-int8 | sins_8k | n-shots | 6/h | 80.6% | 90.7% | 6.4 (87) | home 6.4 (7.7) | 89.7% | 98.6% | 0.887 |
| mn04-int8 | sins_8k | n-shots | 12/h | 84.4% | 93.0% | 9.2 (125) | home 9.2 (10.7) | 91.2% | 97.7% | 0.906 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 52.3% | 69.4% | 0.4 (5) | home 0.4 (0.8) | 76.1% | 99.8% | 0.686 |
| mn04-int8 | sins_8k | fixed | 1/h | 60.0% | 74.1% | 0.7 (9) | home 0.7 (1.2) | 80.0% | 99.8% | 0.750 |
| mn04-int8 | sins_8k | fixed | 3/h | 68.4% | 80.5% | 3.4 (46) | home 3.4 (4.3) | 84.0% | 99.5% | 0.811 |
| mn04-int8 | sins_8k | fixed | 6/h | 73.8% | 84.2% | 5.1 (69) | home 5.1 (6.2) | 86.4% | 98.7% | 0.845 |
| mn04-int8 | sins_8k | fixed | 12/h | 77.8% | 86.3% | 10.5 (142) | home 10.5 (12.0) | 87.8% | 97.2% | 0.864 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 9.4% / 0.9 | 17.2% / 1.2 | 14.9% / 0.9 |
| mn02 | asc_full | 1/h | 9.4% / 0.9 | 17.2% / 1.2 | 14.9% / 0.9 |
| mn02 | asc_full | 3/h | 17.4% / 2.8 | 25.5% / 4.3 | 22.9% / 2.8 |
| mn02 | asc_full | 6/h | 26.1% / 9.2 | 29.9% / 6.8 | 26.2% / 4.9 |
| mn02 | asc_full | 12/h | 32.7% / 14.2 | 34.9% / 15.4 | 31.0% / 11.1 |
| mn02 | sins_8k | 0.5/h | 62.5% / 1.2 | 65.9% / 3.3 | 52.0% / 2.1 |
| mn02 | sins_8k | 1/h | 62.6% / 1.2 | 69.1% / 4.9 | 60.2% / 4.2 |
| mn02 | sins_8k | 3/h | 70.5% / 3.1 | 75.2% / 6.2 | 64.6% / 6.3 |
| mn02 | sins_8k | 6/h | 75.8% / 5.7 | 78.0% / 9.3 | 66.9% / 8.7 |
| mn02 | sins_8k | 12/h | 80.4% / 10.2 | 82.5% / 13.8 | 70.8% / 14.6 |
| mn02-int8 | asc_full | 0.5/h | 8.0% / 0.3 | 15.0% / 0.0 | 12.5% / 0.0 |
| mn02-int8 | asc_full | 1/h | 8.0% / 0.3 | 15.0% / 0.0 | 12.5% / 0.0 |
| mn02-int8 | asc_full | 3/h | 14.5% / 2.8 | 19.7% / 1.5 | 17.2% / 1.5 |
| mn02-int8 | asc_full | 6/h | 21.0% / 5.5 | 25.4% / 4.0 | 22.0% / 3.7 |
| mn02-int8 | asc_full | 12/h | 28.1% / 12.0 | 28.6% / 9.2 | 24.8% / 6.5 |
| mn02-int8 | sins_8k | 0.5/h | 51.1% / 0.7 | 59.4% / 2.1 | 48.6% / 2.3 |
| mn02-int8 | sins_8k | 1/h | 53.3% / 1.1 | 65.2% / 3.2 | 55.0% / 3.1 |
| mn02-int8 | sins_8k | 3/h | 65.2% / 3.1 | 69.7% / 6.0 | 57.8% / 5.0 |
| mn02-int8 | sins_8k | 6/h | 70.1% / 4.0 | 74.6% / 8.2 | 61.7% / 8.0 |
| mn02-int8 | sins_8k | 12/h | 76.0% / 8.8 | 78.2% / 11.3 | 64.7% / 10.5 |
| mn04 | asc_full | 0.5/h | 22.2% / 1.8 | 33.6% / 0.6 | 29.1% / 0.6 |
| mn04 | asc_full | 1/h | 22.2% / 1.8 | 33.6% / 0.6 | 29.1% / 0.6 |
| mn04 | asc_full | 3/h | 33.1% / 3.4 | 40.6% / 2.2 | 37.1% / 2.5 |
| mn04 | asc_full | 6/h | 44.0% / 7.1 | 46.4% / 4.9 | 43.3% / 4.3 |
| mn04 | asc_full | 12/h | 49.3% / 10.2 | 50.3% / 10.5 | 45.3% / 7.4 |
| mn04 | sins_8k | 0.5/h | 51.9% / 0.3 | 58.8% / 1.0 | 52.0% / 0.7 |
| mn04 | sins_8k | 1/h | 52.5% / 0.5 | 64.5% / 2.1 | 62.0% / 2.6 |
| mn04 | sins_8k | 3/h | 69.9% / 2.8 | 74.2% / 2.2 | 68.5% / 3.3 |
| mn04 | sins_8k | 6/h | 76.1% / 4.0 | 78.5% / 4.0 | 72.1% / 5.8 |
| mn04 | sins_8k | 12/h | 81.4% / 8.2 | 82.4% / 8.8 | 75.3% / 10.9 |
| mn04-int8 | asc_full | 0.5/h | 20.2% / 1.5 | 30.7% / 1.2 | 24.4% / 0.6 |
| mn04-int8 | asc_full | 1/h | 20.2% / 1.5 | 30.7% / 1.2 | 24.4% / 0.6 |
| mn04-int8 | asc_full | 3/h | 31.5% / 3.1 | 34.9% / 1.8 | 33.8% / 3.1 |
| mn04-int8 | asc_full | 6/h | 41.4% / 8.6 | 42.8% / 8.0 | 36.4% / 7.1 |
| mn04-int8 | asc_full | 12/h | 48.0% / 15.1 | 46.8% / 16.3 | 39.1% / 10.2 |
| mn04-int8 | sins_8k | 0.5/h | 55.6% / 0.3 | 64.9% / 1.2 | 52.3% / 0.4 |
| mn04-int8 | sins_8k | 1/h | 57.7% / 0.4 | 68.6% / 1.3 | 60.0% / 0.7 |
| mn04-int8 | sins_8k | 3/h | 71.7% / 1.9 | 76.6% / 2.4 | 68.4% / 3.4 |
| mn04-int8 | sins_8k | 6/h | 76.9% / 6.3 | 80.6% / 6.4 | 73.8% / 5.1 |
| mn04-int8 | sins_8k | 12/h | 82.2% / 9.2 | 84.4% / 9.2 | 77.8% / 10.5 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.4% | 0.4% | 0.0% | 1.61 s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 1.8% | 1.8% | 0.4% | 1.23 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 8.1% | 13.2% | 4.8% | 0.81 s | 0.00 (0) | - | baby_cry 3%, siren 3%, explosion 1% |
| alarm | 1-of-1 | 51 | 11.8% | 11.8% | 5.9% | 2.03 s | 0.31 (1) | Buzzer | - |
| baby_cry | 1-of-1 | 120 | 37.5% | 40.8% | 2.5% | 2.59 s | 0.00 (0) | - | scream 10%, explosion 1% |
| siren | 1-of-1 | 141 | 17.0% | 20.6% | 1.4% | 1.68 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | gunshot 1%, scream 1% |
| fire | 1-of-1 | 255 | 6.7% | 6.7% | 0.4% | 3.33 s | 0.31 (1) | - | - |
| fireworks | 1-of-1 | 210 | 4.3% | 4.3% | 1.0% | 2.59 s | 0.00 (0) | - | fire 0% |
| dog_bark | 1-of-1 | 243 | 20.2% | 20.2% | 10.3% | 0.98 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 1% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 1.8% | 1.8% | 0.4% | 1.23 s | 0.00 (0) | Glass | - |
| scream | 2-of-3 | 273 | 20.1% | 27.8% | 1.5% | 1.35 s | 0.00 (0) | - | siren 7%, alarm 3%, shout_yell 1% |
| alarm | 8-of-10 | 51 | 37.3% | 41.2% | 0.0% | 4.05 s | 0.00 (0) | Buzzer | siren 4% |
| baby_cry | 4-of-5 | 120 | 38.3% | 46.7% | 0.0% | 2.59 s | 0.00 (0) | - | scream 25%, shout_yell 2%, explosion 1% |
| siren | 6-of-8 | 141 | 41.8% | 41.8% | 0.0% | 3.38 s | 0.00 (0) | - | alarm 16%, dog_bark 1% |
| shout_yell | 3-of-4 | 69 | 2.9% | 7.2% | 0.0% | 1.87 s | 0.00 (0) | - | scream 4% |
| fire | 3-of-4 | 255 | 4.7% | 5.1% | 0.0% | 3.04 s | 0.92 (3) | - | alarm 0% |
| fireworks | 2-of-2 | 210 | 13.3% | 13.3% | 2.4% | 2.87 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-6 | 243 | 42.0% | 42.0% | 0.0% | 2.39 s | 0.00 (0) | - | scream 0% |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 1% |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 2-of-2 | 279 | 0.7% | 0.7% | 0.4% | 1.74 s | 0.00 (0) | Glass | - |
| scream | 4-of-5 | 273 | 4.8% | 12.8% | 0.0% | 2.38 s | 0.00 (0) | - | siren 8%, baby_cry 1%, alarm 1% |
| alarm | 4-of-5 | 51 | 21.6% | 37.3% | 0.0% | 2.25 s | 0.00 (0) | Buzzer | siren 16% |
| baby_cry | 4-of-5 | 120 | 38.3% | 42.5% | 0.0% | 2.59 s | 0.00 (0) | - | scream 14%, shout_yell 1%, dog_bark 1% |
| siren | 4-of-5 | 141 | 47.5% | 47.5% | 0.0% | 2.52 s | 0.00 (0) | - | alarm 9% |
| shout_yell | 4-of-5 | 69 | 1.4% | 2.9% | 0.0% | 2.88 s | 0.00 (0) | - | scream 3% |
| fire | 4-of-5 | 255 | 4.7% | 4.7% | 0.0% | 3.41 s | 0.62 (2) | - | - |
| fireworks | 2-of-2 | 210 | 13.3% | 13.3% | 2.4% | 2.87 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-5 | 243 | 42.4% | 42.4% | 0.0% | 2.34 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 68.7% | 71.6% | 53.5% | 0.60 s | 0.15 (2) | - | fireworks 8%, fire 5%, explosion 2% |
| explosion | 1-of-1 | 18 | 50.0% | 61.1% | 16.7% | 1.58 s | 0.15 (2) | - | gunshot 11%, fire 11% |
| glass_break | 1-of-1 | 279 | 48.7% | 68.1% | 35.8% | 0.73 s | 0.07 (1) | - | gunshot 28%, fire 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 66.7% | 90.8% | 55.3% | 0.77 s | 0.00 (0) | - | siren 37%, baby_cry 30%, shout_yell 13% |
| alarm | 1-of-1 | 51 | 35.3% | 58.8% | 25.5% | 0.67 s | 0.07 (1) | Alarm | siren 25%, dog_bark 4%, scream 2% |
| baby_cry | 1-of-1 | 120 | 90.0% | 97.5% | 27.5% | 1.43 s | 0.07 (1) | - | scream 49%, dog_bark 14%, siren 8% |
| siren | 1-of-1 | 141 | 87.2% | 89.4% | 34.8% | 1.09 s | 0.15 (2) | - | alarm 9%, dog_bark 9%, scream 4% |
| shout_yell | 1-of-1 | 69 | 11.6% | 29.0% | 2.9% | 1.51 s | 0.15 (2) | - | baby_cry 13%, gunshot 7%, scream 6% |
| fire | 1-of-1 | 255 | 49.4% | 60.0% | 10.6% | 1.90 s | 0.22 (3) | - | gunshot 15%, explosion 6%, fireworks 4% |
| fireworks | 1-of-1 | 210 | 63.8% | 76.7% | 21.9% | 1.40 s | 0.15 (2) | - | gunshot 30%, fire 20%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 73.7% | 74.5% | 42.8% | 0.80 s | 0.00 (0) | - | scream 2%, siren 1%, fire 0% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 68.7% | 74.5% | 53.5% | 0.60 s | 0.15 (2) | - | fireworks 14%, fire 9%, glass_break 5% |
| explosion | 1-of-1 | 18 | 50.0% | 66.7% | 16.7% | 1.58 s | 0.15 (2) | - | fire 17%, gunshot 11%, glass_break 11% |
| glass_break | 2-of-3 | 279 | 65.6% | 77.8% | 29.0% | 1.03 s | 0.22 (3) | - | gunshot 28%, fire 4%, fireworks 1% |
| scream | 2-of-2 | 273 | 64.8% | 82.4% | 20.1% | 1.13 s | 0.37 (5) | - | siren 31%, baby_cry 13%, shout_yell 13% |
| alarm | 2-of-2 | 51 | 39.2% | 74.5% | 9.8% | 1.13 s | 1.03 (14) | Alarm | siren 45%, scream 6%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 90.8% | 99.2% | 0.0% | 2.31 s | 0.00 (0) | - | scream 56%, dog_bark 14%, siren 10% |
| siren | 4-of-6 | 141 | 98.6% | 98.6% | 0.0% | 2.29 s | 1.69 (23) | - | alarm 12%, fire 10%, dog_bark 9% |
| shout_yell | 1-of-1 | 69 | 11.6% | 30.4% | 2.9% | 1.51 s | 0.15 (2) | - | scream 14%, gunshot 7%, baby_cry 6% |
| fire | 3-of-4 | 255 | 67.1% | 74.1% | 0.0% | 1.97 s | 0.66 (9) | - | gunshot 15%, fireworks 8%, explosion 6% |
| fireworks | 2-of-2 | 210 | 72.4% | 82.9% | 21.9% | 1.41 s | 0.74 (10) | - | fire 32%, gunshot 30%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 73.7% | 75.3% | 42.8% | 0.80 s | 0.00 (0) | - | scream 3%, siren 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 48.6% | 57.6% | 24.3% | 1.01 s | 0.07 (1) | - | fireworks 14%, glass_break 6%, fire 5% |
| explosion | 2-of-2 | 18 | 50.0% | 66.7% | 5.6% | 1.78 s | 0.07 (1) | - | fire 17%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 65.9% | 70.3% | 30.8% | 1.03 s | 0.29 (4) | - | gunshot 10%, fire 1%, fireworks 1% |
| scream | 4-of-5 | 273 | 27.8% | 49.5% | 0.0% | 2.08 s | 0.07 (1) | - | siren 31%, baby_cry 13%, dog_bark 2% |
| alarm | 4-of-5 | 51 | 37.3% | 74.5% | 0.0% | 2.10 s | 0.81 (11) | Alarm | siren 41%, scream 10%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 90.8% | 95.0% | 0.0% | 2.31 s | 0.00 (0) | - | scream 37%, dog_bark 11%, siren 10% |
| siren | 4-of-5 | 141 | 97.9% | 97.9% | 0.0% | 2.29 s | 1.55 (21) | - | alarm 11%, fire 8%, dog_bark 5% |
| shout_yell | 4-of-5 | 69 | 4.3% | 13.0% | 0.0% | 3.16 s | 0.15 (2) | - | scream 7%, baby_cry 6%, gunshot 1% |
| fire | 4-of-5 | 255 | 60.8% | 67.5% | 0.0% | 2.42 s | 0.37 (5) | - | fireworks 8%, gunshot 7%, explosion 5% |
| fireworks | 2-of-2 | 210 | 72.4% | 78.6% | 21.9% | 1.41 s | 0.74 (10) | - | fire 26%, gunshot 20%, glass_break 1% |
| dog_bark | 4-of-5 | 243 | 74.9% | 74.9% | 0.0% | 2.15 s | 0.44 (6) | - | siren 1%, scream 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.8% | 37.4% | 20.6% | 0.64 s | 0.31 (1) | - | fireworks 14% |
| explosion | 1-of-1 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | fireworks 6% |
| glass_break | 1-of-1 | 279 | 15.8% | 19.4% | 11.8% | 0.79 s | 0.00 (0) | - | gunshot 4%, fireworks 1% |
| scream | 1-of-1 | 273 | 22.7% | 27.5% | 18.7% | 0.78 s | 0.00 (0) | Battle cry | shout_yell 8%, siren 2%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 0.0% | 5.9% | 0.0% | nan s | 0.00 (0) | - | siren 6% |
| baby_cry | 1-of-1 | 120 | 58.3% | 60.8% | 5.8% | 1.82 s | 0.00 (0) | - | scream 9%, shout_yell 2% |
| siren | 1-of-1 | 141 | 45.4% | 45.4% | 2.1% | 2.48 s | 0.00 (0) | - | scream 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 2.9% | 0.0% | 1.55 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 7.8% | 11.0% | 2.0% | 2.45 s | 0.62 (2) | - | gunshot 3%, alarm 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 41.9% | 44.8% | 23.3% | 0.81 s | 0.92 (3) | - | gunshot 6%, glass_break 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 1.6% | 2.1% | 0.8% | 1.11 s | 0.00 (0) | - | fireworks 0% |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.8% | 38.3% | 20.6% | 0.64 s | 0.31 (1) | - | fireworks 18%, explosion 0% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11% |
| glass_break | 1-of-1 | 279 | 15.8% | 19.4% | 11.8% | 0.79 s | 0.00 (0) | - | gunshot 4%, fireworks 1% |
| scream | 2-of-3 | 273 | 44.3% | 48.4% | 20.1% | 1.04 s | 0.00 (0) | Battle cry | shout_yell 8%, siren 5% |
| alarm | 8-of-10 | 51 | 27.5% | 27.5% | 0.0% | 4.81 s | 0.00 (0) | - | - |
| baby_cry | 4-of-5 | 120 | 45.0% | 59.2% | 0.0% | 2.94 s | 0.00 (0) | - | scream 36%, shout_yell 2%, dog_bark 1% |
| siren | 8-of-10 | 141 | 62.4% | 62.4% | 0.0% | 4.30 s | 0.00 (0) | - | dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 8.7% | 0.0% | 1.55 s | 0.00 (0) | - | scream 9%, baby_cry 1% |
| fire | 8-of-10 | 255 | 7.1% | 11.4% | 0.0% | 5.32 s | 0.31 (1) | - | gunshot 3%, siren 1%, fireworks 1% |
| fireworks | 2-of-2 | 210 | 40.0% | 42.4% | 17.1% | 1.41 s | 0.00 (0) | - | gunshot 6%, glass_break 0% |
| dog_bark | 4-of-6 | 243 | 60.1% | 60.1% | 0.0% | 2.25 s | 0.00 (0) | - | scream 0% |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.9% | 35.0% | 17.7% | 0.87 s | 0.00 (0) | - | fireworks 18%, explosion 0% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | fireworks 11%, gunshot 6% |
| glass_break | 2-of-2 | 279 | 5.7% | 7.5% | 1.4% | 1.13 s | 0.00 (0) | - | gunshot 1%, fireworks 1% |
| scream | 4-of-5 | 273 | 21.6% | 28.2% | 0.0% | 2.11 s | 0.00 (0) | Battle cry | siren 7%, dog_bark 1% |
| alarm | 4-of-5 | 51 | 15.7% | 31.4% | 0.0% | 3.95 s | 0.00 (0) | - | siren 16%, scream 2% |
| baby_cry | 4-of-5 | 120 | 45.0% | 56.7% | 0.0% | 2.94 s | 0.00 (0) | - | scream 35%, dog_bark 2% |
| siren | 4-of-5 | 141 | 75.9% | 75.9% | 0.0% | 2.53 s | 0.00 (0) | - | dog_bark 2% |
| shout_yell | 4-of-5 | 69 | 0.0% | 7.2% | 0.0% | nan s | 0.00 (0) | - | scream 6%, baby_cry 1% |
| fire | 4-of-5 | 255 | 7.5% | 9.4% | 0.0% | 3.68 s | 0.62 (2) | - | fireworks 1%, gunshot 0%, explosion 0% |
| fireworks | 2-of-2 | 210 | 40.0% | 41.0% | 17.1% | 1.41 s | 0.00 (0) | - | gunshot 3%, scream 0% |
| dog_bark | 4-of-5 | 243 | 59.3% | 59.7% | 0.0% | 2.13 s | 0.00 (0) | - | scream 0% |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 16.5% | 44.9% | 8.2% | 1.01 s | 0.00 (0) | - | fireworks 25%, glass_break 10%, explosion 3% |
| explosion | 1-of-1 | 18 | 77.8% | 77.8% | 44.4% | 0.98 s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 60.2% | 61.6% | 48.0% | 0.75 s | 0.07 (1) | - | fireworks 2%, gunshot 1%, alarm 1% |
| scream | 1-of-1 | 273 | 46.5% | 66.7% | 35.2% | 0.78 s | 0.00 (0) | - | alarm 19%, shout_yell 17%, siren 13% |
| alarm | 1-of-1 | 51 | 84.3% | 90.2% | 45.1% | 0.89 s | 0.22 (3) | Alarm | siren 24% |
| baby_cry | 1-of-1 | 120 | 87.5% | 89.2% | 15.0% | 1.68 s | 0.00 (0) | - | scream 9%, alarm 8%, siren 1% |
| siren | 1-of-1 | 141 | 95.0% | 95.7% | 14.9% | 1.37 s | 0.15 (2) | - | alarm 44%, shout_yell 3%, scream 1% |
| shout_yell | 1-of-1 | 69 | 5.8% | 11.6% | 2.9% | 1.21 s | 0.07 (1) | - | alarm 3%, baby_cry 3% |
| fire | 1-of-1 | 255 | 3.9% | 15.7% | 0.4% | 2.59 s | 0.00 (0) | - | fireworks 5%, explosion 5%, alarm 2% |
| fireworks | 1-of-1 | 210 | 87.1% | 87.1% | 42.4% | 1.01 s | 0.00 (0) | - | explosion 4%, gunshot 2%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 70.4% | 71.2% | 34.2% | 1.14 s | 0.00 (0) | Dog | alarm 0%, shout_yell 0% |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 28.0% | 81.5% | 8.6% | 1.16 s | 0.00 (0) | - | fireworks 63%, explosion 41%, glass_break 23% |
| explosion | 2-of-3 | 18 | 100.0% | 100.0% | 61.1% | 0.92 s | 0.66 (9) | - | fireworks 67%, glass_break 39%, gunshot 11% |
| glass_break | 2-of-3 | 279 | 67.4% | 68.8% | 23.7% | 1.08 s | 0.22 (3) | - | fireworks 8%, explosion 5%, gunshot 1% |
| scream | 3-of-4 | 273 | 60.1% | 70.3% | 0.0% | 1.47 s | 0.07 (1) | - | alarm 19%, baby_cry 18%, shout_yell 17% |
| alarm | 1-of-1 | 51 | 84.3% | 94.1% | 45.1% | 0.89 s | 0.22 (3) | Alarm | siren 35% |
| baby_cry | 4-of-5 | 120 | 93.3% | 95.8% | 0.0% | 2.23 s | 0.00 (0) | - | scream 30%, alarm 8%, siren 4% |
| siren | 4-of-6 | 141 | 97.9% | 97.9% | 0.0% | 2.29 s | 0.29 (4) | - | alarm 44%, scream 5%, shout_yell 3% |
| shout_yell | 1-of-1 | 69 | 5.8% | 10.1% | 2.9% | 1.21 s | 0.07 (1) | - | alarm 3%, siren 3%, baby_cry 1% |
| fire | 3-of-4 | 255 | 35.3% | 81.2% | 0.0% | 2.55 s | 0.29 (4) | - | explosion 54%, fireworks 37%, glass_break 5% |
| fireworks | 2-of-3 | 210 | 91.9% | 93.8% | 46.7% | 0.99 s | 0.52 (7) | - | explosion 62%, glass_break 7%, gunshot 6% |
| dog_bark | 2-of-2 | 243 | 86.0% | 86.4% | 33.7% | 1.08 s | 0.07 (1) | Dog | explosion 2%, siren 1%, scream 0% |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.9% | 79.8% | 8.6% | 1.14 s | 0.00 (0) | - | fireworks 60%, explosion 38%, glass_break 21% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 61.1% | 0.92 s | 0.52 (7) | - | fireworks 61%, glass_break 39%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 67.0% | 69.2% | 23.7% | 1.07 s | 0.22 (3) | - | fireworks 7%, explosion 4%, shout_yell 3% |
| scream | 4-of-5 | 273 | 43.6% | 48.0% | 0.0% | 1.97 s | 0.00 (0) | - | baby_cry 18%, siren 12%, shout_yell 10% |
| alarm | 4-of-5 | 51 | 86.3% | 94.1% | 0.0% | 2.24 s | 0.15 (2) | Alarm | siren 35% |
| baby_cry | 4-of-5 | 120 | 93.3% | 95.8% | 0.0% | 2.23 s | 0.00 (0) | - | scream 36%, dog_bark 5%, siren 4% |
| siren | 4-of-5 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.22 (3) | - | alarm 40%, scream 5%, baby_cry 1% |
| shout_yell | 4-of-5 | 69 | 7.2% | 13.0% | 0.0% | 2.67 s | 0.00 (0) | - | scream 4%, baby_cry 1% |
| fire | 4-of-5 | 255 | 35.3% | 78.4% | 0.0% | 2.81 s | 0.22 (3) | - | explosion 47%, fireworks 29%, glass_break 5% |
| fireworks | 2-of-2 | 210 | 91.4% | 94.8% | 46.7% | 0.98 s | 0.29 (4) | - | explosion 58%, shout_yell 9%, glass_break 7% |
| dog_bark | 4-of-5 | 243 | 87.2% | 87.7% | 0.0% | 2.01 s | 1.10 (15) | Dog | explosion 2%, scream 1%, siren 1% |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 3.6% | 3.6% | 1.1% | 1.10 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 11.0% | 17.6% | 7.7% | 0.85 s | 0.00 (0) | - | baby_cry 5%, shout_yell 3%, siren 1% |
| alarm | 1-of-1 | 51 | 11.8% | 11.8% | 5.9% | 1.13 s | 0.00 (0) | - | - |
| baby_cry | 1-of-1 | 120 | 43.3% | 43.3% | 3.3% | 2.85 s | 0.31 (1) | - | scream 11% |
| siren | 1-of-1 | 141 | 7.8% | 11.3% | 1.4% | 1.70 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 3%, gunshot 1%, baby_cry 1% |
| fire | 1-of-1 | 255 | 3.9% | 3.9% | 0.4% | 3.12 s | 0.00 (0) | - | - |
| fireworks | 1-of-1 | 210 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| dog_bark | 1-of-1 | 243 | 13.6% | 13.6% | 4.1% | 1.77 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 3.6% | 3.6% | 1.1% | 1.10 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 11.0% | 17.9% | 7.7% | 0.85 s | 0.00 (0) | - | siren 5%, baby_cry 2%, alarm 1% |
| alarm | 8-of-10 | 51 | 29.4% | 29.4% | 0.0% | 4.55 s | 0.00 (0) | - | - |
| baby_cry | 4-of-5 | 120 | 47.5% | 47.5% | 0.0% | 2.57 s | 0.00 (0) | - | scream 11%, shout_yell 1% |
| siren | 6-of-8 | 141 | 36.2% | 36.9% | 0.0% | 3.38 s | 0.00 (0) | - | alarm 15%, baby_cry 1% |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 3.9% | 4.3% | 0.4% | 3.12 s | 0.00 (0) | - | siren 0% |
| fireworks | 2-of-2 | 210 | 3.3% | 3.3% | 0.5% | 3.12 s | 0.00 (0) | - | - |
| dog_bark | 3-of-4 | 243 | 43.6% | 43.6% | 0.0% | 2.05 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 2-of-2 | 279 | 2.2% | 2.2% | 0.0% | 1.42 s | 0.00 (0) | Glass | - |
| scream | 4-of-5 | 273 | 6.6% | 13.2% | 0.0% | 2.38 s | 0.00 (0) | - | siren 5%, baby_cry 2%, alarm 0% |
| alarm | 4-of-5 | 51 | 17.6% | 25.5% | 0.0% | 2.05 s | 0.00 (0) | - | siren 8% |
| baby_cry | 4-of-5 | 120 | 47.5% | 50.0% | 0.0% | 2.57 s | 0.00 (0) | - | scream 12% |
| siren | 4-of-5 | 141 | 38.3% | 39.0% | 0.0% | 2.60 s | 0.00 (0) | - | alarm 8%, baby_cry 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 4-of-5 | 255 | 1.2% | 1.2% | 0.0% | 3.52 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 3.3% | 3.3% | 0.5% | 3.12 s | 0.00 (0) | - | - |
| dog_bark | 4-of-5 | 243 | 34.2% | 34.2% | 0.0% | 2.44 s | 0.00 (0) | Dog | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 60.1% | 60.9% | 44.0% | 0.60 s | 0.07 (1) | - | fireworks 4%, fire 2%, explosion 1% |
| explosion | 1-of-1 | 18 | 27.8% | 38.9% | 11.1% | 1.08 s | 0.07 (1) | - | gunshot 17% |
| glass_break | 1-of-1 | 279 | 40.9% | 58.8% | 29.4% | 0.73 s | 0.00 (0) | - | gunshot 25%, fire 2%, fireworks 1% |
| scream | 1-of-1 | 273 | 48.7% | 87.9% | 39.2% | 0.77 s | 0.00 (0) | - | siren 37%, baby_cry 36%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 47.1% | 70.6% | 35.3% | 0.67 s | 0.59 (8) | Alarm | siren 24%, dog_bark 4% |
| baby_cry | 1-of-1 | 120 | 91.7% | 98.3% | 30.8% | 1.37 s | 0.07 (1) | - | scream 28%, dog_bark 22%, siren 7% |
| siren | 1-of-1 | 141 | 82.3% | 85.1% | 33.3% | 1.10 s | 0.07 (1) | - | alarm 15%, dog_bark 11%, scream 3% |
| shout_yell | 1-of-1 | 69 | 4.3% | 29.0% | 1.4% | 1.79 s | 0.00 (0) | - | baby_cry 19%, gunshot 7%, dog_bark 6% |
| fire | 1-of-1 | 255 | 23.9% | 37.6% | 2.4% | 2.20 s | 0.15 (2) | - | gunshot 13%, explosion 2%, fireworks 2% |
| fireworks | 1-of-1 | 210 | 43.8% | 64.3% | 6.2% | 2.24 s | 0.15 (2) | - | gunshot 28%, fire 10%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 86.0% | 86.4% | 60.1% | 0.74 s | 0.00 (0) | Dog | scream 1%, siren 1%, baby_cry 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 60.1% | 65.0% | 44.0% | 0.60 s | 0.07 (1) | - | fireworks 8%, glass_break 6%, fire 5% |
| explosion | 1-of-1 | 18 | 27.8% | 44.4% | 11.1% | 1.08 s | 0.07 (1) | - | gunshot 17%, glass_break 11% |
| glass_break | 2-of-3 | 279 | 64.9% | 73.1% | 29.7% | 1.03 s | 0.15 (2) | - | gunshot 25%, fire 1%, alarm 0% |
| scream | 2-of-3 | 273 | 64.8% | 83.2% | 19.8% | 1.14 s | 0.37 (5) | - | siren 28%, baby_cry 16%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 47.1% | 76.5% | 35.3% | 0.67 s | 0.59 (8) | Alarm | siren 41%, scream 6%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 93.3% | 99.2% | 0.0% | 2.28 s | 0.00 (0) | - | scream 52%, dog_bark 22%, siren 7% |
| siren | 4-of-6 | 141 | 98.6% | 98.6% | 0.0% | 2.35 s | 0.59 (8) | - | alarm 15%, dog_bark 11%, fire 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 33.3% | 1.4% | 1.79 s | 0.00 (0) | - | scream 19%, gunshot 7%, baby_cry 7% |
| fire | 3-of-4 | 255 | 43.9% | 54.5% | 0.0% | 2.19 s | 0.37 (5) | - | gunshot 13%, fireworks 5%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 63.3% | 77.1% | 15.7% | 1.83 s | 0.96 (13) | - | gunshot 28%, fire 24%, glass_break 6% |
| dog_bark | 1-of-1 | 243 | 86.0% | 86.8% | 60.1% | 0.74 s | 0.00 (0) | Dog | scream 2%, siren 1% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 33.7% | 41.6% | 16.0% | 1.02 s | 0.00 (0) | - | fireworks 8%, glass_break 5%, fire 5% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 0.0% | 2.74 s | 0.00 (0) | - | glass_break 11% |
| glass_break | 2-of-2 | 279 | 64.2% | 66.7% | 29.7% | 1.03 s | 0.15 (2) | - | gunshot 6%, fire 1%, fireworks 0% |
| scream | 4-of-5 | 273 | 26.4% | 46.5% | 0.0% | 2.09 s | 0.00 (0) | - | siren 28%, baby_cry 16%, shout_yell 5% |
| alarm | 4-of-5 | 51 | 37.3% | 74.5% | 0.0% | 2.13 s | 0.44 (6) | Alarm | siren 41%, scream 12%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 93.3% | 97.5% | 0.0% | 2.28 s | 0.00 (0) | - | scream 38%, dog_bark 13%, siren 7% |
| siren | 4-of-5 | 141 | 96.5% | 97.9% | 0.0% | 2.34 s | 0.59 (8) | - | alarm 11%, dog_bark 11%, fire 7% |
| shout_yell | 4-of-5 | 69 | 4.3% | 17.4% | 0.0% | 3.16 s | 0.22 (3) | - | scream 10%, baby_cry 7%, gunshot 1% |
| fire | 4-of-5 | 255 | 47.1% | 54.5% | 0.0% | 2.58 s | 0.74 (10) | - | gunshot 5%, fireworks 5%, glass_break 3% |
| fireworks | 2-of-2 | 210 | 63.3% | 71.9% | 15.7% | 1.83 s | 0.96 (13) | - | fire 24%, gunshot 9%, glass_break 4% |
| dog_bark | 4-of-5 | 243 | 77.8% | 77.8% | 0.0% | 2.12 s | 0.00 (0) | Dog | scream 1%, siren 0% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 29.2% | 34.2% | 22.2% | 0.58 s | 0.31 (1) | - | fireworks 7% |
| explosion | 1-of-1 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 1-of-1 | 279 | 17.2% | 19.7% | 10.8% | 0.89 s | 0.00 (0) | - | gunshot 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 27.1% | 28.9% | 20.1% | 0.82 s | 0.00 (0) | - | baby_cry 1%, siren 1%, dog_bark 0% |
| alarm | 1-of-1 | 51 | 2.0% | 9.8% | 0.0% | 4.79 s | 0.00 (0) | - | siren 8% |
| baby_cry | 1-of-1 | 120 | 55.0% | 60.8% | 5.0% | 2.10 s | 0.00 (0) | - | scream 15%, shout_yell 1% |
| siren | 1-of-1 | 141 | 40.4% | 40.4% | 1.4% | 2.38 s | 0.00 (0) | - | scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.92 (3) | - | scream 1% |
| fire | 1-of-1 | 255 | 3.1% | 5.1% | 0.0% | 3.63 s | 0.31 (1) | - | gunshot 2%, glass_break 0%, alarm 0% |
| fireworks | 1-of-1 | 210 | 26.7% | 28.6% | 11.4% | 1.81 s | 0.00 (0) | - | gunshot 4%, alarm 0% |
| dog_bark | 1-of-1 | 243 | 1.6% | 2.5% | 0.8% | 1.11 s | 0.00 (0) | - | scream 0%, fireworks 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 29.2% | 37.4% | 22.2% | 0.58 s | 0.31 (1) | - | fireworks 16% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 17.2% | 19.7% | 10.8% | 0.89 s | 0.00 (0) | - | gunshot 3% |
| scream | 2-of-3 | 273 | 27.8% | 35.2% | 12.8% | 1.04 s | 0.00 (0) | - | siren 7%, dog_bark 1%, baby_cry 1% |
| alarm | 3-of-4 | 51 | 15.7% | 35.3% | 0.0% | 2.44 s | 0.00 (0) | - | siren 16%, scream 2%, dog_bark 2% |
| baby_cry | 4-of-5 | 120 | 50.0% | 55.8% | 0.0% | 3.15 s | 0.00 (0) | - | scream 22%, dog_bark 2%, shout_yell 1% |
| siren | 3-of-4 | 141 | 78.0% | 78.0% | 0.0% | 2.21 s | 0.00 (0) | - | dog_bark 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.92 (3) | - | scream 4%, baby_cry 1% |
| fire | 6-of-8 | 255 | 1.6% | 3.5% | 0.0% | 5.35 s | 0.00 (0) | - | gunshot 2%, glass_break 0% |
| fireworks | 2-of-3 | 210 | 33.8% | 34.3% | 13.3% | 1.36 s | 0.00 (0) | - | gunshot 4% |
| dog_bark | 4-of-6 | 243 | 55.6% | 55.6% | 0.0% | 2.33 s | 0.00 (0) | - | - |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 13.6% | 25.5% | 9.9% | 0.83 s | 0.00 (0) | - | fireworks 15%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11% |
| glass_break | 2-of-2 | 279 | 16.1% | 16.1% | 3.2% | 1.20 s | 0.00 (0) | - | - |
| scream | 4-of-5 | 273 | 8.8% | 16.1% | 0.0% | 2.32 s | 0.00 (0) | - | siren 6%, baby_cry 1%, dog_bark 1% |
| alarm | 4-of-5 | 51 | 13.7% | 29.4% | 0.0% | 3.81 s | 0.00 (0) | - | siren 14%, dog_bark 2% |
| baby_cry | 4-of-5 | 120 | 50.0% | 51.7% | 0.0% | 3.15 s | 0.00 (0) | - | scream 9%, dog_bark 2% |
| siren | 4-of-5 | 141 | 76.6% | 77.3% | 0.0% | 2.60 s | 0.00 (0) | - | dog_bark 4% |
| shout_yell | 4-of-5 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.62 (2) | - | baby_cry 1% |
| fire | 4-of-5 | 255 | 2.0% | 2.0% | 0.0% | 5.49 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 31.4% | 32.4% | 13.3% | 1.50 s | 0.00 (0) | - | gunshot 2% |
| dog_bark | 4-of-5 | 243 | 48.1% | 48.1% | 0.0% | 2.17 s | 0.00 (0) | - | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 32.9% | 58.4% | 19.3% | 0.93 s | 0.15 (2) | - | fireworks 26%, glass_break 16%, explosion 4% |
| explosion | 1-of-1 | 18 | 83.3% | 83.3% | 16.7% | 1.23 s | 0.00 (0) | - | glass_break 22%, gunshot 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 60.2% | 63.1% | 43.7% | 0.81 s | 0.15 (2) | - | fireworks 3%, gunshot 2%, fire 1% |
| scream | 1-of-1 | 273 | 66.3% | 73.3% | 54.9% | 0.68 s | 0.00 (0) | - | shout_yell 17%, alarm 6%, siren 4% |
| alarm | 1-of-1 | 51 | 54.9% | 72.5% | 27.5% | 0.99 s | 0.00 (0) | - | siren 24% |
| baby_cry | 1-of-1 | 120 | 73.3% | 78.3% | 5.0% | 2.31 s | 0.00 (0) | - | scream 29%, alarm 3%, siren 1% |
| siren | 1-of-1 | 141 | 92.2% | 92.2% | 10.6% | 1.49 s | 0.07 (1) | - | alarm 13%, scream 5%, shout_yell 3% |
| shout_yell | 1-of-1 | 69 | 7.2% | 8.7% | 2.9% | 1.53 s | 0.00 (0) | - | scream 1%, alarm 1% |
| fire | 1-of-1 | 255 | 24.7% | 42.4% | 7.5% | 2.19 s | 0.00 (0) | - | alarm 8%, explosion 6%, fireworks 5% |
| fireworks | 1-of-1 | 210 | 77.6% | 78.1% | 37.6% | 1.02 s | 0.00 (0) | - | gunshot 7%, explosion 5%, glass_break 2% |
| dog_bark | 1-of-1 | 243 | 72.4% | 72.4% | 35.0% | 1.11 s | 0.07 (1) | Dog | scream 2%, shout_yell 1%, alarm 0% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 32.9% | 81.5% | 19.3% | 0.93 s | 0.15 (2) | - | fireworks 59%, explosion 41%, glass_break 16% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 44.4% | 1.03 s | 0.22 (3) | - | fireworks 50%, glass_break 22%, gunshot 11% |
| glass_break | 1-of-1 | 279 | 60.2% | 68.5% | 43.7% | 0.81 s | 0.15 (2) | - | shout_yell 9%, explosion 6%, fireworks 6% |
| scream | 2-of-3 | 273 | 73.3% | 77.7% | 39.6% | 0.97 s | 0.00 (0) | - | shout_yell 29%, baby_cry 13%, siren 10% |
| alarm | 2-of-3 | 51 | 60.8% | 76.5% | 23.5% | 1.25 s | 0.07 (1) | - | siren 27% |
| baby_cry | 4-of-5 | 120 | 92.5% | 94.2% | 0.0% | 2.41 s | 0.00 (0) | - | scream 33%, alarm 4%, explosion 2% |
| siren | 4-of-6 | 141 | 95.0% | 95.0% | 0.0% | 2.43 s | 0.00 (0) | - | alarm 25%, shout_yell 4%, scream 3% |
| shout_yell | 2-of-3 | 69 | 20.3% | 23.2% | 0.0% | 1.73 s | 0.22 (3) | - | scream 6%, explosion 1%, alarm 1% |
| fire | 3-of-4 | 255 | 58.4% | 83.1% | 0.0% | 2.13 s | 0.29 (4) | - | explosion 36%, fireworks 19%, shout_yell 18% |
| fireworks | 2-of-2 | 210 | 90.0% | 95.2% | 45.2% | 1.00 s | 0.22 (3) | - | explosion 41%, shout_yell 23%, fire 12% |
| dog_bark | 2-of-2 | 243 | 86.4% | 86.8% | 34.2% | 1.07 s | 0.07 (1) | Dog | shout_yell 3%, explosion 2%, scream 1% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.1% | 79.8% | 8.6% | 1.16 s | 0.00 (0) | - | fireworks 59%, explosion 41%, glass_break 14% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 44.4% | 1.03 s | 0.22 (3) | - | fireworks 50%, glass_break 39%, gunshot 6% |
| glass_break | 2-of-2 | 279 | 48.0% | 58.4% | 12.9% | 1.14 s | 0.00 (0) | - | shout_yell 11%, explosion 6%, fireworks 6% |
| scream | 4-of-5 | 273 | 46.2% | 47.3% | 0.0% | 1.94 s | 0.00 (0) | - | shout_yell 19%, baby_cry 13%, siren 8% |
| alarm | 4-of-5 | 51 | 60.8% | 78.4% | 0.0% | 1.99 s | 0.00 (0) | - | siren 27% |
| baby_cry | 4-of-5 | 120 | 92.5% | 95.0% | 0.0% | 2.41 s | 0.00 (0) | - | scream 37%, dog_bark 4%, shout_yell 3% |
| siren | 4-of-5 | 141 | 95.0% | 95.0% | 0.0% | 2.43 s | 0.00 (0) | - | alarm 18%, scream 4%, explosion 1% |
| shout_yell | 4-of-5 | 69 | 10.1% | 15.9% | 0.0% | 2.48 s | 0.00 (0) | - | scream 4%, explosion 1%, baby_cry 1% |
| fire | 4-of-5 | 255 | 47.1% | 76.9% | 0.0% | 2.63 s | 0.00 (0) | - | explosion 36%, fireworks 19%, shout_yell 12% |
| fireworks | 2-of-2 | 210 | 90.0% | 95.2% | 45.2% | 1.00 s | 0.22 (3) | - | explosion 41%, shout_yell 21%, fire 8% |
| dog_bark | 4-of-5 | 243 | 86.8% | 86.8% | 0.0% | 2.01 s | 0.22 (3) | Dog | shout_yell 3%, explosion 2%, scream 1% |

`,M=`# Branch A: labelled hazards from the AudioSet head (no context) — 2 s window

Protocol (same alert logic as the TUT Rare anomaly benchmark and \`context.alerts\`):
  * one detector per enabled hazard; score of a window = max sigmoid over the hazard's AudioSet classes
  * consecutive windows above a detector's threshold form one alert episode; the system alarm is the union
  * thresholds: per hazard, the lowest threshold whose episodes on the TUNE background streams stay within
    \`budget / n_hazards\` per hour (system budgets 3 / 6 / 12 per hour); fixed on test
  * optional classes (\`Hazard.audioset_optional\`) are added greedily when they raise the TUNE recall of
    that hazard at its budget; never chosen on test
  * an event is detected when an episode of the hazard's own detector STARTS in a window overlapping it
    (\`recall\`); \`recall_any\` accepts any detector; delay = end of that window - event onset
  * false alarms per hour on the TEST background streams (whole ASC clips / SINS minutes), overall and per
    scene, with episode counts and a Poisson 95 % upper bound (few hours per scene)
  * decision rules ("shots"): one-shot = a window above threshold alerts; N-shots k-of-n = at least k of the
    last n windows (of the same stream) are above threshold. Impulsive hazards may use one-shot or 2-of-2 (the
    two overlapping windows that contain a short event); continuous hazards choose among RULES["continuous"].
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept
    ("n-shots"), or a fixed rule per kind is used without tuning ("fixed", see fixed_rule).
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 0.5/h | 24.3% | 27.2% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.2% | 100.0% | 0.392 |
| mn02 | asc_full | one-shot | 1/h | 24.3% | 27.2% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.2% | 100.0% | 0.392 |
| mn02 | asc_full | one-shot | 3/h | 35.6% | 39.3% | 2.2 (7) | home 9.2 (29.1) | 67.7% | 99.1% | 0.524 |
| mn02 | asc_full | one-shot | 6/h | 43.5% | 49.9% | 5.2 (17) | home 18.5 (42.2) | 71.2% | 97.6% | 0.602 |
| mn02 | asc_full | one-shot | 12/h | 49.8% | 57.3% | 9.5 (31) | home 36.9 (66.6) | 74.0% | 96.5% | 0.657 |
| mn02 | asc_full | n-shots | 0.5/h | 28.7% | 32.7% | 2.5 (8) | home 9.2 (29.1) | 64.1% | 98.6% | 0.445 |
| mn02 | asc_full | n-shots | 1/h | 28.7% | 32.7% | 2.5 (8) | home 9.2 (29.1) | 64.1% | 98.6% | 0.445 |
| mn02 | asc_full | n-shots | 3/h | 41.1% | 46.7% | 4.9 (16) | home 18.5 (42.2) | 70.1% | 97.8% | 0.579 |
| mn02 | asc_full | n-shots | 6/h | 47.8% | 54.3% | 8.0 (26) | home 32.3 (60.7) | 73.2% | 97.0% | 0.641 |
| mn02 | asc_full | n-shots | 12/h | 50.5% | 57.4% | 11.4 (37) | city_center 41.5 (72.5) | 74.2% | 96.0% | 0.662 |
| mn02 | asc_full | fixed | 0.5/h | 23.6% | 27.2% | 1.8 (6) | home 13.8 (35.8) | 61.6% | 98.7% | 0.380 |
| mn02 | asc_full | fixed | 1/h | 23.6% | 27.2% | 1.8 (6) | home 13.8 (35.8) | 61.6% | 98.7% | 0.380 |
| mn02 | asc_full | fixed | 3/h | 40.4% | 45.3% | 4.0 (13) | home 18.5 (42.2) | 69.8% | 97.8% | 0.572 |
| mn02 | asc_full | fixed | 6/h | 46.6% | 52.8% | 6.8 (22) | home 23.1 (48.5) | 72.7% | 97.3% | 0.630 |
| mn02 | asc_full | fixed | 12/h | 50.2% | 57.5% | 11.4 (37) | city_center 41.5 (72.5) | 74.1% | 96.0% | 0.659 |
| mn02 | sins_8k | one-shot | 0.5/h | 76.7% | 87.9% | 0.8 (11) | home 0.8 (1.3) | 88.3% | 99.9% | 0.868 |
| mn02 | sins_8k | one-shot | 1/h | 79.0% | 88.7% | 1.3 (17) | home 1.3 (1.9) | 89.5% | 99.9% | 0.882 |
| mn02 | sins_8k | one-shot | 3/h | 83.9% | 92.6% | 2.7 (37) | home 2.7 (3.6) | 91.8% | 99.7% | 0.911 |
| mn02 | sins_8k | one-shot | 6/h | 87.1% | 94.0% | 6.0 (82) | home 6.0 (7.3) | 93.2% | 99.2% | 0.927 |
| mn02 | sins_8k | one-shot | 12/h | 90.3% | 95.9% | 10.8 (146) | home 10.8 (12.3) | 94.2% | 98.1% | 0.940 |
| mn02 | sins_8k | n-shots | 0.5/h | 81.9% | 90.0% | 1.6 (22) | home 1.6 (2.3) | 90.9% | 99.8% | 0.899 |
| mn02 | sins_8k | n-shots | 1/h | 82.9% | 91.0% | 2.4 (32) | home 2.4 (3.2) | 91.4% | 99.8% | 0.905 |
| mn02 | sins_8k | n-shots | 3/h | 84.9% | 92.9% | 3.4 (46) | home 3.4 (4.3) | 92.3% | 99.6% | 0.917 |
| mn02 | sins_8k | n-shots | 6/h | 87.4% | 94.1% | 7.7 (104) | home 7.7 (9.0) | 93.2% | 98.8% | 0.928 |
| mn02 | sins_8k | n-shots | 12/h | 91.0% | 96.3% | 10.5 (142) | home 10.5 (12.0) | 94.3% | 97.5% | 0.941 |
| mn02 | sins_8k | fixed | 0.5/h | 74.8% | 85.1% | 0.7 (10) | home 0.7 (1.2) | 87.4% | 100.0% | 0.856 |
| mn02 | sins_8k | fixed | 1/h | 81.6% | 89.1% | 1.8 (25) | home 1.8 (2.6) | 90.7% | 99.8% | 0.898 |
| mn02 | sins_8k | fixed | 3/h | 84.6% | 91.9% | 3.3 (45) | home 3.3 (4.2) | 92.1% | 99.6% | 0.915 |
| mn02 | sins_8k | fixed | 6/h | 86.7% | 93.3% | 5.7 (77) | home 5.7 (6.9) | 92.9% | 99.0% | 0.925 |
| mn02 | sins_8k | fixed | 12/h | 89.7% | 95.1% | 10.8 (147) | home 10.8 (12.4) | 93.8% | 97.8% | 0.936 |
| mn04 | asc_full | one-shot | 0.5/h | 28.1% | 32.1% | 0.3 (1) | home 4.6 (21.9) | 63.9% | 99.1% | 0.438 |
| mn04 | asc_full | one-shot | 1/h | 28.1% | 32.1% | 0.3 (1) | home 4.6 (21.9) | 63.9% | 99.1% | 0.438 |
| mn04 | asc_full | one-shot | 3/h | 40.0% | 44.7% | 2.5 (8) | home 13.8 (35.8) | 69.7% | 98.8% | 0.569 |
| mn04 | asc_full | one-shot | 6/h | 51.3% | 56.4% | 4.9 (16) | bus 13.8 (35.8) | 75.2% | 98.5% | 0.674 |
| mn04 | asc_full | one-shot | 12/h | 56.7% | 62.5% | 10.5 (34) | city_center 32.3 (60.7) | 77.5% | 97.1% | 0.716 |
| mn04 | asc_full | n-shots | 0.5/h | 36.0% | 40.2% | 0.6 (2) | city_center 4.6 (21.9) | 67.9% | 99.3% | 0.529 |
| mn04 | asc_full | n-shots | 1/h | 36.0% | 40.2% | 0.6 (2) | city_center 4.6 (21.9) | 67.9% | 99.3% | 0.529 |
| mn04 | asc_full | n-shots | 3/h | 46.8% | 50.9% | 3.7 (12) | home 13.8 (35.8) | 73.2% | 99.1% | 0.636 |
| mn04 | asc_full | n-shots | 6/h | 52.3% | 57.2% | 4.6 (15) | bus 13.8 (35.8) | 75.7% | 98.5% | 0.683 |
| mn04 | asc_full | n-shots | 12/h | 56.3% | 61.9% | 8.9 (29) | city_center 36.9 (66.6) | 77.4% | 97.5% | 0.714 |
| mn04 | asc_full | fixed | 0.5/h | 24.0% | 27.9% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.0% | 100.0% | 0.387 |
| mn04 | asc_full | fixed | 1/h | 24.0% | 27.9% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.0% | 100.0% | 0.387 |
| mn04 | asc_full | fixed | 3/h | 43.2% | 46.7% | 1.8 (6) | cafe/restaurant 9.2 (29.1) | 71.6% | 99.9% | 0.603 |
| mn04 | asc_full | fixed | 6/h | 48.2% | 52.7% | 4.3 (14) | bus 13.8 (35.8) | 74.0% | 99.6% | 0.649 |
| mn04 | asc_full | fixed | 12/h | 53.6% | 58.7% | 5.5 (18) | bus 23.1 (48.5) | 76.4% | 98.4% | 0.694 |
| mn04 | sins_8k | one-shot | 0.5/h | 57.7% | 70.3% | 1.0 (13) | home 1.0 (1.5) | 78.8% | 99.7% | 0.731 |
| mn04 | sins_8k | one-shot | 1/h | 60.0% | 71.9% | 1.8 (25) | home 1.8 (2.6) | 79.9% | 99.7% | 0.749 |
| mn04 | sins_8k | one-shot | 3/h | 69.7% | 82.8% | 1.5 (20) | home 1.5 (2.1) | 84.8% | 99.8% | 0.820 |
| mn04 | sins_8k | one-shot | 6/h | 78.7% | 89.1% | 3.6 (49) | home 3.6 (4.6) | 88.9% | 98.7% | 0.876 |
| mn04 | sins_8k | one-shot | 12/h | 83.1% | 92.4% | 9.2 (125) | home 9.2 (10.7) | 90.5% | 97.7% | 0.898 |
| mn04 | sins_8k | n-shots | 0.5/h | 59.5% | 72.7% | 1.0 (14) | home 1.0 (1.6) | 79.6% | 99.6% | 0.745 |
| mn04 | sins_8k | n-shots | 1/h | 68.8% | 77.8% | 2.0 (27) | home 2.0 (2.7) | 84.3% | 99.6% | 0.814 |
| mn04 | sins_8k | n-shots | 3/h | 76.3% | 85.9% | 2.5 (34) | home 2.5 (3.3) | 87.9% | 99.2% | 0.863 |
| mn04 | sins_8k | n-shots | 6/h | 81.1% | 89.8% | 4.4 (60) | home 4.4 (5.5) | 90.1% | 98.8% | 0.891 |
| mn04 | sins_8k | n-shots | 12/h | 85.2% | 92.4% | 7.7 (105) | home 7.7 (9.1) | 91.8% | 98.2% | 0.912 |
| mn04 | sins_8k | fixed | 0.5/h | 48.9% | 62.1% | 0.3 (4) | home 0.3 (0.7) | 74.5% | 100.0% | 0.657 |
| mn04 | sins_8k | fixed | 1/h | 66.6% | 76.9% | 1.4 (19) | home 1.4 (2.1) | 83.3% | 99.8% | 0.799 |
| mn04 | sins_8k | fixed | 3/h | 75.3% | 85.2% | 2.7 (36) | home 2.7 (3.5) | 87.4% | 99.2% | 0.857 |
| mn04 | sins_8k | fixed | 6/h | 80.4% | 89.0% | 4.5 (61) | home 4.5 (5.6) | 89.7% | 98.8% | 0.887 |
| mn04 | sins_8k | fixed | 12/h | 83.3% | 91.3% | 8.2 (111) | home 8.2 (9.6) | 90.7% | 97.7% | 0.899 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 19.8% | 22.2% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.9% | 99.5% | 0.331 |
| mn02-int8 | asc_full | one-shot | 1/h | 19.8% | 22.2% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.9% | 99.5% | 0.331 |
| mn02-int8 | asc_full | one-shot | 3/h | 36.4% | 41.3% | 1.8 (6) | home 9.2 (29.1) | 68.0% | 99.1% | 0.532 |
| mn02-int8 | asc_full | one-shot | 6/h | 44.8% | 50.3% | 4.0 (13) | metro_station 13.8 (35.8) | 72.0% | 98.2% | 0.615 |
| mn02-int8 | asc_full | one-shot | 12/h | 49.6% | 56.9% | 8.0 (26) | beach 18.5 (42.2) | 74.1% | 97.3% | 0.657 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 27.8% | 30.9% | 0.6 (2) | grocery_store 4.6 (21.9) | 63.8% | 99.6% | 0.434 |
| mn02-int8 | asc_full | n-shots | 1/h | 27.8% | 30.9% | 0.6 (2) | grocery_store 4.6 (21.9) | 63.8% | 99.6% | 0.434 |
| mn02-int8 | asc_full | n-shots | 3/h | 41.6% | 46.5% | 3.4 (11) | bus 9.2 (29.1) | 70.6% | 98.9% | 0.585 |
| mn02-int8 | asc_full | n-shots | 6/h | 45.6% | 52.2% | 5.5 (18) | city_center 18.5 (42.2) | 72.5% | 98.5% | 0.624 |
| mn02-int8 | asc_full | n-shots | 12/h | 50.0% | 57.3% | 10.5 (34) | bus 23.1 (48.5) | 74.2% | 96.8% | 0.660 |
| mn02-int8 | asc_full | fixed | 0.5/h | 18.9% | 22.0% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.4% | 99.7% | 0.318 |
| mn02-int8 | asc_full | fixed | 1/h | 18.9% | 22.0% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.4% | 99.7% | 0.318 |
| mn02-int8 | asc_full | fixed | 3/h | 39.4% | 43.3% | 2.8 (9) | bus 9.2 (29.1) | 69.5% | 99.1% | 0.564 |
| mn02-int8 | asc_full | fixed | 6/h | 44.1% | 50.1% | 5.2 (17) | bus 13.8 (35.8) | 71.8% | 98.7% | 0.610 |
| mn02-int8 | asc_full | fixed | 12/h | 49.7% | 57.4% | 10.8 (35) | bus 27.7 (54.7) | 74.2% | 97.2% | 0.658 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 77.1% | 87.4% | 1.1 (15) | home 1.1 (1.7) | 88.5% | 99.9% | 0.871 |
| mn02-int8 | sins_8k | one-shot | 1/h | 79.1% | 89.0% | 1.2 (16) | home 1.2 (1.8) | 89.5% | 99.9% | 0.883 |
| mn02-int8 | sins_8k | one-shot | 3/h | 86.2% | 93.1% | 2.5 (34) | home 2.5 (3.3) | 93.0% | 99.8% | 0.925 |
| mn02-int8 | sins_8k | one-shot | 6/h | 88.2% | 94.6% | 4.9 (66) | home 4.9 (6.0) | 93.8% | 99.3% | 0.935 |
| mn02-int8 | sins_8k | one-shot | 12/h | 90.6% | 95.7% | 8.5 (115) | home 8.5 (9.9) | 94.5% | 98.3% | 0.943 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 81.5% | 89.1% | 1.4 (19) | home 1.4 (2.1) | 90.7% | 99.9% | 0.898 |
| mn02-int8 | sins_8k | n-shots | 1/h | 83.0% | 90.7% | 1.6 (22) | home 1.6 (2.3) | 91.5% | 99.9% | 0.907 |
| mn02-int8 | sins_8k | n-shots | 3/h | 85.6% | 92.7% | 2.5 (34) | home 2.5 (3.3) | 92.7% | 99.8% | 0.922 |
| mn02-int8 | sins_8k | n-shots | 6/h | 89.1% | 94.9% | 5.4 (74) | home 5.4 (6.6) | 94.1% | 98.9% | 0.938 |
| mn02-int8 | sins_8k | n-shots | 12/h | 90.4% | 95.2% | 8.8 (119) | home 8.8 (10.2) | 94.5% | 98.5% | 0.942 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 75.7% | 83.5% | 0.4 (6) | home 0.4 (0.9) | 87.8% | 100.0% | 0.861 |
| mn02-int8 | sins_8k | fixed | 1/h | 80.6% | 88.2% | 1.0 (13) | home 1.0 (1.5) | 90.3% | 99.9% | 0.892 |
| mn02-int8 | sins_8k | fixed | 3/h | 85.0% | 92.0% | 2.4 (32) | home 2.4 (3.2) | 92.4% | 99.8% | 0.918 |
| mn02-int8 | sins_8k | fixed | 6/h | 87.8% | 93.7% | 4.9 (66) | home 4.9 (6.0) | 93.6% | 99.2% | 0.932 |
| mn02-int8 | sins_8k | fixed | 12/h | 89.3% | 94.8% | 7.5 (102) | home 7.5 (8.9) | 93.9% | 98.4% | 0.936 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 21.3% | 24.1% | 0.9 (3) | cafe/restaurant 9.2 (29.1) | 60.5% | 98.8% | 0.351 |
| mn04-int8 | asc_full | one-shot | 1/h | 21.3% | 24.1% | 0.9 (3) | cafe/restaurant 9.2 (29.1) | 60.5% | 98.8% | 0.351 |
| mn04-int8 | asc_full | one-shot | 3/h | 32.3% | 35.6% | 3.7 (12) | cafe/restaurant 18.5 (42.2) | 65.8% | 97.8% | 0.486 |
| mn04-int8 | asc_full | one-shot | 6/h | 44.1% | 48.6% | 8.9 (29) | grocery_store 32.3 (60.7) | 71.2% | 96.3% | 0.605 |
| mn04-int8 | asc_full | one-shot | 12/h | 51.1% | 57.3% | 9.2 (30) | bus 27.7 (54.7) | 74.7% | 96.7% | 0.669 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 28.9% | 32.0% | 0.9 (3) | cafe/restaurant 4.6 (21.9) | 64.4% | 99.5% | 0.447 |
| mn04-int8 | asc_full | n-shots | 1/h | 28.9% | 32.0% | 0.9 (3) | cafe/restaurant 4.6 (21.9) | 64.4% | 99.5% | 0.447 |
| mn04-int8 | asc_full | n-shots | 3/h | 39.3% | 44.1% | 3.7 (12) | cafe/restaurant 23.1 (48.5) | 69.4% | 98.7% | 0.562 |
| mn04-int8 | asc_full | n-shots | 6/h | 46.0% | 51.0% | 9.8 (32) | grocery_store 36.9 (66.6) | 72.2% | 96.6% | 0.623 |
| mn04-int8 | asc_full | n-shots | 12/h | 51.9% | 57.5% | 9.2 (30) | bus 27.7 (54.7) | 74.9% | 96.3% | 0.674 |
| mn04-int8 | asc_full | fixed | 0.5/h | 22.7% | 25.5% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 61.3% | 99.5% | 0.369 |
| mn04-int8 | asc_full | fixed | 1/h | 22.7% | 25.5% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 61.3% | 99.5% | 0.369 |
| mn04-int8 | asc_full | fixed | 3/h | 36.4% | 40.2% | 3.7 (12) | bus 13.8 (35.8) | 68.1% | 99.4% | 0.533 |
| mn04-int8 | asc_full | fixed | 6/h | 44.6% | 49.8% | 7.1 (23) | grocery_store 27.7 (54.7) | 71.8% | 97.7% | 0.613 |
| mn04-int8 | asc_full | fixed | 12/h | 49.4% | 54.9% | 7.7 (25) | bus 18.5 (42.2) | 74.1% | 97.5% | 0.656 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 62.3% | 76.8% | 1.0 (13) | home 1.0 (1.5) | 81.1% | 99.8% | 0.767 |
| mn04-int8 | sins_8k | one-shot | 1/h | 63.2% | 77.4% | 1.3 (17) | home 1.3 (1.9) | 81.5% | 99.8% | 0.774 |
| mn04-int8 | sins_8k | one-shot | 3/h | 73.9% | 88.2% | 2.4 (32) | home 2.4 (3.2) | 86.8% | 99.5% | 0.848 |
| mn04-int8 | sins_8k | one-shot | 6/h | 80.5% | 90.6% | 3.3 (45) | home 3.3 (4.2) | 89.9% | 99.1% | 0.889 |
| mn04-int8 | sins_8k | one-shot | 12/h | 83.9% | 93.5% | 7.4 (101) | home 7.4 (8.8) | 90.8% | 97.4% | 0.901 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 64.9% | 80.4% | 0.7 (10) | home 0.7 (1.2) | 82.4% | 100.0% | 0.787 |
| mn04-int8 | sins_8k | n-shots | 1/h | 69.7% | 83.8% | 0.7 (10) | home 0.7 (1.2) | 84.8% | 99.9% | 0.821 |
| mn04-int8 | sins_8k | n-shots | 3/h | 77.9% | 89.5% | 2.6 (35) | home 2.6 (3.4) | 88.6% | 99.2% | 0.872 |
| mn04-int8 | sins_8k | n-shots | 6/h | 82.5% | 91.1% | 4.3 (58) | home 4.3 (5.3) | 90.8% | 98.8% | 0.899 |
| mn04-int8 | sins_8k | n-shots | 12/h | 86.3% | 93.3% | 7.6 (103) | home 7.6 (8.9) | 92.2% | 97.8% | 0.917 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 61.9% | 77.5% | 0.4 (5) | home 0.4 (0.8) | 80.9% | 99.8% | 0.764 |
| mn04-int8 | sins_8k | fixed | 1/h | 69.3% | 83.3% | 0.7 (9) | home 0.7 (1.2) | 84.6% | 99.9% | 0.818 |
| mn04-int8 | sins_8k | fixed | 3/h | 76.4% | 87.6% | 2.0 (27) | home 2.0 (2.7) | 87.9% | 99.3% | 0.864 |
| mn04-int8 | sins_8k | fixed | 6/h | 82.2% | 90.2% | 3.9 (53) | home 3.9 (4.9) | 90.6% | 98.9% | 0.898 |
| mn04-int8 | sins_8k | fixed | 12/h | 85.4% | 91.9% | 8.0 (109) | home 8.0 (9.4) | 91.7% | 97.8% | 0.912 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 24.3% / 0.6 | 28.7% / 2.5 | 23.6% / 1.8 |
| mn02 | asc_full | 1/h | 24.3% / 0.6 | 28.7% / 2.5 | 23.6% / 1.8 |
| mn02 | asc_full | 3/h | 35.6% / 2.2 | 41.1% / 4.9 | 40.4% / 4.0 |
| mn02 | asc_full | 6/h | 43.5% / 5.2 | 47.8% / 8.0 | 46.6% / 6.8 |
| mn02 | asc_full | 12/h | 49.8% / 9.5 | 50.5% / 11.4 | 50.2% / 11.4 |
| mn02 | sins_8k | 0.5/h | 76.7% / 0.8 | 81.9% / 1.6 | 74.8% / 0.7 |
| mn02 | sins_8k | 1/h | 79.0% / 1.3 | 82.9% / 2.4 | 81.6% / 1.8 |
| mn02 | sins_8k | 3/h | 83.9% / 2.7 | 84.9% / 3.4 | 84.6% / 3.3 |
| mn02 | sins_8k | 6/h | 87.1% / 6.0 | 87.4% / 7.7 | 86.7% / 5.7 |
| mn02 | sins_8k | 12/h | 90.3% / 10.8 | 91.0% / 10.5 | 89.7% / 10.8 |
| mn02-int8 | asc_full | 0.5/h | 19.8% / 0.6 | 27.8% / 0.6 | 18.9% / 0.6 |
| mn02-int8 | asc_full | 1/h | 19.8% / 0.6 | 27.8% / 0.6 | 18.9% / 0.6 |
| mn02-int8 | asc_full | 3/h | 36.4% / 1.8 | 41.6% / 3.4 | 39.4% / 2.8 |
| mn02-int8 | asc_full | 6/h | 44.8% / 4.0 | 45.6% / 5.5 | 44.1% / 5.2 |
| mn02-int8 | asc_full | 12/h | 49.6% / 8.0 | 50.0% / 10.5 | 49.7% / 10.8 |
| mn02-int8 | sins_8k | 0.5/h | 77.1% / 1.1 | 81.5% / 1.4 | 75.7% / 0.4 |
| mn02-int8 | sins_8k | 1/h | 79.1% / 1.2 | 83.0% / 1.6 | 80.6% / 1.0 |
| mn02-int8 | sins_8k | 3/h | 86.2% / 2.5 | 85.6% / 2.5 | 85.0% / 2.4 |
| mn02-int8 | sins_8k | 6/h | 88.2% / 4.9 | 89.1% / 5.4 | 87.8% / 4.9 |
| mn02-int8 | sins_8k | 12/h | 90.6% / 8.5 | 90.4% / 8.8 | 89.3% / 7.5 |
| mn04 | asc_full | 0.5/h | 28.1% / 0.3 | 36.0% / 0.6 | 24.0% / 0.6 |
| mn04 | asc_full | 1/h | 28.1% / 0.3 | 36.0% / 0.6 | 24.0% / 0.6 |
| mn04 | asc_full | 3/h | 40.0% / 2.5 | 46.8% / 3.7 | 43.2% / 1.8 |
| mn04 | asc_full | 6/h | 51.3% / 4.9 | 52.3% / 4.6 | 48.2% / 4.3 |
| mn04 | asc_full | 12/h | 56.7% / 10.5 | 56.3% / 8.9 | 53.6% / 5.5 |
| mn04 | sins_8k | 0.5/h | 57.7% / 1.0 | 59.5% / 1.0 | 48.9% / 0.3 |
| mn04 | sins_8k | 1/h | 60.0% / 1.8 | 68.8% / 2.0 | 66.6% / 1.4 |
| mn04 | sins_8k | 3/h | 69.7% / 1.5 | 76.3% / 2.5 | 75.3% / 2.7 |
| mn04 | sins_8k | 6/h | 78.7% / 3.6 | 81.1% / 4.4 | 80.4% / 4.5 |
| mn04 | sins_8k | 12/h | 83.1% / 9.2 | 85.2% / 7.7 | 83.3% / 8.2 |
| mn04-int8 | asc_full | 0.5/h | 21.3% / 0.9 | 28.9% / 0.9 | 22.7% / 0.6 |
| mn04-int8 | asc_full | 1/h | 21.3% / 0.9 | 28.9% / 0.9 | 22.7% / 0.6 |
| mn04-int8 | asc_full | 3/h | 32.3% / 3.7 | 39.3% / 3.7 | 36.4% / 3.7 |
| mn04-int8 | asc_full | 6/h | 44.1% / 8.9 | 46.0% / 9.8 | 44.6% / 7.1 |
| mn04-int8 | asc_full | 12/h | 51.1% / 9.2 | 51.9% / 9.2 | 49.4% / 7.7 |
| mn04-int8 | sins_8k | 0.5/h | 62.3% / 1.0 | 64.9% / 0.7 | 61.9% / 0.4 |
| mn04-int8 | sins_8k | 1/h | 63.2% / 1.3 | 69.7% / 0.7 | 69.3% / 0.7 |
| mn04-int8 | sins_8k | 3/h | 73.9% / 2.4 | 77.9% / 2.6 | 76.4% / 2.0 |
| mn04-int8 | sins_8k | 6/h | 80.5% / 3.3 | 82.5% / 4.3 | 82.2% / 3.9 |
| mn04-int8 | sins_8k | 12/h | 83.9% / 7.4 | 86.3% / 7.6 | 85.4% / 8.0 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 11.5% | 17.3% | 3.3% | 1.29 s | 0.00 (0) | - | fireworks 4%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | gunshot 6% |
| glass_break | 1-of-1 | 279 | 31.2% | 31.2% | 12.5% | 1.11 s | 0.31 (1) | - | - |
| scream | 1-of-1 | 273 | 30.0% | 37.0% | 11.0% | 1.18 s | 0.00 (0) | - | siren 10%, baby_cry 1%, shout_yell 1% |
| alarm | 1-of-1 | 51 | 5.9% | 19.6% | 2.0% | 1.26 s | 0.00 (0) | Buzzer | siren 14%, scream 2% |
| baby_cry | 1-of-1 | 120 | 34.2% | 40.8% | 0.0% | 2.47 s | 0.00 (0) | - | scream 22%, siren 1% |
| siren | 1-of-1 | 141 | 67.4% | 67.4% | 7.8% | 1.92 s | 0.00 (0) | - | alarm 5%, scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 2.0% | 2.4% | 0.0% | 3.68 s | 0.00 (0) | - | glass_break 0% |
| fireworks | 1-of-1 | 210 | 32.4% | 32.9% | 9.5% | 1.82 s | 0.31 (1) | - | glass_break 1%, gunshot 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 22.2% | 22.2% | 5.8% | 1.51 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.3% | 47.3% | 0.0% | 1.75 s | 1.54 (5) | - | fireworks 4%, glass_break 2% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17% |
| glass_break | 1-of-1 | 279 | 31.2% | 32.3% | 12.5% | 1.11 s | 0.31 (1) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 30.0% | 37.0% | 11.0% | 1.18 s | 0.00 (0) | - | siren 10%, alarm 1%, shout_yell 1% |
| alarm | 3-of-4 | 51 | 37.3% | 51.0% | 0.0% | 3.31 s | 0.00 (0) | Buzzer | siren 14%, scream 2% |
| baby_cry | 2-of-3 | 120 | 16.7% | 29.2% | 0.0% | 3.33 s | 0.00 (0) | - | scream 22%, siren 1%, shout_yell 1% |
| siren | 1-of-1 | 141 | 67.4% | 68.1% | 7.8% | 1.92 s | 0.00 (0) | - | alarm 13%, scream 1% |
| shout_yell | 2-of-2 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 2-of-2 | 255 | 4.3% | 7.8% | 0.0% | 3.23 s | 0.31 (1) | - | gunshot 3%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 32.4% | 37.6% | 9.5% | 1.82 s | 0.31 (1) | - | gunshot 12%, glass_break 1%, fire 0% |
| dog_bark | 1-of-1 | 243 | 22.2% | 22.2% | 5.8% | 1.51 s | 0.00 (0) | - | - |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.3% | 46.5% | 0.0% | 1.75 s | 1.54 (5) | - | fireworks 2%, glass_break 2% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 29.7% | 31.2% | 0.0% | 1.90 s | 0.31 (1) | - | gunshot 1% |
| scream | 2-of-3 | 273 | 20.5% | 27.8% | 0.0% | 1.92 s | 0.00 (0) | - | siren 8%, shout_yell 1% |
| alarm | 2-of-3 | 51 | 15.7% | 25.5% | 0.0% | 2.50 s | 0.00 (0) | Buzzer | siren 10% |
| baby_cry | 2-of-3 | 120 | 16.7% | 24.2% | 0.0% | 3.33 s | 0.00 (0) | - | scream 17%, shout_yell 1% |
| siren | 2-of-3 | 141 | 64.5% | 64.5% | 0.0% | 2.63 s | 0.00 (0) | - | alarm 7% |
| shout_yell | 2-of-3 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-3 | 255 | 2.0% | 5.1% | 0.0% | 3.23 s | 0.00 (0) | - | gunshot 3% |
| fireworks | 2-of-2 | 210 | 22.9% | 30.0% | 0.0% | 2.55 s | 0.00 (0) | - | gunshot 12%, glass_break 0%, fire 0% |
| dog_bark | 2-of-3 | 243 | 11.1% | 11.1% | 0.0% | 2.53 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 66.3% | 97.9% | 35.4% | 0.94 s | 0.00 (0) | Burst, pop | fireworks 91%, explosion 77%, glass_break 16% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.00 (0) | - | fireworks 94%, gunshot 61%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 82.8% | 86.0% | 50.2% | 0.90 s | 0.07 (1) | - | explosion 10%, fireworks 9%, gunshot 5% |
| scream | 1-of-1 | 273 | 70.0% | 79.5% | 34.4% | 1.01 s | 0.00 (0) | - | baby_cry 23%, siren 14%, shout_yell 7% |
| alarm | 1-of-1 | 51 | 54.9% | 78.4% | 21.6% | 1.09 s | 0.22 (3) | Alarm | siren 24%, fireworks 10%, dog_bark 8% |
| baby_cry | 1-of-1 | 120 | 98.3% | 99.2% | 12.5% | 1.88 s | 0.00 (0) | - | scream 35%, dog_bark 10%, alarm 3% |
| siren | 1-of-1 | 141 | 92.2% | 94.3% | 12.8% | 1.84 s | 0.00 (0) | - | alarm 21%, explosion 4%, dog_bark 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 18.8% | 0.0% | nan s | 0.07 (1) | - | baby_cry 12%, scream 4%, dog_bark 4% |
| fire | 1-of-1 | 255 | 71.0% | 88.6% | 12.2% | 1.58 s | 0.52 (7) | - | explosion 67%, fireworks 52%, gunshot 6% |
| fireworks | 1-of-1 | 210 | 99.5% | 99.5% | 66.7% | 0.78 s | 0.29 (4) | - | explosion 91%, fire 31%, gunshot 28% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 57.2% | 0.90 s | 0.07 (1) | - | explosion 1%, fireworks 1%, scream 0% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 78.6% | 98.8% | 0.0% | 1.69 s | 0.00 (0) | Burst, pop | fireworks 91%, explosion 77%, glass_break 16% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.00 (0) | - | gunshot 78%, fireworks 78%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 82.8% | 85.7% | 50.2% | 0.90 s | 0.07 (1) | - | explosion 10%, fireworks 8%, gunshot 8% |
| scream | 2-of-3 | 273 | 78.4% | 88.3% | 0.0% | 1.80 s | 0.15 (2) | - | baby_cry 32%, siren 26%, shout_yell 7% |
| alarm | 3-of-4 | 51 | 45.1% | 78.4% | 0.0% | 3.07 s | 0.44 (6) | Alarm | siren 47%, fireworks 10%, dog_bark 8% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.22 s | 0.29 (4) | - | scream 42%, dog_bark 10%, siren 5% |
| siren | 2-of-2 | 141 | 98.6% | 98.6% | 0.0% | 2.23 s | 0.22 (3) | - | alarm 22%, fireworks 5%, explosion 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 23.2% | 0.0% | nan s | 0.07 (1) | - | baby_cry 14%, scream 13%, dog_bark 4% |
| fire | 3-of-4 | 255 | 77.3% | 91.8% | 0.0% | 3.17 s | 0.66 (9) | - | explosion 67%, fireworks 49%, gunshot 12% |
| fireworks | 2-of-2 | 210 | 99.0% | 99.5% | 0.0% | 1.71 s | 0.37 (5) | - | explosion 91%, gunshot 48%, fire 39% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 57.2% | 0.90 s | 0.07 (1) | - | explosion 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 77.4% | 98.4% | 0.0% | 1.67 s | 0.00 (0) | Burst, pop | fireworks 91%, explosion 70%, glass_break 16% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.76 s | 0.07 (1) | - | gunshot 78%, fireworks 78%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 81.4% | 83.2% | 0.0% | 1.75 s | 0.00 (0) | - | fireworks 8%, gunshot 8%, explosion 4% |
| scream | 2-of-3 | 273 | 78.4% | 87.9% | 0.0% | 1.80 s | 0.15 (2) | - | baby_cry 32%, siren 25%, shout_yell 10% |
| alarm | 2-of-3 | 51 | 47.1% | 74.5% | 0.0% | 2.04 s | 0.29 (4) | Alarm | siren 43%, fireworks 10%, dog_bark 4% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.22 s | 0.29 (4) | - | scream 42%, dog_bark 10%, siren 2% |
| siren | 2-of-3 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.15 (2) | - | alarm 18%, fireworks 5%, dog_bark 4% |
| shout_yell | 2-of-3 | 69 | 0.0% | 21.7% | 0.0% | nan s | 0.07 (1) | - | baby_cry 14%, scream 13% |
| fire | 2-of-3 | 255 | 71.4% | 83.9% | 0.0% | 2.38 s | 0.44 (6) | - | explosion 56%, fireworks 49%, gunshot 12% |
| fireworks | 2-of-2 | 210 | 99.0% | 99.0% | 0.0% | 1.71 s | 0.37 (5) | - | explosion 84%, gunshot 46%, fire 31% |
| dog_bark | 2-of-3 | 243 | 96.3% | 96.3% | 0.0% | 1.79 s | 0.00 (0) | - | explosion 1% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 33.7% | 49.0% | 16.5% | 1.13 s | 0.00 (0) | - | fireworks 26%, glass_break 1%, explosion 0% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 17% |
| glass_break | 1-of-1 | 279 | 49.1% | 50.9% | 19.7% | 1.12 s | 0.00 (0) | - | gunshot 3%, fireworks 1% |
| scream | 1-of-1 | 273 | 23.8% | 26.7% | 8.8% | 1.24 s | 0.00 (0) | - | shout_yell 4%, baby_cry 1%, siren 1% |
| alarm | 1-of-1 | 51 | 11.8% | 17.6% | 2.0% | 2.12 s | 0.00 (0) | Buzzer | siren 6% |
| baby_cry | 1-of-1 | 120 | 58.3% | 60.0% | 0.8% | 2.46 s | 0.00 (0) | - | scream 5%, shout_yell 1% |
| siren | 1-of-1 | 141 | 46.8% | 49.6% | 0.7% | 2.33 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 2.4% | 6.7% | 0.0% | 2.74 s | 0.00 (0) | - | fireworks 3%, gunshot 1%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 46.2% | 46.7% | 20.5% | 1.08 s | 0.31 (1) | - | gunshot 4% |
| dog_bark | 1-of-1 | 243 | 2.5% | 2.5% | 0.4% | 2.69 s | 0.00 (0) | - | - |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 33.7% | 49.0% | 16.5% | 1.13 s | 0.00 (0) | - | fireworks 26%, glass_break 1% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 1.49 s | 0.00 (0) | - | gunshot 17%, fireworks 17% |
| glass_break | 1-of-1 | 279 | 49.1% | 50.9% | 19.7% | 1.12 s | 0.00 (0) | - | gunshot 3%, fireworks 1% |
| scream | 3-of-4 | 273 | 24.2% | 27.8% | 0.0% | 2.82 s | 0.00 (0) | - | shout_yell 4%, baby_cry 1%, siren 1% |
| alarm | 1-of-1 | 51 | 11.8% | 17.6% | 2.0% | 2.12 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 2-of-3 | 120 | 65.0% | 68.3% | 0.0% | 2.92 s | 0.00 (0) | - | scream 22%, shout_yell 1% |
| siren | 3-of-4 | 141 | 71.6% | 71.6% | 0.0% | 3.29 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 5.8% | 0.0% | nan s | 0.00 (0) | - | scream 4%, baby_cry 3% |
| fire | 3-of-4 | 255 | 0.8% | 5.1% | 0.0% | 4.39 s | 0.31 (1) | - | fireworks 3%, gunshot 1%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 46.2% | 46.7% | 20.5% | 1.08 s | 0.31 (1) | - | gunshot 4%, explosion 0% |
| dog_bark | 3-of-4 | 243 | 47.3% | 47.7% | 0.0% | 3.16 s | 0.00 (0) | - | scream 0% |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 19.3% | 39.9% | 0.0% | 1.91 s | 0.00 (0) | - | fireworks 27% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 1.49 s | 0.00 (0) | - | fireworks 17%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 29.4% | 30.5% | 0.0% | 1.89 s | 0.00 (0) | - | fireworks 1%, gunshot 0% |
| scream | 2-of-3 | 273 | 18.7% | 20.9% | 0.0% | 1.97 s | 0.00 (0) | - | baby_cry 1%, shout_yell 1%, siren 0% |
| alarm | 2-of-3 | 51 | 13.7% | 21.6% | 0.0% | 2.44 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 2-of-3 | 120 | 65.0% | 65.0% | 0.0% | 2.92 s | 0.00 (0) | - | scream 3% |
| siren | 2-of-3 | 141 | 58.9% | 60.3% | 0.0% | 3.09 s | 0.00 (0) | - | alarm 2% |
| shout_yell | 2-of-3 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | baby_cry 3%, scream 1% |
| fire | 2-of-3 | 255 | 0.8% | 2.0% | 0.0% | 4.39 s | 0.00 (0) | - | fireworks 1%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 45.7% | 45.7% | 0.0% | 1.99 s | 0.62 (2) | - | gunshot 1%, explosion 0% |
| dog_bark | 2-of-3 | 243 | 4.1% | 4.1% | 0.0% | 2.33 s | 0.00 (0) | - | - |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 11.5% | 67.9% | 4.1% | 1.35 s | 0.00 (0) | - | fireworks 48%, explosion 36%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 61.1% | 0.86 s | 0.07 (1) | - | fireworks 11%, gunshot 6%, fire 6% |
| glass_break | 1-of-1 | 279 | 68.5% | 70.3% | 26.5% | 1.14 s | 0.74 (10) | Glass, Chink, clink | explosion 5%, fireworks 2%, fire 1% |
| scream | 1-of-1 | 273 | 62.3% | 67.8% | 25.3% | 1.17 s | 0.00 (0) | - | shout_yell 13%, siren 8%, alarm 3% |
| alarm | 1-of-1 | 51 | 84.3% | 88.2% | 21.6% | 1.78 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 1-of-1 | 120 | 59.2% | 61.7% | 0.0% | 2.72 s | 0.00 (0) | - | scream 7%, explosion 1%, alarm 1% |
| siren | 1-of-1 | 141 | 94.3% | 95.7% | 14.2% | 1.53 s | 0.59 (8) | - | alarm 27%, explosion 1%, scream 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 4.3% | 0.0% | 4.82 s | 0.07 (1) | - | scream 1% |
| fire | 1-of-1 | 255 | 40.4% | 62.7% | 1.6% | 2.13 s | 0.37 (5) | - | explosion 34%, fireworks 11%, siren 1% |
| fireworks | 1-of-1 | 210 | 92.4% | 93.8% | 51.9% | 0.89 s | 0.00 (0) | - | explosion 56%, fire 4%, gunshot 2% |
| dog_bark | 1-of-1 | 243 | 77.4% | 78.2% | 26.3% | 1.25 s | 0.00 (0) | Dog | explosion 0%, scream 0%, siren 0% |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 49.8% | 81.9% | 0.0% | 1.92 s | 0.00 (0) | - | fireworks 48%, explosion 36%, glass_break 2% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.81 s | 0.29 (4) | - | gunshot 11%, fireworks 11%, fire 6% |
| glass_break | 1-of-1 | 279 | 68.5% | 71.3% | 26.5% | 1.14 s | 0.74 (10) | Glass, Chink, clink | explosion 5%, fireworks 2%, gunshot 1% |
| scream | 2-of-3 | 273 | 71.8% | 76.2% | 0.0% | 1.88 s | 0.07 (1) | - | shout_yell 13%, baby_cry 9%, siren 8% |
| alarm | 3-of-4 | 51 | 80.4% | 94.1% | 0.0% | 3.14 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 2-of-3 | 120 | 93.3% | 93.3% | 0.0% | 2.81 s | 0.00 (0) | - | scream 19% |
| siren | 1-of-1 | 141 | 94.3% | 94.3% | 14.2% | 1.53 s | 0.59 (8) | - | alarm 27%, explosion 1%, fire 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 4.82 s | 0.07 (1) | - | baby_cry 4%, scream 3% |
| fire | 2-of-3 | 255 | 37.3% | 60.0% | 0.0% | 3.03 s | 0.22 (3) | - | explosion 33%, fireworks 11%, siren 1% |
| fireworks | 1-of-1 | 210 | 92.4% | 93.3% | 51.9% | 0.89 s | 0.00 (0) | - | explosion 64%, gunshot 5%, siren 1% |
| dog_bark | 2-of-3 | 243 | 84.8% | 84.8% | 0.0% | 1.90 s | 0.00 (0) | Dog | scream 0%, siren 0%, shout_yell 0% |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 47.7% | 84.0% | 0.0% | 1.91 s | 0.00 (0) | - | fireworks 58%, explosion 36%, glass_break 1% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.81 s | 0.29 (4) | - | fireworks 56%, gunshot 6%, fire 6% |
| glass_break | 2-of-2 | 279 | 57.0% | 61.6% | 0.0% | 1.96 s | 0.37 (5) | Glass, Chink, clink | explosion 5%, fireworks 3%, gunshot 1% |
| scream | 2-of-3 | 273 | 71.8% | 76.2% | 0.0% | 1.88 s | 0.07 (1) | - | shout_yell 16%, baby_cry 9%, siren 7% |
| alarm | 2-of-3 | 51 | 70.6% | 86.3% | 0.0% | 2.39 s | 0.00 (0) | Alarm | siren 25% |
| baby_cry | 2-of-3 | 120 | 93.3% | 93.3% | 0.0% | 2.81 s | 0.00 (0) | - | scream 19% |
| siren | 2-of-3 | 141 | 93.6% | 93.6% | 0.0% | 2.35 s | 0.29 (4) | - | alarm 17%, explosion 1%, fire 1% |
| shout_yell | 2-of-3 | 69 | 4.3% | 11.6% | 0.0% | 6.26 s | 0.07 (1) | - | baby_cry 4%, scream 3% |
| fire | 2-of-3 | 255 | 37.3% | 63.9% | 0.0% | 3.03 s | 0.22 (3) | - | explosion 33%, fireworks 21%, siren 1% |
| fireworks | 2-of-2 | 210 | 92.4% | 93.3% | 0.0% | 1.79 s | 0.07 (1) | - | explosion 64%, gunshot 5%, fire 1% |
| dog_bark | 2-of-3 | 243 | 84.8% | 84.8% | 0.0% | 1.90 s | 0.00 (0) | Dog | scream 0% |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 30.5% | 34.2% | 11.1% | 1.29 s | 0.31 (1) | - | fireworks 10%, glass_break 0% |
| explosion | 1-of-1 | 18 | 5.6% | 22.2% | 5.6% | 0.96 s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 25.8% | 25.8% | 9.7% | 1.12 s | 0.00 (0) | - | - |
| scream | 1-of-1 | 273 | 17.9% | 20.9% | 5.9% | 1.27 s | 0.00 (0) | - | siren 4%, shout_yell 1% |
| alarm | 1-of-1 | 51 | 9.8% | 15.7% | 2.0% | 1.29 s | 0.00 (0) | - | siren 6% |
| baby_cry | 1-of-1 | 120 | 23.3% | 30.0% | 0.0% | 3.00 s | 0.00 (0) | - | scream 13% |
| siren | 1-of-1 | 141 | 35.5% | 36.2% | 0.0% | 2.35 s | 0.00 (0) | - | alarm 3% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 7.1% | 7.8% | 0.0% | 3.33 s | 0.00 (0) | - | gunshot 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 33.3% | 38.6% | 11.4% | 1.42 s | 0.31 (1) | - | gunshot 6%, glass_break 1%, fire 1% |
| dog_bark | 1-of-1 | 243 | 4.1% | 4.1% | 0.4% | 1.79 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.7% | 46.1% | 0.0% | 1.72 s | 0.31 (1) | - | fireworks 10%, explosion 2%, glass_break 0% |
| explosion | 2-of-3 | 18 | 5.6% | 22.2% | 0.0% | 1.96 s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 25.8% | 27.6% | 9.7% | 1.12 s | 0.00 (0) | - | gunshot 2% |
| scream | 2-of-3 | 273 | 19.4% | 24.2% | 0.0% | 1.92 s | 0.00 (0) | - | siren 5%, alarm 1%, shout_yell 1% |
| alarm | 3-of-4 | 51 | 33.3% | 39.2% | 0.0% | 3.29 s | 0.00 (0) | - | siren 6% |
| baby_cry | 2-of-3 | 120 | 9.2% | 18.3% | 0.0% | 3.39 s | 0.00 (0) | - | scream 14% |
| siren | 3-of-4 | 141 | 46.1% | 46.1% | 0.0% | 3.65 s | 0.00 (0) | - | alarm 14% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 7.1% | 9.4% | 0.0% | 3.33 s | 0.00 (0) | - | gunshot 2%, explosion 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 33.3% | 41.0% | 11.4% | 1.42 s | 0.31 (1) | - | gunshot 15%, explosion 3%, glass_break 1% |
| dog_bark | 3-of-4 | 243 | 45.3% | 45.3% | 0.0% | 3.14 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.7% | 45.7% | 0.0% | 1.72 s | 0.31 (1) | - | fireworks 8%, explosion 2% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 0.0% | 1.96 s | 0.00 (0) | - | gunshot 11%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 10.4% | 12.5% | 0.0% | 1.89 s | 0.00 (0) | - | gunshot 2% |
| scream | 2-of-3 | 273 | 19.4% | 24.5% | 0.0% | 1.92 s | 0.00 (0) | - | siren 6%, shout_yell 1% |
| alarm | 2-of-3 | 51 | 11.8% | 17.6% | 0.0% | 2.54 s | 0.00 (0) | - | siren 6% |
| baby_cry | 2-of-3 | 120 | 9.2% | 18.3% | 0.0% | 3.39 s | 0.00 (0) | - | scream 14%, shout_yell 1% |
| siren | 2-of-3 | 141 | 53.9% | 53.9% | 0.0% | 2.81 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 2-of-3 | 69 | 1.4% | 2.9% | 0.0% | 1.56 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-3 | 255 | 3.9% | 6.3% | 0.0% | 6.91 s | 0.00 (0) | - | gunshot 2%, explosion 0% |
| fireworks | 2-of-2 | 210 | 26.7% | 34.3% | 0.0% | 2.17 s | 0.31 (1) | - | gunshot 15%, explosion 3% |
| dog_bark | 2-of-3 | 243 | 2.5% | 2.5% | 0.0% | 2.35 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 63.4% | 96.7% | 32.5% | 0.96 s | 0.00 (0) | - | fireworks 86%, explosion 72%, glass_break 39% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.07 (1) | - | fireworks 78%, gunshot 44%, glass_break 33% |
| glass_break | 1-of-1 | 279 | 88.9% | 90.3% | 55.2% | 0.88 s | 0.00 (0) | - | fireworks 7%, explosion 6%, gunshot 6% |
| scream | 1-of-1 | 273 | 83.2% | 90.5% | 50.5% | 0.90 s | 0.07 (1) | - | baby_cry 37%, siren 17%, shout_yell 9% |
| alarm | 1-of-1 | 51 | 45.1% | 68.6% | 13.7% | 1.19 s | 0.66 (9) | Alarm, Buzzer | siren 24%, dog_bark 6%, fireworks 4% |
| baby_cry | 1-of-1 | 120 | 99.2% | 100.0% | 19.2% | 1.47 s | 0.00 (0) | - | scream 51%, dog_bark 8%, alarm 2% |
| siren | 1-of-1 | 141 | 92.9% | 93.6% | 13.5% | 1.91 s | 0.00 (0) | - | alarm 22%, dog_bark 6%, scream 6% |
| shout_yell | 1-of-1 | 69 | 1.4% | 24.6% | 0.0% | 3.17 s | 0.07 (1) | Children shouting | baby_cry 16%, scream 13%, dog_bark 3% |
| fire | 1-of-1 | 255 | 61.2% | 80.4% | 7.8% | 2.05 s | 0.15 (2) | - | explosion 51%, fireworks 24%, glass_break 7% |
| fireworks | 1-of-1 | 210 | 96.7% | 98.1% | 59.5% | 0.83 s | 0.15 (2) | - | explosion 81%, fire 27%, gunshot 24% |
| dog_bark | 1-of-1 | 243 | 92.6% | 93.0% | 53.9% | 0.90 s | 0.00 (0) | - | scream 2%, explosion 1%, alarm 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 80.2% | 97.1% | 0.0% | 1.69 s | 0.00 (0) | - | fireworks 86%, explosion 72%, glass_break 39% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.07 (1) | - | gunshot 78%, fireworks 78%, glass_break 33% |
| glass_break | 1-of-1 | 279 | 88.9% | 91.4% | 55.2% | 0.88 s | 0.00 (0) | - | gunshot 10%, fireworks 7%, explosion 6% |
| scream | 1-of-1 | 273 | 83.2% | 93.0% | 50.5% | 0.90 s | 0.07 (1) | - | baby_cry 42%, siren 25%, shout_yell 16% |
| alarm | 1-of-1 | 51 | 45.1% | 74.5% | 13.7% | 1.19 s | 0.66 (9) | Alarm, Buzzer | siren 43%, dog_bark 6%, fireworks 4% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.12 s | 0.22 (3) | - | scream 51%, dog_bark 8%, alarm 2% |
| siren | 2-of-2 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.15 (2) | - | alarm 22%, dog_bark 6%, scream 6% |
| shout_yell | 2-of-3 | 69 | 0.0% | 24.6% | 0.0% | nan s | 0.00 (0) | Children shouting | baby_cry 17%, scream 13%, dog_bark 3% |
| fire | 3-of-4 | 255 | 71.8% | 85.5% | 0.0% | 3.31 s | 0.29 (4) | - | explosion 51%, fireworks 24%, gunshot 10% |
| fireworks | 1-of-1 | 210 | 96.7% | 98.6% | 59.5% | 0.83 s | 0.15 (2) | - | explosion 81%, gunshot 39%, fire 36% |
| dog_bark | 1-of-1 | 243 | 92.6% | 93.0% | 53.9% | 0.90 s | 0.00 (0) | - | scream 2%, explosion 1%, alarm 0% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 79.4% | 95.9% | 0.0% | 1.67 s | 0.00 (0) | - | fireworks 77%, explosion 59%, glass_break 27% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.73 s | 0.00 (0) | - | gunshot 72%, fireworks 56%, glass_break 17% |
| glass_break | 2-of-2 | 279 | 82.4% | 84.6% | 0.0% | 1.73 s | 0.00 (0) | - | gunshot 10%, fireworks 4%, explosion 4% |
| scream | 2-of-3 | 273 | 82.4% | 91.2% | 0.0% | 1.79 s | 0.07 (1) | - | baby_cry 42%, siren 25%, shout_yell 16% |
| alarm | 2-of-3 | 51 | 41.2% | 76.5% | 0.0% | 2.19 s | 0.15 (2) | Alarm, Buzzer | siren 45%, dog_bark 6%, fireworks 2% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.12 s | 0.22 (3) | - | scream 52%, dog_bark 12%, siren 2% |
| siren | 2-of-3 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.37 (5) | - | alarm 16%, dog_bark 4%, scream 2% |
| shout_yell | 2-of-3 | 69 | 0.0% | 21.7% | 0.0% | nan s | 0.00 (0) | Children shouting | baby_cry 17%, scream 13% |
| fire | 2-of-3 | 255 | 62.4% | 76.1% | 0.0% | 2.55 s | 0.15 (2) | - | explosion 36%, fireworks 18%, gunshot 10% |
| fireworks | 2-of-2 | 210 | 94.3% | 97.6% | 0.0% | 1.73 s | 0.00 (0) | - | explosion 66%, gunshot 36%, fire 29% |
| dog_bark | 2-of-3 | 243 | 95.5% | 95.5% | 0.0% | 1.79 s | 0.00 (0) | - | explosion 1%, scream 1% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.0% | 36.2% | 11.1% | 1.28 s | 0.00 (0) | - | fireworks 12% |
| explosion | 1-of-1 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 1-of-1 | 279 | 19.0% | 21.5% | 6.5% | 1.29 s | 0.62 (2) | Glass, Chink, clink | gunshot 2%, fireworks 0% |
| scream | 1-of-1 | 273 | 29.3% | 31.5% | 10.6% | 1.28 s | 0.00 (0) | - | shout_yell 5%, siren 1% |
| alarm | 1-of-1 | 51 | 15.7% | 19.6% | 2.0% | 3.80 s | 0.00 (0) | - | siren 4% |
| baby_cry | 1-of-1 | 120 | 35.8% | 38.3% | 0.0% | 2.81 s | 0.00 (0) | - | scream 9%, shout_yell 1% |
| siren | 1-of-1 | 141 | 36.2% | 40.4% | 0.7% | 2.53 s | 0.00 (0) | - | alarm 5%, scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 5.5% | 6.3% | 0.0% | 3.97 s | 0.31 (1) | - | gunshot 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 31.9% | 33.8% | 11.0% | 1.53 s | 0.00 (0) | - | gunshot 3% |
| dog_bark | 1-of-1 | 243 | 9.1% | 9.1% | 2.1% | 1.98 s | 0.00 (0) | Dog | - |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.0% | 38.3% | 11.1% | 1.28 s | 0.00 (0) | - | fireworks 19% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 2-of-3 | 279 | 20.1% | 22.6% | 0.0% | 1.80 s | 0.62 (2) | Glass, Chink, clink | gunshot 2%, fireworks 0% |
| scream | 2-of-3 | 273 | 31.9% | 33.0% | 0.0% | 1.99 s | 0.00 (0) | - | shout_yell 4%, siren 1% |
| alarm | 2-of-3 | 51 | 25.5% | 37.3% | 0.0% | 3.39 s | 0.00 (0) | - | siren 10%, dog_bark 2% |
| baby_cry | 2-of-3 | 120 | 30.0% | 39.2% | 0.0% | 3.43 s | 0.00 (0) | - | scream 18% |
| siren | 2-of-2 | 141 | 61.7% | 63.1% | 0.0% | 2.83 s | 0.00 (0) | - | alarm 3% |
| shout_yell | 2-of-2 | 69 | 1.4% | 2.9% | 0.0% | 2.35 s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 5.5% | 6.3% | 0.0% | 3.97 s | 0.31 (1) | - | gunshot 0%, fireworks 0% |
| fireworks | 2-of-3 | 210 | 40.0% | 40.0% | 0.0% | 2.08 s | 0.00 (0) | - | gunshot 3% |
| dog_bark | 3-of-4 | 243 | 42.4% | 42.4% | 0.0% | 3.10 s | 0.00 (0) | Dog | - |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.4% | 32.5% | 0.0% | 1.80 s | 0.00 (0) | - | fireworks 17% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 2-of-2 | 279 | 18.6% | 19.0% | 0.0% | 1.77 s | 0.62 (2) | Glass, Chink, clink | fireworks 0% |
| scream | 2-of-3 | 273 | 31.9% | 33.0% | 0.0% | 1.99 s | 0.00 (0) | - | shout_yell 4%, siren 1% |
| alarm | 2-of-3 | 51 | 25.5% | 35.3% | 0.0% | 3.39 s | 0.00 (0) | - | siren 10% |
| baby_cry | 2-of-3 | 120 | 30.0% | 39.2% | 0.0% | 3.43 s | 0.00 (0) | - | scream 18% |
| siren | 2-of-3 | 141 | 65.2% | 66.0% | 0.0% | 2.89 s | 0.00 (0) | - | alarm 3% |
| shout_yell | 2-of-3 | 69 | 1.4% | 2.9% | 0.0% | 2.35 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-3 | 255 | 3.9% | 4.7% | 0.0% | 4.51 s | 0.00 (0) | - | gunshot 0%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 39.0% | 39.0% | 0.0% | 2.05 s | 0.00 (0) | - | gunshot 3% |
| dog_bark | 2-of-3 | 243 | 2.5% | 2.5% | 0.0% | 2.29 s | 0.00 (0) | Dog | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 8.2% | 76.1% | 1.2% | 1.63 s | 0.00 (0) | - | explosion 54%, fireworks 37%, glass_break 21% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 66.7% | 0.81 s | 0.15 (2) | Bang | glass_break 22%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 79.9% | 81.7% | 35.5% | 1.07 s | 0.00 (0) | - | explosion 14%, fire 1%, fireworks 1% |
| scream | 1-of-1 | 273 | 74.0% | 77.7% | 38.5% | 0.97 s | 0.15 (2) | - | siren 12%, shout_yell 8%, alarm 2% |
| alarm | 1-of-1 | 51 | 72.5% | 78.4% | 17.6% | 1.99 s | 0.00 (0) | Buzzer | siren 25%, scream 2% |
| baby_cry | 1-of-1 | 120 | 80.0% | 82.5% | 0.8% | 2.54 s | 0.00 (0) | - | scream 26%, siren 2%, explosion 1% |
| siren | 1-of-1 | 141 | 95.7% | 95.7% | 15.6% | 1.60 s | 0.81 (11) | - | alarm 16%, scream 2%, explosion 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 11.6% | 0.0% | 2.48 s | 0.07 (1) | - | scream 6%, baby_cry 1%, dog_bark 1% |
| fire | 1-of-1 | 255 | 34.5% | 58.8% | 1.6% | 2.57 s | 0.15 (2) | - | explosion 39%, fireworks 4%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 86.7% | 92.9% | 48.1% | 0.90 s | 0.00 (0) | - | explosion 64%, fire 7%, glass_break 5% |
| dog_bark | 1-of-1 | 243 | 81.5% | 83.1% | 37.4% | 1.05 s | 0.00 (0) | - | siren 2%, explosion 1%, scream 1% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 49.0% | 93.8% | 0.0% | 1.94 s | 0.00 (0) | - | fireworks 76%, explosion 69%, glass_break 25% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.73 s | 0.29 (4) | Bang | fireworks 72%, glass_break 28%, gunshot 22% |
| glass_break | 2-of-2 | 279 | 80.3% | 84.6% | 0.4% | 1.83 s | 0.00 (0) | - | explosion 29%, fireworks 5%, gunshot 1% |
| scream | 1-of-1 | 273 | 74.0% | 77.7% | 38.5% | 0.97 s | 0.15 (2) | - | shout_yell 16%, siren 7%, baby_cry 5% |
| alarm | 3-of-4 | 51 | 76.5% | 96.1% | 0.0% | 3.30 s | 0.00 (0) | Buzzer | siren 35%, explosion 2%, scream 2% |
| baby_cry | 2-of-3 | 120 | 86.7% | 88.3% | 0.0% | 3.02 s | 0.00 (0) | - | scream 26%, explosion 5%, shout_yell 1% |
| siren | 3-of-4 | 141 | 95.0% | 95.0% | 0.0% | 3.31 s | 0.22 (3) | - | alarm 15%, explosion 2%, scream 2% |
| shout_yell | 2-of-3 | 69 | 5.8% | 17.4% | 0.0% | 2.32 s | 0.07 (1) | - | scream 6%, explosion 3%, baby_cry 1% |
| fire | 2-of-3 | 255 | 32.5% | 74.5% | 0.0% | 3.49 s | 0.07 (1) | - | explosion 55%, fireworks 24%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 95.7% | 98.6% | 0.0% | 1.72 s | 0.00 (0) | - | explosion 72%, fire 8%, glass_break 5% |
| dog_bark | 1-of-1 | 243 | 81.5% | 82.7% | 37.4% | 1.05 s | 0.00 (0) | - | explosion 3%, siren 1%, scream 1% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 46.9% | 93.8% | 0.0% | 1.93 s | 0.00 (0) | - | fireworks 76%, explosion 69%, glass_break 25% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.73 s | 0.29 (4) | Bang | fireworks 72%, glass_break 28%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 80.3% | 84.6% | 0.4% | 1.83 s | 0.00 (0) | - | explosion 29%, fireworks 5%, gunshot 1% |
| scream | 2-of-3 | 273 | 68.9% | 72.2% | 0.0% | 1.83 s | 0.00 (0) | - | shout_yell 16%, baby_cry 5%, siren 4% |
| alarm | 2-of-3 | 51 | 64.7% | 80.4% | 0.0% | 2.87 s | 0.07 (1) | Buzzer | siren 24%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-3 | 120 | 86.7% | 88.3% | 0.0% | 3.02 s | 0.00 (0) | - | scream 25%, explosion 5%, shout_yell 1% |
| siren | 2-of-3 | 141 | 92.9% | 93.6% | 0.0% | 2.55 s | 0.15 (2) | - | alarm 8%, explosion 2% |
| shout_yell | 2-of-3 | 69 | 5.8% | 14.5% | 0.0% | 2.32 s | 0.07 (1) | - | explosion 3%, scream 3%, baby_cry 1% |
| fire | 2-of-3 | 255 | 32.5% | 74.5% | 0.0% | 3.49 s | 0.07 (1) | - | explosion 55%, fireworks 24%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 95.7% | 98.6% | 0.0% | 1.72 s | 0.00 (0) | - | explosion 72%, fire 8%, glass_break 5% |
| dog_bark | 2-of-3 | 243 | 89.7% | 90.1% | 0.0% | 1.88 s | 0.00 (0) | - | explosion 3%, scream 1%, siren 1% |

`,N=`# Branch A: labelled hazards from the AudioSet head (no context) — 3 s window

Protocol (same alert logic as the TUT Rare anomaly benchmark and \`context.alerts\`):
  * one detector per enabled hazard; score of a window = max sigmoid over the hazard's AudioSet classes
  * consecutive windows above a detector's threshold form one alert episode; the system alarm is the union
  * thresholds: per hazard, the lowest threshold whose episodes on the TUNE background streams stay within
    \`budget / n_hazards\` per hour (system budgets 3 / 6 / 12 per hour); fixed on test
  * optional classes (\`Hazard.audioset_optional\`) are added greedily when they raise the TUNE recall of
    that hazard at its budget; never chosen on test
  * an event is detected when an episode of the hazard's own detector STARTS in a window overlapping it
    (\`recall\`); \`recall_any\` accepts any detector; delay = end of that window - event onset
  * false alarms per hour on the TEST background streams (whole ASC clips / SINS minutes), overall and per
    scene, with episode counts and a Poisson 95 % upper bound (few hours per scene)
  * decision rules ("shots"): one-shot = a window above threshold alerts; N-shots k-of-n = at least k of the
    last n windows (of the same stream) are above threshold. Impulsive hazards may use one-shot or 2-of-2 (the
    two overlapping windows that contain a short event); continuous hazards choose among RULES["continuous"].
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept
    ("n-shots"), or a fixed rule per kind is used without tuning ("fixed", see fixed_rule).
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 0.5/h | 27.5% | 31.2% | 0.9 (3) | grocery_store 4.6 (21.9) | 63.7% | 99.6% | 0.431 |
| mn02 | asc_full | one-shot | 1/h | 27.5% | 31.2% | 0.9 (3) | grocery_store 4.6 (21.9) | 63.7% | 99.6% | 0.431 |
| mn02 | asc_full | one-shot | 3/h | 38.1% | 43.0% | 1.8 (6) | tram 13.8 (35.8) | 69.0% | 99.7% | 0.552 |
| mn02 | asc_full | one-shot | 6/h | 47.6% | 53.6% | 7.4 (24) | tram 32.3 (60.7) | 73.3% | 97.7% | 0.641 |
| mn02 | asc_full | one-shot | 12/h | 54.3% | 60.9% | 12.9 (42) | city_center 46.2 (78.3) | 76.1% | 96.3% | 0.694 |
| mn02 | asc_full | n-shots | 0.5/h | 33.2% | 37.3% | 2.8 (9) | city_center 9.2 (29.1) | 66.4% | 98.9% | 0.497 |
| mn02 | asc_full | n-shots | 1/h | 33.2% | 37.3% | 2.8 (9) | city_center 9.2 (29.1) | 66.4% | 98.9% | 0.497 |
| mn02 | asc_full | n-shots | 3/h | 42.5% | 48.2% | 4.6 (15) | tram 18.5 (42.2) | 70.9% | 98.5% | 0.594 |
| mn02 | asc_full | n-shots | 6/h | 49.3% | 55.8% | 11.1 (36) | city_center 50.8 (84.0) | 74.0% | 97.4% | 0.654 |
| mn02 | asc_full | n-shots | 12/h | 53.9% | 60.8% | 12.9 (42) | city_center 46.2 (78.3) | 75.8% | 95.8% | 0.690 |
| mn02 | asc_full | fixed | 0.5/h | 23.4% | 26.7% | 1.2 (4) | tram 9.2 (29.1) | 61.6% | 99.1% | 0.379 |
| mn02 | asc_full | fixed | 1/h | 23.4% | 26.7% | 1.2 (4) | tram 9.2 (29.1) | 61.6% | 99.1% | 0.379 |
| mn02 | asc_full | fixed | 3/h | 42.1% | 47.6% | 4.9 (16) | tram 18.5 (42.2) | 70.7% | 98.5% | 0.590 |
| mn02 | asc_full | fixed | 6/h | 46.7% | 52.6% | 10.5 (34) | city_center 50.8 (84.0) | 72.7% | 97.3% | 0.631 |
| mn02 | asc_full | fixed | 12/h | 51.1% | 58.0% | 14.8 (48) | city_center 60.0 (95.4) | 74.5% | 96.0% | 0.667 |
| mn02 | sins_8k | one-shot | 0.5/h | 81.3% | 89.9% | 0.7 (10) | home 0.7 (1.2) | 90.6% | 100.0% | 0.897 |
| mn02 | sins_8k | one-shot | 1/h | 81.5% | 90.3% | 1.3 (17) | home 1.3 (1.9) | 90.7% | 99.9% | 0.898 |
| mn02 | sins_8k | one-shot | 3/h | 84.6% | 92.6% | 3.0 (41) | home 3.0 (3.9) | 92.1% | 99.6% | 0.915 |
| mn02 | sins_8k | one-shot | 6/h | 88.6% | 94.6% | 6.1 (83) | home 6.1 (7.3) | 93.7% | 98.6% | 0.934 |
| mn02 | sins_8k | one-shot | 12/h | 90.5% | 95.6% | 9.2 (125) | home 9.2 (10.7) | 93.8% | 97.0% | 0.936 |
| mn02 | sins_8k | n-shots | 0.5/h | 81.7% | 89.9% | 0.9 (12) | home 0.9 (1.4) | 90.8% | 99.9% | 0.899 |
| mn02 | sins_8k | n-shots | 1/h | 83.6% | 90.8% | 2.5 (34) | home 2.5 (3.3) | 91.5% | 99.3% | 0.908 |
| mn02 | sins_8k | n-shots | 3/h | 85.9% | 93.0% | 4.3 (58) | home 4.3 (5.3) | 92.6% | 99.3% | 0.921 |
| mn02 | sins_8k | n-shots | 6/h | 89.1% | 94.7% | 5.9 (80) | home 5.9 (7.1) | 93.7% | 98.1% | 0.934 |
| mn02 | sins_8k | n-shots | 12/h | 90.8% | 95.7% | 8.8 (120) | home 8.8 (10.3) | 94.0% | 97.0% | 0.938 |
| mn02 | sins_8k | fixed | 0.5/h | 78.5% | 85.7% | 1.0 (13) | home 1.0 (1.5) | 89.2% | 99.9% | 0.880 |
| mn02 | sins_8k | fixed | 1/h | 80.7% | 88.3% | 1.7 (23) | home 1.7 (2.4) | 90.3% | 99.9% | 0.892 |
| mn02 | sins_8k | fixed | 3/h | 83.9% | 90.3% | 3.8 (52) | home 3.8 (4.8) | 91.6% | 99.2% | 0.909 |
| mn02 | sins_8k | fixed | 6/h | 87.4% | 92.6% | 6.3 (86) | home 6.3 (7.6) | 92.8% | 98.1% | 0.924 |
| mn02 | sins_8k | fixed | 12/h | 88.8% | 94.1% | 10.1 (137) | home 10.1 (11.6) | 93.0% | 97.0% | 0.927 |
| mn04 | asc_full | one-shot | 0.5/h | 35.6% | 38.9% | 0.0 (0) | beach 0.0 (13.8) | 67.8% | 99.9% | 0.525 |
| mn04 | asc_full | one-shot | 1/h | 35.6% | 38.9% | 0.0 (0) | beach 0.0 (13.8) | 67.8% | 99.9% | 0.525 |
| mn04 | asc_full | one-shot | 3/h | 50.0% | 54.8% | 1.8 (6) | beach 4.6 (21.9) | 74.9% | 99.5% | 0.666 |
| mn04 | asc_full | one-shot | 6/h | 55.5% | 60.5% | 4.3 (14) | city_center 13.8 (35.8) | 77.3% | 98.6% | 0.710 |
| mn04 | asc_full | one-shot | 12/h | 61.0% | 66.4% | 10.8 (35) | bus 36.9 (66.6) | 79.7% | 97.2% | 0.750 |
| mn04 | asc_full | n-shots | 0.5/h | 39.0% | 42.6% | 0.6 (2) | bus 4.6 (21.9) | 69.5% | 99.9% | 0.561 |
| mn04 | asc_full | n-shots | 1/h | 39.0% | 42.6% | 0.6 (2) | bus 4.6 (21.9) | 69.5% | 99.9% | 0.561 |
| mn04 | asc_full | n-shots | 3/h | 51.7% | 55.9% | 4.0 (13) | bus 23.1 (48.5) | 75.7% | 99.5% | 0.681 |
| mn04 | asc_full | n-shots | 6/h | 55.2% | 59.7% | 5.5 (18) | bus 18.5 (42.2) | 77.2% | 98.4% | 0.707 |
| mn04 | asc_full | n-shots | 12/h | 61.0% | 66.5% | 12.3 (40) | bus 55.4 (89.7) | 79.5% | 96.8% | 0.749 |
| mn04 | asc_full | fixed | 0.5/h | 29.9% | 32.8% | 0.6 (2) | bus 4.6 (21.9) | 64.9% | 99.8% | 0.460 |
| mn04 | asc_full | fixed | 1/h | 29.9% | 32.8% | 0.6 (2) | bus 4.6 (21.9) | 64.9% | 99.8% | 0.460 |
| mn04 | asc_full | fixed | 3/h | 48.2% | 51.5% | 2.2 (7) | city_center 9.2 (29.1) | 73.8% | 99.0% | 0.648 |
| mn04 | asc_full | fixed | 6/h | 51.2% | 54.7% | 4.0 (13) | bus 9.2 (29.1) | 75.2% | 98.3% | 0.673 |
| mn04 | asc_full | fixed | 12/h | 55.2% | 60.0% | 8.9 (29) | bus 23.1 (48.5) | 77.0% | 97.9% | 0.706 |
| mn04 | sins_8k | one-shot | 0.5/h | 63.5% | 75.6% | 0.9 (12) | home 0.9 (1.4) | 81.7% | 99.9% | 0.777 |
| mn04 | sins_8k | one-shot | 1/h | 63.6% | 75.7% | 0.9 (12) | home 0.9 (1.4) | 81.8% | 99.9% | 0.777 |
| mn04 | sins_8k | one-shot | 3/h | 73.7% | 85.8% | 1.7 (23) | home 1.7 (2.4) | 86.6% | 99.4% | 0.846 |
| mn04 | sins_8k | one-shot | 6/h | 77.2% | 89.6% | 3.5 (47) | home 3.5 (4.4) | 88.1% | 98.6% | 0.866 |
| mn04 | sins_8k | one-shot | 12/h | 83.1% | 93.0% | 9.3 (126) | home 9.3 (10.8) | 90.3% | 97.0% | 0.895 |
| mn04 | sins_8k | n-shots | 0.5/h | 64.9% | 75.9% | 1.3 (17) | home 1.3 (1.9) | 82.4% | 99.8% | 0.786 |
| mn04 | sins_8k | n-shots | 1/h | 66.5% | 77.1% | 1.2 (16) | home 1.2 (1.8) | 83.2% | 99.8% | 0.798 |
| mn04 | sins_8k | n-shots | 3/h | 75.8% | 86.0% | 1.5 (21) | home 1.5 (2.2) | 87.7% | 99.5% | 0.860 |
| mn04 | sins_8k | n-shots | 6/h | 79.5% | 89.5% | 3.8 (51) | home 3.8 (4.7) | 89.4% | 99.1% | 0.882 |
| mn04 | sins_8k | n-shots | 12/h | 84.2% | 92.8% | 7.9 (107) | home 7.9 (9.3) | 91.2% | 97.9% | 0.905 |
| mn04 | sins_8k | fixed | 0.5/h | 60.6% | 71.2% | 1.0 (13) | home 1.0 (1.5) | 80.3% | 99.8% | 0.754 |
| mn04 | sins_8k | fixed | 1/h | 67.2% | 76.8% | 1.8 (24) | home 1.8 (2.5) | 83.5% | 99.8% | 0.803 |
| mn04 | sins_8k | fixed | 3/h | 73.7% | 83.1% | 2.4 (32) | home 2.4 (3.2) | 86.7% | 99.5% | 0.847 |
| mn04 | sins_8k | fixed | 6/h | 76.5% | 86.2% | 4.7 (64) | home 4.7 (5.8) | 87.7% | 98.6% | 0.861 |
| mn04 | sins_8k | fixed | 12/h | 82.0% | 90.2% | 8.9 (121) | home 8.9 (10.4) | 89.7% | 97.0% | 0.889 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 24.4% | 28.1% | 1.5 (5) | tram 9.2 (29.1) | 62.1% | 98.7% | 0.392 |
| mn02-int8 | asc_full | one-shot | 1/h | 24.4% | 28.1% | 1.5 (5) | tram 9.2 (29.1) | 62.1% | 98.7% | 0.392 |
| mn02-int8 | asc_full | one-shot | 3/h | 37.2% | 42.4% | 1.8 (6) | tram 9.2 (29.1) | 68.3% | 98.5% | 0.540 |
| mn02-int8 | asc_full | one-shot | 6/h | 43.7% | 49.8% | 4.3 (14) | tram 18.5 (42.2) | 71.4% | 98.0% | 0.605 |
| mn02-int8 | asc_full | one-shot | 12/h | 52.8% | 59.5% | 10.2 (33) | library 23.1 (48.5) | 75.6% | 96.9% | 0.684 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 33.2% | 37.1% | 1.2 (4) | bus 4.6 (21.9) | 66.4% | 99.1% | 0.497 |
| mn02-int8 | asc_full | n-shots | 1/h | 33.2% | 37.1% | 1.2 (4) | bus 4.6 (21.9) | 66.4% | 99.1% | 0.497 |
| mn02-int8 | asc_full | n-shots | 3/h | 39.3% | 44.3% | 2.2 (7) | library 9.2 (29.1) | 69.5% | 99.3% | 0.563 |
| mn02-int8 | asc_full | n-shots | 6/h | 45.0% | 50.8% | 4.9 (16) | bus 18.5 (42.2) | 72.1% | 98.2% | 0.617 |
| mn02-int8 | asc_full | n-shots | 12/h | 53.3% | 59.5% | 11.1 (36) | bus 27.7 (54.7) | 75.7% | 96.5% | 0.686 |
| mn02-int8 | asc_full | fixed | 0.5/h | 22.6% | 25.7% | 0.0 (0) | beach 0.0 (13.8) | 61.3% | 99.5% | 0.368 |
| mn02-int8 | asc_full | fixed | 1/h | 22.6% | 25.7% | 0.0 (0) | beach 0.0 (13.8) | 61.3% | 99.5% | 0.368 |
| mn02-int8 | asc_full | fixed | 3/h | 37.5% | 41.9% | 1.5 (5) | library 9.2 (29.1) | 68.6% | 99.3% | 0.545 |
| mn02-int8 | asc_full | fixed | 6/h | 43.8% | 49.2% | 5.2 (17) | cafe/restaurant 13.8 (35.8) | 71.6% | 98.5% | 0.607 |
| mn02-int8 | asc_full | fixed | 12/h | 48.7% | 55.4% | 10.2 (33) | tram 27.7 (54.7) | 73.6% | 96.9% | 0.648 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 77.4% | 86.0% | 0.5 (7) | home 0.5 (1.0) | 88.7% | 100.0% | 0.873 |
| mn02-int8 | sins_8k | one-shot | 1/h | 80.1% | 87.7% | 1.2 (16) | home 1.2 (1.8) | 90.0% | 99.9% | 0.889 |
| mn02-int8 | sins_8k | one-shot | 3/h | 85.3% | 91.4% | 2.9 (40) | home 2.9 (3.8) | 92.5% | 99.6% | 0.919 |
| mn02-int8 | sins_8k | one-shot | 6/h | 87.9% | 93.3% | 4.2 (57) | home 4.2 (5.2) | 93.5% | 99.1% | 0.931 |
| mn02-int8 | sins_8k | one-shot | 12/h | 90.1% | 95.8% | 8.8 (119) | home 8.8 (10.2) | 94.2% | 98.2% | 0.940 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 79.8% | 87.9% | 0.8 (11) | home 0.8 (1.3) | 89.9% | 100.0% | 0.887 |
| mn02-int8 | sins_8k | n-shots | 1/h | 82.4% | 89.6% | 1.3 (18) | home 1.3 (2.0) | 91.2% | 99.9% | 0.903 |
| mn02-int8 | sins_8k | n-shots | 3/h | 85.5% | 92.0% | 3.1 (42) | home 3.1 (4.0) | 92.6% | 99.5% | 0.920 |
| mn02-int8 | sins_8k | n-shots | 6/h | 88.6% | 93.8% | 5.0 (68) | home 5.0 (6.1) | 93.8% | 99.0% | 0.935 |
| mn02-int8 | sins_8k | n-shots | 12/h | 90.5% | 96.1% | 7.8 (106) | home 7.8 (9.2) | 94.4% | 98.2% | 0.942 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 76.8% | 84.0% | 0.5 (7) | home 0.5 (1.0) | 88.4% | 100.0% | 0.869 |
| mn02-int8 | sins_8k | fixed | 1/h | 79.7% | 86.3% | 1.0 (13) | home 1.0 (1.5) | 89.8% | 99.9% | 0.886 |
| mn02-int8 | sins_8k | fixed | 3/h | 83.2% | 89.3% | 2.0 (27) | home 2.0 (2.7) | 91.4% | 99.6% | 0.907 |
| mn02-int8 | sins_8k | fixed | 6/h | 86.3% | 91.9% | 4.1 (56) | home 4.1 (5.2) | 92.8% | 99.2% | 0.923 |
| mn02-int8 | sins_8k | fixed | 12/h | 88.6% | 93.6% | 7.2 (98) | home 7.2 (8.5) | 93.5% | 98.1% | 0.931 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 30.0% | 32.8% | 0.6 (2) | city_center 4.6 (21.9) | 65.0% | 99.8% | 0.461 |
| mn04-int8 | asc_full | one-shot | 1/h | 30.0% | 32.8% | 0.6 (2) | city_center 4.6 (21.9) | 65.0% | 99.8% | 0.461 |
| mn04-int8 | asc_full | one-shot | 3/h | 42.8% | 46.8% | 1.2 (4) | city_center 9.2 (29.1) | 71.3% | 99.4% | 0.599 |
| mn04-int8 | asc_full | one-shot | 6/h | 50.7% | 55.6% | 4.3 (14) | city_center 18.5 (42.2) | 74.9% | 98.3% | 0.669 |
| mn04-int8 | asc_full | one-shot | 12/h | 56.3% | 62.6% | 7.7 (25) | bus 36.9 (66.6) | 77.2% | 96.8% | 0.712 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 32.7% | 35.5% | 0.9 (3) | bus 4.6 (21.9) | 66.2% | 99.2% | 0.492 |
| mn04-int8 | asc_full | n-shots | 1/h | 32.7% | 35.5% | 0.9 (3) | bus 4.6 (21.9) | 66.2% | 99.2% | 0.492 |
| mn04-int8 | asc_full | n-shots | 3/h | 45.5% | 50.2% | 2.8 (9) | bus 13.8 (35.8) | 72.6% | 99.3% | 0.624 |
| mn04-int8 | asc_full | n-shots | 6/h | 52.1% | 57.7% | 6.5 (21) | bus 27.7 (54.7) | 75.6% | 98.5% | 0.681 |
| mn04-int8 | asc_full | n-shots | 12/h | 56.2% | 62.4% | 8.9 (29) | bus 27.7 (54.7) | 77.2% | 96.8% | 0.711 |
| mn04-int8 | asc_full | fixed | 0.5/h | 27.8% | 29.5% | 0.9 (3) | city_center 9.2 (29.1) | 63.8% | 99.4% | 0.434 |
| mn04-int8 | asc_full | fixed | 1/h | 27.8% | 29.5% | 0.9 (3) | city_center 9.2 (29.1) | 63.8% | 99.4% | 0.434 |
| mn04-int8 | asc_full | fixed | 3/h | 43.3% | 46.6% | 1.8 (6) | city_center 13.8 (35.8) | 71.5% | 99.4% | 0.603 |
| mn04-int8 | asc_full | fixed | 6/h | 48.6% | 53.1% | 4.0 (13) | bus 18.5 (42.2) | 73.9% | 98.6% | 0.651 |
| mn04-int8 | asc_full | fixed | 12/h | 51.8% | 57.2% | 8.6 (28) | bus 27.7 (54.7) | 75.2% | 97.4% | 0.676 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 70.8% | 81.2% | 0.8 (11) | home 0.8 (1.3) | 85.3% | 99.8% | 0.828 |
| mn04-int8 | sins_8k | one-shot | 1/h | 72.6% | 82.5% | 1.0 (14) | home 1.0 (1.6) | 86.2% | 99.7% | 0.840 |
| mn04-int8 | sins_8k | one-shot | 3/h | 79.1% | 89.0% | 2.7 (37) | home 2.7 (3.6) | 89.1% | 98.8% | 0.879 |
| mn04-int8 | sins_8k | one-shot | 6/h | 82.1% | 91.5% | 4.3 (58) | home 4.3 (5.3) | 90.3% | 98.2% | 0.894 |
| mn04-int8 | sins_8k | one-shot | 12/h | 86.1% | 94.0% | 7.8 (106) | home 7.8 (9.2) | 91.8% | 97.2% | 0.913 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 72.1% | 82.9% | 1.3 (18) | home 1.3 (2.0) | 86.0% | 99.7% | 0.837 |
| mn04-int8 | sins_8k | n-shots | 1/h | 74.0% | 84.1% | 1.9 (26) | home 1.9 (2.7) | 86.9% | 99.6% | 0.849 |
| mn04-int8 | sins_8k | n-shots | 3/h | 79.6% | 89.3% | 2.5 (34) | home 2.5 (3.3) | 89.6% | 99.4% | 0.884 |
| mn04-int8 | sins_8k | n-shots | 6/h | 83.1% | 90.9% | 4.9 (67) | home 4.9 (6.0) | 91.0% | 98.7% | 0.902 |
| mn04-int8 | sins_8k | n-shots | 12/h | 87.2% | 94.2% | 8.4 (114) | home 8.4 (9.8) | 92.7% | 98.0% | 0.923 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 66.5% | 77.5% | 0.9 (12) | home 0.9 (1.4) | 83.2% | 99.8% | 0.798 |
| mn04-int8 | sins_8k | fixed | 1/h | 72.2% | 83.3% | 1.3 (18) | home 1.3 (2.0) | 86.0% | 99.6% | 0.837 |
| mn04-int8 | sins_8k | fixed | 3/h | 77.5% | 86.3% | 2.7 (36) | home 2.7 (3.5) | 88.5% | 99.3% | 0.870 |
| mn04-int8 | sins_8k | fixed | 6/h | 81.4% | 88.7% | 4.6 (62) | home 4.6 (5.6) | 90.2% | 98.9% | 0.893 |
| mn04-int8 | sins_8k | fixed | 12/h | 85.4% | 91.8% | 7.1 (97) | home 7.1 (8.5) | 92.1% | 98.5% | 0.915 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 27.5% / 0.9 | 33.2% / 2.8 | 23.4% / 1.2 |
| mn02 | asc_full | 1/h | 27.5% / 0.9 | 33.2% / 2.8 | 23.4% / 1.2 |
| mn02 | asc_full | 3/h | 38.1% / 1.8 | 42.5% / 4.6 | 42.1% / 4.9 |
| mn02 | asc_full | 6/h | 47.6% / 7.4 | 49.3% / 11.1 | 46.7% / 10.5 |
| mn02 | asc_full | 12/h | 54.3% / 12.9 | 53.9% / 12.9 | 51.1% / 14.8 |
| mn02 | sins_8k | 0.5/h | 81.3% / 0.7 | 81.7% / 0.9 | 78.5% / 1.0 |
| mn02 | sins_8k | 1/h | 81.5% / 1.3 | 83.6% / 2.5 | 80.7% / 1.7 |
| mn02 | sins_8k | 3/h | 84.6% / 3.0 | 85.9% / 4.3 | 83.9% / 3.8 |
| mn02 | sins_8k | 6/h | 88.6% / 6.1 | 89.1% / 5.9 | 87.4% / 6.3 |
| mn02 | sins_8k | 12/h | 90.5% / 9.2 | 90.8% / 8.8 | 88.8% / 10.1 |
| mn02-int8 | asc_full | 0.5/h | 24.4% / 1.5 | 33.2% / 1.2 | 22.6% / 0.0 |
| mn02-int8 | asc_full | 1/h | 24.4% / 1.5 | 33.2% / 1.2 | 22.6% / 0.0 |
| mn02-int8 | asc_full | 3/h | 37.2% / 1.8 | 39.3% / 2.2 | 37.5% / 1.5 |
| mn02-int8 | asc_full | 6/h | 43.7% / 4.3 | 45.0% / 4.9 | 43.8% / 5.2 |
| mn02-int8 | asc_full | 12/h | 52.8% / 10.2 | 53.3% / 11.1 | 48.7% / 10.2 |
| mn02-int8 | sins_8k | 0.5/h | 77.4% / 0.5 | 79.8% / 0.8 | 76.8% / 0.5 |
| mn02-int8 | sins_8k | 1/h | 80.1% / 1.2 | 82.4% / 1.3 | 79.7% / 1.0 |
| mn02-int8 | sins_8k | 3/h | 85.3% / 2.9 | 85.5% / 3.1 | 83.2% / 2.0 |
| mn02-int8 | sins_8k | 6/h | 87.9% / 4.2 | 88.6% / 5.0 | 86.3% / 4.1 |
| mn02-int8 | sins_8k | 12/h | 90.1% / 8.8 | 90.5% / 7.8 | 88.6% / 7.2 |
| mn04 | asc_full | 0.5/h | 35.6% / 0.0 | 39.0% / 0.6 | 29.9% / 0.6 |
| mn04 | asc_full | 1/h | 35.6% / 0.0 | 39.0% / 0.6 | 29.9% / 0.6 |
| mn04 | asc_full | 3/h | 50.0% / 1.8 | 51.7% / 4.0 | 48.2% / 2.2 |
| mn04 | asc_full | 6/h | 55.5% / 4.3 | 55.2% / 5.5 | 51.2% / 4.0 |
| mn04 | asc_full | 12/h | 61.0% / 10.8 | 61.0% / 12.3 | 55.2% / 8.9 |
| mn04 | sins_8k | 0.5/h | 63.5% / 0.9 | 64.9% / 1.3 | 60.6% / 1.0 |
| mn04 | sins_8k | 1/h | 63.6% / 0.9 | 66.5% / 1.2 | 67.2% / 1.8 |
| mn04 | sins_8k | 3/h | 73.7% / 1.7 | 75.8% / 1.5 | 73.7% / 2.4 |
| mn04 | sins_8k | 6/h | 77.2% / 3.5 | 79.5% / 3.8 | 76.5% / 4.7 |
| mn04 | sins_8k | 12/h | 83.1% / 9.3 | 84.2% / 7.9 | 82.0% / 8.9 |
| mn04-int8 | asc_full | 0.5/h | 30.0% / 0.6 | 32.7% / 0.9 | 27.8% / 0.9 |
| mn04-int8 | asc_full | 1/h | 30.0% / 0.6 | 32.7% / 0.9 | 27.8% / 0.9 |
| mn04-int8 | asc_full | 3/h | 42.8% / 1.2 | 45.5% / 2.8 | 43.3% / 1.8 |
| mn04-int8 | asc_full | 6/h | 50.7% / 4.3 | 52.1% / 6.5 | 48.6% / 4.0 |
| mn04-int8 | asc_full | 12/h | 56.3% / 7.7 | 56.2% / 8.9 | 51.8% / 8.6 |
| mn04-int8 | sins_8k | 0.5/h | 70.8% / 0.8 | 72.1% / 1.3 | 66.5% / 0.9 |
| mn04-int8 | sins_8k | 1/h | 72.6% / 1.0 | 74.0% / 1.9 | 72.2% / 1.3 |
| mn04-int8 | sins_8k | 3/h | 79.1% / 2.7 | 79.6% / 2.5 | 77.5% / 2.7 |
| mn04-int8 | sins_8k | 6/h | 82.1% / 4.3 | 83.1% / 4.9 | 81.4% / 4.6 |
| mn04-int8 | sins_8k | 12/h | 86.1% / 7.8 | 87.2% / 8.4 | 85.4% / 7.1 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 35.8% | 46.5% | 8.2% | 1.56 s | 0.31 (1) | - | fireworks 23%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 33.0% | 33.7% | 7.9% | 1.51 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 25.6% | 30.8% | 4.8% | 1.86 s | 0.00 (0) | - | siren 8%, shout_yell 1% |
| alarm | 1-of-1 | 51 | 13.7% | 31.4% | 0.0% | 2.55 s | 0.00 (0) | Buzzer | siren 18% |
| baby_cry | 1-of-1 | 120 | 30.8% | 35.0% | 0.0% | 3.47 s | 0.00 (0) | - | scream 15%, shout_yell 1% |
| siren | 1-of-1 | 141 | 70.9% | 70.9% | 2.8% | 2.23 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 1.2% | 3.1% | 0.0% | 3.48 s | 0.00 (0) | - | fireworks 2%, gunshot 1% |
| fireworks | 1-of-1 | 210 | 49.0% | 50.5% | 11.0% | 1.97 s | 0.62 (2) | - | gunshot 7%, explosion 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 9.9% | 9.9% | 0.8% | 2.26 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 35.0% | 44.0% | 0.0% | 2.73 s | 0.31 (1) | - | fireworks 23%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 2-of-3 | 279 | 31.5% | 32.6% | 0.0% | 2.74 s | 0.31 (1) | - | gunshot 1%, fireworks 0% |
| scream | 2-of-3 | 273 | 28.2% | 32.6% | 0.0% | 2.80 s | 0.31 (1) | - | siren 5%, shout_yell 1% |
| alarm | 3-of-4 | 51 | 29.4% | 41.2% | 0.0% | 5.27 s | 0.00 (0) | Buzzer | siren 14% |
| baby_cry | 2-of-2 | 120 | 14.2% | 27.5% | 0.0% | 4.89 s | 0.00 (0) | - | scream 22%, shout_yell 1% |
| siren | 3-of-4 | 141 | 66.7% | 66.7% | 0.0% | 4.86 s | 0.62 (2) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 3-of-4 | 255 | 4.7% | 7.5% | 0.0% | 6.20 s | 0.62 (2) | - | fireworks 2%, gunshot 1% |
| fireworks | 1-of-1 | 210 | 49.0% | 51.9% | 11.0% | 1.97 s | 0.62 (2) | - | gunshot 9%, fire 1%, explosion 0% |
| dog_bark | 3-of-4 | 243 | 58.0% | 58.0% | 0.0% | 4.48 s | 0.00 (0) | - | fire 0% |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 34.6% | 37.0% | 0.0% | 2.72 s | 0.31 (1) | - | fireworks 9%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 2-of-2 | 279 | 31.2% | 32.3% | 0.0% | 2.75 s | 0.31 (1) | - | gunshot 1% |
| scream | 2-of-2 | 273 | 28.2% | 33.0% | 0.0% | 2.80 s | 0.31 (1) | - | siren 5%, shout_yell 2% |
| alarm | 2-of-2 | 51 | 7.8% | 23.5% | 0.0% | 5.16 s | 0.00 (0) | Buzzer | siren 16% |
| baby_cry | 2-of-2 | 120 | 14.2% | 27.5% | 0.0% | 4.89 s | 0.00 (0) | - | scream 22% |
| siren | 2-of-2 | 141 | 63.1% | 63.1% | 0.0% | 3.53 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 1.6% | 2.7% | 0.0% | 5.22 s | 0.00 (0) | - | gunshot 1% |
| fireworks | 2-of-2 | 210 | 33.3% | 38.1% | 0.0% | 3.31 s | 0.31 (1) | - | gunshot 8%, fire 0% |
| dog_bark | 2-of-2 | 243 | 5.3% | 5.3% | 0.0% | 3.27 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.4% | 98.4% | 23.0% | 1.42 s | 0.00 (0) | Cap gun | fireworks 96%, explosion 66%, glass_break 24% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 66.7% | 0.73 s | 0.00 (0) | - | fireworks 100%, gunshot 44%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 88.9% | 92.1% | 28.7% | 1.34 s | 0.00 (0) | - | fireworks 18%, gunshot 12%, explosion 5% |
| scream | 1-of-1 | 273 | 81.7% | 86.4% | 25.3% | 1.34 s | 0.15 (2) | - | baby_cry 25%, siren 25%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 49.0% | 76.5% | 2.0% | 1.83 s | 0.00 (0) | Alarm, Buzzer | siren 39%, dog_bark 10%, fireworks 8% |
| baby_cry | 1-of-1 | 120 | 97.5% | 98.3% | 5.0% | 2.21 s | 0.07 (1) | - | scream 33%, dog_bark 5%, siren 2% |
| siren | 1-of-1 | 141 | 98.6% | 98.6% | 12.8% | 1.87 s | 0.52 (7) | - | alarm 20%, dog_bark 6%, scream 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 20.3% | 0.0% | nan s | 0.07 (1) | - | baby_cry 10%, scream 3%, fireworks 3% |
| fire | 1-of-1 | 255 | 65.1% | 85.9% | 2.7% | 2.29 s | 0.22 (3) | - | fireworks 65%, explosion 47%, gunshot 8% |
| fireworks | 1-of-1 | 210 | 99.5% | 99.5% | 41.4% | 1.13 s | 0.29 (4) | - | explosion 85%, gunshot 23%, fire 20% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.7% | 21.8% | 1.48 s | 0.07 (1) | - | explosion 1%, scream 1%, siren 1% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 73.3% | 97.9% | 0.0% | 2.57 s | 0.00 (0) | Cap gun | fireworks 96%, explosion 66%, glass_break 24% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 66.7% | 0.73 s | 0.00 (0) | - | fireworks 100%, gunshot 50%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 88.9% | 91.8% | 28.7% | 1.34 s | 0.00 (0) | - | fireworks 18%, gunshot 11%, explosion 5% |
| scream | 1-of-1 | 273 | 81.7% | 85.0% | 25.3% | 1.34 s | 0.15 (2) | - | siren 25%, baby_cry 21%, shout_yell 18% |
| alarm | 3-of-4 | 51 | 72.5% | 84.3% | 0.0% | 4.83 s | 0.81 (11) | Alarm, Buzzer | siren 39%, dog_bark 10%, fireworks 8% |
| baby_cry | 2-of-2 | 120 | 98.3% | 99.2% | 0.0% | 3.43 s | 0.07 (1) | - | scream 33%, dog_bark 5%, siren 2% |
| siren | 1-of-1 | 141 | 98.6% | 98.6% | 12.8% | 1.87 s | 0.52 (7) | - | alarm 43%, dog_bark 6%, scream 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 18.8% | 0.0% | 2.85 s | 0.29 (4) | - | baby_cry 9%, scream 3%, fireworks 3% |
| fire | 2-of-3 | 255 | 74.5% | 90.2% | 0.0% | 3.45 s | 0.52 (7) | - | fireworks 65%, explosion 47%, gunshot 9% |
| fireworks | 1-of-1 | 210 | 99.5% | 99.5% | 41.4% | 1.13 s | 0.29 (4) | - | explosion 85%, fire 35%, gunshot 32% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.7% | 21.8% | 1.48 s | 0.07 (1) | - | explosion 1%, scream 1%, siren 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 73.3% | 96.7% | 0.0% | 2.57 s | 0.00 (0) | Cap gun | fireworks 93%, explosion 66%, glass_break 17% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 2.23 s | 0.07 (1) | - | fireworks 78%, gunshot 50%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 78.9% | 82.1% | 0.0% | 2.53 s | 0.00 (0) | - | gunshot 11%, fireworks 9%, explosion 4% |
| scream | 2-of-2 | 273 | 76.2% | 82.1% | 0.0% | 2.61 s | 0.07 (1) | - | siren 22%, baby_cry 21%, shout_yell 18% |
| alarm | 2-of-2 | 51 | 47.1% | 74.5% | 0.0% | 3.36 s | 0.22 (3) | Alarm, Buzzer | siren 45%, fireworks 10%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 98.3% | 98.3% | 0.0% | 3.43 s | 0.07 (1) | - | scream 30%, dog_bark 6%, siren 1% |
| siren | 2-of-2 | 141 | 97.9% | 97.9% | 0.0% | 3.24 s | 0.22 (3) | - | alarm 17%, dog_bark 4%, fireworks 3% |
| shout_yell | 2-of-2 | 69 | 1.4% | 14.5% | 0.0% | 2.85 s | 0.29 (4) | - | scream 9%, baby_cry 9% |
| fire | 2-of-2 | 255 | 73.3% | 88.6% | 0.0% | 3.44 s | 0.52 (7) | - | fireworks 58%, explosion 49%, gunshot 9% |
| fireworks | 2-of-2 | 210 | 99.0% | 99.5% | 0.0% | 2.59 s | 0.15 (2) | - | explosion 86%, fire 34%, gunshot 32% |
| dog_bark | 2-of-2 | 243 | 96.3% | 96.3% | 0.0% | 2.79 s | 0.15 (2) | - | explosion 0%, fireworks 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 41.2% | 49.8% | 10.7% | 1.57 s | 0.00 (0) | - | fireworks 13%, glass_break 2%, fire 0% |
| explosion | 1-of-1 | 18 | 0.0% | 38.9% | 0.0% | nan s | 0.00 (0) | - | gunshot 22%, glass_break 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 63.4% | 64.9% | 20.1% | 1.39 s | 0.00 (0) | - | gunshot 4%, fireworks 0% |
| scream | 1-of-1 | 273 | 33.3% | 34.4% | 4.4% | 1.78 s | 0.00 (0) | - | shout_yell 3%, baby_cry 3% |
| alarm | 1-of-1 | 51 | 15.7% | 25.5% | 0.0% | 2.27 s | 0.00 (0) | - | siren 12% |
| baby_cry | 1-of-1 | 120 | 66.7% | 70.0% | 0.8% | 2.93 s | 0.00 (0) | - | scream 14% |
| siren | 1-of-1 | 141 | 65.2% | 66.0% | 0.7% | 2.92 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 1-of-1 | 69 | 4.3% | 7.2% | 0.0% | 3.55 s | 0.00 (0) | - | scream 3%, dog_bark 1% |
| fire | 1-of-1 | 255 | 5.1% | 9.0% | 0.0% | 3.18 s | 0.00 (0) | - | gunshot 2%, glass_break 2%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 41.4% | 44.3% | 9.0% | 1.88 s | 0.00 (0) | - | gunshot 5%, glass_break 1%, explosion 0% |
| dog_bark | 1-of-1 | 243 | 10.7% | 10.7% | 1.6% | 2.06 s | 0.00 (0) | - | - |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 41.2% | 53.9% | 10.7% | 1.57 s | 0.00 (0) | - | fireworks 25%, glass_break 2%, fire 0% |
| explosion | 2-of-2 | 18 | 11.1% | 44.4% | 0.0% | 2.59 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 63.4% | 65.2% | 20.1% | 1.39 s | 0.00 (0) | - | gunshot 4%, fireworks 0% |
| scream | 1-of-1 | 273 | 33.3% | 34.1% | 4.4% | 1.78 s | 0.00 (0) | - | shout_yell 3% |
| alarm | 2-of-2 | 51 | 21.6% | 31.4% | 0.0% | 3.78 s | 0.00 (0) | - | siren 12% |
| baby_cry | 2-of-2 | 120 | 49.2% | 54.2% | 0.0% | 3.97 s | 0.00 (0) | - | scream 14% |
| siren | 3-of-4 | 141 | 63.8% | 64.5% | 0.0% | 4.86 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 5.8% | 0.0% | 3.55 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.1% | 8.2% | 0.0% | 3.18 s | 0.00 (0) | - | gunshot 2%, glass_break 2%, fireworks 1% |
| fireworks | 2-of-2 | 210 | 48.1% | 49.5% | 0.0% | 3.03 s | 0.62 (2) | - | gunshot 5%, glass_break 1%, explosion 0% |
| dog_bark | 3-of-4 | 243 | 39.1% | 39.1% | 0.0% | 4.60 s | 0.00 (0) | - | - |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 34.6% | 47.3% | 0.0% | 2.70 s | 0.00 (0) | - | fireworks 25%, glass_break 1% |
| explosion | 2-of-2 | 18 | 11.1% | 38.9% | 0.0% | 2.59 s | 0.00 (0) | - | fireworks 17%, gunshot 11%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 49.1% | 49.8% | 0.0% | 2.63 s | 0.00 (0) | - | gunshot 2%, fireworks 0% |
| scream | 2-of-2 | 273 | 20.5% | 21.2% | 0.0% | 2.82 s | 0.00 (0) | - | shout_yell 2% |
| alarm | 2-of-2 | 51 | 21.6% | 31.4% | 0.0% | 3.78 s | 0.00 (0) | - | siren 10% |
| baby_cry | 2-of-2 | 120 | 49.2% | 51.7% | 0.0% | 3.97 s | 0.00 (0) | - | scream 4% |
| siren | 2-of-2 | 141 | 70.2% | 70.9% | 0.0% | 3.51 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 2.9% | 0.0% | 6.85 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 1.6% | 3.5% | 0.0% | 4.56 s | 0.00 (0) | - | fireworks 1%, gunshot 1%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 48.1% | 48.6% | 0.0% | 3.03 s | 0.62 (2) | - | gunshot 2%, explosion 0%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 5.8% | 5.8% | 0.0% | 3.09 s | 0.00 (0) | - | - |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 12.8% | 69.1% | 3.7% | 1.54 s | 0.00 (0) | - | fireworks 55%, explosion 26%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.00 (0) | - | fireworks 44% |
| glass_break | 1-of-1 | 279 | 62.4% | 65.2% | 9.0% | 1.87 s | 0.00 (0) | Glass, Chink, clink | fireworks 4%, explosion 2%, fire 1% |
| scream | 1-of-1 | 273 | 71.4% | 74.0% | 17.6% | 1.47 s | 0.00 (0) | - | shout_yell 21%, baby_cry 1%, alarm 1% |
| alarm | 1-of-1 | 51 | 80.4% | 84.3% | 2.0% | 2.35 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 1-of-1 | 120 | 69.2% | 70.0% | 0.0% | 3.19 s | 0.00 (0) | - | scream 15% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 7.8% | 2.24 s | 0.22 (3) | - | alarm 21%, scream 1%, fire 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 4.80 s | 0.15 (2) | - | scream 3%, baby_cry 3%, dog_bark 1% |
| fire | 1-of-1 | 255 | 39.2% | 65.5% | 0.0% | 3.06 s | 0.44 (6) | - | explosion 33%, fireworks 22%, siren 1% |
| fireworks | 1-of-1 | 210 | 95.7% | 96.2% | 33.3% | 1.25 s | 0.00 (0) | - | explosion 45%, fire 5%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 21.4% | 1.49 s | 0.07 (1) | - | explosion 0%, scream 0%, shout_yell 0% |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 32.9% | 75.3% | 0.0% | 2.85 s | 0.00 (0) | - | fireworks 55%, explosion 26%, glass_break 1% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.00 (0) | - | fireworks 44% |
| glass_break | 2-of-2 | 279 | 59.9% | 63.4% | 0.0% | 2.74 s | 0.66 (9) | Glass, Chink, clink | fireworks 4%, explosion 2%, gunshot 1% |
| scream | 2-of-3 | 273 | 73.3% | 75.5% | 0.0% | 2.68 s | 0.00 (0) | - | shout_yell 21%, baby_cry 6%, siren 1% |
| alarm | 3-of-4 | 51 | 92.2% | 94.1% | 0.0% | 5.07 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 2-of-2 | 120 | 81.7% | 81.7% | 0.0% | 3.74 s | 0.00 (0) | - | scream 12% |
| siren | 2-of-2 | 141 | 92.9% | 92.9% | 0.0% | 3.35 s | 0.15 (2) | - | alarm 33% |
| shout_yell | 1-of-1 | 69 | 2.9% | 11.6% | 0.0% | 4.80 s | 0.15 (2) | - | scream 6%, baby_cry 3%, dog_bark 1% |
| fire | 3-of-4 | 255 | 33.3% | 62.4% | 0.0% | 5.30 s | 0.15 (2) | - | explosion 33%, fireworks 22%, siren 1% |
| fireworks | 1-of-1 | 210 | 95.7% | 97.1% | 33.3% | 1.25 s | 0.00 (0) | - | explosion 45%, gunshot 4%, fire 1% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 21.4% | 1.49 s | 0.07 (1) | - | explosion 0%, shout_yell 0% |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 32.9% | 76.1% | 0.0% | 2.85 s | 0.00 (0) | - | fireworks 53%, explosion 28%, glass_break 1% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 2.26 s | 0.29 (4) | - | fireworks 33% |
| glass_break | 2-of-2 | 279 | 59.9% | 62.4% | 0.0% | 2.74 s | 0.66 (9) | Glass, Chink, clink | fireworks 2%, explosion 1%, gunshot 1% |
| scream | 2-of-2 | 273 | 72.5% | 75.1% | 0.0% | 2.67 s | 0.00 (0) | - | shout_yell 13%, baby_cry 6%, alarm 2% |
| alarm | 2-of-2 | 51 | 84.3% | 92.2% | 0.0% | 3.74 s | 0.00 (0) | Alarm | siren 24%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 81.7% | 81.7% | 0.0% | 3.74 s | 0.00 (0) | - | scream 12% |
| siren | 2-of-2 | 141 | 92.9% | 93.6% | 0.0% | 3.35 s | 0.15 (2) | - | alarm 18%, explosion 1%, fire 1% |
| shout_yell | 2-of-2 | 69 | 2.9% | 11.6% | 0.0% | 6.85 s | 0.15 (2) | - | scream 6%, baby_cry 3% |
| fire | 2-of-2 | 255 | 41.6% | 62.0% | 0.0% | 3.90 s | 0.37 (5) | - | explosion 29%, fireworks 13%, siren 1% |
| fireworks | 2-of-2 | 210 | 94.8% | 95.2% | 0.0% | 2.66 s | 0.15 (2) | - | explosion 59%, fire 4%, gunshot 4% |
| dog_bark | 2-of-2 | 243 | 97.1% | 97.1% | 0.0% | 2.85 s | 0.07 (1) | - | - |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 50.2% | 11.5% | 1.55 s | 0.62 (2) | - | fireworks 21%, glass_break 2%, explosion 1% |
| explosion | 1-of-1 | 18 | 5.6% | 16.7% | 0.0% | 1.96 s | 0.00 (0) | - | gunshot 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 28.7% | 30.5% | 5.0% | 1.64 s | 0.31 (1) | - | gunshot 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 22.3% | 24.5% | 3.7% | 1.91 s | 0.00 (0) | - | siren 2%, shout_yell 1%, baby_cry 0% |
| alarm | 1-of-1 | 51 | 3.9% | 11.8% | 0.0% | 2.11 s | 0.00 (0) | - | siren 8% |
| baby_cry | 1-of-1 | 120 | 25.0% | 33.3% | 0.0% | 3.31 s | 0.00 (0) | - | scream 18%, shout_yell 1% |
| siren | 1-of-1 | 141 | 50.4% | 50.4% | 0.0% | 3.23 s | 0.00 (0) | - | alarm 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 1%, baby_cry 1% |
| fire | 1-of-1 | 255 | 3.9% | 6.7% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 2%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 41.0% | 48.1% | 11.0% | 1.70 s | 0.62 (2) | - | gunshot 15%, explosion 2%, glass_break 0% |
| dog_bark | 1-of-1 | 243 | 7.4% | 8.2% | 0.0% | 2.22 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 51.0% | 11.5% | 1.55 s | 0.62 (2) | - | fireworks 26%, explosion 1%, glass_break 1% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 2.78 s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 35.5% | 37.3% | 0.0% | 2.75 s | 0.00 (0) | - | gunshot 3% |
| scream | 2-of-3 | 273 | 24.9% | 28.2% | 0.0% | 2.84 s | 0.00 (0) | - | siren 4%, shout_yell 1%, baby_cry 0% |
| alarm | 3-of-4 | 51 | 21.6% | 35.3% | 0.0% | 5.26 s | 0.00 (0) | - | siren 12%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 20.0% | 30.0% | 0.0% | 4.81 s | 0.00 (0) | - | scream 17%, shout_yell 1% |
| siren | 3-of-4 | 141 | 63.1% | 63.1% | 0.0% | 4.92 s | 0.62 (2) | - | alarm 8% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 3.9% | 6.3% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 2%, fireworks 1% |
| fireworks | 2-of-3 | 210 | 48.6% | 53.8% | 0.0% | 3.17 s | 0.00 (0) | - | gunshot 15%, explosion 1%, glass_break 1% |
| dog_bark | 3-of-4 | 243 | 49.8% | 50.2% | 0.0% | 4.54 s | 0.00 (0) | - | gunshot 1% |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 28.8% | 38.3% | 0.0% | 2.77 s | 0.00 (0) | - | fireworks 22%, explosion 1%, glass_break 1% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 2.78 s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 35.5% | 35.8% | 0.0% | 2.75 s | 0.00 (0) | - | gunshot 0% |
| scream | 2-of-2 | 273 | 24.5% | 25.6% | 0.0% | 2.84 s | 0.00 (0) | - | shout_yell 2%, siren 1%, baby_cry 0% |
| alarm | 2-of-2 | 51 | 2.0% | 9.8% | 0.0% | 3.46 s | 0.00 (0) | - | siren 8% |
| baby_cry | 2-of-2 | 120 | 20.0% | 30.0% | 0.0% | 4.81 s | 0.00 (0) | - | scream 16%, shout_yell 1% |
| siren | 2-of-2 | 141 | 39.7% | 39.7% | 0.0% | 4.26 s | 0.00 (0) | - | - |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 0.8% | 2.7% | 0.0% | 6.34 s | 0.00 (0) | - | fireworks 1%, gunshot 1% |
| fireworks | 2-of-2 | 210 | 47.6% | 50.0% | 0.0% | 3.14 s | 0.00 (0) | - | gunshot 7%, explosion 1%, glass_break 1% |
| dog_bark | 2-of-2 | 243 | 4.1% | 4.1% | 0.0% | 3.09 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 66.3% | 93.0% | 22.2% | 1.42 s | 0.00 (0) | - | fireworks 80%, explosion 46%, glass_break 37% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.07 (1) | - | fireworks 56%, gunshot 44%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 90.7% | 91.8% | 32.3% | 1.26 s | 0.00 (0) | - | gunshot 7%, fireworks 6%, alarm 3% |
| scream | 1-of-1 | 273 | 88.6% | 91.2% | 28.6% | 1.30 s | 0.15 (2) | - | baby_cry 28%, shout_yell 21%, siren 20% |
| alarm | 1-of-1 | 51 | 60.8% | 84.3% | 3.9% | 2.01 s | 0.66 (9) | Alarm, Buzzer, Beep, bleep | siren 33%, dog_bark 12%, fireworks 2% |
| baby_cry | 1-of-1 | 120 | 96.7% | 97.5% | 7.5% | 2.05 s | 0.00 (0) | - | scream 39%, dog_bark 9%, siren 2% |
| siren | 1-of-1 | 141 | 97.9% | 97.9% | 11.3% | 2.03 s | 0.22 (3) | - | alarm 27%, scream 9%, dog_bark 8% |
| shout_yell | 1-of-1 | 69 | 1.4% | 18.8% | 0.0% | 1.35 s | 0.00 (0) | - | scream 12%, baby_cry 12%, dog_bark 4% |
| fire | 1-of-1 | 255 | 49.4% | 66.7% | 1.6% | 2.69 s | 0.00 (0) | - | explosion 22%, fireworks 19%, gunshot 7% |
| fireworks | 1-of-1 | 210 | 97.1% | 97.6% | 33.3% | 1.29 s | 0.00 (0) | - | explosion 58%, gunshot 24%, glass_break 23% |
| dog_bark | 1-of-1 | 243 | 95.9% | 96.3% | 24.7% | 1.44 s | 0.07 (1) | - | siren 2%, scream 1%, alarm 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 69.5% | 96.7% | 0.0% | 2.51 s | 0.00 (0) | - | fireworks 88%, explosion 46%, glass_break 37% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.07 (1) | - | fireworks 67%, gunshot 44%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 90.7% | 92.8% | 32.3% | 1.26 s | 0.00 (0) | - | gunshot 7%, fireworks 7%, fire 3% |
| scream | 1-of-1 | 273 | 88.6% | 91.6% | 28.6% | 1.30 s | 0.15 (2) | - | shout_yell 32%, baby_cry 27%, siren 15% |
| alarm | 1-of-1 | 51 | 60.8% | 84.3% | 3.9% | 2.01 s | 0.66 (9) | Alarm, Buzzer, Beep, bleep | siren 39%, dog_bark 12%, fireworks 4% |
| baby_cry | 2-of-2 | 120 | 96.7% | 97.5% | 0.0% | 3.28 s | 0.00 (0) | - | scream 39%, dog_bark 9%, alarm 1% |
| siren | 2-of-3 | 141 | 95.0% | 95.0% | 0.0% | 3.38 s | 0.07 (1) | - | alarm 27%, scream 9%, dog_bark 8% |
| shout_yell | 2-of-3 | 69 | 2.9% | 17.4% | 0.0% | 3.01 s | 0.15 (2) | - | scream 12%, baby_cry 10%, dog_bark 4% |
| fire | 2-of-3 | 255 | 64.7% | 76.5% | 0.0% | 3.54 s | 0.29 (4) | - | fireworks 25%, explosion 22%, gunshot 7% |
| fireworks | 2-of-3 | 210 | 97.6% | 98.6% | 0.0% | 2.59 s | 0.00 (0) | - | explosion 58%, fire 37%, gunshot 30% |
| dog_bark | 1-of-1 | 243 | 95.9% | 96.3% | 24.7% | 1.44 s | 0.07 (1) | - | scream 1%, alarm 0%, siren 0% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 69.1% | 94.2% | 0.0% | 2.51 s | 0.00 (0) | - | fireworks 86%, explosion 41%, glass_break 21% |
| explosion | 2-of-2 | 18 | 94.4% | 94.4% | 0.0% | 2.23 s | 0.00 (0) | - | fireworks 61%, gunshot 44%, glass_break 17% |
| glass_break | 2-of-2 | 279 | 77.1% | 79.2% | 0.0% | 2.52 s | 0.00 (0) | - | fireworks 7%, gunshot 6%, fire 3% |
| scream | 2-of-2 | 273 | 85.7% | 89.0% | 0.0% | 2.62 s | 0.15 (2) | - | shout_yell 31%, baby_cry 27%, siren 14% |
| alarm | 2-of-2 | 51 | 52.9% | 78.4% | 0.0% | 3.33 s | 0.22 (3) | Alarm, Buzzer, Beep, bleep | siren 39%, dog_bark 10%, fireworks 4% |
| baby_cry | 2-of-2 | 120 | 96.7% | 99.2% | 0.0% | 3.28 s | 0.00 (0) | - | scream 42%, dog_bark 10%, siren 1% |
| siren | 2-of-2 | 141 | 95.0% | 95.7% | 0.0% | 3.38 s | 0.07 (1) | - | alarm 20%, dog_bark 9%, scream 3% |
| shout_yell | 2-of-2 | 69 | 2.9% | 15.9% | 0.0% | 3.01 s | 0.15 (2) | - | baby_cry 10%, scream 7% |
| fire | 2-of-2 | 255 | 62.7% | 72.2% | 0.0% | 3.50 s | 0.29 (4) | - | fireworks 24%, explosion 17%, gunshot 7% |
| fireworks | 2-of-2 | 210 | 97.6% | 98.1% | 0.0% | 2.59 s | 0.00 (0) | - | explosion 50%, fire 35%, gunshot 29% |
| dog_bark | 2-of-2 | 243 | 97.5% | 97.5% | 0.0% | 2.79 s | 0.22 (3) | - | scream 0%, siren 0% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 40.3% | 48.6% | 13.2% | 1.50 s | 0.31 (1) | - | fireworks 18%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 27.8% | 0.0% | nan s | 0.00 (0) | - | gunshot 22%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 51.6% | 53.8% | 15.8% | 1.42 s | 0.00 (0) | - | gunshot 4%, explosion 0% |
| scream | 1-of-1 | 273 | 32.2% | 33.0% | 4.0% | 1.85 s | 0.00 (0) | - | shout_yell 5%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 9.8% | 13.7% | 0.0% | 5.28 s | 0.00 (0) | - | siren 4% |
| baby_cry | 1-of-1 | 120 | 52.5% | 55.8% | 0.0% | 3.17 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 43.3% | 44.7% | 0.0% | 3.15 s | 0.00 (0) | - | alarm 1%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 4.3% | 0.0% | 5.20 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.1% | 7.5% | 0.0% | 3.60 s | 0.31 (1) | - | gunshot 1%, fireworks 1%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 35.7% | 38.1% | 8.1% | 1.86 s | 0.00 (0) | - | gunshot 5%, glass_break 1%, explosion 1% |
| dog_bark | 1-of-1 | 243 | 8.6% | 9.1% | 0.8% | 2.25 s | 0.00 (0) | - | scream 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 41.6% | 47.7% | 0.0% | 2.45 s | 0.31 (1) | - | fireworks 18%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 51.6% | 53.0% | 15.8% | 1.42 s | 0.00 (0) | - | gunshot 3%, explosion 0%, siren 0% |
| scream | 1-of-1 | 273 | 32.2% | 34.4% | 4.0% | 1.85 s | 0.00 (0) | - | shout_yell 5%, siren 1%, baby_cry 0% |
| alarm | 2-of-2 | 51 | 27.5% | 45.1% | 0.0% | 3.79 s | 0.00 (0) | - | siren 18% |
| baby_cry | 2-of-2 | 120 | 53.3% | 56.7% | 0.0% | 3.89 s | 0.00 (0) | - | scream 12% |
| siren | 3-of-4 | 141 | 70.9% | 70.9% | 0.0% | 4.78 s | 0.31 (1) | - | alarm 4%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 4.3% | 0.0% | 5.20 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.1% | 6.7% | 0.0% | 3.60 s | 0.31 (1) | - | fireworks 1%, gunshot 0%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 35.7% | 38.6% | 8.1% | 1.86 s | 0.00 (0) | - | gunshot 6%, glass_break 1%, explosion 1% |
| dog_bark | 1-of-1 | 243 | 8.6% | 9.1% | 0.8% | 2.25 s | 0.00 (0) | - | scream 0% |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 41.6% | 46.5% | 0.0% | 2.45 s | 0.31 (1) | - | fireworks 21%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 27.8% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 11%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 48.0% | 48.7% | 0.0% | 2.50 s | 0.00 (0) | - | gunshot 3% |
| scream | 2-of-2 | 273 | 15.8% | 16.5% | 0.0% | 2.83 s | 0.00 (0) | - | shout_yell 1%, baby_cry 0% |
| alarm | 2-of-2 | 51 | 27.5% | 31.4% | 0.0% | 3.79 s | 0.00 (0) | - | siren 4% |
| baby_cry | 2-of-2 | 120 | 53.3% | 53.3% | 0.0% | 3.89 s | 0.00 (0) | - | scream 1% |
| siren | 2-of-2 | 141 | 51.8% | 53.9% | 0.0% | 3.82 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 3.1% | 4.7% | 0.0% | 5.64 s | 0.62 (2) | - | fireworks 1%, gunshot 0%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 39.0% | 40.5% | 0.0% | 2.98 s | 0.00 (0) | - | gunshot 5%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 3.7% | 3.7% | 0.0% | 3.64 s | 0.00 (0) | - | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 45.7% | 87.7% | 11.5% | 1.60 s | 0.00 (0) | - | fireworks 67%, explosion 41%, glass_break 12% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 61.1% | 0.76 s | 0.22 (3) | - | fireworks 39%, glass_break 22%, gunshot 11% |
| glass_break | 1-of-1 | 279 | 79.9% | 83.5% | 16.8% | 1.61 s | 0.00 (0) | - | gunshot 5%, fireworks 5%, explosion 3% |
| scream | 1-of-1 | 273 | 70.3% | 74.4% | 15.8% | 1.55 s | 0.00 (0) | - | shout_yell 25%, alarm 2%, baby_cry 2% |
| alarm | 1-of-1 | 51 | 90.2% | 94.1% | 3.9% | 2.18 s | 0.00 (0) | Alarm | siren 24%, dog_bark 4% |
| baby_cry | 1-of-1 | 120 | 65.8% | 67.5% | 0.0% | 3.39 s | 0.00 (0) | - | scream 14%, dog_bark 1% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 5.7% | 2.40 s | 0.07 (1) | - | alarm 25%, explosion 3%, scream 1% |
| shout_yell | 1-of-1 | 69 | 7.2% | 10.1% | 0.0% | 3.24 s | 0.07 (1) | - | dog_bark 4%, scream 1% |
| fire | 1-of-1 | 255 | 53.3% | 76.5% | 0.4% | 2.56 s | 0.52 (7) | - | explosion 42%, fireworks 17%, glass_break 4% |
| fireworks | 1-of-1 | 210 | 96.7% | 97.1% | 35.2% | 1.23 s | 0.00 (0) | - | explosion 59%, fire 14%, gunshot 6% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 20.6% | 1.50 s | 0.15 (2) | - | explosion 1%, scream 0%, alarm 0% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 45.7% | 88.5% | 11.5% | 1.60 s | 0.00 (0) | - | fireworks 67%, explosion 41%, glass_break 17% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 61.1% | 0.76 s | 0.22 (3) | - | fireworks 39%, glass_break 28%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 78.5% | 82.4% | 0.0% | 2.58 s | 0.15 (2) | - | gunshot 5%, fireworks 5%, explosion 3% |
| scream | 2-of-3 | 273 | 74.4% | 77.3% | 0.0% | 2.67 s | 0.07 (1) | - | shout_yell 40%, baby_cry 5%, alarm 2% |
| alarm | 3-of-4 | 51 | 90.2% | 94.1% | 0.0% | 5.09 s | 0.00 (0) | Alarm | siren 33%, dog_bark 4% |
| baby_cry | 2-of-2 | 120 | 76.7% | 77.5% | 0.0% | 3.76 s | 0.00 (0) | - | scream 19%, shout_yell 2%, dog_bark 1% |
| siren | 3-of-4 | 141 | 92.9% | 92.9% | 0.0% | 4.72 s | 0.37 (5) | - | alarm 37%, explosion 3%, scream 1% |
| shout_yell | 2-of-3 | 69 | 15.9% | 26.1% | 0.0% | 3.79 s | 0.44 (6) | - | scream 9%, dog_bark 4%, baby_cry 3% |
| fire | 1-of-1 | 255 | 53.3% | 76.5% | 0.4% | 2.56 s | 0.52 (7) | - | explosion 42%, fireworks 17%, gunshot 2% |
| fireworks | 1-of-1 | 210 | 96.7% | 97.1% | 35.2% | 1.23 s | 0.00 (0) | - | explosion 59%, fire 14%, glass_break 6% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 20.6% | 1.50 s | 0.15 (2) | - | explosion 1%, siren 1%, scream 0% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 39.1% | 88.9% | 0.0% | 2.71 s | 0.00 (0) | - | fireworks 77%, explosion 28%, glass_break 17% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 2.26 s | 0.07 (1) | - | fireworks 72%, glass_break 28% |
| glass_break | 2-of-2 | 279 | 78.5% | 79.9% | 0.0% | 2.58 s | 0.15 (2) | - | fireworks 4%, gunshot 1%, explosion 1% |
| scream | 2-of-2 | 273 | 73.6% | 78.4% | 0.0% | 2.67 s | 0.07 (1) | - | shout_yell 39%, baby_cry 5%, siren 5% |
| alarm | 2-of-2 | 51 | 80.4% | 88.2% | 0.0% | 3.54 s | 0.00 (0) | Alarm | siren 25%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 76.7% | 77.5% | 0.0% | 3.76 s | 0.00 (0) | - | scream 19%, shout_yell 2%, dog_bark 1% |
| siren | 2-of-2 | 141 | 96.5% | 96.5% | 0.0% | 3.48 s | 0.15 (2) | - | alarm 19%, explosion 1%, scream 1% |
| shout_yell | 2-of-2 | 69 | 15.9% | 26.1% | 0.0% | 3.79 s | 0.29 (4) | - | scream 9%, baby_cry 3%, dog_bark 1% |
| fire | 2-of-2 | 255 | 47.1% | 71.0% | 0.0% | 3.79 s | 0.37 (5) | - | explosion 28%, fireworks 28%, glass_break 2% |
| fireworks | 2-of-2 | 210 | 98.1% | 98.1% | 0.0% | 2.61 s | 0.07 (1) | - | explosion 53%, fire 13%, glass_break 6% |
| dog_bark | 2-of-2 | 243 | 96.3% | 96.3% | 0.0% | 2.87 s | 0.15 (2) | - | scream 0% |

`,P=`# Branch A: labelled hazards from the AudioSet head (no context) — 4 s window

Protocol (same alert logic as the TUT Rare anomaly benchmark and \`context.alerts\`):
  * one detector per enabled hazard; score of a window = max sigmoid over the hazard's AudioSet classes
  * consecutive windows above a detector's threshold form one alert episode; the system alarm is the union
  * thresholds: per hazard, the lowest threshold whose episodes on the TUNE background streams stay within
    \`budget / n_hazards\` per hour (system budgets 3 / 6 / 12 per hour); fixed on test
  * optional classes (\`Hazard.audioset_optional\`) are added greedily when they raise the TUNE recall of
    that hazard at its budget; never chosen on test
  * an event is detected when an episode of the hazard's own detector STARTS in a window overlapping it
    (\`recall\`); \`recall_any\` accepts any detector; delay = end of that window - event onset
  * false alarms per hour on the TEST background streams (whole ASC clips / SINS minutes), overall and per
    scene, with episode counts and a Poisson 95 % upper bound (few hours per scene)
  * decision rules ("shots"): one-shot = a window above threshold alerts; N-shots k-of-n = at least k of the
    last n windows (of the same stream) are above threshold. Impulsive hazards may use one-shot or 2-of-2 (the
    two overlapping windows that contain a short event); continuous hazards choose among RULES["continuous"].
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept
    ("n-shots"), or a fixed rule per kind is used without tuning ("fixed", see fixed_rule).
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 0.5/h | 28.4% | 32.2% | 1.2 (4) | train 9.2 (29.1) | 64.1% | 99.4% | 0.442 |
| mn02 | asc_full | one-shot | 1/h | 28.4% | 32.2% | 1.2 (4) | train 9.2 (29.1) | 64.1% | 99.4% | 0.442 |
| mn02 | asc_full | one-shot | 3/h | 40.5% | 44.9% | 4.0 (13) | city_center 23.1 (48.5) | 69.9% | 98.5% | 0.574 |
| mn02 | asc_full | one-shot | 6/h | 48.5% | 54.3% | 6.8 (22) | city_center 27.7 (54.7) | 73.5% | 97.1% | 0.647 |
| mn02 | asc_full | one-shot | 12/h | 53.4% | 60.4% | 10.8 (35) | city_center 32.3 (60.7) | 75.6% | 95.9% | 0.686 |
| mn02 | asc_full | n-shots | 0.5/h | 27.6% | 31.7% | 1.5 (5) | tram 13.8 (35.8) | 63.7% | 99.1% | 0.432 |
| mn02 | asc_full | n-shots | 1/h | 27.6% | 31.7% | 1.5 (5) | tram 13.8 (35.8) | 63.7% | 99.1% | 0.432 |
| mn02 | asc_full | n-shots | 3/h | 40.8% | 45.3% | 4.9 (16) | city_center 23.1 (48.5) | 70.0% | 98.1% | 0.576 |
| mn02 | asc_full | n-shots | 6/h | 48.1% | 53.8% | 9.8 (32) | city_center 50.8 (84.0) | 73.2% | 96.6% | 0.642 |
| mn02 | asc_full | n-shots | 12/h | 52.9% | 59.8% | 15.1 (49) | city_center 60.0 (95.4) | 75.3% | 95.8% | 0.682 |
| mn02 | asc_full | fixed | 0.5/h | 25.3% | 28.9% | 2.2 (7) | home 18.5 (42.2) | 62.6% | 99.4% | 0.403 |
| mn02 | asc_full | fixed | 1/h | 25.3% | 28.9% | 2.2 (7) | home 18.5 (42.2) | 62.6% | 99.4% | 0.403 |
| mn02 | asc_full | fixed | 3/h | 38.7% | 42.9% | 5.2 (17) | city_center 18.5 (42.2) | 69.0% | 97.9% | 0.555 |
| mn02 | asc_full | fixed | 6/h | 42.8% | 47.7% | 9.8 (32) | city_center 50.8 (84.0) | 70.7% | 96.9% | 0.594 |
| mn02 | asc_full | fixed | 12/h | 48.4% | 54.5% | 15.1 (49) | city_center 60.0 (95.4) | 73.2% | 96.1% | 0.644 |
| mn02 | sins_8k | one-shot | 0.5/h | 80.2% | 89.8% | 1.4 (19) | home 1.4 (2.1) | 90.0% | 99.6% | 0.889 |
| mn02 | sins_8k | one-shot | 1/h | 80.3% | 89.9% | 1.6 (22) | home 1.6 (2.3) | 90.0% | 99.6% | 0.889 |
| mn02 | sins_8k | one-shot | 3/h | 85.2% | 92.5% | 3.3 (45) | home 3.3 (4.2) | 92.2% | 99.1% | 0.916 |
| mn02 | sins_8k | one-shot | 6/h | 89.1% | 94.8% | 6.0 (82) | home 6.0 (7.3) | 94.0% | 98.7% | 0.937 |
| mn02 | sins_8k | one-shot | 12/h | 90.7% | 95.9% | 9.9 (135) | home 9.9 (11.5) | 94.0% | 97.0% | 0.938 |
| mn02 | sins_8k | n-shots | 0.5/h | 79.7% | 89.2% | 1.3 (18) | home 1.3 (2.0) | 89.7% | 99.6% | 0.885 |
| mn02 | sins_8k | n-shots | 1/h | 81.2% | 90.2% | 1.8 (24) | home 1.8 (2.5) | 90.4% | 99.4% | 0.894 |
| mn02 | sins_8k | n-shots | 3/h | 85.6% | 92.6% | 3.8 (52) | home 3.8 (4.8) | 92.4% | 99.0% | 0.918 |
| mn02 | sins_8k | n-shots | 6/h | 89.0% | 94.7% | 5.8 (79) | home 5.8 (7.0) | 93.9% | 98.7% | 0.936 |
| mn02 | sins_8k | n-shots | 12/h | 90.6% | 95.6% | 10.1 (137) | home 10.1 (11.6) | 93.9% | 97.0% | 0.937 |
| mn02 | sins_8k | fixed | 0.5/h | 73.3% | 82.0% | 0.8 (11) | home 0.8 (1.3) | 86.6% | 99.9% | 0.845 |
| mn02 | sins_8k | fixed | 1/h | 76.9% | 84.9% | 1.8 (25) | home 1.8 (2.6) | 88.2% | 99.4% | 0.867 |
| mn02 | sins_8k | fixed | 3/h | 81.1% | 87.5% | 3.5 (48) | home 3.5 (4.5) | 90.0% | 98.6% | 0.890 |
| mn02 | sins_8k | fixed | 6/h | 84.3% | 89.6% | 6.2 (84) | home 6.2 (7.4) | 91.2% | 97.8% | 0.906 |
| mn02 | sins_8k | fixed | 12/h | 85.5% | 90.5% | 10.8 (146) | home 10.8 (12.3) | 91.4% | 96.9% | 0.909 |
| mn04 | asc_full | one-shot | 0.5/h | 36.8% | 40.4% | 0.3 (1) | city_center 4.6 (21.9) | 68.3% | 99.6% | 0.537 |
| mn04 | asc_full | one-shot | 1/h | 36.8% | 40.4% | 0.3 (1) | city_center 4.6 (21.9) | 68.3% | 99.6% | 0.537 |
| mn04 | asc_full | one-shot | 3/h | 47.3% | 51.1% | 0.6 (2) | city_center 4.6 (21.9) | 73.5% | 99.3% | 0.641 |
| mn04 | asc_full | one-shot | 6/h | 54.0% | 59.3% | 3.4 (11) | bus 18.5 (42.2) | 76.6% | 98.4% | 0.698 |
| mn04 | asc_full | one-shot | 12/h | 59.8% | 65.2% | 8.0 (26) | bus 32.3 (60.7) | 79.1% | 97.5% | 0.741 |
| mn04 | asc_full | n-shots | 0.5/h | 35.5% | 39.4% | 0.3 (1) | city_center 4.6 (21.9) | 67.7% | 99.6% | 0.524 |
| mn04 | asc_full | n-shots | 1/h | 35.5% | 39.4% | 0.3 (1) | city_center 4.6 (21.9) | 67.7% | 99.6% | 0.524 |
| mn04 | asc_full | n-shots | 3/h | 47.9% | 51.8% | 0.6 (2) | city_center 4.6 (21.9) | 73.8% | 99.1% | 0.646 |
| mn04 | asc_full | n-shots | 6/h | 53.5% | 58.3% | 3.7 (12) | bus 23.1 (48.5) | 76.3% | 98.4% | 0.693 |
| mn04 | asc_full | n-shots | 12/h | 59.1% | 64.5% | 8.0 (26) | bus 36.9 (66.6) | 78.9% | 97.7% | 0.737 |
| mn04 | asc_full | fixed | 0.5/h | 30.0% | 32.5% | 0.6 (2) | bus 4.6 (21.9) | 65.0% | 99.7% | 0.461 |
| mn04 | asc_full | fixed | 1/h | 30.0% | 32.5% | 0.6 (2) | bus 4.6 (21.9) | 65.0% | 99.7% | 0.461 |
| mn04 | asc_full | fixed | 3/h | 40.9% | 43.7% | 0.9 (3) | bus 9.2 (29.1) | 70.3% | 99.2% | 0.579 |
| mn04 | asc_full | fixed | 6/h | 49.1% | 53.1% | 4.0 (13) | bus 23.1 (48.5) | 74.2% | 98.8% | 0.656 |
| mn04 | asc_full | fixed | 12/h | 52.4% | 56.9% | 7.7 (25) | bus 23.1 (48.5) | 75.7% | 98.0% | 0.683 |
| mn04 | sins_8k | one-shot | 0.5/h | 61.9% | 75.1% | 0.5 (7) | home 0.5 (1.0) | 80.9% | 99.9% | 0.764 |
| mn04 | sins_8k | one-shot | 1/h | 62.8% | 76.1% | 0.5 (7) | home 0.5 (1.0) | 81.4% | 99.9% | 0.771 |
| mn04 | sins_8k | one-shot | 3/h | 72.0% | 84.7% | 1.5 (21) | home 1.5 (2.2) | 85.8% | 99.3% | 0.835 |
| mn04 | sins_8k | one-shot | 6/h | 77.7% | 88.6% | 3.2 (44) | home 3.2 (4.2) | 88.4% | 98.9% | 0.870 |
| mn04 | sins_8k | one-shot | 12/h | 81.4% | 92.0% | 8.3 (113) | home 8.3 (9.7) | 89.4% | 97.0% | 0.885 |
| mn04 | sins_8k | n-shots | 0.5/h | 62.3% | 75.8% | 0.5 (7) | home 0.5 (1.0) | 81.1% | 99.9% | 0.767 |
| mn04 | sins_8k | n-shots | 1/h | 64.8% | 78.0% | 0.5 (7) | home 0.5 (1.0) | 82.4% | 99.9% | 0.786 |
| mn04 | sins_8k | n-shots | 3/h | 72.2% | 85.3% | 1.7 (23) | home 1.7 (2.4) | 85.9% | 99.3% | 0.836 |
| mn04 | sins_8k | n-shots | 6/h | 77.4% | 88.3% | 3.6 (49) | home 3.6 (4.6) | 88.2% | 98.7% | 0.868 |
| mn04 | sins_8k | n-shots | 12/h | 81.7% | 91.6% | 8.7 (118) | home 8.7 (10.1) | 89.7% | 97.2% | 0.888 |
| mn04 | sins_8k | fixed | 0.5/h | 54.1% | 65.0% | 0.5 (7) | home 0.5 (1.0) | 77.0% | 99.9% | 0.702 |
| mn04 | sins_8k | fixed | 1/h | 61.4% | 73.7% | 1.7 (23) | home 1.7 (2.4) | 80.5% | 99.5% | 0.759 |
| mn04 | sins_8k | fixed | 3/h | 66.1% | 78.7% | 2.5 (34) | home 2.5 (3.3) | 82.8% | 99.1% | 0.793 |
| mn04 | sins_8k | fixed | 6/h | 70.8% | 82.1% | 4.5 (61) | home 4.5 (5.6) | 84.9% | 98.5% | 0.824 |
| mn04 | sins_8k | fixed | 12/h | 76.7% | 85.2% | 9.4 (127) | home 9.4 (10.8) | 87.3% | 97.3% | 0.857 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 25.2% | 28.8% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.5% | 99.2% | 0.402 |
| mn02-int8 | asc_full | one-shot | 1/h | 25.2% | 28.8% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.5% | 99.2% | 0.402 |
| mn02-int8 | asc_full | one-shot | 3/h | 35.6% | 40.3% | 1.5 (5) | grocery_store 4.6 (21.9) | 67.5% | 98.4% | 0.523 |
| mn02-int8 | asc_full | one-shot | 6/h | 45.9% | 52.3% | 4.9 (16) | tram 18.5 (42.2) | 72.5% | 98.0% | 0.625 |
| mn02-int8 | asc_full | one-shot | 12/h | 51.1% | 57.9% | 8.0 (26) | home 23.1 (48.5) | 74.6% | 96.5% | 0.668 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 25.1% | 29.2% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.4% | 99.2% | 0.400 |
| mn02-int8 | asc_full | n-shots | 1/h | 25.1% | 29.2% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.4% | 99.2% | 0.400 |
| mn02-int8 | asc_full | n-shots | 3/h | 37.3% | 42.1% | 3.1 (10) | tram 13.8 (35.8) | 68.3% | 98.3% | 0.541 |
| mn02-int8 | asc_full | n-shots | 6/h | 45.7% | 51.8% | 5.8 (19) | bus 18.5 (42.2) | 72.3% | 97.5% | 0.623 |
| mn02-int8 | asc_full | n-shots | 12/h | 50.3% | 56.4% | 8.0 (26) | home 23.1 (48.5) | 74.3% | 96.6% | 0.662 |
| mn02-int8 | asc_full | fixed | 0.5/h | 21.0% | 24.5% | 1.2 (4) | city_center 9.2 (29.1) | 60.4% | 99.0% | 0.347 |
| mn02-int8 | asc_full | fixed | 1/h | 21.0% | 24.5% | 1.2 (4) | city_center 9.2 (29.1) | 60.4% | 99.0% | 0.347 |
| mn02-int8 | asc_full | fixed | 3/h | 32.6% | 36.8% | 2.8 (9) | tram 13.8 (35.8) | 66.1% | 98.4% | 0.490 |
| mn02-int8 | asc_full | fixed | 6/h | 41.6% | 46.8% | 6.5 (21) | home 23.1 (48.5) | 70.3% | 97.9% | 0.584 |
| mn02-int8 | asc_full | fixed | 12/h | 46.5% | 52.4% | 8.9 (29) | home 27.7 (54.7) | 72.5% | 96.7% | 0.628 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 83.3% | 89.7% | 1.0 (14) | home 1.0 (1.6) | 91.6% | 99.9% | 0.908 |
| mn02-int8 | sins_8k | one-shot | 1/h | 84.2% | 90.7% | 1.6 (22) | home 1.6 (2.3) | 92.0% | 99.8% | 0.914 |
| mn02-int8 | sins_8k | one-shot | 3/h | 86.6% | 93.1% | 3.3 (45) | home 3.3 (4.2) | 93.2% | 99.6% | 0.927 |
| mn02-int8 | sins_8k | one-shot | 6/h | 88.3% | 94.7% | 5.0 (68) | home 5.0 (6.1) | 93.8% | 99.2% | 0.935 |
| mn02-int8 | sins_8k | one-shot | 12/h | 91.4% | 95.9% | 8.8 (119) | home 8.8 (10.2) | 94.7% | 97.8% | 0.945 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 82.9% | 89.4% | 1.1 (15) | home 1.1 (1.7) | 91.4% | 99.9% | 0.906 |
| mn02-int8 | sins_8k | n-shots | 1/h | 84.6% | 91.0% | 1.5 (20) | home 1.5 (2.1) | 92.2% | 99.8% | 0.916 |
| mn02-int8 | sins_8k | n-shots | 3/h | 87.0% | 93.2% | 3.4 (46) | home 3.4 (4.3) | 93.2% | 99.3% | 0.927 |
| mn02-int8 | sins_8k | n-shots | 6/h | 89.5% | 95.3% | 5.6 (76) | home 5.6 (6.8) | 94.2% | 98.9% | 0.940 |
| mn02-int8 | sins_8k | n-shots | 12/h | 91.7% | 95.8% | 8.2 (111) | home 8.2 (9.6) | 94.8% | 97.7% | 0.946 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 75.0% | 80.6% | 0.5 (7) | home 0.5 (1.0) | 87.5% | 99.9% | 0.857 |
| mn02-int8 | sins_8k | fixed | 1/h | 79.6% | 85.5% | 1.9 (26) | home 1.9 (2.7) | 89.7% | 99.8% | 0.886 |
| mn02-int8 | sins_8k | fixed | 3/h | 80.5% | 86.4% | 2.6 (35) | home 2.6 (3.4) | 90.2% | 99.8% | 0.891 |
| mn02-int8 | sins_8k | fixed | 6/h | 84.6% | 89.4% | 5.4 (73) | home 5.4 (6.5) | 91.6% | 98.4% | 0.910 |
| mn02-int8 | sins_8k | fixed | 12/h | 85.9% | 90.1% | 7.4 (100) | home 7.4 (8.7) | 92.0% | 97.8% | 0.915 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 29.4% | 31.9% | 0.3 (1) | city_center 4.6 (21.9) | 64.7% | 99.8% | 0.454 |
| mn04-int8 | asc_full | one-shot | 1/h | 29.4% | 31.9% | 0.3 (1) | city_center 4.6 (21.9) | 64.7% | 99.8% | 0.454 |
| mn04-int8 | asc_full | one-shot | 3/h | 41.3% | 45.1% | 1.2 (4) | city_center 9.2 (29.1) | 70.5% | 99.4% | 0.583 |
| mn04-int8 | asc_full | one-shot | 6/h | 51.1% | 55.8% | 3.4 (11) | bus 18.5 (42.2) | 75.0% | 97.9% | 0.671 |
| mn04-int8 | asc_full | one-shot | 12/h | 57.5% | 63.1% | 8.6 (28) | bus 32.3 (60.7) | 77.6% | 96.2% | 0.720 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 30.2% | 33.1% | 0.3 (1) | city_center 4.6 (21.9) | 65.1% | 99.8% | 0.464 |
| mn04-int8 | asc_full | n-shots | 1/h | 30.2% | 33.1% | 0.3 (1) | city_center 4.6 (21.9) | 65.1% | 99.8% | 0.464 |
| mn04-int8 | asc_full | n-shots | 3/h | 42.7% | 46.7% | 0.9 (3) | bus 4.6 (21.9) | 71.2% | 99.1% | 0.597 |
| mn04-int8 | asc_full | n-shots | 6/h | 51.3% | 55.9% | 4.0 (13) | bus 32.3 (60.7) | 75.1% | 98.0% | 0.673 |
| mn04-int8 | asc_full | n-shots | 12/h | 57.6% | 63.0% | 10.2 (33) | bus 50.8 (84.0) | 77.6% | 96.1% | 0.720 |
| mn04-int8 | asc_full | fixed | 0.5/h | 23.7% | 26.1% | 0.3 (1) | city_center 4.6 (21.9) | 61.8% | 99.6% | 0.383 |
| mn04-int8 | asc_full | fixed | 1/h | 23.7% | 26.1% | 0.3 (1) | city_center 4.6 (21.9) | 61.8% | 99.6% | 0.383 |
| mn04-int8 | asc_full | fixed | 3/h | 38.3% | 41.8% | 1.5 (5) | bus 4.6 (21.9) | 68.8% | 98.5% | 0.551 |
| mn04-int8 | asc_full | fixed | 6/h | 45.3% | 48.9% | 4.3 (14) | bus 27.7 (54.7) | 72.2% | 98.2% | 0.620 |
| mn04-int8 | asc_full | fixed | 12/h | 51.1% | 56.2% | 9.2 (30) | bus 46.2 (78.3) | 74.7% | 96.7% | 0.669 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 61.6% | 75.0% | 0.8 (11) | home 0.8 (1.3) | 80.7% | 99.7% | 0.762 |
| mn04-int8 | sins_8k | one-shot | 1/h | 65.2% | 81.2% | 1.1 (15) | home 1.1 (1.7) | 82.5% | 99.5% | 0.788 |
| mn04-int8 | sins_8k | one-shot | 3/h | 75.5% | 88.1% | 2.1 (28) | home 2.1 (2.8) | 87.5% | 99.2% | 0.858 |
| mn04-int8 | sins_8k | one-shot | 6/h | 78.5% | 90.8% | 4.1 (56) | home 4.1 (5.2) | 88.7% | 98.6% | 0.874 |
| mn04-int8 | sins_8k | one-shot | 12/h | 83.1% | 93.3% | 6.8 (93) | home 6.8 (8.1) | 90.4% | 97.2% | 0.896 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 64.5% | 75.9% | 0.8 (11) | home 0.8 (1.3) | 82.2% | 99.7% | 0.783 |
| mn04-int8 | sins_8k | n-shots | 1/h | 66.6% | 81.3% | 1.3 (18) | home 1.3 (2.0) | 83.1% | 99.6% | 0.798 |
| mn04-int8 | sins_8k | n-shots | 3/h | 75.3% | 88.0% | 2.7 (36) | home 2.7 (3.5) | 87.3% | 99.1% | 0.856 |
| mn04-int8 | sins_8k | n-shots | 6/h | 79.6% | 91.0% | 4.4 (60) | home 4.4 (5.5) | 89.2% | 98.6% | 0.881 |
| mn04-int8 | sins_8k | n-shots | 12/h | 84.6% | 93.2% | 7.4 (101) | home 7.4 (8.8) | 91.1% | 97.3% | 0.905 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 53.3% | 61.1% | 0.4 (5) | home 0.4 (0.8) | 76.6% | 99.9% | 0.695 |
| mn04-int8 | sins_8k | fixed | 1/h | 59.8% | 72.0% | 1.3 (18) | home 1.3 (2.0) | 79.8% | 99.6% | 0.747 |
| mn04-int8 | sins_8k | fixed | 3/h | 70.3% | 82.4% | 3.0 (41) | home 3.0 (3.9) | 84.8% | 99.0% | 0.823 |
| mn04-int8 | sins_8k | fixed | 6/h | 74.3% | 84.4% | 4.5 (61) | home 4.5 (5.6) | 86.6% | 98.5% | 0.847 |
| mn04-int8 | sins_8k | fixed | 12/h | 79.9% | 87.5% | 8.1 (110) | home 8.1 (9.5) | 88.7% | 97.1% | 0.877 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 28.4% / 1.2 | 27.6% / 1.5 | 25.3% / 2.2 |
| mn02 | asc_full | 1/h | 28.4% / 1.2 | 27.6% / 1.5 | 25.3% / 2.2 |
| mn02 | asc_full | 3/h | 40.5% / 4.0 | 40.8% / 4.9 | 38.7% / 5.2 |
| mn02 | asc_full | 6/h | 48.5% / 6.8 | 48.1% / 9.8 | 42.8% / 9.8 |
| mn02 | asc_full | 12/h | 53.4% / 10.8 | 52.9% / 15.1 | 48.4% / 15.1 |
| mn02 | sins_8k | 0.5/h | 80.2% / 1.4 | 79.7% / 1.3 | 73.3% / 0.8 |
| mn02 | sins_8k | 1/h | 80.3% / 1.6 | 81.2% / 1.8 | 76.9% / 1.8 |
| mn02 | sins_8k | 3/h | 85.2% / 3.3 | 85.6% / 3.8 | 81.1% / 3.5 |
| mn02 | sins_8k | 6/h | 89.1% / 6.0 | 89.0% / 5.8 | 84.3% / 6.2 |
| mn02 | sins_8k | 12/h | 90.7% / 9.9 | 90.6% / 10.1 | 85.5% / 10.8 |
| mn02-int8 | asc_full | 0.5/h | 25.2% / 1.2 | 25.1% / 1.2 | 21.0% / 1.2 |
| mn02-int8 | asc_full | 1/h | 25.2% / 1.2 | 25.1% / 1.2 | 21.0% / 1.2 |
| mn02-int8 | asc_full | 3/h | 35.6% / 1.5 | 37.3% / 3.1 | 32.6% / 2.8 |
| mn02-int8 | asc_full | 6/h | 45.9% / 4.9 | 45.7% / 5.8 | 41.6% / 6.5 |
| mn02-int8 | asc_full | 12/h | 51.1% / 8.0 | 50.3% / 8.0 | 46.5% / 8.9 |
| mn02-int8 | sins_8k | 0.5/h | 83.3% / 1.0 | 82.9% / 1.1 | 75.0% / 0.5 |
| mn02-int8 | sins_8k | 1/h | 84.2% / 1.6 | 84.6% / 1.5 | 79.6% / 1.9 |
| mn02-int8 | sins_8k | 3/h | 86.6% / 3.3 | 87.0% / 3.4 | 80.5% / 2.6 |
| mn02-int8 | sins_8k | 6/h | 88.3% / 5.0 | 89.5% / 5.6 | 84.6% / 5.4 |
| mn02-int8 | sins_8k | 12/h | 91.4% / 8.8 | 91.7% / 8.2 | 85.9% / 7.4 |
| mn04 | asc_full | 0.5/h | 36.8% / 0.3 | 35.5% / 0.3 | 30.0% / 0.6 |
| mn04 | asc_full | 1/h | 36.8% / 0.3 | 35.5% / 0.3 | 30.0% / 0.6 |
| mn04 | asc_full | 3/h | 47.3% / 0.6 | 47.9% / 0.6 | 40.9% / 0.9 |
| mn04 | asc_full | 6/h | 54.0% / 3.4 | 53.5% / 3.7 | 49.1% / 4.0 |
| mn04 | asc_full | 12/h | 59.8% / 8.0 | 59.1% / 8.0 | 52.4% / 7.7 |
| mn04 | sins_8k | 0.5/h | 61.9% / 0.5 | 62.3% / 0.5 | 54.1% / 0.5 |
| mn04 | sins_8k | 1/h | 62.8% / 0.5 | 64.8% / 0.5 | 61.4% / 1.7 |
| mn04 | sins_8k | 3/h | 72.0% / 1.5 | 72.2% / 1.7 | 66.1% / 2.5 |
| mn04 | sins_8k | 6/h | 77.7% / 3.2 | 77.4% / 3.6 | 70.8% / 4.5 |
| mn04 | sins_8k | 12/h | 81.4% / 8.3 | 81.7% / 8.7 | 76.7% / 9.4 |
| mn04-int8 | asc_full | 0.5/h | 29.4% / 0.3 | 30.2% / 0.3 | 23.7% / 0.3 |
| mn04-int8 | asc_full | 1/h | 29.4% / 0.3 | 30.2% / 0.3 | 23.7% / 0.3 |
| mn04-int8 | asc_full | 3/h | 41.3% / 1.2 | 42.7% / 0.9 | 38.3% / 1.5 |
| mn04-int8 | asc_full | 6/h | 51.1% / 3.4 | 51.3% / 4.0 | 45.3% / 4.3 |
| mn04-int8 | asc_full | 12/h | 57.5% / 8.6 | 57.6% / 10.2 | 51.1% / 9.2 |
| mn04-int8 | sins_8k | 0.5/h | 61.6% / 0.8 | 64.5% / 0.8 | 53.3% / 0.4 |
| mn04-int8 | sins_8k | 1/h | 65.2% / 1.1 | 66.6% / 1.3 | 59.8% / 1.3 |
| mn04-int8 | sins_8k | 3/h | 75.5% / 2.1 | 75.3% / 2.7 | 70.3% / 3.0 |
| mn04-int8 | sins_8k | 6/h | 78.5% / 4.1 | 79.6% / 4.4 | 74.3% / 4.5 |
| mn04-int8 | sins_8k | 12/h | 83.1% / 6.8 | 84.6% / 7.4 | 79.9% / 8.1 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 36.6% | 43.2% | 6.6% | 2.14 s | 0.31 (1) | - | fireworks 16%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 36.6% | 37.6% | 5.0% | 2.04 s | 0.31 (1) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 33.0% | 38.1% | 3.7% | 2.23 s | 0.00 (0) | - | siren 5%, shout_yell 3%, glass_break 0% |
| alarm | 1-of-1 | 51 | 23.5% | 35.3% | 0.0% | 3.77 s | 0.00 (0) | - | siren 12% |
| baby_cry | 1-of-1 | 120 | 24.2% | 35.8% | 0.0% | 3.86 s | 0.00 (0) | - | scream 26% |
| siren | 1-of-1 | 141 | 63.1% | 63.1% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 2.7% | 4.3% | 0.0% | 5.10 s | 0.31 (1) | - | gunshot 2% |
| fireworks | 1-of-1 | 210 | 42.9% | 46.7% | 2.4% | 2.87 s | 0.31 (1) | - | gunshot 9%, glass_break 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 13.6% | 13.6% | 0.4% | 2.94 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 36.2% | 41.6% | 0.0% | 3.56 s | 0.31 (1) | - | fireworks 18%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 36.6% | 37.6% | 5.0% | 2.04 s | 0.31 (1) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 33.0% | 38.1% | 3.7% | 2.23 s | 0.00 (0) | - | siren 5%, shout_yell 3%, glass_break 0% |
| alarm | 2-of-2 | 51 | 27.5% | 39.2% | 0.0% | 5.15 s | 0.00 (0) | - | siren 12% |
| baby_cry | 2-of-2 | 120 | 10.8% | 28.3% | 0.0% | 5.26 s | 0.00 (0) | - | scream 26% |
| siren | 1-of-1 | 141 | 63.1% | 63.8% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 9% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 2.7% | 6.3% | 0.0% | 5.10 s | 0.31 (1) | - | fireworks 2%, gunshot 2% |
| fireworks | 2-of-2 | 210 | 42.4% | 44.8% | 0.0% | 4.27 s | 0.62 (2) | - | gunshot 10%, glass_break 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 13.6% | 13.6% | 0.4% | 2.94 s | 0.00 (0) | - | - |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 36.2% | 42.0% | 0.0% | 3.56 s | 0.31 (1) | - | fireworks 18%, glass_break 4% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 36.2% | 36.6% | 0.0% | 3.57 s | 1.23 (4) | - | gunshot 1% |
| scream | 2-of-2 | 273 | 21.6% | 26.4% | 0.0% | 3.81 s | 0.00 (0) | - | siren 5%, shout_yell 1%, glass_break 0% |
| alarm | 2-of-2 | 51 | 27.5% | 43.1% | 0.0% | 5.15 s | 0.00 (0) | - | siren 18% |
| baby_cry | 2-of-2 | 120 | 10.8% | 20.8% | 0.0% | 5.26 s | 0.00 (0) | - | scream 15%, shout_yell 1% |
| siren | 2-of-2 | 141 | 66.0% | 66.0% | 0.0% | 4.45 s | 0.00 (0) | - | alarm 9% |
| shout_yell | 2-of-2 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 1.6% | 5.5% | 0.0% | 7.89 s | 0.00 (0) | - | fireworks 2%, gunshot 2%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 42.4% | 45.7% | 0.0% | 4.27 s | 0.62 (2) | - | gunshot 10%, glass_break 3%, fire 0% |
| dog_bark | 2-of-2 | 243 | 8.2% | 8.2% | 0.0% | 4.25 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 65.0% | 96.7% | 11.9% | 1.90 s | 0.00 (0) | - | fireworks 88%, explosion 87%, glass_break 14% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.15 (2) | - | fireworks 83%, gunshot 44%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 84.9% | 88.5% | 17.6% | 1.76 s | 0.00 (0) | - | explosion 13%, fireworks 9%, gunshot 6% |
| scream | 1-of-1 | 273 | 82.1% | 86.4% | 15.0% | 1.83 s | 0.00 (0) | - | siren 21%, baby_cry 19%, shout_yell 9% |
| alarm | 1-of-1 | 51 | 64.7% | 88.2% | 2.0% | 3.01 s | 0.37 (5) | Alarm, Beep, bleep | siren 41%, dog_bark 10%, explosion 6% |
| baby_cry | 1-of-1 | 120 | 97.5% | 98.3% | 0.0% | 2.53 s | 0.07 (1) | - | scream 36%, dog_bark 6%, siren 3% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 5.7% | 2.48 s | 0.52 (7) | - | alarm 26%, explosion 9%, dog_bark 5% |
| shout_yell | 1-of-1 | 69 | 1.4% | 17.4% | 0.0% | 2.35 s | 0.07 (1) | - | scream 12%, baby_cry 6%, fire 1% |
| fire | 1-of-1 | 255 | 63.5% | 87.1% | 2.0% | 2.98 s | 0.37 (5) | - | explosion 74%, fireworks 47%, gunshot 5% |
| fireworks | 1-of-1 | 210 | 98.1% | 98.1% | 22.4% | 1.72 s | 0.00 (0) | - | explosion 94%, fire 23%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 2% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 65.0% | 96.7% | 11.9% | 1.90 s | 0.00 (0) | - | fireworks 88%, explosion 87%, glass_break 14% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.15 (2) | - | fireworks 83%, gunshot 44%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 84.9% | 88.5% | 17.6% | 1.76 s | 0.00 (0) | - | explosion 13%, fireworks 9%, gunshot 6% |
| scream | 1-of-1 | 273 | 82.1% | 86.4% | 15.0% | 1.83 s | 0.00 (0) | - | siren 21%, baby_cry 18%, shout_yell 12% |
| alarm | 1-of-1 | 51 | 64.7% | 88.2% | 2.0% | 3.01 s | 0.37 (5) | Alarm, Beep, bleep | siren 41%, dog_bark 10%, explosion 6% |
| baby_cry | 2-of-2 | 120 | 95.0% | 96.7% | 0.0% | 4.20 s | 0.00 (0) | - | scream 36%, dog_bark 6%, siren 3% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 5.7% | 2.48 s | 0.52 (7) | - | alarm 26%, explosion 9%, dog_bark 5% |
| shout_yell | 2-of-2 | 69 | 2.9% | 15.9% | 0.0% | 3.76 s | 0.22 (3) | - | scream 12%, baby_cry 6%, dog_bark 1% |
| fire | 2-of-3 | 255 | 71.0% | 90.6% | 0.0% | 4.81 s | 0.44 (6) | - | explosion 74%, fireworks 47%, gunshot 5% |
| fireworks | 1-of-1 | 210 | 98.1% | 98.1% | 22.4% | 1.72 s | 0.00 (0) | - | explosion 94%, fire 30%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 2% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 66.7% | 90.5% | 0.0% | 3.48 s | 0.00 (0) | - | fireworks 89%, explosion 79%, glass_break 25% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.63 s | 0.22 (3) | - | fireworks 67%, gunshot 56%, glass_break 17% |
| glass_break | 2-of-2 | 279 | 73.1% | 76.7% | 0.0% | 3.37 s | 0.00 (0) | - | explosion 10%, fireworks 9%, gunshot 5% |
| scream | 2-of-2 | 273 | 66.7% | 74.4% | 0.0% | 3.61 s | 0.00 (0) | - | siren 19%, baby_cry 18%, shout_yell 12% |
| alarm | 2-of-2 | 51 | 54.9% | 78.4% | 0.0% | 4.77 s | 0.22 (3) | Alarm, Beep, bleep | siren 47%, fireworks 12%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 95.0% | 96.7% | 0.0% | 4.20 s | 0.00 (0) | - | scream 24%, dog_bark 4%, siren 1% |
| siren | 2-of-2 | 141 | 95.7% | 95.7% | 0.0% | 4.23 s | 0.29 (4) | - | alarm 23%, explosion 1%, dog_bark 1% |
| shout_yell | 2-of-2 | 69 | 2.9% | 13.0% | 0.0% | 3.76 s | 0.22 (3) | - | baby_cry 6%, scream 4%, dog_bark 1% |
| fire | 2-of-2 | 255 | 70.6% | 86.3% | 0.0% | 4.81 s | 0.44 (6) | - | explosion 50%, fireworks 50%, gunshot 6% |
| fireworks | 2-of-2 | 210 | 97.6% | 99.0% | 0.0% | 3.60 s | 0.29 (4) | - | explosion 90%, fire 30%, gunshot 24% |
| dog_bark | 2-of-2 | 243 | 95.5% | 95.5% | 0.0% | 3.93 s | 0.15 (2) | - | fireworks 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.2% | 56.0% | 9.5% | 1.86 s | 0.00 (0) | - | fireworks 27%, glass_break 3%, explosion 1% |
| explosion | 1-of-1 | 18 | 27.8% | 44.4% | 5.6% | 1.28 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 63.1% | 63.8% | 10.8% | 1.93 s | 0.00 (0) | - | gunshot 5%, fireworks 0% |
| scream | 1-of-1 | 273 | 29.3% | 30.4% | 2.2% | 2.33 s | 0.00 (0) | - | shout_yell 4%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 23.5% | 35.3% | 0.0% | 3.27 s | 0.00 (0) | - | siren 16% |
| baby_cry | 1-of-1 | 120 | 64.2% | 65.8% | 0.0% | 3.48 s | 0.00 (0) | - | scream 11% |
| siren | 1-of-1 | 141 | 68.1% | 69.5% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 1.4% | 5.8% | 0.0% | 7.35 s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 10.2% | 0.0% | 3.51 s | 0.31 (1) | - | gunshot 4%, fireworks 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 51.4% | 52.4% | 5.2% | 2.68 s | 0.00 (0) | - | gunshot 8%, glass_break 1%, explosion 1% |
| dog_bark | 1-of-1 | 243 | 11.5% | 11.5% | 0.0% | 2.84 s | 0.00 (0) | - | - |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.2% | 56.0% | 9.5% | 1.86 s | 0.00 (0) | - | fireworks 27%, glass_break 3%, explosion 1% |
| explosion | 2-of-2 | 18 | 22.2% | 44.4% | 0.0% | 3.19 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 63.1% | 63.8% | 10.8% | 1.93 s | 0.00 (0) | - | gunshot 5%, fireworks 0% |
| scream | 1-of-1 | 273 | 29.3% | 30.4% | 2.2% | 2.33 s | 0.00 (0) | - | shout_yell 4% |
| alarm | 1-of-1 | 51 | 23.5% | 35.3% | 0.0% | 3.27 s | 0.00 (0) | - | siren 16% |
| baby_cry | 2-of-2 | 120 | 45.0% | 50.0% | 0.0% | 5.29 s | 0.00 (0) | - | scream 11% |
| siren | 1-of-1 | 141 | 68.1% | 69.5% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 1.4% | 5.8% | 0.0% | 7.35 s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 10.2% | 0.0% | 3.51 s | 0.31 (1) | - | gunshot 4%, fireworks 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 51.4% | 52.4% | 5.2% | 2.68 s | 0.00 (0) | - | gunshot 8%, explosion 1%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 11.5% | 11.5% | 0.0% | 2.84 s | 0.00 (0) | - | - |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 39.5% | 44.4% | 0.0% | 3.55 s | 0.00 (0) | - | fireworks 17%, explosion 1%, glass_break 1% |
| explosion | 2-of-2 | 18 | 22.2% | 38.9% | 0.0% | 3.19 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 47.7% | 49.1% | 0.0% | 3.56 s | 0.00 (0) | - | gunshot 4% |
| scream | 2-of-2 | 273 | 22.7% | 22.7% | 0.0% | 3.80 s | 0.00 (0) | - | shout_yell 1% |
| alarm | 2-of-2 | 51 | 25.5% | 37.3% | 0.0% | 5.28 s | 0.31 (1) | - | siren 14% |
| baby_cry | 2-of-2 | 120 | 45.0% | 49.2% | 0.0% | 5.29 s | 0.00 (0) | - | scream 7% |
| siren | 2-of-2 | 141 | 67.4% | 68.1% | 0.0% | 4.56 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 4.3% | 0.0% | 9.35 s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 1.2% | 5.1% | 0.0% | 4.68 s | 0.31 (1) | - | gunshot 3%, glass_break 1%, fireworks 1% |
| fireworks | 2-of-2 | 210 | 44.3% | 45.7% | 0.0% | 4.02 s | 0.00 (0) | - | gunshot 9%, explosion 1% |
| dog_bark | 2-of-2 | 243 | 7.0% | 7.4% | 0.0% | 4.25 s | 0.00 (0) | - | glass_break 0% |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 9.5% | 75.3% | 2.1% | 1.94 s | 0.00 (0) | - | fireworks 61%, explosion 30%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 44% |
| glass_break | 1-of-1 | 279 | 69.5% | 72.0% | 9.0% | 2.00 s | 0.15 (2) | Chink, clink | explosion 4%, fireworks 3%, alarm 1% |
| scream | 1-of-1 | 273 | 75.1% | 76.2% | 11.0% | 1.93 s | 0.00 (0) | - | shout_yell 21%, baby_cry 2%, siren 0% |
| alarm | 1-of-1 | 51 | 52.9% | 60.8% | 2.0% | 3.10 s | 0.00 (0) | Alarm, Buzzer, Beep, bleep | siren 22% |
| baby_cry | 1-of-1 | 120 | 80.0% | 80.8% | 0.8% | 3.29 s | 0.00 (0) | - | scream 13% |
| siren | 1-of-1 | 141 | 91.5% | 91.5% | 2.8% | 3.02 s | 0.07 (1) | - | alarm 15%, explosion 1%, scream 1% |
| shout_yell | 1-of-1 | 69 | 5.8% | 14.5% | 0.0% | 5.50 s | 0.15 (2) | - | scream 7%, baby_cry 3% |
| fire | 1-of-1 | 255 | 31.8% | 59.6% | 0.0% | 3.49 s | 0.15 (2) | - | explosion 32%, fireworks 23%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 94.8% | 94.8% | 20.5% | 1.72 s | 0.00 (0) | - | explosion 46%, fire 3%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 90.1% | 90.1% | 12.8% | 2.22 s | 0.00 (0) | - | - |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 15.2% | 77.4% | 0.0% | 3.93 s | 0.00 (0) | - | fireworks 61%, explosion 30%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 44% |
| glass_break | 1-of-1 | 279 | 69.5% | 71.3% | 9.0% | 2.00 s | 0.15 (2) | Chink, clink | explosion 4%, fireworks 3%, fire 1% |
| scream | 1-of-1 | 273 | 75.1% | 77.7% | 11.0% | 1.93 s | 0.00 (0) | - | shout_yell 21%, baby_cry 10%, siren 1% |
| alarm | 2-of-2 | 51 | 66.7% | 80.4% | 0.0% | 5.03 s | 0.00 (0) | Alarm, Buzzer, Beep, bleep | siren 25% |
| baby_cry | 2-of-2 | 120 | 87.5% | 87.5% | 0.0% | 4.25 s | 0.00 (0) | - | scream 13% |
| siren | 2-of-2 | 141 | 92.2% | 92.2% | 0.0% | 4.45 s | 0.07 (1) | - | alarm 12%, explosion 1%, scream 1% |
| shout_yell | 1-of-1 | 69 | 5.8% | 15.9% | 0.0% | 5.50 s | 0.15 (2) | - | scream 7%, baby_cry 6% |
| fire | 2-of-2 | 255 | 34.5% | 63.5% | 0.0% | 4.98 s | 0.15 (2) | - | explosion 32%, fireworks 23%, siren 1% |
| fireworks | 1-of-1 | 210 | 94.8% | 94.8% | 20.5% | 1.72 s | 0.00 (0) | - | explosion 46%, fire 2%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 90.1% | 90.1% | 12.8% | 2.22 s | 0.00 (0) | - | - |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 15.2% | 71.2% | 0.0% | 3.93 s | 0.00 (0) | - | fireworks 51%, explosion 34%, glass_break 2% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.63 s | 0.66 (9) | Bang | fireworks 33% |
| glass_break | 2-of-2 | 279 | 58.8% | 61.6% | 0.0% | 3.58 s | 0.37 (5) | Chink, clink | explosion 13%, fireworks 2%, fire 1% |
| scream | 2-of-2 | 273 | 61.2% | 63.0% | 0.0% | 3.70 s | 0.00 (0) | - | baby_cry 10%, shout_yell 9%, siren 1% |
| alarm | 2-of-2 | 51 | 66.7% | 82.4% | 0.0% | 5.03 s | 0.00 (0) | Alarm, Buzzer, Beep, bleep | siren 25%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 87.5% | 87.5% | 0.0% | 4.25 s | 0.00 (0) | - | scream 8% |
| siren | 2-of-2 | 141 | 92.2% | 92.2% | 0.0% | 4.45 s | 0.07 (1) | - | alarm 12%, explosion 1%, fire 1% |
| shout_yell | 2-of-2 | 69 | 1.4% | 10.1% | 0.0% | 9.26 s | 0.07 (1) | - | baby_cry 6%, scream 4% |
| fire | 2-of-2 | 255 | 34.5% | 61.2% | 0.0% | 4.98 s | 0.15 (2) | - | explosion 33%, fireworks 12%, siren 1% |
| fireworks | 2-of-2 | 210 | 91.0% | 92.4% | 0.0% | 3.60 s | 0.00 (0) | - | explosion 70%, fire 2%, gunshot 1% |
| dog_bark | 2-of-2 | 243 | 95.9% | 95.9% | 0.0% | 3.88 s | 0.37 (5) | - | - |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 38.3% | 47.3% | 7.0% | 2.07 s | 0.62 (2) | Burst, pop | fireworks 21%, explosion 4%, glass_break 0% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 20.1% | 21.1% | 1.8% | 2.32 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 27.8% | 32.2% | 2.9% | 2.50 s | 0.00 (0) | - | shout_yell 6%, siren 5%, fireworks 0% |
| alarm | 1-of-1 | 51 | 15.7% | 29.4% | 0.0% | 3.28 s | 0.00 (0) | Beep, bleep | siren 14% |
| baby_cry | 1-of-1 | 120 | 30.0% | 38.3% | 0.0% | 3.83 s | 0.00 (0) | - | scream 22%, shout_yell 2% |
| siren | 1-of-1 | 141 | 58.9% | 58.9% | 0.7% | 3.12 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 2.9% | 5.8% | 0.0% | 2.97 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.9% | 7.1% | 0.0% | 4.98 s | 0.00 (0) | - | gunshot 1%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 43.3% | 46.2% | 3.3% | 2.55 s | 0.62 (2) | - | gunshot 10%, explosion 2%, fire 1% |
| dog_bark | 1-of-1 | 243 | 7.8% | 7.8% | 0.4% | 3.09 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 38.3% | 47.7% | 7.0% | 2.07 s | 0.62 (2) | Burst, pop | fireworks 21%, explosion 3%, glass_break 2% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 3.28 s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-3 | 279 | 24.7% | 25.8% | 0.0% | 3.66 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 27.8% | 32.2% | 2.9% | 2.50 s | 0.00 (0) | - | shout_yell 6%, siren 5%, fireworks 0% |
| alarm | 2-of-2 | 51 | 21.6% | 35.3% | 0.0% | 5.27 s | 0.00 (0) | Beep, bleep | siren 14% |
| baby_cry | 2-of-2 | 120 | 14.2% | 26.7% | 0.0% | 5.26 s | 0.00 (0) | - | scream 22%, shout_yell 2% |
| siren | 1-of-1 | 141 | 58.9% | 58.9% | 0.7% | 3.12 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 2.9% | 5.8% | 0.0% | 2.97 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.9% | 8.2% | 0.0% | 4.98 s | 0.00 (0) | - | gunshot 1%, explosion 1%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 43.3% | 46.7% | 3.3% | 2.55 s | 0.62 (2) | - | gunshot 10%, explosion 3%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 7.8% | 7.8% | 0.4% | 3.09 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 27.6% | 39.1% | 0.0% | 3.54 s | 0.00 (0) | Burst, pop | fireworks 21%, explosion 3%, glass_break 2% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 0.0% | 3.28 s | 0.00 (0) | - | gunshot 6%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 24.7% | 24.7% | 0.0% | 3.66 s | 0.00 (0) | - | fireworks 0% |
| scream | 2-of-2 | 273 | 19.8% | 22.0% | 0.0% | 3.77 s | 0.00 (0) | - | shout_yell 3%, siren 2%, fireworks 0% |
| alarm | 2-of-2 | 51 | 21.6% | 31.4% | 0.0% | 5.27 s | 0.00 (0) | Beep, bleep | siren 10% |
| baby_cry | 2-of-2 | 120 | 14.2% | 26.7% | 0.0% | 5.26 s | 0.00 (0) | - | scream 20%, shout_yell 2% |
| siren | 2-of-2 | 141 | 48.9% | 48.9% | 0.0% | 4.76 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 2.9% | 0.0% | 5.38 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 4.7% | 6.7% | 0.0% | 5.30 s | 0.62 (2) | - | gunshot 1%, explosion 1%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 42.4% | 44.3% | 0.0% | 4.31 s | 0.62 (2) | - | gunshot 5%, explosion 3%, glass_break 1% |
| dog_bark | 2-of-2 | 243 | 4.1% | 4.1% | 0.0% | 4.26 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 77.8% | 97.5% | 16.9% | 1.74 s | 0.07 (1) | Burst, pop | fireworks 90%, explosion 78%, glass_break 26% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | - | gunshot 100%, fireworks 78%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 91.0% | 18.6% | 1.76 s | 0.00 (0) | - | fireworks 8%, gunshot 8%, explosion 7% |
| scream | 1-of-1 | 273 | 92.3% | 93.8% | 19.0% | 1.81 s | 0.07 (1) | - | shout_yell 35%, siren 25%, baby_cry 17% |
| alarm | 1-of-1 | 51 | 62.7% | 84.3% | 2.0% | 2.79 s | 0.59 (8) | Alarm, Buzzer, Beep, bleep | siren 37%, dog_bark 8% |
| baby_cry | 1-of-1 | 120 | 95.0% | 97.5% | 3.3% | 2.56 s | 0.00 (0) | - | scream 60%, dog_bark 6%, siren 4% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 6.4% | 2.46 s | 0.29 (4) | - | alarm 28%, scream 8%, dog_bark 5% |
| shout_yell | 1-of-1 | 69 | 4.3% | 24.6% | 0.0% | 2.35 s | 0.22 (3) | - | scream 22%, baby_cry 6%, fire 1% |
| fire | 1-of-1 | 255 | 69.8% | 84.3% | 1.6% | 2.94 s | 0.37 (5) | - | explosion 42%, fireworks 31%, gunshot 13% |
| fireworks | 1-of-1 | 210 | 97.6% | 98.6% | 21.9% | 1.72 s | 0.07 (1) | - | explosion 87%, gunshot 65%, fire 39% |
| dog_bark | 1-of-1 | 243 | 92.6% | 92.6% | 14.8% | 2.12 s | 0.00 (0) | - | scream 1%, explosion 0%, siren 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 77.8% | 97.5% | 16.9% | 1.74 s | 0.07 (1) | Burst, pop | fireworks 90%, explosion 78%, glass_break 26% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | - | gunshot 100%, fireworks 78%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 90.7% | 18.6% | 1.76 s | 0.00 (0) | - | fireworks 8%, gunshot 8%, explosion 7% |
| scream | 1-of-1 | 273 | 92.3% | 93.8% | 19.0% | 1.81 s | 0.07 (1) | - | shout_yell 31%, siren 25%, baby_cry 18% |
| alarm | 1-of-1 | 51 | 62.7% | 84.3% | 2.0% | 2.79 s | 0.59 (8) | Alarm, Buzzer, Beep, bleep | siren 37%, dog_bark 8% |
| baby_cry | 2-of-2 | 120 | 95.0% | 96.7% | 0.0% | 4.26 s | 0.00 (0) | - | scream 60%, dog_bark 6%, siren 4% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 6.4% | 2.46 s | 0.29 (4) | - | alarm 28%, scream 8%, dog_bark 5% |
| shout_yell | 2-of-3 | 69 | 5.8% | 23.2% | 0.0% | 3.51 s | 0.15 (2) | - | scream 22%, baby_cry 9%, dog_bark 1% |
| fire | 2-of-3 | 255 | 72.2% | 87.5% | 0.0% | 4.81 s | 0.22 (3) | - | explosion 42%, fireworks 31%, gunshot 13% |
| fireworks | 1-of-1 | 210 | 97.6% | 98.6% | 21.9% | 1.72 s | 0.07 (1) | - | explosion 87%, gunshot 65%, fire 42% |
| dog_bark | 1-of-1 | 243 | 92.6% | 92.6% | 14.8% | 2.12 s | 0.00 (0) | - | scream 1%, explosion 0%, siren 0% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 72.0% | 88.9% | 0.0% | 3.44 s | 0.00 (0) | Burst, pop | fireworks 81%, explosion 62%, glass_break 29% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.68 s | 0.00 (0) | - | gunshot 94%, fireworks 56%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 75.3% | 77.4% | 0.0% | 3.37 s | 0.00 (0) | - | fireworks 5%, gunshot 4%, explosion 4% |
| scream | 2-of-2 | 273 | 78.8% | 81.3% | 0.0% | 3.59 s | 0.15 (2) | - | shout_yell 30%, siren 26%, baby_cry 18% |
| alarm | 2-of-2 | 51 | 68.6% | 92.2% | 0.0% | 4.66 s | 0.59 (8) | Alarm, Buzzer, Beep, bleep | siren 51%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 95.0% | 97.5% | 0.0% | 4.26 s | 0.00 (0) | - | scream 46%, dog_bark 7%, siren 3% |
| siren | 2-of-2 | 141 | 97.9% | 97.9% | 0.0% | 4.15 s | 0.66 (9) | - | alarm 33%, scream 4%, shout_yell 1% |
| shout_yell | 2-of-2 | 69 | 5.8% | 15.9% | 0.0% | 3.51 s | 0.15 (2) | - | scream 13%, baby_cry 9%, alarm 3% |
| fire | 2-of-2 | 255 | 69.8% | 82.4% | 0.0% | 4.75 s | 0.22 (3) | - | explosion 29%, fireworks 24%, gunshot 11% |
| fireworks | 2-of-2 | 210 | 95.7% | 97.1% | 0.0% | 3.60 s | 0.29 (4) | - | explosion 72%, gunshot 60%, fire 40% |
| dog_bark | 2-of-2 | 243 | 93.0% | 93.4% | 0.0% | 3.93 s | 0.00 (0) | - | siren 3% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 27.6% | 32.9% | 4.1% | 2.19 s | 0.00 (0) | - | fireworks 5%, glass_break 2% |
| explosion | 1-of-1 | 18 | 5.6% | 22.2% | 0.0% | 2.96 s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 60.6% | 60.9% | 9.3% | 1.97 s | 0.00 (0) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 30.8% | 31.1% | 1.1% | 2.39 s | 0.00 (0) | - | shout_yell 1%, glass_break 0% |
| alarm | 1-of-1 | 51 | 9.8% | 23.5% | 0.0% | 3.29 s | 0.00 (0) | - | siren 16% |
| baby_cry | 1-of-1 | 120 | 44.2% | 50.8% | 0.0% | 3.77 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 70.9% | 70.9% | 2.1% | 3.09 s | 0.31 (1) | - | alarm 3%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 7.1% | 0.0% | 3.98 s | 0.00 (0) | - | glass_break 1%, gunshot 1%, explosion 0% |
| fireworks | 1-of-1 | 210 | 28.6% | 31.0% | 2.4% | 2.81 s | 0.00 (0) | - | gunshot 2%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 3.3% | 3.3% | 0.0% | 2.28 s | 0.00 (0) | - | - |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 33.3% | 37.0% | 0.0% | 3.51 s | 0.00 (0) | - | fireworks 5%, glass_break 2% |
| explosion | 1-of-1 | 18 | 5.6% | 27.8% | 0.0% | 2.96 s | 0.00 (0) | - | gunshot 17%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 60.6% | 60.6% | 9.3% | 1.97 s | 0.00 (0) | - | gunshot 3% |
| scream | 1-of-1 | 273 | 30.8% | 31.1% | 1.1% | 2.39 s | 0.00 (0) | - | shout_yell 1%, glass_break 0% |
| alarm | 2-of-2 | 51 | 13.7% | 27.5% | 0.0% | 5.28 s | 0.00 (0) | - | siren 16% |
| baby_cry | 2-of-2 | 120 | 44.2% | 50.0% | 0.0% | 5.18 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 70.9% | 71.6% | 2.1% | 3.09 s | 0.31 (1) | - | alarm 2%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 9.0% | 0.0% | 3.98 s | 0.00 (0) | - | gunshot 3%, glass_break 1%, explosion 0% |
| fireworks | 1-of-1 | 210 | 28.6% | 34.3% | 2.4% | 2.81 s | 0.00 (0) | - | gunshot 6%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 3.3% | 3.3% | 0.0% | 2.28 s | 0.00 (0) | - | - |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 32.9% | 35.8% | 0.0% | 3.48 s | 0.00 (0) | - | fireworks 2%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 43.4% | 44.8% | 0.0% | 3.62 s | 0.00 (0) | - | gunshot 3%, fire 0% |
| scream | 2-of-2 | 273 | 18.3% | 18.3% | 0.0% | 3.80 s | 0.00 (0) | - | shout_yell 0% |
| alarm | 2-of-2 | 51 | 13.7% | 21.6% | 0.0% | 5.28 s | 0.00 (0) | - | siren 8% |
| baby_cry | 2-of-2 | 120 | 44.2% | 46.7% | 0.0% | 5.18 s | 0.00 (0) | - | scream 5% |
| siren | 2-of-2 | 141 | 58.9% | 60.3% | 0.0% | 4.88 s | 0.00 (0) | - | alarm 2% |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 5.9% | 9.0% | 0.0% | 5.49 s | 0.31 (1) | - | gunshot 3%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 18.1% | 23.3% | 0.0% | 4.72 s | 0.00 (0) | - | gunshot 6% |
| dog_bark | 2-of-2 | 243 | 1.6% | 1.6% | 0.0% | 4.92 s | 0.00 (0) | - | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 12.8% | 87.7% | 2.5% | 1.93 s | 0.00 (0) | - | fireworks 78%, explosion 32%, glass_break 5% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 78%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 67.7% | 72.8% | 10.0% | 1.94 s | 0.44 (6) | Glass, Chink, clink | fireworks 7%, alarm 3%, explosion 2% |
| scream | 1-of-1 | 273 | 77.7% | 81.0% | 11.7% | 1.92 s | 0.00 (0) | - | shout_yell 22%, baby_cry 4%, alarm 1% |
| alarm | 1-of-1 | 51 | 51.0% | 62.7% | 2.0% | 3.17 s | 0.00 (0) | Buzzer, Beep, bleep | siren 20%, dog_bark 2% |
| baby_cry | 1-of-1 | 120 | 81.7% | 81.7% | 0.8% | 3.34 s | 0.00 (0) | - | scream 21%, shout_yell 1% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 2.8% | 3.12 s | 0.00 (0) | - | alarm 12%, scream 2%, explosion 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 15.9% | 0.0% | 7.26 s | 0.15 (2) | - | scream 6%, baby_cry 3%, dog_bark 3% |
| fire | 1-of-1 | 255 | 38.0% | 70.6% | 0.0% | 3.26 s | 0.37 (5) | - | explosion 37%, fireworks 36%, siren 1% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 23.3% | 1.64 s | 0.07 (1) | - | explosion 53%, fire 5%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 95.5% | 95.5% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 0%, scream 0% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 34.2% | 89.7% | 0.0% | 3.55 s | 0.00 (0) | - | fireworks 78%, explosion 32%, glass_break 5% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 78%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 67.7% | 73.5% | 10.0% | 1.94 s | 0.44 (6) | Glass, Chink, clink | fireworks 7%, alarm 3%, explosion 2% |
| scream | 1-of-1 | 273 | 77.7% | 81.0% | 11.7% | 1.92 s | 0.00 (0) | - | shout_yell 27%, baby_cry 5%, siren 1% |
| alarm | 1-of-1 | 51 | 51.0% | 64.7% | 2.0% | 3.17 s | 0.00 (0) | Buzzer, Beep, bleep | siren 25%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 80.8% | 80.8% | 0.0% | 4.44 s | 0.00 (0) | - | scream 21% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 4.48 s | 0.29 (4) | - | alarm 12%, scream 2%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 18.8% | 0.0% | 3.74 s | 0.37 (5) | - | scream 6%, baby_cry 3%, dog_bark 3% |
| fire | 2-of-3 | 255 | 25.1% | 67.1% | 0.0% | 5.19 s | 0.07 (1) | - | explosion 37%, fireworks 36%, siren 1% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 23.3% | 1.64 s | 0.07 (1) | - | explosion 53%, fire 2%, gunshot 2% |
| dog_bark | 1-of-1 | 243 | 95.5% | 95.5% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 0%, scream 0% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 33.7% | 81.9% | 0.0% | 3.55 s | 0.00 (0) | - | fireworks 65%, explosion 37%, glass_break 1% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.63 s | 0.22 (3) | Bang | fireworks 44%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 46.2% | 49.1% | 0.0% | 3.56 s | 0.15 (2) | Glass, Chink, clink | explosion 7%, fireworks 2%, gunshot 1% |
| scream | 2-of-2 | 273 | 59.3% | 62.3% | 0.0% | 3.70 s | 0.00 (0) | - | shout_yell 27%, baby_cry 5%, siren 1% |
| alarm | 2-of-2 | 51 | 49.0% | 66.7% | 0.0% | 4.87 s | 0.00 (0) | Buzzer, Beep, bleep | siren 25%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 80.8% | 80.8% | 0.0% | 4.44 s | 0.00 (0) | - | scream 5% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 4.48 s | 0.29 (4) | - | alarm 11%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 14.5% | 0.0% | 3.74 s | 0.37 (5) | - | scream 4%, baby_cry 3% |
| fire | 2-of-2 | 255 | 22.7% | 56.9% | 0.0% | 5.01 s | 0.07 (1) | - | explosion 33%, fireworks 20%, siren 1% |
| fireworks | 2-of-2 | 210 | 94.8% | 95.2% | 0.0% | 3.60 s | 0.07 (1) | - | explosion 64%, fire 2%, gunshot 2% |
| dog_bark | 2-of-2 | 243 | 93.4% | 93.4% | 0.0% | 3.93 s | 0.22 (3) | - | - |

`,F=`# Branch A: labelled hazards from the AudioSet head (no context) — 5 s window

Protocol (same alert logic as the TUT Rare anomaly benchmark and \`context.alerts\`):
  * one detector per enabled hazard; score of a window = max sigmoid over the hazard's AudioSet classes
  * consecutive windows above a detector's threshold form one alert episode; the system alarm is the union
  * thresholds: per hazard, the lowest threshold whose episodes on the TUNE background streams stay within
    \`budget / n_hazards\` per hour (system budgets 3 / 6 / 12 per hour); fixed on test
  * optional classes (\`Hazard.audioset_optional\`) are added greedily when they raise the TUNE recall of
    that hazard at its budget; never chosen on test
  * an event is detected when an episode of the hazard's own detector STARTS in a window overlapping it
    (\`recall\`); \`recall_any\` accepts any detector; delay = end of that window - event onset
  * false alarms per hour on the TEST background streams (whole ASC clips / SINS minutes), overall and per
    scene, with episode counts and a Poisson 95 % upper bound (few hours per scene)
  * decision rules ("shots"): one-shot = a window above threshold alerts; N-shots k-of-n = at least k of the
    last n windows (of the same stream) are above threshold. Impulsive hazards may use one-shot or 2-of-2 (the
    two overlapping windows that contain a short event); continuous hazards choose among RULES["continuous"].
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept
    ("n-shots"), or a fixed rule per kind is used without tuning ("fixed", see fixed_rule).
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 0.5/h | 30.6% | 34.5% | 2.8 (9) | city_center 27.7 (54.7) | 65.0% | 98.3% | 0.467 |
| mn02 | asc_full | one-shot | 1/h | 30.6% | 34.5% | 2.8 (9) | city_center 27.7 (54.7) | 65.0% | 98.3% | 0.467 |
| mn02 | asc_full | one-shot | 3/h | 40.7% | 45.5% | 3.1 (10) | city_center 27.7 (54.7) | 70.0% | 98.4% | 0.576 |
| mn02 | asc_full | one-shot | 6/h | 46.0% | 51.7% | 7.4 (24) | city_center 36.9 (66.6) | 72.3% | 97.0% | 0.624 |
| mn02 | asc_full | one-shot | 12/h | 51.5% | 58.1% | 12.0 (39) | tram 60.0 (95.4) | 74.5% | 95.2% | 0.669 |
| mn02 | asc_full | n-shots | 0.5/h | 30.3% | 34.2% | 2.8 (9) | city_center 27.7 (54.7) | 64.9% | 98.3% | 0.464 |
| mn02 | asc_full | n-shots | 1/h | 30.3% | 34.2% | 2.8 (9) | city_center 27.7 (54.7) | 64.9% | 98.3% | 0.464 |
| mn02 | asc_full | n-shots | 3/h | 40.7% | 45.3% | 4.0 (13) | city_center 27.7 (54.7) | 69.9% | 97.9% | 0.575 |
| mn02 | asc_full | n-shots | 6/h | 45.3% | 50.6% | 9.5 (31) | city_center 36.9 (66.6) | 71.8% | 96.5% | 0.617 |
| mn02 | asc_full | n-shots | 12/h | 51.2% | 57.5% | 12.0 (39) | tram 60.0 (95.4) | 74.3% | 95.3% | 0.666 |
| mn02 | asc_full | fixed | 0.5/h | 20.5% | 23.4% | 1.8 (6) | city_center 13.8 (35.8) | 60.0% | 97.3% | 0.339 |
| mn02 | asc_full | fixed | 1/h | 20.5% | 23.4% | 1.8 (6) | city_center 13.8 (35.8) | 60.0% | 97.3% | 0.339 |
| mn02 | asc_full | fixed | 3/h | 34.1% | 37.9% | 3.4 (11) | city_center 13.8 (35.8) | 66.6% | 97.6% | 0.505 |
| mn02 | asc_full | fixed | 6/h | 39.1% | 43.7% | 6.8 (22) | tram 32.3 (60.7) | 69.0% | 97.3% | 0.558 |
| mn02 | asc_full | fixed | 12/h | 42.8% | 47.9% | 12.3 (40) | tram 46.2 (78.3) | 70.6% | 96.4% | 0.593 |
| mn02 | sins_8k | one-shot | 0.5/h | 80.9% | 88.2% | 1.6 (22) | home 1.6 (2.3) | 90.3% | 99.7% | 0.893 |
| mn02 | sins_8k | one-shot | 1/h | 83.1% | 90.2% | 3.2 (43) | home 3.2 (4.1) | 91.2% | 99.2% | 0.904 |
| mn02 | sins_8k | one-shot | 3/h | 86.4% | 92.3% | 4.6 (63) | home 4.6 (5.7) | 92.6% | 98.7% | 0.922 |
| mn02 | sins_8k | one-shot | 6/h | 88.4% | 93.8% | 6.2 (84) | home 6.2 (7.4) | 93.3% | 98.0% | 0.929 |
| mn02 | sins_8k | one-shot | 12/h | 89.9% | 94.8% | 10.0 (136) | home 10.0 (11.5) | 93.5% | 96.9% | 0.933 |
| mn02 | sins_8k | n-shots | 0.5/h | 80.1% | 87.5% | 1.6 (22) | home 1.6 (2.3) | 89.9% | 99.7% | 0.888 |
| mn02 | sins_8k | n-shots | 1/h | 83.1% | 89.7% | 3.2 (44) | home 3.2 (4.2) | 91.2% | 99.2% | 0.904 |
| mn02 | sins_8k | n-shots | 3/h | 86.3% | 92.0% | 4.7 (64) | home 4.7 (5.8) | 92.6% | 98.7% | 0.921 |
| mn02 | sins_8k | n-shots | 6/h | 87.9% | 93.4% | 6.0 (81) | home 6.0 (7.2) | 93.0% | 97.9% | 0.926 |
| mn02 | sins_8k | n-shots | 12/h | 89.7% | 94.5% | 9.4 (127) | home 9.4 (10.8) | 93.5% | 97.0% | 0.933 |
| mn02 | sins_8k | fixed | 0.5/h | 66.6% | 73.6% | 1.0 (13) | home 1.0 (1.5) | 83.2% | 99.8% | 0.799 |
| mn02 | sins_8k | fixed | 1/h | 73.3% | 79.0% | 2.7 (36) | home 2.7 (3.5) | 86.3% | 99.0% | 0.842 |
| mn02 | sins_8k | fixed | 3/h | 76.3% | 81.2% | 3.7 (50) | home 3.7 (4.7) | 87.7% | 98.8% | 0.861 |
| mn02 | sins_8k | fixed | 6/h | 79.0% | 84.0% | 6.3 (85) | home 6.3 (7.5) | 88.7% | 98.0% | 0.875 |
| mn02 | sins_8k | fixed | 12/h | 80.4% | 85.2% | 9.5 (129) | home 9.5 (11.0) | 89.1% | 97.3% | 0.880 |
| mn04 | asc_full | one-shot | 0.5/h | 36.3% | 39.5% | 1.2 (4) | home 9.2 (29.1) | 68.1% | 99.7% | 0.532 |
| mn04 | asc_full | one-shot | 1/h | 36.3% | 39.5% | 1.2 (4) | home 9.2 (29.1) | 68.1% | 99.7% | 0.532 |
| mn04 | asc_full | one-shot | 3/h | 49.7% | 53.6% | 2.2 (7) | home 9.2 (29.1) | 74.7% | 99.3% | 0.662 |
| mn04 | asc_full | one-shot | 6/h | 55.4% | 59.9% | 3.4 (11) | city_center 9.2 (29.1) | 77.2% | 98.3% | 0.708 |
| mn04 | asc_full | one-shot | 12/h | 60.0% | 65.1% | 8.6 (28) | bus 23.1 (48.5) | 79.1% | 97.1% | 0.742 |
| mn04 | asc_full | n-shots | 0.5/h | 36.9% | 40.5% | 1.2 (4) | home 9.2 (29.1) | 68.4% | 99.7% | 0.539 |
| mn04 | asc_full | n-shots | 1/h | 36.9% | 40.5% | 1.2 (4) | home 9.2 (29.1) | 68.4% | 99.7% | 0.539 |
| mn04 | asc_full | n-shots | 3/h | 49.4% | 53.6% | 2.5 (8) | home 9.2 (29.1) | 74.5% | 99.3% | 0.659 |
| mn04 | asc_full | n-shots | 6/h | 54.3% | 59.0% | 3.4 (11) | city_center 9.2 (29.1) | 76.7% | 98.3% | 0.700 |
| mn04 | asc_full | n-shots | 12/h | 59.3% | 64.6% | 8.3 (27) | bus 23.1 (48.5) | 78.8% | 97.2% | 0.737 |
| mn04 | asc_full | fixed | 0.5/h | 24.2% | 26.6% | 0.9 (3) | city_center 4.6 (21.9) | 62.1% | 100.0% | 0.390 |
| mn04 | asc_full | fixed | 1/h | 24.2% | 26.6% | 0.9 (3) | city_center 4.6 (21.9) | 62.1% | 100.0% | 0.390 |
| mn04 | asc_full | fixed | 3/h | 40.5% | 44.2% | 3.1 (10) | city_center 9.2 (29.1) | 70.2% | 99.9% | 0.577 |
| mn04 | asc_full | fixed | 6/h | 45.5% | 49.6% | 5.8 (19) | bus 13.8 (35.8) | 72.6% | 99.2% | 0.624 |
| mn04 | asc_full | fixed | 12/h | 49.6% | 54.2% | 8.6 (28) | bus 23.1 (48.5) | 74.4% | 98.2% | 0.659 |
| mn04 | sins_8k | one-shot | 0.5/h | 64.1% | 76.8% | 0.8 (11) | home 0.8 (1.3) | 82.0% | 99.8% | 0.780 |
| mn04 | sins_8k | one-shot | 1/h | 65.1% | 78.4% | 1.1 (15) | home 1.1 (1.7) | 82.4% | 99.4% | 0.787 |
| mn04 | sins_8k | one-shot | 3/h | 73.1% | 86.0% | 2.7 (37) | home 2.7 (3.6) | 86.3% | 99.1% | 0.842 |
| mn04 | sins_8k | one-shot | 6/h | 77.5% | 88.9% | 5.0 (68) | home 5.0 (6.1) | 88.1% | 98.3% | 0.867 |
| mn04 | sins_8k | one-shot | 12/h | 81.0% | 91.9% | 7.8 (106) | home 7.8 (9.2) | 89.3% | 97.1% | 0.883 |
| mn04 | sins_8k | n-shots | 0.5/h | 65.7% | 78.3% | 0.8 (11) | home 0.8 (1.3) | 82.8% | 99.8% | 0.792 |
| mn04 | sins_8k | n-shots | 1/h | 68.6% | 80.8% | 1.1 (15) | home 1.1 (1.7) | 84.1% | 99.4% | 0.811 |
| mn04 | sins_8k | n-shots | 3/h | 74.0% | 86.0% | 2.7 (36) | home 2.7 (3.5) | 86.7% | 99.2% | 0.847 |
| mn04 | sins_8k | n-shots | 6/h | 77.2% | 88.6% | 4.9 (67) | home 4.9 (6.0) | 88.0% | 98.4% | 0.865 |
| mn04 | sins_8k | n-shots | 12/h | 81.7% | 91.4% | 7.8 (106) | home 7.8 (9.2) | 89.6% | 97.1% | 0.887 |
| mn04 | sins_8k | fixed | 0.5/h | 53.7% | 62.4% | 1.0 (14) | home 1.0 (1.6) | 76.8% | 99.8% | 0.699 |
| mn04 | sins_8k | fixed | 1/h | 59.6% | 69.3% | 1.5 (20) | home 1.5 (2.1) | 79.7% | 99.6% | 0.745 |
| mn04 | sins_8k | fixed | 3/h | 66.4% | 76.6% | 2.9 (40) | home 2.9 (3.8) | 82.8% | 98.8% | 0.794 |
| mn04 | sins_8k | fixed | 6/h | 68.8% | 78.7% | 5.2 (71) | home 5.2 (6.4) | 83.7% | 98.0% | 0.809 |
| mn04 | sins_8k | fixed | 12/h | 73.3% | 81.6% | 9.1 (124) | home 9.1 (10.6) | 85.6% | 97.1% | 0.835 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 20.3% | 22.8% | 1.2 (4) | tram 9.2 (29.1) | 60.0% | 98.5% | 0.337 |
| mn02-int8 | asc_full | one-shot | 1/h | 20.3% | 22.8% | 1.2 (4) | tram 9.2 (29.1) | 60.0% | 98.5% | 0.337 |
| mn02-int8 | asc_full | one-shot | 3/h | 36.1% | 40.5% | 2.8 (9) | tram 13.8 (35.8) | 67.6% | 97.6% | 0.527 |
| mn02-int8 | asc_full | one-shot | 6/h | 44.1% | 49.1% | 7.4 (24) | tram 32.3 (60.7) | 71.4% | 97.1% | 0.607 |
| mn02-int8 | asc_full | one-shot | 12/h | 48.6% | 55.0% | 11.4 (37) | tram 46.2 (78.3) | 73.2% | 95.6% | 0.644 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 20.7% | 24.4% | 1.2 (4) | tram 9.2 (29.1) | 60.1% | 98.0% | 0.341 |
| mn02-int8 | asc_full | n-shots | 1/h | 20.7% | 24.4% | 1.2 (4) | tram 9.2 (29.1) | 60.1% | 98.0% | 0.341 |
| mn02-int8 | asc_full | n-shots | 3/h | 35.6% | 40.2% | 3.1 (10) | tram 13.8 (35.8) | 67.5% | 98.1% | 0.522 |
| mn02-int8 | asc_full | n-shots | 6/h | 43.3% | 47.7% | 7.4 (24) | tram 32.3 (60.7) | 71.2% | 97.9% | 0.600 |
| mn02-int8 | asc_full | n-shots | 12/h | 48.5% | 54.6% | 11.7 (38) | tram 50.8 (84.0) | 73.1% | 95.6% | 0.643 |
| mn02-int8 | asc_full | fixed | 0.5/h | 14.1% | 17.3% | 0.0 (0) | beach 0.0 (13.8) | 57.0% | 99.3% | 0.248 |
| mn02-int8 | asc_full | fixed | 1/h | 14.1% | 17.3% | 0.0 (0) | beach 0.0 (13.8) | 57.0% | 99.3% | 0.248 |
| mn02-int8 | asc_full | fixed | 3/h | 32.2% | 35.7% | 3.1 (10) | tram 13.8 (35.8) | 65.9% | 98.6% | 0.485 |
| mn02-int8 | asc_full | fixed | 6/h | 37.5% | 41.7% | 6.2 (20) | bus 18.5 (42.2) | 68.4% | 97.9% | 0.543 |
| mn02-int8 | asc_full | fixed | 12/h | 40.8% | 46.3% | 8.6 (28) | tram 27.7 (54.7) | 69.9% | 97.6% | 0.575 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 77.8% | 85.3% | 1.0 (14) | home 1.0 (1.6) | 88.9% | 99.9% | 0.875 |
| mn02-int8 | sins_8k | one-shot | 1/h | 80.7% | 88.0% | 1.3 (17) | home 1.3 (1.9) | 90.3% | 99.9% | 0.893 |
| mn02-int8 | sins_8k | one-shot | 3/h | 84.7% | 91.7% | 2.0 (27) | home 2.0 (2.7) | 92.2% | 99.6% | 0.916 |
| mn02-int8 | sins_8k | one-shot | 6/h | 87.1% | 93.8% | 4.8 (65) | home 4.8 (5.9) | 93.0% | 98.8% | 0.926 |
| mn02-int8 | sins_8k | one-shot | 12/h | 89.7% | 95.9% | 8.7 (118) | home 8.7 (10.1) | 93.7% | 97.5% | 0.935 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 77.6% | 85.0% | 1.0 (14) | home 1.0 (1.6) | 88.8% | 100.0% | 0.874 |
| mn02-int8 | sins_8k | n-shots | 1/h | 81.3% | 88.9% | 1.5 (21) | home 1.5 (2.2) | 90.6% | 99.9% | 0.896 |
| mn02-int8 | sins_8k | n-shots | 3/h | 85.0% | 92.1% | 2.8 (38) | home 2.8 (3.7) | 92.2% | 99.4% | 0.916 |
| mn02-int8 | sins_8k | n-shots | 6/h | 88.0% | 94.2% | 4.5 (61) | home 4.5 (5.6) | 93.3% | 98.4% | 0.929 |
| mn02-int8 | sins_8k | n-shots | 12/h | 90.1% | 96.0% | 7.9 (107) | home 7.9 (9.3) | 93.8% | 97.4% | 0.936 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 66.1% | 72.4% | 0.6 (8) | home 0.6 (1.1) | 83.0% | 99.9% | 0.796 |
| mn02-int8 | sins_8k | fixed | 1/h | 74.4% | 80.6% | 1.4 (19) | home 1.4 (2.1) | 87.1% | 99.8% | 0.853 |
| mn02-int8 | sins_8k | fixed | 3/h | 75.8% | 82.0% | 3.1 (42) | home 3.1 (4.0) | 87.6% | 99.3% | 0.860 |
| mn02-int8 | sins_8k | fixed | 6/h | 78.3% | 84.3% | 4.8 (65) | home 4.8 (5.9) | 88.5% | 98.3% | 0.872 |
| mn02-int8 | sins_8k | fixed | 12/h | 79.5% | 85.1% | 6.3 (85) | home 6.3 (7.5) | 88.9% | 97.9% | 0.878 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 35.5% | 39.2% | 1.2 (4) | tram 9.2 (29.1) | 67.7% | 99.7% | 0.524 |
| mn04-int8 | asc_full | one-shot | 1/h | 35.5% | 39.2% | 1.2 (4) | tram 9.2 (29.1) | 67.7% | 99.7% | 0.524 |
| mn04-int8 | asc_full | one-shot | 3/h | 48.3% | 52.7% | 1.5 (5) | tram 9.2 (29.1) | 74.1% | 99.7% | 0.651 |
| mn04-int8 | asc_full | one-shot | 6/h | 52.9% | 59.0% | 3.4 (11) | bus 9.2 (29.1) | 75.9% | 98.0% | 0.687 |
| mn04-int8 | asc_full | one-shot | 12/h | 58.8% | 65.2% | 8.6 (28) | bus 46.2 (78.3) | 78.4% | 96.8% | 0.731 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 34.3% | 38.1% | 1.2 (4) | tram 9.2 (29.1) | 67.1% | 99.7% | 0.510 |
| mn04-int8 | asc_full | n-shots | 1/h | 34.3% | 38.1% | 1.2 (4) | tram 9.2 (29.1) | 67.1% | 99.7% | 0.510 |
| mn04-int8 | asc_full | n-shots | 3/h | 47.1% | 51.6% | 1.5 (5) | tram 9.2 (29.1) | 73.5% | 99.7% | 0.640 |
| mn04-int8 | asc_full | n-shots | 6/h | 52.3% | 58.6% | 3.4 (11) | bus 9.2 (29.1) | 75.6% | 97.9% | 0.682 |
| mn04-int8 | asc_full | n-shots | 12/h | 58.4% | 64.8% | 8.9 (29) | bus 46.2 (78.3) | 78.3% | 96.9% | 0.729 |
| mn04-int8 | asc_full | fixed | 0.5/h | 26.7% | 30.5% | 1.2 (4) | bus 4.6 (21.9) | 63.3% | 99.8% | 0.421 |
| mn04-int8 | asc_full | fixed | 1/h | 26.7% | 30.5% | 1.2 (4) | bus 4.6 (21.9) | 63.3% | 99.8% | 0.421 |
| mn04-int8 | asc_full | fixed | 3/h | 38.1% | 42.0% | 2.2 (7) | city_center 9.2 (29.1) | 69.0% | 99.5% | 0.551 |
| mn04-int8 | asc_full | fixed | 6/h | 44.0% | 48.5% | 4.3 (14) | bus 13.8 (35.8) | 71.7% | 98.8% | 0.609 |
| mn04-int8 | asc_full | fixed | 12/h | 49.4% | 54.2% | 10.2 (33) | bus 27.7 (54.7) | 74.1% | 97.5% | 0.656 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 62.5% | 75.2% | 0.6 (8) | home 0.6 (1.1) | 81.2% | 99.7% | 0.769 |
| mn04-int8 | sins_8k | one-shot | 1/h | 63.9% | 76.9% | 0.7 (10) | home 0.7 (1.2) | 81.9% | 99.7% | 0.779 |
| mn04-int8 | sins_8k | one-shot | 3/h | 73.9% | 86.8% | 2.1 (28) | home 2.1 (2.8) | 86.7% | 99.4% | 0.847 |
| mn04-int8 | sins_8k | one-shot | 6/h | 79.0% | 90.7% | 4.5 (61) | home 4.5 (5.6) | 88.8% | 98.2% | 0.876 |
| mn04-int8 | sins_8k | one-shot | 12/h | 83.6% | 93.2% | 8.5 (116) | home 8.5 (10.0) | 90.5% | 97.0% | 0.898 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 66.6% | 77.5% | 0.7 (10) | home 0.7 (1.2) | 83.2% | 99.8% | 0.799 |
| mn04-int8 | sins_8k | n-shots | 1/h | 71.7% | 81.9% | 1.6 (22) | home 1.6 (2.3) | 85.7% | 99.6% | 0.834 |
| mn04-int8 | sins_8k | n-shots | 3/h | 76.7% | 87.0% | 2.1 (29) | home 2.1 (2.9) | 88.1% | 99.4% | 0.866 |
| mn04-int8 | sins_8k | n-shots | 6/h | 79.6% | 90.2% | 4.7 (64) | home 4.7 (5.8) | 89.0% | 98.1% | 0.879 |
| mn04-int8 | sins_8k | n-shots | 12/h | 83.3% | 92.8% | 8.0 (108) | home 8.0 (9.3) | 90.6% | 97.5% | 0.899 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 57.5% | 66.5% | 0.8 (11) | home 0.8 (1.3) | 78.7% | 99.8% | 0.730 |
| mn04-int8 | sins_8k | fixed | 1/h | 63.9% | 71.9% | 1.5 (20) | home 1.5 (2.1) | 81.9% | 99.8% | 0.779 |
| mn04-int8 | sins_8k | fixed | 3/h | 66.9% | 76.4% | 2.5 (34) | home 2.5 (3.3) | 83.1% | 99.1% | 0.799 |
| mn04-int8 | sins_8k | fixed | 6/h | 71.1% | 80.2% | 4.2 (57) | home 4.2 (5.2) | 85.0% | 98.5% | 0.826 |
| mn04-int8 | sins_8k | fixed | 12/h | 75.9% | 83.1% | 7.7 (104) | home 7.7 (9.0) | 87.1% | 97.7% | 0.854 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 30.6% / 2.8 | 30.3% / 2.8 | 20.5% / 1.8 |
| mn02 | asc_full | 1/h | 30.6% / 2.8 | 30.3% / 2.8 | 20.5% / 1.8 |
| mn02 | asc_full | 3/h | 40.7% / 3.1 | 40.7% / 4.0 | 34.1% / 3.4 |
| mn02 | asc_full | 6/h | 46.0% / 7.4 | 45.3% / 9.5 | 39.1% / 6.8 |
| mn02 | asc_full | 12/h | 51.5% / 12.0 | 51.2% / 12.0 | 42.8% / 12.3 |
| mn02 | sins_8k | 0.5/h | 80.9% / 1.6 | 80.1% / 1.6 | 66.6% / 1.0 |
| mn02 | sins_8k | 1/h | 83.1% / 3.2 | 83.1% / 3.2 | 73.3% / 2.7 |
| mn02 | sins_8k | 3/h | 86.4% / 4.6 | 86.3% / 4.7 | 76.3% / 3.7 |
| mn02 | sins_8k | 6/h | 88.4% / 6.2 | 87.9% / 6.0 | 79.0% / 6.3 |
| mn02 | sins_8k | 12/h | 89.9% / 10.0 | 89.7% / 9.4 | 80.4% / 9.5 |
| mn02-int8 | asc_full | 0.5/h | 20.3% / 1.2 | 20.7% / 1.2 | 14.1% / 0.0 |
| mn02-int8 | asc_full | 1/h | 20.3% / 1.2 | 20.7% / 1.2 | 14.1% / 0.0 |
| mn02-int8 | asc_full | 3/h | 36.1% / 2.8 | 35.6% / 3.1 | 32.2% / 3.1 |
| mn02-int8 | asc_full | 6/h | 44.1% / 7.4 | 43.3% / 7.4 | 37.5% / 6.2 |
| mn02-int8 | asc_full | 12/h | 48.6% / 11.4 | 48.5% / 11.7 | 40.8% / 8.6 |
| mn02-int8 | sins_8k | 0.5/h | 77.8% / 1.0 | 77.6% / 1.0 | 66.1% / 0.6 |
| mn02-int8 | sins_8k | 1/h | 80.7% / 1.3 | 81.3% / 1.5 | 74.4% / 1.4 |
| mn02-int8 | sins_8k | 3/h | 84.7% / 2.0 | 85.0% / 2.8 | 75.8% / 3.1 |
| mn02-int8 | sins_8k | 6/h | 87.1% / 4.8 | 88.0% / 4.5 | 78.3% / 4.8 |
| mn02-int8 | sins_8k | 12/h | 89.7% / 8.7 | 90.1% / 7.9 | 79.5% / 6.3 |
| mn04 | asc_full | 0.5/h | 36.3% / 1.2 | 36.9% / 1.2 | 24.2% / 0.9 |
| mn04 | asc_full | 1/h | 36.3% / 1.2 | 36.9% / 1.2 | 24.2% / 0.9 |
| mn04 | asc_full | 3/h | 49.7% / 2.2 | 49.4% / 2.5 | 40.5% / 3.1 |
| mn04 | asc_full | 6/h | 55.4% / 3.4 | 54.3% / 3.4 | 45.5% / 5.8 |
| mn04 | asc_full | 12/h | 60.0% / 8.6 | 59.3% / 8.3 | 49.6% / 8.6 |
| mn04 | sins_8k | 0.5/h | 64.1% / 0.8 | 65.7% / 0.8 | 53.7% / 1.0 |
| mn04 | sins_8k | 1/h | 65.1% / 1.1 | 68.6% / 1.1 | 59.6% / 1.5 |
| mn04 | sins_8k | 3/h | 73.1% / 2.7 | 74.0% / 2.7 | 66.4% / 2.9 |
| mn04 | sins_8k | 6/h | 77.5% / 5.0 | 77.2% / 4.9 | 68.8% / 5.2 |
| mn04 | sins_8k | 12/h | 81.0% / 7.8 | 81.7% / 7.8 | 73.3% / 9.1 |
| mn04-int8 | asc_full | 0.5/h | 35.5% / 1.2 | 34.3% / 1.2 | 26.7% / 1.2 |
| mn04-int8 | asc_full | 1/h | 35.5% / 1.2 | 34.3% / 1.2 | 26.7% / 1.2 |
| mn04-int8 | asc_full | 3/h | 48.3% / 1.5 | 47.1% / 1.5 | 38.1% / 2.2 |
| mn04-int8 | asc_full | 6/h | 52.9% / 3.4 | 52.3% / 3.4 | 44.0% / 4.3 |
| mn04-int8 | asc_full | 12/h | 58.8% / 8.6 | 58.4% / 8.9 | 49.4% / 10.2 |
| mn04-int8 | sins_8k | 0.5/h | 62.5% / 0.6 | 66.6% / 0.7 | 57.5% / 0.8 |
| mn04-int8 | sins_8k | 1/h | 63.9% / 0.7 | 71.7% / 1.6 | 63.9% / 1.5 |
| mn04-int8 | sins_8k | 3/h | 73.9% / 2.1 | 76.7% / 2.1 | 66.9% / 2.5 |
| mn04-int8 | sins_8k | 6/h | 79.0% / 4.5 | 79.6% / 4.7 | 71.1% / 4.2 |
| mn04-int8 | sins_8k | 12/h | 83.6% / 8.5 | 83.3% / 8.0 | 75.9% / 7.7 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 35.8% | 45.3% | 3.3% | 2.75 s | 0.31 (1) | - | fireworks 19%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 37.3% | 38.4% | 2.5% | 2.69 s | 0.62 (2) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 30.4% | 35.5% | 0.7% | 3.30 s | 0.00 (0) | - | siren 6%, shout_yell 2%, alarm 1% |
| alarm | 1-of-1 | 51 | 35.3% | 49.0% | 0.0% | 4.39 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 1-of-1 | 120 | 33.3% | 38.3% | 0.0% | 4.44 s | 0.00 (0) | - | scream 14% |
| siren | 1-of-1 | 141 | 66.7% | 66.7% | 1.4% | 3.70 s | 0.00 (0) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.3% | 9.8% | 0.0% | 5.49 s | 1.85 (6) | - | gunshot 2%, fireworks 2%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 45.2% | 48.6% | 3.8% | 3.38 s | 0.00 (0) | - | gunshot 9%, fire 1% |
| dog_bark | 1-of-1 | 243 | 18.5% | 18.5% | 0.0% | 3.56 s | 0.00 (0) | Dog | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 35.8% | 45.3% | 3.3% | 2.75 s | 0.31 (1) | - | fireworks 19%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 37.3% | 38.4% | 2.5% | 2.69 s | 0.62 (2) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 30.4% | 35.2% | 0.7% | 3.30 s | 0.00 (0) | - | siren 5%, shout_yell 2%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 35.3% | 47.1% | 0.0% | 4.39 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 32.5% | 38.3% | 0.0% | 5.81 s | 0.00 (0) | - | scream 14% |
| siren | 2-of-2 | 141 | 63.8% | 63.8% | 0.0% | 5.82 s | 0.00 (0) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.3% | 9.8% | 0.0% | 5.49 s | 1.85 (6) | - | gunshot 2%, fireworks 2%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 45.2% | 48.6% | 3.8% | 3.38 s | 0.00 (0) | - | gunshot 9%, fire 1% |
| dog_bark | 1-of-1 | 243 | 18.5% | 18.5% | 0.0% | 3.56 s | 0.00 (0) | Dog | - |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 20.2% | 27.6% | 0.0% | 4.56 s | 0.31 (1) | - | fireworks 15%, glass_break 0% |
| explosion | 2-of-2 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | fireworks 6% |
| glass_break | 2-of-2 | 279 | 17.9% | 18.6% | 0.0% | 4.56 s | 0.31 (1) | - | gunshot 1% |
| scream | 2-of-2 | 273 | 15.8% | 20.5% | 0.0% | 5.26 s | 0.00 (0) | - | siren 5%, baby_cry 1%, shout_yell 0% |
| alarm | 2-of-2 | 51 | 19.6% | 31.4% | 0.0% | 6.76 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 32.5% | 35.0% | 0.0% | 5.81 s | 0.00 (0) | - | scream 6% |
| siren | 2-of-2 | 141 | 63.8% | 63.8% | 0.0% | 5.82 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 2-of-2 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 1.6% | 5.5% | 0.0% | 6.77 s | 0.92 (3) | - | fireworks 3%, gunshot 1% |
| fireworks | 2-of-2 | 210 | 42.4% | 43.3% | 0.0% | 5.11 s | 0.31 (1) | - | gunshot 3%, fire 1% |
| dog_bark | 2-of-2 | 243 | 6.6% | 6.6% | 0.0% | 5.86 s | 0.00 (0) | Dog | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.8% | 94.7% | 7.4% | 2.35 s | 0.00 (0) | Cap gun | fireworks 87%, explosion 47%, glass_break 29% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | fireworks 72%, gunshot 50%, glass_break 22% |
| glass_break | 1-of-1 | 279 | 89.6% | 92.8% | 13.6% | 2.20 s | 0.07 (1) | - | gunshot 11%, fireworks 10%, fire 3% |
| scream | 1-of-1 | 273 | 80.2% | 85.0% | 5.5% | 2.56 s | 0.00 (0) | - | baby_cry 30%, siren 21%, shout_yell 7% |
| alarm | 1-of-1 | 51 | 72.5% | 84.3% | 0.0% | 3.75 s | 1.25 (17) | Alarm, Buzzer | siren 47%, fire 2%, fireworks 2% |
| baby_cry | 1-of-1 | 120 | 96.7% | 97.5% | 5.0% | 3.23 s | 0.15 (2) | - | scream 29%, dog_bark 4%, siren 3% |
| siren | 1-of-1 | 141 | 99.3% | 99.3% | 2.8% | 3.14 s | 1.10 (15) | - | alarm 43%, fire 5%, scream 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 17.4% | 0.0% | nan s | 0.07 (1) | - | baby_cry 9%, scream 6%, alarm 3% |
| fire | 1-of-1 | 255 | 71.4% | 87.5% | 2.0% | 3.84 s | 0.37 (5) | - | fireworks 53%, explosion 34%, glass_break 8% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 12.4% | 2.35 s | 0.07 (1) | - | explosion 65%, fire 29%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 11.1% | 2.64 s | 0.07 (1) | - | siren 1% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.8% | 94.7% | 7.4% | 2.35 s | 0.00 (0) | Cap gun | fireworks 87%, explosion 47%, glass_break 29% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | fireworks 72%, gunshot 50%, glass_break 22% |
| glass_break | 1-of-1 | 279 | 89.6% | 92.1% | 13.6% | 2.20 s | 0.07 (1) | - | gunshot 11%, fireworks 10%, fire 3% |
| scream | 1-of-1 | 273 | 80.2% | 83.2% | 5.5% | 2.56 s | 0.00 (0) | - | siren 21%, baby_cry 17%, shout_yell 8% |
| alarm | 1-of-1 | 51 | 72.5% | 84.3% | 0.0% | 3.75 s | 1.25 (17) | Alarm, Buzzer | siren 47%, fire 2%, fireworks 2% |
| baby_cry | 2-of-2 | 120 | 94.2% | 95.8% | 0.0% | 5.54 s | 0.15 (2) | - | scream 29%, dog_bark 4%, siren 3% |
| siren | 1-of-1 | 141 | 99.3% | 99.3% | 2.8% | 3.14 s | 1.10 (15) | - | alarm 43%, scream 4%, fire 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 13.0% | 0.0% | 4.67 s | 0.00 (0) | - | scream 6%, baby_cry 4%, alarm 3% |
| fire | 2-of-2 | 255 | 72.2% | 88.6% | 0.0% | 6.22 s | 0.52 (7) | - | fireworks 53%, explosion 34%, glass_break 8% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 12.4% | 2.35 s | 0.07 (1) | - | explosion 65%, fire 29%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 11.1% | 2.64 s | 0.07 (1) | - | siren 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 66.3% | 82.3% | 0.0% | 4.47 s | 0.22 (3) | Cap gun | fireworks 79%, explosion 49%, glass_break 19% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 4.76 s | 0.15 (2) | - | gunshot 56%, fireworks 56%, glass_break 22% |
| glass_break | 2-of-2 | 279 | 59.9% | 63.1% | 0.0% | 4.33 s | 0.00 (0) | - | gunshot 6%, fireworks 6%, explosion 3% |
| scream | 2-of-2 | 273 | 60.1% | 64.5% | 0.0% | 4.33 s | 0.00 (0) | - | baby_cry 17%, siren 17%, shout_yell 8% |
| alarm | 2-of-2 | 51 | 72.5% | 84.3% | 0.0% | 6.24 s | 0.81 (11) | Alarm, Buzzer | siren 41%, fireworks 6%, explosion 2% |
| baby_cry | 2-of-2 | 120 | 94.2% | 95.8% | 0.0% | 5.54 s | 0.15 (2) | - | scream 27%, dog_bark 5%, siren 2% |
| siren | 2-of-2 | 141 | 96.5% | 96.5% | 0.0% | 5.40 s | 0.66 (9) | - | alarm 47%, fire 4%, explosion 3% |
| shout_yell | 2-of-2 | 69 | 1.4% | 7.2% | 0.0% | 4.67 s | 0.00 (0) | - | baby_cry 4%, scream 1%, alarm 1% |
| fire | 2-of-2 | 255 | 72.2% | 86.3% | 0.0% | 6.22 s | 0.52 (7) | - | fireworks 45%, explosion 31%, gunshot 6% |
| fireworks | 2-of-2 | 210 | 94.3% | 94.8% | 0.0% | 4.77 s | 0.00 (0) | - | explosion 73%, fire 29%, gunshot 25% |
| dog_bark | 2-of-2 | 243 | 88.5% | 88.5% | 0.0% | 4.78 s | 0.15 (2) | - | siren 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 47.3% | 3.3% | 2.60 s | 0.31 (1) | - | fireworks 5%, glass_break 4% |
| explosion | 1-of-1 | 18 | 11.1% | 33.3% | 0.0% | 3.37 s | 0.00 (0) | - | gunshot 11%, glass_break 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 66.7% | 68.1% | 4.3% | 2.48 s | 0.62 (2) | - | gunshot 6% |
| scream | 1-of-1 | 273 | 42.9% | 43.2% | 4.0% | 2.95 s | 0.00 (0) | - | shout_yell 7%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 23.5% | 31.4% | 0.0% | 4.20 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 1-of-1 | 120 | 60.0% | 64.2% | 0.0% | 3.87 s | 0.00 (0) | - | scream 17% |
| siren | 1-of-1 | 141 | 62.4% | 64.5% | 2.8% | 3.76 s | 0.00 (0) | - | alarm 6%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 3.95 s | 0.00 (0) | - | scream 7%, gunshot 1% |
| fire | 1-of-1 | 255 | 3.9% | 8.2% | 0.0% | 4.66 s | 0.31 (1) | - | gunshot 4%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 24.8% | 31.0% | 2.4% | 3.31 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 17.7% | 18.5% | 1.6% | 3.27 s | 0.00 (0) | - | glass_break 0%, scream 0% |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 50.6% | 3.3% | 2.60 s | 0.31 (1) | - | fireworks 16%, glass_break 4% |
| explosion | 1-of-1 | 18 | 11.1% | 44.4% | 0.0% | 3.37 s | 0.00 (0) | - | fireworks 17%, gunshot 11%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 66.7% | 68.1% | 4.3% | 2.48 s | 0.62 (2) | - | gunshot 6% |
| scream | 1-of-1 | 273 | 42.9% | 43.2% | 4.0% | 2.95 s | 0.00 (0) | - | shout_yell 7% |
| alarm | 1-of-1 | 51 | 23.5% | 31.4% | 0.0% | 4.20 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 2-of-2 | 120 | 37.5% | 45.0% | 0.0% | 5.93 s | 0.00 (0) | - | scream 17% |
| siren | 1-of-1 | 141 | 62.4% | 64.5% | 2.8% | 3.76 s | 0.00 (0) | - | alarm 6%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 3.95 s | 0.00 (0) | - | scream 7%, gunshot 1% |
| fire | 1-of-1 | 255 | 3.9% | 8.2% | 0.0% | 4.66 s | 0.31 (1) | - | gunshot 4%, glass_break 2%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 43.3% | 46.2% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 17.7% | 18.5% | 1.6% | 3.27 s | 0.00 (0) | - | glass_break 0%, scream 0% |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.4% | 30.9% | 0.0% | 4.53 s | 0.00 (0) | - | fireworks 16%, glass_break 1% |
| explosion | 2-of-2 | 18 | 16.7% | 33.3% | 0.0% | 4.90 s | 0.00 (0) | - | fireworks 17%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 35.5% | 36.9% | 0.0% | 4.43 s | 0.62 (2) | - | gunshot 2% |
| scream | 2-of-2 | 273 | 21.2% | 21.2% | 0.0% | 4.79 s | 0.00 (0) | - | shout_yell 1% |
| alarm | 2-of-2 | 51 | 19.6% | 21.6% | 0.0% | 6.66 s | 0.00 (0) | Buzzer | siren 2% |
| baby_cry | 2-of-2 | 120 | 37.5% | 41.7% | 0.0% | 5.93 s | 0.00 (0) | - | scream 8% |
| siren | 2-of-2 | 141 | 50.4% | 52.5% | 0.0% | 5.92 s | 0.00 (0) | - | alarm 2% |
| shout_yell | 2-of-2 | 69 | 1.4% | 4.3% | 0.0% | 6.85 s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 2.4% | 3.1% | 0.0% | 6.54 s | 0.31 (1) | - | glass_break 1%, gunshot 0%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 43.3% | 44.3% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 4%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 10.3% | 10.3% | 0.0% | 5.71 s | 0.00 (0) | - | - |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 10.3% | 77.4% | 1.6% | 2.16 s | 0.00 (0) | - | fireworks 61%, explosion 36%, glass_break 6% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 39%, fire 6% |
| glass_break | 1-of-1 | 279 | 78.9% | 81.0% | 9.3% | 2.32 s | 0.00 (0) | - | fireworks 3%, explosion 3%, alarm 1% |
| scream | 1-of-1 | 273 | 72.5% | 72.9% | 5.5% | 2.48 s | 0.00 (0) | - | shout_yell 14%, siren 3% |
| alarm | 1-of-1 | 51 | 66.7% | 68.6% | 0.0% | 4.03 s | 0.07 (1) | Beep, bleep | siren 24% |
| baby_cry | 1-of-1 | 120 | 44.2% | 50.0% | 0.0% | 4.25 s | 0.00 (0) | - | scream 8% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 3.5% | 3.14 s | 0.37 (5) | - | alarm 22%, explosion 3%, fire 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 5.00 s | 0.15 (2) | - | scream 4%, baby_cry 1%, siren 1% |
| fire | 1-of-1 | 255 | 46.3% | 73.3% | 0.0% | 4.04 s | 0.37 (5) | - | explosion 37%, fireworks 25%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 96.2% | 96.7% | 11.9% | 2.35 s | 0.00 (0) | - | explosion 51%, fire 4%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 97.9% | 97.9% | 12.8% | 2.51 s | 0.07 (1) | - | - |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.0% | 80.2% | 0.0% | 4.55 s | 0.00 (0) | - | fireworks 61%, explosion 36%, glass_break 6% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 39%, fire 6% |
| glass_break | 1-of-1 | 279 | 78.9% | 81.0% | 9.3% | 2.32 s | 0.00 (0) | - | fireworks 3%, explosion 3%, alarm 1% |
| scream | 1-of-1 | 273 | 72.5% | 73.6% | 5.5% | 2.48 s | 0.00 (0) | - | shout_yell 18%, baby_cry 5%, siren 3% |
| alarm | 1-of-1 | 51 | 66.7% | 68.6% | 0.0% | 4.03 s | 0.07 (1) | Beep, bleep | siren 24% |
| baby_cry | 2-of-2 | 120 | 73.3% | 74.2% | 0.0% | 5.73 s | 0.00 (0) | - | scream 8% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 3.5% | 3.14 s | 0.37 (5) | - | alarm 22%, explosion 3%, fire 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 17.4% | 0.0% | 5.74 s | 0.15 (2) | - | scream 4%, baby_cry 3%, siren 1% |
| fire | 1-of-1 | 255 | 46.3% | 73.3% | 0.0% | 4.04 s | 0.37 (5) | - | explosion 37%, fireworks 25%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 96.2% | 97.1% | 11.9% | 2.35 s | 0.00 (0) | - | explosion 51%, fire 4%, gunshot 3% |
| dog_bark | 1-of-1 | 243 | 97.9% | 97.9% | 12.8% | 2.51 s | 0.07 (1) | - | - |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.0% | 67.5% | 0.0% | 4.55 s | 0.00 (0) | - | fireworks 44%, explosion 26%, glass_break 9% |
| explosion | 2-of-2 | 18 | 94.4% | 94.4% | 0.0% | 4.74 s | 0.22 (3) | - | fireworks 28%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 59.9% | 61.3% | 0.0% | 4.45 s | 0.44 (6) | - | explosion 2%, fireworks 1%, gunshot 0% |
| scream | 2-of-2 | 273 | 50.5% | 51.6% | 0.0% | 4.31 s | 0.00 (0) | - | shout_yell 18%, baby_cry 5% |
| alarm | 2-of-2 | 51 | 51.0% | 56.9% | 0.0% | 6.44 s | 0.00 (0) | Beep, bleep | siren 24%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 73.3% | 74.2% | 0.0% | 5.73 s | 0.00 (0) | - | scream 5% |
| siren | 2-of-2 | 141 | 90.8% | 90.8% | 0.0% | 5.56 s | 0.15 (2) | - | alarm 13%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 14.5% | 0.0% | 5.74 s | 0.15 (2) | - | scream 3%, baby_cry 3%, explosion 1% |
| fire | 2-of-2 | 255 | 38.0% | 58.0% | 0.0% | 6.36 s | 0.22 (3) | - | explosion 25%, fireworks 10%, glass_break 2% |
| fireworks | 2-of-2 | 210 | 90.5% | 93.8% | 0.0% | 4.75 s | 0.00 (0) | - | explosion 50%, gunshot 3%, fire 2% |
| dog_bark | 2-of-2 | 243 | 92.2% | 92.2% | 0.0% | 4.78 s | 0.29 (4) | - | - |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 18.9% | 21.8% | 2.5% | 3.11 s | 0.92 (3) | - | fireworks 2%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 30.1% | 30.1% | 1.1% | 2.85 s | 0.31 (1) | - | - |
| scream | 1-of-1 | 273 | 27.5% | 29.7% | 1.8% | 3.30 s | 0.00 (0) | - | shout_yell 6%, siren 2% |
| alarm | 1-of-1 | 51 | 15.7% | 23.5% | 0.0% | 4.28 s | 0.00 (0) | Alarm | siren 8% |
| baby_cry | 1-of-1 | 120 | 21.7% | 32.5% | 0.0% | 5.18 s | 0.00 (0) | - | scream 22% |
| siren | 1-of-1 | 141 | 51.8% | 51.8% | 0.0% | 3.94 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.7% | 7.8% | 0.0% | 5.34 s | 0.00 (0) | - | glass_break 1%, gunshot 0% |
| fireworks | 1-of-1 | 210 | 22.4% | 25.7% | 2.4% | 3.42 s | 0.00 (0) | - | gunshot 2%, glass_break 1%, fire 1% |
| dog_bark | 1-of-1 | 243 | 4.1% | 4.1% | 0.0% | 3.78 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 18.9% | 29.2% | 2.5% | 3.11 s | 0.92 (3) | - | fireworks 13%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 30.1% | 30.1% | 1.1% | 2.85 s | 0.31 (1) | - | - |
| scream | 1-of-1 | 273 | 27.5% | 29.7% | 1.8% | 3.30 s | 0.00 (0) | - | shout_yell 6%, siren 2% |
| alarm | 1-of-1 | 51 | 15.7% | 23.5% | 0.0% | 4.28 s | 0.00 (0) | Alarm | siren 8% |
| baby_cry | 2-of-2 | 120 | 6.7% | 25.0% | 0.0% | 5.80 s | 0.00 (0) | - | scream 22% |
| siren | 1-of-1 | 141 | 51.8% | 51.8% | 0.0% | 3.94 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.7% | 7.8% | 0.0% | 5.34 s | 0.00 (0) | - | glass_break 1%, gunshot 0% |
| fireworks | 2-of-2 | 210 | 34.3% | 36.7% | 0.0% | 4.98 s | 0.00 (0) | - | gunshot 2%, glass_break 1%, fire 1% |
| dog_bark | 1-of-1 | 243 | 4.1% | 4.1% | 0.0% | 3.78 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 7.8% | 21.0% | 0.0% | 4.69 s | 0.00 (0) | - | fireworks 13%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | glass_break 11% |
| glass_break | 2-of-2 | 279 | 16.5% | 16.5% | 0.0% | 4.34 s | 0.00 (0) | - | - |
| scream | 2-of-2 | 273 | 17.2% | 18.7% | 0.0% | 5.10 s | 0.00 (0) | - | shout_yell 3%, siren 1% |
| alarm | 2-of-2 | 51 | 7.8% | 13.7% | 0.0% | 6.62 s | 0.00 (0) | Alarm | siren 6% |
| baby_cry | 2-of-2 | 120 | 6.7% | 20.8% | 0.0% | 5.80 s | 0.00 (0) | - | scream 16% |
| siren | 2-of-2 | 141 | 45.4% | 45.4% | 0.0% | 5.91 s | 0.00 (0) | - | alarm 1% |
| shout_yell | 2-of-2 | 69 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| fire | 2-of-2 | 255 | 1.6% | 1.6% | 0.0% | 6.84 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 34.3% | 35.2% | 0.0% | 4.98 s | 0.00 (0) | - | glass_break 1%, fire 0% |
| dog_bark | 2-of-2 | 243 | 2.1% | 2.1% | 0.0% | 5.58 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 59.7% | 89.3% | 5.8% | 2.63 s | 0.00 (0) | Burst, pop | fireworks 74%, glass_break 40%, explosion 36% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | gunshot 50%, fireworks 33%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 91.0% | 12.2% | 2.25 s | 0.07 (1) | - | gunshot 6%, fireworks 4%, explosion 1% |
| scream | 1-of-1 | 273 | 92.7% | 93.0% | 10.3% | 2.33 s | 0.07 (1) | - | shout_yell 33%, baby_cry 29%, siren 15% |
| alarm | 1-of-1 | 51 | 56.9% | 82.4% | 0.0% | 3.78 s | 0.29 (4) | Alarm, Beep, bleep | siren 43%, dog_bark 2% |
| baby_cry | 1-of-1 | 120 | 95.0% | 95.8% | 4.2% | 3.16 s | 0.00 (0) | - | scream 54%, glass_break 2%, siren 2% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 2.8% | 3.14 s | 0.52 (7) | - | alarm 21%, scream 10%, fire 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 21.7% | 0.0% | 3.24 s | 0.15 (2) | - | scream 14%, baby_cry 9%, fire 1% |
| fire | 1-of-1 | 255 | 63.1% | 74.5% | 1.6% | 3.86 s | 0.15 (2) | - | explosion 19%, fireworks 11%, glass_break 7% |
| fireworks | 1-of-1 | 210 | 93.8% | 97.1% | 11.0% | 2.44 s | 0.07 (1) | - | explosion 44%, fire 26%, glass_break 26% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.2% | 9.9% | 2.80 s | 0.00 (0) | - | siren 1% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 59.7% | 89.3% | 5.8% | 2.63 s | 0.00 (0) | Burst, pop | fireworks 74%, glass_break 40%, explosion 36% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | gunshot 50%, fireworks 33%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 91.0% | 12.2% | 2.25 s | 0.07 (1) | - | gunshot 6%, fireworks 4%, fire 2% |
| scream | 1-of-1 | 273 | 92.7% | 93.0% | 10.3% | 2.33 s | 0.07 (1) | - | shout_yell 33%, baby_cry 26%, siren 15% |
| alarm | 1-of-1 | 51 | 56.9% | 82.4% | 0.0% | 3.78 s | 0.29 (4) | Alarm, Beep, bleep | siren 43%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 96.7% | 97.5% | 0.0% | 5.31 s | 0.15 (2) | - | scream 54%, glass_break 2%, siren 2% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 2.8% | 3.14 s | 0.52 (7) | - | alarm 21%, scream 10%, fire 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 23.2% | 0.0% | 3.24 s | 0.15 (2) | - | scream 14%, baby_cry 13% |
| fire | 2-of-2 | 255 | 66.7% | 79.6% | 0.0% | 6.12 s | 0.29 (4) | - | explosion 19%, fireworks 11%, glass_break 7% |
| fireworks | 1-of-1 | 210 | 93.8% | 97.1% | 11.0% | 2.44 s | 0.07 (1) | - | explosion 44%, fire 36%, glass_break 26% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.2% | 9.9% | 2.80 s | 0.00 (0) | - | siren 1% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 64.6% | 82.7% | 0.0% | 4.51 s | 0.15 (2) | Burst, pop | fireworks 75%, explosion 37%, glass_break 37% |
| explosion | 2-of-2 | 18 | 83.3% | 83.3% | 0.0% | 4.64 s | 0.07 (1) | - | gunshot 72%, fireworks 28%, glass_break 22% |
| glass_break | 2-of-2 | 279 | 63.1% | 65.6% | 0.0% | 4.29 s | 0.00 (0) | - | gunshot 5%, fireworks 4%, fire 2% |
| scream | 2-of-2 | 273 | 75.5% | 75.8% | 0.0% | 4.31 s | 0.07 (1) | - | baby_cry 26%, shout_yell 15%, siren 12% |
| alarm | 2-of-2 | 51 | 51.0% | 80.4% | 0.0% | 6.25 s | 0.29 (4) | Alarm, Beep, bleep | siren 45%, dog_bark 4% |
| baby_cry | 2-of-2 | 120 | 96.7% | 97.5% | 0.0% | 5.31 s | 0.15 (2) | - | scream 48%, dog_bark 4% |
| siren | 2-of-2 | 141 | 96.5% | 97.9% | 0.0% | 5.44 s | 0.15 (2) | - | alarm 16%, scream 7%, dog_bark 6% |
| shout_yell | 2-of-2 | 69 | 2.9% | 21.7% | 0.0% | 5.26 s | 0.00 (0) | - | scream 16%, baby_cry 13% |
| fire | 2-of-2 | 255 | 66.7% | 78.4% | 0.0% | 6.12 s | 0.29 (4) | - | explosion 14%, fireworks 11%, gunshot 6% |
| fireworks | 2-of-2 | 210 | 91.4% | 93.3% | 0.0% | 4.75 s | 0.07 (1) | - | explosion 44%, fire 36%, gunshot 30% |
| dog_bark | 2-of-2 | 243 | 90.5% | 90.5% | 0.0% | 4.79 s | 0.22 (3) | - | - |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 39.5% | 50.2% | 3.3% | 2.63 s | 0.31 (1) | - | fireworks 23%, glass_break 3% |
| explosion | 1-of-1 | 18 | 5.6% | 33.3% | 0.0% | 3.96 s | 0.00 (0) | - | gunshot 22%, glass_break 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 62.4% | 64.2% | 3.9% | 2.47 s | 0.62 (2) | - | gunshot 5% |
| scream | 1-of-1 | 273 | 36.3% | 36.3% | 2.9% | 3.18 s | 0.00 (0) | - | shout_yell 4%, baby_cry 0%, siren 0% |
| alarm | 1-of-1 | 51 | 17.6% | 29.4% | 0.0% | 4.06 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 1-of-1 | 120 | 45.0% | 49.2% | 0.0% | 4.10 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 75.9% | 75.9% | 2.8% | 3.69 s | 0.00 (0) | - | alarm 5%, shout_yell 1%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 5.8% | 0.0% | nan s | 0.00 (0) | - | scream 4%, gunshot 1% |
| fire | 1-of-1 | 255 | 6.7% | 10.6% | 0.0% | 5.60 s | 0.31 (1) | - | gunshot 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 44.8% | 48.1% | 3.8% | 3.17 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 10.3% | 10.7% | 1.2% | 3.10 s | 0.00 (0) | - | glass_break 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 39.5% | 50.2% | 3.3% | 2.63 s | 0.31 (1) | - | fireworks 23%, glass_break 3% |
| explosion | 1-of-1 | 18 | 5.6% | 33.3% | 0.0% | 3.96 s | 0.00 (0) | - | gunshot 22%, glass_break 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 62.4% | 64.2% | 3.9% | 2.47 s | 0.62 (2) | - | gunshot 5% |
| scream | 1-of-1 | 273 | 36.3% | 36.3% | 2.9% | 3.18 s | 0.00 (0) | - | shout_yell 4%, siren 0% |
| alarm | 1-of-1 | 51 | 17.6% | 29.4% | 0.0% | 4.06 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 25.0% | 32.5% | 0.0% | 5.93 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 75.9% | 75.9% | 2.8% | 3.69 s | 0.00 (0) | - | alarm 5%, shout_yell 1%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 5.8% | 0.0% | nan s | 0.00 (0) | - | scream 4%, gunshot 1% |
| fire | 1-of-1 | 255 | 6.7% | 10.6% | 0.0% | 5.60 s | 0.31 (1) | - | gunshot 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 44.8% | 48.1% | 3.8% | 3.17 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 10.3% | 10.7% | 1.2% | 3.10 s | 0.00 (0) | - | glass_break 0% |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.4% | 38.3% | 0.0% | 4.60 s | 0.00 (0) | - | fireworks 29%, glass_break 2% |
| explosion | 2-of-2 | 18 | 0.0% | 27.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 17%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 40.5% | 41.6% | 0.0% | 4.40 s | 0.31 (1) | - | gunshot 1%, fireworks 1% |
| scream | 2-of-2 | 273 | 25.3% | 25.3% | 0.0% | 4.68 s | 0.00 (0) | - | shout_yell 3% |
| alarm | 2-of-2 | 51 | 21.6% | 33.3% | 0.0% | 6.46 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 25.0% | 31.7% | 0.0% | 5.93 s | 0.00 (0) | - | scream 11% |
| siren | 2-of-2 | 141 | 67.4% | 68.1% | 0.0% | 5.83 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 5.8% | 0.0% | 9.35 s | 0.00 (0) | - | scream 4% |
| fire | 2-of-2 | 255 | 4.3% | 5.9% | 0.0% | 6.37 s | 0.31 (1) | - | fireworks 1%, glass_break 1% |
| fireworks | 2-of-2 | 210 | 51.0% | 51.4% | 0.0% | 5.09 s | 0.62 (2) | - | gunshot 2%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 7.8% | 8.2% | 0.0% | 4.69 s | 0.00 (0) | - | fire 0% |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 13.6% | 78.6% | 1.2% | 2.86 s | 0.00 (0) | - | fireworks 62%, explosion 27%, glass_break 19% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 44%, glass_break 39% |
| glass_break | 1-of-1 | 279 | 88.5% | 88.5% | 11.1% | 2.31 s | 0.37 (5) | - | fireworks 3%, explosion 3%, fire 1% |
| scream | 1-of-1 | 273 | 61.5% | 62.3% | 4.4% | 2.60 s | 0.00 (0) | - | shout_yell 8%, siren 2%, alarm 0% |
| alarm | 1-of-1 | 51 | 68.6% | 74.5% | 0.0% | 4.22 s | 0.00 (0) | Alarm | siren 25% |
| baby_cry | 1-of-1 | 120 | 38.3% | 44.2% | 0.0% | 4.47 s | 0.00 (0) | - | scream 6% |
| siren | 1-of-1 | 141 | 93.6% | 93.6% | 3.5% | 3.14 s | 0.07 (1) | - | alarm 20%, explosion 2%, scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 39.2% | 67.8% | 0.0% | 4.14 s | 0.15 (2) | - | explosion 36%, fireworks 17%, glass_break 11% |
| fireworks | 1-of-1 | 210 | 96.2% | 97.6% | 10.5% | 2.38 s | 0.00 (0) | - | explosion 48%, glass_break 9%, fire 3% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 10.7% | 2.67 s | 0.07 (1) | - | - |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 47.3% | 88.1% | 0.0% | 4.66 s | 0.07 (1) | - | fireworks 62%, explosion 27%, glass_break 19% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 44%, glass_break 39% |
| glass_break | 1-of-1 | 279 | 88.5% | 89.2% | 11.1% | 2.31 s | 0.37 (5) | - | fireworks 3%, explosion 3%, gunshot 1% |
| scream | 1-of-1 | 273 | 61.5% | 65.6% | 4.4% | 2.60 s | 0.00 (0) | - | shout_yell 26%, baby_cry 8%, siren 3% |
| alarm | 2-of-2 | 51 | 82.4% | 86.3% | 0.0% | 6.34 s | 0.00 (0) | Alarm | siren 27% |
| baby_cry | 2-of-2 | 120 | 78.3% | 79.2% | 0.0% | 5.46 s | 0.00 (0) | - | scream 6%, shout_yell 1% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 5.64 s | 0.37 (5) | - | alarm 21%, explosion 2%, scream 1% |
| shout_yell | 2-of-2 | 69 | 13.0% | 15.9% | 0.0% | 5.85 s | 0.52 (7) | - | baby_cry 3%, scream 1% |
| fire | 1-of-1 | 255 | 39.2% | 68.2% | 0.0% | 4.14 s | 0.15 (2) | - | explosion 36%, fireworks 17%, glass_break 11% |
| fireworks | 1-of-1 | 210 | 96.2% | 97.6% | 10.5% | 2.38 s | 0.00 (0) | - | explosion 48%, glass_break 9%, gunshot 5% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 10.7% | 2.67 s | 0.07 (1) | - | - |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 47.3% | 76.5% | 0.0% | 4.66 s | 0.07 (1) | - | fireworks 47%, explosion 16%, glass_break 15% |
| explosion | 2-of-2 | 18 | 88.9% | 88.9% | 0.0% | 4.69 s | 0.00 (0) | - | glass_break 28%, fireworks 22% |
| glass_break | 2-of-2 | 279 | 63.8% | 64.9% | 0.0% | 4.45 s | 0.22 (3) | - | fireworks 2%, gunshot 1%, fire 1% |
| scream | 2-of-2 | 273 | 48.0% | 52.0% | 0.0% | 4.29 s | 0.00 (0) | - | shout_yell 26%, baby_cry 8%, siren 3% |
| alarm | 2-of-2 | 51 | 82.4% | 86.3% | 0.0% | 6.34 s | 0.00 (0) | Alarm | siren 27%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 78.3% | 79.2% | 0.0% | 5.46 s | 0.00 (0) | - | scream 6%, shout_yell 1% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 5.64 s | 0.37 (5) | - | alarm 21%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 13.0% | 15.9% | 0.0% | 5.85 s | 0.52 (7) | - | scream 3%, baby_cry 3% |
| fire | 2-of-2 | 255 | 34.9% | 57.6% | 0.0% | 6.49 s | 0.15 (2) | - | explosion 22%, fireworks 8%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 90.0% | 91.4% | 0.0% | 4.79 s | 0.00 (0) | - | explosion 34%, gunshot 5%, glass_break 5% |
| dog_bark | 2-of-2 | 243 | 90.5% | 90.5% | 0.0% | 4.84 s | 0.15 (2) | - | - |

`,I=`# Generation 1 model selections · 2026-11-28

The project owner selected one FP32 model per backbone after reviewing the SINS home benchmark. All three use the first 24 hours at the site to calibrate thresholds, with independent false-alarm budgets for the primary detector and the evidence accumulation branch.

| Selected model | Backbone | Inference parameters | Loud recall | Mid recall | 0 dB recall | False alarms in 13.58 h | FA/h | CPU median per window |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Micrathene 1 Refit | MN01 | 58,347 | 48.5% | 16.6% | 4.8% | 19 | 1.40 | 3.972 ms |
| Tyto 1 Refit | MN02 | 194,227 | 62.9% | 21.8% | 5.9% | 5 | 0.37 | 4.420 ms |
| Strix 1 Folded | MN04 | 725,110 | 77.5% | 41.2% | 17.5% | 6 | 0.44 | 5.340 ms |

## Evidence behind the selections

- **Micrathene 1 Refit** had the highest loud recall among the tested MN01 variants. Compared with MN01 Folded, it gained 2.5 percentage points of loud recall, lost 0.3 points of mid recall and produced two more false alarms.
- **Tyto 1 Refit** gained 2.8 points of loud recall and 1.5 points of mid recall over MN02 Folded, with five false alarms versus three. Both detected 5.9% of events at 0 dB.
- **Strix 1 Folded** matched every event decision and every per-hazard background window decision of the original MN04 detector on the test set. Folding removed 264,969 inference parameters.

The evaluation used 2 s windows and a 1 s hop. Loud recall pools +20/+30 dB mixtures. Mid recall pools +6/+10 dB mixtures and +12 dB for scream. Fire contributes to the false-alarm count and is reported separately for recall. CPU timing covers waveform to logits on one i7-12700H thread. ESP32-S3 latency remains unmeasured. [Detection benchmark and per-hazard results](strix_compact_24h_with_mn01.md) · [Latency benchmark](strix_compact_latency_with_mn01.md)

## Reproducing the selected variants

| Model | Head weights | Detector configuration |
|---|---|---|
| Micrathene 1 Refit | [MN01 refitted head](strix_compact_heads/mn01.npz) | [MN01 original class map and temporal rules](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_1_mn01_fp32_site24h.json) |
| Tyto 1 Refit | [MN02 refitted head](strix_compact_heads/mn02.npz) | [MN02 entry in the 24h configuration](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json) |
| Strix 1 Folded | [MN04 linear head used to derive the folded weights](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_head_blocks_logits_w2s.npz) | [MN04 entry in the 24h configuration](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json) |

Use commit \`17d6303\` for the commands in this section. With the project checkpoints and feature caches, run \`.venv/bin/python scripts/strix_compact_benchmark.py --include-mn01\`. For Refit, the benchmark uses the stored reduced head and recalibrates both thresholds for glass break, scream and fire on the first SINS day. For Folded, it combines the MN04 checkpoint's final classifier weights with the original linear head and uses the original thresholds. [Benchmark implementation](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/scripts/strix_compact_benchmark.py)

The benchmark at commit \`17d6303\` records the original, sliced, refitted and folded comparisons. Earlier generations and calibration experiments are also available as research references. [Baseline and supervised heads](embedding_heads_v6_fp32.md) · [24h and 48h calibration](strix_evidence_24h_48h_fp32.md) · [48h fallback experiment](strix_sins_fallback_48h.md)
`,L=`# Site calibration on SINS (MN04, 5 s windows, hop 2.5 s, 8 kHz)

Test: SINS test days (2-5 Feb 2017, every 6th minute, 13.6 h of background; hazard mixtures in the same days).
Thresholds per hazard under the system budget, three ways (classes and k-of-n rules stay those chosen on ASC):
- **global**: chosen on TUT ASC 2016 dev at 8 kHz (another place, no site data)
- **site N h**: chosen on the first N contiguous hours at the site (SINS from 30 Jan 04:38, i.e. starting at night)
- **max N h**: the higher of the two thresholds (never more sensitive than the global detector)

Cells: system recall (own detector) / false alarms per hour on the test days (episodes).

## mn04-int8

| budget | global | site 1h | site 3h | site 6h | site 12h | site 24h | max 1h | max 3h | max 6h | max 12h | max 24h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3/h | 69.0% / 2.58 (35) | 87.6% / 60.08 (816) | 87.3% / 67.89 (922) | 73.0% / 15.83 (215) | 73.7% / 15.02 (204) | 71.1% / 1.62 (22) | 68.1% / 2.50 (34) | 68.1% / 2.50 (34) | 64.3% / 2.21 (30) | 63.6% / 2.28 (31) | 62.7% / 1.03 (14) |
| 1/h | 61.6% / 1.18 (16) | 87.7% / 61.85 (840) | 87.4% / 72.53 (985) | 70.5% / 9.13 (124) | 68.6% / 8.25 (112) | 65.4% / 0.66 (9) | 61.3% / 1.18 (16) | 61.3% / 1.18 (16) | 57.5% / 0.96 (13) | 55.4% / 0.88 (12) | 54.2% / 0.44 (6) |
| 0.5/h | 61.6% / 1.18 (16) | 87.7% / 61.85 (840) | 87.4% / 72.53 (985) | 70.5% / 9.13 (124) | 66.3% / 6.77 (92) | 62.9% / 0.66 (9) | 61.3% / 1.18 (16) | 61.3% / 1.18 (16) | 57.5% / 0.96 (13) | 55.2% / 0.88 (12) | 53.1% / 0.44 (6) |

## mn04

| budget | global | site 1h | site 3h | site 6h | site 12h | site 24h | max 1h | max 3h | max 6h | max 12h | max 24h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3/h | 73.7% / 6.04 (82) | 87.6% / 73.48 (998) | 87.4% / 78.12 (1061) | 73.8% / 17.01 (231) | 73.7% / 14.43 (196) | 71.3% / 2.65 (36) | 68.9% / 5.38 (73) | 68.9% / 5.38 (73) | 65.2% / 5.01 (68) | 65.1% / 4.93 (67) | 64.3% / 1.47 (20) |
| 1/h | 64.3% / 3.68 (50) | 86.8% / 73.48 (998) | 86.6% / 78.12 (1061) | 70.9% / 14.06 (191) | 68.9% / 10.82 (147) | 66.2% / 0.66 (9) | 62.1% / 3.39 (46) | 62.1% / 3.39 (46) | 57.1% / 2.72 (37) | 57.0% / 2.72 (37) | 55.3% / 0.29 (4) |
| 0.5/h | 64.3% / 3.68 (50) | 86.8% / 73.48 (998) | 86.6% / 78.12 (1061) | 70.9% / 14.06 (191) | 68.4% / 10.38 (141) | 59.5% / 0.52 (7) | 62.1% / 3.39 (46) | 62.1% / 3.39 (46) | 57.1% / 2.72 (37) | 57.0% / 2.72 (37) | 50.7% / 0.29 (4) |

`,R=`# Site calibration with 24 h at the site: old vs new int8 export (MN04, SINS test days, 8 kHz)

Old int8 = calibrated on ESC-50 (the model of baseline v1); new int8 = neutral calibration (CochlScene Train +
FSD50K dev, baseline v1.1). global = thresholds from TUT ASC dev 8 kHz; site 24h = from the first 24 contiguous
hours at the site; max 24h = higher of the two. Classes and k-of-n rules (n-shots) are those chosen on ASC.

Cells: system recall (own detector) / false alarms per hour on the SINS test days, 13.6 h (episodes).

| budget | window | model | global | site 24h | max 24h |
|---|---|---|---|---|---|
| 3/h | 5 s | int8 old (ESC-50 calib) | 69.0% / 2.58 (35) | 71.1% / 1.62 (22) | 62.7% / 1.03 (14) |
| 3/h | 5 s | int8 new (neutral calib) | 68.2% / 4.86 (66) | 72.0% / 2.80 (38) | 62.3% / 1.47 (20) |
| 3/h | 3 s | int8 old (ESC-50 calib) | 71.5% / 2.87 (39) | 74.2% / 2.28 (31) | 66.8% / 0.81 (11) |
| 3/h | 3 s | int8 new (neutral calib) | 69.4% / 1.69 (23) | 73.9% / 2.72 (37) | 64.6% / 0.74 (10) |
| 1/h | 5 s | int8 old (ESC-50 calib) | 61.6% / 1.18 (16) | 65.4% / 0.66 (9) | 54.2% / 0.44 (6) |
| 1/h | 5 s | int8 new (neutral calib) | 60.1% / 3.31 (45) | 64.6% / 0.88 (12) | 50.9% / 0.52 (7) |
| 1/h | 3 s | int8 old (ESC-50 calib) | 61.4% / 0.88 (12) | 62.4% / 1.03 (14) | 52.2% / 0.22 (3) |
| 1/h | 3 s | int8 new (neutral calib) | 59.0% / 1.18 (16) | 63.8% / 0.96 (13) | 51.4% / 0.29 (4) |
| 0.5/h | 5 s | int8 old (ESC-50 calib) | 61.6% / 1.18 (16) | 62.9% / 0.66 (9) | 53.1% / 0.44 (6) |
| 0.5/h | 5 s | int8 new (neutral calib) | 60.1% / 3.31 (45) | 62.2% / 0.88 (12) | 49.1% / 0.52 (7) |
| 0.5/h | 3 s | int8 old (ESC-50 calib) | 61.4% / 0.88 (12) | 55.4% / 0.81 (11) | 46.8% / 0.22 (3) |
| 0.5/h | 3 s | int8 new (neutral calib) | 59.0% / 1.18 (16) | 59.4% / 0.37 (5) | 48.3% / 0.29 (4) |

The old-model rows reproduce site_calibration_24h_windows.md exactly (same caches, same code).

## Findings (2026-11-27)
- **With 24 h of site calibration the two exports are equivalent.** 5 s, 1/h budget: old 65.4 % / 0.66 FA/h (9),
  new 64.6 % / 0.88 (12), not significant (exact binomial test p = 0.66). At 3 s, 0.5/h, the new one is better
  (59.4 % / 0.37 (5) vs 55.4 % / 0.81 (11)).
- **Without site calibration (global ASC 8 kHz thresholds) at 5 s, the new export transfers worse to the home:**
  1/h budget, 16 -> 45 false alarms (p = 0.0003). Almost all of it is voice: shout/yell 12 -> 30 and scream 1 -> 13.
  The thresholds of the voice classes chosen on ASC (streets, public places) do not fit speech in a home for this
  export. Site calibration removes it (scream 0, shout/yell 7 vs 6 with the old model). At 3 s the new export is
  better without calibration (3/h: 39 -> 23 false alarms).
- Practical reading: for a fixed install (home, hospital ward) with 24 h of listening, either export works; the
  thresholds of a generic, uncalibrated detector depend on the export, mostly for the voice hazards.

## Why gunshot recall collapses with site calibration (5 s, new int8, 1/h budget)
- Gunshot classes: Gunshot/gunfire, Machine gun, Fusillade, Artillery fire; one-shot. The per-hazard budget is 1/11 per
  hour, i.e. about 2 episodes allowed in the 24 h at the site, so the site threshold sits just under the 3rd loudest
  gunshot-like episode of that day.
- In the first 24 h the highest gunshot scores (0.35-0.62) are **all kitchen sounds**: dishwashing and cooking
  (SINS labels; the top 50 windows: 18 dishwashing, 16 cooking, 10 working). Pots and dishes clanking score higher
  than most real gunshots: the 243 gunshot test events have a median max score of 0.13 (75th percentile 0.26).
- The site threshold therefore rises from 0.169 (ASC 8 kHz) to **0.560**, and recall falls from 39 % to 11 %.
  With the generic threshold the same 24 h would have given 27 gunshot false-alarm episodes (about 1.1 per hour).
- So the home does produce gunshot-like impulses every day; neither threshold is good. The levers are hazard-specific:
  a supervised head with kitchen impacts as hard negatives (SINS cooking/dishwashing, CochlScene Kitchen), context
  (kitchen activity), or merging gunshot/explosion/fireworks.
`,z=`# Site calibration with 24 h at the site, windows 2 / 3 / 5 s (MN04, SINS test days, 8 kHz)

Cells: system recall (own detector) / false alarms per hour on the SINS test days (episodes). global = thresholds from TUT ASC 8 kHz; site 24h = from the first 24 contiguous hours at the site; max 24h = higher of the two.

| model | budget | window | global | site 24h | max 24h |
|---|---|---|---|---|---|
| mn04-int8 | 3/h | 2 s | 66.6% / 0.74 (10) | 72.2% / 2.80 (38) | 59.5% / 0.66 (9) |
| mn04-int8 | 3/h | 3 s | 71.5% / 2.87 (39) | 74.2% / 2.28 (31) | 66.8% / 0.81 (11) |
| mn04-int8 | 3/h | 5 s | 69.0% / 2.58 (35) | 71.1% / 1.62 (22) | 62.7% / 1.03 (14) |
| mn04-int8 | 1/h | 2 s | 52.7% / 0.74 (10) | 66.1% / 1.84 (25) | 50.5% / 0.29 (4) |
| mn04-int8 | 1/h | 3 s | 61.4% / 0.88 (12) | 62.4% / 1.03 (14) | 52.2% / 0.22 (3) |
| mn04-int8 | 1/h | 5 s | 61.6% / 1.18 (16) | 65.4% / 0.66 (9) | 54.2% / 0.44 (6) |
| mn04-int8 | 0.5/h | 2 s | 52.7% / 0.74 (10) | 58.9% / 0.88 (12) | 47.7% / 0.22 (3) |
| mn04-int8 | 0.5/h | 3 s | 61.4% / 0.88 (12) | 55.4% / 0.81 (11) | 46.8% / 0.22 (3) |
| mn04-int8 | 0.5/h | 5 s | 61.6% / 1.18 (16) | 62.9% / 0.66 (9) | 53.1% / 0.44 (6) |
| mn04 | 3/h | 2 s | 70.3% / 1.25 (17) | 70.9% / 2.65 (36) | 63.6% / 1.03 (14) |
| mn04 | 3/h | 3 s | 73.1% / 3.09 (42) | 70.5% / 2.14 (29) | 62.7% / 1.03 (14) |
| mn04 | 3/h | 5 s | 73.7% / 6.04 (82) | 71.3% / 2.65 (36) | 64.3% / 1.47 (20) |
| mn04 | 1/h | 2 s | 59.7% / 0.74 (10) | 62.9% / 0.52 (7) | 53.2% / 0.22 (3) |
| mn04 | 1/h | 3 s | 65.0% / 1.55 (21) | 65.0% / 0.88 (12) | 53.8% / 0.52 (7) |
| mn04 | 1/h | 5 s | 64.3% / 3.68 (50) | 66.2% / 0.66 (9) | 55.3% / 0.29 (4) |
| mn04 | 0.5/h | 2 s | 59.7% / 0.74 (10) | 58.1% / 0.07 (1) | 50.3% / 0.07 (1) |
| mn04 | 0.5/h | 3 s | 65.0% / 1.55 (21) | 58.7% / 0.52 (7) | 49.6% / 0.15 (2) |
| mn04 | 0.5/h | 5 s | 64.3% / 3.68 (50) | 59.5% / 0.52 (7) | 50.7% / 0.29 (4) |
`,B=`# Window length and one-shot / N-shots for a site-calibrated install (MN04 fp32)

The device listens to its first 24 h at the site (SINS home, 8 kHz), then re-chooses each hazard's threshold;
AudioSet classes and k-of-n rules come from TUT ASC dev at 8 kHz. Scored on the SINS test days (13.6 h of
ordinary home sound for false alarms; hazard mixtures in the same days). Main recall = levels where an alert is
required (from +6 dB, baby cry from 0 dB). Model MN04 fp32, cache/v5 (render v4).

Cells: **recall where an alert is required / false alarms per hour (count in 13.6 h)**. N-shots: each hazard's k-of-n rule is chosen on tune (one-shot stays when a longer rule does not help).

## Summary (2026-11-27)
Site-calibrated install (the goal: a fixed device tuned at its site). Near = +20/+30 dB, mid = +6/+10 dB, very far
= 0 dB (by-ear descriptions: "dog barking 4-5 m away", "dog in the back yard while watching TV", "the neighbour's
dog").

| window | rule | near | mid | very far | FA per hour (count in 13.6 h), budget 1/h |
|---|---|---|---|---|---|
| 1 s | N-shots | 48 % | 24 % | 13 % | 1.40 (19) |
| **2 s** | **N-shots** | **54 %** | **24 %** | **13 %** | **0.29 (4)** |
| 3 s | N-shots | 48 % | 19 % | 10 % | 1.03 (14) |
| 5 s | N-shots | 53 % | 18 % | 10 % | 1.18 (16) |

- **2 s with N-shots is the best point**: highest recall at every loudness and a quarter of the false alarms
  (4 vs 14-19). N-shots matters at short windows (2 s: near 40 % one-shot -> 54 %); at 5 s it changes nothing.
- 2 s, near, per hazard: siren 94 %, baby cry 85 %, dog bark 80 %, explosion 75 % (few clips), fireworks 72 %,
  alarm 53 %, scream 48 %, glass break 33 %, fire 25 %, shout/yell 7 %.
- One home, 13.6 h of test audio: 4 vs 16 false alarms is a real difference (exact binomial p = 0.01) but must be
  confirmed on other sites (CochlScene hospital-like scenes).

## 1. Site thresholds (24 h), per budget

| window | rule | budget 3/h | budget 1/h | budget 0.5/h | higher of generic and site, 1/h |
|---|---|---|---|---|---|
| 1 s | one-shot | **36.6%** / 2.50 (34) | **28.6%** / 1.47 (20) | **21.5%** / 0.81 (11) | **20.5%** / 0.88 (12) |
| 1 s | n-shots | **44.5%** / 2.80 (38) | **35.1%** / 1.40 (19) | **32.6%** / 1.03 (14) | **27.3%** / 0.52 (7) |
| 2 s | one-shot | **41.7%** / 3.02 (41) | **26.9%** / 0.29 (4) | **22.6%** / 0.22 (3) | **23.4%** / 0.15 (2) |
| 2 s | n-shots | **41.5%** / 3.17 (43) | **37.9%** / 0.29 (4) | **34.6%** / 0.22 (3) | **32.0%** / 0.15 (2) |
| 3 s | one-shot | **44.7%** / 3.98 (54) | **31.8%** / 1.18 (16) | **27.6%** / 0.52 (7) | **26.5%** / 0.52 (7) |
| 3 s | n-shots | **44.4%** / 4.05 (55) | **32.5%** / 1.03 (14) | **29.4%** / 0.59 (8) | **26.3%** / 0.44 (6) |
| 5 s | one-shot | **45.4%** / 3.53 (48) | **34.9%** / 1.10 (15) | **31.7%** / 0.96 (13) | **26.4%** / 0.44 (6) |
| 5 s | n-shots | **44.8%** / 3.17 (43) | **34.6%** / 1.18 (16) | **31.4%** / 1.03 (14) | **25.7%** / 0.44 (6) |

## 2. Recall per level, site thresholds at 1/h, N-shots

| window | +0 dB | +6 dB | +10 dB | +20 dB | +30 dB |
|---|---|---|---|---|---|
| 1 s | 13% | 22% | 27% | 44% | 53% |
| 2 s | 13% | 20% | 28% | 50% | 58% |
| 3 s | 10% | 16% | 22% | 42% | 55% |
| 5 s | 10% | 16% | 23% | 48% | 60% |

## 3. Per hazard, site thresholds at 1/h, N-shots: recall / false alarms

| hazard | 1 s | 2 s | 3 s | 5 s |
|---|---|---|---|---|
| explosion | 12% / 0 | 50% / 0 | 54% / 0 | 71% / 0 |
| glass_break | 7% / 1 | 19% / 0 | 23% / 0 | 23% / 2 |
| scream | 26% / 0 | 29% / 0 | 32% / 1 | 19% / 0 |
| alarm | 37% / 0 | 46% / 0 | 49% / 0 | 49% / 2 |
| baby_cry | 49% / 1 | 52% / 0 | 44% / 0 | 44% / 6 |
| siren | 78% / 5 | 88% / 1 | 94% / 5 | 92% / 0 |
| shout_yell | 4% / 8 | 3% / 2 | 1% / 6 | 2% / 3 |
| fire | 24% / 2 | 18% / 1 | 18% / 2 | 19% / 2 |
| fireworks | 39% / 0 | 40% / 0 | 32% / 0 | 34% / 0 |
| dog_bark | 67% / 2 | 62% / 0 | 22% / 1 | 52% / 1 |
`,V=`# Window length and one-shot / N-shots for a site-calibrated install (MN04 fp32)

The device listens to its first 24 h at the site (SINS home, 8 kHz), then re-chooses each hazard's threshold;
AudioSet classes and k-of-n rules come from TUT ASC dev at 8 kHz. Scored on the SINS test days (13.6 h of
ordinary home sound for false alarms; hazard mixtures in the same days). Main recall = levels where an alert is
required (from +6 dB, baby cry from 0 dB). Model MN04 fp32, cache/v5 (render v4).

Cells: **recall where an alert is required / false alarms per hour (count in 13.6 h)**. N-shots: each hazard's k-of-n rule is chosen on tune (one-shot stays when a longer rule does not help).

## 0. By loudness band (site thresholds, 24 h)

| window | rule | budget | near (+20/+30 dB) | mid (+6/+10 dB) | very far (0 dB) | FA per hour (count) |
|---|---|---|---|---|---|---|
| 1 s | one-shot | 1/h | 51% | 18% | 8% | 0.88 (12) |
| 1 s | one-shot | 0.5/h | 40% | 13% | 5% | 0.37 (5) |
| 1 s | n-shots | 1/h | 55% | 25% | 14% | 0.81 (11) |
| 1 s | n-shots | 0.5/h | 50% | 24% | 15% | 0.59 (8) |
| 2 s | one-shot | 1/h | 55% | 18% | 11% | 0.22 (3) |
| 2 s | one-shot | 0.5/h | 40% | 14% | 8% | 0.07 (1) |
| 2 s | n-shots | 1/h | 61% | 23% | 15% | 0.44 (6) |
| 2 s | n-shots | 0.5/h | 59% | 25% | 14% | 0.07 (1) |
| 3 s | one-shot | 1/h | 54% | 20% | 14% | 0.88 (12) |
| 3 s | one-shot | 0.5/h | 51% | 17% | 9% | 0.22 (3) |
| 3 s | n-shots | 1/h | 63% | 24% | 13% | 0.66 (9) |
| 3 s | n-shots | 0.5/h | 53% | 20% | 11% | 0.22 (3) |
| 5 s | one-shot | 1/h | 62% | 20% | 13% | 0.88 (12) |
| 5 s | one-shot | 0.5/h | 58% | 18% | 12% | 0.74 (10) |
| 5 s | n-shots | 1/h | 61% | 21% | 14% | 1.25 (17) |
| 5 s | n-shots | 0.5/h | 58% | 18% | 12% | 0.81 (11) |

## 1. Site thresholds (24 h), per budget: recall where an alert is required

| window | rule | budget 3/h | budget 1/h | budget 0.5/h | higher of generic and site, 1/h |
|---|---|---|---|---|---|
| 1 s | one-shot | **41.2%** / 2.14 (29) | **32.7%** / 0.88 (12) | **24.9%** / 0.37 (5) | **25.6%** / 0.44 (6) |
| 1 s | n-shots | **48.2%** / 2.36 (32) | **38.5%** / 0.81 (11) | **35.7%** / 0.59 (8) | **34.7%** / 0.07 (1) |
| 2 s | one-shot | **45.9%** / 2.43 (33) | **34.9%** / 0.22 (3) | **25.7%** / 0.07 (1) | **33.6%** / 0.07 (1) |
| 2 s | n-shots | **46.1%** / 2.65 (36) | **40.4%** / 0.44 (6) | **40.4%** / 0.07 (1) | **36.2%** / 0.15 (2) |
| 3 s | one-shot | **50.6%** / 3.09 (42) | **35.9%** / 0.88 (12) | **32.2%** / 0.22 (3) | **32.4%** / 0.22 (3) |
| 3 s | n-shots | **50.6%** / 2.72 (37) | **41.6%** / 0.66 (9) | **34.5%** / 0.22 (3) | **39.2%** / 0.15 (2) |
| 5 s | one-shot | **50.9%** / 2.50 (34) | **39.4%** / 0.88 (12) | **36.2%** / 0.74 (10) | **35.9%** / 0.29 (4) |
| 5 s | n-shots | **50.2%** / 2.21 (30) | **39.2%** / 1.25 (17) | **35.9%** / 0.81 (11) | **37.1%** / 0.74 (10) |

## 2. Recall per level, site thresholds at 1/h, N-shots

| window | +0 dB | +6 dB | +10 dB | +20 dB | +30 dB |
|---|---|---|---|---|---|
| 1 s | 14% | 24% | 29% | 50% | 60% |
| 2 s | 15% | 20% | 27% | 54% | 67% |
| 3 s | 13% | 19% | 29% | 57% | 70% |
| 5 s | 14% | 19% | 25% | 54% | 69% |

## 3. Per hazard, site thresholds at 1/h, N-shots: near recall / false alarms

Recall over the near levels (+20/+30 dB); fire: detector on, recall not scored (ambiguous test clips).

| hazard | 1 s | 2 s | 3 s | 5 s |
|---|---|---|---|---|
| explosion | 25% / 0 | 92% / 0 | 92% / 0 | 100% / 0 |
| glass_break | 13% / 1 | 33% / 0 | 40% / 0 | 40% / 2 |
| scream | 46% / 0 | 45% / 1 | 49% / 1 | 36% / 0 |
| alarm | 47% / 0 | 53% / 0 | 59% / 0 | 68% / 2 |
| baby_cry | 92% / 1 | 85% / 0 | 85% / 0 | 72% / 6 |
| siren | 94% / 7 | 96% / 3 | 97% / 5 | 96% / 4 |
| fire | — / 2 | — / 1 | — / 2 | — / 2 |
| fireworks | 64% / 0 | 72% / 0 | 59% / 0 | 64% / 0 |
| dog_bark | 77% / 0 | 73% / 1 | 83% / 1 | 85% / 1 |

## 4. Bonus (not in the main recall): fire

Detectors that run on the device (their false alarms are already counted above) but whose test clips are not trustworthy enough for the main number (fire: most clips ambiguous by ear). N-shots, site thresholds (24 h).

| hazard | window | budget | recall from +6 dB | near (+20/+30 dB) | mid (+6/+10 dB) | false alarms |
|---|---|---|---|---|---|---|
| fire | 1 s | 1/h | 24% | 32% | 15% | 2 |
| fire | 1 s | 0.5/h | 23% | 31% | 15% | 2 |
| fire | 2 s | 1/h | 18% | 25% | 10% | 1 |
| fire | 2 s | 0.5/h | 11% | 18% | 5% | 1 |
| fire | 3 s | 1/h | 18% | 26% | 10% | 2 |
| fire | 3 s | 0.5/h | 9% | 14% | 5% | 0 |
| fire | 5 s | 1/h | 19% | 25% | 12% | 2 |
| fire | 5 s | 0.5/h | 15% | 19% | 11% | 2 |
`,H=`# Strix 2.2: scream → baby cry relabelling threshold

Produced by \`scripts/freeze_strix22.py\`. This sets the label rule of Strix 2.2: when scream fires in a window and the baby cry head's score there is ≥ θ, the window is reported as baby cry. Alerts are unchanged; only the label changes.

θ was chosen by a rule fixed before computing: smallest theta of [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99] with <= 2% of the detected held-out screams relabelled (home and hospital-like). It was measured on the CochlScene user / event-clip hold-out (209 scream mixtures from the Generation 2 training set, 546 FSD50K baby cry mixtures), with the Strix 2.1 head and the baby cry head refitted without the hold-out and the scream thresholds recalibrated for them (home SINS 24 h; hospital-like: median of the five calibration-user draws).

| θ | Real screams relabelled baby cry (home / hospital-like) | Baby cries whose scream label is removed (home / hospital-like) |
|---|---|---|
| 0.5 | 31.9% / 32.8% | 81.9% / 73.4% |
| 0.6 | 27.6% / 28.4% | 79.7% / 71.9% |
| 0.7 | 22.7% / 21.6% | 77.5% / 71.2% |
| 0.8 | 17.2% / 17.2% | 69.7% / 64.7% |
| 0.9 | 12.3% / 11.9% | 62.4% / 58.3% |
| 0.95 | 7.4% / 6.0% | 51.7% / 44.6% |
| **0.99** | 1.2% / 0.7% | 32.1% / 27.3% |

Chosen θ = 0.99. On the test mixtures (reported only; final heads, frozen thresholds), loud baby cries that also carry a scream label: home 55% → 42%, hospital-like 67% → 42%. Real screams relabelled: 1/325 (home), 2/86 (hospital-like).

This is a partial fix. The baby cry head also scores high on many real screams (at θ = 0.5, about 32 % of the detected held-out screams would be relabelled), so a lower θ would mislabel real screams. The jointly trained 9-output heads of the Generation 3 comparison (D3) cut the scream label on loud baby cries to 0–10 %, because their scream output is trained with baby cries as negatives; they did not match Strix 2.1 + baby head on recall.
`,U=`# Strix 3: dog bark → adult crying relabelling threshold

Produced by \`scripts/strix3_dog_bark_relabel.py\`. This sets one label rule of Strix 3: when dog bark fires in a window and the adult crying score there is ≥ θ, the window is reported as adult crying. Alerts are unchanged; only the label changes.

Strix 2.1 used θ = 0.9, picked on test data for the Strix 2.1 crying head. Strix 3 has a new crying head (with the 4 int8 AudioSet outputs), so θ is chosen again here on held-out data, with the protocol of the scream → baby cry rule (\`strix22/\`).

Rule: among the theta of [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99] with <= 2% of the detected held-out dog barks relabelled (home and hospital-like): the largest share of held-out crying events whose dog bark label is removed (mean of home and hospital-like), then the fewest real dog barks relabelled, then the smallest theta. It was measured on the CochlScene user / event-clip hold-out (167 dog bark mixtures from the Generation 2 training set, 214 FSD50K adult crying mixtures). Both heads were refitted without the hold-out:

- the Strix 2.1 head; its held-out scream thresholds equal those of \`strix22/\`, so it is the same held-out head;
- the Strix 3 crying head; its hold-out AP is 0.519, the stored value.

The dog bark thresholds were recalibrated for the held-out head (home SINS 24 h; hospital-like: median of the five calibration-user draws). A dog bark detection loses its label only when every window where dog bark fires on the event is over θ.

| θ | Real dog barks relabelled adult crying (home / hospital-like) | Crying events whose dog bark label is removed (home / hospital-like) |
|---|---|---|
| 0.5 | 12.2% / 6.9% | 0.0% / 50.0% |
| 0.6 | 4.1% / 1.7% | 0.0% / 50.0% |
| 0.7 | 4.1% / 1.7% | 0.0% / 50.0% |
| 0.8 | 0.0% / 1.7% | 0.0% / 50.0% |
| **0.9** | 0.0% / 0.0% | 0.0% / 50.0% |
| 0.95 | 0.0% / 0.0% | 0.0% / 50.0% |
| 0.99 | 0.0% / 0.0% | 0.0% / 0.0% |

Held-out events where dog bark fired: real dog barks 49 (home) / 58 (hospital-like); crying 0 / 2.

Chosen θ = 0.9.

Why not the first rule. The rule fixed before computing was the one of \`strix22/\`: smallest theta of [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99] with <= 2% of the detected held-out dog barks relabelled (home and hospital-like). It gave θ = 0.8. That rule assumes that a lower θ corrects more crying, which held for scream → baby cry (the baby cry column fell from 82 % to 32 % between 0.5 and 0.99). Here the crying column is flat from 0.5 to 0.95, so the assumption has no support in the data. 0.8 then only costs more real dog barks than 0.9 for the same measured gain. The rule was changed after this first run (user decision, 2026-12-01); the new rule still uses the hold-out only.

Small counts. One held-out dog bark is 2.0% at home and 1.7% hospital-like, so the rule allows 0 relabelled dog barks at home and 1 hospital-like; neighbouring θ differ by one or two events. Dog bark fired on only 0 / 2 held-out crying events and on 1 / 2 of the 90 crying test events, so the mixtures say almost nothing about the gain. The rule is there for real recordings such as the VTV clip, where a woman crying was reported as a dog bark.

Test mixtures (reported only, not used to choose; final heads, frozen Strix 3 thresholds), at the chosen θ and at the old 0.9:

| Environment | θ | Real dog barks relabelled | Crying events: dog bark label removed | Loud crying with a dog bark label |
|---|---|---|---|---|
| home (SINS test) | 0.9 | 1/215 | 0/1 | 3% → 3% |
| hospital-like (CochlScene Test, median of 5 draws) | 0.9 | 3/70 | 1/2 | 6% → 3% |
`,W=`# Strix 3.2

Numbers from \`results.json\` in this folder, written by \`rsed build freeze --recipe strix_3.2\` (2026-12-03). MN04 int8 features; 7-output linear head (adult crying mixtures as negatives), baby cry head, adult crying head on [features, 4 crying-like AudioSet outputs] with 2-window context; explosion and fireworks merged by a calibrated OR. Bundle: \`src/rsed/metadata/detectors/strix_3.2/\`. Relabelling: dog_bark -> adult_cry at 0.9, scream -> baby_cry at 0.99. Decisions are counted after relabelling. CochlScene Test is not used.

| | Quiet hospital (SINS test) | Crowded hospital (CochlScene held-out / Val) |
|---|---|---|
| 8 classes, loud / mid / 0 dB | 79.3% / 39.9% / 9.7% | 66.7% / 44.6% / 20.8% |
| False alarms (8 classes) | 4 in 13.6 h (0.29 / h) | 8 in 6.5 h (1.23 / h; draws [8, 8, 8, 8, 8]) |

Recall at the loud level with a delay limit (pooled over the 8 classes):

| | class-aware @5s / @10s / @any (median, max delay) | class-agnostic @5s / @10s / @any (median, max delay) |
|---|---|---|
| Quiet (SINS) | 77.3% / 79.3% / 79.3% (2.1 s, 9.5 s) | 79.7% / 81.8% / 81.8% (2.0 s, 8.2 s) |
| Crowded (CochlScene) | 63.1% / 66.7% / 66.7% (2.3 s, 9.1 s) | 68.4% / 72.3% / 72.3% (2.2 s, 9.4 s) |

Per class, loud / mid / 0 dB (no delay limit):

| Class | Quiet | Crowded |
|---|---|---|
| explosion | 75.0% / 9.9% / 1.3% | 55.9% / 17.5% / 5.1% |
| glass_break | 62.4% / 16.1% / 1.1% | 79.0% / 44.7% / 16.7% |
| scream | 90.1% / 57.9% / - | 75.6% / 55.1% / - |
| alarm | 73.5% / 29.4% / 0.0% | 69.5% / 50.0% / 74.3% |
| baby_cry | 92.5% / 71.2% / 25.0% | 61.6% / 49.5% / 26.8% |
| siren | 84.0% / 57.4% / 29.8% | 100.0% / 100.0% / 100.0% |
| dog_bark | 89.5% / 44.4% / 9.9% | 67.5% / 37.3% / 23.7% |
| adult_cry | 63.9% / 27.8% / 11.1% | 66.2% / 42.0% / 15.4% |

False alarms per hour of each site's thresholds on each background:

| Thresholds | SINS test (quiet) | CochlScene Val hospital-like (crowded) |
|---|---|---|
| home | 0.29 | 9.56 |
| hospital | 0.22 | 1.23 |
`,G=`# Strix 3.6 development and release

Strix 3.6 ships a single EfficientAT MN04 INT8 feature model and one set of head weights shared by the home and hospital-like profiles. Both profiles use the new glass-break head. Each site has its own thresholds and early-alert policy. The feature vector has 192 pooled block values and 29 AudioSet logits. The model processes a two-second window with a one-second hop.

## Development

1. **Rule experiments.** Early alert became a third decision path alongside k-of-n and evidence accumulation. In the locked replay it advanced ten real events by one second in each profile. Spectral verification and later score rules were also tested. At matched background episode counts, the retuned three-rule comparator beat rules 5–7 in total real-recording recall. [Early-alert evaluation](../strix_score_history/final_validation.md) · [Matched rule comparison](https://github.com/abcdef54/realtime-sound-event-detection/blob/54e5fc4/research/benchmark_results/labelled_hazards/strix_rules_567/matched.md)
2. **AudioSet features.** Expanding from 23 to 527 AudioSet logits improved glass recall and reduced overall real-event recall at matched Test background counts. The compact experiment retained the 23-logit base and retrained only the glass output. It selected Glass (441), Chink/clink (442), Breaking (470), Shatter (443), Dishes/pots/pans (364) and Cutlery/silverware (365). The separate Buzzer/Alarm experiment left each profile at five of six labelled real alarm detections. [Full-logit comparison](../strix_full_audioset/results.md) · [Selected-logit comparison](../strix_full_audioset/selected.md)
3. **Glass head with early alert.** At ten CochlScene Test background episodes including three glass episodes, the retuned three-rule 23-logit control detected 8 of 44 real glass events. The +4 head detected 14 and the +6 head detected 15. At five SINS Test background episodes, the three home results were 22, 15 and 18. These are diagnostic matched points. The bundle freezes a single +6 head with separate calibration thresholds for each site. [Three-rule selected-logit study](../strix_full_audioset/selected_early.md)

## Release policy and comparison

The glass early-alert branch uses the current logit at the hospital-like site and the previously fitted eight-window history correction at home. Both profiles select their glass thresholds using the shared +6 head, calibration audio and development mixtures. Home targets one glass episode within thirteen total episodes in 23.97 hours of SINS calibration. The hospital-like profile targets two glass episodes within fifteen total episodes in 23.85 hours of CochlScene Train. Test event labels play no role in release threshold selection. The counts below show how those thresholds transfer to the test data.

Both bundles replay the same 98 recordings with 353 labelled events. Hits use a five-second deadline. Each pair gives **Strix 3.5 → Strix 3.6**.

| Metric | Home, SINS | Hospital-like, CochlScene |
|---|---:|---:|
| All real events | 267 → 274 / 353 | 227 → 234 / 353 |
| Real glass events | 16 → 23 / 44 | 7 → 14 / 44 |
| All mixture events | 1,142 → 1,187 / 2,275 | 1,330 → 1,395 / 2,185 |
| Mixture glass events | 148 → 189 / 465 | 226 → 288 / 465 |
| Reviewed background episodes | 5 → 7 in 13.58 h | 8 → 8 in 6.475 h |
| Additional CochlScene Test background episodes | — | 10 → 10 in 6.61 h |

The unified release gains seven timely real glass detections per profile. The home gain comes with two additional SINS background episodes, both glass. The hospital-like profile gains seven detections at the same observed episode count on reviewed and Test background. The CochlScene Test episodes have no new individual listening verdicts.

### Results by hazard

The SINS mixtures include the adult-cry supplement. The CochlScene Test mixtures contain no adult-cry events.

| Hazard | Real home | Real hospital-like | SINS mixtures | CochlScene Test mixtures |
|---|---:|---:|---:|---:|
| explosion | 58 → 58 / 66 | 46 → 46 / 66 | 130 → 130 / 380 | 114 → 114 / 380 |
| glass_break | 16 → 23 / 44 | 7 → 14 / 44 | 148 → 189 / 465 | 226 → 288 / 465 |
| scream | 36 → 36 / 50 | 35 → 35 / 50 | 327 → 329 / 455 | 364 → 366 / 455 |
| alarm | 5 → 5 / 6 | 5 → 5 / 6 | 39 → 39 / 85 | 62 → 62 / 85 |
| baby_cry | 50 → 50 / 56 | 41 → 41 / 56 | 91 → 91 / 160 | 126 → 126 / 160 |
| siren | 15 → 15 / 16 | 15 → 15 / 16 | 153 → 153 / 235 | 179 → 179 / 235 |
| dog_bark | 48 → 48 / 52 | 45 → 45 / 52 | 227 → 229 / 405 | 259 → 260 / 405 |
| adult_cry | 39 → 39 / 63 | 33 → 33 / 63 | 27 → 27 / 90 | — |

## Verification and reproduction

The compact feature graph is 969,552 bytes, an increase of 3,696 bytes over 3.5. TFLite Micro and LiteRT matched the wide experiment graph for all original outputs and the six selected logits on 294 sampled windows spanning all 98 real recordings. Host C matched Python's alert, primary and onset decisions on all 5,909 windows from those recordings in both profiles. The ESP32-S3 detect firmware compiled with ESP-IDF 6.1 and the staged compact model. Hardware timing and microphone behavior remain unmeasured. The [complete results](results.json) include per-class latency and background counts.

Run the recording entry point with \`rsed real-life run <recording> --model strix_3.6\`. For the ESP32-S3 detector build, stage the 3.6 feature model and select \`RSED_APP=detect\` and \`RSED_DETECTOR=strix_3_6\`.

To regenerate the bundle, produce the exact INT8 caches and fitted heads from the [selected-logit setup](../strix_full_audioset/selected.md). Run these commands in the project's export environment from the repository data root.

\`\`\`bash
study=research/benchmark_results/labelled_hazards
python "$study/strix_full_audioset/selected_early.py"
python "$study/strix_3.6/package.py"
python -m rsed build c-header strix_3.6
python "$study/strix_3.6/verify.py"
\`\`\`
`,K=`# Strix 3.7 Quiet

Strix 3.7 Quiet is the **+2 AudioSet logit** candidate from the [quiet-profile study](../strix_adult_cry_logits/quiet.md). It runs MN04 INT8 on a two-second window with a one-second hop. The shared feature vector has 192 pooled values and 31 AudioSet logits. The two new logits are Speech (0) and Laughter (16), used by the adult-cry head. The bundle exposes the quiet profile as \`home\`. The hospital-like profile is available in Strix 3.6.

The adult-cry thresholds come from the **12 total / 1 adult-cry episode** calibration match on the first day of SINS. The stock thresholds and decision rules for the other hazards carry over from Strix 3.6. The FSD50K development clips on quiet SINS backgrounds rank the threshold candidates.

## Real recordings and quiet background

Both columns use the quiet (\`home\`) profile and each bundle’s shipping thresholds.

| Measure | Strix 3.6 (quiet) | Strix 3.7 Quiet |
|---|---:|---:|
| Real adult crying in five seconds | 39/63 | 47/63 |
| All real events in five seconds | 274/353 | 282/353 |
| SINS Test background episodes, 13.58 h | 7 (0.52/h) | 6 (0.44/h) |
| Additional SINS background episodes, 7.99 h | 1 (0.13/h) | 1 (0.13/h) |
| Inferred false episodes on the 98 real recordings | 84 (50.50/h) | 90 (54.11/h) |

The additional background sample is unreviewed. The real-recording false alarm rate uses the repository's event-overlap rule on 1.6634 h of audio.

The feature graph is **970,632 bytes**. The packaged graph matched the original quantized experimental features across all **5,909 windows** in the 98 real recordings. The packaged decisions reproduced the experiment, and C matched Python's primary decisions, alerts and onsets on those windows. [Verification results](verification.json)

## Use

\`\`\`bash
rsed real-life run <recording-slug> --model strix_3.7_quiet
rsed real-life eval --model strix_3.7_quiet
rsed build c-header strix_3.7_quiet
\`\`\`

The ESP32-S3 detector configuration is \`strix_3_7_quiet\`. Stage the bundle's \`features_int8.tflite\` with the corresponding header for a detect firmware build.

## Rebuild

Create the fitted heads with the [adult-cry study](../strix_adult_cry_logits/README.md). Run the following from the repository data root in the project export environment.

\`\`\`bash
release=research/benchmark_results/labelled_hazards/strix_3.7_quiet
python "$release/package.py" build
python -m rsed build c-header strix_3.7_quiet
python "$release/package.py" verify
\`\`\`
`,q=`# Strix 3.8

[Strix 3.8](../../../../src/rsed/metadata/detectors/strix_3.8) dùng **N_all gốc** với bốn head dùng chung cho Quiet (\`home\`) và Hospital (\`hospital\`). Cả bảy lớp có thể huấn luyện đều học thêm âm thanh bình thường làm mẫu âm tính. Bản phát hành giữ head kính N và bỏ qua hai phương án thay bằng B hoặc thêm head normal N1. Mỗi môi trường có cấu hình hiệu chuẩn riêng.

## So sánh với Strix 3.7 Quiet và Strix 3.6

Trên cùng 98 bản ghi, Strix 3.8 phát hiện thêm **4 sự kiện ở Quiet** so với Strix 3.7 Quiet và **12 sự kiện ở Hospital** so với Strix 3.6 trong vòng 5 giây. Vì 3.7 chỉ có Quiet, mốc Hospital là 3.6, bản gần nhất hỗ trợ cả hai môi trường.

| Cấu hình | Bản trước | Strix 3.8 | Chênh lệch | Tăng tương đối |
|---|---:|---:|---:|---:|
| Quiet so với 3.7 Quiet | 79,72% | **80,85%** | +1,13 đpt | +1,41% |
| Hospital so với 3.6 | 66,20% | **69,58%** | +3,38 đpt | +5,11% |
| Quiet so với 3.6 | 77,46% | **80,85%** | +3,38 đpt | +4,36% |

Mỗi dòng dùng 355 sự kiện. “đpt” là điểm phần trăm. Ở Hospital, số lần phát hiện tăng từ 235 lên 247. Chia 12 cho 355 cho mức tăng 3,38 điểm phần trăm. Chia 12 cho 235 cho mức tăng tương đối 5,11%.

### Recall và số cảnh báo

| Phép đo | Quiet · 3.7 → 3.8 | Hospital · 3.6 → 3.8 |
|---|---:|---:|
| Sự kiện thực tế phát hiện trong 5 giây | 283 → **287** | 235 → **247** |
| Sự kiện phối nền, mỗi bên 2.275 lượt | 1.185 → **1.198** | 1.398 → **1.369** |
| Cảnh báo trên âm nền | 7 → **12** | 6 → **4** |
| Đoạn bình thường có cảnh báo trên 26 đoạn | 8 → **9** | 2 → **1** |

**Vì sao chọn N_all?** Tiêu chí chính là khả năng phát hiện trên bản ghi thực tế ở cả hai cấu hình. Trong tám tổ hợp cuối, N_all đứng đầu Hospital và đồng hạng nhất Quiet. So với các bản trước, Quiet có thêm 5 cảnh báo nền trong 21,57 giờ và recall trên bản phối Hospital giảm 1,27 điểm phần trăm.

Đây là kết quả đánh giá kỹ thuật. Nền Hospital mô phỏng không gian đông người. Dự án chưa xác minh hiệu quả tại một bệnh viện thực tế độc lập.

## Từ 3.6 và 3.7 Quiet đến 3.8

### Hai mốc so sánh

[Strix 3.6](../strix_3.6/README.md) là bản trước có cả Quiet và Hospital. Bản này bổ sung sáu điểm AudioSet cho kính vỡ, gồm cả các âm dễ gây nhầm như bát đĩa và dao nĩa. Luật cảnh báo sớm hoạt động cùng luật xác nhận qua nhiều cửa sổ và luật tích lũy bằng chứng.

[Strix 3.7 Quiet](../strix_3.7_quiet/README.md) tập trung vào tiếng người lớn khóc trong môi trường yên tĩnh. Người phát triển thử huấn luyện lại với 29 điểm AudioSet, thêm hai điểm tiếng nói và tiếng cười, rồi thêm hai điểm nữa là tiếng nấc và tiếng hét. Bản phát hành chọn phương án thêm hai điểm, có 223 đặc trưng và chỉ có Quiet.

### Kiến trúc đã chọn

| Thành phần | Cấu hình Strix 3.8 |
|---|---|
| Tín hiệu | Mono 32 kHz, cửa sổ 2 giây, bước 1 giây |
| Trích xuất đặc trưng | EfficientAT MN04 INT8 của 3.6, 969.552 byte |
| Mỗi cửa sổ | 192 đặc trưng gộp và 29 điểm AudioSet |
| Head chung | Tiếng hét, chuông báo động, còi hú và chó sủa |
| Ba head riêng | Kính vỡ, trẻ khóc, người lớn khóc |
| Tiếng nổ | Kết hợp điểm tiếng nổ và tiếng pháo theo cấu hình |
| Quiet và Hospital | Dùng chung bốn head N_all, mỗi nơi có ngưỡng và mức dịch điểm riêng |

Mô hình trích đặc trưng nhỏ hơn bản 3.7 Quiet 1.080 byte, tương đương 0,11%. Đây là kích thước tệp TFLite. Tệp này cần đi cùng trọng số và quy tắc quyết định.

### Cách hiệu chỉnh

Quiet dùng 23,97 giờ SINS Tune, khớp 12 đợt cảnh báo hiệu chuẩn của 3.7 Quiet. Hospital dùng 23,85 giờ CochlScene Train, khớp 15 đợt của 3.6. Bốn cảnh gồm quán cà phê, sảnh đông người, thang máy và nhà hàng. Mỗi lớp học được có một mức dịch điểm trước khi chuyển sang xác suất và kiểm tra cảnh báo sớm. Quá trình này giữ nguyên trọng số.

## Rà soát nhãn và huấn luyện lại

### Kính vỡ là điểm xuất phát

Người phát triển đối chiếu 232 tệp FSD50K với thời gian kính thực sự vỡ. Trong 2.145 cửa sổ từng mang nhãn dương, người phát triển giữ 1.669, chuyển 425 thành âm tính và loại 51 cửa sổ chưa rõ. Các khoảng từ cùng một bản ghi gốc nằm cùng phía huấn luyện hoặc đối chứng.

| Thử nghiệm | Thay đổi so với bước trước |
|---|---|
| A | Tái tạo head kính gốc của 3.6 để kiểm tra quy trình |
| B | Sửa nhãn và thời điểm theo kết quả nghe lại |
| C | Thêm 72 đoạn kính vỡ từ DataSED và FSDKaggle2019, tạo 720 cửa sổ dương |
| D | Bổ sung cả 83 đoạn dễ nhầm kính và 109 đoạn bình thường vào C |
| H và N | Tách hai nhóm âm tính, lần lượt thêm vào C để đo riêng tác dụng |
| N_all | Dùng head kính N và bổ sung 1.502 cửa sổ bình thường từ 109 đoạn cho các head còn lại |

Người phát triển thử lại A và B trên nền 4 cảnh gần với Hospital và toàn bộ 13 cảnh CochlScene, tách người thu giữa train và hiệu chuẩn. Ở mức hai cảnh báo hiệu chuẩn cho kính, B trên 4 cảnh đạt 13, 13 và 19 lần trúng trên 44 sự kiện qua ba lần khởi tạo. B trên 13 cảnh đạt 14, 15 và 14. Phương án 13 cảnh ổn định hơn nên người phát triển giữ B để thử kết hợp.

### Học âm thanh bình thường bằng cách nào?

Người phát triển thử hai cách. Với **N_all**, các head nhận thêm âm bình thường làm ví dụ âm tính. Với **N1**, một head riêng ước lượng khả năng âm thanh bình thường rồi hạ điểm của bảy lớp học được. Tiếng nổ giữ nguyên.

Người phát triển thử riêng các đoạn có nhãn, nền SINS, nền CochlScene, kết hợp các nguồn, im lặng kỹ thuật số và nhiễu trắng hoặc hồng rất nhỏ. Các mức âm lượng gồm bản gốc, −6 dB và +6 dB. Mỗi mẫu gốc giữ nguyên tổng trọng số qua ba phiên bản.

N1 dành 5% trọng số mẫu bình thường cho nền cực nhỏ, 85% cho nền môi trường và 10% cho nhãn thủ công. Khi dùng B trên 13 cảnh ở Hospital, tăng giảm âm lượng giúp N1 tăng từ 241 lên 242/355 nhưng thêm một lượt nhầm kính. Kết quả này dẫn đến phép thử N1 cùng N_all.

Khi chạy trực tiếp cấu hình Hospital B + N1 trên bản phối SINS, số lượt phát hiện chỉ đạt 1.046/2.275 (45,98%). Đổi sang luật Quiet và hiệu chuẩn lại trên SINS giúp tăng lên 1.148/2.275 (50,46%), vẫn kém Strix 3.7 Quiet 37 lượt. Vì vậy các thử nghiệm tiếp theo giữ chung trọng số và hiệu chuẩn riêng cho từng môi trường.

[Nhãn kính](../glass_retrain/README.md) · [Tách nhóm âm tính](../glass_retrain/separate.md) · [4 và 13 cảnh](../glass_retrain/hospital.md) · [Head normal](../glass_retrain/normal.md) · [Âm lượng](../glass_retrain/gain.md)

## Từ các ứng viên đến quyết định cuối

### Vì sao phải tách lại dữ liệu nền?

Trong 150.000 cửa sổ nền gốc của head chung, 21.283 cửa sổ xuất hiện lại ở lần hiệu chuẩn Hospital được chọn. Khi tách người thu, quy mô train của head chung có thêm âm bình thường giảm từ 219.921 xuống 111.297 cửa sổ. Người phát triển thử bổ sung 108.624 cửa sổ thực khác cho head chung và head trẻ khóc. Với head người lớn khóc, bốn cảnh đã hết mẫu phù hợp nên người phát triển thử thêm 118.170 cửa sổ từ chín cảnh còn lại.

| Phiên bản huấn luyện tách người thu | B + N1 | B + âm tính bình thường + N1 |
|---|---:|---:|
| Sau khi tách | 229/355 | 227/355 |
| Khôi phục head chung và trẻ khóc | **240/355** | **236/355** |
| Khôi phục thêm head người lớn khóc | 236/355 | 228/355 |

Người phát triển cũng giữ các head gốc của N_all rồi thay riêng head kính bằng B. Hospital đạt 246/355, giảm một sự kiện so với N_all nhưng giảm số lượt nhầm kính từ 13 xuống 8 trên 110 lượt. Thêm N1 đạt 245/355 và 9 lần nhầm kính. Khi hiệu chỉnh Quiet, hai bản này đạt 281 và 275/355, thấp hơn 287 của N_all.

| Ứng viên | Quiet /355 | Hospital /355 | Nhầm kính ở Hospital /110 |
|---|---:|---:|---:|
| N_all gốc | **287** | **247** | 13 |
| N_all thay kính bằng B | 281 | 246 | **8** |
| N_all thay kính bằng B và thêm N1 | 275 | 245 | 9 |

B phù hợp hơn nếu mục tiêu ưu tiên là giảm nhầm kính ở Hospital. Với mục tiêu tăng recall trên cả hai cấu hình, N_all gốc giữ được thêm 6 sự kiện Quiet và 1 sự kiện Hospital so với phương án thay kính bằng B. Bản được chọn vẫn có 21.283 cửa sổ nền trùng giữa huấn luyện và hiệu chuẩn Hospital. Kết quả của các lần tách người thu ở trên chỉ áp dụng cho những bản đã huấn luyện lại.

### Tám tổ hợp cuối, cùng trọng số cho hai môi trường

G thay head kính bằng bản 3.7 Quiet. A thay head người lớn khóc bằng bản 3.7 Quiet. N thêm head N1 đã tăng giảm âm lượng. Mỗi hàng bắt đầu từ N_all. Hai cột cuối lần lượt là Quiet / Hospital.

| Thành phần | Quiet /355 | Hospital /355 | Phối nền /2.275 | Cảnh báo nền |
|---|---:|---:|---:|---:|
| **N_all** | **287** | **247** | 1.198 / 1.369 | 12 / 4 |
| G | 285 | 246 | **1.212 / 1.388** | 13 / 5 |
| A | 287 | 239 | 1.194 / 1.365 | 10 / 4 |
| N | 279 | 245 | 1.202 / 1.362 | 10 / 4 |
| G + A | 285 | 238 | 1.208 / 1.384 | 11 / 5 |
| G + N | 273 | 244 | 1.211 / 1.368 | 11 / 5 |
| A + N | 280 | 237 | 1.198 / 1.357 | 9 / 4 |
| G + A + N | 274 | 236 | 1.207 / 1.363 | 10 / 5 |

G dẫn đầu trên bản phối nhưng mất 8 lần phát hiện trên 175 lượt kính vỡ riêng ở mỗi môi trường. A làm mất 8 sự kiện thực tế ở Hospital. N giảm hai cảnh báo nền Quiet và mất 8 sự kiện thực tế ở Quiet.

[Tách người thu](../glass_retrain/combined.md) · [Khôi phục quy mô](../glass_retrain/restored.md) · [Tám tổ hợp](../glass_retrain/components.md)

## Kết quả từng loại âm thanh trên bản ghi thực tế

Người phát triển chạy cả hai cấu hình trên cùng 98 bản ghi dài tổng cộng 99,8 phút. Mỗi dòng dưới đây đếm số sự kiện phát hiện trong 5 giây. Cột Quiet lấy 3.7 Quiet làm mốc. Cột Hospital lấy 3.6 làm mốc.

| Âm thanh | Số nhãn | Quiet cũ → mới | Thay đổi | Hospital cũ → mới | Thay đổi |
|---|---:|---:|---:|---:|---:|
| Tiếng nổ | 66 | 58 → 58 | 0 | 46 → 46 | 0 |
| Kính vỡ | 44 | 23 → 25 | +2 | 14 → 15 | +1 |
| Tiếng hét | 51 | 37 → 41 | +4 | 36 → 38 | +2 |
| Chuông báo động | 6 | 5 → 5 | 0 | 5 → 5 | 0 |
| Trẻ khóc | 56 | 50 → 54 | +4 | 41 → 47 | **+6** |
| Còi hú | 16 | 15 → 15 | 0 | 15 → 15 | 0 |
| Chó sủa | 52 | 48 → 45 | −3 | 45 → 45 | 0 |
| Người lớn khóc | 64 | 47 → 44 | −3 | 33 → 36 | +3 |
| **Tổng** | **355** | **283 → 287** | **+4** | **235 → 247** | **+12** |

### Những sự kiện nào thay đổi?

Ở Quiet, 3.8 bắt được 15 sự kiện mà 3.7 bỏ lỡ và bỏ lỡ 11 sự kiện mà 3.7 bắt được. Ở Hospital, 3.8 bắt thêm 14 và mất 2 so với 3.6. Riêng trẻ khóc chiếm một nửa mức tăng ròng ở Hospital.

Khoảng tin cậy 95% cho thay đổi recall là **−2,11 đến +4,86 điểm phần trăm ở Quiet** và **+1,06 đến +6,55 ở Hospital**. Người phát triển lấy mẫu lại 10.000 lần theo 54 nguồn video có sự kiện. Chưa đủ bằng chứng để kết luận 3.8 sẽ có recall cao hơn 3.7 Quiet trên mọi tập mới.

### Cách chấm và số nhãn

Chỉ số chính theo quy tắc của dự án cho phép hai cặp dễ nhầm, chuông với còi và tiếng hét với tiếng người lớn khóc, khi điểm lớp được gán nhãn cũng đạt 0,9. Nếu bắt buộc khớp đúng lớp, Quiet tăng 278 → 280 và Hospital tăng 225 → 239. Mỗi sự kiện có tối đa 5 giây để phát hiện, với cửa sổ được phép bắt đầu muộn dưới 2 giây sau khi âm thanh kết thúc.

Các báo cáo phát hành trước có 353 nhãn. Hai nhãn bổ sung tại máy gồm một tiếng hét và một tiếng người lớn khóc. Mọi phiên bản trong bảng đều được chấm lại trên cùng 355 nhãn. Các bản ghi có nhiều bối cảnh, nên không cộng hai cột thành 710 sự kiện độc lập.

## Ảnh hưởng của âm lượng và cảnh báo nền

Mỗi môi trường có 2.275 bản phối từ 460 clip nguồn, gồm cả 90 lượt người lớn khóc. Người phát triển giữ nguyên sự kiện, thời điểm và độ lớn tương đối, rồi thay nền. Quiet dùng SINS giới hạn băng thông. Hospital dùng 2.275 đoạn CochlScene Val riêng biệt ở bốn cảnh với đầy đủ băng thông. Mỗi phép thử yêu cầu phát hiện đúng lớp trong 5 giây.

| Mức so với nền | Số lượt | 3.7 Quiet | 3.8 Quiet | 3.6 Hospital | 3.8 Hospital |
|---|---:|---:|---:|---:|---:|
| Lớn · +20, +30 dB | 886 | 81,60% | 80,59% | 84,31% | 82,05% |
| Vừa · +6, +10, +12 dB | 1.017 | 41,49% | **43,85%** | 55,95% | 54,57% |
| Ngang nền · 0 dB | 372 | 10,75% | 10,22% | 22,04% | **23,39%** |
| **Tổng hợp** | **2.275** | **52,09%** | **52,66%** | **61,45%** | **60,18%** |

Quiet tăng 13 lượt, tương đương +0,57 điểm phần trăm hay +1,10% tương đối. Hospital giảm 29 lượt, tương đương −1,27 điểm phần trăm hay −2,07% tương đối. Khoảng tin cậy 95% theo clip nguồn lần lượt là [−0,39, +1,54] và [−2,53, −0,04] điểm phần trăm. Ở Hospital, riêng kính vỡ giảm 19 lượt, chuông giảm 11 và còi giảm 10. Trẻ khóc và chó sủa cùng tăng 9 lượt.

Con số 76,2% trong báo cáo Strix 2 ngày 30/11 chỉ tính âm lớn. Gộp mọi mức theo cách chấm cũ cho 47,64%. So sánh giữa các đời cần giữ cùng mức âm và cùng quy tắc thời gian.

### Kết quả từng lớp trên bản phối

| Âm thanh | Số lượt | SINS · 3.7 Quiet → 3.8 | CochlScene Val · 3.6 → 3.8 |
|---|---:|---:|---:|
| Tiếng nổ | 380 | 130 → 130 | 114 → 114 |
| Kính vỡ | 465 | 189 → 175 | 286 → 267 |
| Tiếng hét | 455 | 329 → 328 | 366 → 356 |
| Chuông báo động | 85 | 39 → 37 | 65 → 54 |
| Trẻ khóc | 160 | 91 → 102 | 118 → 127 |
| Còi hú | 235 | 153 → 156 | 169 → 159 |
| Chó sủa | 405 | 229 → 242 | 257 → 266 |
| Người lớn khóc | 90 | 25 → 28 | 23 → 26 |
| **Tổng** | **2.275** | **1.185 → 1.198** | **1.398 → 1.369** |

Báo cáo 3.6 dùng 2.185 lượt trên CochlScene Test và chưa có nhóm người lớn khóc. Bảng này chấm lại cả hai phiên bản trên CochlScene Val với cùng 2.275 lượt, gồm 90 lượt người lớn khóc.

### Cảnh báo và các âm dễ nhầm

| Phép thử | Quiet · 3.7 → 3.8 | Hospital · 3.6 → 3.8 |
|---|---:|---:|
| Cảnh báo nền mỗi giờ | 0,32 → 0,56 | 0,93 → 0,62 |
| Đợt cảnh báo ngoài nhãn trên 98 bản ghi | 89 → 94 | 71 → 61 |
| Nhận đúng kính vỡ riêng trên 175 lượt | 105 → 115 | 100 → 108 |
| Báo kính khi âm khác trên 110 lượt | 36 → 39 | 14 → 13 |

Quiet có 7 → 12 cảnh báo trên 21,57 giờ. Hospital có 6 → 4 trên 6,47 giờ sau sàng lọc. Một phần âm nền chưa được nghe duyệt. Số đợt ngoài nhãn do chương trình suy ra và chịu ảnh hưởng của nhãn thiếu. Vì vậy các con số này chưa xác nhận từng cảnh báo là sai.

## Độ ổn định và giới hạn của kết quả

### Hiệu chuẩn Hospital

Qua năm lần chọn nền Train gần 24 giờ, Strix 3.8 đạt **247–248/355** trên bản ghi thực tế và **1.369–1.380/2.275** trên bản phối. Số cảnh báo nền sau sàng lọc dao động từ 4 đến 5. Cả năm lần lấy mẫu đều có nền trùng với train và trùng một phần với nhau.

Người phát triển kiểm tra thêm trên 70 người thu khác thuộc CochlScene Val, chia thành 5 nhóm, mỗi nhóm 14 người. Mỗi lượt dùng 4 nhóm để hiệu chỉnh mức dịch của bảy lớp và chấm trên nhóm còn lại. Mỗi đoạn nền chỉ góp kết quả một lần. Người phát triển giữ nguyên các quy tắc gốc và thiết lập tiếng nổ.

| Kiểm tra chéo | Đúng trên 2.275 bản phối | Cảnh báo nền |
|---|---:|---:|
| N_all | 1.503 | 19 |
| Thay kính bằng 3.7 | 1.497 | 17 |
| Thay người lớn khóc bằng 3.7 | 1.500 | 19 |
| Thêm N1 | 1.504 | 23 |
| Thay cả hai head và thêm N1 | 1.496 | 21 |

Mỗi lượt chỉ có 4,83–5,48 giờ hiệu chuẩn và cho phép một cảnh báo mỗi lớp học được. Tỷ lệ này cao hơn hai cảnh báo trong gần 24 giờ. Không thể dùng 1.503 lượt trúng để thay cho kết quả 1.369 của cấu hình phát hành.

### Điều cần kiểm tra trước khi lắp đặt

- Thu nền độc lập ở đúng nơi dự kiến sử dụng. Ưu tiên kiểm tra các trường hợp khiến Quiet tăng từ 7 lên 12 cảnh báo và các trường hợp kính vỡ bị bỏ lỡ trên bản phối Hospital.
- Đánh giá trên người thu và sự kiện mới. Tập 98 bản ghi đã được dùng nhiều lần để lựa chọn model. Các khoảng tin cậy phản ánh biến thiên trong tập này và chưa tính toàn bộ quá trình lựa chọn.
- Xác minh trên bo mạch thật với micro, đo độ trễ và bộ nhớ. Lần kiểm tra này đã biên dịch firmware ESP32-S3 và chạy đối chiếu C trên máy tính. Chưa nạp 3.8 lên thiết bị.

> **Phạm vi công bố.** Đây là bản đóng gói đã kiểm tra trên dữ liệu nghiên cứu. CochlScene Test được giữ riêng trong đợt chọn và xác minh 3.8. Chưa có kết quả hiệu chuẩn Hospital độc lập đủ 24 giờ.

## Đóng gói và tái lập

Gói [strix_3.8](../../../../src/rsed/metadata/detectors/strix_3.8) chứa đồ thị INT8, thông tin lượng tử hóa, bốn tệp trọng số và đặc tả có mã kiểm tra SHA-256. Đặc tả phiên bản 4 lưu mức dịch điểm cho từng lớp học được theo địa điểm. Cần dùng mã chạy hỗ trợ phiên bản 4. Tên cấu hình trong chương trình là \`home\` cho Quiet và \`hospital\` cho Hospital.

### Kết quả xác minh

- Trích xuất lại 5.909 cửa sổ từ 98 bản ghi bằng gói 3.8. Toàn bộ 221 đặc trưng trên từng cửa sổ khớp với bộ nhớ đệm dùng để nghiên cứu.
- C và Python cho kết quả giống nhau ở luật xác nhận chính, lớp phát hiện và thời điểm bắt đầu cảnh báo trên cả hai cấu hình. Kiểm tra điểm số dùng sai số tuyệt đối tối đa 0,000002.
- Firmware detect cho ESP32-S3 tạo tệp ứng dụng 1.412.912 byte. Kiểm tra nhị phân xác nhận có đúng đồ thị INT8 và mã SHA-256 của đặc tả 3.8. Kích thước có thể thay đổi theo công cụ biên dịch.

### Sử dụng

\`\`\`bash
rsed real-life run <recording-slug> --model strix_3.8
rsed real-life eval --model strix_3.8
rsed build c-header strix_3.8
\`\`\`

### Dựng lại gói và chạy benchmark

Chạy từ thư mục gốc với môi trường dự án. Lệnh đầu dựng lại gói và C header từ các head đã chọn. Hai lệnh tiếp theo tạo kết quả trên các bản ghi cục bộ. Lệnh cuối cần dữ liệu của [thí nghiệm tám tổ hợp](../glass_retrain/components.md), gồm các bản phối Val và bộ 355 nhãn tại lúc đánh giá.

\`\`\`bash
release=research/benchmark_results/labelled_hazards/strix_3.8
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$release/package.py"
.venv-export/bin/python -m rsed real-life run all --model strix_3.8
.venv/bin/python -m rsed real-life eval --model strix_3.8
.venv/bin/python "$release/verify.py"
\`\`\`

Khi biên dịch, ghép \`features_int8.tflite\` trong gói với [cấu hình C strix_3_8](../../../../rsed_c/core/models/strix_3_8.h) và mã nguồn C của cùng phiên bản.

### Dữ liệu đối chiếu

[Kết quả bản đóng gói](verification.json) · [Đánh giá 98 bản ghi](../../real_life_review/strix_3.8/results.json) · [CSV tám tổ hợp](../glass_retrain/components.csv) · [So sánh theo mức âm](../glass_retrain/quiet_transfer.md) · [Mã dựng gói](package.py) · [Mã kiểm tra](verify.py)
`,J=`# Strix 3.8 · Thử nghiệm cảnh báo sớm cho Hospital

**Ứng viên để kiểm tra tiếp là \`both_5.6\`.** Trên 98 bản ghi, recall trong 5 giây tăng từ 247/355 (69,58%) lên **251/355 (70,70%)**, tăng 1,13 điểm phần trăm. Số đợt cảnh báo trên nền hiệu chuẩn giữ ở 15 và trên nền kiểm tra ở 4. Bốn nhãn mới trúng thuộc ba bản ghi. [Strix 3.8 đã phát hành](README.md) vẫn giữ nguyên.

## Thay đổi

Giữ nguyên bộ trích đặc trưng, cả bốn head N_all, mức dịch điểm và cấu hình Quiet. Với Hospital, hạ ngưỡng cảnh báo sớm tiếng hét từ 6,226732 xuống 5,6, giữ nguyên cách tính điểm từ lịch sử tám cửa sổ. Thêm cảnh báo sớm tiếng trẻ khóc khi logit đã hiệu chỉnh vượt 5,6 trên một cửa sổ. Luật xác nhận qua nhiều cửa sổ, tích lũy bằng chứng và đổi nhãn vẫn hoạt động như trước. Các ngưỡng này áp dụng cho logit, không phải xác suất.

Trước khi so sánh, người phát triển thử thay đổi điểm từng lớp và các nhánh quyết định riêng lẻ trên chính dữ liệu này. Bảng tóm tắt các phương án liên quan đến tiếng hét và trẻ khóc. Tăng điểm tiếng hét thêm 0,25 cho recall cao nhất, nhưng vượt mức 15 đợt hiệu chuẩn của bản gốc. Chỉ thay ngưỡng cảnh báo sớm cho phép giữ mức này.

| Phương án Hospital | Đúng trong 5 giây /355 | Recall | Khớp đúng lớp /355 | Phối nền /2.275 | Hiệu chuẩn /23,85 giờ |
|---|---:|---:|---:|---:|---:|
| 3.8 đã phát hành | 247 | 69,58% | 239 | 1.369 | 15 |
| Tăng logit tiếng hét thêm 0,25 | 252 | 70,99% | 241 | 1.388 | 18 |
| Hét 6,0 | 247 | 69,58% | 239 | 1.371 | 15 |
| Hét 5,75 | 249 | 70,14% | 241 | 1.371 | 15 |
| Hét 5,6 | 249 | 70,14% | 241 | 1.371 | 15 |
| Trẻ khóc 5,75 | 248 | 69,86% | 240 | 1.372 | 15 |
| Cả hai 6,0 | 248 | 69,86% | 240 | 1.373 | 15 |
| Cả hai 5,75 | 250 | 70,42% | 242 | 1.374 | 15 |
| **Cả hai 5,6** | **251** | **70,70%** | **243** | **1.376** | **15** |

## Bốn nhãn phát hiện thêm

| Nguồn | Nhãn | Khoảng có nhãn (giây) | Cuối cửa sổ phát hiện (giây) |
|---|---|---:|---:|
| 6yvckmOuexc | Trẻ khóc | 0–1,5 | 2 |
| Or0Zv57OvYI | Trẻ khóc | 12,1–14,2 | 17 |
| -q5c3DzVRG8 | Hét | 4,3–4,8 | 6 |
| -q5c3DzVRG8 | Hét | 5,3–5,8 | 6 |

Cả bốn nhãn khớp đúng lớp và không mất nhãn cũ. Một cửa sổ phát hiện cả hai tiếng hét. Ở bản ghi thứ hai, cửa sổ 15–17 giây bắt đầu sau khi nhãn kết thúc 0,8 giây. [Quy tắc chấm](../../../../src/rsed/reallife/evaluate.py) cho phép cửa sổ bắt đầu muộn dưới hai giây và phải báo trong năm giây kể từ đầu nhãn. Nên nghe lại trường hợp này. Theo bộ 353 nhãn cũ, kết quả tăng từ 246 lên 250.

Trên 2.275 bản phối CochlScene Val, số lượt khớp đúng lớp tăng từ 1.369 (60,18%) lên 1.376 (60,48%). Có thêm năm lượt trẻ khóc và hai lượt hét. Năm lượt tăng ở mức âm vừa, hai lượt ngang nền. Số đoạn bình thường có cảnh báo giữ ở 1/26. Số đợt ngoài nhãn do chương trình suy ra giữ ở 61.

## Kiểm tra cảnh báo nền

Tất cả phương án dùng cùng cấu hình cố định khi kiểm tra lại trên năm mẫu Train. Các mẫu này trùng nhau và trùng một phần với dữ liệu huấn luyện. Mẫu số 2 có 21.283 cửa sổ trùng. Phần Train ngoài năm mẫu cũng có thể trùng với huấn luyện.

| Tập nền | 3.8 | Hét 5,75 | Cả hai 5,6 |
|---|---:|---:|---:|
| CochlScene Train, năm mẫu gần 24 giờ | 15 / 14 / 15 / 15 / 15 | 15 / 14 / 15 / 15 / 15 | 15 / 14 / 15 / 15 / 15 |
| CochlScene Val đã sàng lọc, 6,47 giờ | 4 | 4 | 4 |
| CochlScene Train ngoài năm mẫu, 26,37 giờ | 53 | 53 | 53 |

Với cả hai ngưỡng 5,6, thời điểm cảnh báo thay đổi trên Val và phần Train ngoài năm mẫu dù tổng số đợt giữ nguyên. Nếu cần giữ nguyên từng quyết định trên tất cả các tập nền đã đo, phương án chỉ đổi ngưỡng hét xuống 5,75 đạt 249/355. Toàn bộ mức tăng của phương án này đến từ một cửa sổ.

## Giới hạn và tái lập

Khoảng tin cậy 95% cho chênh lệch của \`both_5.6\` là 0,00 đến +2,88 điểm phần trăm trên bản ghi và +0,04 đến +0,66 trên bản phối. Phép bootstrap ghép cặp lấy mẫu lại 10.000 lần theo 54 nguồn video và 460 clip. Khoảng này chưa tính việc thử nhiều ngưỡng trên cùng tập dữ liệu. Cần cố định ứng viên rồi đánh giá trên các bản ghi mới và nền bệnh viện độc lập trước khi đổi cấu hình phát hành. CochlScene Test vẫn được giữ riêng.

C chạy trên máy tính và Python khớp về quyết định chính, lớp phát hiện và thời điểm bắt đầu cảnh báo trên 5.909 cửa sổ cho cả hai cấu hình ở các phương án hét 5,75, cả hai 5,75 và cả hai 5,6. Cấu hình Quiet giữ nguyên 287/355 (80,85%). Chưa thử trên bo mạch.

Dùng cùng dữ liệu cục bộ và 355 nhãn như [lần xác minh 3.8](verification.json). [Mã thử nghiệm](hospital_early.py) tạo gói tạm để so sánh C và Python. [Kết quả chi tiết](hospital_early.json) lưu các ID nhãn thay đổi và số quyết định khác nhau trên từng tập nền.

\`\`\`bash
release=research/benchmark_results/labelled_hazards/strix_3.8
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$release/hospital_early.py"
diff -u "$release/hospital_early.json" results/glass_retrain/hospital_early.json
\`\`\`
`,Y=`# Strix 4.0

Strix 4.0 updates the Hospital profile for screams and baby crying. The scream early alert keeps its eight-window history and uses a threshold of 5.6. Baby crying gains a single-window early alert above 5.6. The MN04 INT8 feature extractor, four N_all heads and Quiet profile are unchanged from 3.8.

## Benchmark

Both versions ran on the same 98 recordings with 355 labelled events. Recall counts class-aware detections within five seconds. Both profiles use the same recordings.

| Measure | Strix 3.8 | Strix 4.0 |
|---|---:|---:|
| Hospital recall | 247/355 (69.58%) | **251/355 (70.70%)** |
| Quiet recall | 287/355 (80.85%) | **287/355 (80.85%)** |
| Hospital exact-class detections | 239/355 | 243/355 |
| Hospital mixtures on CochlScene Val | 1,369/2,275 | 1,376/2,275 |
| Hospital calibration episodes in 23.85 hours | 15 | 15 |
| Screened Hospital background episodes in 6.47 hours | 4 | 4 |

Hospital gained four labelled events across three recordings. One window detected two adjacent screams. Two other recordings contributed one baby cry each. No previously detected label was lost. The threshold study used this benchmark to compare candidates. The hospital-like background is drawn from CochlScene, with some overlap between training and calibration. These numbers describe the benchmark and do not establish performance at a new hospital.

[Both profiles on quiet and crowded audio](profiles/README.md) compares the alerts and the recall of each profile in the wrong kind of place.

## Model asset

The release asset \`strix_4.0.zip\` follows the Strix 3.6 layout. It contains a single top-level directory with two paths relative to the repository root.

- \`src/rsed/metadata/detectors/strix_4.0/\` contains the INT8 feature model, quantization metadata, four head files and \`spec.json\`.
- \`rsed_c/core/models/strix_4_0.h\` contains the matching ESP32-S3 detector configuration.

The optional checksum file sits beside the ZIP. Run \`sha256sum -c strix_4.0.zip.sha256\` from the download directory. Extract the ZIP, then copy the \`src/\` and \`rsed_c/\` trees from inside \`strix_4.0/\` to the root of a checkout with schema 4 support. Strix 4.0 uses the runtime from Strix 3.8 or later.

With the project's Python runtime installed, you can also load the extracted bundle directly from the download directory.

\`\`\`python
from rsed.detector import Detector

detector = Detector.load("strix_4.0/src/rsed/metadata/detectors/strix_4.0")
print(detector.spec.name, list(detector.spec.sites))
\`\`\`

The matching source checkout already includes this bundle. Use \`rsed real-life run clip --model strix_4.0\` on a prepared recording in the export environment. The profile names are \`home\` for Quiet and \`hospital\` for Hospital.

For the ESP32-S3 detect build, stage \`src/rsed/metadata/detectors/strix_4.0/features_int8.tflite\` and set \`RSED_DETECTOR=strix_4_0\`. Use the matching header from the ZIP with the C core from the source checkout. Follow the ESP32-S3 setup in the repository README.

## Reproduce the release from the repository

From the repository root, run the packaging command to regenerate the model, header, ZIP and its external checksum. Verification additionally requires the prepared recordings and cached outputs from the 3.8 benchmark.

\`\`\`bash
release=research/benchmark_results/labelled_hazards/strix_4.0
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$release/package.py"
.venv-export/bin/python -m rsed real-life run all --model strix_4.0
.venv/bin/python -m rsed real-life eval --model strix_4.0
.venv/bin/python "$release/verify.py"
\`\`\`
`,X=`# Both profiles of Strix 4.0 on quiet and crowded audio

The two profiles share one network and one set of heads. Only the thresholds, the logit shifts and the early alerts differ. This test runs each profile on both kinds of audio and shows what the choice of profile changes.

## Alerts on background audio

These recordings have no labeled events, so every alert counts as false.

| Background | Hours | Quiet (\`home\`) | Hospital (\`hospital\`) |
|---|---:|---:|---:|
| SINS Test | 13.58 | 7 (0.52 per hour) | 2 (0.15 per hour) |
| SINS, later days | 7.99 | 5 (0.63 per hour) | 0 |
| CochlScene Val, screened by listeners | 6.47 | 51 (7.89 per hour) | 4 (0.62 per hour) |
| CochlScene Test, not screened | 6.61 | 110 (16.65 per hour) | 10 (1.51 per hour) |

## Recall on mixtures

Each cell counts detected events. Class-aware needs the exact class. Class-agnostic accepts an alert of any class. Explosion and fireworks are one class.

| Mixtures | Events | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 2,275 | Quiet | 1,198 (52.66%) | 1,243 (54.64%) | 1,242 (54.59%) | 1,295 (56.92%) |
| | | Hospital | 997 (43.82%) | 1,036 (45.54%) | 1,042 (45.80%) | 1,085 (47.69%) |
| CochlScene Val | 2,275 | Quiet | 1,650 (72.53%) | 1,706 (74.99%) | 1,693 (74.42%) | 1,753 (77.05%) |
| | | Hospital | 1,376 (60.48%) | 1,414 (62.15%) | 1,419 (62.37%) | 1,453 (63.87%) |
| CochlScene Test | 2,185 | Quiet | 1,605 (73.46%) | 1,657 (75.84%) | 1,640 (75.06%) | 1,690 (77.35%) |
| | | Hospital | 1,354 (61.97%) | 1,384 (63.34%) | 1,400 (64.07%) | 1,429 (65.40%) |

### Loud events only

These events are 20 or 30 dB above the background. The table above pools them with the events at 0 to 12 dB, which are harder to hear.

| Mixtures | Events | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 886 | Quiet | 714 (80.59%) | 726 (81.94%) | 726 (81.94%) | 741 (83.63%) |
| | | Hospital | 588 (66.37%) | 606 (68.40%) | 604 (68.17%) | 624 (70.43%) |
| CochlScene Val | 886 | Quiet | 811 (91.53%) | 823 (92.89%) | 820 (92.55%) | 832 (93.91%) |
| | | Hospital | 727 (82.05%) | 741 (83.63%) | 739 (83.41%) | 750 (84.65%) |
| CochlScene Test | 850 | Quiet | 781 (91.88%) | 791 (93.06%) | 787 (92.59%) | 797 (93.76%) |
| | | Hospital | 706 (83.06%) | 718 (84.47%) | 716 (84.24%) | 726 (85.41%) |

CochlScene Test has no adult crying mixtures. SINS audio stops at 8 kHz, so compare the two profiles within one background and not the backgrounds with each other.

The counts 4, 1,198 and 1,376 match the [release checks](../verification.json) of Strix 4.0. [\`results.json\`](results.json) also has the recall at each level and the two calibration backgrounds, which are not tests.

## Reproduce

The test needs the rendered SINS and CochlScene parts and the cached INT8 features of Strix 3.7 Quiet, which has the same feature model. It ran with the source code of RSED 0.22.0 from \`main\`. From the repository root of this branch, set \`RSED_SRC\` to the \`src\` folder of that version.

\`\`\`bash
OMP_NUM_THREADS=2 PYTHONPATH="$RSED_SRC" .venv/bin/python \\
	research/benchmark_results/labelled_hazards/strix_4.0/profiles/measure.py
\`\`\`
`,Z=`# Adult crying with selected AudioSet logits

The study uses the released Strix 3.6 detector and its 29 INT8 AudioSet outputs. It replaces only the adult-cry score and its two thresholds. All arms keep the MN04 backbone, the two-window head context, the shipped k-of-n and evidence rules, the early alerts on other classes, and the dog's 0.99 relabelling threshold. The hazard is the existing adult-cry class, which includes the labelled crying and distress sounds. The study uses the existing taxonomy.

| Arm | Inputs to the adult-cry head |
|---|---|
| Released | The shipped head on 29 logits and 192 pooled block values |
| Refit 29 | The same inputs with a freshly fitted head |
| +2 | Refit 29 inputs plus Speech (0) and Laughter (16) |
| +4 | +2 inputs plus Hiccup (59) and Screaming (14) |

All refitted heads use the same positive and negative windows, fixed weight decay 0.01, and the same training seed. They use the adult-cry training recipe with reviewed FSD50K Dev crying, laughter mixtures, other hazard mixtures, and hospital-like CochlScene Train background. All arms also get the same seeded sample of 128 predominant speech clips from FSD50K Dev Train, selected by corpus labels and unanimous predominant-speech votes. The candidate clips have speech and voice labels only and exclude the crying review. Positive clips retain their original labels and audio, including speech if present. The existing development split excludes held-out clips and background users from the refits.

## Evaluation

The [quiet-profile follow-up](quiet.md) compares the same heads at a tighter matched budget and on additional SINS background.

The calibration operating point matches the four arms on the default SINS or CochlScene Train calibration streams. The diagnostic operating points match retrospectively on SINS Test, reviewed CochlScene Val, and CochlScene Test background. Each match uses the highest common pair of total and adult-cry alert counts that fits within the released counts. Adult-cry alert counts include alerts relabelled from dog barking. Threshold candidates are ranked by recall and delay on crying mixtures from the five held-out FSD50K Dev event clips. The published control is shown at its original thresholds and also as a retuned comparator. Each match records the achieved budget and reports how it transfers to the other background streams.

The 98 real recordings and their 353 event labels are opened after thresholds have been selected. They use the project's class-aware matching and a five-second deadline. SINS Test mixtures and CochlScene Test mixtures report all available classes. Adult crying also has a fixed FSD50K Eval supplement of 90 mixtures on each site, covering the same 18 source clips at five levels with different backgrounds. CochlScene Test background episodes are counts of alerts on unreviewed audio.

## Results

**The new logits did not improve real adult-cry recall over the matched 29-logit refit.** At the SINS Test match, the refit detected 54/63 adult-cry events in five seconds. The +2 and +4 heads detected 53 and 52. At the CochlScene Test match, the retuned released head detected 36/63, the refit detected 31, and both extensions detected 29. The result supports retaining the 29-logit feature set for this task. The refit is a separate candidate for the home profile.

### Real recordings and false alarms per hour

Both profiles replay the same 98 real recordings, **1.6634 hours** with 353 labelled events. The profiles differ in thresholds and decision settings. The quiet profile uses SINS home background and the hospital-like profile uses the designated CochlScene scenes for background evaluation.

**Real inferred FA/h** counts alert episodes outside all labelled hazard events using the repository's two-second tolerance, divided by total recording hours. Alerts overlapping a different hazard class are tallied separately in the data. Existing listening verdicts are matched to episodes where possible and stored separately from the inference. For example, with the shipping head the quiet profile matched 57 previously judged false alarms with 105 episodes unmatched, and the hospital-like profile matched 36 with 128 unmatched. The inferred rates describe this event-focused recording collection.

Background columns show **all episodes per hour / adult-cry episodes per hour**. The durations are **13.58 h for quiet SINS Test**, **6.475 h for reviewed CochlScene Val**, and **6.608 h for CochlScene Test**. The CochlScene Test column counts all observed background alerts because individual listening verdicts are unavailable there. The refit rows below use thresholds set on the respective calibration stream.

#### Quiet profile

| Head | Real adult-cry recall | All real recall | Real inferred FA/h | SINS Test FA/h |
|---|---:|---:|---:|---:|
| Strix 3.6 · shipping thresholds | 39/63 (61.90%) | 274/353 (77.62%) | 50.50 (84 episodes) | 0.52 / 0.15 |
| Refit 29 | 48/63 (76.19%) | 283/353 (80.17%) | 60.72 (101 episodes) | 0.52 / 0.15 |
| +2 | 48/63 (76.19%) | 283/353 (80.17%) | 59.52 (99 episodes) | 0.52 / 0.15 |
| +4 | 48/63 (76.19%) | 283/353 (80.17%) | 56.51 (94 episodes) | 0.44 / 0.07 |

#### Hospital-like profile

| Head | Real adult-cry recall | All real recall | Real inferred FA/h | Reviewed CochlScene Val FA/h | CochlScene Test alerts/h |
|---|---:|---:|---:|---:|---:|
| Strix 3.6 · shipping thresholds | 33/63 (52.38%) | 234/353 (66.29%) | 43.28 (72 episodes) | 1.24 / 0.00 | 1.51 / 0.00 |
| Strix 3.6 · matched on calibration | 36/63 (57.14%) | 238/353 (67.42%) | 44.49 (74 episodes) | 1.39 / 0.15 | 1.51 / 0.00 |
| Refit 29 | 31/63 (49.21%) | 231/353 (65.44%) | 43.28 (72 episodes) | 1.24 / 0.00 | 1.51 / 0.00 |
| +2 | 32/63 (50.79%) | 232/353 (65.72%) | 44.49 (74 episodes) | 1.24 / 0.00 | 1.66 / 0.15 |
| +4 | 29/63 (46.03%) | 228/353 (64.59%) | 43.89 (73 episodes) | 1.24 / 0.00 | 1.66 / 0.15 |

On the quiet profile, Refit 29 adds nine timely real adult-cry detections over shipping Strix 3.6 at **0.52 FA/h** on SINS Test. The inferred false episodes on the real collection rise from **84 to 101**. On the hospital-like profile, Refit 29 and shipping Strix 3.6 both have **1.24 FA/h** on reviewed Val and **1.51 alerts/h** on CochlScene Test. Refit 29 detects **31/63** real adult-cry events and the shipping head detects **33/63**.

### Real and mixed events at matched background budgets

The counts in the budget column are total episodes / adult-cry episodes. Entries for the released head use the same matching procedure as the refits. Adult-cry mixtures report the separate 90-event supplement for each site. The matched budgets are **0.52 total / 0.15 adult-cry FA/h** on SINS Test, **1.24 / 0.00 FA/h** on reviewed CochlScene Val, and **1.51 / 0.00 alerts/h** on CochlScene Test.

| Background match | Budget | Head | Adult-cry real | All real | Real inferred FA/h | Adult-cry mixtures | All standard mixtures |
|---|---:|---|---:|---:|---:|---:|---:|
| SINS Test | 7 / 2 | Released | 43/63 | 279/353 | 52.30 | 28/90 | 1188/2275 |
| SINS Test | 7 / 2 | Refit 29 | 54/63 | 290/353 | 64.33 | 30/90 | 1190/2275 |
| SINS Test | 7 / 2 | +2 | 53/63 | 289/353 | 63.72 | 30/90 | 1190/2275 |
| SINS Test | 7 / 2 | +4 | 52/63 | 288/353 | 63.72 | 32/90 | 1192/2275 |
| CochlScene Val reviewed | 8 / 0 | Released | 35/63 | 237/353 | 43.89 | 26/90 | 1395/2185 |
| CochlScene Val reviewed | 8 / 0 | Refit 29 | 45/63 | 246/353 | 49.30 | 35/90 | 1392/2185 |
| CochlScene Val reviewed | 8 / 0 | +2 | 45/63 | 246/353 | 48.69 | 35/90 | 1392/2185 |
| CochlScene Val reviewed | 8 / 0 | +4 | 43/63 | 244/353 | 49.30 | 34/90 | 1392/2185 |
| CochlScene Test | 10 / 0 | Released | 36/63 | 238/353 | 44.49 | 29/90 | 1395/2185 |
| CochlScene Test | 10 / 0 | Refit 29 | 31/63 | 230/353 | 43.89 | 24/90 | 1392/2185 |
| CochlScene Test | 10 / 0 | +2 | 29/63 | 228/353 | 43.89 | 21/90 | 1392/2185 |
| CochlScene Test | 10 / 0 | +4 | 29/63 | 228/353 | 43.89 | 22/90 | 1392/2185 |

The CochlScene Val gain for Refit 29 transfers to **16 total / 6 adult-cry episodes** on CochlScene Test. The +2 and +4 heads transfer to **17 / 7** and **14 / 4**, respectively. The retuned released head at the Val match transfers to **10 / 0**.

### Real events by hazard

Each cell gives the five-second hits in the order **released, refit 29, +2, +4**. The denominators are shared by the four arms.

| Hazard | Events | SINS Test match | CochlScene Test match |
|---|---:|---|---|
| Explosion | 66 | 58, 58, 58, 58 | 46, 46, 46, 46 |
| Glass break | 44 | 23, 23, 23, 23 | 14, 14, 14, 14 |
| Scream | 50 | 37, 37, 37, 37 | 36, 34, 34, 34 |
| Alarm | 6 | 5, 5, 5, 5 | 5, 5, 5, 5 |
| Baby cry | 56 | 50, 50, 50, 50 | 41, 41, 41, 41 |
| Siren | 16 | 15, 15, 15, 15 | 15, 15, 15, 15 |
| Dog bark | 52 | 48, 48, 48, 48 | 45, 44, 44, 44 |
| Adult cry | 63 | 43, 54, 53, 52 | 36, 31, 29, 29 |

At the CochlScene Test match the scream and dog-bark recall changes appear after the detector applies its label-pair matching and dog-bark relabelling. In the standard mixtures, scream remains **366/455** in all four arms and dog bark moves from **260/405 to 257/405** in every refit. On SINS Test, the corresponding mixture counts are **329/455** for scream and **229/405** for dog bark in all four arms.

### Adult-cry mixtures by level

Counts are five-second hits. Each cell lists **0 dB / +6 and +10 dB / +20 and +30 dB** with **18 / 36 / 36 events**.

| Head | SINS Test match | CochlScene Test match |
|---|---|---|
| Released | 2 / 7 / 19 | 1 / 9 / 19 |
| Refit 29 | 2 / 9 / 19 | 1 / 8 / 15 |
| +2 | 2 / 9 / 19 | 1 / 6 / 14 |
| +4 | 2 / 10 / 20 | 1 / 6 / 15 |

### Transfer from calibration

At the home calibration match of **13 total / 2 adult-cry episodes**, all three refits reached **48/63** on real crying against **39/63** for the released head, or **+14.29 percentage points** on the class. The released, Refit 29, and +2 heads each produced **7 / 2** on SINS Test. The +4 head produced **6 / 1**. Refit 29 raised full real recall from **274/353 to 283/353**.

At the hospital calibration match of **15 / 2**, the retuned released head, Refit 29, +2, and +4 scored **36, 31, 32, and 29 out of 63**. Their CochlScene Test episode pairs were **10 / 0, 10 / 0, 11 / 1, and 11 / 1**. At the original shipping thresholds, the released detector scored **33/63** with **8 / 0** on reviewed Val and **10 / 0** on Test. Refit 29 produced the same observed counts on those two streams with **31/63**.

The home gain from the refit measures the combined training changes, including the speech negatives and the development split. These runs do not isolate the effect of either change. The released head remains the stronger hospital comparator on Test. The test confirms the released 3.6 per-class metrics at its original thresholds.

## Reproduction

Use the repository data root, the project export Python environment, and the [527-logit INT8 feature caches](../strix_full_audioset/README.md). The study reads the existing SINS and CochlScene crying mixture manifests under \`results/adult_cry\`.

\`\`\`bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python research/benchmark_results/labelled_hazards/strix_adult_cry_logits/study.py
\`\`\`

Candidate weights and the locked threshold choices are written under \`results/strix_adult_cry_logits\`. [Full results](results.json) include thresholds, recall and timing by class, the five mixture levels, background episode rates by class, and real-recording alert counts and rates.
`,Q=`# Quiet Strix profile follow-up

This follow-up compares the existing shipping Strix 3.6 head, the 29-logit refit, and the +2 and +4 refits under the quiet profile. The fits and the other hazard outputs stay fixed. Thresholds are swept only for adult crying while the shipping dog-bark arbitration stays active. The hospital-like profile keeps its shipping detector.

## Evaluation

The first two comparisons select thresholds on the first 24 hours of SINS, at **13 total / 2 adult-cry episodes** and **12 total / 1 adult-cry episode**. The third matches **6 / 1** on the published SINS Test background. It is a retrospective diagnostic, since it uses the background test stream to match the operating points. The shipping policy is replayed as an additional reference.

Within each matched budget, threshold candidates are ranked by timely detections and delay on **75 development mixtures**. These use the same five held-out FSD50K Dev crying clips at five levels with three backgrounds per level. The backgrounds come from SINS tune days after the calibration day. This development set is separate from the FSD50K Eval mixtures and the 98 real recordings, which are opened for scoring after thresholds are locked.

A transfer check replays **480 additional SINS Test minutes** drawn evenly from the four test days. Minutes already used in the published SINS Test background or either SINS test mixture set are excluded. This sample is unreviewed, so it reports observed alerts per hour. The published and additional SINS minutes come from the same home recording series.

Real recall uses a five-second deadline on the fixed benchmark of 98 recordings. The inferred false-alarm rate uses the project's event-overlap rule described in the [main report](README.md). Paired bootstrap intervals use 10,000 draws, grouping excerpts from the same source video. The recall benchmark covers recordings already reported in the main study, and the additional SINS sample tests background transfer.

## Results

**The +4 head improves timely recall at the exact SINS Test match. The improvement comes with more inferred false alarms on the real recordings and one additional alert on the new background sample.** The tighter calibration comparison favours Refit 29 or +2 if the aim is to improve recall with a smaller increase in inferred real-recording false alarms. No refit both improves real recall and holds the inferred real-recording false-alarm rate at the shipping level.

The background columns give **total / adult-cry episodes**, followed by the total rate. The published SINS Test stream covers **13.58 h**. The additional sample covers **7.99 h**. Real inferred rates use **1.663 h** of event-focused recordings. One alert on either background stream is a small count difference.

### Calibration-only selection

The **12 / 1** match uses only calibration background and quiet development labels to select thresholds.

| Head | Real adult cry @5s | All real @5s | Real inferred FA/h | SINS Test background | Additional SINS background | SINS crying mixtures @5s |
|---|---:|---:|---:|---:|---:|---:|
| Shipping Strix 3.6 | 39/63 | 274/353 | 50.50 | 7/2 (0.52/h) | 1/1 (0.13/h) | 27/90 |
| Retuned Strix 3.6 | 39/63 | 274/353 | 50.50 | 7/2 (0.52/h) | 1/1 (0.13/h) | 27/90 |
| Refit 29 | 48/63 | 283/353 | 56.51 | 6/1 (0.44/h) | 1/1 (0.13/h) | 25/90 |
| +2 | 47/63 | 282/353 | 54.11 | 6/1 (0.44/h) | 1/1 (0.13/h) | 25/90 |
| +4 | 47/63 | 282/353 | 57.11 | 6/1 (0.44/h) | 2/2 (0.25/h) | 28/90 |

On the two disjoint SINS test samples combined (**21.57 h**), the shipping detector and calibration-selected +4 each produce **8 total / 3 adult-cry alerts**, or **0.37 total alerts/h**. Refit 29 and +2 each produce **7 / 2**, or **0.32 total alerts/h**. Because the additional sample is unreviewed, these combined rates describe observed alerts.

The released head at the **13 / 2** calibration match reproduces the shipping results. Refit 29 and +2 each detect **48/63** real adult cries at that match, and +4 detects **47/63**. The inferred real rates are **59.52, 59.52 and 57.11/h**, respectively. On the published SINS Test stream, Refit 29 and +2 produce **7 / 2** episodes, and +4 produces **6 / 1**. The additional sample has **1 / 1, 2 / 2 and 2 / 2** episodes, respectively. This second calibration budget gives the same quiet +4 results as the 12 / 1 match.

### Exact match on SINS Test

Each head attains **6 total / 1 adult-cry episode** on the published SINS Test stream, about **0.44 / 0.07 per hour**.

| Head | Real adult cry @5s | All real @5s | Real inferred FA/h | SINS Test background | Additional SINS background | SINS crying mixtures @5s |
|---|---:|---:|---:|---:|---:|---:|
| Retuned Strix 3.6 | 39/63 | 273/353 | 50.50 | 6/1 (0.44/h) | 1/1 (0.13/h) | 27/90 |
| Refit 29 | 48/63 | 283/353 | 57.11 | 6/1 (0.44/h) | 1/1 (0.13/h) | 25/90 |
| +2 | 47/63 | 282/353 | 54.71 | 6/1 (0.44/h) | 1/1 (0.13/h) | 26/90 |
| +4 | 49/63 | 285/353 | 58.31 | 6/1 (0.44/h) | 2/2 (0.25/h) | 28/90 |

Relative to retuned Strix 3.6, +4 adds **10 timely adult-cry events** at this diagnostic point, or **+15.87 percentage points**. Its paired 95% bootstrap interval is **+5.88 to +25.58 points** over 54 source groups. The inferred real false-alarm rate also rises by **7.82/h** with an interval of **+0.71 to +16.59/h**. The +4 threshold selected on Test transfers to **14 / 3** on the calibration stream. Under the 12 / 1 calibration-only comparison, +4 gains **8 events** over shipping Strix 3.6, or **+12.70 points** (interval **+1.18 to +23.81**), with an inferred real false-alarm increase of **6.61/h** (interval **0.00 to +14.61/h**).

The compact +4 feature graph matches the wide INT8 outputs on **196 windows** sampled across all 98 real recordings. Both additional data extractions also passed LiteRT versus TFLite Micro spot checks.

## Reproduction

Generate the wide INT8 caches and fit the three adult-cry candidates using [the main study](README.md). In the project export environment, run:

\`\`\`bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_adult_cry_logits
python "$study/quiet.py" prepare --workers 8
python "$study/quiet.py" run
\`\`\`

The prepare phase exports a compact graph and tests a sample of each extraction against TFLite Micro. The run phase checks the compact graph against the archived wide outputs on sampled windows from every real recording. The exact host delegate is optional for extraction. [Full results](quiet_results.json) include the thresholds, bootstrap intervals, and each hazard's recall, latency, and background alert rates.
`,$=`# Compact Strix 1 on SINS, 24h independent fallback budget

All variants use the frozen per-hazard k-of-n rules, SINS Node1 first-day calibration, and the same held-out mixtures and 13.58 h of background. 1A and 1B recalibrate only the three supervised hazards (both thresholds). Folded uses all original thresholds. Fire contributes to false alarms only. Mid includes +12 dB for scream.

| Backbone | Variant | Parameters | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|---:|
| MN02 | Reference | 330,311 | 60.2% | 20.3% | 5.9% | 3 | 0.22 |
| MN02 | 1A sliced | 194,227 | 48.9% | 12.7% | 5.9% | 14 | 1.03 |
| MN02 | 1B refit | 194,227 | 62.9% | 21.8% | 5.9% | 5 | 0.37 |
| MN02 | 2 folded | 194,941 | 60.1% | 20.3% | 5.9% | 3 | 0.22 |
| MN04 | Reference | 990,079 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |
| MN04 | 1A sliced | 723,631 | 61.2% | 31.0% | 16.7% | 5 | 0.37 |
| MN04 | 1B refit | 723,631 | 75.9% | 41.1% | 17.2% | 7 | 0.52 |
| MN04 | 2 folded | 725,110 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |

## Projection and decision checks

- MN02 folded vs published-cache reference: 1 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN02 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN02 maximum absolute FP32 logit difference from the matched full projection across all three splits: 2.47955e-05.
- MN04 folded vs published-cache reference: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN04 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN04 maximum absolute FP32 logit difference from the matched full projection across all three splits: 3.05176e-05.

The backbone ran in FP32 when the caches were created. The historical cache stores logits, pooled features and block features in float16. 1A and 1B slice cached direct logits. Folded computes the selected direct outputs and three fused outputs from cached pooled and block features in FP32. Matched full recomputes all 527 outputs from the same pooled features before applying the original linear head. Detector inputs use the original float16 cache convention.

## Supervised hazards

| Backbone | Hazard | Variant | Loud hits | Mid hits | 0 dB hits | Background episodes |
|---|---|---|---:|---:|---:|---:|
| MN02 | glass_break | Reference | 31/186 | 4/186 | 0/93 | 0 |
| MN02 | glass_break | 1A sliced | 18/186 | 3/186 | 0/93 | 11 |
| MN02 | glass_break | 1B refit | 51/186 | 5/186 | 0/93 | 1 |
| MN02 | glass_break | 2 folded | 30/186 | 4/186 | 0/93 | 0 |
| MN02 | scream | Reference | 143/182 | 90/273 | 0/0 | 0 |
| MN02 | scream | 1A sliced | 60/182 | 17/273 | 0/0 | 0 |
| MN02 | scream | 1B refit | 146/182 | 104/273 | 0/0 | 1 |
| MN02 | scream | 2 folded | 143/182 | 90/273 | 0/0 | 0 |
| MN02 | fire | Reference | 18/170 | 2/170 | 0/85 | 0 |
| MN02 | fire | 1A sliced | 11/170 | 2/170 | 0/85 | 0 |
| MN02 | fire | 1B refit | 6/170 | 1/170 | 0/85 | 0 |
| MN02 | fire | 2 folded | 18/170 | 2/170 | 0/85 | 0 |
| MN04 | glass_break | Reference | 125/186 | 42/186 | 3/93 | 3 |
| MN04 | glass_break | 1A sliced | 20/186 | 5/186 | 0/93 | 0 |
| MN04 | glass_break | 1B refit | 105/186 | 27/186 | 2/93 | 3 |
| MN04 | glass_break | 2 folded | 125/186 | 42/186 | 3/93 | 3 |
| MN04 | scream | Reference | 149/182 | 142/273 | 0/0 | 0 |
| MN04 | scream | 1A sliced | 115/182 | 79/273 | 0/0 | 2 |
| MN04 | scream | 1B refit | 155/182 | 156/273 | 0/0 | 1 |
| MN04 | scream | 2 folded | 149/182 | 142/273 | 0/0 | 0 |
| MN04 | fire | Reference | 3/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 1A sliced | 3/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 1B refit | 2/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 2 folded | 3/170 | 0/170 | 0/85 | 0 |

1B repeats the original CochlScene Train recipe, user/event holdout for weight-decay selection, 150,000 background windows, and final refit. Only the three deployed supervised outputs count toward compact inference parameters. This is a cached-feature benchmark on one home.

Run \`scripts/strix_compact_benchmark.py\` with the project Python and committed refitted weights. To repeat training, run \`scripts/strix_compact_train.py\` first.
`,ee=`# Compact Strix 1 on SINS, 24h independent fallback budget

MN03 is unmeasured. No pretrained AudioSet checkpoint was available. All measured backbones use identical SINS manifests and window counts.

All variants use the frozen per-hazard k-of-n rules, SINS Node1 first-day calibration, and the same held-out mixtures and 13.58 h of background. 1A and 1B recalibrate only the three supervised hazards (both thresholds). Folded uses all original thresholds. Fire contributes to false alarms only. Mid includes +12 dB for scream.

| Backbone | Variant | Parameters | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|---:|
| MN01 | Reference | 129,039 | 46.0% | 16.9% | 4.8% | 17 | 1.25 |
| MN01 | 1A sliced | 58,347 | 37.2% | 10.4% | 4.8% | 16 | 1.18 |
| MN01 | 1B refit | 58,347 | 48.5% | 16.6% | 4.8% | 19 | 1.40 |
| MN01 | 2 folded | 58,677 | 46.0% | 16.9% | 4.8% | 17 | 1.25 |
| MN02 | Reference | 330,311 | 60.2% | 20.3% | 5.9% | 3 | 0.22 |
| MN02 | 1A sliced | 194,227 | 48.9% | 12.7% | 5.9% | 14 | 1.03 |
| MN02 | 1B refit | 194,227 | 62.9% | 21.8% | 5.9% | 5 | 0.37 |
| MN02 | 2 folded | 194,941 | 60.1% | 20.3% | 5.9% | 3 | 0.22 |
| MN04 | Reference | 990,079 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |
| MN04 | 1A sliced | 723,631 | 61.2% | 31.0% | 16.7% | 5 | 0.37 |
| MN04 | 1B refit | 723,631 | 75.9% | 41.1% | 17.2% | 7 | 0.52 |
| MN04 | 2 folded | 725,110 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |

## Projection and decision checks

- MN01 folded vs published-cache reference: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN01 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN01 maximum absolute FP32 logit difference from the matched full projection across all three splits: 2.67029e-05.
- MN02 folded vs published-cache reference: 1 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN02 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN02 maximum absolute FP32 logit difference from the matched full projection across all three splits: 2.47955e-05.
- MN04 folded vs published-cache reference: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN04 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN04 maximum absolute FP32 logit difference from the matched full projection across all three splits: 3.05176e-05.

The backbone ran in FP32 when the caches were created. The historical cache stores logits, pooled features and block features in float16. 1A and 1B slice cached direct logits. Folded computes the selected direct outputs and three fused outputs from cached pooled and block features in FP32. Matched full recomputes all 527 outputs from the same pooled features before applying the original linear head. Detector inputs use the original float16 cache convention.

## Supervised hazards

| Backbone | Hazard | Variant | Loud hits | Mid hits | 0 dB hits | Background episodes |
|---|---|---|---:|---:|---:|---:|
| MN01 | glass_break | Reference | 12/186 | 0/186 | 0/93 | 0 |
| MN01 | glass_break | 1A sliced | 4/186 | 0/186 | 0/93 | 0 |
| MN01 | glass_break | 1B refit | 24/186 | 4/186 | 0/93 | 3 |
| MN01 | glass_break | 2 folded | 12/186 | 0/186 | 0/93 | 0 |
| MN01 | scream | Reference | 89/182 | 75/273 | 0/0 | 2 |
| MN01 | scream | 1A sliced | 22/182 | 11/273 | 0/0 | 0 |
| MN01 | scream | 1B refit | 98/182 | 68/273 | 0/0 | 0 |
| MN01 | scream | 2 folded | 89/182 | 75/273 | 0/0 | 2 |
| MN01 | fire | Reference | 3/170 | 0/170 | 0/85 | 0 |
| MN01 | fire | 1A sliced | 4/170 | 0/170 | 0/85 | 0 |
| MN01 | fire | 1B refit | 3/170 | 0/170 | 0/85 | 0 |
| MN01 | fire | 2 folded | 3/170 | 0/170 | 0/85 | 0 |
| MN02 | glass_break | Reference | 31/186 | 4/186 | 0/93 | 0 |
| MN02 | glass_break | 1A sliced | 18/186 | 3/186 | 0/93 | 11 |
| MN02 | glass_break | 1B refit | 51/186 | 5/186 | 0/93 | 1 |
| MN02 | glass_break | 2 folded | 30/186 | 4/186 | 0/93 | 0 |
| MN02 | scream | Reference | 143/182 | 90/273 | 0/0 | 0 |
| MN02 | scream | 1A sliced | 60/182 | 17/273 | 0/0 | 0 |
| MN02 | scream | 1B refit | 146/182 | 104/273 | 0/0 | 1 |
| MN02 | scream | 2 folded | 143/182 | 90/273 | 0/0 | 0 |
| MN02 | fire | Reference | 18/170 | 2/170 | 0/85 | 0 |
| MN02 | fire | 1A sliced | 11/170 | 2/170 | 0/85 | 0 |
| MN02 | fire | 1B refit | 6/170 | 1/170 | 0/85 | 0 |
| MN02 | fire | 2 folded | 18/170 | 2/170 | 0/85 | 0 |
| MN04 | glass_break | Reference | 125/186 | 42/186 | 3/93 | 3 |
| MN04 | glass_break | 1A sliced | 20/186 | 5/186 | 0/93 | 0 |
| MN04 | glass_break | 1B refit | 105/186 | 27/186 | 2/93 | 3 |
| MN04 | glass_break | 2 folded | 125/186 | 42/186 | 3/93 | 3 |
| MN04 | scream | Reference | 149/182 | 142/273 | 0/0 | 0 |
| MN04 | scream | 1A sliced | 115/182 | 79/273 | 0/0 | 2 |
| MN04 | scream | 1B refit | 155/182 | 156/273 | 0/0 | 1 |
| MN04 | scream | 2 folded | 149/182 | 142/273 | 0/0 | 0 |
| MN04 | fire | Reference | 3/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 1A sliced | 3/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 1B refit | 2/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 2 folded | 3/170 | 0/170 | 0/85 | 0 |

1B repeats the original CochlScene Train recipe, user/event holdout for weight-decay selection, 150,000 background windows, and final refit. Only the three deployed supervised outputs count toward compact inference parameters. This is a cached-feature benchmark on one home.

Run \`scripts/strix_compact_benchmark.py\` with the project Python and committed refitted weights. To repeat training, run \`scripts/strix_compact_train.py\` first. For MN01, run \`scripts/strix_mn01_train.py\` and benchmark with \`--include-mn01\`.
`,te=`# Selected Strix 1 FP32 inference latency

12th Gen Intel(R) Core(TM) i7-12700H, WSL, PyTorch 2.11.0+cu128, one CPU thread pinned to logical CPU 0. Each invocation uses one synthetic 2 s mono 32 kHz window. The variants use the same eight inputs in rotation. Within each trial the order is randomized. Each timing has 30 warmup trials.

Waveform timing includes log-mel, the convolutional backbone, pooling, FC1 and the output heads through the required logits. Head timing starts after FC1 and block pooling. Both omit audio capture, thresholding and temporal alert logic. Standardization is absorbed into all heads before timing. Waveform: 600 timed windows per variant. Head: 3000 invocations per variant.

| Backbone | Variant | Waveform p50 ms | p95 ms | Head p50 µs | Head p95 µs | Faster than original, paired windows |
|---|---|---:|---:|---:|---:|---:|
| MN02 | Original | 4.166 | 5.285 | 21.8 | 29.3 | — |
| MN02 | Folded | 4.125 | 5.139 | 8.6 | 12.2 | 56% |
| MN02 | 1B | 4.134 | 5.202 | 9.3 | 10.6 | 57% |
| MN04 | Original | 5.036 | 6.167 | 35.2 | 53.3 | — |
| MN04 | Folded | 4.989 | 6.256 | 9.9 | 14.8 | 53% |

- MN02 1B: 8,389,447 to 8,253,878 convolution and dense MACs per window (1.62% reduction).
- MN02 Folded: 8,389,447 to 8,254,592 convolution and dense MACs per window (1.61% reduction).
- MN04 Folded: 23,110,535 to 22,846,080 convolution and dense MACs per window (1.14% reduction).

Reproduce with \`.venv/bin/python scripts/strix_compact_latency.py\`. Host latencies apply to this eager PyTorch CPU implementation. The ESP32-S3 deployment uses a different architecture, memory system and runtime.
`,ne=`# Selected Strix 1 FP32 inference latency

12th Gen Intel(R) Core(TM) i7-12700H, WSL, PyTorch 2.11.0+cu128, one CPU thread pinned to logical CPU 0. Each invocation uses one synthetic 2 s mono 32 kHz window. The variants use the same eight inputs in rotation. Within each trial the order is randomized. Each timing has 30 warmup trials.

Waveform timing includes log-mel, the convolutional backbone, pooling, FC1 and the output heads through the required logits. Head timing starts after FC1 and block pooling. Both omit audio capture, thresholding and temporal alert logic. Standardization is absorbed into all heads before timing. Waveform: 600 timed windows per variant. Head: 3000 invocations per variant.

| Backbone | Variant | Waveform p50 ms | p95 ms | Head p50 µs | Head p95 µs | Faster than original, paired windows |
|---|---|---:|---:|---:|---:|---:|
| MN01 | Original | 3.993 | 5.082 | 17.3 | 23.1 | — |
| MN01 | Folded | 4.020 | 5.008 | 7.7 | 11.1 | 50% |
| MN01 | 1B | 3.972 | 4.872 | 8.8 | 9.8 | 56% |
| MN02 | Original | 4.471 | 5.704 | 22.3 | 34.8 | — |
| MN02 | Folded | 4.439 | 5.542 | 8.4 | 13.6 | 53% |
| MN02 | 1B | 4.420 | 5.643 | 9.1 | 11.8 | 55% |
| MN04 | Original | 5.425 | 6.677 | 36.1 | 57.6 | — |
| MN04 | Folded | 5.340 | 6.516 | 10.1 | 16.0 | 58% |
| MN04 | 1B | 5.368 | 6.513 | 9.9 | 12.0 | 57% |

- MN01 1B: 3,755,263 to 3,685,086 convolution and dense MACs per window (1.87% reduction).
- MN01 Folded: 3,755,263 to 3,685,416 convolution and dense MACs per window (1.86% reduction).
- MN02 1B: 8,389,447 to 8,253,878 convolution and dense MACs per window (1.62% reduction).
- MN02 Folded: 8,389,447 to 8,254,592 convolution and dense MACs per window (1.61% reduction).
- MN04 1B: 23,110,535 to 22,844,601 convolution and dense MACs per window (1.15% reduction).
- MN04 Folded: 23,110,535 to 22,846,080 convolution and dense MACs per window (1.14% reduction).

Reproduce with \`.venv/bin/python scripts/strix_compact_latency.py --include-mn01\`. Host latencies apply to this eager PyTorch CPU implementation. The ESP32-S3 deployment uses a different architecture, memory system and runtime.
`,re=`# MN02 and MN04 Strix on SINS with accumulated evidence and a second calibration day

**MN04 Strix performed best with the existing 24-hour N-shots rule.** At 24 hours, accumulation detected seven additional mid-level sirens (80 vs 73 out of 94), but missed ten additional alarms and thirteen additional baby cries. The second day alone reduced mid-level recall by 3.5 percentage points with the same two false alarms.

**MN02 Strix benefited most from combining the two changes.** Mid-level siren detections rose from 18 to 53 out of 94, and median delay on detected mid-level sirens fell from 2.82 to 2.48 seconds. Mid-level baby cries fell from 14 to 10 out of 80. Overall false alarms stayed at one. Extending calibration alone produced seven false alarms, six from the alarm detector. A second day can lower a threshold because the equal per-hazard budget allows two calibration episodes over 48 hours and one over 24 hours.

## Paired evaluation

Both fp32 models used the same SINS Node1 recordings. The first 1,440 and 2,880 minute files begin January 30 at 04:38 and provide 23.97 and 47.94 hours of measured audio. Every configuration was tested on the same event mixtures and 13.58 hours of background sampled on February 2–5, after both calibration periods. The calibration target was 0.5 system false alarms/hour, divided equally among nine hazards. Fire contributes false alarms only. The near band includes +20/+30 dB and the mid band includes +6/+10 dB plus the existing +12 dB scream level.

The fixed accumulation rule adds the current hazard probability to 0.7 times the previous window’s probability and 0.49 times the probability two windows ago. It runs once per second for alarm, baby cry and siren and resets at clip boundaries. Every other hazard keeps its original Strix rule. Each trial calibrates its own thresholds on background. The event-matching interval for each hazard is identical across rules. Delay is measured from event onset to the end of the first qualifying alert window. The within-three-seconds column includes misses in its denominator, whereas median delay covers detected events only.

| Backbone | Calibration (h) | Rule | Near | Mid | 0 dB | False alarms | FA/h |
|---|---:|---|---:|---:|---:|---:|---:|
| MN02 | 24 | N-shots | 49.2% | 10.2% | 1.7% | 1 | 0.07 |
| MN02 | 24 | accumulation | 50.9% | 13.5% | 5.4% | 2 | 0.15 |
| MN02 | 48 | N-shots | 52.0% | 13.3% | 2.8% | 7 | 0.52 |
| MN02 | 48 | accumulation | 52.7% | 14.1% | 5.6% | 1 | 0.07 |
| MN04 | 24 | N-shots | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| MN04 | 24 | accumulation | 73.6% | 36.5% | 14.4% | 3 | 0.22 |
| MN04 | 48 | N-shots | 72.9% | 34.6% | 11.6% | 2 | 0.15 |
| MN04 | 48 | accumulation | 70.8% | 32.2% | 9.6% | 2 | 0.15 |

## Mid-level results for sustained hazards

| Backbone | Calibration (h) | Rule | Hazard | Detected / events | Detected within 3 s | Median delay of hits (s) | False alarms |
|---|---:|---|---|---:|---:|---:|---:|
| MN02 | 24 | N-shots | alarm | 2/34 (5.9%) | 2.9% | 3.57 | 0 |
| MN02 | 24 | N-shots | baby_cry | 14/80 (17.5%) | 3.8% | 3.45 | 1 |
| MN02 | 24 | N-shots | siren | 18/94 (19.1%) | 11.7% | 2.82 | 0 |
| MN02 | 24 | accumulation | alarm | 6/34 (17.6%) | 11.8% | 2.28 | 1 |
| MN02 | 24 | accumulation | baby_cry | 16/80 (20.0%) | 10.0% | 3.00 | 1 |
| MN02 | 24 | accumulation | siren | 44/94 (46.8%) | 24.5% | 2.94 | 0 |
| MN02 | 48 | N-shots | alarm | 7/34 (20.6%) | 2.9% | 3.71 | 6 |
| MN02 | 48 | N-shots | baby_cry | 17/80 (21.2%) | 5.0% | 3.35 | 1 |
| MN02 | 48 | N-shots | siren | 37/94 (39.4%) | 27.7% | 2.55 | 0 |
| MN02 | 48 | accumulation | alarm | 6/34 (17.6%) | 11.8% | 2.28 | 1 |
| MN02 | 48 | accumulation | baby_cry | 10/80 (12.5%) | 3.8% | 3.10 | 0 |
| MN02 | 48 | accumulation | siren | 53/94 (56.4%) | 38.3% | 2.48 | 0 |
| MN04 | 24 | N-shots | alarm | 12/34 (35.3%) | 14.7% | 3.37 | 0 |
| MN04 | 24 | N-shots | baby_cry | 40/80 (50.0%) | 25.0% | 3.03 | 0 |
| MN04 | 24 | N-shots | siren | 73/94 (77.7%) | 59.6% | 2.05 | 0 |
| MN04 | 24 | accumulation | alarm | 2/34 (5.9%) | 0.0% | 8.28 | 0 |
| MN04 | 24 | accumulation | baby_cry | 27/80 (33.8%) | 15.0% | 3.35 | 0 |
| MN04 | 24 | accumulation | siren | 80/94 (85.1%) | 63.8% | 2.31 | 1 |
| MN04 | 48 | N-shots | alarm | 12/34 (35.3%) | 14.7% | 3.37 | 0 |
| MN04 | 48 | N-shots | baby_cry | 33/80 (41.2%) | 21.2% | 2.98 | 0 |
| MN04 | 48 | N-shots | siren | 69/94 (73.4%) | 55.3% | 2.40 | 0 |
| MN04 | 48 | accumulation | alarm | 7/34 (20.6%) | 8.8% | 6.74 | 0 |
| MN04 | 48 | accumulation | baby_cry | 20/80 (25.0%) | 8.8% | 3.37 | 0 |
| MN04 | 48 | accumulation | siren | 64/94 (68.1%) | 31.9% | 3.04 | 0 |

## Scope and reproduction

These results cover one home, one pair of successive calibration days and one prespecified accumulation rule. The small false-alarm counts make differences of one episode uncertain. Both 24-hour N-shots controls reproduce the published Strix near and mid recall and false-alarm counts.

Use the v6 fp32 caches and each backbone’s trained Strix head from the backbone comparison. To build the additional cache and generate both tables, run from the repository root:

\`\`\`bash
.venv/bin/rsed hazards extract --taggers mn02 mn04 --backends fp32 --device cuda --checkpoint-dir checkpoints --cache-dir cache/v6 --window-seconds 2 --hop-seconds 1 --embeddings --workers 8 --batch-size 4 --max-rss-mb 6000 --conditions sins_8k --splits tune --kinds stream --sins-stride 1 --sins-first-hours 48 --cache-suffix _first48h
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_site_experiment.py
\`\`\`

## Supplementary check of independent triggers (MN04, 24 h)

The original experiment replaced the three sustained-hazard rules. This diagnostic keeps the frozen N-shots thresholds and independently detects episode starts on each branch before taking the union of matched event rows. The accumulated branch uses the same event-credit interval as the original rule. Background episodes follow the standard system metric (union of active windows, then count episode starts). Branch thresholds were held fixed without jointly optimizing the union.

| Mid-level hazard | N-shots only | Both | Accumulation only | Independent triggers combined |
|---|---:|---:|---:|---:|
| Alarm | 10 | 2 | 0 | 12/34 |
| Baby cry | 15 | 25 | 2 | 42/80 |
| Siren | 0 | 73 | 7 | 80/94 |

For alarm the original rule needs 3 of 4 scores at or above 0.06755. Accumulation requires one weighted sum at or above 0.65451. Reusing 0.06755 as a threshold on the accumulated scale would trigger 29 alarm episodes in the calibration background. On SINS mixture \`sins/test/alarm/fsd50k/eval/182401/1\`, the first three raw scores were 0.105, 0.139 and 0.265. The accumulated score peaked at 0.558 across the entire mixture. Only N-shots detected the event.

On the 23.97-hour calibration background, N-shots, replacement and combined yielded 9, 9 and 10 system episodes respectively. On the 13.58-hour test background the counts were 2, 3 and 3 (0.15, 0.22 and 0.22 per hour). This is a retrospective check on one home.
`,ie=`# Burst/pop and Bang as Strix explosion inputs

This study compares five configurations of the merged explosion output on Strix 3.6 and Strix 3.7 Quiet, in both quiet and hospital-like settings. The 3.7 hospital-like setting is an experimental replay using the 3.6 hospital policy and the previously calibrated hospital thresholds for the 3.7 adult-cry head. The other seven hazard scores and their threshold rules carry over from each base.

| Arm | Readout inputs |
|---|---|
| Stock | Released calibrated OR of Explosion (426), Boom (436), Fireworks (432) and Firecracker (433) |
| Refit | Linear head on the same four logits |
| Burst/pop | Refit inputs plus Burst, pop (434) |
| Bang | Refit inputs plus Bang (466) |
| Both | Refit inputs plus both new logits |

The refits use the same INT8 input bytes, training windows, seed and regularization. Explosion and fireworks use the existing merged class definition. The four existing logits are identical across the two bases, so each candidate head is fitted once and evaluated in every base/profile combination. The refit is a control for changing the readout and retraining. Comparing the three extensions with that control isolates the additional inputs.

## Evaluation

The [quiet refit follow-up](quiet_refit.md) tests the four-input refit with quiet development mixtures and additional SINS background.

Calibration comparisons select thresholds on the default SINS calibration stream or the selected CochlScene Train draw. Matched Test diagnostics choose the largest common episode pair within each stock budget. They match **total episodes and explosion episodes**. The direct cross-base diagnostic intersects attainable episode pairs across both bases. Candidate thresholds are ranked by timely recall and delay on held-out Dev explosion/fireworks mixtures. The existing event labels and release thresholds are retained for the original baseline replay.

The 98 real recordings and Test event labels are opened after threshold selection. Recall measures correct-class detection within five seconds, with the total pooled across 353 events. Quiet background rates come from SINS Test and hospital-like background rates from reviewed CochlScene Val and unreviewed CochlScene Test. The separate FSD50K Eval challenge uses predominant thunder and door slams with no labelled explosion, boom, fireworks or gunshot. Its rows are dataset-labelled clips, and the result counts clips in which the explosion output fired.

## Results

**The three additions all lose real-recording recall against the stock detector at matched Test alert budgets.** In the quiet diagnostic, the four-input refit detects 63 of 66 real events versus 61 for stock. It transfers back to the calibration stream with eight more background episodes on both bases. At the thresholds selected on calibration, all refits lose real explosion recall relative to stock.

### Recall at matched Test background budgets

Each profile has an **explosion recall** row and an **all-hazard recall** row. The five arms in each row have the same total and explosion episode counts. Profile and base are held fixed within a row. No joint Test-background episode pair was attainable across both bases within their stock ceilings. The hospital bases can also be compared at **8 total / 2 explosion episodes on reviewed CochlScene Val**, where each base gives **46, 44, 42, 40, 42 out of 66** real explosion detections in the order shown below.

| Base and profile | Background total / explosion | Measure | Retuned stock | Refit | Burst/pop | Bang | Both |
|---|---:|---|---:|---:|---:|---:|---:|
| 3.6 · Quiet | 7/0 (0.52/h) | Explosion | 61/66 (92.42%) | 63/66 (95.45%) | 58/66 (87.88%) | 60/66 (90.91%) | 58/66 (87.88%) |
|  |  | All hazards | 277/353 (78.47%) | 279/353 (79.04%) | 274/353 (77.62%) | 276/353 (78.19%) | 274/353 (77.62%) |
| 3.6 · Hospital-like | 10/1 (1.51/h) | Explosion | 53/66 (80.30%) | 23/66 (34.85%) | 33/66 (50.00%) | 21/66 (31.82%) | 35/66 (53.03%) |
|  |  | All hazards | 241/353 (68.27%) | 211/353 (59.77%) | 221/353 (62.61%) | 209/353 (59.21%) | 223/353 (63.17%) |
| 3.7 Quiet · Quiet | 6/0 (0.44/h) | Explosion | 61/66 (92.42%) | 63/66 (95.45%) | 58/66 (87.88%) | 60/66 (90.91%) | 58/66 (87.88%) |
|  |  | All hazards | 285/353 (80.74%) | 287/353 (81.30%) | 282/353 (79.89%) | 284/353 (80.45%) | 282/353 (79.89%) |
| 3.7 Quiet · Hospital-like | 11/1 (1.66/h) | Explosion | 53/66 (80.30%) | 23/66 (34.85%) | 33/66 (50.00%) | 21/66 (31.82%) | 35/66 (53.03%) |
|  |  | All hazards | 239/353 (67.71%) | 209/353 (59.21%) | 219/353 (62.04%) | 207/353 (58.64%) | 221/353 (62.61%) |

Changes from the retuned stock head at the same Test alert budget, in **percentage points of explosion recall / total recall**.

| Base and profile | Refit | Burst/pop | Bang | Both |
|---|---:|---:|---:|---:|
| 3.6 · Quiet | +3.03 / +0.57 | -4.55 / -0.85 | -1.52 / -0.28 | -4.55 / -0.85 |
| 3.6 · Hospital-like | -45.45 / -8.50 | -30.30 / -5.67 | -48.48 / -9.07 | -27.27 / -5.10 |
| 3.7 Quiet · Quiet | +3.03 / +0.57 | -4.55 / -0.85 | -1.52 / -0.28 | -4.55 / -0.85 |
| 3.7 Quiet · Hospital-like | -45.45 / -8.50 | -30.30 / -5.67 | -48.48 / -9.07 | -27.27 / -5.10 |

### Recall of the other seven hazards

In each profile, the five arms produce the same correct-class counts for these hazards.

| Hazard | Events | 3.6 quiet | 3.7 quiet | 3.6 hospital | 3.7 hospital replay |
|---|---:|---:|---:|---:|---:|
| Glass break | 44 | 23/44 (52.27%) | 23/44 (52.27%) | 14/44 (31.82%) | 14/44 (31.82%) |
| Scream | 50 | 36/50 (72.00%) | 36/50 (72.00%) | 35/50 (70.00%) | 35/50 (70.00%) |
| Alarm | 6 | 5/6 (83.33%) | 5/6 (83.33%) | 5/6 (83.33%) | 5/6 (83.33%) |
| Baby cry | 56 | 50/56 (89.29%) | 50/56 (89.29%) | 41/56 (73.21%) | 41/56 (73.21%) |
| Siren | 16 | 15/16 (93.75%) | 15/16 (93.75%) | 15/16 (93.75%) | 15/16 (93.75%) |
| Dog bark | 52 | 48/52 (92.31%) | 48/52 (92.31%) | 45/52 (86.54%) | 44/52 (84.62%) |
| Adult cry | 63 | 39/63 (61.90%) | 47/63 (74.60%) | 33/63 (52.38%) | 32/63 (50.79%) |

### Calibration policy transfer

Each line lists the stock, refit, Burst/pop, Bang, and both arms, in that order. The total alert rate for the quiet rows uses SINS Test. The total alert rate for the hospital rows uses unreviewed CochlScene Test. See the full results for the individual rates on reviewed CochlScene Val and for the label-inferred rates on the real collection.

| Base and profile | Calibration total / explosion | Real explosion hits out of 66 | All real hits out of 353 | Test alerts/h |
|---|---:|---|---|---|
| 3.6 · Quiet | 13/1 | 59 / 51 / 52 / 47 / 52 | 275 / 267 / 268 / 263 / 268 | 0.52 / 0.52 / 0.52 / 0.52 / 0.52 |
| 3.6 · Hospital-like | 15/1 | 46 / 28 / 37 / 27 / 37 | 234 / 216 / 225 / 215 / 225 | 1.51 / 1.66 / 1.66 / 1.66 / 1.66 |
| 3.7 Quiet · Quiet | 12/1 | 59 / 51 / 52 / 47 / 52 | 283 / 275 / 276 / 271 / 276 | 0.44 / 0.44 / 0.44 / 0.44 / 0.44 |
| 3.7 Quiet · Hospital-like | 15/1 | 46 / 28 / 37 / 27 / 37 | 232 / 214 / 223 / 213 / 223 | 1.66 / 1.82 / 1.82 / 1.82 / 1.82 |

### Simulated mixtures and confusing sounds

At the 3.6 hospital Test match of **10 / 1**, the stock readout detects **19/30** explosion mixtures and **115/350** fireworks mixtures. The joint extension detects **7/30** and **140/350**, respectively. Its pooled mixture recall rises from **134/380 (35.26%) to 147/380 (38.68%)** while real explosion recall falls from **53/66 to 35/66**. The same change in explosion and fireworks mixture counts appears on the 3.7 hospital replay at **11 / 1**.

At those two hospital Test points, the joint extension fires on **6/33** predominant thunder clips and **0/38** door-slam clips, versus **30/33** and **3/38** for the retuned stock readout. On quiet SINS Test at each base's matched point, the corresponding counts are **18/33** and **1/38**, versus **31/33** and **11/38** for stock. These are clip-level challenge results from FSD50K Eval, with SINS and CochlScene background rates reported separately.

## Reproduction

Use the repository data root, the export environment, and the [527-logit INT8 feature cache](../strix_full_audioset/README.md).

\`\`\`bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_explosion_logits
python "$study/study_explosion.py" fit
python "$study/study_explosion.py" evaluate
\`\`\`

Candidate heads and locked policies are saved under \`results/strix_explosion_logits\`. [Full results](results.json) include per-class counts, recall timing, background rates, mixture levels, and the confuser challenge.
`,ae=`# Quiet Strix explosion refit follow-up

This compares the shipping explosion readout in Strix 3.7 Quiet with the four-input refit from the [first experiment](README.md). Both use the same INT8 logits for Explosion, Boom, Fireworks and Firecracker. The other hazard decisions use the shipping configuration. The refit weights are reused from the first experiment.

## Test design

The primary comparison selects thresholds on the first SINS calibration day at **12 total / 1 explosion episode**. The stricter comparison uses **11 / 0** on the same calibration audio. Candidates are ranked by recall and delay on 260 mixtures of 52 held-out FSD50K Dev explosion and fireworks clips at five levels. The backgrounds come from the two SINS tune days outside the calibration stream. The **6 / 0** match on SINS Test is a retrospective diagnostic.

Once thresholds are locked, evaluation uses the same 98 real recordings with 353 events, the published SINS Test background and mixtures, and 480 additional SINS minutes that were excluded from the published Test background and test mixtures. The latter sample is unreviewed and is also used in the adult-cry quiet-profile study. The relevant scores are real class-aware recall within five seconds, total alerts per hour on the background streams, and inferred false alerts per hour on the real collection. Paired bootstrap intervals group excerpts from the same source video.

## Results

**The four-input refit does not win at the deployment-style operating points.** At equal calibration counts of **12 / 1**, it detects **51/66** real explosion events versus **59/66** for the stock readout. Both score **7 alerts over 21.57 hours** across the two disjoint background samples. The loss is **12.12 percentage points**, with a paired 95% bootstrap interval of **−33.33 to −5.13** over 54 source groups. The stricter **11 / 0** calibration also favours the stock readout, **56/66 versus 46/66**.

### Recall and false alarms

The first background column covers 13.58 hours. The additional unreviewed background sample covers 7.99 hours. The real-recording rate is inferred from event labels over 1.6634 hours.

| Policy and head | Real explosion recall | All real recall | SINS Test background | Additional background | Real inferred false alarms |
|---|---:|---:|---:|---:|---:|
| Shipping 3.7 Quiet | 58/66 (87.88%) | 282/353 (79.89%) | 6 (0.44/h) | 1 (0.13/h) | 90 (54.11/h) |
| 12 / 1 calibration · Stock | 59/66 (89.39%) | 283/353 (80.17%) | 6 (0.44/h) | 1 (0.13/h) | 91 (54.71/h) |
| 12 / 1 calibration · Refit | 51/66 (77.27%) | 275/353 (77.90%) | 6 (0.44/h) | 1 (0.13/h) | 87 (52.30/h) |
| 11 / 0 calibration · Stock | 56/66 (84.85%) | 280/353 (79.32%) | 6 (0.44/h) | 1 (0.13/h) | 91 (54.71/h) |
| 11 / 0 calibration · Refit | 46/66 (69.70%) | 270/353 (76.49%) | 6 (0.44/h) | 1 (0.13/h) | 86 (51.70/h) |
| 6 / 0 SINS Test · Stock | 61/66 (92.42%) | 285/353 (80.74%) | 6 (0.44/h) | 2 (0.25/h) | 94 (56.51/h) |
| 6 / 0 SINS Test · Refit | 63/66 (95.45%) | 287/353 (81.30%) | 6 (0.44/h) | 1 (0.13/h) | 87 (52.30/h) |

At the retrospective SINS Test match, the refit detects **63/66** versus **61/66** and yields **1** alert on the extra background sample versus **2** for stock. The recall difference of **+3.03 points** has a paired interval of **−16.67 to +12.24 points**. The chosen refit threshold transfers to **28 total / 17 explosion episodes** on calibration audio, versus **19 / 8** for stock at the same Test operating point.

At the primary calibration match the refit alerts on **14/33 thunder** and **0/38 door-slam** challenge clips, versus **30/33** and **5/38** for the stock readout. On the SINS event mixtures the same refit detects **5/30 explosion** and **102/350 fireworks** mixtures, versus **15/30** and **124/350** for stock.

### Real recall by class at the primary calibration point

| Hazard | Shipping Strix 3.7 Quiet | Stock at matched calibration | Refit at matched calibration |
|---|---:|---:|---:|
| Explosion | 58/66 (87.88%) | 59/66 (89.39%) | 51/66 (77.27%) |
| Glass break | 23/44 (52.27%) | 23/44 (52.27%) | 23/44 (52.27%) |
| Scream | 36/50 (72.00%) | 36/50 (72.00%) | 36/50 (72.00%) |
| Alarm | 5/6 (83.33%) | 5/6 (83.33%) | 5/6 (83.33%) |
| Baby cry | 50/56 (89.29%) | 50/56 (89.29%) | 50/56 (89.29%) |
| Siren | 15/16 (93.75%) | 15/16 (93.75%) | 15/16 (93.75%) |
| Dog bark | 48/52 (92.31%) | 48/52 (92.31%) | 48/52 (92.31%) |
| Adult cry | 47/63 (74.60%) | 47/63 (74.60%) | 47/63 (74.60%) |
| All hazards | 282/353 (79.89%) | 283/353 (80.17%) | 275/353 (77.90%) |

The results support keeping the shipping explosion readout in Strix 3.7 Quiet.

## Reproduction

With the [parent experiment features](README.md) and the project export environment, run:

\`\`\`bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_explosion_logits
python "$study/study_explosion.py" fit
python "$study/quiet_refit.py" prepare --workers 8
python "$study/quiet_refit.py" evaluate
\`\`\`

The prepare command reuses the [quiet-profile background cache](../strix_adult_cry_logits/quiet.md) when available. The result file includes locked thresholds, exact counts, recall and rates by hazard, and the paired intervals. [Full results](quiet_refit_results.json)
`,oe=`# Strix 3.5 evidence accumulation over 3 to 12 windows

**Keep 3 windows with equal weights.** Selection on development data picks the released 3 windows with equal weights at hospital-like settings. At home it picks 3 windows with weights decaying by 0.7, which ties the release on real recordings: 268 against 267 hits, with 6 against 5 test background episodes. Longer accumulation moves the operating point rather than improving it:
- **Home:** it finds more real events, but also raises test background alarms. At the same test alarm count of 8, the release at 2 alarms per hazard per day finds 282 real events. The best longer setting at 1 per day finds 277.
- **Hospital-like:** it lowers both test background alarms and detections. One exception at 2 per day is described below as an open lead.

This repeats the [fallback_length](../fallback_length/README.md) study, made on Strix 3 with probabilities and without labelled real events, on Strix 3.5 with its log-odds. Only the fallback length and weights vary:
- **Lengths:** 3, 5, 8 and 12 windows.
- **Weights:** equal, or decaying by 0.7 per window, newest first.

Everything else follows the released detector and the [fallback-formula](../strix_fallback_variants/README.md) protocol:
- Fixed: heads, score sources, primary rules and thresholds, relabelling, the fallback's eligibility and its segment reset.
- Recalibrated for each setting: the fallback threshold, at the same budget and on the same background.

The 3-window equal-weight row reproduces the released detector exactly. Every setting is frozen before test data and real-life labels are loaded.

## Results at 1 alarm per hazard per day (released budget)

Each site replays the same 353 labelled events from 98 recordings. Home background is SINS test, 13.58 h. Hospital-like background is reviewed CochlScene Val, 6.475 h, with the released draw 2. Calibration and test background counts are combined alert episodes across all hazards. Development hits are within 5 s on 1,700 development mixtures.

| Profile | Fallback | Development hits | Calibration episodes | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s | Real gained / lost | 95% interval, real recall difference |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Home | **3 windows, equal (released)** | 1,197 | 14 | 5 | 1,142 / 2,275 | **267 / 353** | | |
| Home | 5 windows, equal | 1,157 | 15 | 6 | 1,107 | 272 | +12 / −7 | −0.87 to +4.56 pts |
| Home | 8 windows, equal | 1,131 | 14 | 6 | 1,078 | 265 | +8 / −10 | −2.74 to +1.84 pts |
| Home | 12 windows, equal | 1,157 | 14 | 7 | 1,079 | 271 | +14 / −10 | −2.01 to +4.80 pts |
| Home | 3 windows, decay 0.7 | **1,207** | 12 | 6 | 1,147 | 268 | +3 / −2 | −0.90 to +1.79 pts |
| Home | 5 windows, decay 0.7 | 1,189 | 13 | 8 | 1,153 | 273 | +10 / −4 | −0.50 to +4.47 pts |
| Home | 8 windows, decay 0.7 | 1,173 | 14 | 8 | 1,138 | 275 | +14 / −6 | −1.04 to +5.90 pts |
| Home | 12 windows, decay 0.7 | 1,182 | 15 | 8 | 1,145 | 277 | +14 / −4 | 0.00 to +6.27 pts |
| Hospital-like | **3 windows, equal (released)** | **951** | 15 | 8 | 1,330 / 2,185 | **227 / 353** | | |
| Hospital-like | 5 windows, equal | 905 | 14 | 7 | 1,254 | 220 | +4 / −11 | −3.95 to 0.00 pts |
| Hospital-like | 8 windows, equal | 876 | 15 | 8 | 1,212 | 221 | +7 / −13 | −4.57 to +1.50 pts |
| Hospital-like | 12 windows, equal | 876 | 15 | 8 | 1,212 | 227 | +12 / −12 | −3.19 to +4.06 pts |
| Hospital-like | 3 windows, decay 0.7 | 943 | 15 | 7 | 1,285 | 221 | +1 / −7 | −3.26 to −0.25 pts |
| Hospital-like | 5 windows, decay 0.7 | 923 | 15 | 7 | 1,243 | 224 | +4 / −7 | −2.98 to +1.40 pts |
| Hospital-like | 8 windows, decay 0.7 | 908 | 15 | 6 | 1,235 | 223 | +4 / −8 | −3.41 to +1.25 pts |
| Hospital-like | 12 windows, decay 0.7 | 908 | 15 | 6 | 1,235 | 223 | +4 / −8 | −3.41 to +1.25 pts |

Bold development hits mark the setting the development data selects at each site. The intervals pair events and resample 54 source recordings, keeping excerpts of the same video together. The other four hospital-like calibration draws change any real count by at most one.

## Results at 2 alarms per hazard per day

Each setting is recalibrated at 2.5/24 per hour, including source offsets.

| Profile | Fallback | Calibration episodes | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s | Real gained / lost | 95% interval, real recall difference |
|---|---|---:|---:|---:|---:|---:|---|
| Home | **3 windows, equal (released)** | 31 | 8 | 1,218 / 2,275 | **282 / 353** | | |
| Home | 5 windows, equal | 31 | 12 | 1,183 | 289 | +11 / −4 | −0.21 to +4.82 pts |
| Home | 8 windows, equal | 29 | 12 | 1,174 | 284 | +7 / −5 | −1.30 to +3.06 pts |
| Home | 12 windows, equal | 30 | 15 | 1,219 | 290 | +12 / −4 | −0.32 to +6.13 pts |
| Home | 3 windows, decay 0.7 | 29 | 8 | 1,209 | 283 | +3 / −2 | −0.91 to +1.65 pts |
| Home | 5 windows, decay 0.7 | 29 | 12 | 1,217 | 290 | +10 / −2 | 0.00 to +4.99 pts |
| Home | 8 windows, decay 0.7 | 29 | 12 | 1,214 | 292 | +12 / −2 | +0.67 to +5.63 pts |
| Home | 12 windows, decay 0.7 | 29 | 13 | 1,221 | 292 | +12 / −2 | +0.64 to +5.75 pts |
| Hospital-like | **3 windows, equal (released)** | 30 | 16 | 1,424 / 2,185 | **240 / 353** | | |
| Hospital-like | 5 windows, equal | 30 | 12 | 1,362 | 237 | +4 / −7 | −2.35 to +1.15 pts |
| Hospital-like | 8 windows, equal | 29 | 12 | 1,333 | 236 | +5 / −9 | −2.51 to +0.41 pts |
| Hospital-like | 12 windows, equal | 29 | 12 | 1,333 | 241 | +9 / −8 | −1.77 to +3.10 pts |
| Hospital-like | 3 windows, decay 0.7 | 30 | 15 | 1,435 | 240 | +1 / −1 | −0.70 to +0.93 pts |
| Hospital-like | 5 windows, decay 0.7 | 29 | 13 | 1,405 | 239 | +4 / −5 | −1.75 to +1.63 pts |
| Hospital-like | 8 windows, decay 0.7 | 30 | 12 | 1,402 | 241 | +8 / −7 | −1.49 to +2.79 pts |
| Hospital-like | 12 windows, decay 0.7 | 30 | 13 | 1,402 | 241 | +8 / −7 | −1.49 to +2.79 pts |

### Home: more real detections only with more test alarms

At home, 8 or 12 windows with decaying weights detect 10 more real events at 2 per day. Their intervals exclude zero. The gains are crying and glass, which are long or repeated events:

| Hazard | Released, 2 per day | 12 windows decay 0.7, 2 per day |
|---|---:|---:|
| Adult cry | 42 | 48 |
| Baby cry | 51 | 54 |
| Glass break | 22 | 24 |

The same settings also raise the SINS test background from 8 to 12–13 episodes, although calibration episodes stay comparable (29 against 31). On the test mixtures they score 1,214–1,221 against 1,218. The longer settings therefore move to a different operating point on test audio, more alerts in both events and background, rather than detecting more at the same alarm count. At 8 test background episodes, the release at 2 per day detects 282 real events. The 5, 8 and 12-window decaying settings at 1 per day detect 273–277 at the same count. A release point at 12 test alarms would need about 3 per day, outside the compared budgets.

### Hospital-like: an open lead at 2 per day

At 2 per day, 8 windows with decaying weights keep the release's real count while lowering CochlScene Val episodes:

| | Released | 8 windows, decay 0.7 |
|---|---:|---:|
| Real hits | 240 | 241 |
| Val episodes | 16 | 12 |
| Draws with this result | four of five (17 episodes in the fifth) | four of five (13 in the fifth) |
| Test mixture hits | 1,424 | 1,402 |

12 windows with equal weights also reach 241 real hits with 12 episodes, but score 91 fewer mixtures.

At 1 per day, the same longer settings lose 4 real events for 2 fewer Val episodes. Development data does not favour them either: 908 hits against 951. This is a candidate for a separate check, not a result to adopt.

## Why longer accumulation behaves this way

In log-odds, more windows sharply lower the average evidence each window needs to reach the recalibrated threshold. The table gives the fallback threshold divided by the sum of weights, at 1 per day:

| Fallback | Home glass break | Home adult cry | Hospital-like glass break | Hospital-like adult cry |
|---|---:|---:|---:|---:|
| 3 windows, equal (released) | 2.67 | 4.03 | 4.54 | 5.30 |
| 5 windows, equal | 1.91 | 3.19 | 3.53 | 4.49 |
| 8 windows, equal | 1.30 | 2.38 | 2.78 | 3.17 |
| 12 windows, equal | 0.76 | 1.49 | 1.76 | 2.11 |
| 12 windows, decay 0.7 | 1.65 | 2.79 | 3.45 | 4.26 |

For comparison, the glass-break primary threshold is 2.85 at home and 4.86 at hospital-like settings. This differs from the Strix 3 study, where probability sums barely loosened with length. The required evidence must now last for the whole span, for example 12 seconds of glass-break log-odds averaging 0.76. That suits long real events such as crying. It does not suit short mixture events: 719 of the 2,275 home test mixtures start their event in the first window of a clip, so a long sum over such a clip is mostly the background around the event.

## Protocol

Same as the [fallback-formula study](../strix_fallback_variants/README.md). The hospital-like test mixtures are the CochlScene Test hospital-like manifest used there and in the joint calibration study. There is no parameter to select within a setting. Development hits and calibration episodes were recorded for every setting before test data was loaded. [results.json](results.json) holds every setting, draw, per-class count and gained and lost real event with its log-odds path.

## Reproduce

Run from a checkout with the standard Strix 3.5 INT8 window cache, both CochlScene Test hospital-like manifests and feature caches, and the cached features for the 98 labelled recordings. The recorded results use the labels at \`06a2dc2\`. The run takes under a minute.

\`\`\`bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \\
  python research/benchmark_results/labelled_hazards/strix_fallback_variants/experiment.py \\
  results/strix_fallback_length --sweep length
\`\`\`
`,se=`# Three changed evidence-accumulation formulas for Strix 3.5

**Keep the released accumulation (fallback) formula.** None of the three formulas raised recall within 5 seconds on the labelled real recordings at both sites without adding background alarms, at either 1 or 2 alarms per hazard per day. Each formula replaced only the fallback score, alone, in an otherwise unchanged Strix 3.5:

1. **Floored logit:** the released 3-window sum of log-odds, with each window floored at a minimum value.
2. **Leaky CUSUM:** an accumulator that forgets with factor γ and never goes below zero.
3. **Local contrast:** the sum of each window's rise above the recent windows' mean.

All arms keep the released MN04 INT8 feature model, heads, score sources and offsets. They also keep the primary k-of-n rules and thresholds, relabelling, 2 s windows with a 1 s hop, and the fallback's eligibility and segment reset. The fallback becomes eligible after two consecutive primary misses and its segment resets at a new recording or a primary hit. Only the fallback threshold is recalibrated for each formula, with the recipe's rule and budget on the same calibration background.

## Results at 1 alarm per hazard per day (released budget)

Each site replays the same 353 labelled events from 98 recordings. SINS test gives 13.58 h of home background. Reviewed CochlScene Val gives 6.475 h of hospital-like background. Background counts are combined alert episodes across all hazards. Hospital-like rows use draw 2, the draw frozen into the released bundle.

| Profile | Fallback formula | Parameters (chosen on development data) | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s | Real gained / lost | 95% interval, real recall difference |
|---|---|---|---:|---:|---:|---:|---|
| Home | Released (Strix 3.5) | 3 windows, equal weights, logit | 5 | 1,142 / 2,275 (50.20%) | **267 / 353 (75.64%)** | | |
| Home | 1. Floored logit | floor −2 | 5 | 1,154 / 2,275 (50.73%) | 268 / 353 (75.92%) | +1 / −0 | 0.00 to +1.05 pts |
| Home | 2. Leaky CUSUM | γ 0.75, μ 2 | 4 | 1,105 / 2,275 (48.57%) | 253 / 353 (71.67%) | +1 / −15 | −6.28 to −1.36 pts |
| Home | 3. Local contrast | K 3, z_min −1 | 6 | 1,131 / 2,275 (49.71%) | 249 / 353 (70.54%) | +2 / −20 | −8.22 to −2.01 pts |
| Hospital-like | Released (Strix 3.5) | 3 windows, equal weights, logit | 8 | 1,330 / 2,185 (60.87%) | **227 / 353 (64.31%)** | | |
| Hospital-like | 1. Floored logit | floor 0 | 8 | 1,315 / 2,185 (60.18%) | 221 / 353 (62.61%) | +0 / −6 | −3.66 to 0.00 pts |
| Hospital-like | 2. Leaky CUSUM | γ 0.6, μ 2 | 8 | 1,309 / 2,185 (59.91%) | 219 / 353 (62.04%) | +4 / −12 | −4.82 to +0.35 pts |
| Hospital-like | 3. Local contrast | K 3, z_min −1 | 10 | 1,282 / 2,185 (58.67%) | 216 / 353 (61.19%) | +7 / −18 | −6.69 to +0.35 pts |

The intervals pair events and resample 54 source recordings, keeping excerpts of the same video together. With the selected parameters frozen, the other four hospital-like calibration draws give the same picture: real hits stay at 227 for the release, 221 for the floored logit, 219–220 for the leaky CUSUM and 216–217 for local contrast. The median delay of timely real detections moves by at most 0.1 s.

Excluding explosions, real hits change by 0 / −7 / −12 at home and 0 / −2 / −5 at hospital-like settings for formulas 1 / 2 / 3. Explosion is the class where the shared parameter values mean something different, as explained below.

### Per-class real detections within 5 s

| Hazard | Events | Home released | Home 1 | Home 2 | Home 3 | Hospital-like released | Hospital-like 1 | Hospital-like 2 | Hospital-like 3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Explosion / fireworks | 66 | 58 | 59 | 51 | 52 | 46 | 40 | 40 | 40 |
| Glass break | 44 | 16 | 16 | 13 | 13 | 7 | 7 | 8 | 8 |
| Scream | 50 | 36 | 36 | 34 | 34 | 35 | 35 | 34 | 34 |
| Alarm | 6 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| Baby cry | 56 | 50 | 50 | 48 | 48 | 41 | 41 | 41 | 37 |
| Siren | 16 | 15 | 15 | 15 | 12 | 15 | 15 | 15 | 15 |
| Dog bark | 52 | 48 | 48 | 47 | 48 | 45 | 45 | 45 | 47 |
| Adult cry | 63 | 39 | 39 | 40 | 37 | 33 | 33 | 31 | 30 |

## Results at 2 alarms per hazard per day

All four arms are recalibrated at 2.5/24 per hour on the same backgrounds, including source offsets. The parameters stay as selected at the released budget. These reference counts differ slightly from the 2/day Strix 3.5 rows in the frame_mn06 report, which rebuilt the detector through the recipe.

| Profile | Fallback formula | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s | Real gained / lost | 95% interval, real recall difference |
|---|---|---:|---:|---:|---:|---|
| Home | Released (Strix 3.5) | 8 | 1,218 / 2,275 (53.54%) | **282 / 353 (79.89%)** | | |
| Home | 1. Floored logit | 10 | 1,229 / 2,275 (54.02%) | 283 / 353 (80.17%) | +1 / −0 | 0.00 to +0.83 pts |
| Home | 2. Leaky CUSUM | 8 | 1,206 / 2,275 (53.01%) | 281 / 353 (79.60%) | +7 / −8 | −2.26 to +2.17 pts |
| Home | 3. Local contrast | 12 | 1,231 / 2,275 (54.11%) | 272 / 353 (77.05%) | +4 / −14 | −4.96 to −0.41 pts |
| Hospital-like | Released (Strix 3.5) | 16 | 1,424 / 2,185 (65.17%) | **240 / 353 (67.99%)** | | |
| Hospital-like | 1. Floored logit | 16 | 1,417 / 2,185 (64.85%) | 235 / 353 (66.57%) | +0 / −5 | −3.08 to 0.00 pts |
| Hospital-like | 2. Leaky CUSUM | 15 | 1,449 / 2,185 (66.32%) | 237 / 353 (67.14%) | +5 / −8 | −2.81 to +1.59 pts |
| Hospital-like | 3. Local contrast | 17 | 1,397 / 2,185 (63.94%) | 234 / 353 (66.29%) | +4 / −10 | −3.74 to +0.54 pts |

Floored logit gains one real event at home with two more background episodes. The leaky CUSUM is the closest:
- At home it has the same background count and one fewer real hit.
- At hospital-like settings it has one fewer background episode, 25 more mixture hits and three fewer real hits.

Excluding explosions, the leaky CUSUM gains 4 real events at home and 2 at hospital-like settings. This split was made after seeing the results, and both intervals include zero.

## Why each formula fails to help

**Floored logit changes almost nothing except explosions.** At the released budget, the fallback thresholds are 7.5 to 17.8 summed log-odds for seven of the eight hazards. The home glass-break threshold, for example, is 8.01, an average of 2.67 per window. A window that a floor of −2 to 0 lifts is far too low to complete such a sum. The recalibrated thresholds of those seven hazards therefore stay unchanged. A low-to-high run such as −4.0, +0.5, +2.6 sums to −0.9 with the released formula and to +3.1 with a floor of 0. Both are far below 8.01.

Explosion is the exception because of its score scale:
- Its score source shifts each site's scores by a calibrated offset, so the primary threshold sits at log-odds 0 (probability 0.5).
- Its released fallback threshold is negative: −4.56 at home and −3.12 at hospital-like settings. That fallback catches explosions with three windows just under the primary threshold, for example around −1 or −2 each.
- The floors, μ and z_min are absolute values shared by all hazards. For explosion they therefore sit at or just below the primary threshold.
- A floor of 0 lifts every sub-threshold explosion window to the threshold itself. A floor of −2 removes most of the difference between quiet windows and near-threshold ones. At home the floor of −2 still separates enough to gain one real explosion, plus 11 explosion test mixtures for one lost. At hospital-like settings the selected floor of 0 makes the explosion fallback unusable within the budget, and its threshold becomes infinite. Six real explosions are lost, along with 17 test mixtures.

**Leaky CUSUM and local contrast trade released detections for new ones, and the trade is negative.**
- Both catch events whose log-odds rise from a low level. Among the local-contrast gains at hospital-like settings are:
  - a glass break going −4.3, −2.6, +1.9, +4.6, +6.0;
  - a glass break going −1.8, −2.9, +2.0, +6.9, +4.3;
  - a dog bark going −3.0, −4.1, −4.0, +5.9, +9.1.
- At hospital-like settings, both formulas raise glass-break test mixture hits:
  - leaky CUSUM: +24 / −1;
  - local contrast: +25 / −2.
- Real glass breaks move from 7 to 8 with either formula.

They lose two kinds of events the released sum catches:
- **Sustained evidence without a rise.** A sustained evidence plateau such as the baby cry +2.4, +3.8, +2.0, +2.9, +3.4 or the siren +2.6, +3.7, +3.3, +4.1 has no contrast with its own recent past. The leaky CUSUM also discounts it, because μ = 2 subtracts most of each window.
- **Near-threshold explosion windows.** With μ = 2 above the explosion threshold, every sub-threshold explosion window lowers the CUSUM, so that fallback is disabled at both sites. Local contrast raises the explosion threshold to +7.8 at home.

Applied to every hazard, these losses outweigh the gains. Local contrast also adds one test background episode at home and two at hospital-like settings.

## Selection on development data

Each formula's parameters were chosen per site on the calibration background and 1,700 development mixtures only, before any test feature or real-life label was loaded. The objective was class-weighted hits within 5 s. Ties went to more hits, then to fewer calibration episodes. The table shows development hits within 5 s and combined calibration episodes per grid point. The released formula scores 1,197 hits with 14 episodes at home and 951 hits with 15 episodes at hospital-like settings.

| Formula | Parameters | Home hits | Home episodes | Hospital-like hits | Hospital-like episodes |
|---|---|---:|---:|---:|---:|
| 1. Floored logit | floor −2 | **1,206** | 14 | 948 | 15 |
| | floor −1 | 1,192 | 14 | 944 | 15 |
| | floor 0 | 1,188 | 13 | **944** | 14 |
| 2. Leaky CUSUM | γ 0.6, μ −1 / 0 / 1 / 2 | 1,173 / 1,179 / 1,180 / 1,177 | 13 / 12 / 11 / 10 | 926 / 948 / 962 / **964** | 15 / 14 / 14 / 14 |
| | γ 0.75, μ −1 / 0 / 1 / 2 | 1,153 / 1,174 / 1,184 / **1,180** | 15 / 14 / 12 / 10 | 894 / 922 / 935 / 952 | 15 / 14 / 14 / 14 |
| 3. Local contrast | K 3, z_min −1 / 0 / 1 | **1,157** / 1,154 / 1,153 | 15 / 15 / 14 | **952** / 948 / 947 | 15 / 15 / 14 |
| | K 5, z_min −1 / 0 / 1 | 1,151 / 1,148 / 1,147 | 15 / 15 / 14 | 946 / 941 / 944 | 15 / 15 / 14 |
| | K 8, z_min −1 / 0 / 1 | 1,145 / 1,143 / 1,141 | 15 / 15 / 14 | 936 / 928 / 932 | 15 / 15 / 14 |

Bold marks the selected point. The hospital-like floored logit at 0 wins on class weighting despite fewer raw hits than floor −2.

On the class-weighted objective, only four grid points beat the release on development data:
- At home, the floored logit at −2, which gains 6 explosion and 3 dog-bark events.
- At hospital-like settings, the leaky CUSUM at γ 0.6 with μ 0, 1 or 2.

The selected point, μ 2, gains 13 development events. On real recordings it detects 8 fewer events than the release, with 4 gained and 12 lost.

## Limitations

- **The parameter grids are partly this experiment's choice:**
  - The floors (−2, −1, 0) and the γ values (0.6, 0.75) come from the design being replicated.
  - The CUSUM offset μ (−1, 0, 1, 2), the contrast history K (3, 5, 8) and the contrast floor z_min (−1, 0, 1) were chosen here because the design gave no values.
  - All of these are absolute log-odds shared by the eight hazards. The design described μ relative to the background level. A per-hazard or background-relative μ, floor or z_min was not tested; for explosion, it would keep the parameters away from the primary threshold.
  - A window with no earlier non-primary window in its segment contributes zero contrast.
- **Development mixtures give history-based formulas little lead-in.**
  - Of the 1,700 development events, 750 start inside the first window of their clip. Only 3 have 8 earlier background windows.
  - The test mixtures are similar: 719 of 2,275 home events and 679 of 2,185 hospital-like events start in the first window.
  - This favours short histories (K 3) during selection.
  - Real recordings have long lead-ins, and local contrast still loses 18–20 real events there. The shortage does not explain the result, but a longer-history setting was never fairly selected.
- **Each formula replaces the fallback for all eight hazards.** The glass-break gains at hospital-like settings suggest that a contrast or CUSUM path could help one hazard. Testing that would be a different experiment: a per-hazard choice of formula, or a new path added beside the released fallback.

## Protocol

- Keep the released home thresholds and the hospital-like draw 2 as references. Calibrating the released formula on those backgrounds must reproduce the released fallback thresholds exactly, and the script asserts this.
- For each formula and parameter point, keep the reference's primary thresholds and source offsets. Recalibrate only each hazard's fallback threshold with \`fallback_threshold\` at the recipe budget, on the first 24 h of SINS Node1 for home and on the five CochlScene Train calibration draws for hospital-like settings.
- Choose each formula's parameters on the released draw and budget, as described above. Reuse them at 2 alarms per hazard per day, for which the released system's source offsets and thresholds are recalibrated at 2.5/24 per hour, as the recipe converts a nominal daily budget. Write \`calibration.json\` with every frozen threshold before loading test features or real-life labels.
- Measure SINS test mixtures plus the SINS test adult-cry part at home, and CochlScene Test mixtures at hospital-like settings. These are the same test sets as the joint-calibration study. Count background episodes on SINS test and on reviewed CochlScene Val.
- The released reference must reproduce 5 background episodes, 1,142 mixture hits and 267 real hits at home, and 8, 1,330 and 227 at hospital-like settings. The script asserts this.
- Replay the real recordings with the runtime detector, changing only its fallback, under the standard class-aware rule for the alarm/siren and scream/adult-cry pairs. \`results.json\` lists every gained and lost real event at the released draw with its class log-odds from 4 s before onset to 5 s after.

## Reproduce

Run from a checkout with the standard Strix 3.5 INT8 window cache, both CochlScene Test hospital-like manifests and feature caches, and the cached features for the 98 labelled recordings. The real-life labels are read from this checkout's \`research/real_life_labels\`; the recorded results use the labels at \`06a2dc2\`. The full run takes under a minute on one CPU thread.

\`\`\`bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \\
  python research/benchmark_results/labelled_hazards/strix_fallback_variants/experiment.py \\
  results/strix_fallback_variants
\`\`\`
`,ce=`# Strix with fixed background gain across hazard levels

Paired fp32 test using the published 2 s Strix heads, 1 s hop and 0.5 false alarms/hour calibration budget. The experimental renderer keeps the same background waveform and applies only the requested event gain. Floating-point samples can exceed full scale and pass directly into the existing front end. The original mixer remains the default.

The same test manifests, window indices, event boundaries, model weights, classes, thresholds, and temporal rules were used for each pair. SINS uses the first 24 hours for calibration. ASC uses ASC tune thresholds; CochlScene uses validation backgrounds for the corresponding scene group. False alarms are scored on identical background streams. The hospital-like subset overlaps the CochlScene all-scenes result.

## Recall and false alarms

Recall cells show original → experimental. Loud includes +20/+30 dB and mid includes +6/+10 dB plus +12 dB for scream. Gained/lost counts compare individual scored event mixtures across all levels. Fire is a bonus excluded from scored recall. FA counts, exposure and rates apply to both renderers.

| Setting | Strix | Loud | Mid | 0 dB | Gained / lost | FA / hours (FA/h) |
|---|---|---:|---:|---:|---:|---:|
| SINS home | MN02 | 49.2% → 49.5% | 10.2% → 10.3% | 1.7% → 2.0% | 6 / 1 | 1 / 13.58 (0.07) |
| SINS home | MN04 | 74.8% → 74.7% | 38.1% → 38.1% | 14.4% → 14.4% | 3 / 4 | 2 / 13.58 (0.15) |
| Unseen ASC | MN02 | 79.9% → 80.0% | 49.2% → 49.2% | 23.2% → 23.2% | 2 / 1 | 5 / 3.25 (1.54) |
| Unseen ASC | MN04 | 84.5% → 84.1% | 61.1% → 61.1% | 37.9% → 37.9% | 1 / 4 | 3 / 3.25 (0.92) |
| CochlScene all | MN02 | 45.9% → 46.7% | 18.1% → 18.1% | 5.9% → 5.9% | 40 / 33 | 12 / 21.35 (0.56) |
| CochlScene all | MN04 | 49.2% → 49.2% | 20.1% → 20.0% | 7.9% → 8.2% | 38 / 38 | 15 / 21.35 (0.70) |
| Hospital-like subset | MN02 | 62.4% → 62.9% | 22.9% → 22.9% | 6.9% → 6.9% | 10 / 8 | 17 / 6.61 (2.57) |
| Hospital-like subset | MN04 | 71.7% → 73.0% | 47.0% → 46.7% | 15.8% → 15.8% | 7 / 4 | 12 / 6.61 (1.82) |

## SINS per hazard

Each cell shows original → experimental recall.

| Hazard | MN02 loud | MN02 mid | MN04 loud | MN04 mid |
|---|---:|---:|---:|---:|
| explosion | 58.3% → 58.3% | 0.0% → 0.0% | 66.7% → 66.7% | 16.7% → 16.7% |
| glass_break | 12.9% → 13.4% | 1.6% → 1.6% | 66.7% → 66.1% | 22.6% → 22.6% |
| scream | 68.7% → 69.2% | 16.8% → 16.8% | 78.6% → 79.7% | 45.8% → 45.8% |
| alarm | 29.4% → 29.4% | 5.9% → 5.9% | 41.2% → 41.2% | 35.3% → 35.3% |
| baby_cry | 45.0% → 45.0% | 17.5% → 17.5% | 82.5% → 82.5% | 50.0% → 50.0% |
| siren | 71.3% → 71.3% | 19.1% → 19.1% | 90.4% → 89.4% | 77.7% → 77.7% |
| fireworks | 65.0% → 66.4% | 7.9% → 8.6% | 70.7% → 70.7% | 8.6% → 8.6% |
| dog_bark | 46.9% → 46.3% | 3.7% → 3.7% | 80.2% → 79.6% | 42.0% → 42.0% |

## Waveform check and reproduction

For the reviewed SINS fireworks example the background prefix was sample-identical at +6, +10 and +20 dB. After the 8 kHz filter, subtracting the common background gave foreground RMS steps of +4.000 and +10.000 dB. Full-band float peaks were 0.798, 1.267 and 4.019. Values above 1 represent an idealized signal with extra headroom. A real microphone or converter can saturate. These results measure sensitivity to synthetic test rendering with the existing trained models.

From the repository root with the v6 caches, original audio and Strix heads available:

\`\`\`bash
.venv/bin/python scripts/strix_mixer_experiment.py --extract
.venv/bin/python scripts/strix_mixer_experiment.py
\`\`\`
`,le=`# Strix 3.5 with 23 and 527 AudioSet logits

Both variants use the shipped MN04 INT8 backbone and the same 192 pooled block features. The 527-logit graph preserves every operation and output in the released feature model. A new INT8 pointwise convolution reads the classifier's shared 512-value INT8 hidden activation. Its filters and bias come from the other 504 rows of the original MN04 AudioSet classifier. Filters use symmetric per-channel quantization and all 504 output logits use scale 0.125 and zero point 64. The wide head inputs contain each AudioSet class exactly once. The original 23 values retain their individual output quantization.

Both variants refit the three Strix 3.5 heads on the same window tables, head architectures and regularization search. The experiment uses the released k-of-n and evidence-accumulation rules and the released relabelling. Explosion retains its released mapping from the four explosion and fireworks logits and receives the same inputs in both variants. The adult-cry head retains its two-window context. Its training validation selected weight decay 0.01 for 23 logits and 0 for 527 logits. TFLite Micro spot checks cover the expanded graph. Both variants read the same fresh outputs for their shared 23 logits and 192 block features, including on the 98 recordings. The cache audit records any differences against the old cached run. A fresh run of the stock graph checks every such window on the 98 recordings.

## Evaluation

Both variants use the designated home and hospital calibration recordings. The report includes the recipe's normal thresholds, an operating point matched on calibration audio, and points matched retrospectively on background streams. The latter give a direct comparison at the same observed burden. The hospital point matched on reviewed CochlScene Val can also be checked on CochlScene Test with the same thresholds.

The threshold sweep moves the primary, accumulation, or both thresholds around each variant's normal estimate. Its grid spans −1.5 to +1.5 logit units at 0.02 increments. The accumulation cutoff moves by three times the offset, in its summed log-odds units. It chooses the best macro recall on CochlScene Train development mixtures among settings with the requested episode count, with total development recall and the smallest absolute change as tie-breaks. The development examples come from the training corpus. Test event annotations play no role in choosing thresholds. Counts on unreviewed CochlScene Test measure alerts on background audio.

Event metrics use the 5-second detection deadline. Mixtures require the exact class. The 98 real recordings use the repository's class-aware matching, including its known label-pair handling. CochlScene Test mixtures have no adult-cry examples.

The PC experiment graph is 1,238,472 bytes, compared with 965,856 bytes for the production feature graph. The [results report](results.md) lists detection and background counts by hazard.

The [selected-logit experiment](selected.md) compares a separate glass or alarm output against the 23-logit base.

## Reproduction

Use the repository data root with the source datasets, checkpoints, stock Strix caches and real-life recording caches. The project export Python environment and optional exact INT8 delegate work with these scripts. The generated graph, feature cache and intermediate reports live under \`results/strix_full_audioset\`.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/strix_full_audioset
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$study/extract_features.py" export
python "$study/extract_features.py" datasets --workers 12
python "$study/extract_features.py" real --workers 8
python "$study/extract_features.py" parity
python "$study/compare.py" train 23
python "$study/compare.py" train 527
python "$study/compare.py" evaluate 23
python "$study/compare.py" evaluate 527
\`\`\`
`,ue=`# Strix 3.5 results

Each pair reports **23 logits → 527 logits**. Detection counts use a five-second deadline. Both variants use the same 98 real recordings and 353 events.

| Profile and operating point | Real detections | Mixture detections | SINS Test or CochlScene Val episodes | CochlScene Test episodes | Calibration episodes |
|---|---:|---:|---:|---:|---:|
| Home, Recipe thresholds | 267 → 242 / 353 | 1142 → 1143 / 2275 | 5 → 5 | — | 14 → 15 |
| Home, Calibration cap of 14 episodes | 267 → 242 / 353 | 1142 → 1141 / 2275 | 5 → 5 | — | 14 → 13 |
| Home, matched on SINS Test | 277 → 248 / 353 | 1172 → 1172 / 2275 | 5 → 5 | — | 26 → 25 |
| Hospital, Recipe thresholds | 227 → 216 / 353 | 1330 → 1306 / 2185 | 8 → 6 | 10 → 8 | 15 → 15 |
| Hospital, Matched on calibration audio | 227 → 216 / 353 | 1330 → 1306 / 2185 | 8 → 6 | 10 → 8 | 15 → 15 |
| Hospital, matched on CochlScene Val | 230 → 232 / 353 | 1348 → 1369 / 2185 | 8 → 8 | 11 → 14 | 20 → 40 |
| Hospital, Matched on CochlScene Test | 239 → 224 / 353 | 1363 → 1347 / 2185 | 12 → 7 | 10 → 10 | 30 → 27 |

At the five-episode SINS operating point, the wide model ties on mixture detections and loses 29 timely real detections. At the ten-episode CochlScene Test operating point, it loses 16 mixture detections and 15 real detections. Matching eight episodes on reviewed CochlScene Val gives the wide model two additional real detections and 21 additional test mixture detections. Transferring that configuration to the separate CochlScene Test background raises the observed count from 11 to 14 relative to the matched baseline.

On the shared observed budgets, glass break gains four real detections at home and three for the hospital-like profile. The corresponding glass-specific background counts go from zero to three on SINS Test and three to zero on CochlScene Test. Since the matching constraint is total episodes, the distribution across hazards can change. At home the calibration sweep found 13 episodes for the wide arm under the cap of 14.

## Home, matched on SINS Test

The matched background recorded 5 and 5 episodes over 13.58 h.

| Hazard | Real events | Real detections | Mixture events | Mixture detections | Background episodes for class |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 59 → 59 | 380 | 132 → 139 | 0 → 0 |
| glass_break | 44 | 19 → 23 | 465 | 157 → 195 | 0 → 3 |
| scream | 50 | 37 → 24 | 455 | 333 → 309 | 0 → 0 |
| alarm | 6 | 5 → 5 | 85 | 43 → 36 | 0 → 0 |
| baby_cry | 56 | 51 → 47 | 160 | 95 → 81 | 2 → 0 |
| siren | 16 | 15 → 15 | 235 | 154 → 166 | 1 → 1 |
| dog_bark | 52 | 48 → 44 | 405 | 230 → 218 | 1 → 1 |
| adult_cry | 63 | 43 → 31 | 90 | 28 → 28 | 2 → 0 |

## Hospital, matched on CochlScene Val

The matched background recorded 8 and 8 episodes over 6.475 h.

| Hazard | Real events | Real detections | Mixture events | Mixture detections | Background episodes for class |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 46 → 53 | 380 | 119 → 134 | 2 → 3 |
| glass_break | 44 | 7 → 10 | 465 | 229 → 257 | 2 → 0 |
| scream | 50 | 36 → 33 | 455 | 370 → 383 | 2 → 1 |
| alarm | 6 | 5 → 5 | 85 | 62 → 45 | 0 → 1 |
| baby_cry | 56 | 42 → 46 | 160 | 129 → 137 | 1 → 2 |
| siren | 16 | 15 → 13 | 235 | 180 → 144 | 0 → 0 |
| dog_bark | 52 | 45 → 45 | 405 | 259 → 269 | 1 → 1 |
| adult_cry | 63 | 34 → 27 | 0 | — | 0 → 0 |

## Hospital, matched on CochlScene Test

The matched background recorded 10 and 10 episodes over 6.61 h.

| Hazard | Real events | Real detections | Mixture events | Mixture detections | Background episodes for class |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 52 → 48 | 380 | 126 → 128 | 1 → 1 |
| glass_break | 44 | 7 → 10 | 465 | 237 → 255 | 3 → 0 |
| scream | 50 | 37 → 31 | 455 | 370 → 379 | 2 → 1 |
| alarm | 6 | 5 → 5 | 85 | 63 → 43 | 1 → 0 |
| baby_cry | 56 | 42 → 46 | 160 | 128 → 132 | 2 → 7 |
| siren | 16 | 15 → 12 | 235 | 179 → 142 | 0 → 0 |
| dog_bark | 52 | 45 → 45 | 405 | 260 → 268 | 1 → 1 |
| adult_cry | 63 | 36 → 27 | 0 | — | 0 → 0 |

The dataset cache audit compared 659,797 shared windows against the old extraction and found 0 windows with differences. The old real-life archive differed on 4 windows across 2 recordings. Both model variants used the same freshly extracted common features. Class-specific episode counts can overlap.

The [full results](results.json) include thresholds, class latency, detections by mixture level and each calibration and background count.
`,de=`# Adding selected AudioSet logits to Strix 3.5

The base starts with the refitted 23-logit Strix 3.5 heads, pooled MN04 block features, and released decision rules from the [23–527 experiment](results.md). Each candidate retrains only a single output on the same 218,419 labelled training windows, with the same binary cross-entropy weighting and regularization. The 23-logit refit control also trains a single output to measure the effect of refitting alone.

| Arm | AudioSet logits added | Output refitted |
|---|---|---|
| Glass +4 | 442 Chink, clink · 441 Glass · 470 Breaking · 443 Shatter | Glass breaking |
| Glass +6 | The four glass logits and 364 Dishes, pots, and pans · 365 Cutlery, silverware | Glass breaking |
| Alarm +2 | 398 Buzzer · 388 Alarm | Alarm |

Each operating point starts with the previous 23-logit policy for that profile and background set. The seven thresholds outside the target hazard are fixed within each comparison. The target thresholds are first calibrated on the original calibration audio and then swept with the same grid for every arm. Within the observed episode budget, selection ranks candidates by timely target recall and delay on development mixtures from CochlScene Train. Those mixtures come from the training corpus. The real and test mixture event labels are used for evaluation.

The **total** comparison uses the global episode budget. The **total and class** comparison also caps target-class episodes at the original 23-logit operating point. The tables show observed counts so differences in achieved budgets remain visible. Alerts on CochlScene Test have not been individually reviewed. All detections in the tables use a five-second deadline. Each profile replays the same 98 recordings and 353 labelled events.

## Result summary

Glass +6 gives the strongest held-out hospital-like result on real recordings. At ten total and three glass episodes on CochlScene Test, real glass recall is 8/44 for the 23-logit base, 14/44 for +4 and 15/44 for +6. The same arms score 252/465, 285/465 and 289/465 on the CochlScene Test mixtures. Refitting with 23 gives the same counts as the base at both matched budgets. In the home profile the SINS match gives 22/44, 15/44 and 18/44 on real glass, respectively. Both extended arms score 183/465 on the mixtures, versus 163/465 for the base.

The independent calibration transfer also favours the glass extension in the hospital-like profile. At fifteen CochlScene Train episodes and two glass episodes, +6 scores 14 real glass hits versus 9 for the base. Applying the selected thresholds on CochlScene Test yields ten total and three glass episodes for +6, versus twelve total and five glass episodes for the base. At home the original calibration gives +6 two more real glass hits and two more SINS background episodes.

Alarm +2 gives five of six real alarm detections for both profiles, equal to the base. Alarm mixture counts at the matched Test points move from 44 to 40 on SINS and from 64 to 66 on CochlScene. The two target refit controls match the base detection counts at all three test operating points. Every reported arm attains the requested total and target-class episode counts on the matching background, and the two matching constraints select the same threshold pairs in this run.

## SINS Test matching

| Output and model | Budget | Real target hits | Mixture target hits | Real all eight | Mixture all eight | Total background episodes | Class episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| glass_break · base | total | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · base | total_and_class | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · refit23 | total | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · refit23 | total_and_class | 22/44 | 163/465 | 280/353 | 1178/2275 | 5 | 0 |
| glass_break · glass4 | total | 15/44 | 183/465 | 273/353 | 1198/2275 | 5 | 0 |
| glass_break · glass4 | total_and_class | 15/44 | 183/465 | 273/353 | 1198/2275 | 5 | 0 |
| glass_break · glass6 | total | 18/44 | 183/465 | 276/353 | 1198/2275 | 5 | 0 |
| glass_break · glass6 | total_and_class | 18/44 | 183/465 | 276/353 | 1198/2275 | 5 | 0 |
| alarm · base | total | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · base | total_and_class | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · refit23 | total | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · refit23 | total_and_class | 5/6 | 44/85 | 277/353 | 1173/2275 | 5 | 0 |
| alarm · alarm2 | total | 5/6 | 40/85 | 277/353 | 1169/2275 | 5 | 0 |
| alarm · alarm2 | total_and_class | 5/6 | 40/85 | 277/353 | 1169/2275 | 5 | 0 |

## CochlScene Val matching

| Output and model | Budget | Real target hits | Mixture target hits | Real all eight | Mixture all eight | Total background episodes | Class episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| glass_break · base | total | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · base | total_and_class | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · refit23 | total | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · refit23 | total_and_class | 9/44 | 246/465 | 232/353 | 1365/2185 | 8 | 2 |
| glass_break · glass4 | total | 13/44 | 270/465 | 236/353 | 1389/2185 | 8 | 2 |
| glass_break · glass4 | total_and_class | 13/44 | 270/465 | 236/353 | 1389/2185 | 8 | 2 |
| glass_break · glass6 | total | 15/44 | 290/465 | 238/353 | 1409/2185 | 8 | 2 |
| glass_break · glass6 | total_and_class | 15/44 | 290/465 | 238/353 | 1409/2185 | 8 | 2 |
| alarm · base | total | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · base | total_and_class | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · refit23 | total | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · refit23 | total_and_class | 5/6 | 64/85 | 230/353 | 1350/2185 | 8 | 0 |
| alarm · alarm2 | total | 5/6 | 63/85 | 230/353 | 1349/2185 | 8 | 0 |
| alarm · alarm2 | total_and_class | 5/6 | 63/85 | 230/353 | 1349/2185 | 8 | 0 |

## CochlScene Test matching

| Output and model | Budget | Real target hits | Mixture target hits | Real all eight | Mixture all eight | Total background episodes | Class episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| glass_break · base | total | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · base | total_and_class | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · refit23 | total | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · refit23 | total_and_class | 8/44 | 252/465 | 240/353 | 1378/2185 | 10 | 3 |
| glass_break · glass4 | total | 14/44 | 285/465 | 246/353 | 1411/2185 | 10 | 3 |
| glass_break · glass4 | total_and_class | 14/44 | 285/465 | 246/353 | 1411/2185 | 10 | 3 |
| glass_break · glass6 | total | 15/44 | 289/465 | 247/353 | 1415/2185 | 10 | 3 |
| glass_break · glass6 | total_and_class | 15/44 | 289/465 | 247/353 | 1415/2185 | 10 | 3 |
| alarm · base | total | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · base | total_and_class | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · refit23 | total | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · refit23 | total_and_class | 5/6 | 64/85 | 239/353 | 1364/2185 | 10 | 1 |
| alarm · alarm2 | total | 5/6 | 66/85 | 239/353 | 1366/2185 | 10 | 1 |
| alarm · alarm2 | total_and_class | 5/6 | 66/85 | 239/353 | 1366/2185 | 10 | 1 |

## Thresholds chosen on calibration audio

These points match on the original calibration stream and then transfer to separate background sets.

| Profile | Output and model | Calibration episodes | SINS Test or CochlScene Val episodes | CochlScene Test episodes | Real target hits | Mixture target hits |
|---|---|---:|---:|---:|---:|---:|
| home | glass_break · base | 14 | 5 | — | 21 | 161 |
| home | glass_break · refit23 | 14 | 5 | — | 21 | 161 |
| home | glass_break · glass4 | 14 | 8 | — | 23 | 195 |
| home | glass_break · glass6 | 14 | 7 | — | 23 | 190 |
| home | alarm · base | 14 | 6 | — | 5 | 39 |
| home | alarm · refit23 | 14 | 6 | — | 5 | 39 |
| home | alarm · alarm2 | 14 | 5 | — | 5 | 40 |
| hospital | glass_break · base | 15 | 10 | 12 | 9 | 246 |
| hospital | glass_break · refit23 | 15 | 10 | 12 | 9 | 246 |
| hospital | glass_break · glass4 | 15 | 9 | 10 | 14 | 280 |
| hospital | glass_break · glass6 | 15 | 8 | 10 | 14 | 276 |
| hospital | alarm · base | 15 | 8 | 10 | 5 | 62 |
| hospital | alarm · refit23 | 15 | 8 | 10 | 5 | 62 |
| hospital | alarm · alarm2 | 15 | 8 | 10 | 5 | 62 |

The [three-rule follow-up](selected_early.md) replays these glass fits with the locked early-alert branch.

## Reproduction

Create the full feature cache, real cache and 23-logit reference results with the commands in the [experiment setup](README.md).

\`\`\`bash
python research/benchmark_results/labelled_hazards/strix_full_audioset/selected.py
\`\`\`

The [full results](selected_results.json) contain counts and latency by hazard, onset signal level, matched thresholds and background split.
`,fe=`# Selected glass logits with the three-rule Strix policy

The experiment reuses the one-output fits from the [selected-logit comparison](selected.md). The released k-of-n and evidence-accumulation rules are joined by the [locked auxiliary early-alert policy](../strix_score_history/final_validation.md). The glass early statistic uses the locked eight-window coefficients at home and the current logit for the hospital-like profile. The expanded heads change the input logit sequence. Their glass thresholds are recalibrated on the original site background. The other seven hazards keep the released head scores and the locked decision policy in each comparison.

The replay verifies the locked baseline on both profiles. For the matched rows, glass k-of-n, accumulation and early-alert cutoffs are selected in the same search for each arm, within the locked baseline’s combined episode count and glass episode count on that stream. The development mixture labels rank timely glass recall and delay. These mixtures come from CochlScene Train and overlap the training corpus. The held-out real and test mixture event labels contribute only to the reported results. All detection counts use a five-second deadline.

At the CochlScene Test match of ten total and three glass episodes, the 23-logit control detects 8/44 real glass events. The +4 and +6 variants detect 14/44 and 15/44. The mixture counts are 254/465, 299/465 and 297/465. On SINS, all three variants attain five total episodes and zero glass episodes. The 23-logit control leads on real glass events with 22/44, compared with 15/44 and 18/44.

The hospital-like +6 configuration also transferred from the calibration stream. At fifteen total and two glass calibration episodes, it detects fourteen real events versus eight for the 23-logit control. The observed CochlScene Test background episodes fall from eleven to ten overall and from four to three for glass.

| Profile and matching stream | Model | Real glass | Mixture glass | Real all eight | Mixture all eight | Matched stream total episodes | Glass episodes |
|---|---|---:|---:|---:|---:|---:|---:|
| home · calibration | 23 logits | 21/44 | 162/465 | 272/353 | 1160/2275 | 14 | 2 |
| home · calibration | 23 logits, glass refit | 21/44 | 162/465 | 272/353 | 1160/2275 | 14 | 2 |
| home · calibration | +4 glass logits | 23/44 | 197/465 | 274/353 | 1195/2275 | 14 | 2 |
| home · calibration | +6 with kitchen logits | 23/44 | 190/465 | 274/353 | 1188/2275 | 14 | 2 |
| home · reviewed | 23 logits | 22/44 | 163/465 | 273/353 | 1161/2275 | 5 | 0 |
| home · reviewed | 23 logits, glass refit | 22/44 | 163/465 | 273/353 | 1161/2275 | 5 | 0 |
| home · reviewed | +4 glass logits | 15/44 | 183/465 | 266/353 | 1181/2275 | 5 | 0 |
| home · reviewed | +6 with kitchen logits | 18/44 | 183/465 | 269/353 | 1181/2275 | 5 | 0 |
| hospital · calibration | 23 logits | 8/44 | 257/465 | 228/353 | 1364/2185 | 15 | 2 |
| hospital · calibration | 23 logits, glass refit | 8/44 | 257/465 | 228/353 | 1364/2185 | 15 | 2 |
| hospital · calibration | +4 glass logits | 13/44 | 286/465 | 233/353 | 1393/2185 | 15 | 2 |
| hospital · calibration | +6 with kitchen logits | 14/44 | 288/465 | 234/353 | 1395/2185 | 15 | 2 |
| hospital · reviewed | 23 logits | 9/44 | 256/465 | 229/353 | 1363/2185 | 8 | 2 |
| hospital · reviewed | 23 logits, glass refit | 9/44 | 256/465 | 229/353 | 1363/2185 | 8 | 2 |
| hospital · reviewed | +4 glass logits | 13/44 | 283/465 | 233/353 | 1390/2185 | 8 | 2 |
| hospital · reviewed | +6 with kitchen logits | 15/44 | 296/465 | 235/353 | 1403/2185 | 8 | 2 |
| hospital · test | 23 logits | 8/44 | 254/465 | 228/353 | 1361/2185 | 10 | 3 |
| hospital · test | 23 logits, glass refit | 8/44 | 254/465 | 228/353 | 1361/2185 | 10 | 3 |
| hospital · test | +4 glass logits | 14/44 | 299/465 | 234/353 | 1406/2185 | 10 | 3 |
| hospital · test | +6 with kitchen logits | 15/44 | 297/465 | 235/353 | 1404/2185 | 10 | 3 |

## Transfer from matched calibration thresholds

| Profile | Model | Calibration total / glass | SINS Test or CochlScene Val total / glass | CochlScene Test total / glass | Real glass | Mixture glass |
|---|---|---:|---:|---:|---:|---:|
| home | 23 logits | 14 / 2 | 5 / 0 | — | 21/44 | 162/465 |
| home | 23 logits, glass refit | 14 / 2 | 5 / 0 | — | 21/44 | 162/465 |
| home | +4 glass logits | 14 / 2 | 8 / 3 | — | 23/44 | 197/465 |
| home | +6 with kitchen logits | 14 / 2 | 7 / 2 | — | 23/44 | 190/465 |
| hospital | 23 logits | 15 / 2 | 10 / 4 | 11 / 4 | 8/44 | 257/465 |
| hospital | 23 logits, glass refit | 15 / 2 | 10 / 4 | 11 / 4 | 8/44 | 257/465 |
| hospital | +4 glass logits | 15 / 2 | 9 / 3 | 10 / 3 | 13/44 | 286/465 |
| hospital | +6 with kitchen logits | 15 / 2 | 8 / 2 | 10 / 3 | 14/44 | 288/465 |

The test background episodes on CochlScene Test were not individually reviewed. The [full results](selected_early_results.json) preserve each fitted head hash, thresholds, exact episode counts, and all eight class results including delay.

## Reproduction

Generate the feature caches and the selected heads using the [selected-logit setup](selected.md), then run from the repository data root.

\`\`\`bash
python research/benchmark_results/labelled_hazards/strix_full_audioset/selected_early.py
\`\`\`
`,pe=`# Strix 3.5 glass-break spectral verification

Rule 4 is an experimental PC replay for glass break. It takes the current 2 s log-mel spectrogram and the glass score from the frozen Strix 3.5 INT8 backbone. The reference is the [locked three-rule policy](../strix_score_history/final_validation.md) with k-of-n, accumulation and early alert.

When those rules are silent for glass break, the verifier can add a glass alert at the end of the current window. It finds the dominant rise in the 2–7.8 kHz bands and measures its breadth, the high-to-mid energy ratio, subsequent bursts and high-band decay. A window with less than 120 ms of available tail after the onset abstains. A regularized linear verifier fits those cues on the development selection split. The replay reconstructs the spectrogram only for eligible windows and reuses the cached backbone outputs.

The main arm checks scores up to one logit below the profile's released primary threshold. The expanded arm also checks single peaks at or above that threshold if all three rules are silent for glass. The actual primary probabilities are 0.9451 at home and 0.9923 for the designated hospital-like profile. The score-only control runs the same two gates and uses the Strix glass logit as the confirmation score.

## Development check

Each profile replays the same 54 glass events on held-out development mixtures. The split holds out event source clips from the verifier fit. The background checks use 13.58 h of SINS Test and 6.475 h of CochlScene Val after the existing review exclusions. Each cutoff was set on separate calibration audio, at the highest eligible confirmation score observed there. Alerts require a strict exceedance. The fit and cutoff selection used only development mixtures and calibration audio.

| Policy | Home glass hits within 5 s | Home background episodes | Hospital-like glass hits within 5 s | Hospital-like background episodes |
|---|---:|---:|---:|---:|
| Locked three-rule baseline | 51/54 | 5 | 41/54 | 8 |
| Spectral, below primary | 51/54 | 5 | 41/54 | 11 |
| Spectral, expanded gate | 51/54 | 5 | 41/54 | 10 |
| Score only, below primary | 52/54 | 6 | 41/54 | 10 |
| Score only, expanded gate | 51/54 | 5 | 41/54 | 9 |

The spectral arms recovered zero misses and accelerated zero events within five seconds in both profiles. The two hospital-like increases consist of three and two new standalone episodes, respectively. Those new windows would need listening review to establish whether they contain real glass break. The below-primary score-only control recovered one 0 dB event at home and added one standalone background episode. The expanded score-only control advanced 16 already-detected home mixture events while keeping the observed five background episodes.

Replaying every eligible window with a usable tail gives an upper bound of two recoverable misses at home for either gate. For the hospital-like profile the bound rises from three below the primary threshold to six with the expanded gate. The verifier accepted none of those opportunities at its calibrated cutoff. The bound ignores background errors and measures the opportunities the gate leaves open.

The fit used 53 glass and 118 negative windows at home, and 45 glass and 18 negative windows for the hospital-like profile. Negatives come from mixtures labelled for other hazards. The [results](results.json) record scores by event-to-background level, fit coefficients, cutoffs and background counts. This test leaves rule 4 as a research replay.

## Frozen evaluation on real recordings and CochlScene Test

The evaluation reuses the coefficients and cutoffs recorded in \`results.json\`. It checks that the three-rule replay reproduces the previously recorded counts. Both profiles use the same 98 real recordings with 353 labelled events, including 44 glass breaks. CochlScene Test uses the designated hospital-like profile. Its mixture set contains 465 glass events among 2,185 events and its background stream covers 6.61 h.

| Policy | Real glass in 5 s, home | Real glass in 5 s, hospital-like | CochlScene Test glass in 5 s | CochlScene Test all events in 5 s | CochlScene Test background episodes |
|---|---:|---:|---:|---:|---:|
| Locked three-rule baseline | 16/44 | 7/44 | 240/465 | 1,347/2,185 | 10 |
| Spectral, below primary | 16/44 | 8/44 | 240/465 | 1,347/2,185 | 11 |
| Spectral, expanded gate | 16/44 | 8/44 | 240/465 | 1,347/2,185 | 10 |
| Score only, below primary | 16/44 | 7/44 | 245/465 | 1,352/2,185 | 11 |
| Score only, expanded gate | 16/44 | 8/44 | 250/465 | 1,357/2,185 | 10 |

Both spectral arms add the same real detection at 3.0 s in the hospital-like profile. All glass events already detected by the baseline retain their original detection times. The spectral arms introduce zero unmatched new glass episodes on the 98 labelled recordings. The expanded score-only control adds a different real detection at 1.5 s. On CochlScene Test it adds ten glass detections and advances 23 already-detected glass events, with ten background episodes in total.

For real glass detected within five seconds, the median delay with either spectral arm was 2.10 s at home and 2.20 s for the hospital-like profile, equal to the baseline medians. The hospital-like mean is 2.33 s with the additional detection and 2.23 s on the seven baseline detections. The seven cases shared by both policies have identical delays. See [frozen results](frozen_evaluation.json) for the min and max, changed real events, and mixture counts by event-to-background level. The CochlScene Test background episodes are counts on the recorded background stream and were not individually reviewed for this evaluation.

## Reproduce

From the repository data root, with the original Strix 3.5 INT8 feature cache and source audio available, run the experiment with the repository's Python environment.

\`\`\`bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python research/benchmark_results/labelled_hazards/strix_glass_spectral_rule/develop.py /tmp/strix_glass_rule4.json
\`\`\`

To run the frozen evaluation with the original recording cache and labels plus the CochlScene Test parts available, use the checked-in \`results.json\`.

\`\`\`bash
python research/benchmark_results/labelled_hazards/strix_glass_spectral_rule/evaluate_frozen.py /tmp/strix_glass_rule4_frozen.json
\`\`\`
`,me=`# Strix threshold calibration on 24 or 48 hours of hospital-like background

Both fp32 Strix backbones used frozen supervised heads and the existing 2-second windows, 1-second hop and N-shots procedure. Classes and rules were selected on full-band ASC dev. Only thresholds were calibrated on CochlScene Train, at a system target of 0.5 false alarms/hour split equally across nine hazards. The default mixer was used.

Each draw sampled 10-second clips without replacement from Cafe, CrowdedIndoor, Elevator and Restaurant. Each scene contributed 6 hours in the smaller set and 12 in the larger. The 24-hour set was nested inside the 48-hour set for each of five seeds (0–4). Both models used identical clips. Test event mixtures and 2,379 background clips (6.61 hours) from CochlScene Test were identical across all runs. Background keys were checked for separation. Fire contributes false alarms only. Near includes +20/+30 dB, mid includes +6/+10 dB and the +12 dB scream condition.

These are pooled crowdsourced scenes. They approximate the amount of calibration audio available, with no chronological day/night or single-ward interpretation. Strix previously trained on CochlScene Train and the test set has been used in earlier comparisons. The five draws share test audio and overlap heavily on calibration audio (48 hours out of 52.21 available). Differences across draws describe sensitivity to calibration selection.

## Generic thresholds before site calibration

The frozen Strix heads and full-band ASC dev thresholds run directly on the same 6.61 hours of hospital-like test background and the same test mixtures. Each backbone has one deterministic zero-hour result.

| Backbone | Near | Mid | 0 dB | False alarms | FA/hour |
|---|---:|---:|---:|---:|---:|
| MN02 | 82.9% | 46.7% | 14.1% | 59 | 8.93 |
| MN04 | 82.4% | 60.8% | 20.6% | 35 | 5.30 |

## Median across five draws

| Backbone | Hours | Near | Mid | 0 dB | FA count (range) | FA/hour |
|---|---:|---:|---:|---:|---:|---:|
| MN02 | 24 | 47.1% | 15.5% | 5.5% | 5 (3–6) | 0.76 |
| MN02 | 48 | 48.4% | 16.2% | 5.5% | 4 (4–5) | 0.61 |
| MN04 | 24 | 69.2% | 35.4% | 10.8% | 7 (5–8) | 1.06 |
| MN04 | 48 | 66.9% | 34.2% | 10.0% | 5 (5–8) | 0.76 |

## Paired results

| Backbone | Seed | Near, 24 → 48 h | Mid, 24 → 48 h | False alarms, 24 → 48 h |
|---|---:|---:|---:|---:|
| MN02 | 0 | 41.8% → 48.4% | 14.0% → 16.5% | 5 → 4 |
| MN02 | 1 | 47.6% → 48.4% | 16.2% → 16.2% | 4 → 4 |
| MN02 | 2 | 48.6% → 48.4% | 17.5% → 16.2% | 3 → 4 |
| MN02 | 3 | 41.4% → 48.4% | 13.7% → 16.2% | 6 → 4 |
| MN02 | 4 | 47.1% → 52.4% | 15.5% → 18.7% | 5 → 5 |
| MN04 | 0 | 71.4% → 69.3% | 35.5% → 35.7% | 8 → 8 |
| MN04 | 1 | 69.2% → 66.9% | 33.3% → 34.2% | 6 → 5 |
| MN04 | 2 | 67.2% → 66.5% | 35.4% → 34.2% | 5 → 5 |
| MN04 | 3 | 69.5% → 66.9% | 38.8% → 34.9% | 8 → 5 |
| MN04 | 4 | 66.4% → 66.9% | 33.4% → 34.2% | 7 → 5 |

## Per-hazard medians

Each cell shows near recall / mid recall / false alarms on test. Per-hazard medians need not sum to the median system episode count.

| Hazard | MN02 24 h | MN02 48 h | MN04 24 h | MN04 48 h |
|---|---:|---:|---:|---:|
| explosion | 100.0% / 50.0% / 1 | 100.0% / 50.0% / 1 | 100.0% / 50.0% / 0 | 100.0% / 50.0% / 0 |
| glass_break | 58.8% / 28.9% / 0 | 54.3% / 22.8% / 0 | 76.1% / 42.7% / 0 | 76.1% / 39.7% / 0 |
| scream | 46.2% / 11.8% / 0 | 62.2% / 26.3% / 1 | 72.3% / 40.1% / 0 | 76.0% / 46.3% / 0 |
| alarm | 33.3% / 16.7% / 1 | 33.3% / 16.7% / 1 | 83.3% / 33.3% / 0 | 75.0% / 16.7% / 0 |
| baby_cry | 83.3% / 18.2% / 1 | 83.3% / 18.2% / 1 | 91.7% / 42.6% / 3 | 91.7% / 42.6% / 3 |
| siren | 50.0% / 12.5% / 0 | 50.0% / 12.5% / 0 | 66.7% / 37.5% / 0 | 66.7% / 37.5% / 0 |
| fire | 0 | 0 | 2 | 2 |
| fireworks | 26.3% / 2.9% / 0 | 26.3% / 2.9% / 0 | 30.3% / 4.3% / 0 | 30.3% / 4.3% / 0 |
| dog_bark | 20.2% / 0.0% / 0 | 32.8% / 0.0% / 0 | 68.0% / 29.9% / 0 | 68.0% / 29.9% / 0 |

Reproduce from the project root with the v6 caches and frozen Strix heads using \`OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_hospital_calibration.py\`. Per-draw results are written to \`results/hazards/strix_hospital_calibration.json\`.
`,he=`# Deployed int8 detectors (as on the ESP32-S3) vs FP32 on SINS, 24 h calibration

Tyto 1 Refit (MN02) and Strix 1 Folded (MN04). int8 = the exact models flashed to the board, run with TFLite Micro reference kernels (bit-exact with the board on 296 windows), inputs quantised like the board. Same windows, rules, fallback and 13.58 h home test as \`strix_compact_24h_with_mn01.md\`. Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream), fire counts toward false alarms only.

| Model | Scores and thresholds | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | FP32 (published) | 62.9% | 21.8% | 5.9% | 5 | 0.37 |
| Tyto | int8, FP32 thresholds | 62.8% | 20.6% | 6.2% | 5 | 0.37 |
| Tyto | int8, recalibrated on int8 first 24 h | 57.9% | 17.7% | 7.3% | 6 | 0.44 |
| Tyto | FP32, recalibrated (check) | 62.9% | 21.8% | 5.9% | 5 | 0.37 |
| Strix | FP32 (published) | 77.5% | 41.2% | 17.5% | 6 | 0.44 |
| Strix | int8, FP32 thresholds | 74.7% | 37.4% | 14.1% | 22 | 1.62 |
| Strix | int8, recalibrated on int8 first 24 h | 75.9% | 39.2% | 15.8% | 13 | 0.96 |
| Strix | FP32, recalibrated (check) | 77.5% | 41.2% | 17.5% | 6 | 0.44 |

## Per hazard, loud recall and false alarms

| Model | Hazard | FP32 loud | int8 recal loud | FP32 FA | int8 recal FA |
|---|---|---:|---:|---:|---:|
| Tyto | explosion | 91.7% | 83.3% | 0 | 0 |
| Tyto | glass_break | 27.4% | 27.4% | 1 | 0 |
| Tyto | scream | 80.2% | 69.8% | 1 | 1 |
| Tyto | alarm | 32.4% | 41.2% | 1 | 4 |
| Tyto | baby_cry | 52.5% | 27.5% | 1 | 0 |
| Tyto | siren | 84.0% | 88.3% | 0 | 0 |
| Tyto | fire | 3.5% | 4.1% | 0 | 0 |
| Tyto | fireworks | 74.3% | 68.6% | 1 | 1 |
| Tyto | dog_bark | 69.1% | 61.7% | 0 | 0 |
| Strix | explosion | 83.3% | 91.7% | 0 | 0 |
| Strix | glass_break | 67.2% | 62.9% | 3 | 4 |
| Strix | scream | 81.9% | 78.0% | 0 | 0 |
| Strix | alarm | 41.2% | 61.8% | 0 | 0 |
| Strix | baby_cry | 85.0% | 77.5% | 0 | 2 |
| Strix | siren | 94.7% | 95.7% | 2 | 6 |
| Strix | fire | 1.8% | 0.0% | 0 | 0 |
| Strix | fireworks | 74.3% | 74.3% | 0 | 0 |
| Strix | dog_bark | 82.7% | 79.6% | 1 | 1 |

Per-hazard false alarms do not add up to the totals, because episodes of different hazards can overlap. Loud events per hazard: explosion 12, glass break 186, scream 182, alarm 34, baby cry 40, siren 94, fire 170, fireworks 140, dog bark 162. Hazards with few events, such as explosion, alarm and baby cry, swing by several points for one or two events.

## What it shows

- **The setup reproduces FP32 exactly.** Both FP32 rows match the published compact benchmark, and recalibrating FP32 reproduces its thresholds and results.
- **Strix int8, recalibrated on int8 scores (the realistic deployment case):**
  - Recall is 1.6 / 2.0 / 1.7 points lower (loud / mid / 0 dB). That is in line with the 2–3 points measured for earlier int8 detectors.
  - **False alarms roughly double: 6 → 13 in 13.58 h (0.44 → 0.96 per hour).** The extra false alarms come mostly from siren (2 → 6) and baby cry (0 → 2), which are AudioSet-based hazards, and glass break (3 → 4).
- **Strix int8 with the FP32 thresholds is worse: 22 false alarms (1.62 per hour), 18 of them from glass break.** int8 raises the glass-break score on home background (+1.4 logits on average, see \`../esp32s3_parity/\`). So the thresholds must be calibrated on the device's own int8 scores.
- **Tyto int8 with the FP32 thresholds is almost lossless:** 62.8 / 20.6 / 6.2% recall with the same 5 false alarms. Recalibrating on int8 scores picks stricter thresholds and loses 5.0 / 4.1 points loud / mid. The largest losses are baby cry (52.5 → 27.5%, 40 events) and scream (80.2 → 69.8%).
- **The supervised hazards (glass break, scream, fire) lose a moderate amount under int8 recalibration.** For Strix: glass break 67.2 → 62.9%, scream 81.9 → 78.0%; fire stays near 0 in both. Retraining these three heads on int8 features would address only this part. It would not address the extra siren and baby cry false alarms, which come from the int8 backbone's AudioSet outputs.
- **There is an export flaw that does not affect these results.** The int8 output range of the AudioSet logits ends at +0.60 (Tyto) and +0.73 (Strix), because the neutral calibration audio has few loud hazard sounds. Every deployed AudioSet threshold lies below that cap, and the fallback only accumulates windows below the threshold, so no decision changes. A re-export with calibration audio that contains hazard sounds should still fix it.

Produced by \`scripts/strix_int8_board_benchmark.py\`; numbers in \`strix_int8_board_24h.json\`.
`,ge=`# Joint calibration of Strix 3.5 alert thresholds

**Keep the released thresholds for both sites.** None of the tested calibrations improved recall within 5 seconds on the labelled recordings while staying within the released background alarm count at both sites. Only the primary and fallback thresholds varied. All arms used the released MN04 INT8 feature model, heads, score sources and offsets, relabelling, k-of-n and fallback rules, with 2 s windows and a 1 s hop.

## Release-draw results

Each site replays the same 353 labelled events from 98 recordings. The mixture counts use each site's separate test backgrounds. SINS test provides 13.58 h of background for home. Reviewed CochlScene Val provides 6.475 h for the hospital-like profile. Background counts are combined episodes across all hazards.

| Profile | Threshold selection | Calibration episodes | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s |
|---|---|---:|---:|---:|---:|
| Home | Released Strix 3.5 | 14 | 5 | 1,142 / 2,275 (50.20%) | **267 / 353 (75.64%)** |
| Home | Joint, per-class limits | 13 | 5 | 1,125 / 2,275 (49.45%) | 264 / 353 (74.79%) |
| Home | Joint, pooled limit | 14 | 5 | 1,132 / 2,275 (49.76%) | 265 / 353 (75.07%) |
| Home | Joint, 75% pooled limit | 10 | 5 | 931 / 2,275 (40.92%) | 238 / 353 (67.42%) |
| Hospital-like | Released Strix 3.5 | 15 | 8 | 1,330 / 2,185 (60.87%) | **227 / 353 (64.31%)** |
| Hospital-like | Joint, per-class limits | 14 | 8 | 1,297 / 2,185 (59.36%) | 224 / 353 (63.46%) |
| Hospital-like | Joint, pooled limit | 15 | 12 | 1,339 / 2,185 (61.28%) | 229 / 353 (64.87%) |
| Hospital-like | Joint, 75% pooled limit | 11 | 7 | 1,041 / 2,185 (47.64%) | 181 / 353 (51.27%) |

At home, pooled calibration gains two real detections and loses four. At hospital-like settings it gains five and loses three, with four additional CochlScene Val alarms. The bootstrap intervals for the pooled-minus-release recall difference are −2.28 to +0.84 percentage points at home and −1.23 to +2.23 at hospital-like settings. The intervals pair events and resample 54 source recordings, grouping excerpts of the same video. The median delay difference for events both arms catch within 5 s is 0 s at both sites. Median delay among all timely detections is 1.6 s for both arms at home and 1.7 s released / 1.8 s pooled at hospital-like settings.

The pooled hospital policy exceeds the released CochlScene Val count in all five draws, with 12 episodes versus 8 in each draw. Dog-bark episodes on Val rise from 1 to 5 in the release draw. On the separate, unreviewed CochlScene Test background (6.61 h), the median also rises from 10 to 11 alert episodes. The per-class policy matches the release's Val count on four draws and reaches 12 on the fifth. Its median real count is 224, below the release's 227.

### Per-class real detections within 5 s

| Hazard | Events | Home released | Home joint, pooled | Hospital-like released | Hospital-like joint, pooled |
|---|---:|---:|---:|---:|---:|
| Explosion / fireworks | 66 | 58 | 58 | 46 | 46 |
| Glass break | 44 | 16 | 16 | 7 | 7 |
| Scream | 50 | 36 | 36 | 35 | 35 |
| Alarm | 6 | 5 | 5 | 5 | 5 |
| Baby cry | 56 | 50 | 51 | 41 | 42 |
| Siren | 16 | 15 | 12 | 15 | 14 |
| Dog bark | 52 | 48 | 48 | 45 | 48 |
| Adult cry | 63 | 39 | 39 | 33 | 32 |

The development set has only 10 siren events. All 10 are detected with or without the siren fallback for the selected home policies. This makes the fallback look dispensable during selection, while it covers three of the 16 real siren events at home and 17 of the 235 test mixtures. The hospital-like pooled result exchanges lower siren and adult-cry recall for gains on baby cry and dog bark. Its average across the eight real classes moves from 68.10% to 68.07%.

The 75% limits were set on calibration background. This search admits disabling a class, which it does for glass break at home and dog bark in the hospital-like profile. Those outcomes make the tighter limit unsuitable as a deployment point for all eight hazards.

## Protocol

- Use the released home thresholds and hospital draw 2 as the references. Reproduce the recipe's independent primary and fallback calibration for the other four hospital draws. Keep the reference's scene-specific source offsets fixed within each draw.
- Count one alarm episode when any hazard starts alerting after a silent window or at the start of a recording. Adjacent windows firing for different hazards belong to the same episode. Merge primary and fallback before counting background episodes.
- Use the first 24 h of SINS Node1 and five standard CochlScene Train calibration draws to constrain the alarm counts. The per-class arm caps each class before relabelling and the combined total at the corresponding reference counts. The pooled arms cap only the total, at either 100% or 75% of the reference counts. The 75% cap is rounded down.
- Maximize class-weighted recall within 5 s on 1,700 development mixtures from the existing CochlScene and crying holdout selection. Each class has equal weight. Ties favour the greater number of events detected, then fewer calibration alarm episodes. All mixtures use the released final heads, which can have trained on development examples. These scores are for choosing thresholds.
- For each class, evaluate the lowest primary threshold at each episode ceiling. For each primary candidate, recalculate fallback evidence and evaluate the lowest fallback threshold at each combined episode ceiling. Include the release thresholds and disabled rules. Coordinate search starts from both the reference and a silent policy and runs in both class orders. This tests a grid of representative thresholds and has no global optimality guarantee.
- Freeze all thresholds before loading test features and real-life labels. Measure standalone SINS test mixtures with an additional adult-cry part at home. Use CochlScene Test mixtures for the hospital-like setting, where there are no adult-cry mixtures. The main SINS and CochlScene test mixture manifests use 631 positive event-clip IDs with no overlap with the CochlScene development mixture manifest. The real replay uses the standard class-aware rule for the alarm/siren and scream/adult-cry pairs.
- Report real alert totals separately from background alarm counts. Real playback includes labelled hazards and episodes without a verdict. Evaluate latency on the set of jointly detected events as well as each arm's detected events.

## Reproduce

Run from a checkout with the standard Strix 3.5 INT8 window cache, both CochlScene Test hospital-like manifests and feature caches, the cached features for the 98 labelled recordings, and the repo's Python dependencies. The recorded results use the labels at \`db7f9a2\`. The script writes \`calibration.json\` before test scoring and includes those policies and all per-hazard and per-draw outcomes in [results.json](results.json). A primary threshold of 2 or a fallback value of \`null\` disables that path.

\`\`\`bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \\
  python research/benchmark_results/labelled_hazards/strix_joint_calibration/experiment.py \\
  results/strix_joint_calibration
\`\`\`
`,_e=`# Strix 3.5 tests of three auxiliary alert rules

The comparator is the [locked three-rule PC replay](../strix_score_history/final_validation.md). The experiment adds each candidate separately, combines rules 5–7 with a logical OR, and also runs that combination alongside rule 4. The decisions operate on 2 s windows with a 1 s hop and use only values available at the end of the current window.

- **Rule 5, a single high glass score with spectral confirmation.** A current glass score at or above the site's primary threshold is eligible while the baseline glass rules are silent. The verifier and cutoff come from the [expanded spectral arm](../strix_glass_spectral_rule/README.md). This isolates the upper band. Rule 4 in the combined arm uses its original below-primary cutoff. Each can fire without waiting for a later drop.
- **Rule 6, rising score.** The class logit must rise by at least one from the previous decision with both baseline decisions silent for that class. The statistic is the current logit plus half the rise, capped at a bonus of two. For glass it additionally requires eligibility in the expanded spectral gate and adds the frozen spectral verifier score. The other seven classes use the rise statistic directly. A rise-only control scores glass with the same formula used for the other classes.
- **Rule 7, intermittent evidence.** Test two scores separated by one to three intervening windows. The lowest intervening score must be at least one logit below both endpoints. Score the weaker endpoint and subtract 0.3 per additional gap window. Use the largest eligible pair score for each class. A recording boundary or a baseline alert for the class clears the pair history.

Rule 6 and rule 7 thresholds are the maximum finite candidate score on the site's calibration stream for each class. Each candidate must strictly exceed its threshold. Both score formulas were specified before running evaluation. The calibration stage reads 23.97 h of SINS or 23.85 h of the designated CochlScene Train draw and verifies zero additional active windows. The evaluation stage reads the [saved cutoffs](cutoffs.json) and verifies their baseline and spectral configuration hashes.

The mixture metric uses the first exact-class firing window ending within five seconds of onset under the existing overlap and lag convention. Real recordings use the repository's class-aware matching. Background counts are combined episodes across all classes. CochlScene Val uses the reviewed exclusions. CochlScene Test background reports episodes on an unreviewed stream. A paired earlier detection counts an event detected within five seconds by both policies.

## Results

The real columns count detections within five seconds across the same 353 events on 98 recordings. Earlier counts refer to previously timely real events. SINS and CochlScene Test mixtures contain 2,275 and 2,185 events. The three background columns cover 13.58, 6.475 and 6.61 hours respectively.

| Add-on | Real home | Earlier home | Real hospital-like | Earlier hospital-like | SINS mix | CochlScene Test mix | SINS episodes | CochlScene Val episodes | CochlScene Test episodes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 267 | 0 | 227 | 0 | 1148 | 1347 | 5 | 8 | 10 |
| 4 | 267 | 0 | 228 | 0 | 1148 | 1347 | 5 | 11 | 11 |
| 5 | 267 | 0 | 227 | 0 | 1148 | 1347 | 5 | 9 | 10 |
| 6 | 267 | 21 | 234 | 17 | 1158 | 1369 | 5 | 12 | 14 |
| 7 | 275 | 7 | 234 | 12 | 1160 | 1354 | 9 | 10 | 13 |
| 567 | 275 | 28 | 240 | 27 | 1169 | 1375 | 9 | 14 | 17 |
| 4567 | 275 | 28 | 240 | 27 | 1169 | 1375 | 9 | 16 | 17 |
| rise_only | 267 | 22 | 233 | 17 | 1158 | 1371 | 5 | 10 | 13 |

Rule 5 alone gained zero timely real events. Rule 6 at home advanced 21 already timely real events at the same observed SINS episode count. Rule 7 gained eight timely home events, including four glass breaks, two screams and two adult cries. SINS background episodes increased from five to nine. On the hospital-like profile, rules 6 and 7 each gained seven timely real events, with one gain in common. Together with rule 5 they gained thirteen, including five baby cries, three explosions, two glass breaks, two screams and one adult cry. The combination raised CochlScene Test background episodes from ten to seventeen. The extra below-primary rule 4 added two more reviewed Val episodes to the combination and no additional timely real events.

At 0 dB the baseline and combined 5–7 policies scored 40 and 40 of 372 home mixtures, and 82 and 87 of 354 hospital-like mixtures. Rule 7 alone gained zero timely events on the separate 410-event development check at either site. At equal observed background episode counts, retuning the three-rule baseline gave higher total recall than the combined policy. The [matched comparison](matched.md) reports all eight classes for each candidate and the baseline selected at its budget. The [evaluation data](evaluation.json) include per-class results, earlier detections, level-specific mixture counts and changed real events.

## Reproduction

From the repository data root with the prepared Strix INT8 cache, recordings and source audio available, run with the project Python environment.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/strix_rules_567
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$study/replay.py" calibrate /tmp/strix-rules-567
python "$study/replay.py" evaluate /tmp/strix-rules-567
\`\`\`
`,ve=`# Comparing Strix policies at the same background episode count

The comparison gives the three-rule baseline the same observed count of user-facing alarm episodes as each experimental arm on the same background recording set. The threshold sweep covers 0 to 2 logit units in steps of 0.01. It adjusts the primary cutoff, fallback cutoff, early-alert cutoff or all three together. The fallback cutoff moves by three times the offset for its three-window accumulation. Site score offsets, backbone, heads, history coefficients, vote counts and relabelling stay fixed.

Among settings at the target count, selection maximizes macro recall on the 511 development mixtures, then the number of timely development detections, then chooses the smaller offset. Each reported arm attained its exact budget. The experiment uses background test counts to match an observed operating point retrospectively. The real and mixture test labels play no role in threshold selection. The separate Val-matched hospital-like comparison allows the same chosen thresholds to be checked on CochlScene Test without matching on Test.

Each pair below gives **retuned three-rule baseline / experimental arm**, with correct detection within five seconds. The two operating profiles replay the same 98 recordings and 353 events. Background counts are episodes across all hazards. Class-specific episodes can overlap or be contiguous across different classes, so their counts need not sum to the global episode count. The CochlScene Test background has no individual listening verdicts for this study.

At nine SINS episodes in 13.58 hours the retuned baseline detects 286 real events and the combined arm detects 275. At seventeen CochlScene Test episodes in 6.61 hours the corresponding totals are 245 and 240. The combined arm catches three more real baby cries in the hospital-like profile (46 of 56 versus 43). The baseline wins on total mixture detections at each matched count.

Selecting the hospital-like baseline at fourteen reviewed Val episodes gives 244 real hits and 1,411 mixture hits. On the separate Test stream this same baseline produces fourteen episodes, compared with seventeen for the combined arm (240 real hits and 1,375 mixture hits). These are empirical comparisons for the frozen new rules and the tested baseline sweep. A new deployment would need independent calibration of the chosen operating point.

## Home, SINS Test

| Arm | Episodes per policy | Real hits | Mixture hits | Baseline threshold family | Offset |
|---|---:|---:|---:|---|---:|
| 5 | 5 | 280 / 267 | 1193 / 1148 | primary | 0.33 |
| 6 | 5 | 280 / 267 | 1193 / 1158 | primary | 0.33 |
| 7 | 9 | 286 / 275 | 1225 / 1160 | primary | 0.59 |
| 567 | 9 | 286 / 275 | 1225 / 1169 | primary | 0.59 |

### Real recordings

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 60 / 58 | 60 / 58 | 60 / 58 | 60 / 58 |
| glass_break | 44 | 21 / 16 | 21 / 16 | 22 / 20 | 22 / 20 |
| scream | 50 | 37 / 36 | 37 / 36 | 38 / 38 | 38 / 38 |
| alarm | 6 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 |
| baby_cry | 56 | 51 / 50 | 51 / 50 | 52 / 50 | 52 / 50 |
| siren | 16 | 15 / 15 | 15 / 15 | 15 / 15 | 15 / 15 |
| dog_bark | 52 | 48 / 48 | 48 / 48 | 48 / 48 | 48 / 48 |
| adult_cry | 63 | 43 / 39 | 43 / 39 | 46 / 41 | 46 / 41 |

### Test mixtures

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 380 | 134 / 130 | 134 / 130 | 139 / 132 | 139 / 132 |
| glass_break | 465 | 163 / 150 | 163 / 150 | 170 / 151 | 170 / 151 |
| scream | 455 | 337 / 329 | 337 / 330 | 347 / 330 | 347 / 331 |
| alarm | 85 | 44 / 39 | 44 / 40 | 45 / 41 | 45 / 42 |
| baby_cry | 160 | 96 / 91 | 96 / 95 | 102 / 91 | 102 / 95 |
| siren | 235 | 157 / 153 | 157 / 154 | 159 / 157 | 159 / 158 |
| dog_bark | 405 | 234 / 229 | 234 / 231 | 234 / 231 | 234 / 232 |
| adult_cry | 90 | 28 / 27 | 28 / 28 | 29 / 27 | 29 / 28 |

### Background episodes per class

| Hazard | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|
| explosion | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| glass_break | 0 / 0 | 0 / 0 | 2 / 4 | 2 / 4 |
| scream | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| alarm | 0 / 0 | 0 / 0 | 1 / 0 | 1 / 0 |
| baby_cry | 2 / 1 | 2 / 1 | 2 / 1 | 2 / 1 |
| siren | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| dog_bark | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| adult_cry | 2 / 2 | 2 / 2 | 3 / 2 | 3 / 2 |

## Hospital-like, CochlScene Test

| Arm | Episodes per policy | Real hits | Mixture hits | Baseline threshold family | Offset |
|---|---:|---:|---:|---|---:|
| 5 | 10 | 228 / 227 | 1356 / 1347 | early | 0.38 |
| 6 | 14 | 244 / 234 | 1411 / 1369 | all | 0.26 |
| 7 | 13 | 241 / 234 | 1399 / 1354 | all | 0.22 |
| 567 | 17 | 245 / 240 | 1427 / 1375 | all | 0.33 |

### Real recordings

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 46 / 46 | 53 / 49 | 51 / 46 | 53 / 49 |
| glass_break | 44 | 8 / 7 | 8 / 9 | 8 / 7 | 9 / 9 |
| scream | 50 | 35 / 35 | 38 / 35 | 38 / 37 | 38 / 37 |
| alarm | 6 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 |
| baby_cry | 56 | 41 / 41 | 43 / 43 | 43 / 45 | 43 / 46 |
| siren | 16 | 15 / 15 | 15 / 15 | 15 / 15 | 15 / 15 |
| dog_bark | 52 | 45 / 45 | 45 / 45 | 45 / 45 | 45 / 45 |
| adult_cry | 63 | 33 / 33 | 37 / 33 | 36 / 34 | 37 / 34 |

### Test mixtures

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 380 | 114 / 114 | 134 / 119 | 129 / 114 | 135 / 119 |
| glass_break | 465 | 247 / 240 | 257 / 242 | 255 / 242 | 263 / 244 |
| scream | 455 | 367 / 366 | 378 / 373 | 377 / 366 | 382 / 373 |
| alarm | 85 | 62 / 62 | 63 / 63 | 63 / 63 | 63 / 64 |
| baby_cry | 160 | 126 / 126 | 132 / 130 | 132 / 126 | 133 / 130 |
| siren | 235 | 179 / 179 | 182 / 182 | 180 / 181 | 182 / 183 |
| dog_bark | 405 | 261 / 260 | 265 / 260 | 263 / 262 | 269 / 262 |
| adult_cry | 0 | — | — | — | — |

### Background episodes per class

| Hazard | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|
| explosion | 1 / 1 | 1 / 2 | 1 / 1 | 2 / 2 |
| glass_break | 3 / 3 | 4 / 4 | 4 / 3 | 5 / 4 |
| scream | 2 / 2 | 4 / 2 | 4 / 4 | 4 / 4 |
| alarm | 1 / 1 | 1 / 1 | 1 / 1 | 2 / 1 |
| baby_cry | 2 / 2 | 5 / 2 | 4 / 4 | 5 / 4 |
| siren | 0 / 0 | 0 / 2 | 0 / 0 | 0 / 2 |
| dog_bark | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| adult_cry | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

## Hospital-like, reviewed CochlScene Val

| Arm | Episodes per policy | Real hits | Mixture hits | Baseline threshold family | Offset |
|---|---:|---:|---:|---|---:|
| 5 | 9 | 235 / 227 | 1374 / 1347 | fallback | 0.22 |
| 6 | 12 | 241 / 234 | 1399 / 1369 | all | 0.22 |
| 7 | 10 | 235 / 234 | 1383 / 1354 | all | 0.14 |
| 567 | 14 | 244 / 240 | 1411 / 1375 | all | 0.26 |

### Real recordings

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 66 | 49 / 46 | 51 / 49 | 48 / 46 | 53 / 49 |
| glass_break | 44 | 8 / 7 | 8 / 9 | 8 / 7 | 8 / 9 |
| scream | 50 | 36 / 35 | 38 / 35 | 36 / 37 | 38 / 37 |
| alarm | 6 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 |
| baby_cry | 56 | 43 / 41 | 43 / 43 | 42 / 45 | 43 / 46 |
| siren | 16 | 15 / 15 | 15 / 15 | 15 / 15 | 15 / 15 |
| dog_bark | 52 | 45 / 45 | 45 / 45 | 45 / 45 | 45 / 45 |
| adult_cry | 63 | 34 / 33 | 36 / 33 | 36 / 34 | 37 / 34 |

### Test mixtures

| Hazard | Labelled events | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|---:|
| explosion | 380 | 123 / 114 | 129 / 119 | 123 / 114 | 134 / 119 |
| glass_break | 465 | 243 / 240 | 255 / 242 | 251 / 242 | 257 / 244 |
| scream | 455 | 373 / 366 | 377 / 373 | 374 / 366 | 378 / 373 |
| alarm | 85 | 62 / 62 | 63 / 63 | 63 / 63 | 63 / 64 |
| baby_cry | 160 | 132 / 126 | 132 / 130 | 130 / 126 | 132 / 130 |
| siren | 235 | 180 / 179 | 180 / 182 | 180 / 181 | 182 / 183 |
| dog_bark | 405 | 261 / 260 | 263 / 260 | 262 / 262 | 265 / 262 |
| adult_cry | 0 | — | — | — | — |

### Background episodes per class

| Hazard | Rule 5 | Rule 6 | Rule 7 | Rules 5–7 |
|---|---:|---:|---:|---:|
| explosion | 2 / 2 | 3 / 3 | 3 / 2 | 3 / 3 |
| glass_break | 2 / 3 | 4 / 4 | 3 / 3 | 4 / 5 |
| scream | 3 / 2 | 3 / 3 | 2 / 3 | 3 / 4 |
| alarm | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| baby_cry | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| siren | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 |
| dog_bark | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| adult_cry | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 |

## Reproduction

Use the prepared data root, the project Python environment and the same single-thread settings as the main experiment.

\`\`\`bash
python research/benchmark_results/labelled_hazards/strix_rules_567/matched.py
\`\`\`
`,ye=`# Causal score history for Strix 3.5

The most promising result is specific to **adult crying at the hospital-like profile**. Using the previous two scores for that class adds two strictly labelled detections within 5 seconds across the 353 real events, with eight CochlScene Val background episodes in every calibration draw. The gain is small and the test mixtures contain no adult-crying positives. Keep the released configuration as the deployment reference.

The follow-up tested a separate early-confirmation path, an identical current-score control, matched alarm counts, and background lead-in. [Step 2 recheck](recheck.md) A subsequent run fixed the policies from development data before replaying the 98-recording final test. [Final evaluation](final_validation.md)

## Results

All rows use the released MN04 INT8 feature model and heads, with 2 s audio windows and a 1 s hop. The table uses the shipped hospital calibration draw. Both profiles replay the same 98 real recordings and 353 labels. The alarm counts come from 13.58 h of SINS test for home and 6.475 h of reviewed CochlScene Val for hospital-like settings.

| Profile | Added score history | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s |
|---|---|---:|---:|---:|
| Home | Released | 5 | 1,142 / 2,275 (50.20%) | 267 / 353 (75.64%) |
| Home | Current scores, recalibrated | 5 | 1,142 / 2,275 (50.20%) | 267 / 353 (75.64%) |
| Home | Previous 2 scores, all classes | 6 | 1,067 / 2,275 (46.90%) | 269 / 353 (76.20%) |
| Home | Previous 8 scores, all classes | 6 | 1,051 / 2,275 (46.20%) | 276 / 353 (78.19%) |
| Home | Previous 8 scores for baby and adult crying | 8 | 1,146 / 2,275 (50.37%) | 278 / 353 (78.75%) |
| Hospital-like | Released | 8 | 1,330 / 2,185 (60.87%) | 227 / 353 (64.31%) |
| Hospital-like | Current scores, recalibrated | 8 | 1,330 / 2,185 (60.87%) | 227 / 353 (64.31%) |
| Hospital-like | Previous 2 scores, all classes | 6 | 1,216 / 2,185 (55.65%) | 229 / 353 (64.87%) |
| Hospital-like | Previous 8 scores, all classes | 7 | 1,180 / 2,185 (54.00%) | 230 / 353 (65.16%) |
| Hospital-like | Previous 2 scores for adult crying | 8 | 1,329 / 2,185 (60.82%) | 229 / 353 (64.87%) |

- **Home.** Fitting history only for the crying classes raises strict adult-crying hits from 35 to 42 out of 63 and baby-crying hits from 50 to 53 out of 56. The standard real metric gains 11 events, with 35 previously detected events reporting earlier and one reporting later. The median within-5-s delay across the detected events is 1.3 s versus 1.6 s released. The paired bootstrap interval for the recall gain is +0.73 to +6.47 percentage points. SINS test gains four mixture hits and incurs three more background episodes, with increases in the baby-cry and adult-cry classes.
- **Hospital-like.** Adding only adult-cry history raises strict adult-crying hits from 24 to 26 out of 63. The standard metric, which allows a high-scoring scream / adult-cry swap, credits one additional adult-cry event and one additional scream. The standard recall difference is +0.57 percentage points, with a paired bootstrap interval of 0.00 to +1.53. Both configurations have 8 episodes on reviewed Val and 10 on the unreviewed CochlScene Test background in all five draws. In all five draws, the selective policy gains two real events and loses one mixture hit. Median delay for detections jointly within 5 s stays unchanged.
- **All classes.** At hospital-like settings, all-class history reduces Val alarms and gains two or three real hits at the released draw, while losing 114 or 150 test mixture hits. At home, both all-class arms lose mixture hits and add an alarm. Macro window average precision on test mixtures improves from 0.491 to about 0.510–0.512 at home and from 0.570 to about 0.592 at hospital-like settings. Event recall falls under the released confirmation rules and the matched calibration limits.

### Per-class real detections within 5 s

The table uses standard class-aware matching. The supporting data also records strict hits, gains and losses, paired delays, and 10-second recall. [Full measurements](results.json)

| Hazard | Events | Home released | Home selective | Hospital-like released | Hospital-like selective |
|---|---:|---:|---:|---:|---:|
| Explosion / fireworks | 66 | 58 | 58 | 46 | 46 |
| Glass break | 44 | 16 | 16 | 7 | 7 |
| Scream | 50 | 36 | 37 | 35 | 36 |
| Alarm | 6 | 5 | 5 | 5 | 5 |
| Baby cry | 56 | 50 | 53 | 41 | 41 |
| Siren | 16 | 15 | 15 | 15 | 15 |
| Dog bark | 52 | 48 | 48 | 45 | 45 |
| Adult cry | 63 | 39 | 46 | 33 | 34 |

## Method

- **History features.** Use the current class logit, its difference from the mean of the previous logits, the previous peak relative to the current logit, and the fraction of previous scores at or above 0.5. Test the previous two and eight decisions, each one second apart. Exclude the current window from every history summary and reset the history on each recording boundary. The original adult-crying score already uses the last two feature windows. Both the control and the history variants retain that original context.
- **Fit.** Fit a balanced L2 logistic regression per class and horizon on 245,106 cached windows from CochlScene Train and the existing crying and laughter mixture parts. Use the usual 0.2 s label-overlap rule. Keep held-out event clip IDs and hospital calibration-user backgrounds out of fitting. Train separately for each site's released score offsets and reuse the hospital coefficients across all five draws. Remove the fitted intercept and normalize the coefficients to a current-logit weight of one, keeping the original score units and the original first-window score. The 921 development mixture events use the released heads and some may have been seen by those heads during original training.
- **Calibration.** Keep the released k-of-n, evidence fallback, relabelling and score-source offsets. For each fitted arm use the same per-class calibration procedure as for the current-score control. Match the reference primary episode ceiling and then constrain the union of primary and fallback to the observed reference count for that class. Tighten class caps when needed to respect the aggregate reference count. To choose the selective arm, start with the released profile and only adopt a class's history score when it improves development recall at or below the reference total background episode count. Freeze the fits and thresholds before test scoring.
- **Test.** Use SINS mixtures and the adult-cry mixture part for home, CochlScene Test hospital-scene mixtures for the hospital-like profile, and the same real-life labels for both. Count a background alarm once per episode across all classes. Use the repo's standard real-life matching for the primary measure, and also count exact output labels within 5 s. Bootstrap the recall difference by source recording, grouping excerpts of a common source. CochlScene Test lacks adult-crying positives, so its test mix measures the other classes and its unreviewed background provides an additional alarm count.
- **Scope.** This experiment replays cached INT8 features on the PC. Score history uses the same stream of backbone outputs, with no extra inference call per hop. Board latency was outside this measurement.

## Reproduce

Use a checkout with the standard Strix 3.5 window feature cache, the CochlScene Test hospital-scene manifests and feature caches, and the real-life feature cache. The reported results use the committed labels at \`db7f9a2\`. The script writes \`frozen.json\` before reading the test sets.

\`\`\`bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \\
  python research/benchmark_results/labelled_hazards/strix_score_history/experiment.py \\
  results/strix_score_history
\`\`\`
`,be=`# Score history selected on development data

Adding score history to the auxiliary early-alert rule improved timing on a subset of real events. The standard home and hospital-like profiles each detected the same events within five seconds as released Strix 3.5. Both had the same number of background alarm episodes as the release. On the test mixtures, history gained four hits at home and three at the hospital-like profile over the independently selected current-score trigger.

## Final scores

Each profile replays the same 98 recordings and 353 labelled events. The hospital-like columns use the designated calibration draw. The mixture and real columns count correct detections within five seconds. Background counts use 13.58 h of SINS test and 6.475 h of reviewed CochlScene Val.

| Policy | Home mixtures | Home real | Home background | Hospital-like mixtures | Hospital-like real | Hospital-like background |
|---|---:|---:|---:|---:|---:|---:|
| Strix 3.5 | 1,142 / 2,275 | 267 / 353 | 5 | 1,330 / 2,185 | 227 / 353 | 8 |
| Auxiliary current score | 1,144 / 2,275 | 267 / 353 | 5 | 1,344 / 2,185 | 227 / 353 | 8 |
| Auxiliary rule with history | 1,148 / 2,275 | 267 / 353 | 5 | 1,347 / 2,185 | 227 / 353 | 8 |
| Auxiliary current score, same classes as history | 1,142 / 2,275 | 267 / 353 | 5 | 1,330 / 2,185 | 227 / 353 | 8 |

All four rows give 0.368 background alarms per hour at home and 1.236 at the hospital-like profile. On the separate, unreviewed CochlScene Test background, all four give 10 episodes in 6.61 h. On the five hospital-like draws, history has eight reviewed background alarms in each draw. History gains one timely real event in draw 3 and zero in the other four. The designated draw is draw 2.

Relative to released Strix, history reports ten events one second earlier at each site, across eight recording sources per site. Relative to the independently selected current-score rule, history reports six events one second earlier at home and one event one second later. At the hospital-like profile it reports eight events one second earlier. Median paired time change is zero at both sites. No events are gained or lost within five seconds in these designated comparisons. History adds one hospital-like detection at 8.6 s under the repository's standard real matching. Its strict exact-label recall within five seconds is also equal to the release at both profiles. [Per-event timing, per-class counts and all draws](final_evaluation.json)

| Test mixture level | Home Strix | Home current | Home history | Hospital-like Strix | Hospital-like current | Hospital-like history |
|---|---:|---:|---:|---:|---:|---:|
| Loud, +20 and +30 dB | 699 / 886 | 701 / 886 | 703 / 886 | 701 / 850 | 706 / 850 | 709 / 850 |
| Mid, +6, +10 and +12 dB | 403 / 1,017 | 403 / 1,017 | 405 / 1,017 | 548 / 981 | 556 / 981 | 556 / 981 |
| Equal to background, 0 dB | 40 / 372 | 40 / 372 | 40 / 372 | 81 / 354 | 82 / 354 | 82 / 354 |

Of the 17 hospital-like mixture hits added over Strix, 14 are glass break. The selected auxiliary glass-break score for this profile uses the current score. The difference between the history and current arms is three loud mixture hits.

## Three-rule latency baseline

The three-rule PC replay uses the released k-of-n and evidence-accumulation rules plus the locked auxiliary early-alert policy (\`history\`). The comparison uses the same 98 recordings and 353 annotated events. Delay runs from the labelled onset to the end of the first matching window under the repository's class-aware matching rule. Missed events are excluded from the delay statistics. Each cell gives released Strix 3.5 → three-rule replay.

| Detected events included | Profile | Count | Median (s) | Mean (s) | Min (s) | Max (s) |
|---|---|---:|---:|---:|---:|---:|
| Within 5 s | Home | 267 → 267 | 1.60 → 1.50 | 1.740 → 1.703 | 0.10 → 0.10 | 5.00 → 5.00 |
| Within 5 s | Hospital-like | 227 → 227 | 1.70 → 1.70 | 1.873 → 1.829 | 0.10 → 0.10 | 5.00 → 5.00 |
| All matched detections | Home | 289 → 289 | 1.70 → 1.60 | 2.271 → 2.236 | 0.10 → 0.10 | 16.90 → 16.90 |
| All matched detections | Hospital-like | 250 → 251 | 1.95 → 1.90 | 2.533 → 2.518 | 0.10 → 0.10 | 23.20 → 23.20 |

The five-second rows compare identical event sets within each profile. Ten events per profile moved one second earlier, giving mean paired savings of 37 ms at home and 44 ms for the hospital-like profile. The median paired saving was zero in both. The all-detections hospital-like row includes one additional event at 8.6 s with the three-rule policy.

## Development and lock

- Refit the two- and eight-score corrections using the original training split. Reuse the causal auxiliary scoring rules from the earlier recheck. Group the 921 development mixture events by source clip, leaving 511 for selection and 410 for a separate development check.
- Split each profile's background calibration into five folds. Home groups whole contiguous hours. Hospital-like groups all clips from each user. Estimate auxiliary thresholds on four folds and obtain episode counts on the held-out fold, then sum over the five. Use the fixed Strix scoring and primary and fallback rules for the base detector, including the released source offsets on the designated draw.
- For each common logit margin from 0, 0.5, 1, 2 and 4, select an auxiliary rule independently for each class by coordinate search. A candidate must stay at or below the base detector's cross-validated episode total. Rank eligible candidates by macro exact-label recall within five seconds, then total hits. Prefer fewer alarms and simpler policies on ties. The current-only control uses the same search and also has a companion control restricted to the classes chosen for the history policy.
- On the 511 selection events, Strix, current and history score 385, 387 and 390 at home and 307, 310 and 315 at the designated hospital-like draw. On the additional 410 development events they score 282, 282 and 283 at home and 212, 213 and 213 at the hospital-like profile. The corresponding background totals across the folds are 14 at home and 15 at the hospital-like profile for all three.
- The home history policy uses eight previous scores for glass break and scream and two for dog bark, with a +1 margin. The hospital-like history policy uses the current score for glass break and eight previous scores for scream and dog bark, with a +0.5 margin. The independently selected current controls use only dog bark at home and only glass break at the hospital-like profile, both at +0.5.
- Recompute base auxiliary thresholds using the full calibration background, then save site offsets, original thresholds, coefficients, selected modes and margins. The selection command loads only training and development data and calibration background. The evaluation command reads the saved configuration, verifies the model hash, and records the configuration hash in the result. Earlier exploratory experiments replayed the same designated test set. This run's final evaluation checks the fixed development-selected policies. [Locked policies](locked_policies.json)

## Reproduce

Use the repository data root and the same caches as the earlier experiment.

\`\`\`bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_score_history
python "$study/final_validation.py" select /tmp/strix-final-validation
python "$study/final_validation.py" evaluate /tmp/strix-final-validation
\`\`\`
`,xe=`# Step 2 recheck: causal history as an additional confirmation rule

The original run reproduced byte for byte, including its fits, thresholds and all 353 real event outcomes aggregated in the report. It changed the score passed to primary confirmation, evidence accumulation and relabelling at once, and fitted window labels while evaluating event recall. Its lower mixture recall is reproducible. A history rule running beside the released detector can recover timely detections. How much history adds over simply allowing a high current score is a separate comparison.

## Frozen comparisons

Each cell gives correct detections within five seconds on test mixtures, correct detections within five seconds on real recordings, and background alarm episodes. Home denominators are 2,275 mixtures and 353 real events, with 13.58 h of test background. The hospital-like denominators are 2,185 and 353 with 6.475 h of reviewed Val background. Both sites replay the same real recordings. Hospital numbers use the designated draw.

| Policy | Home: mixture / real / background | Hospital-like: mixture / real / background |
|---|---:|---:|
| Released | 1,142 / 267 / 5 | 1,330 / 227 / 8 |
| Original replacement with eight past scores | 1,051 / 276 / 6 | 1,180 / 230 / 7 |
| Additional current-score trigger, classes selected on development | 1,156 / 268 / 5 | 1,358 / 228 / 9 |
| Additional current-score trigger, same classes as history policy | 1,157 / 268 / 6 | 1,362 / 231 / 9 |
| Additional trigger with choice of current or historical evidence | 1,163 / 273 / 7 | 1,361 / 232 / 9 |

Relative to the release, the history policy gains six real events at home (five explosions, one scream) and five at the hospital-like site (four baby cries, one glass break). Respectively 42 and 29 previously detected events fire earlier, with a paired median change of zero seconds. A threshold above the largest score in an inactive calibration window admitted zero extra calibration windows, yet both profiles gained alarms on separate background. The five hospital draws all give nine Val alarms for the history policy, compared with eight released.

## Matched background counts

After observing excess test alarms with the frozen policy we evaluated the entire fixed clearance grid below, holding class choices and weights fixed. Clearance is added to each auxiliary threshold in logit units. This is a retrospective operating-point comparison. A new background recording and independent event sources are required to validate a chosen margin prospectively.

| Extra clearance | Home: mixture / real / alarms | Hospital-like: mixture / real / alarms |
|---|---:|---:|
| 0 | 1,163 / 273 / 7 | 1,361 / 232 / 9 |
| 0.5 | 1,150 / 270 / 6 | 1,347 / 230 / 8 |
| 1 | 1,148 / 270 / 5 | 1,339 / 228 / 8 |
| 2 | 1,144 / 270 / 5 | 1,331 / 227 / 8 |
| 4 | 1,142 / 267 / 5 | 1,330 / 227 / 8 |

At clearance 1 the matched-class **current-only** control also gives 5 and 8 background episodes. It catches **1,150 / 267** (mixtures / real) at home and **1,339 / 227** at the hospital-like site. History contributes +3 and +1 real hits compared with that control, alongside −2 and 0 mixture hits. Most of the mixture benefit over the release can be obtained by the simpler rule. Hospital Val counts at clearance 1 equal the release across all five draws.

| Test mixtures by event level | Home released | Home history, clearance 1 | Hospital-like released | Hospital-like history, clearance 1 |
|---|---:|---:|---:|---:|
| Loud (+20, +30 dB) | 699/886 | 702/886 | 701/850 | 705/850 |
| Mid (+6, +10, +12 dB) | 403/1,017 | 406/1,017 | 548/981 | 553/981 |
| Equal to background (0 dB) | 40/372 | 40/372 | 81/354 | 81/354 |

## Controls and limitations

- The additional trigger runs only when neither released rule fires for that class. Its output joins the primary stream. The released fallback history and the probabilities used for relabelling are preserved. Every released fired window is retained. New windows can change episode boundaries and increase alarms. Candidate evidence comprises the current logit alone, the original fitted two- and eight-window corrections, current logit plus half the rise from the previous eight-window mean, or an equal blend with the previous two-window mean. All features are causal and reset at recording boundaries.
- Per-class rule selection uses 511 development events and a CRC split by event-clip ID. It maximizes macro exact-class event recall within five seconds and uses total hits as a tie-breaker. On the complementary 410 events, exact-class hits are 282 → 289 at home and 212 → 213 at the hospital-like site. The matched-class current-only control gets 286 and 213. Earlier work has used the test sets and development data. The split is disjoint for this rule selection, and the pre-existing frozen heads can have seen development examples.
- The repo's mixture metric counts episode starts, while the real metric credits overlapping fired windows and permits two high-confidence class swaps. We also applied identical strict active-window matching to both. On mixtures the release and original eight-score totals are exactly the same under the two definitions. On real recordings the strict totals for release / original eight-score / auxiliary history at zero clearance are 260 / 268 / 266 at home and 217 / 220 / 222 at the hospital-like site.
- Only 2/2,275 home and 1/2,185 hospital-like mixture events have eight completed score windows before onset, compared with 241/353 real events. We prepended eight cached background scores from another recording in the same scene and scored only the original mixture windows. Three fixed seeds gave strict home hits of 1,135–1,136 released and 1,046–1,051 for the original eight-score replacement. Hospital-like counts were 1,320–1,322 and 1,196–1,199. The deficit persists when past evidence is available. This score-level diagnostic has a synthetic boundary and does not recreate a continuous microphone recording. [Warm-start counts](warm_start.json)
- All five draws, per-class decisions, per-level counts and margin controls are in the machine-readable results. The experiment uses PC replay. [Full results](audit_results.json)

## Reproduction

From the data-bearing repository root, use the same environment and caches as the parent experiment:

\`\`\`bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_score_history
python "$study/experiment.py" /tmp/strix-refit
cmp /tmp/strix-refit/results.json "$study/results.json"
python "$study/recheck.py" /tmp/strix-recheck
python "$study/warm_start.py" /tmp/strix-recheck
\`\`\`
`,Se=`# Screaming and Yell as Strix inputs

This experiment tests the two AudioSet logits independently and together in the Strix scream head. It uses both detector bases and both profiles under each base.

| Base | Quiet profile | Hospital-like profile |
|---|---|---|
| Strix 3.6 | Shipped thresholds and heads | Shipped thresholds and heads |
| Strix 3.7 Quiet | Shipped thresholds and heads | Experimental replay. The 3.7 Quiet weights use the 3.6 hospital policy and the adult-cry thresholds already calibrated for the same +2 head |

The five arms are the shipped scream head, a refit on the same inputs, a refit adding **Screaming (14)**, a refit adding **Yell (11)**, and a refit adding both. AudioSet scores are features for a single scream output. The scream labels follow the project taxonomy. The active scream class uses reviewed scream data and the project leaves ordinary speech and calls outside it. All refits use the same Strix main-head data and weight decay, with six listened FSD50K Dev clips of speech and ordinary calling added as negatives. The development split withholds event sources and background users as in the existing recipe. A separate challenge uses six listened FSD50K Eval clips of speech and ordinary calls. [Listening review](../../../listening_reviews/fire_shout_review.csv)

The MN04 INT8 backbone, the other seven outputs, the scream k-of-n rule and accumulation formula, and the scream early-alert history coefficients stay fixed within each base and profile. Threshold selection can change the scream primary, accumulation and early-alert cutoffs. The existing rule can relabel a scream as baby crying, so the scream episode budget is counted after relabelling.

## Evaluation

Calibration comparisons match the total and scream-class episode counts on SINS Tune or the selected CochlScene Train draw. Diagnostics apply the same matching procedure to SINS Test, reviewed CochlScene Val, and CochlScene Test background. A diagnostic threshold ranks candidates using scream mixtures from held-out Dev event clips. It uses the test background for episode matching and the separate Dev event set for threshold ranking. The shared Test comparison intersects the attainable episode pairs across the two bases. All policies are saved before reading the 98 real recordings, the test mixture events, or the listened negative challenge.

Timely recall uses the five-second deadline. The report stores counts and rates for every hazard, scream recall by mixture level, and the number of listened negative clips in which the head emitted a scream alert. CochlScene Test background is unreviewed, so its figures are observed alert episodes.

## Results

**The extensions did not show a consistent improvement over the stock scream head.** Screaming helped the hospital mixture test on Strix 3.6 and gained one timely real scream at one shared Test operating point. Yell gained two real screams after calibration on Strix 3.7 Quiet, alongside one additional SINS Test background episode. The three new input sets did not improve real recall on either quiet base at its matched SINS Test budget.

At the calibrated 3.7 Quiet operating points, Yell detects **38/50** real screams, the refit detects **37/50**, and stock detects **36/50**. They match on **12 total / 2 scream episodes** during calibration. On SINS Test, Yell transfers to **7 total / 1 scream episode**. Stock and the refit each produce **6 / 0**. At the SINS Test match of **6 / 0**, Yell detects **36/50** and the retuned stock head detects **40/50**.

### Matched Test background within each base

The five score columns show timely real scream hits out of **50**. The background column includes the rate for all hazard episodes.

| Base | Profile | Total/scream background episodes | Retuned stock | Refit | Screaming | Yell | Both |
|---|---|---:|---:|---:|---:|---:|---:|
| 3.6 | Home | 7/0 (0.52/h) | 40 | 37 | 36 | 36 | 34 |
| 3.6 | Hospital | 9/2 (1.36/h) | 38 | 35 | 36 | 33 | 36 |
| 3.7 Quiet | Home | 6/0 (0.44/h) | 40 | 35 | 35 | 36 | 35 |
| 3.7 Quiet | Hospital | 11/2 (1.66/h) | 36 | 31 | 34 | 34 | 34 |

### Direct hospital comparison at a shared Test budget

The two bases share an operating point of **9 total / 1 scream episode on CochlScene Test** (**1.36 total alerts/h**). The quiet bases' attainable episode pairs do not intersect within their shipped SINS Test ceilings while the other hazard decisions stay fixed. Their quiet comparisons above therefore use the budget of each base.

| Base | Profile | Total/scream background episodes | Retuned stock | Refit | Screaming | Yell | Both |
|---|---|---:|---:|---:|---:|---:|---:|
| 3.6 | Hospital | 9/1 (1.36/h) | 33 | 32 | 34 | 31 | 33 |
| 3.7 Quiet | Hospital | 9/1 (1.36/h) | 36 | 29 | 32 | 29 | 32 |

On Strix 3.6 at this shared point, Screaming moves real scream recall from **33/50 to 34/50** and CochlScene mixture recall from **355/455 to 379/455**. Total real hits stay at **230/353**, with one fewer timely adult cry. At the 3.6 hospital-specific match of **9 / 2**, Screaming gets **36/50** against **38/50** for stock. On Strix 3.7 at the shared **9 / 1**, the retuned stock head gets **36/50** against **32/50** for Screaming.

Across the matched operating points, the extensions flag the same listened speech clip (**353138**) in the six-clip challenge. The retuned 3.7 hospital stock head at the shared point flags **0/6**. These clips illustrate speech confusion and represent six distinct sources.

### Per-class real recall

Counts are detections in five seconds. Each cell gives the five arms in order **retuned stock / refit / Screaming / Yell / both**. The quiet columns use the matched SINS Test point within each base, and the two hospital columns use the shared CochlScene Test point.

| Class | Events | 3.6 quiet | 3.7 quiet | 3.6 hospital | 3.7 hospital replay |
|---|---:|---|---|---|---|
| Explosion | 66 | 58 / 58 / 58 / 58 / 58 | 58 / 58 / 58 / 58 / 58 | 46 / 46 / 46 / 46 / 46 | 46 / 46 / 46 / 46 / 46 |
| Glass break | 44 | 23 / 23 / 23 / 23 / 23 | 23 / 23 / 23 / 23 / 23 | 14 / 14 / 14 / 14 / 14 | 14 / 14 / 14 / 14 / 14 |
| Scream | 50 | 40 / 37 / 36 / 36 / 34 | 40 / 35 / 35 / 36 / 35 | 33 / 32 / 34 / 31 / 33 | 36 / 29 / 32 / 29 / 32 |
| Alarm | 6 | 5 / 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 / 5 |
| Baby cry | 56 | 50 / 50 / 50 / 50 / 50 | 50 / 50 / 50 / 50 / 50 | 41 / 41 / 41 / 41 / 41 | 41 / 41 / 41 / 41 / 41 |
| Siren | 16 | 15 / 15 / 15 / 15 / 15 | 15 / 15 / 15 / 15 / 15 | 15 / 15 / 15 / 15 / 15 | 15 / 15 / 15 / 15 / 15 |
| Dog bark | 52 | 48 / 48 / 48 / 48 / 48 | 48 / 48 / 48 / 48 / 48 | 45 / 45 / 45 / 45 / 45 | 44 / 44 / 44 / 44 / 44 |
| Adult cry | 63 | 39 / 39 / 39 / 36 / 39 | 47 / 46 / 47 / 45 / 46 | 31 / 31 / 30 / 28 / 28 | 30 / 25 / 26 / 25 / 26 |

## Reproduction

Use the repository data root, the export environment, and the [527-logit INT8 feature caches](../strix_full_audioset/README.md).

\`\`\`bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_scream_yell_logits
python "$study/study_scream.py" fit
python "$study/study_scream.py" evaluate
\`\`\`

Candidate weights and locked policies are written to \`results/strix_scream_yell_logits\`. [Full results](results.json) report both bases at all the measured operating points.
`,Ce=`# Strix base and Strix 1

Strix base uses the original alert rules. Strix 1 adds evidence accumulation as a fallback. The experiment uses frozen fp32 heads and the SINS first 24 hours for calibration, identical held-out mixtures and 13.58 background hours. Each original primary threshold and k-of-n rule stays active at every hop. A primary hit clears auxiliary history. After two consecutive primary misses in a clip, the auxiliary can alert using the last three missed windows with weights 1, 0.7 and 0.49. This is causal, including for 1-of-1 classes. No event label is available to the decision rule.

Each auxiliary threshold is the lowest candidate that keeps the combined active-window episodes on calibration within the original per-hazard budget (0.5/h divided by nine). Both branches emit independent onset triggers. Event credit uses the earliest valid trigger from either branch with identical timing tolerance. Background episode counts follow the existing system metric, merging contiguous active windows across branches and classes. No refractory period suppresses a later primary trigger.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix base | 49.2% | 10.2% | 1.7% | 1 | 0.07 |
| MN02 | Strix 1 | 49.6% | 11.0% | 2.5% | 2 | 0.15 |
| MN04 | Strix base | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| MN04 | Strix 1 | 74.8% | 38.1% | 14.4% | 2 | 0.15 |

## Additional detected mixtures by hazard

Mid includes +12 dB for scream. Delay is measured from annotated onset to the end of the first matching window, for newly detected mixtures only. Fire contributes false alarms only to the system metrics.

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | glass_break | 2/2 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | scream | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | alarm | 3/4 | 1 / 4 / 1 | 3.44 | 0 → 1 |
| MN02 | baby_cry | 2/3 | 3 / 4 / 2 | 2.96 | 1 → 1 |
| MN02 | siren | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | fire | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | fireworks | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | dog_bark | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | explosion | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | glass_break | 2/3 | 0 / 0 / 0 | — | 2 → 2 |
| MN04 | scream | 2/3 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | alarm | 3/4 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | baby_cry | 2/3 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | siren | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | fire | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | fireworks | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | dog_bark | 3/4 | 0 / 0 / 0 | — | 0 → 0 |

## Sensitivity to auxiliary calibration

Same primary-first logic and reset conditions. Here the auxiliary alone may use the full per-hazard allowance, in addition to the frozen primary. The combined calibration rate is unconstrained. These are exploratory operating points.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix 1 | 60.2% | 20.3% | 5.9% | 3 | 0.22 |
| MN04 | Strix 1 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |

Combined calibration FA/h (shared / independent): MN02 0.38 / 0.67, MN04 0.38 / 0.75

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 4 / 4 / 0 | 1.28 | 0 → 0 |
| MN02 | glass_break | 2/2 | 7 / 1 / 0 | 3.58 | 0 → 0 |
| MN02 | scream | 1/1 | 18 / 44 / 0 | 2.65 | 0 → 0 |
| MN02 | alarm | 3/4 | 1 / 4 / 1 | 3.44 | 0 → 1 |
| MN02 | baby_cry | 2/3 | 3 / 4 / 2 | 2.96 | 1 → 1 |
| MN02 | siren | 1/1 | 12 / 26 / 10 | 3.38 | 0 → 0 |
| MN02 | fire | 1/1 | 11 / 2 / 0 | 3.74 | 0 → 0 |
| MN02 | fireworks | 1/1 | 13 / 6 / 1 | 2.65 | 0 → 1 |
| MN02 | dog_bark | 1/1 | 36 / 10 / 1 | 2.50 | 0 → 0 |
| MN04 | explosion | 1/1 | 2 / 1 / 0 | 0.74 | 0 → 0 |
| MN04 | glass_break | 2/3 | 1 / 0 / 0 | 2.39 | 2 → 3 |
| MN04 | scream | 2/3 | 6 / 17 / 0 | 2.61 | 0 → 0 |
| MN04 | alarm | 3/4 | 0 / 0 / 1 | 8.39 | 0 → 0 |
| MN04 | baby_cry | 2/3 | 1 / 2 / 0 | 2.42 | 0 → 0 |
| MN04 | siren | 1/1 | 4 / 10 / 10 | 2.81 | 0 → 2 |
| MN04 | fire | 1/1 | 1 / 0 / 0 | 8.52 | 0 → 0 |
| MN04 | fireworks | 1/1 | 5 / 0 / 0 | 2.09 | 0 → 0 |
| MN04 | dog_bark | 3/4 | 4 / 0 / 0 | 5.07 | 0 → 1 |

One home and a previously used evaluation split. Reproduce with \`OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_fallback.py\`.
`,we=`# Strix 1 with 48 hours of SINS calibration

The 48-hour calibration contains the original 24-hour score stream followed by the second day. Both thresholds are recalibrated with the frozen weights and decision rules. The test split matches the [24-hour benchmark](strix_sins_fallback.md) and occurs after both calibration days.

Strix base uses the original alert rules. Strix 1 adds evidence accumulation as a fallback. The experiment uses frozen fp32 heads and the first 48 hours of SINS for calibration, identical held-out mixtures and 13.58 background hours. Each original primary threshold and k-of-n rule stays active at every hop. A primary hit clears auxiliary history. After two consecutive primary misses in a clip, the auxiliary can alert using the last three missed windows with weights 1, 0.7 and 0.49. This is causal, including for 1-of-1 classes. No event label is available to the decision rule.

Each auxiliary threshold is the lowest candidate that keeps the combined active-window episodes on calibration within the original per-hazard budget (0.5/h divided by nine). Both branches emit independent onset triggers. Event credit uses the earliest valid trigger from either branch with identical timing tolerance. Background episode counts follow the existing system metric, merging contiguous active windows across branches and classes. No refractory period suppresses a later primary trigger.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix base | 52.0% | 13.3% | 2.8% | 7 | 0.52 |
| MN02 | Strix 1 | 52.4% | 13.4% | 2.8% | 7 | 0.52 |
| MN04 | Strix base | 72.9% | 34.6% | 11.6% | 2 | 0.15 |
| MN04 | Strix 1 | 72.9% | 34.6% | 11.6% | 2 | 0.15 |

## Additional detected mixtures by hazard

Mid includes +12 dB for scream. Delay is measured from annotated onset to the end of the first matching window, for newly detected mixtures only. Fire contributes false alarms only to the system metrics.

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | glass_break | 2/2 | 3 / 1 / 0 | 4.10 | 0 → 0 |
| MN02 | scream | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | alarm | 3/4 | 0 / 0 / 0 | — | 6 → 6 |
| MN02 | baby_cry | 2/3 | 0 / 0 / 0 | — | 1 → 1 |
| MN02 | siren | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | fire | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | fireworks | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN02 | dog_bark | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | explosion | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | glass_break | 2/3 | 0 / 0 / 0 | — | 2 → 2 |
| MN04 | scream | 2/3 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | alarm | 3/4 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | baby_cry | 2/3 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | siren | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | fire | 1/1 | 1 / 0 / 0 | 7.52 | 0 → 0 |
| MN04 | fireworks | 1/1 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | dog_bark | 3/4 | 0 / 0 / 0 | — | 0 → 0 |

## Sensitivity to auxiliary calibration

Same primary-first logic and reset conditions. Here the auxiliary alone may use the full per-hazard allowance, in addition to the frozen primary. The combined calibration rate is unconstrained. These are exploratory operating points.

| Backbone | Version | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|
| MN02 | Strix 1 | 62.9% | 20.9% | 7.3% | 10 | 0.74 |
| MN04 | Strix 1 | 75.2% | 37.3% | 16.1% | 6 | 0.44 |

Combined calibration FA/h (shared / independent): MN02 0.38 / 0.73, MN04 0.38 / 0.65

| Backbone | Hazard | Primary k/n | Gains loud / mid / 0 dB | Median delay of rescued events (s) | FA primary → combined |
|---|---|---:|---:|---:|---:|
| MN02 | explosion | 1/1 | 4 / 5 / 0 | 0.87 | 0 → 0 |
| MN02 | glass_break | 2/2 | 5 / 1 / 0 | 3.45 | 0 → 0 |
| MN02 | scream | 1/1 | 17 / 25 / 0 | 2.67 | 0 → 0 |
| MN02 | alarm | 3/4 | 0 / 2 / 1 | 1.63 | 6 → 6 |
| MN02 | baby_cry | 2/3 | 1 / 1 / 1 | 3.04 | 1 → 1 |
| MN02 | siren | 1/1 | 13 / 23 / 12 | 2.78 | 0 → 1 |
| MN02 | fire | 1/1 | 16 / 3 / 0 | 3.74 | 0 → 0 |
| MN02 | fireworks | 1/1 | 9 / 7 / 1 | 2.44 | 0 → 2 |
| MN02 | dog_bark | 1/1 | 44 / 11 / 1 | 2.28 | 0 → 0 |
| MN04 | explosion | 1/1 | 1 / 0 / 0 | 2.09 | 0 → 0 |
| MN04 | glass_break | 2/3 | 2 / 1 / 0 | 2.39 | 2 → 4 |
| MN04 | scream | 2/3 | 3 / 9 / 0 | 2.58 | 0 → 0 |
| MN04 | alarm | 3/4 | 0 / 0 / 0 | — | 0 → 0 |
| MN04 | baby_cry | 2/3 | 1 / 2 / 0 | 2.42 | 0 → 0 |
| MN04 | siren | 1/1 | 4 / 12 / 16 | 2.62 | 0 → 1 |
| MN04 | fire | 1/1 | 1 / 0 / 0 | 7.52 | 0 → 0 |
| MN04 | fireworks | 1/1 | 4 / 3 / 0 | 2.09 | 0 → 0 |
| MN04 | dog_bark | 3/4 | 4 / 0 / 0 | 5.07 | 0 → 1 |

One home and a previously used evaluation split. Reproduce with \`OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_fallback.py --hours 48\`.
`,Te=`# MN04 Strix cross-environment threshold transfer

Both 24-hour calibrations use the same frozen fp32 head, 2 s windows, 1 s hop, original mixer and 0.5 FA/h system budget. Each fitted detector is evaluated unchanged on both test sets. SINS uses its first 1,440 minute files (23.97 measured hours). CochlScene uses five seeded samples with 6 hours each of Cafe, CrowdedIndoor, Elevator and Restaurant. CochlScene Train also contributed to original head training. Test background keys are disjoint from calibration. SINS is band-limited to 8 kHz; CochlScene is full-band and pooled across sites. These comparisons include this recording-domain difference.

The first table transfers the published configurations directly. Their fixed class groups and temporal rules were chosen on different ASC bandwidths. The next tables hold those choices constant across calibration sites to isolate threshold adaptation. Hospital calibration rows show separate medians across seeds 0–4 and the range of false-alarm counts. The hospital-like test is 6.61 hours; SINS is 13.58 hours. Near and mid recall follow the existing benchmark bands.

## Published configurations

| Calibration | Test | Near | Mid | 0 dB | FA (range) | FA/hour |
|---|---|---:|---:|---:|---:|---:|
| home | home | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| home | hospital | 84.1% | 53.7% | 27.7% | 40 | 6.05 |
| hospital | home | 57.8% | 22.3% | 4.2% | 2 (1–3) | 0.15 |
| hospital | hospital | 69.2% | 35.4% | 10.8% | 7 (5–8) | 1.06 |

## Fixed ASC 8 kHz rules

| Calibration | Test | Near | Mid | 0 dB | FA (range) | FA/hour |
|---|---|---:|---:|---:|---:|---:|
| home | home | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| home | hospital | 84.1% | 53.7% | 27.7% | 40 | 6.05 |
| hospital | home | 55.5% | 23.6% | 4.0% | 2 (2–4) | 0.15 |
| hospital | hospital | 64.0% | 31.6% | 10.9% | 7 (6–9) | 1.06 |

## Fixed ASC full-band rules

| Calibration | Test | Near | Mid | 0 dB | FA (range) | FA/hour |
|---|---|---:|---:|---:|---:|---:|
| home | home | 70.0% | 30.6% | 14.4% | 2 | 0.15 |
| home | hospital | 80.4% | 50.3% | 30.1% | 67 | 10.14 |
| hospital | home | 57.8% | 22.3% | 4.2% | 2 (1–3) | 0.15 |
| hospital | hospital | 69.2% | 35.4% | 10.8% | 7 (5–8) | 1.06 |

Reproduce with \`OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_site_transfer.py\`. Per-draw metrics are written to \`results/hazards/strix_site_transfer.json\`.
`,Ee=`# Strix window length at 1 s, 2 s and 10 s

The three FP32 arms use the same MN04 AudioSet checkpoint and the Strix 3.5 feature layout and three-head recipe. The short-window arm uses 1 s audio windows and a 0.5 s hop. The control uses 2 s audio windows and a 1 s hop. The long-window arm uses 10 s and a 2.5 s hop, the defaults in the upstream windowed inference CLI. The log-mel front end uses 128 mel bands, a 25 ms STFT window and a 10 ms frame hop in every arm. [EfficientAT windowed inference](https://github.com/fschmid56/EfficientAT/blob/main/windowed_inference.py)

## Results

| Audio window / hop | Class-aware ≤5 s | Class-aware ≤10 s | Class-aware any delay | Median delay of class-aware hits | SINS false alarms |
|---|---:|---:|---:|---:|---:|
| 1 s / 0.5 s | 248/353 (70.3%) | 260/353 (73.7%) | 266/353 (75.4%) | 1.35 s | 6 (0.44/h) |
| 2 s / 1 s | 261/353 (73.9%) | 275/353 (77.9%) | 281/353 (79.6%) | 2.00 s | 5 (0.37/h) |
| 10 s / 2.5 s | 182/353 (51.6%) | 223/353 (63.2%) | 250/353 (70.8%) | 2.20 s | 9 (0.66/h) |

Class-agnostic recall

| Audio window / hop | ≤5 s | ≤10 s | Any delay |
|---|---:|---:|---:|
| 1 s / 0.5 s | 277/353 (78.5%) | 284/353 (80.5%) | 290/353 (82.2%) |
| 2 s / 1 s | 281/353 (79.6%) | 295/353 (83.6%) | 300/353 (85.0%) |
| 10 s / 2.5 s | 219/353 (62.0%) | 274/353 (77.6%) | 303/353 (85.8%) |

Paired class-aware recall differences from the 2 s control, in percentage points. The 95% intervals resample the 98 recordings with replacement (10,000 draws, seed 42).

| Audio window / hop | Metric | Difference | 95% interval |
|---|---|---:|---:|
| 1 s / 0.5 s | ≤5 s | -3.7 | -9.6 to +2.3 |
| 1 s / 0.5 s | ≤10 s | -4.2 | -9.7 to +1.6 |
| 1 s / 0.5 s | Any delay | -4.2 | -10.3 to +1.9 |
| 10 s / 2.5 s | ≤5 s | -22.4 | -33.7 to -13.5 |
| 10 s / 2.5 s | ≤10 s | -14.7 | -22.9 to -9.0 |
| 10 s / 2.5 s | Any delay | -8.8 | -15.4 to -3.7 |

Class-aware recall by hazard. Each cell shows the number of events detected within 5 s and at any delay.

| Hazard | Events | 1 s ≤5 s / any | 2 s ≤5 s / any | 10 s ≤5 s / any |
|---|---:|---:|---:|---:|
| adult_cry | 63 | 50 / 54 | 49 / 55 | 38 / 55 |
| alarm | 6 | 5 / 6 | 5 / 6 | 2 / 5 |
| baby_cry | 56 | 52 / 53 | 52 / 53 | 30 / 49 |
| dog_bark | 52 | 48 / 50 | 46 / 49 | 46 / 48 |
| explosion | 66 | 36 / 41 | 52 / 58 | 56 / 64 |
| glass_break | 44 | 7 / 7 | 10 / 10 | 0 / 2 |
| scream | 50 | 35 / 39 | 32 / 34 | 5 / 15 |
| siren | 16 | 15 / 16 | 15 / 16 | 5 / 12 |

The 1 s arm had a 1.35 s median delay among its class-aware hits, compared with 2.00 s among the control's hits. Its class-aware recall within 5 s was 3.7 percentage points lower, with a paired interval spanning zero. Within 5 s, explosion detections went from 52 to 36 and scream detections went from 32 to 35. On the same SINS test background the arms raised six and five false-alarm episodes, respectively.

The 10 s arm raised an alert of some class for 303 events, compared with 300 for the control. It had 250 class-aware hits and nine false alarms on SINS. Its largest class-aware recall losses at any delay were scream (34 → 15) and glass break (10 → 2). Explosion improved (58 → 64).

## Protocol

- Fit the three heads separately with the Strix 3.5 training code and the same event mixture manifests. Take a fixed sample of 12,000 CochlScene Train background clips and use every window of those clips in every arm. The number of training windows per clip follows each arm's geometry. Labels use the actual audio window and the existing 0.2 s minimum overlap. The fit for adult crying selects weight decay on the existing held-out split.
- Calibrate each arm separately on the first 24 h of SINS home audio with the Strix 3.5 false-alarm budget of 0.0625 episodes per hour per hazard for each of the primary and fallback rules. Use its existing k-of-n rules, fallback and relabelling thresholds. Rules and adult-cry context are defined in windows, so their duration in seconds changes with the hop.
- Measure false-alarm episodes on the same 13.6 h of SINS test background. Score class-aware and class-agnostic recall on the same 98 labelled real-life recordings from the \`4de640d\` label snapshot, with alerts timed at the end of a window. Real-life playback follows the hop grid and zero-pads the final window when needed. Clips shorter than the window get one padded window.
- The real-life and continuous SINS background runs exercise multi-window rules. The 10 s isolated CochlScene mixtures contribute to training. They have one window in the long arm. The earlier 2–5 s screen used an older head recipe and a different label snapshot. Its adult-cry labels used a 2 s overlap window in the 4 s and 5 s arms too. [Earlier report](../window_length_screen/README.md) · [Earlier label helper](https://github.com/abcdef54/realtime-sound-event-detection/blob/0c19904/scripts/adult_cry_head.py#L222) · [Call in the earlier screen](https://github.com/abcdef54/realtime-sound-event-detection/blob/0c19904/scripts/window_length_screen.py#L163)
- This is a PC FP32 comparison. The study stores features in float16 and fits the heads in float32, as in the preceding FP32 screens. The 2 s arm reuses matching FP32 dataset features where available.

Of the 353 labelled events, 77 begin before the fifth second of their recording. The first 10 s window ends after the 5 s deadline for these events. The maximum possible recall at 5 s from the window grid alone is therefore 276/353 (78.2%) for the long-window arm.

## Run

From the repository root with the prepared recordings, benchmark manifests, datasets and EfficientAT checkpoint in place.

\`\`\`bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2 \\
  PYTHONPATH=src .venv/bin/python \\
  research/benchmark_results/labelled_hazards/strix_window_10s/experiment.py
\`\`\`

Feature tables are cached under \`results/strix_window_study/\`. The script writes aggregate, per-hazard and per-recording results to [results.json](results.json).

To rerun the 1 s arm separately, pass \`--arm w1_h0p5 --out results/strix_window_study/w1_h0p5_results.json\` to keep the combined results file available.
`,De=`# Tyto 3.2

Numbers from \`results.json\` in this folder, written by \`rsed build freeze --recipe tyto_3.2\` (2026-12-03). The Strix 3.2 recipe on the MN02 backbone. Bundle: \`src/rsed/metadata/detectors/tyto_3.2/\`. Relabelling: dog_bark -> adult_cry at 0.95 (not applied, no threshold passes: scream_to_baby_cry). Decisions are counted after relabelling. CochlScene Test is not used.

| | Quiet hospital (SINS test) | Crowded hospital (CochlScene held-out / Val) |
|---|---|---|
| 8 classes, loud / mid / 0 dB | 63.9% / 27.8% / 6.5% | 53.6% / 27.3% / 6.3% |
| False alarms (8 classes) | 5 in 13.6 h (0.37 / h) | 8 in 6.5 h (1.23 / h; draws [8, 8, 8, 8, 8]) |

Recall at the loud level with a delay limit (pooled over the 8 classes):

| | class-aware @5s / @10s / @any (median, max delay) | class-agnostic @5s / @10s / @any (median, max delay) |
|---|---|---|
| Quiet (SINS) | 62.3% / 63.9% / 63.9% (2.2 s, 9.1 s) | 65.5% / 67.0% / 67.0% (2.1 s, 8.5 s) |
| Crowded (CochlScene) | 49.5% / 53.6% / 53.6% (2.6 s, 9.4 s) | 54.7% / 59.3% / 59.3% (2.4 s, 9.5 s) |

Per class, loud / mid / 0 dB (no delay limit):

| Class | Quiet | Crowded |
|---|---|---|
| explosion | 69.1% / 5.9% / 1.3% | 35.9% / 13.4% / 0.3% |
| glass_break | 30.6% / 2.7% / 0.0% | 44.9% / 14.1% / 4.2% |
| scream | 87.4% / 48.4% / - | 62.9% / 35.0% / - |
| alarm | 50.0% / 14.7% / 11.8% | 47.4% / 28.6% / 28.6% |
| baby_cry | 77.5% / 48.8% / 17.5% | 60.1% / 32.0% / 8.7% |
| siren | 43.6% / 9.6% / 4.3% | 100.0% / 100.0% / 100.0% |
| dog_bark | 85.2% / 49.4% / 14.8% | 42.9% / 15.4% / 7.9% |
| adult_cry | 50.0% / 11.1% / 0.0% | 77.7% / 30.9% / 2.6% |

False alarms per hour of each site's thresholds on each background:

| Thresholds | SINS test (quiet) | CochlScene Val hospital-like (crowded) |
|---|---|---|
| home | 0.37 | 7.09 |
| hospital | 0.07 | 1.23 |
`,Oe=`# Tyto 3.6

Tyto 3.6 uses EfficientAT MN02 INT8 at a 2 s window and a 1 s hop. The shared feature vector contains 32 pooled values from \`b5\` and \`b11\`, 18 direct AudioSet logits and four crying-related logits. The three heads were refit with the 3.5 training recipe. One bundle contains the separately calibrated \`home\` and \`hospital\` thresholds at the nominal budget of two false alarms per day per hazard. [Detector bundle](../../../../src/rsed/metadata/detectors/tyto_3.6) · [Block sweep](../mn02_block_sweep/README.md)

## Results on real recordings

The packaged feature model and heads were run through the standard PC replay and evaluation commands. All 54 retained INT8 values matched the Tyto 3.5 output byte for byte on 5,909 windows. Each class's 5 s recall matched the \`b5+b11\` level-2 experiment on 98 recordings, with 353 labelled events.

| Site | Tyto 3.5 recall within 5 s | Tyto 3.6 recall within 5 s | Background alarms, 3.5 → 3.6 |
|---|---:|---:|---:|
| Home · 13.58 h of SINS test | 212/353 (60.1%) | 215/353 (60.9%) | 5 → 6 |
| Hospital · 6.48 h of CochlScene Val | 144/353 (40.8%) | 164/353 (46.5%) | 8 → 7 |

The comparison uses each version's default calibration. Going from 3.5 to 3.6, the hospital replay detects 49 rather than 38 baby cries and 9 rather than 12 sirens. The home replay detects 32 rather than 38 screams and 31 rather than 26 adult cries. [Real-life evaluation](../../real_life_review/tyto_3.6/results.json) · [Dataset evaluation](results.json)

## ESP32-S3

The dual-core detect firmware processed 196 windows from 24 PCM excerpts covering all eight hazards. Buffered PCM through log-mel, inference and both sets of alert rules took **195.0 ms median**, **233.9 ms p95** and **234.2 ms maximum**. The timings measure on-board processing. The board reproduced the PC TFLite Micro outputs byte for byte on 24 identical quantized mel inputs.

The C detector and Python made identical primary decisions, fired decisions and alert onsets from the same features. That parity holds on the board excerpts and on 132,218 cached windows in a portable C replay. With each runtime computing features from the PCM, the board and PC differed on two home alert onsets and three hospital alert onsets in the on-device sample. [ESP32-S3 verification](esp32s3.json)

Stage the new TFLite model and select its generated header when building the detect app. [Tyto 3.6 C header](../../../../rsed_c/core/models/tyto_3_6.h) · [ESP32-S3 build instructions](../../../../rsed_c/README.md#detector-on-the-board)

## Reproduce the release

Run from the repository root with the prepared Tyto 3.5 dataset feature caches. Use the export environment to project the released INT8 model and cached columns, then the main environment to refit and freeze. The projection leaves the retained tensors' quantization parameters intact and removes the two unused pooling outputs.

\`\`\`bash
study=research/benchmark_results/labelled_hazards/tyto_3.6
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
.venv-export/bin/python "$study/reproduce.py" project
.venv/bin/python "$study/reproduce.py" freeze
.venv/bin/python -m rsed build c-header tyto_3.6
.venv-export/bin/python -m rsed real-life run all --model tyto_3.6
.venv/bin/python -m rsed real-life eval --model tyto_3.6
\`\`\`

The same recipe can also rebuild the INT8 dataset caches using \`rsed build export --recipe tyto_3.6\`, \`rsed build features --recipe tyto_3.6\` and \`rsed build freeze --recipe tyto_3.6\`.
`,ke=`# Tyto and Strix with MN02 and MN04

Both backbones ran in fp32 on 2-second windows with a 1-second hop. Each backbone used its own linear heads trained on CochlScene Train. Tyto uses AudioSet logits. Strix adds pooled backbone features. Both heads score glass break, scream and fire. Other hazards use the backbone’s AudioSet classes. Fire contributes to false-alarm counts and is excluded from aggregate recall.

Calibration targeted 0.5 false alarms per hour across the system. SINS thresholds used the first 24 hours of the home recording. Unseen ASC used ASC tune thresholds. CochlScene used validation backgrounds from the corresponding scene group. Both backbones used identical mixtures, event onset and offset times, and background windows, verified against the feature caches.

Near events were mixed at +20 or +30 dB relative to background loudness, mid at +6 or +10 dB (also +12 dB for scream, as in the original Strix benchmark). The 0 dB column is exploratory recall over hazards tested at that level. Only baby cry requires an alert at 0 dB.

## SINS home (13.58 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 46.6% | 9.0% | 1.7% | 1 | 0.07 |
| Tyto | MN04 | 69.3% | 31.2% | 14.4% | 2 | 0.15 |
| Strix | MN02 | 49.2% | 10.2% | 1.7% | 1 | 0.07 |
| Strix | MN04 | 74.8% | 38.1% | 14.4% | 2 | 0.15 |

## Unseen ASC (3.25 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 75.4% | 41.3% | 16.9% | 7 | 2.15 |
| Tyto | MN04 | 82.6% | 57.3% | 37.6% | 2 | 0.62 |
| Strix | MN02 | 79.9% | 49.2% | 23.2% | 5 | 1.54 |
| Strix | MN04 | 84.5% | 61.1% | 37.9% | 3 | 0.92 |

## CochlScene hospital-like subset (6.61 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 65.7% | 31.7% | 6.9% | 21 | 3.18 |
| Tyto | MN04 | 71.0% | 42.7% | 17.0% | 12 | 1.82 |
| Strix | MN02 | 62.4% | 22.9% | 6.9% | 17 | 2.57 |
| Strix | MN04 | 71.7% | 47.0% | 15.8% | 12 | 1.82 |

## CochlScene all scenes (21.35 background hours)

| Detector | Backbone | Near recall | Mid recall | 0 dB recall | False alarms | False alarms/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | MN02 | 46.6% | 17.3% | 5.1% | 10 | 0.47 |
| Tyto | MN04 | 50.5% | 20.5% | 7.9% | 15 | 0.70 |
| Strix | MN02 | 45.9% | 18.1% | 5.9% | 12 | 0.56 |
| Strix | MN04 | 49.2% | 20.1% | 7.9% | 15 | 0.70 |

## Per-hazard results in the SINS home

Each cell gives near recall, mid recall and the number of false alarms. Fire is shown separately as a bonus hazard.

| Hazard | Tyto MN02 | Tyto MN04 | Strix MN02 | Strix MN04 |
|---|---|---|---|---|
| explosion | 58.3% / 0.0% / 0 | 66.7% / 16.7% / 0 | 58.3% / 0.0% / 0 | 66.7% / 16.7% / 0 |
| glass_break | 19.9% / 1.1% / 0 | 62.4% / 19.9% / 2 | 12.9% / 1.6% / 0 | 66.7% / 22.6% / 2 |
| scream | 49.5% / 12.8% / 0 | 57.1% / 22.7% / 0 | 68.7% / 16.8% / 0 | 78.6% / 45.8% / 0 |
| alarm | 29.4% / 5.9% / 0 | 41.2% / 35.3% / 0 | 29.4% / 5.9% / 0 | 41.2% / 35.3% / 0 |
| baby_cry | 45.0% / 17.5% / 1 | 82.5% / 50.0% / 0 | 45.0% / 17.5% / 1 | 82.5% / 50.0% / 0 |
| siren | 71.3% / 19.1% / 0 | 90.4% / 77.7% / 0 | 71.3% / 19.1% / 0 | 90.4% / 77.7% / 0 |
| fire | 4.7% / 0.0% / 0 | 0.0% / 0.0% / 0 | 4.1% / 0.0% / 0 | 1.2% / 0.0% / 0 |
| fireworks | 65.0% / 7.9% / 0 | 70.7% / 8.6% / 0 | 65.0% / 7.9% / 0 | 70.7% / 8.6% / 0 |
| dog_bark | 46.9% / 3.7% / 0 | 80.2% / 42.0% / 0 | 46.9% / 3.7% / 0 | 80.2% / 42.0% / 0 |

The home comparison covers one installation and a short background test. CochlScene has been used in earlier model comparisons and its hospital-like subset contains proxy scenes. Device latency and quantized accuracy require separate measurements.
`,Ae=`# Window length and one-shot / N-shots at an unseen site (MN04 fp32)

Window length and one-shot / N-shots at an UNSEEN site (no calibration at the site): generic thresholds tuned on
TUT ASC 2016 dev (full band), scored on ASC eval (other recording locations). Same bands and bonus as
scripts/site_window_report.py. Model MN04 fp32, cache/v5 (render v4).

Cells: recall per loudness band, and false alarms per hour on ASC eval backgrounds (count).

## 1. By loudness band

| window | rule | budget | near (+20/+30 dB) | mid (+6/+10 dB) | very far (0 dB) | FA per hour (count) |
|---|---|---|---|---|---|---|
| 1 s | one-shot | 3/h | 76% | 45% | 24% | 4.00 (13) |
| 1 s | one-shot | 1/h | 59% | 32% | 19% | 1.54 (5) |
| 1 s | one-shot | 0.5/h | 48% | 24% | 12% | 1.54 (5) |
| 1 s | n-shots | 3/h | 80% | 53% | 27% | 2.77 (9) |
| 1 s | n-shots | 1/h | 76% | 52% | 30% | 1.85 (6) |
| 1 s | n-shots | 0.5/h | 68% | 45% | 24% | 0.62 (2) |
| 2 s | one-shot | 3/h | 88% | 60% | 35% | 3.69 (12) |
| 2 s | one-shot | 1/h | 70% | 36% | 22% | 0.31 (1) |
| 2 s | one-shot | 0.5/h | 63% | 33% | 21% | 0.31 (1) |
| 2 s | n-shots | 3/h | 88% | 60% | 36% | 3.69 (12) |
| 2 s | n-shots | 1/h | 81% | 51% | 33% | 0.92 (3) |
| 2 s | n-shots | 0.5/h | 75% | 45% | 29% | 0.31 (1) |
| 3 s | one-shot | 3/h | 90% | 64% | 43% | 2.46 (8) |
| 3 s | one-shot | 1/h | 81% | 47% | 27% | 0.00 (0) |
| 3 s | one-shot | 0.5/h | 75% | 42% | 24% | 0.00 (0) |
| 3 s | n-shots | 3/h | 90% | 65% | 43% | 3.69 (12) |
| 3 s | n-shots | 1/h | 85% | 52% | 33% | 1.85 (6) |
| 3 s | n-shots | 0.5/h | 76% | 43% | 25% | 0.62 (2) |
| 5 s | one-shot | 3/h | 90% | 65% | 43% | 1.54 (5) |
| 5 s | one-shot | 1/h | 84% | 50% | 29% | 0.92 (3) |
| 5 s | one-shot | 0.5/h | 78% | 44% | 25% | 0.92 (3) |
| 5 s | n-shots | 3/h | 90% | 65% | 42% | 1.54 (5) |
| 5 s | n-shots | 1/h | 85% | 52% | 32% | 1.54 (5) |
| 5 s | n-shots | 0.5/h | 78% | 44% | 27% | 0.92 (3) |

## 2. Per hazard, N-shots, budget 0.5/h: near recall / false alarms

| hazard | 1 s | 2 s | 3 s | 5 s |
|---|---|---|---|---|
| explosion | 17% / 0 | 42% / 0 | 75% / 0 | 58% / 0 |
| glass_break | 40% / 0 | 82% / 0 | 90% / 0 | 93% / 2 |
| scream | 77% / 0 | 55% / 0 | 75% / 0 | 81% / 0 |
| alarm | 44% / 0 | 47% / 0 | 38% / 0 | 47% / 0 |
| baby_cry | 70% / 0 | 78% / 0 | 70% / 0 | 50% / 0 |
| siren | 81% / 0 | 87% / 0 | 86% / 0 | 88% / 0 |
| fire (bonus) | 10% / 2 | 2% / 0 | 6% / 0 | 5% / 1 |
| fireworks | 80% / 0 | 86% / 1 | 86% / 2 | 80% / 0 |
| dog_bark | 81% / 0 | 81% / 0 | 54% / 0 | 65% / 0 |
`,je=`# Branch A after the DC fix, per-hazard mixing levels (MN04 int8, neutral calibration)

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

`,Me=`# AudioSet baseline: comparing window lengths (hop = half the window)

Each cell: system recall (own detector) / false alarms per hour on test / median of the per-hazard median delays. Thresholds and N-shots rules are chosen on tune for each window length separately.

| model | condition | shots | budget (tune) | 1 s | 2 s | 3 s | 4 s | 5 s |
|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 1/h | 9.4% / 0.9 / 1.7 s | 24.3% / 0.6 / 1.5 s | 27.5% / 0.9 / 2.2 s | 28.4% / 1.2 / 2.9 s | 30.6% / 2.8 / 3.6 s |
| mn02 | asc_full | one-shot | 3/h | 17.4% / 2.8 / 1.5 s | 35.6% / 2.2 / 1.5 s | 38.1% / 1.8 / 2.0 s | 40.5% / 4.0 / 2.8 s | 40.7% / 3.1 / 3.5 s |
| mn02 | asc_full | one-shot | 6/h | 26.1% / 9.2 / 1.3 s | 43.5% / 5.2 / 1.3 s | 47.6% / 7.4 / 2.0 s | 48.5% / 6.8 / 2.7 s | 46.0% / 7.4 / 3.3 s |
| mn02 | asc_full | n-shots | 1/h | 17.2% / 1.2 / 2.6 s | 28.7% / 2.5 / 1.8 s | 33.2% / 2.8 / 4.5 s | 27.6% / 1.5 / 3.6 s | 30.3% / 2.8 / 3.6 s |
| mn02 | asc_full | n-shots | 3/h | 25.5% / 4.3 / 2.1 s | 41.1% / 4.9 / 2.0 s | 42.5% / 4.6 / 2.9 s | 40.8% / 4.9 / 3.5 s | 40.7% / 4.0 / 4.1 s |
| mn02 | asc_full | n-shots | 6/h | 29.9% / 6.8 / 2.1 s | 47.8% / 8.0 / 2.1 s | 49.3% / 11.1 / 3.1 s | 48.1% / 9.8 / 3.3 s | 45.3% / 9.5 / 3.9 s |
| mn02 | asc_full | fixed | 1/h | 14.9% / 0.9 / 2.5 s | 23.6% / 1.8 / 2.5 s | 23.4% / 1.2 / 3.3 s | 25.3% / 2.2 / 4.3 s | 20.5% / 1.8 / 5.8 s |
| mn02 | asc_full | fixed | 3/h | 22.9% / 2.8 / 2.4 s | 40.4% / 4.0 / 2.4 s | 42.1% / 4.9 / 3.0 s | 38.7% / 5.2 / 4.1 s | 34.1% / 3.4 / 5.4 s |
| mn02 | asc_full | fixed | 6/h | 26.2% / 4.9 / 2.3 s | 46.6% / 6.8 / 2.3 s | 46.7% / 10.5 / 3.1 s | 42.8% / 9.8 / 4.2 s | 39.1% / 6.8 / 5.4 s |
| mn02 | sins_8k | one-shot | 1/h | 62.6% / 1.2 / 1.1 s | 79.0% / 1.3 / 1.0 s | 81.5% / 1.3 / 1.5 s | 80.3% / 1.6 / 2.1 s | 83.1% / 3.2 / 2.6 s |
| mn02 | sins_8k | one-shot | 3/h | 70.5% / 3.1 / 1.1 s | 83.9% / 2.7 / 0.9 s | 84.6% / 3.0 / 1.4 s | 85.2% / 3.3 / 2.1 s | 86.4% / 4.6 / 2.5 s |
| mn02 | sins_8k | one-shot | 6/h | 75.8% / 5.7 / 1.1 s | 87.1% / 6.0 / 0.9 s | 88.6% / 6.1 / 1.4 s | 89.1% / 6.0 / 1.8 s | 88.4% / 6.2 / 2.5 s |
| mn02 | sins_8k | n-shots | 1/h | 69.1% / 4.9 / 1.4 s | 82.9% / 2.4 / 1.8 s | 83.6% / 2.5 / 1.9 s | 81.2% / 1.8 / 2.1 s | 83.1% / 3.2 / 2.6 s |
| mn02 | sins_8k | n-shots | 3/h | 75.2% / 6.2 / 1.3 s | 84.9% / 3.4 / 1.0 s | 85.9% / 4.3 / 1.9 s | 85.6% / 3.8 / 2.1 s | 86.3% / 4.7 / 2.5 s |
| mn02 | sins_8k | n-shots | 6/h | 78.0% / 9.3 / 1.4 s | 87.4% / 7.7 / 1.4 s | 89.1% / 5.9 / 1.4 s | 89.0% / 5.8 / 1.8 s | 87.9% / 6.0 / 2.5 s |
| mn02 | sins_8k | fixed | 1/h | 60.2% / 4.2 / 2.1 s | 81.6% / 1.8 / 1.8 s | 80.7% / 1.7 / 2.8 s | 76.9% / 1.8 / 3.8 s | 73.3% / 2.7 / 4.8 s |
| mn02 | sins_8k | fixed | 3/h | 64.6% / 6.3 / 2.1 s | 84.6% / 3.3 / 1.8 s | 83.9% / 3.8 / 2.8 s | 81.1% / 3.5 / 3.8 s | 76.3% / 3.7 / 4.8 s |
| mn02 | sins_8k | fixed | 6/h | 66.9% / 8.7 / 2.1 s | 86.7% / 5.7 / 1.8 s | 87.4% / 6.3 / 2.8 s | 84.3% / 6.2 / 3.7 s | 79.0% / 6.3 / 4.8 s |
| mn02-int8 | asc_full | one-shot | 1/h | 8.0% / 0.3 / 1.7 s | 19.8% / 0.6 / 1.4 s | 24.4% / 1.5 / 2.0 s | 25.2% / 1.2 / 3.0 s | 20.3% / 1.2 / 3.8 s |
| mn02-int8 | asc_full | one-shot | 3/h | 14.5% / 2.8 / 1.5 s | 36.4% / 1.8 / 1.3 s | 37.2% / 1.8 / 1.9 s | 35.6% / 1.5 / 2.8 s | 36.1% / 2.8 / 3.3 s |
| mn02-int8 | asc_full | one-shot | 6/h | 21.0% / 5.5 / 1.2 s | 44.8% / 4.0 / 1.3 s | 43.7% / 4.3 / 1.8 s | 45.9% / 4.9 / 2.9 s | 44.1% / 7.4 / 3.3 s |
| mn02-int8 | asc_full | n-shots | 1/h | 15.0% / 0.0 / 2.8 s | 27.8% / 0.6 / 2.6 s | 33.2% / 1.2 / 3.9 s | 25.1% / 1.2 / 3.1 s | 20.7% / 1.2 / 3.9 s |
| mn02-int8 | asc_full | n-shots | 3/h | 19.7% / 1.5 / 2.5 s | 41.6% / 3.4 / 2.1 s | 39.3% / 2.2 / 2.8 s | 37.3% / 3.1 / 3.0 s | 35.6% / 3.1 / 4.3 s |
| mn02-int8 | asc_full | n-shots | 6/h | 25.4% / 4.0 / 2.2 s | 45.6% / 5.5 / 2.0 s | 45.0% / 4.9 / 2.8 s | 45.7% / 5.8 / 2.9 s | 43.3% / 7.4 / 4.2 s |
| mn02-int8 | asc_full | fixed | 1/h | 12.5% / 0.0 / 2.5 s | 18.9% / 0.6 / 2.2 s | 22.6% / 0.0 / 3.1 s | 21.0% / 1.2 / 4.3 s | 14.1% / 0.0 / 5.6 s |
| mn02-int8 | asc_full | fixed | 3/h | 17.2% / 1.5 / 2.5 s | 39.4% / 2.8 / 2.1 s | 37.5% / 1.5 / 3.1 s | 32.6% / 2.8 / 4.3 s | 32.2% / 3.1 / 5.5 s |
| mn02-int8 | asc_full | fixed | 6/h | 22.0% / 3.7 / 2.4 s | 44.1% / 5.2 / 2.0 s | 43.8% / 5.2 / 3.1 s | 41.6% / 6.5 / 4.1 s | 37.5% / 6.2 / 5.5 s |
| mn02-int8 | sins_8k | one-shot | 1/h | 53.3% / 1.1 / 1.1 s | 79.1% / 1.2 / 1.0 s | 80.1% / 1.2 / 1.4 s | 84.2% / 1.6 / 2.1 s | 80.7% / 1.3 / 2.8 s |
| mn02-int8 | sins_8k | one-shot | 3/h | 65.2% / 3.1 / 1.1 s | 86.2% / 2.5 / 0.9 s | 85.3% / 2.9 / 1.4 s | 86.6% / 3.3 / 2.1 s | 84.7% / 2.0 / 2.5 s |
| mn02-int8 | sins_8k | one-shot | 6/h | 70.1% / 4.0 / 1.0 s | 88.2% / 4.9 / 0.8 s | 87.9% / 4.2 / 1.3 s | 88.3% / 5.0 / 2.1 s | 87.1% / 4.8 / 2.5 s |
| mn02-int8 | sins_8k | n-shots | 1/h | 65.2% / 3.2 / 1.1 s | 83.0% / 1.6 / 1.0 s | 82.4% / 1.3 / 2.5 s | 84.6% / 1.5 / 2.1 s | 81.3% / 1.5 / 2.8 s |
| mn02-int8 | sins_8k | n-shots | 3/h | 69.7% / 6.0 / 1.7 s | 85.6% / 2.5 / 0.9 s | 85.5% / 3.1 / 2.0 s | 87.0% / 3.4 / 2.1 s | 85.0% / 2.8 / 2.5 s |
| mn02-int8 | sins_8k | n-shots | 6/h | 74.6% / 8.2 / 1.4 s | 89.1% / 5.4 / 0.8 s | 88.6% / 5.0 / 1.7 s | 89.5% / 5.6 / 2.1 s | 88.0% / 4.5 / 2.5 s |
| mn02-int8 | sins_8k | fixed | 1/h | 55.0% / 3.1 / 2.1 s | 80.6% / 1.0 / 1.8 s | 79.7% / 1.0 / 2.8 s | 79.6% / 1.9 / 3.7 s | 74.4% / 1.4 / 4.8 s |
| mn02-int8 | sins_8k | fixed | 3/h | 57.8% / 5.0 / 2.1 s | 85.0% / 2.4 / 1.8 s | 83.2% / 2.0 / 2.8 s | 80.5% / 2.6 / 3.7 s | 75.8% / 3.1 / 4.8 s |
| mn02-int8 | sins_8k | fixed | 6/h | 61.7% / 8.0 / 2.1 s | 87.8% / 4.9 / 1.8 s | 86.3% / 4.1 / 2.8 s | 84.6% / 5.4 / 3.7 s | 78.3% / 4.8 / 4.8 s |
| mn04 | asc_full | one-shot | 1/h | 22.2% / 1.8 / 1.1 s | 28.1% / 0.3 / 2.1 s | 35.6% / 0.0 / 2.2 s | 36.8% / 0.3 / 2.8 s | 36.3% / 1.2 / 3.4 s |
| mn04 | asc_full | one-shot | 3/h | 33.1% / 3.4 / 1.5 s | 40.0% / 2.5 / 2.0 s | 50.0% / 1.8 / 1.8 s | 47.3% / 0.6 / 2.9 s | 49.7% / 2.2 / 3.4 s |
| mn04 | asc_full | one-shot | 6/h | 44.0% / 7.1 / 1.1 s | 51.3% / 4.9 / 1.6 s | 55.5% / 4.3 / 1.7 s | 54.0% / 3.4 / 2.4 s | 55.4% / 3.4 / 3.1 s |
| mn04 | asc_full | n-shots | 1/h | 33.6% / 0.6 / 1.9 s | 36.0% / 0.6 / 2.5 s | 39.0% / 0.6 / 3.2 s | 35.5% / 0.3 / 3.0 s | 36.9% / 1.2 / 3.8 s |
| mn04 | asc_full | n-shots | 3/h | 40.6% / 2.2 / 1.3 s | 46.8% / 3.7 / 2.4 s | 51.7% / 4.0 / 3.0 s | 47.9% / 0.6 / 3.3 s | 49.4% / 2.5 / 3.4 s |
| mn04 | asc_full | n-shots | 6/h | 46.4% / 4.9 / 1.2 s | 52.3% / 4.6 / 1.7 s | 55.2% / 5.5 / 2.3 s | 53.5% / 3.7 / 3.1 s | 54.3% / 3.4 / 3.1 s |
| mn04 | asc_full | fixed | 1/h | 29.1% / 0.6 / 2.1 s | 24.0% / 0.6 / 2.2 s | 29.9% / 0.6 / 3.1 s | 30.0% / 0.6 / 4.2 s | 24.2% / 0.9 / 5.7 s |
| mn04 | asc_full | fixed | 3/h | 37.1% / 2.5 / 2.1 s | 43.2% / 1.8 / 2.1 s | 48.2% / 2.2 / 3.1 s | 40.9% / 0.9 / 4.2 s | 40.5% / 3.1 / 5.3 s |
| mn04 | asc_full | fixed | 6/h | 43.3% / 4.3 / 2.1 s | 48.2% / 4.3 / 2.3 s | 51.2% / 4.0 / 3.0 s | 49.1% / 4.0 / 3.9 s | 45.5% / 5.8 / 5.2 s |
| mn04 | sins_8k | one-shot | 1/h | 52.5% / 0.5 / 1.0 s | 60.0% / 1.8 / 1.4 s | 63.6% / 0.9 / 1.9 s | 62.8% / 0.5 / 2.2 s | 65.1% / 1.1 / 2.5 s |
| mn04 | sins_8k | one-shot | 3/h | 69.9% / 2.8 / 0.8 s | 69.7% / 1.5 / 1.1 s | 73.7% / 1.7 / 1.9 s | 72.0% / 1.5 / 2.1 s | 73.1% / 2.7 / 3.1 s |
| mn04 | sins_8k | one-shot | 6/h | 76.1% / 4.0 / 0.8 s | 78.7% / 3.6 / 1.2 s | 77.2% / 3.5 / 1.8 s | 77.7% / 3.2 / 2.2 s | 77.5% / 5.0 / 3.0 s |
| mn04 | sins_8k | n-shots | 1/h | 64.5% / 2.1 / 1.2 s | 68.8% / 2.0 / 1.9 s | 66.5% / 1.2 / 2.9 s | 64.8% / 0.5 / 3.9 s | 68.6% / 1.1 / 3.1 s |
| mn04 | sins_8k | n-shots | 3/h | 74.2% / 2.2 / 1.1 s | 76.3% / 2.5 / 1.9 s | 75.8% / 1.5 / 2.8 s | 72.2% / 1.7 / 2.1 s | 74.0% / 2.7 / 3.1 s |
| mn04 | sins_8k | n-shots | 6/h | 78.5% / 4.0 / 1.1 s | 81.1% / 4.4 / 1.8 s | 79.5% / 3.8 / 2.1 s | 77.4% / 3.6 / 2.2 s | 77.2% / 4.9 / 3.0 s |
| mn04 | sins_8k | fixed | 1/h | 62.0% / 2.6 / 2.0 s | 66.6% / 1.4 / 2.0 s | 67.2% / 1.8 / 2.9 s | 61.4% / 1.7 / 3.9 s | 59.6% / 1.5 / 4.8 s |
| mn04 | sins_8k | fixed | 3/h | 68.5% / 3.3 / 2.0 s | 75.3% / 2.7 / 1.9 s | 73.7% / 2.4 / 2.8 s | 66.1% / 2.5 / 3.9 s | 66.4% / 2.9 / 4.8 s |
| mn04 | sins_8k | fixed | 6/h | 72.1% / 5.8 / 2.0 s | 80.4% / 4.5 / 1.9 s | 76.5% / 4.7 / 2.8 s | 70.8% / 4.5 / 3.9 s | 68.8% / 5.2 / 4.7 s |
| mn04-int8 | asc_full | one-shot | 1/h | 20.2% / 1.5 / 1.8 s | 21.3% / 0.9 / 2.0 s | 30.0% / 0.6 / 2.7 s | 29.4% / 0.3 / 2.9 s | 35.5% / 1.2 / 3.4 s |
| mn04-int8 | asc_full | one-shot | 3/h | 31.5% / 3.1 / 1.1 s | 32.3% / 3.7 / 1.6 s | 42.8% / 1.2 / 2.3 s | 41.3% / 1.2 / 3.0 s | 48.3% / 1.5 / 3.2 s |
| mn04-int8 | asc_full | one-shot | 6/h | 41.4% / 8.6 / 1.5 s | 44.1% / 8.9 / 1.4 s | 50.7% / 4.3 / 2.2 s | 51.1% / 3.4 / 2.6 s | 52.9% / 3.4 / 3.1 s |
| mn04-int8 | asc_full | n-shots | 1/h | 30.7% / 1.2 / 2.2 s | 28.9% / 0.9 / 2.6 s | 32.7% / 0.9 / 3.0 s | 30.2% / 0.3 / 3.0 s | 34.3% / 1.2 / 3.4 s |
| mn04-int8 | asc_full | n-shots | 3/h | 34.9% / 1.8 / 1.4 s | 39.3% / 3.7 / 2.3 s | 45.5% / 2.8 / 3.0 s | 42.7% / 0.9 / 4.0 s | 47.1% / 1.5 / 3.2 s |
| mn04-int8 | asc_full | n-shots | 6/h | 42.8% / 8.0 / 1.5 s | 46.0% / 9.8 / 2.0 s | 52.1% / 6.5 / 2.9 s | 51.3% / 4.0 / 3.0 s | 52.3% / 3.4 / 3.1 s |
| mn04-int8 | asc_full | fixed | 1/h | 24.4% / 0.6 / 2.3 s | 22.7% / 0.6 / 2.3 s | 27.8% / 0.9 / 3.6 s | 23.7% / 0.3 / 4.9 s | 26.7% / 1.2 / 5.5 s |
| mn04-int8 | asc_full | fixed | 3/h | 33.8% / 3.1 / 2.2 s | 36.4% / 3.7 / 2.5 s | 43.3% / 1.8 / 3.1 s | 38.3% / 1.5 / 4.2 s | 38.1% / 2.2 / 5.4 s |
| mn04-int8 | asc_full | fixed | 6/h | 36.4% / 7.1 / 2.2 s | 44.6% / 7.1 / 2.4 s | 48.6% / 4.0 / 3.1 s | 45.3% / 4.3 / 4.0 s | 44.0% / 4.3 / 5.5 s |
| mn04-int8 | sins_8k | one-shot | 1/h | 57.7% / 0.4 / 1.1 s | 63.2% / 1.3 / 1.6 s | 72.6% / 1.0 / 1.6 s | 65.2% / 1.1 / 2.1 s | 63.9% / 0.7 / 2.8 s |
| mn04-int8 | sins_8k | one-shot | 3/h | 71.7% / 1.9 / 0.8 s | 73.9% / 2.4 / 1.2 s | 79.1% / 2.7 / 1.5 s | 75.5% / 2.1 / 2.1 s | 73.9% / 2.1 / 2.7 s |
| mn04-int8 | sins_8k | one-shot | 6/h | 76.9% / 6.3 / 0.8 s | 80.5% / 3.3 / 1.0 s | 82.1% / 4.3 / 1.5 s | 78.5% / 4.1 / 2.1 s | 79.0% / 4.5 / 2.5 s |
| mn04-int8 | sins_8k | n-shots | 1/h | 68.6% / 1.3 / 1.1 s | 69.7% / 0.7 / 1.9 s | 74.0% / 1.9 / 2.6 s | 66.6% / 1.3 / 3.2 s | 71.7% / 1.6 / 4.1 s |
| mn04-int8 | sins_8k | n-shots | 3/h | 76.6% / 2.4 / 1.0 s | 77.9% / 2.6 / 1.9 s | 79.6% / 2.5 / 2.6 s | 75.3% / 2.7 / 2.1 s | 76.7% / 2.1 / 3.1 s |
| mn04-int8 | sins_8k | n-shots | 6/h | 80.6% / 6.4 / 1.0 s | 82.5% / 4.3 / 1.8 s | 83.1% / 4.9 / 2.2 s | 79.6% / 4.4 / 2.4 s | 79.6% / 4.7 / 2.5 s |
| mn04-int8 | sins_8k | fixed | 1/h | 60.0% / 0.7 / 2.0 s | 69.3% / 0.7 / 1.9 s | 72.2% / 1.3 / 2.9 s | 59.8% / 1.3 / 3.7 s | 63.9% / 1.5 / 4.8 s |
| mn04-int8 | sins_8k | fixed | 3/h | 68.4% / 3.4 / 2.0 s | 76.4% / 2.0 / 1.9 s | 77.5% / 2.7 / 2.8 s | 70.3% / 3.0 / 3.7 s | 66.9% / 2.5 / 4.8 s |
| mn04-int8 | sins_8k | fixed | 6/h | 73.8% / 5.1 / 2.0 s | 82.2% / 3.9 / 1.8 s | 81.4% / 4.6 / 2.8 s | 74.3% / 4.5 / 3.7 s | 71.1% / 4.2 / 4.8 s |
`,Ne=`# Window length screen (FP32, GPU): 2 s vs 4 s vs 5 s

Produced by \`scripts/window_length_screen.py\` (2026-12-01, user request). MN04 FP32 features (pooled blocks + the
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
`;export{F as $,ie as A,i as At,J as B,de as C,d as Ct,se as D,s as Dt,ce as E,c as Et,$ as F,U as G,K as H,Q as I,B as J,H as K,Z as L,ne as M,n as Mt,te as N,t as Nt,oe as O,o as Ot,ee as P,e as Pt,I as Q,X as R,fe as S,f as St,le as T,l as Tt,G as U,q as V,W,R as X,z as Y,L as Z,_e as _,_ as _t,ke as a,k as at,me as b,m as bt,Ee as c,E as ct,Ce as d,C as dt,P as et,Se as f,S as ft,ve as g,v as gt,ye as h,y as ht,Ae as i,A as it,re as j,r as jt,ae as k,a as kt,Te as l,T as lt,be as m,b as mt,Me as n,M as nt,Oe as o,O as ot,xe as p,x as pt,V as q,je as r,j as rt,De as s,D as st,Ne as t,N as tt,we as u,w as ut,ge as v,g as vt,ue as w,u as wt,pe as x,p as xt,he as y,h as yt,Y as z};