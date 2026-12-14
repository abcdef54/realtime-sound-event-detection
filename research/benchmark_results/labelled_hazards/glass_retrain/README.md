# Strix 3.6 glass retraining after interval review

Keep Strix 3.6 as the reference. None of the three changes reliably gained five percentage points of timely
glass recall at a matched calibration budget. Adding positives helped on isolated shatters. Adding negatives
and ordinary audio together reduced some false alerts at home, with a substantial loss on real events.
The [follow-up experiment](separate.md) separates these additions and tests all eight hazards.
A [matched training study](hospital.md) compares A and B on four versus 13 scenes with separate calibration users.
The [normal head study](normal.md) uses B on 13 scenes for Hospital and evaluates SINS and CochlScene backgrounds.
The [combined experiment](combined.md) tests normal negatives and N1 together after separating background users.
The [Strix 3.8 candidate comparison](components.md) evaluates eight combinations of frozen heads in both profiles.

## What changed

Only the glass linear head was fitted. All arms use the shipping MN04 INT8 features, the same 221 inputs,
222 parameters, training recipe and 2 s windows at 1 s hops. Other hazards and shipped bundles are unchanged.
The experimental [heads](heads/) store the fitted parameters before calibration.

| Arm | Training data | Windows | Glass positives |
|---|---|---:|---:|
| A | Original recipe, exact reproduction of the shipped head | 218,419 | 2,145 |
| B | A with reviewed timing and labels | 218,368 | 1,669 |
| C | B plus 72 new shattering intervals | 219,088 | 2,389 |
| D | C plus 83 hard negatives and 109 ordinary intervals | 221,449 | 2,389 |

[The review snapshot](segments.csv) has 555 train and 83 validation intervals. The split groups intervals
by original recording. Each row carries its own label. Unflagged clips retain their original bounds.
The earlier [audit](../glass_sources/README.md) counted 540 positive windows from clips first marked negative.
The second pass changed the verdict on 15 FSD50K clips, including two with both kinds of sound.
For B, map each old positive back through the original crop on the 232 FSD50K files. Retain 1,669 with
at least 200 ms of reviewed glass, flip 425 with no glass and at least 200 ms of confirmed negative sound,
and omit 51 ambiguous windows. Do not add the same old audio again.

C adds 68 DataSED and four FSDKaggle2019 intervals from 13 recordings. D adds 50 DataSED and 33 Kaggle
hard negatives, plus 109 Kaggle normal intervals. For each new glass or hard negative interval, cut to its
reviewed bounds first, trim silence and retain up to the loudest four seconds. Insert it into three sampled
10 s CochlScene Train backgrounds outside the calibration users, drawing levels from 0, 6, 10, 20 and 30 dB
relative to background. Keep windows overlapping the insertion by at least 200 ms. These contribute
720 positive and 859 negative windows. Ordinary sounds contribute 1,502 original-level negative windows.

## Real events and held-out audio

Each row uses the full glass decision logic with the indicated number of glass episodes on the calibration
stream. Real counts use the project's 5 s deadline and 2 s trailing allowance. Fresh counts require a new
glass episode with a window touching the event, with one credit per onset. Both use the same 44 events.
Background counts cover 13.58 h of SINS Test at home and 6.475 h of reviewed hospital-like CochlScene Val.
They are too sparse for a precise daily rate. CochlScene Test stays untouched.

| Profile | Budget | Arm | Real /44 | Fresh /44 | Isolated glass /175 | Hard false /110 | Normal false /26 | Background episodes |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Home | 1 | A | 23 | 22 | 107 | 37 | 5 | 2 |
| Home | 1 | B | 21 | 20 | 110 | 39 | 6 | 3 |
| Home | 1 | C | 21 | 21 | 114 | 38 | 4 | 1 |
| Home | 1 | D | 17 | 17 | 108 | 30 | 4 | 0 |
| Home | 2 | A | 23 | 22 | 108 | 38 | 5 | 2 |
| Home | 2 | B | 22 | 21 | 114 | 40 | 7 | 3 |
| Home | 2 | C | 24 | 24 | 116 | 39 | 5 | 2 |
| Home | 2 | D | 19 | 19 | 118 | 37 | 6 | 1 |
| Hospital | 1 | A | 13 | 13 | 97 | 14 | 0 | 2 |
| Hospital | 1 | B | 16 | 16 | 97 | 15 | 1 | 4 |
| Hospital | 1 | C | 15 | 15 | 103 | 16 | 0 | 1 |
| Hospital | 1 | D | 15 | 15 | 97 | 14 | 0 | 1 |
| Hospital | 2 | A | 14 | 14 | 100 | 14 | 1 | 2 |
| Hospital | 2 | B | 16 | 16 | 101 | 17 | 2 | 4 |
| Hospital | 2 | C | 15 | 15 | 107 | 19 | 0 | 2 |
| Hospital | 2 | D | 15 | 15 | 97 | 16 | 0 | 1 |

- At hospital budget 1, B gained 3 events (+6.82 points, paired 95% interval 0 to +7.83) and doubled
  the observed background count from 2 to 4. All gains were from one video. The 44 events come from just
  seven source videos, with 37 from one. The intervals use 10,000 paired bootstrap draws of videos and
  are sensitive to that imbalance.
- At home budget 1, D reduced hard false alerts from 37 to 30 but lost six real events. Counting the
  whole negative interval, including late alerts, gives 44 versus 34. At budget 2, C caught one more
  real event than A, with the same background count and one additional hard false alert.
- With unchanged shipped thresholds C caught 29 versus 23 real events at home. Calibration counts rose
  from 1 to 4. The apparent improvement largely disappeared after matching the budget.
- A useful follow-up would separate hard negatives from ordinary sounds and test on more independent
  recordings of shattering and clinks. The small number of distinct sources limits model selection.

## How to interpret the comparison

For each head and profile, calibrate one additive shift on glass logits before the original primary,
fallback and early rules. Use only SINS Tune (23.97 h) or hospital-like CochlScene Train draw 2 (23.85 h).
Search the low-rate boundary and verify the exact episode count. Equal counts there do not guarantee
equal rates on held-out backgrounds. [Detailed results](results.json) also include the shipped thresholds
without shifts (`fixed`) and the earlier zero-shot study's primary-only 2-of-3 method (`primary_1`,
`primary_2`). The latter gives 13/44 for A and 15/44 for B, C and D at both hospital budgets.

Reset state at every recording, background row, trial and control. Each isolated 30 s stream contains one
reviewed interval after at least 10 s of background. Use a paired background-only control with identical gain.
Require a fresh onset in a window touching the interval within 5 s, with no prior alert or eligible control
alert. Neither exclusion occurred. Each profile repeats 35 positive intervals from four recordings and 22
hard negatives from nine recordings at five levels on a fixed background per interval. Two positive and six
negative intervals exceed 5 s. The JSON includes counts by dB as [glass, hard false], whole-interval negative
counts and averages weighting each source equally. Normal false alerts count original-level clips with any
glass decision. Use the background streams to estimate daily rates.

## Reproduction

Run at repository root with the review WAVs, CochlScene, SINS, original window tables, Strix full AudioSet
cache, zero-shot hospital draws and the labelled real recording store with saved Strix decisions and features.
The scripts write to `results/glass_retrain/`. Verification compares those outputs with this snapshot.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/extract.py"
.venv/bin/python "$study/fit.py"
.venv/bin/python "$study/evaluate.py"
.venv/bin/python "$study/verify.py"
```

The host INT8 path spot-checks against TFLite Micro. A reproduced the shipping mean, standard deviation,
weight and bias exactly and matched all 5,909 glass decisions per site across 98 real recordings.
Independent full-detector replay of all 4,560 trial and control streams across the four heads matched
the batched glass implementation at shipped thresholds.
