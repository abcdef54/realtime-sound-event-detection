# Generation 1 model selections · 2026-11-28

The project owner selected one FP32 model per backbone after reviewing the SINS home benchmark. All three use the first 24 hours at the site to calibrate thresholds, with independent false-alarm budgets for the primary detector and the evidence accumulation branch.

| Selected model | Backbone | Inference parameters | Loud recall | Mid recall | 0 dB recall | False alarms in 13.58 h | FA/h | CPU median per window |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Micrathene 1 Refit | MN01 | 58,347 | 48.5% | 16.6% | 4.8% | 19 | 1.40 | 3.972 ms |
| Tyto 1 Refit | MN02 | 194,227 | 62.9% | 21.8% | 5.9% | 5 | 0.37 | 4.420 ms |
| Strix 1 Folded | MN04 | 725,110 | 77.5% | 41.2% | 17.5% | 6 | 0.44 | 5.340 ms |

## Evidence behind the selections

- **Micrathene 1 Refit** had the highest loud recall among the tested MN01 variants. Compared with MN01 Folded, it gained 2.5 percentage points of loud recall, lost 0.3 points of mid recall and produced two more false alarms.
- **Tyto 1 Refit** gained 2.8 points of loud recall and 1.5 points of mid recall over MN02 Folded, with five false alarms versus three. Both detected 5.9% of events at 0 dB.
- **Strix 1 Folded** matched every event decision and every per-hazard background window decision of the original MN04 detector on the test set. Folding removed 264,969 inference parameters.

The evaluation used 2 s windows and a 1 s hop. Loud recall pools +20/+30 dB mixtures. Mid recall pools +6/+10 dB mixtures and +12 dB for scream. Fire contributes to the false-alarm count and is reported separately for recall. CPU timing covers waveform to logits on one i7-12700H thread. ESP32-S3 latency remains unmeasured. [Detection benchmark and per-hazard results](strix_compact_24h_with_mn01.md) · [Latency benchmark](strix_compact_latency_with_mn01.md)

## Reproducing the selected variants

| Model | Head weights | Detector configuration |
|---|---|---|
| Micrathene 1 Refit | [MN01 refitted head](strix_compact_heads/mn01.npz) | [MN01 original class map and temporal rules](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_1_mn01_fp32_site24h.json) |
| Tyto 1 Refit | [MN02 refitted head](strix_compact_heads/mn02.npz) | [MN02 entry in the 24h configuration](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json) |
| Strix 1 Folded | [MN04 linear head used to derive the folded weights](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_head_blocks_logits_w2s.npz) | [MN04 entry in the 24h configuration](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json) |

Use commit `17d6303` for the commands in this section. With the project checkpoints and feature caches, run `.venv/bin/python scripts/strix_compact_benchmark.py --include-mn01`. For Refit, the benchmark uses the stored reduced head and recalibrates both thresholds for glass break, scream and fire on the first SINS day. For Folded, it combines the MN04 checkpoint's final classifier weights with the original linear head and uses the original thresholds. [Benchmark implementation](https://github.com/abcdef54/realtime-sound-event-detection/blob/17d630361be0a8eb318ab7c74e1e8564ebd55a0b/scripts/strix_compact_benchmark.py)

The benchmark at commit `17d6303` records the original, sliced, refitted and folded comparisons. Earlier generations and calibration experiments are also available as research references. [Baseline and supervised heads](embedding_heads_v6_fp32.md) · [24h and 48h calibration](strix_evidence_24h_48h_fp32.md) · [48h fallback experiment](strix_sins_fallback_48h.md)
