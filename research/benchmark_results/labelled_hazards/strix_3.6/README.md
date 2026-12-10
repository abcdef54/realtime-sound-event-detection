# Strix 3.6 development and release

Strix 3.6 ships a single EfficientAT MN04 INT8 feature model and one set of head weights shared by the home and hospital-like profiles. Both profiles use the new glass-break head. Each site has its own thresholds and early-alert policy. The feature vector has 192 pooled block values and 29 AudioSet logits. The model processes a two-second window with a one-second hop.

## Development

1. **Rule experiments.** Early alert became a third decision path alongside k-of-n and evidence accumulation. In the locked replay it advanced ten real events by one second in each profile. Spectral verification and later score rules were also tested. At matched background episode counts, the retuned three-rule comparator beat rules 5–7 in total real-recording recall. [Early-alert evaluation](../strix_score_history/final_validation.md) · [Matched rule comparison](https://github.com/abcdef54/realtime-sound-event-detection/blob/54e5fc4/research/benchmark_results/labelled_hazards/strix_rules_567/matched.md)
2. **AudioSet features.** Expanding from 23 to 527 AudioSet logits improved glass recall and reduced overall real-event recall at matched Test background counts. The compact experiment retained the 23-logit base and retrained only the glass output. It selected Glass (441), Chink/clink (442), Breaking (470), Shatter (443), Dishes/pots/pans (364) and Cutlery/silverware (365). The separate Buzzer/Alarm experiment left each profile at five of six labelled real alarm detections. [Full-logit comparison](../strix_full_audioset/results.md) · [Selected-logit comparison](../strix_full_audioset/selected.md)
3. **Glass head with early alert.** At ten CochlScene Test background episodes including three glass episodes, the retuned three-rule 23-logit control detected 8 of 44 real glass events. The +4 head detected 14 and the +6 head detected 15. At five SINS Test background episodes, the three home results were 22, 15 and 18. These are diagnostic matched points. The bundle freezes a single +6 head with separate calibration thresholds for each site. [Three-rule selected-logit study](../strix_full_audioset/selected_early.md)

## Release policy and comparison

The glass early-alert branch uses the current logit at the hospital-like site and the previously fitted eight-window history correction at home. Both profiles select their glass thresholds using the shared +6 head, calibration audio and development mixtures. Home targets one glass episode within thirteen total episodes in 23.97 hours of SINS calibration. The hospital-like profile targets two glass episodes within fifteen total episodes in 23.85 hours of CochlScene Train. Test event labels play no role in release threshold selection. The counts below show how those thresholds transfer to the test data.

Both bundles replay the same 98 recordings with 353 labelled events. Hits use a five-second deadline. Each pair gives **Strix 3.5 → Strix 3.6**.

| Metric | Home, SINS | Hospital-like, CochlScene |
|---|---:|---:|
| All real events | 267 → 274 / 353 | 227 → 234 / 353 |
| Real glass events | 16 → 23 / 44 | 7 → 14 / 44 |
| All mixture events | 1,142 → 1,187 / 2,275 | 1,330 → 1,395 / 2,185 |
| Mixture glass events | 148 → 189 / 465 | 226 → 288 / 465 |
| Reviewed background episodes | 5 → 7 in 13.58 h | 8 → 8 in 6.475 h |
| Additional CochlScene Test background episodes | — | 10 → 10 in 6.61 h |

The unified release gains seven timely real glass detections per profile. The home gain comes with two additional SINS background episodes, both glass. The hospital-like profile gains seven detections at the same observed episode count on reviewed and Test background. The CochlScene Test episodes have no new individual listening verdicts.

### Results by hazard

The SINS mixtures include the adult-cry supplement. The CochlScene Test mixtures contain no adult-cry events.

| Hazard | Real home | Real hospital-like | SINS mixtures | CochlScene Test mixtures |
|---|---:|---:|---:|---:|
| explosion | 58 → 58 / 66 | 46 → 46 / 66 | 130 → 130 / 380 | 114 → 114 / 380 |
| glass_break | 16 → 23 / 44 | 7 → 14 / 44 | 148 → 189 / 465 | 226 → 288 / 465 |
| scream | 36 → 36 / 50 | 35 → 35 / 50 | 327 → 329 / 455 | 364 → 366 / 455 |
| alarm | 5 → 5 / 6 | 5 → 5 / 6 | 39 → 39 / 85 | 62 → 62 / 85 |
| baby_cry | 50 → 50 / 56 | 41 → 41 / 56 | 91 → 91 / 160 | 126 → 126 / 160 |
| siren | 15 → 15 / 16 | 15 → 15 / 16 | 153 → 153 / 235 | 179 → 179 / 235 |
| dog_bark | 48 → 48 / 52 | 45 → 45 / 52 | 227 → 229 / 405 | 259 → 260 / 405 |
| adult_cry | 39 → 39 / 63 | 33 → 33 / 63 | 27 → 27 / 90 | — |

## Verification and reproduction

The compact feature graph is 969,552 bytes, an increase of 3,696 bytes over 3.5. TFLite Micro and LiteRT matched the wide experiment graph for all original outputs and the six selected logits on 294 sampled windows spanning all 98 real recordings. Host C matched Python's alert, primary and onset decisions on all 5,909 windows from those recordings in both profiles. The ESP32-S3 detect firmware compiled with ESP-IDF 6.1 and the staged compact model. Hardware timing and microphone behavior remain unmeasured. The [complete results](results.json) include per-class latency and background counts.

Run the recording entry point with `rsed real-life run <recording> --model strix_3.6`. For the ESP32-S3 detector build, stage the 3.6 feature model and select `RSED_APP=detect` and `RSED_DETECTOR=strix_3_6`.

To regenerate the bundle, produce the exact INT8 caches and fitted heads from the [selected-logit setup](../strix_full_audioset/selected.md). Run these commands in the project's export environment from the repository data root.

```bash
study=research/benchmark_results/labelled_hazards
python "$study/strix_full_audioset/selected_early.py"
python "$study/strix_3.6/package.py"
python -m rsed build c-header strix_3.6
python "$study/strix_3.6/verify.py"
```
