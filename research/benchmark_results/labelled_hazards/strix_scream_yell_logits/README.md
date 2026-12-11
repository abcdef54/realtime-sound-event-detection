# Screaming and Yell as Strix inputs

This experiment tests the two AudioSet logits independently and together in the Strix scream head. It uses both detector bases and both profiles under each base.

| Base | Quiet profile | Hospital-like profile |
|---|---|---|
| Strix 3.6 | Shipped thresholds and heads | Shipped thresholds and heads |
| Strix 3.7 Quiet | Shipped thresholds and heads | Experimental replay. The 3.7 Quiet weights use the 3.6 hospital policy and the adult-cry thresholds already calibrated for the same +2 head |

The five arms are the shipped scream head, a refit on the same inputs, a refit adding **Screaming (14)**, a refit adding **Yell (11)**, and a refit adding both. AudioSet scores are features for a single scream output. The scream labels follow the project taxonomy. The active scream class uses reviewed scream data and the project leaves ordinary speech and calls outside it. All refits use the same Strix main-head data and weight decay, with six listened FSD50K Dev clips of speech and ordinary calling added as negatives. The development split withholds event sources and background users as in the existing recipe. A separate challenge uses six listened FSD50K Eval clips of speech and ordinary calls. [Listening review](../../../listening_reviews/fire_shout_review.csv)

The MN04 INT8 backbone, the other seven outputs, the scream k-of-n rule and accumulation formula, and the scream early-alert history coefficients stay fixed within each base and profile. Threshold selection can change the scream primary, accumulation and early-alert cutoffs. The existing rule can relabel a scream as baby crying, so the scream episode budget is counted after relabelling.

## Evaluation

Calibration comparisons match the total and scream-class episode counts on SINS Tune or the selected CochlScene Train draw. Diagnostics apply the same matching procedure to SINS Test, reviewed CochlScene Val, and CochlScene Test background. A diagnostic threshold ranks candidates using scream mixtures from held-out Dev event clips. It uses the test background for episode matching and the separate Dev event set for threshold ranking. The shared Test comparison intersects the attainable episode pairs across the two bases. All policies are saved before reading the 98 real recordings, the test mixture events, or the listened negative challenge.

Timely recall uses the five-second deadline. The report stores counts and rates for every hazard, scream recall by mixture level, and the number of listened negative clips in which the head emitted a scream alert. CochlScene Test background is unreviewed, so its figures are observed alert episodes.

## Results

**The extensions did not show a consistent improvement over the stock scream head.** Screaming helped the hospital mixture test on Strix 3.6 and gained one timely real scream at one shared Test operating point. Yell gained two real screams after calibration on Strix 3.7 Quiet, alongside one additional SINS Test background episode. The three new input sets did not improve real recall on either quiet base at its matched SINS Test budget.

At the calibrated 3.7 Quiet operating points, Yell detects **38/50** real screams, the refit detects **37/50**, and stock detects **36/50**. They match on **12 total / 2 scream episodes** during calibration. On SINS Test, Yell transfers to **7 total / 1 scream episode**. Stock and the refit each produce **6 / 0**. At the SINS Test match of **6 / 0**, Yell detects **36/50** and the retuned stock head detects **40/50**.

### Matched Test background within each base

The five score columns show timely real scream hits out of **50**. The background column includes the rate for all hazard episodes.

| Base | Profile | Total/scream background episodes | Retuned stock | Refit | Screaming | Yell | Both |
|---|---|---:|---:|---:|---:|---:|---:|
| 3.6 | Home | 7/0 (0.52/h) | 40 | 37 | 36 | 36 | 34 |
| 3.6 | Hospital | 9/2 (1.36/h) | 38 | 35 | 36 | 33 | 36 |
| 3.7 Quiet | Home | 6/0 (0.44/h) | 40 | 35 | 35 | 36 | 35 |
| 3.7 Quiet | Hospital | 11/2 (1.66/h) | 36 | 31 | 34 | 34 | 34 |

### Direct hospital comparison at a shared Test budget

The two bases share an operating point of **9 total / 1 scream episode on CochlScene Test** (**1.36 total alerts/h**). The quiet bases' attainable episode pairs do not intersect within their shipped SINS Test ceilings while the other hazard decisions stay fixed. Their quiet comparisons above therefore use the budget of each base.

| Base | Profile | Total/scream background episodes | Retuned stock | Refit | Screaming | Yell | Both |
|---|---|---:|---:|---:|---:|---:|---:|
| 3.6 | Hospital | 9/1 (1.36/h) | 33 | 32 | 34 | 31 | 33 |
| 3.7 Quiet | Hospital | 9/1 (1.36/h) | 36 | 29 | 32 | 29 | 32 |

On Strix 3.6 at this shared point, Screaming moves real scream recall from **33/50 to 34/50** and CochlScene mixture recall from **355/455 to 379/455**. Total real hits stay at **230/353**, with one fewer timely adult cry. At the 3.6 hospital-specific match of **9 / 2**, Screaming gets **36/50** against **38/50** for stock. On Strix 3.7 at the shared **9 / 1**, the retuned stock head gets **36/50** against **32/50** for Screaming.

Across the matched operating points, the extensions flag the same listened speech clip (**353138**) in the six-clip challenge. The retuned 3.7 hospital stock head at the shared point flags **0/6**. These clips illustrate speech confusion and represent six distinct sources.

### Per-class real recall

Counts are detections in five seconds. Each cell gives the five arms in order **retuned stock / refit / Screaming / Yell / both**. The quiet columns use the matched SINS Test point within each base, and the two hospital columns use the shared CochlScene Test point.

| Class | Events | 3.6 quiet | 3.7 quiet | 3.6 hospital | 3.7 hospital replay |
|---|---:|---|---|---|---|
| Explosion | 66 | 58 / 58 / 58 / 58 / 58 | 58 / 58 / 58 / 58 / 58 | 46 / 46 / 46 / 46 / 46 | 46 / 46 / 46 / 46 / 46 |
| Glass break | 44 | 23 / 23 / 23 / 23 / 23 | 23 / 23 / 23 / 23 / 23 | 14 / 14 / 14 / 14 / 14 | 14 / 14 / 14 / 14 / 14 |
| Scream | 50 | 40 / 37 / 36 / 36 / 34 | 40 / 35 / 35 / 36 / 35 | 33 / 32 / 34 / 31 / 33 | 36 / 29 / 32 / 29 / 32 |
| Alarm | 6 | 5 / 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 / 5 |
| Baby cry | 56 | 50 / 50 / 50 / 50 / 50 | 50 / 50 / 50 / 50 / 50 | 41 / 41 / 41 / 41 / 41 | 41 / 41 / 41 / 41 / 41 |
| Siren | 16 | 15 / 15 / 15 / 15 / 15 | 15 / 15 / 15 / 15 / 15 | 15 / 15 / 15 / 15 / 15 | 15 / 15 / 15 / 15 / 15 |
| Dog bark | 52 | 48 / 48 / 48 / 48 / 48 | 48 / 48 / 48 / 48 / 48 | 45 / 45 / 45 / 45 / 45 | 44 / 44 / 44 / 44 / 44 |
| Adult cry | 63 | 39 / 39 / 39 / 36 / 39 | 47 / 46 / 47 / 45 / 46 | 31 / 31 / 30 / 28 / 28 | 30 / 25 / 26 / 25 / 26 |

## Reproduction

Use the repository data root, the export environment, and the [527-logit INT8 feature caches](../strix_full_audioset/README.md).

```bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_scream_yell_logits
python "$study/study_scream.py" fit
python "$study/study_scream.py" evaluate
```

Candidate weights and locked policies are written to `results/strix_scream_yell_logits`. [Full results](results.json) report both bases at all the measured operating points.
