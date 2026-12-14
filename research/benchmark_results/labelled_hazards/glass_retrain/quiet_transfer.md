# Hospital N1 on the Strix 3.7 Quiet benchmark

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

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$study/quiet_transfer.py"
diff -u "$study/quiet_transfer.json" results/glass_retrain/normal_head/gain/hospital/quiet_transfer.json
```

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

```bash
.venv/bin/python "$study/quiet_combined.py"
diff -u "$study/quiet_combined.json" results/glass_retrain/normal_head/gain/hospital/quiet_combined.json
```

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
`e14d6b0`, checks its hash and feature layout, and reproduces all three published band scores
and all eight loud class scores. The [results](quiet_levels.json) give hits and trials in that order.
Run after the quiet comparison above with the November revision available locally.

```bash
.venv/bin/python "$study/quiet_levels.py"
diff -u "$study/quiet_levels.json" results/glass_retrain/normal_head/gain/hospital/quiet_levels.json
```
