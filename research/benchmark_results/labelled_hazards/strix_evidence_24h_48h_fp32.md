# MN02 and MN04 Strix on SINS with accumulated evidence and a second calibration day

**MN04 Strix performed best with the existing 24-hour N-shots rule.** At 24 hours, accumulation detected seven additional mid-level sirens (80 vs 73 out of 94), but missed ten additional alarms and thirteen additional baby cries. The second day alone reduced mid-level recall by 3.5 percentage points with the same two false alarms.

**MN02 Strix benefited most from combining the two changes.** Mid-level siren detections rose from 18 to 53 out of 94, and median delay on detected mid-level sirens fell from 2.82 to 2.48 seconds. Mid-level baby cries fell from 14 to 10 out of 80. Overall false alarms stayed at one. Extending calibration alone produced seven false alarms, six from the alarm detector. A second day can lower a threshold because the equal per-hazard budget allows two calibration episodes over 48 hours and one over 24 hours.

## Paired evaluation

Both fp32 models used the same SINS Node1 recordings. The first 1,440 and 2,880 minute files begin January 30 at 04:38 and provide 23.97 and 47.94 hours of measured audio. Every configuration was tested on the same event mixtures and 13.58 hours of background sampled on February 2–5, after both calibration periods. The calibration target was 0.5 system false alarms/hour, divided equally among nine hazards. Fire contributes false alarms only. The near band includes +20/+30 dB and the mid band includes +6/+10 dB plus the existing +12 dB scream level.

The fixed accumulation rule adds the current hazard probability to 0.7 times the previous window’s probability and 0.49 times the probability two windows ago. It runs once per second for alarm, baby cry and siren and resets at clip boundaries. Every other hazard keeps its original Strix rule. Each trial calibrates its own thresholds on background. The event-matching interval for each hazard is identical across rules. Delay is measured from event onset to the end of the first qualifying alert window. The within-three-seconds column includes misses in its denominator, whereas median delay covers detected events only.

| Backbone | Calibration (h) | Rule | Near | Mid | 0 dB | False alarms | FA/h |
|---|---:|---|---:|---:|---:|---:|---:|
| MN02 | 24 | N-shots | 49.2% | 10.2% | 1.7% | 1 | 0.07 |
| MN02 | 24 | accumulation | 50.9% | 13.5% | 5.4% | 2 | 0.15 |
| MN02 | 48 | N-shots | 52.0% | 13.3% | 2.8% | 7 | 0.52 |
| MN02 | 48 | accumulation | 52.7% | 14.1% | 5.6% | 1 | 0.07 |
| MN04 | 24 | N-shots | 74.8% | 38.1% | 14.4% | 2 | 0.15 |
| MN04 | 24 | accumulation | 73.6% | 36.5% | 14.4% | 3 | 0.22 |
| MN04 | 48 | N-shots | 72.9% | 34.6% | 11.6% | 2 | 0.15 |
| MN04 | 48 | accumulation | 70.8% | 32.2% | 9.6% | 2 | 0.15 |

## Mid-level results for sustained hazards

| Backbone | Calibration (h) | Rule | Hazard | Detected / events | Detected within 3 s | Median delay of hits (s) | False alarms |
|---|---:|---|---|---:|---:|---:|---:|
| MN02 | 24 | N-shots | alarm | 2/34 (5.9%) | 2.9% | 3.57 | 0 |
| MN02 | 24 | N-shots | baby_cry | 14/80 (17.5%) | 3.8% | 3.45 | 1 |
| MN02 | 24 | N-shots | siren | 18/94 (19.1%) | 11.7% | 2.82 | 0 |
| MN02 | 24 | accumulation | alarm | 6/34 (17.6%) | 11.8% | 2.28 | 1 |
| MN02 | 24 | accumulation | baby_cry | 16/80 (20.0%) | 10.0% | 3.00 | 1 |
| MN02 | 24 | accumulation | siren | 44/94 (46.8%) | 24.5% | 2.94 | 0 |
| MN02 | 48 | N-shots | alarm | 7/34 (20.6%) | 2.9% | 3.71 | 6 |
| MN02 | 48 | N-shots | baby_cry | 17/80 (21.2%) | 5.0% | 3.35 | 1 |
| MN02 | 48 | N-shots | siren | 37/94 (39.4%) | 27.7% | 2.55 | 0 |
| MN02 | 48 | accumulation | alarm | 6/34 (17.6%) | 11.8% | 2.28 | 1 |
| MN02 | 48 | accumulation | baby_cry | 10/80 (12.5%) | 3.8% | 3.10 | 0 |
| MN02 | 48 | accumulation | siren | 53/94 (56.4%) | 38.3% | 2.48 | 0 |
| MN04 | 24 | N-shots | alarm | 12/34 (35.3%) | 14.7% | 3.37 | 0 |
| MN04 | 24 | N-shots | baby_cry | 40/80 (50.0%) | 25.0% | 3.03 | 0 |
| MN04 | 24 | N-shots | siren | 73/94 (77.7%) | 59.6% | 2.05 | 0 |
| MN04 | 24 | accumulation | alarm | 2/34 (5.9%) | 0.0% | 8.28 | 0 |
| MN04 | 24 | accumulation | baby_cry | 27/80 (33.8%) | 15.0% | 3.35 | 0 |
| MN04 | 24 | accumulation | siren | 80/94 (85.1%) | 63.8% | 2.31 | 1 |
| MN04 | 48 | N-shots | alarm | 12/34 (35.3%) | 14.7% | 3.37 | 0 |
| MN04 | 48 | N-shots | baby_cry | 33/80 (41.2%) | 21.2% | 2.98 | 0 |
| MN04 | 48 | N-shots | siren | 69/94 (73.4%) | 55.3% | 2.40 | 0 |
| MN04 | 48 | accumulation | alarm | 7/34 (20.6%) | 8.8% | 6.74 | 0 |
| MN04 | 48 | accumulation | baby_cry | 20/80 (25.0%) | 8.8% | 3.37 | 0 |
| MN04 | 48 | accumulation | siren | 64/94 (68.1%) | 31.9% | 3.04 | 0 |

## Scope and reproduction

These results cover one home, one pair of successive calibration days and one prespecified accumulation rule. The small false-alarm counts make differences of one episode uncertain. Both 24-hour N-shots controls reproduce the published Strix near and mid recall and false-alarm counts.

Use the v6 fp32 caches and each backbone’s trained Strix head from the backbone comparison. To build the additional cache and generate both tables, run from the repository root:

```bash
.venv/bin/rsed hazards extract --taggers mn02 mn04 --backends fp32 --device cuda --checkpoint-dir checkpoints --cache-dir cache/v6 --window-seconds 2 --hop-seconds 1 --embeddings --workers 8 --batch-size 4 --max-rss-mb 6000 --conditions sins_8k --splits tune --kinds stream --sins-stride 1 --sins-first-hours 48 --cache-suffix _first48h
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 .venv/bin/python scripts/strix_site_experiment.py
```

## Supplementary check of independent triggers (MN04, 24 h)

The original experiment replaced the three sustained-hazard rules. This diagnostic keeps the frozen N-shots thresholds and independently detects episode starts on each branch before taking the union of matched event rows. The accumulated branch uses the same event-credit interval as the original rule. Background episodes follow the standard system metric (union of active windows, then count episode starts). Branch thresholds were held fixed without jointly optimizing the union.

| Mid-level hazard | N-shots only | Both | Accumulation only | Independent triggers combined |
|---|---:|---:|---:|---:|
| Alarm | 10 | 2 | 0 | 12/34 |
| Baby cry | 15 | 25 | 2 | 42/80 |
| Siren | 0 | 73 | 7 | 80/94 |

For alarm the original rule needs 3 of 4 scores at or above 0.06755. Accumulation requires one weighted sum at or above 0.65451. Reusing 0.06755 as a threshold on the accumulated scale would trigger 29 alarm episodes in the calibration background. On SINS mixture `sins/test/alarm/fsd50k/eval/182401/1`, the first three raw scores were 0.105, 0.139 and 0.265. The accumulated score peaked at 0.558 across the entire mixture. Only N-shots detected the event.

On the 23.97-hour calibration background, N-shots, replacement and combined yielded 9, 9 and 10 system episodes respectively. On the 13.58-hour test background the counts were 2, 3 and 3 (0.15, 0.22 and 0.22 per hour). This is a retrospective check on one home.
