# Bubo MN05 block sweep at 2 s / 1 s

This study repeats the Tyto MN02 protocol on Bubo 3.5. It tests all 16 subsets of the exported INT8 readouts `b5`, `b11`, `b13` and `b15`. Their widths are 24, 56, 80 and 80 respectively. Every arm keeps the same 19 direct AudioSet logits and four crying-related logits, so the readouts range from 23 values with logits alone to 263 with all four blocks. The audio window is 2 s with a 1 s hop. [Tyto protocol](../mn02_block_sweep/README.md) · [Bubo feature layout](../../../../src/rsed/metadata/detectors/bubo_3.5/features.json)

## Result

**The four-block readout wins on the mixture selection rule for both sites together and for home alone.** Its overall score is 55.31%. The closest eligible smaller readout is `b13+b15` at 54.63%. The highest unconstrained score, 55.32% for `b11+b13+b15`, comes with more background alarms at hospital 1/day and home 2/day. Removing `b13` has the largest effect among the four single-block removals, a 2.35-point drop in mean mixture recall. The Tyto combination `b5+b11` scores 46.36% on Bubo and exceeds the control's background alarm count at all four points.

**The hospital mixture selection picks `b5+b11+b13`.** It raises mean hospital mixture recall from 54.38% to 56.10% and reduces the head input from 263 to 183 values. Its median background alarms are 3 and 6 at the two budgets, compared with 3 and 8 for all four. On real recordings it gains 16 and 7 hospital events. These changes are +4.53 percentage points at 1/day (paired 95% interval +1.96 to +7.44) and +1.98 at 2/day (−0.35 to +4.24). Adult crying accounts for 11 of the 16 net gains at 1/day. At home, the same subset drops from 56.24% to 53.03% mean mixture recall and catches 249 and 280 real events, alongside 253 and 269 for all four.

### Hospital operating points on real recordings

The operating-point comparisons below use the same 353 real events. The first background count is the median of five calibration draws, and the second is the count for the draw used in real replay.

| Readout | Nominal budget per hazard | Mixture recall @5 s | CochlScene Val alarms, median / replay draw | Real hits @5 s |
|---|---:|---:|---:|---:|
| All four | 1/day | 51.93% | 3 / 2 | 178/353 (50.4%) |
| `b5+b11+b13` | 1/day | 53.99% | 3 / 3 | 194/353 (55.0%) |
| `b11+b15` | 1/day | 50.02% | 3 / 3 | 207/353 (58.6%) |
| All four | 2/day | 56.84% | 8 / 8 | 207/353 (58.6%) |
| `b5+b11+b13` | 2/day | 58.21% | 6 / 6 | 214/353 (60.6%) |
| `b11+b13` | 2/day | 56.96% | 8 / 8 | 228/353 (64.6%) |

Among the readouts within the hospital median alarm limit for each point, `b11+b15` catches the most real events at 1/day. That gain of 29 events comes with one extra background alarm in the replay draw and 1.91 points less mixture recall. At 2/day, `b11+b13` catches the most real events. Its gain of 21 events has a paired interval of +2.76 to +10.32 percentage points. Baby crying improves from 41/56 to 51/56 and adult crying from 20/63 to 29/63.

At home, `b11+b13` at 2/day catches 269 real events with 3 SINS alarms, compared with 253 events and 4 alarms for all-four Bubo at 1/day. Mixture recall is 53.32% and 54.46% respectively. The change of +4.53 points on real recordings has a paired interval of +1.54 to +7.95. The comparisons identified by real replay are exploratory and use intervals unadjusted for the number of readouts.

### All readouts

The recall score weights the two sites and two budgets equally. Each real column lists detections at 1/day and 2/day. The full data includes the five hospital draws, per-hazard counts, and paired intervals for the dataset-selected readouts. [Full results](results.json)

| Blocks | Head inputs | Mean mixture recall @5 s | Meets all background alarm limits | Real hospital @5 s | Real home @5 s |
|---|---:|---:|:---:|---:|---:|
| `b11+b13+b15` | 239 | 55.32% | No | 187 / 209 | 249 / 262 |
| `b5+b11+b13+b15` | 263 | 55.31% | Yes | 178 / 207 | 253 / 269 |
| `b13+b15` | 183 | 54.63% | Yes | 190 / 217 | 233 / 247 |
| `b5+b11+b13` | 183 | 54.57% | Yes | 194 / 214 | 249 / 280 |
| `b5+b13+b15` | 207 | 53.50% | Yes | 184 / 213 | 248 / 259 |
| `b11+b13` | 159 | 53.15% | No | 211 / 228 | 253 / 269 |
| `b5+b11+b15` | 183 | 52.97% | No | 189 / 218 | 242 / 262 |
| `b11+b15` | 159 | 52.76% | No | 207 / 213 | 234 / 249 |
| `b5+b13` | 127 | 51.97% | No | 201 / 219 | 235 / 267 |
| `b13` | 103 | 51.70% | No | 198 / 219 | 234 / 249 |
| `b5+b15` | 127 | 50.33% | No | 190 / 223 | 236 / 254 |
| `b15` | 103 | 50.06% | No | 188 / 207 | 214 / 236 |
| `b5+b11` | 103 | 46.36% | No | 195 / 206 | 228 / 252 |
| `b11` | 79 | 45.59% | No | 203 / 219 | 234 / 255 |
| `b5` | 47 | 37.34% | No | 189 / 200 | 200 / 215 |
| Logits only | 23 | 28.90% | No | 140 / 165 | 164 / 174 |

## Protocol

- **Training.** The sweep refits the main, baby-cry and adult-cry heads for every subset, using the same INT8 windows, optimizer, weight-decay rules and train/holdout split. The all-four refit is the control. The separate `shipped` arm uses the released final heads, the corresponding held-out heads and the release's frozen thresholds for the 1/day real replay.
- **Calibration.** Each arm uses the standard k-of-n, fallback, relabelling and site calibration at nominal budgets of 1 and 2 false alarms per day per hazard. The home evaluation uses 2,275 SINS test mixture events and 13.58 hours of SINS test background. The hospital evaluation uses 1,700 held-out mixture events and 6.475 hours of reviewed CochlScene Val background, with five standard calibration draws.
- **Selection.** The primary score is mean class-aware mixture recall within 5 s, with equal weight per site and budget. An eligible subset must have at most as many observed background alarm episodes as the all-four refit at every corresponding point. The hospital constraint uses the median of the five draws. Site-only rankings use the same rule within that site. Ties favour fewer observed alarms and then fewer feature values.
- **Real replay.** The 98 committed labelled recordings contain 353 events. Both site configurations replay the same audio. Hospital replay uses the designated calibration draw. The standard metric accepts the alarm/siren and scream/adult-cry class swap when the labelled class also scores at least 0.9. The data includes strict-label and any-hazard recall, plus paired 95% intervals from resampling whole recordings 3,000 times. Real replay is a retrospective measure outside the dataset selection rule.
- **Scope.** The sweep changes the inputs to the heads while reusing the Bubo 3.5 feature graph and cached outputs. Feature width measures the size of the head input. Measuring device latency would require exporting and benchmarking each candidate.

The all-four refit reproduced the shipped recall and alarm counts at all four operating points, including the per-event real recall decisions. The adult-cry head's held-out average precision differed by about 0.00000006. The INT8 cache was byte-identical to TFLite Micro on 372 sampled windows across all ten parts, and the real recording caches matched the shipped feature graph hash. The build and real-life tests passed 17 cases with three optional full-freeze cases skipped.

## Reproduce

Use the Bubo 3.5 feature caches, SINS and CochlScene manifests, crying mixtures, the released head build artifacts and the cached Bubo features for the real recordings. Run from the repo root with two independent one-thread workers.

```bash
export PYTHONPATH=src CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MALLOC_ARENA_MAX=2
.venv/bin/python research/benchmark_results/labelled_hazards/mn02_block_sweep/experiment.py --model bubo_3.5 --workers 2
```

The runner stores each arm atomically in `results/mn05_block_sweep/arms/` and writes a combined summary after the sweep.
