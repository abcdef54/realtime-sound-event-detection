# Joint calibration of Strix 3.5 alert thresholds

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

Run from a checkout with the standard Strix 3.5 INT8 window cache, both CochlScene Test hospital-like manifests and feature caches, the cached features for the 98 labelled recordings, and the repo's Python dependencies. The recorded results use the labels at `db7f9a2`. The script writes `calibration.json` before test scoring and includes those policies and all per-hazard and per-draw outcomes in [results.json](results.json). A primary threshold of 2 or a fallback value of `null` disables that path.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python research/benchmark_results/labelled_hazards/strix_joint_calibration/experiment.py \
  results/strix_joint_calibration
```
