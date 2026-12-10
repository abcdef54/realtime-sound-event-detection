# Strix 3.5 tests of three auxiliary alert rules

The comparator is the [locked three-rule PC replay](../strix_score_history/final_validation.md). The experiment adds each candidate separately, combines rules 5–7 with a logical OR, and also runs that combination alongside rule 4. The decisions operate on 2 s windows with a 1 s hop and use only values available at the end of the current window.

- **Rule 5, a single high glass score with spectral confirmation.** A current glass score at or above the site's primary threshold is eligible while the baseline glass rules are silent. The verifier and cutoff come from the [expanded spectral arm](../strix_glass_spectral_rule/README.md). This isolates the upper band. Rule 4 in the combined arm uses its original below-primary cutoff. Each can fire without waiting for a later drop.
- **Rule 6, rising score.** The class logit must rise by at least one from the previous decision with both baseline decisions silent for that class. The statistic is the current logit plus half the rise, capped at a bonus of two. For glass it additionally requires eligibility in the expanded spectral gate and adds the frozen spectral verifier score. The other seven classes use the rise statistic directly. A rise-only control scores glass with the same formula used for the other classes.
- **Rule 7, intermittent evidence.** Test two scores separated by one to three intervening windows. The lowest intervening score must be at least one logit below both endpoints. Score the weaker endpoint and subtract 0.3 per additional gap window. Use the largest eligible pair score for each class. A recording boundary or a baseline alert for the class clears the pair history.

Rule 6 and rule 7 thresholds are the maximum finite candidate score on the site's calibration stream for each class. Each candidate must strictly exceed its threshold. Both score formulas were specified before running evaluation. The calibration stage reads 23.97 h of SINS or 23.85 h of the designated CochlScene Train draw and verifies zero additional active windows. The evaluation stage reads the [saved cutoffs](cutoffs.json) and verifies their baseline and spectral configuration hashes.

The mixture metric uses the first exact-class firing window ending within five seconds of onset under the existing overlap and lag convention. Real recordings use the repository's class-aware matching. Background counts are combined episodes across all classes. CochlScene Val uses the reviewed exclusions. CochlScene Test background reports episodes on an unreviewed stream. A paired earlier detection counts an event detected within five seconds by both policies.

## Results

The real columns count detections within five seconds across the same 353 events on 98 recordings. Earlier counts refer to previously timely real events. SINS and CochlScene Test mixtures contain 2,275 and 2,185 events. The three background columns cover 13.58, 6.475 and 6.61 hours respectively.

| Add-on | Real home | Earlier home | Real hospital-like | Earlier hospital-like | SINS mix | CochlScene Test mix | SINS episodes | CochlScene Val episodes | CochlScene Test episodes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 267 | 0 | 227 | 0 | 1148 | 1347 | 5 | 8 | 10 |
| 4 | 267 | 0 | 228 | 0 | 1148 | 1347 | 5 | 11 | 11 |
| 5 | 267 | 0 | 227 | 0 | 1148 | 1347 | 5 | 9 | 10 |
| 6 | 267 | 21 | 234 | 17 | 1158 | 1369 | 5 | 12 | 14 |
| 7 | 275 | 7 | 234 | 12 | 1160 | 1354 | 9 | 10 | 13 |
| 567 | 275 | 28 | 240 | 27 | 1169 | 1375 | 9 | 14 | 17 |
| 4567 | 275 | 28 | 240 | 27 | 1169 | 1375 | 9 | 16 | 17 |
| rise_only | 267 | 22 | 233 | 17 | 1158 | 1371 | 5 | 10 | 13 |

Rule 5 alone gained zero timely real events. Rule 6 at home advanced 21 already timely real events at the same observed SINS episode count. Rule 7 gained eight timely home events, including four glass breaks, two screams and two adult cries. SINS background episodes increased from five to nine. On the hospital-like profile, rules 6 and 7 each gained seven timely real events, with one gain in common. Together with rule 5 they gained thirteen, including five baby cries, three explosions, two glass breaks, two screams and one adult cry. The combination raised CochlScene Test background episodes from ten to seventeen. The extra below-primary rule 4 added two more reviewed Val episodes to the combination and no additional timely real events.

At 0 dB the baseline and combined 5–7 policies scored 40 and 40 of 372 home mixtures, and 82 and 87 of 354 hospital-like mixtures. Rule 7 alone gained zero timely events on the separate 410-event development check at either site. At equal observed background episode counts, retuning the three-rule baseline gave higher total recall than the combined policy. The [matched comparison](matched.md) reports all eight classes for each candidate and the baseline selected at its budget. The [evaluation data](evaluation.json) include per-class results, earlier detections, level-specific mixture counts and changed real events.

## Reproduction

From the repository data root with the prepared Strix INT8 cache, recordings and source audio available, run with the project Python environment.

```bash
study=research/benchmark_results/labelled_hazards/strix_rules_567
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$study/replay.py" calibrate /tmp/strix-rules-567
python "$study/replay.py" evaluate /tmp/strix-rules-567
```
