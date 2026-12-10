# Strix 3.5 glass-break spectral verification

Rule 4 is an experimental PC replay for glass break. It takes the current 2 s log-mel spectrogram and the glass score from the frozen Strix 3.5 INT8 backbone. The reference is the [locked three-rule policy](../strix_score_history/final_validation.md) with k-of-n, accumulation and early alert.

When those rules are silent for glass break, the verifier can add a glass alert at the end of the current window. It finds the dominant rise in the 2–7.8 kHz bands and measures its breadth, the high-to-mid energy ratio, subsequent bursts and high-band decay. A window with less than 120 ms of available tail after the onset abstains. A regularized linear verifier fits those cues on the development selection split. The replay reconstructs the spectrogram only for eligible windows and reuses the cached backbone outputs.

The main arm checks scores up to one logit below the profile's released primary threshold. The expanded arm also checks single peaks at or above that threshold if all three rules are silent for glass. The actual primary probabilities are 0.9451 at home and 0.9923 for the designated hospital-like profile. The score-only control runs the same two gates and uses the Strix glass logit as the confirmation score.

## Results

Each profile replays the same 54 glass events on held-out development mixtures. The split holds out event source clips from the verifier fit. The background checks use 13.58 h of SINS Test and 6.475 h of CochlScene Val after the existing review exclusions. Each cutoff was set on separate calibration audio, at the highest eligible confirmation score observed there. Alerts require a strict exceedance. The 98 real recordings reserved for final evaluation were kept out of this experiment.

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

## Reproduce

From the repository data root, with the original Strix 3.5 INT8 feature cache and source audio available, run the experiment with the repository's Python environment.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python research/benchmark_results/labelled_hazards/strix_glass_spectral_rule/experiment.py /tmp/strix_glass_rule4.json
```
