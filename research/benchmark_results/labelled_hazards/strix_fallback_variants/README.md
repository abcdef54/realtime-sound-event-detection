# Three changed evidence-accumulation formulas for Strix 3.5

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
- For each formula and parameter point, keep the reference's primary thresholds and source offsets. Recalibrate only each hazard's fallback threshold with `fallback_threshold` at the recipe budget, on the first 24 h of SINS Node1 for home and on the five CochlScene Train calibration draws for hospital-like settings.
- Choose each formula's parameters on the released draw and budget, as described above. Reuse them at 2 alarms per hazard per day, for which the released system's source offsets and thresholds are recalibrated at 2.5/24 per hour, as the recipe converts a nominal daily budget. Write `calibration.json` with every frozen threshold before loading test features or real-life labels.
- Measure SINS test mixtures plus the SINS test adult-cry part at home, and CochlScene Test mixtures at hospital-like settings. These are the same test sets as the joint-calibration study. Count background episodes on SINS test and on reviewed CochlScene Val.
- The released reference must reproduce 5 background episodes, 1,142 mixture hits and 267 real hits at home, and 8, 1,330 and 227 at hospital-like settings. The script asserts this.
- Replay the real recordings with the runtime detector, changing only its fallback, under the standard class-aware rule for the alarm/siren and scream/adult-cry pairs. `results.json` lists every gained and lost real event at the released draw with its class log-odds from 4 s before onset to 5 s after.

## Reproduce

Run from a checkout with the standard Strix 3.5 INT8 window cache, both CochlScene Test hospital-like manifests and feature caches, and the cached features for the 98 labelled recordings. The real-life labels are read from this checkout's `research/real_life_labels`; the recorded results use the labels at `06a2dc2`. The full run takes under a minute on one CPU thread.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python research/benchmark_results/labelled_hazards/strix_fallback_variants/experiment.py \
  results/strix_fallback_variants
```
