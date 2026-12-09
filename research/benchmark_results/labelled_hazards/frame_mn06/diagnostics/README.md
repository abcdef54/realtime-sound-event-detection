# Why the larger models can trail Strix 3.5

EfficientAT's published AudioSet mAP increases from 43.2 for MN04 to 44.3 for MN05. This is an average over the AudioSet tagging task. The project measures eight hazards in overlapping 2 s windows, with confirmed alert episodes and thresholds calibrated for roughly one or two false alarms per day per hazard. The tested `frame_mn06_strong_1.pt` checkpoint is a separate frame-level model with different strides, AudioSet Strong training and a native 16 kHz front end. Its upstream inference uses 10 s chunks. Width, pretraining and the downstream representation vary in this comparison. [EfficientAT results](https://github.com/fschmid56/EfficientAT#pre-trained-models) · [PretrainedSED checkpoints](https://github.com/fschmid56/PretrainedSED/releases/tag/v0.0.1) · [PretrainedSED inference](https://github.com/fschmid56/PretrainedSED/blob/main/inference.py) · [Full project accuracy comparison](../README.md)

## MN05 and the hospital calibration tail

With the frozen hospital settings, Bubo recognised 178 of 353 real events within 5 s and Strix recognised 227. Screams and adult cries account for 43 of that 49-event net gap. A prior FP32 replay still put Bubo at 48.2% and Strix at 64.9%, compared with 50.4% and 64.3% in INT8. The study that trained the Bubo heads with an extra native Screaming output moved real hospital scream recall from 34% to 38%. [FP32 results](../../../bubo_real_life/results.csv) · [Screaming-output study](../../../bubo_real_life/screaming_output_int8.csv)

The four hospital-calibration clips identified in the earlier analysis were removed from the same calibration draw for each model. Each replay uses the original final heads and relabelling, the same 98 evaluation recordings and the same CochlScene Val background. Removing the clips let Bubo recognise 24 more events, recovering 49% of its gap to Strix. The Bubo scream and adult-cry counts rose from 17 to 25 and from 8 to 24 respectively. The recovered recall came with three additional background alarms. The counterfactual uses clips selected in the earlier diagnostic and estimates their influence on this particular draw. [Original diagnosis](https://github.com/abcdef54/realtime-sound-event-detection/commit/65559b73b5151bf5847d62620e5e27aba57fea4e) · [Replayed measurements](operating_point.json)

| Model | Real hits with frozen draw | After removal | Val alarm episodes before / after |
|---|---:|---:|---:|
| Tyto 3.5 | 144/353 | 150/353 | 8 / 8 |
| Strix 3.5 | 227/353 | 227/353 | 8 / 8 |
| Bubo 3.5 | 178/353 | 202/353 | 2 / 5 |
| frame_mn06 | 154/353 | 159/353 | 5 / 6 |

Before alert confirmation, the released Bubo scream score orders held-out events about as well as Strix against hospital Val clip peaks (ROC-AUC 0.990 versus 0.988). On real screams the order reverses (0.939 versus 0.978). For adult crying, 68.3% of real events beat the top 1% background cutoff with Bubo, versus 84.1% with Strix. The ranking diagnostic uses final heads for real audio and held-out heads for mixtures. The calibration intervention and ranking measurements indicate two sources of degradation for Bubo. It assigns high scores to some benign calibration clips, and the relative scores of real vocal events also change. [Score-ranking measurements](operating_point.json)

## MN06 and the choice of features

Identical linear probe recipes were fitted on 31,367 windows of the same mixtures and benign training audio, with the original held-out split. They were applied to 1,700 held-out mixture events and 353 real events. For each hazard and event, the score is the maximum of eligible 2 s windows in the first 5 s. Negatives are maximum scores from 600 reviewed hospital-like CochlScene Val clips. ROC-AUC measures ordering across those positives and negatives. The stricter diagnostic counts events scoring above the 99th-percentile background cutoff for each hazard. The latter cutoff serves the probe and has a different operating point from deployed alarms. The table averages the eight hazards equally. [Per-hazard probe scores](pooling.json)

| Frozen feature source and readout | Held-mixture recall at 1% background clips | Real recall at 1% background clips | Real ROC-AUC |
|---|---:|---:|---:|
| Tyto 3.5 | 66.9% | 49.8% | 0.9381 |
| Strix 3.5 | 74.6% | 70.7% | 0.9512 |
| Bubo 3.5 | 78.7% | 69.2% | 0.9546 |
| frame_mn06 final time mean | 67.0% | 60.1% | 0.9536 |
| frame_mn06 final time max | 65.3% | 61.5% | 0.9546 |
| frame_mn06 four block means | 73.4% | 65.5% | 0.9302 |

For frame_mn06, the time-mean and time-max variants each read the same final 50-by-576 activation. The four-block variant reads the mean of outputs from blocks 5, 11, 13 and 15, the block positions used by Strix. All three carry the same 23 native strong logits. The experiment exposes existing INT8 tensors in the same graph. The original mean readout matched every byte on all 56,466 dataset windows and 5,909 recording windows used here. A subset also matched TFLite Micro for the three readouts.

The final mean representation orders ordinary events and background well, with real macro ROC-AUC close to Strix. Event sensitivity drops more strongly near the high-scoring background tail. Switching to the four intermediate blocks raises real sensitivity at the diagnostic cutoff by 5.4 points and mixture sensitivity by 6.5 points, while real ROC-AUC falls. Time max produces a smaller and mixed change. The choices affect which sounds stand out from background and which classes benefit. The results isolate the readout within the same MN06 checkpoint. The probes estimate feature transfer at a fixed clip-level cutoff. The effect of these alternate readouts on the complete calibrated detector, and the separate effects of frontend bandwidth and pretraining data, remain unmeasured.

Under the actual hospital calibration, removing the four Bubo-sensitive clips recovers five hits for MN06. The remaining gap to Strix is 68 events. In the native MN06 pipeline the explosion/fireworks readout is one large contributor to the misses. Before applying the alert rules, 74.2% of real explosions/fireworks beat the top 1% of Val clip scores for MN06, versus 89.4% for Strix. Substituting the already fitted explosion and fireworks linear heads, and recalibrating them with the same rules, reduces real detections from 27 to 22 out of 66 at three explosion false alarms on Val. That result covers the specific head swap and its matched observed alarm count. [Score-ranking and head intervention](operating_point.json)

## Reproduce

Run from the repo root with the caches and staged model described in the [full accuracy study](../README.md#reproduce). The operating-point script also reads the released Tyto 3.5 bundle and its matching held-out head and feature caches.

```bash
scripts=research/benchmark_results/labelled_hazards/frame_mn06/diagnostics
export PYTHONPATH=src OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 MALLOC_ARENA_MAX=2
CUDA_VISIBLE_DEVICES= .venv/bin/python "$scripts/operating_point.py"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export RSED_INT8_DELEGATE="$PWD/build/host-int8/librsed_int8.so"
.venv-export/bin/python "$scripts/pooling.py" extract --workers 12
env OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/bin/python "$scripts/pooling.py" evaluate
```

The scripts use local caches and write results under `results/frame_mn06_diagnostics/`.
