# TUT Rare Sound Events 2017 anomaly benchmark

Run from the benchmark worktree. Point `RSED_PROJECT` at the main checkout where the dataset and
EfficientAT checkpoints are stored.

```bash
RSED_PROJECT=/home/my_ubuntu/projects/realtime-sound-event-detection
PYTHONPATH=src "$RSED_PROJECT/.venv/bin/python" -m rsed.anomaly.rare2017 \
  --root "$RSED_PROJECT/data/tut_rare2017" \
  --checkpoint-dir "$RSED_PROJECT/checkpoints" --model mn01 --device cpu
```

The command caches window embeddings under `cache/tut_rare2017/` and writes metrics for both held-out
splits to `results/tut_rare2017/summary.json`, with breakdowns by target event, event-to-background
ratio and background scene. Append `--features blocks --out-dir results/tut_rare2017_blocks`
to repeat using only the 56 pooled backbone features from the same cache.

## Protocol

- Frozen EfficientAT MN01 with the 184-dimensional HEAR embedding, on 1 s windows with a 0.5 s hop.
- Fit on background-only `devtrain` mixtures, deduplicated by source clip (486 unique clips).
  All three models share the same 8,192 sampled nonoverlapping windows and training-only normalization.
  KNN and LOF use 20 neighbors. GMM uses 12 diagonal-covariance components.
- Calibrate an individual threshold from background-only `devtest` clips against a budget of 12
  background alerts/hour. Consecutive windows above the threshold count as one alert. Rates count
  the official mixtures, including repeated underlying backgrounds. They measure the benchmark
  replay and depend on the test mix.
- Score `evaltest` with the fixed models and thresholds. An event is detected when an alert begins
  on a window that overlaps the annotated event. Delay is measured from the annotated onset to the
  end of that window, which is when the prediction becomes available. This overlap rule differs
  from the challenge's onset-only scoring collar. Clip AUROC and AP use maximum window scores.

The task labels tell us when the deliberately inserted sounds occur. The benchmark measures
departure from the training background distribution and the ability to detect the injected sounds.

## Results

All thresholds were set on `devtest`. Each method scored the same 750 background mixtures and
750 positive mixtures in `evaltest`.

| Features | Method | Dev recall | Dev alerts/h | Eval recall | Eval alerts/h | Eval clip AUROC |
|---|---|---:|---:|---:|---:|---:|
| HEAR | KNN | 10.2% | 11.86 | 8.8% | 27.52 | 0.613 |
| HEAR | LOF | 0.3% | 11.86 | 0.3% | 8.16 | 0.538 |
| HEAR | GMM | 3.7% | 11.54 | 3.9% | 16.00 | 0.615 |
| Backbone blocks | KNN | 3.9% | 11.86 | 5.1% | 14.40 | 0.632 |
| Backbone blocks | LOF | 0.4% | 11.86 | 0.5% | 10.72 | 0.516 |
| Backbone blocks | GMM | 11.4% | 11.70 | 9.9% | 10.56 | 0.654 |

Backbone GMM detected 74 of 750 events at its fixed threshold, including 41 of 250 baby cries,
18 of 250 glass breaks, and 15 of 250 gunshots. Its median delay among detections was 0.88 s.
It detected 12/245 events at −6 dB, 28/246 at 0 dB, and 34/259 at +6 dB.

The strongest configuration still missed about 90% of annotated events at the chosen operating
point. HEAR KNN's background rate more than doubled from development to evaluation despite its fixed
threshold. The ranking here is specific to MN01, the tested feature sets and model settings, and
the official mixture splits.
