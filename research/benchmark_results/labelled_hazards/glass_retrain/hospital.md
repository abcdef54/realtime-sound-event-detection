# Training the Strix 3.6 glass head on hospital-like scenes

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
direct comparisons of the refits under `paired_real`.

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
features from `extract.py`, and the FSD50K development audio at `data/fsd50k/downloads`. The
[experimental heads](hospital_heads/) store the fits before calibration. The JSON records the
additive shifts by site and budget.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/hospital_mix.py"
.venv/bin/python "$study/fit_hospital.py" four
.venv/bin/python "$study/fit_hospital.py" full
.venv/bin/python "$study/hospital.py"
diff -u "$study/hospital.json" results/glass_retrain/hospital/hospital.json
```
