# Strix 3.5 glass-break spectral verification

Rule 4 is an experimental PC replay for glass break. It takes the current 2 s log-mel spectrogram and the glass score from the frozen Strix 3.5 INT8 backbone. The reference is the [locked three-rule policy](../strix_score_history/final_validation.md) with k-of-n, accumulation and early alert.

When those rules are silent for glass break, the verifier can add a glass alert at the end of the current window. It finds the dominant rise in the 2–7.8 kHz bands and measures its breadth, the high-to-mid energy ratio, subsequent bursts and high-band decay. A window with less than 120 ms of available tail after the onset abstains. A regularized linear verifier fits those cues on the development selection split. The replay reconstructs the spectrogram only for eligible windows and reuses the cached backbone outputs.

The main arm checks scores up to one logit below the profile's released primary threshold. The expanded arm also checks single peaks at or above that threshold if all three rules are silent for glass. The actual primary probabilities are 0.9451 at home and 0.9923 for the designated hospital-like profile. The score-only control runs the same two gates and uses the Strix glass logit as the confirmation score.

## Development check

Each profile replays the same 54 glass events on held-out development mixtures. The split holds out event source clips from the verifier fit. The background checks use 13.58 h of SINS Test and 6.475 h of CochlScene Val after the existing review exclusions. Each cutoff was set on separate calibration audio, at the highest eligible confirmation score observed there. Alerts require a strict exceedance. The fit and cutoff selection used only development mixtures and calibration audio.

| Policy | Home glass hits within 5 s | Home background episodes | Hospital-like glass hits within 5 s | Hospital-like background episodes |
|---|---:|---:|---:|---:|
| Locked three-rule baseline | 51/54 | 5 | 41/54 | 8 |
| Spectral, below primary | 51/54 | 5 | 41/54 | 11 |
| Spectral, expanded gate | 51/54 | 5 | 41/54 | 10 |
| Score only, below primary | 52/54 | 6 | 41/54 | 10 |
| Score only, expanded gate | 51/54 | 5 | 41/54 | 9 |

The spectral arms recovered zero misses and accelerated zero events within five seconds in both profiles. The two hospital-like increases consist of three and two new standalone episodes, respectively. Those new windows would need listening review to establish whether they contain real glass break. The below-primary score-only control recovered one 0 dB event at home and added one standalone background episode. The expanded score-only control advanced 16 already-detected home mixture events while keeping the observed five background episodes.

Replaying every eligible window with a usable tail gives an upper bound of two recoverable misses at home for either gate. For the hospital-like profile the bound rises from three below the primary threshold to six with the expanded gate. The verifier accepted none of those opportunities at its calibrated cutoff. The bound ignores background errors and measures the opportunities the gate leaves open.

The fit used 53 glass and 118 negative windows at home, and 45 glass and 18 negative windows for the hospital-like profile. Negatives come from mixtures labelled for other hazards. The [results](results.json) record scores by event-to-background level, fit coefficients, cutoffs and background counts. This test leaves rule 4 as a research replay.

## Frozen evaluation on real recordings and CochlScene Test

The evaluation reuses the coefficients and cutoffs recorded in `results.json`. It checks that the three-rule replay reproduces the previously recorded counts. Both profiles use the same 98 real recordings with 353 labelled events, including 44 glass breaks. CochlScene Test uses the designated hospital-like profile. Its mixture set contains 465 glass events among 2,185 events and its background stream covers 6.61 h.

| Policy | Real glass in 5 s, home | Real glass in 5 s, hospital-like | CochlScene Test glass in 5 s | CochlScene Test all events in 5 s | CochlScene Test background episodes |
|---|---:|---:|---:|---:|---:|
| Locked three-rule baseline | 16/44 | 7/44 | 240/465 | 1,347/2,185 | 10 |
| Spectral, below primary | 16/44 | 8/44 | 240/465 | 1,347/2,185 | 11 |
| Spectral, expanded gate | 16/44 | 8/44 | 240/465 | 1,347/2,185 | 10 |
| Score only, below primary | 16/44 | 7/44 | 245/465 | 1,352/2,185 | 11 |
| Score only, expanded gate | 16/44 | 8/44 | 250/465 | 1,357/2,185 | 10 |

Both spectral arms add the same real detection at 3.0 s in the hospital-like profile. All glass events already detected by the baseline retain their original detection times. The spectral arms introduce zero unmatched new glass episodes on the 98 labelled recordings. The expanded score-only control adds a different real detection at 1.5 s. On CochlScene Test it adds ten glass detections and advances 23 already-detected glass events, with ten background episodes in total.

For real glass detected within five seconds, the median delay with either spectral arm was 2.10 s at home and 2.20 s for the hospital-like profile, equal to the baseline medians. The hospital-like mean is 2.33 s with the additional detection and 2.23 s on the seven baseline detections. The seven cases shared by both policies have identical delays. See [frozen results](frozen_evaluation.json) for the min and max, changed real events, and mixture counts by event-to-background level. The CochlScene Test background episodes are counts on the recorded background stream and were not individually reviewed for this evaluation.

## Reproduce

From the repository data root, with the original Strix 3.5 INT8 feature cache and source audio available, run the experiment with the repository's Python environment.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python research/benchmark_results/labelled_hazards/strix_glass_spectral_rule/develop.py /tmp/strix_glass_rule4.json
```

To run the frozen evaluation with the original recording cache and labels plus the CochlScene Test parts available, use the checked-in `results.json`.

```bash
python research/benchmark_results/labelled_hazards/strix_glass_spectral_rule/evaluate_frozen.py /tmp/strix_glass_rule4_frozen.json
```
