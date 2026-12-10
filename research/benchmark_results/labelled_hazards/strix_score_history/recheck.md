# Step 2 recheck: causal history as an additional confirmation rule

The original run reproduced byte for byte, including its fits, thresholds and all 353 real event outcomes aggregated in the report. It changed the score passed to primary confirmation, evidence accumulation and relabelling at once, and fitted window labels while evaluating event recall. Its lower mixture recall is reproducible. A history rule running beside the released detector can recover timely detections. How much history adds over simply allowing a high current score is a separate comparison.

## Frozen comparisons

Each cell gives correct detections within five seconds on test mixtures, correct detections within five seconds on real recordings, and background alarm episodes. Home denominators are 2,275 mixtures and 353 real events, with 13.58 h of test background. The hospital-like denominators are 2,185 and 353 with 6.475 h of reviewed Val background. Both sites replay the same real recordings. Hospital numbers use the designated draw.

| Policy | Home: mixture / real / background | Hospital-like: mixture / real / background |
|---|---:|---:|
| Released | 1,142 / 267 / 5 | 1,330 / 227 / 8 |
| Original replacement with eight past scores | 1,051 / 276 / 6 | 1,180 / 230 / 7 |
| Additional current-score trigger, classes selected on development | 1,156 / 268 / 5 | 1,358 / 228 / 9 |
| Additional current-score trigger, same classes as history policy | 1,157 / 268 / 6 | 1,362 / 231 / 9 |
| Additional trigger with choice of current or historical evidence | 1,163 / 273 / 7 | 1,361 / 232 / 9 |

Relative to the release, the history policy gains six real events at home (five explosions, one scream) and five at the hospital-like site (four baby cries, one glass break). Respectively 42 and 29 previously detected events fire earlier, with a paired median change of zero seconds. A threshold above the largest score in an inactive calibration window admitted zero extra calibration windows, yet both profiles gained alarms on separate background. The five hospital draws all give nine Val alarms for the history policy, compared with eight released.

## Matched background counts

After observing excess test alarms with the frozen policy we evaluated the entire fixed clearance grid below, holding class choices and weights fixed. Clearance is added to each auxiliary threshold in logit units. This is a retrospective operating-point comparison. A new background recording and independent event sources are required to validate a chosen margin prospectively.

| Extra clearance | Home: mixture / real / alarms | Hospital-like: mixture / real / alarms |
|---|---:|---:|
| 0 | 1,163 / 273 / 7 | 1,361 / 232 / 9 |
| 0.5 | 1,150 / 270 / 6 | 1,347 / 230 / 8 |
| 1 | 1,148 / 270 / 5 | 1,339 / 228 / 8 |
| 2 | 1,144 / 270 / 5 | 1,331 / 227 / 8 |
| 4 | 1,142 / 267 / 5 | 1,330 / 227 / 8 |

At clearance 1 the matched-class **current-only** control also gives 5 and 8 background episodes. It catches **1,150 / 267** (mixtures / real) at home and **1,339 / 227** at the hospital-like site. History contributes +3 and +1 real hits compared with that control, alongside −2 and 0 mixture hits. Most of the mixture benefit over the release can be obtained by the simpler rule. Hospital Val counts at clearance 1 equal the release across all five draws.

| Test mixtures by event level | Home released | Home history, clearance 1 | Hospital-like released | Hospital-like history, clearance 1 |
|---|---:|---:|---:|---:|
| Loud (+20, +30 dB) | 699/886 | 702/886 | 701/850 | 705/850 |
| Mid (+6, +10, +12 dB) | 403/1,017 | 406/1,017 | 548/981 | 553/981 |
| Equal to background (0 dB) | 40/372 | 40/372 | 81/354 | 81/354 |

## Controls and limitations

- The additional trigger runs only when neither released rule fires for that class. Its output joins the primary stream. The released fallback history and the probabilities used for relabelling are preserved. Every released fired window is retained. New windows can change episode boundaries and increase alarms. Candidate evidence comprises the current logit alone, the original fitted two- and eight-window corrections, current logit plus half the rise from the previous eight-window mean, or an equal blend with the previous two-window mean. All features are causal and reset at recording boundaries.
- Per-class rule selection uses 511 development events and a CRC split by event-clip ID. It maximizes macro exact-class event recall within five seconds and uses total hits as a tie-breaker. On the complementary 410 events, exact-class hits are 282 → 289 at home and 212 → 213 at the hospital-like site. The matched-class current-only control gets 286 and 213. Earlier work has used the test sets and development data. The split is disjoint for this rule selection, and the pre-existing frozen heads can have seen development examples.
- The repo's mixture metric counts episode starts, while the real metric credits overlapping fired windows and permits two high-confidence class swaps. We also applied identical strict active-window matching to both. On mixtures the release and original eight-score totals are exactly the same under the two definitions. On real recordings the strict totals for release / original eight-score / auxiliary history at zero clearance are 260 / 268 / 266 at home and 217 / 220 / 222 at the hospital-like site.
- Only 2/2,275 home and 1/2,185 hospital-like mixture events have eight completed score windows before onset, compared with 241/353 real events. We prepended eight cached background scores from another recording in the same scene and scored only the original mixture windows. Three fixed seeds gave strict home hits of 1,135–1,136 released and 1,046–1,051 for the original eight-score replacement. Hospital-like counts were 1,320–1,322 and 1,196–1,199. The deficit persists when past evidence is available. This score-level diagnostic has a synthetic boundary and does not recreate a continuous microphone recording. [Warm-start counts](warm_start.json)
- All five draws, per-class decisions, per-level counts and margin controls are in the machine-readable results. The experiment uses PC replay. [Full results](audit_results.json)

## Reproduction

From the data-bearing repository root, use the same environment and caches as the parent experiment:

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/strix_score_history
python "$study/experiment.py" /tmp/strix-refit
cmp /tmp/strix-refit/results.json "$study/results.json"
python "$study/recheck.py" /tmp/strix-recheck
python "$study/warm_start.py" /tmp/strix-recheck
```
