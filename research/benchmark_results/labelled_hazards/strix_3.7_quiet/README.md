# Strix 3.7 Quiet

Strix 3.7 Quiet is the **+2 AudioSet logit** candidate from the [quiet-profile study](../strix_adult_cry_logits/quiet.md). It runs MN04 INT8 on a two-second window with a one-second hop. The shared feature vector has 192 pooled values and 31 AudioSet logits. The two new logits are Speech (0) and Laughter (16), used by the adult-cry head. The bundle exposes the quiet profile as `home`. The hospital-like profile is available in Strix 3.6.

The adult-cry thresholds come from the **12 total / 1 adult-cry episode** calibration match on the first day of SINS. The stock thresholds and decision rules for the other hazards carry over from Strix 3.6. The FSD50K development clips on quiet SINS backgrounds rank the threshold candidates.

## Real recordings and quiet background

Both columns use the quiet (`home`) profile and each bundle’s shipping thresholds.

| Measure | Strix 3.6 (quiet) | Strix 3.7 Quiet |
|---|---:|---:|
| Real adult crying in five seconds | 39/63 | 47/63 |
| All real events in five seconds | 274/353 | 282/353 |
| SINS Test background episodes, 13.58 h | 7 (0.52/h) | 6 (0.44/h) |
| Additional SINS background episodes, 7.99 h | 1 (0.13/h) | 1 (0.13/h) |
| Inferred false episodes on the 98 real recordings | 84 (50.50/h) | 90 (54.11/h) |

The additional background sample is unreviewed. The real-recording false alarm rate uses the repository's event-overlap rule on 1.6634 h of audio.

The feature graph is **970,632 bytes**. The packaged graph matched the original quantized experimental features across all **5,909 windows** in the 98 real recordings. The packaged decisions reproduced the experiment, and C matched Python's primary decisions, alerts and onsets on those windows. [Verification results](verification.json)

## Use

```bash
rsed real-life run <recording-slug> --model strix_3.7_quiet
rsed real-life eval --model strix_3.7_quiet
rsed build c-header strix_3.7_quiet
```

The ESP32-S3 detector configuration is `strix_3_7_quiet`. Stage the bundle's `features_int8.tflite` with the corresponding header for a detect firmware build.

## Rebuild

Create the fitted heads with the [adult-cry study](../strix_adult_cry_logits/README.md). Run the following from the repository data root in the project export environment.

```bash
release=research/benchmark_results/labelled_hazards/strix_3.7_quiet
python "$release/package.py" build
python -m rsed build c-header strix_3.7_quiet
python "$release/package.py" verify
```
