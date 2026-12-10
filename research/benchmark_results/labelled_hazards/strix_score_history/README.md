# Causal score history for Strix 3.5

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

Use a checkout with the standard Strix 3.5 window feature cache, the CochlScene Test hospital-scene manifests and feature caches, and the real-life feature cache. The reported results use the committed labels at `db7f9a2`. The script writes `frozen.json` before reading the test sets.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python research/benchmark_results/labelled_hazards/strix_score_history/experiment.py \
  results/strix_score_history
```
