# Testing ordinary sound across Strix 3.6 and separating glass confusers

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
  (`fixed`), per-class counts, exact and class-aware real scores, offsets and 10,000 paired bootstrap
  resamples of the 54 source groups with events. Real scoring follows the repository's class-aware
  rules including the two confusable pairs and 2 s trailing allowance.
- SINS Test mixtures use exact class decisions on 2,275 trials derived from 460 event clips across FSD50K
  Eval, AOB and ESC-50. The FSD50K-only subset covers 1,080 trials from 213 clips and lacks baby crying.
  Counts there for C versus N_all were 590 versus 586 at budget 1. The legacy mixtures use their original
  labels. The CochlScene final test set was left untouched.
- Run after [extract.py](extract.py) with the original caches, reviewed media and real labels available.
  Training checks the reference parameters within 0.00001. Evaluation checks all baseline decisions against
  the 5,909 saved windows per profile and the original glass results. The [experimental heads](separate_heads/)
  are copies of the new fits before calibration. Generated files go to `results/glass_retrain/separate/`.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$study/fit_separate.py" glass
.venv/bin/python "$study/fit_separate.py" others
.venv/bin/python "$study/separate.py"
```
