# TUT Rare 2017 window sweep

EfficientAT MN01, MN02 and MN04 were evaluated with 1, 2, 3, 4 and 5 s windows. Each window
length uses a hop of half the window length. Both full HEAR vectors and the pooled backbone
blocks are evaluated with KNN, LOF and GMM.

All configurations fit on background-only `devtrain` data and set their threshold on the
background-only clips of `devtest` with a budget of 12 alerts/hour. `evaltest` uses the fixed
thresholds. An alert is credited when it begins on a window overlapping the annotated event.
The alert can be issued only at the end of the window. Recall within 1, 2 and 5 s of the
annotated onset helps compare configurations with different window lengths and hops.
Each cutoff uses all 750 evaluation events as its denominator.

The training bank uses up to 8,192 nonoverlapping windows. The number available decreases
as the window gets longer, so window length and training sample count vary together.
All methods use training-only z-score and L2 normalization. KNN and LOF use 20 Euclidean
neighbors. GMM uses 12 diagonal-covariance components, two initializations and up to 500 EM
iterations with covariance regularization of 1e-5.

## Reproduction

Run from the worktree with the extracted dataset and checkpoint directory in the main checkout.
The original MN01 1 s embeddings were cached from the CPU run. The other model/window pairs
used an RTX 4050 with the same FP32 extractor.

```bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
export PYTHONPATH=src
for window in 1 2 3 4 5; do
  for model in mn01 mn02 mn04; do
    for features in hear blocks; do
      "$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017 \
        --root "$RSED_PROJECT/data/tut_rare2017" \
        --checkpoint-dir "$RSED_PROJECT/checkpoints" --device cuda \
        --model "$model" --window "$window" --hop "$((window / 2)).$((5 * (window % 2)))" \
        --features "$features" --out-dir "results/tut_rare2017_sweep/${model}_w${window}_${features}"
    done
  done
done
```

## Evaluation results

The table uses the feature set and detector with the highest development recall for each
backbone and window length. The [full CSV](window_sweep.csv) contains all 90 configurations.
Evaluation alert rates can exceed the development budget because thresholds are fixed.

| Backbone | Window (s) | Selected features / detector | Dev recall | Eval recall | Eval alerts/h | Eval recall ≤1 s | Eval median delay (s) |
|---|---:|---|---:|---:|---:|---:|---:|
| MN01 | 1 | blocks / GMM | 11.4% | 9.9% | 10.56 | 5.7% | 0.88 |
| MN02 | 1 | blocks / GMM | 25.2% | 24.4% | 8.96 | 11.6% | 1.00 |
| MN04 | 1 | hear / KNN | 24.1% | 21.9% | 30.56 | 16.7% | 0.55 |
| MN01 | 2 | hear / KNN | 16.5% | 13.2% | 20.16 | 6.8% | 0.97 |
| MN02 | 2 | blocks / KNN | 25.2% | 21.1% | 14.72 | 9.1% | 1.12 |
| MN04 | 2 | hear / KNN | 27.4% | 24.0% | 21.92 | 13.7% | 0.95 |
| MN01 | 3 | hear / KNN | 18.9% | 16.1% | 25.28 | 7.5% | 1.11 |
| MN02 | 3 | blocks / KNN | 30.0% | 24.1% | 14.24 | 8.7% | 1.33 |
| MN04 | 3 | blocks / KNN | 31.5% | 27.9% | 16.48 | 9.9% | 1.32 |
| MN01 | 4 | blocks / GMM | 20.2% | 15.5% | 15.84 | 2.8% | 1.90 |
| MN02 | 4 | hear / KNN | 26.6% | 24.0% | 24.16 | 6.9% | 1.59 |
| MN04 | 4 | blocks / KNN | 31.6% | 27.1% | 11.68 | 6.7% | 1.74 |
| MN01 | 5 | blocks / KNN | 19.1% | 16.8% | 6.72 | 3.5% | 1.87 |
| MN02 | 5 | blocks / KNN | 30.1% | 24.1% | 14.56 | 4.4% | 2.11 |
| MN04 | 5 | blocks / KNN | 32.1% | 26.4% | 11.52 | 3.9% | 2.07 |

MN04 with backbone features and KNN achieved the highest overall recall at 3 s
(209/750, 27.9%), with 16.48 background alerts/hour. Among configurations whose measured
evaluation alert rate remained at or below 12/hour, MN04 backbone KNN at 4 s achieved the
highest recall (203/750, 27.1%, 11.68 alerts/hour, 1.74 s median delay among detections).
Going from 4 to 5 s with that model reduced recall to 26.4% and increased the median delay
to 2.07 s.

MN02 backbone GMM at 1 s had the highest recall within one second among runs at or below
12 alerts/hour. It detected 87/750 events within one second (11.6%) and 183/750 overall
(24.4%), at 8.96 alerts/hour. Its median delay among detections was 1.00 s. The MN04
4 s configuration found 50/750 events within one second (6.7%).

The strongest LOF run detected 97/750 events (12.9%) at 15.36 alerts/hour with MN04, HEAR
features and a 5 s window.
