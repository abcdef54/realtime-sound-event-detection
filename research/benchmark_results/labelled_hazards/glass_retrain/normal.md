# A separate normal head for Strix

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
under `results/glass_retrain/normal_head/`.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/normal_pairs.py"
.venv/bin/python "$study/normal_head.py"
diff -u "$study/normal.json" results/glass_retrain/normal_head/normal.json
```
