# Strix 3.5 with 23 and 527 AudioSet logits

Both variants use the shipped MN04 INT8 backbone and the same 192 pooled block features. The 527-logit graph preserves every operation and output in the released feature model. A new INT8 pointwise convolution reads the classifier's shared 512-value INT8 hidden activation. Its filters and bias come from the other 504 rows of the original MN04 AudioSet classifier. Filters use symmetric per-channel quantization and all 504 output logits use scale 0.125 and zero point 64. The wide head inputs contain each AudioSet class exactly once. The original 23 values retain their individual output quantization.

Both variants refit the three Strix 3.5 heads on the same window tables, head architectures and regularization search. The experiment uses the released k-of-n and evidence-accumulation rules and the released relabelling. Explosion retains its released mapping from the four explosion and fireworks logits and receives the same inputs in both variants. The adult-cry head retains its two-window context. Its training validation selected weight decay 0.01 for 23 logits and 0 for 527 logits. TFLite Micro spot checks cover the expanded graph. Both variants read the same fresh outputs for their shared 23 logits and 192 block features, including on the 98 recordings. The cache audit records any differences against the old cached run. A fresh run of the stock graph checks every such window on the 98 recordings.

## Evaluation

Both variants use the designated home and hospital calibration recordings. The report includes the recipe's normal thresholds, an operating point matched on calibration audio, and points matched retrospectively on background streams. The latter give a direct comparison at the same observed burden. The hospital point matched on reviewed CochlScene Val can also be checked on CochlScene Test with the same thresholds.

The threshold sweep moves the primary, accumulation, or both thresholds around each variant's normal estimate. Its grid spans −1.5 to +1.5 logit units at 0.02 increments. The accumulation cutoff moves by three times the offset, in its summed log-odds units. It chooses the best macro recall on CochlScene Train development mixtures among settings with the requested episode count, with total development recall and the smallest absolute change as tie-breaks. The development examples come from the training corpus. Test event annotations play no role in choosing thresholds. Counts on unreviewed CochlScene Test measure alerts on background audio.

Event metrics use the 5-second detection deadline. Mixtures require the exact class. The 98 real recordings use the repository's class-aware matching, including its known label-pair handling. CochlScene Test mixtures have no adult-cry examples.

The PC experiment graph is 1,238,472 bytes, compared with 965,856 bytes for the production feature graph. The [results report](results.md) lists detection and background counts by hazard.

The [selected-logit experiment](selected.md) compares a separate glass or alarm output against the 23-logit base.

## Reproduction

Use the repository data root with the source datasets, checkpoints, stock Strix caches and real-life recording caches. The project export Python environment and optional exact INT8 delegate work with these scripts. The generated graph, feature cache and intermediate reports live under `results/strix_full_audioset`.

```bash
study=research/benchmark_results/labelled_hazards/strix_full_audioset
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$study/extract_features.py" export
python "$study/extract_features.py" datasets --workers 12
python "$study/extract_features.py" real --workers 8
python "$study/extract_features.py" parity
python "$study/compare.py" train 23
python "$study/compare.py" train 527
python "$study/compare.py" evaluate 23
python "$study/compare.py" evaluate 527
```
