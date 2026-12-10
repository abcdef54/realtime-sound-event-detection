# Score history selected on development data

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

The three-rule PC replay uses the released k-of-n and evidence-accumulation rules plus the locked auxiliary early-alert policy (`history`). The comparison uses the same 98 recordings and 353 annotated events. Delay runs from the labelled onset to the end of the first matching window under the repository's class-aware matching rule. Missed events are excluded from the delay statistics. Each cell gives released Strix 3.5 → three-rule replay.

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

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_score_history
python "$study/final_validation.py" select /tmp/strix-final-validation
python "$study/final_validation.py" evaluate /tmp/strix-final-validation
```
