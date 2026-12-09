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
`,c=`# Generation 2 heads: a linear head for every hazard, FP32 vs int8 (ESP32-S3)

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
`,l=`# Generation 2 on hospital-like CochlScene (frozen models, reporting only)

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
`,u=`# Generation 3 heads: 7 hazards + baby cry + adult crying, 2 s / 3 s context, 4 new AudioSet inputs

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
`,d=`# int8 re-export with neutral calibration data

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

`,f=`# Supervised linear head on the AudioSet logits vs baseline v2 (MN04 fp32, 2 s windows, N-shots)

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
`,p=`# Branch A: labelled hazards from the AudioSet head (MN04 fp32 (PyTorch))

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
`,m=`# Branch A: labelled hazards from the AudioSet head (no context) — 1 s window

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

`,h=`# Branch A: labelled hazards from the AudioSet head (no context) — 2 s window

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

`,g=`# Branch A: labelled hazards from the AudioSet head (no context) — 3 s window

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

`,_=`# Branch A: labelled hazards from the AudioSet head (no context) — 4 s window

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

`,v=`# Branch A: labelled hazards from the AudioSet head (no context) — 5 s window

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

`,y=`# Generation 1 model selections · 2026-11-28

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
| Micrathene 1 Refit | [MN01 refitted head](strix_compact_heads/mn01.npz) | [MN01 original class map and temporal rules](../../../src/rsed/metadata/hazard_models/strix_1_mn01_fp32_site24h.json) |
| Tyto 1 Refit | [MN02 refitted head](strix_compact_heads/mn02.npz) | [MN02 entry in the 24h configuration](../../../src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json) |
| Strix 1 Folded | [MN04 linear head used to derive the folded weights](../../../src/rsed/metadata/hazard_models/strix_head_blocks_logits_w2s.npz) | [MN04 entry in the 24h configuration](../../../src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json) |

With the project checkpoints and feature caches, run \`.venv/bin/python scripts/strix_compact_benchmark.py --include-mn01\`. For Refit, the benchmark uses the stored reduced head and recalibrates both thresholds for glass break, scream and fire on the first SINS day. For Folded, it combines the MN04 checkpoint's final classifier weights with the original linear head and uses the original thresholds. [Benchmark implementation](../../../scripts/strix_compact_benchmark.py)

The benchmark at commit \`17d6303\` records the original, sliced, refitted and folded comparisons. Earlier generations and calibration experiments are also available as research references. [Baseline and supervised heads](embedding_heads_v6_fp32.md) · [24h and 48h calibration](strix_evidence_24h_48h_fp32.md) · [48h fallback experiment](strix_sins_fallback_48h.md)
`,b=`# Site calibration on SINS (MN04, 5 s windows, hop 2.5 s, 8 kHz)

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

`,x=`# Site calibration with 24 h at the site: old vs new int8 export (MN04, SINS test days, 8 kHz)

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
`,S=`# Site calibration with 24 h at the site, windows 2 / 3 / 5 s (MN04, SINS test days, 8 kHz)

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
`,C=`# Window length and one-shot / N-shots for a site-calibrated install (MN04 fp32)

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
`,w=`# Window length and one-shot / N-shots for a site-calibrated install (MN04 fp32)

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
`,T=`# Strix 2.2: scream → baby cry relabelling threshold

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
`,E=`# Strix 3: dog bark → adult crying relabelling threshold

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
`,D=`# Strix 3.2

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
`,O=`# Compact Strix 1 on SINS, 24h independent fallback budget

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
`,k=`# Compact Strix 1 on SINS, 24h independent fallback budget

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
`,A=`# Selected Strix 1 FP32 inference latency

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
`,j=`# Selected Strix 1 FP32 inference latency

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
`,M=`# MN02 and MN04 Strix on SINS with accumulated evidence and a second calibration day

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
`,N=`# Strix with fixed background gain across hazard levels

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
`,P=`# Strix threshold calibration on 24 or 48 hours of hospital-like background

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
`,F=`# Deployed int8 detectors (as on the ESP32-S3) vs FP32 on SINS, 24 h calibration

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
`,I=`# Strix base and Strix 1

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
`,L=`# Strix 1 with 48 hours of SINS calibration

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
`,R=`# MN04 Strix cross-environment threshold transfer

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
`,z=`# Tyto 3.2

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
`,B=`# Tyto and Strix with MN02 and MN04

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
`,V=`# Window length and one-shot / N-shots at an unseen site (MN04 fp32)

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
`,H=`# Branch A after the DC fix, per-hazard mixing levels (MN04 int8, neutral calibration)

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

`,U=`# AudioSet baseline: comparing window lengths (hop = half the window)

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
`,W=`# Window length screen (FP32, GPU): 2 s vs 4 s vs 5 s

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
`;export{h as A,a as B,S as C,v as D,y as E,u as F,e as G,r as H,l as I,c as L,p as M,f as N,_ as O,d as P,s as R,C as S,b as T,n as U,i as V,t as W,O as _,B as a,T as b,L as c,P as d,N as f,k as g,A as h,V as i,m as j,g as k,I as l,j as m,U as n,z as o,M as p,H as r,R as s,W as t,F as u,D as v,x as w,w as x,E as y,o as z};