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
