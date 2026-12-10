# Pretrained glass-break detectors versus Strix 3.5

The experiment compares glass detection using the released NXP Baby Crying/Glass Breaking model, the Zalmotek Edge Impulse glass-breaking project, and the Infineon DEEPCRAFT glass-break model. All candidates keep their pretrained weights. Strix uses its released feature graph and heads on the same recordings.

## Matched background alarms

Each cell gives hits within 5 s. The candidate rows use the single-window decision at no more than the Strix glass alarm count. The two test background limits are zero episodes at home and two in the hospital-like profile. [Full measurements](results.json)

| Model or readout | Real home | SINS mixtures | Real hospital | Held-out CochlScene mixtures |
|---|---:|---:|---:|---:|
| Strix 3.5 | 16/44 | 148/465 | 7/44 | 119/231 |
| NXP INT8 | 0/44 | 0/465 | 0/44 | 0/231 |
| Edge Impulse INT8 | 0/44 | 0/465 | 0/44 | 0/231 |
| Infineon, 20 bands | 34/44 | 2/465 | 0/44 | 0/231 |
| Infineon, first 20 of 30 bands | 2/44 | 1/465 | 0/44 | 0/231 |
| NXP, scores before output quantization | 0/44 | 0/465 | 5/44 | 4/231 |

The Infineon 20-band home gain comes entirely from one source video. It detects 29/37 there versus 11/37 for Strix. Both detect 5/7 on the remaining sources. That threshold yields 2,595 glass alarm episodes when transferred to the hospital-like background. The two possible filterbank interpretations also disagree sharply. These results support keeping Strix as the reference for both environments.

The two-of-three sensitivity check at the same observed alarm limits gives 31/44 on real home audio for Infineon with 20 bands and 3/44 on real hospital audio for NXP before output quantization. The other real recall counts are the same as in the table. Both NXP and Edge Impulse saturate their exported INT8 outputs on benign windows, so their lowest feasible thresholds can lie above their maximum representable score.

On SINS background, NXP reaches its maximum on 247 windows across 125 episodes. Edge Impulse reaches its maximum on 36,352 windows across 1,341 episodes. At the nominal calibration, both models yield zero hits at both sites. Infineon with 20 bands detects 35/44 real home events with three SINS alarm episodes and detects 0/44 real hospital events with one CochlScene Val episode in the device draw.

## Audio and decisions

- SINS home uses the first 24 hours for calibration, 13.58 hours of test background and 465 test glass mixtures. The hospital-like profile uses the five standard CochlScene Train draws, 6.475 hours of reviewed CochlScene Val background and 231 held-out glass mixtures. The test includes 44 labelled glass events in 98 real recordings.
- The runner uses the repository's original render, bandwidth and window tables. Each decision uses the highest glass score from native model patches contained in a 2 s window and emits decisions every 1 s, aligned with Strix. NXP and Edge Impulse use approximately 1 s of audio per patch and a 0.5 s patch hop. Infineon uses 60 spectral frames and a 0.1 s patch hop.
- The nominal comparison applies the Strix glass rule, 2-of-3 with 3-window evidence fallback, and calibrates both thresholds on the usual calibration streams. The matched comparison chooses a threshold on the separate background evaluation stream to stay within the observed Strix glass alarm count for that profile. It reports 1-of-1 and 2-of-3 as separate exploratory operating points. Event results are evaluated after selecting thresholds from background alone.
- The real replay uses the same 5 s detection deadline and 2 s tolerance after a labelled event ends. The mixture metric follows Strix's per-event episode onset convention. An alarm here is one contiguous glass alert episode. Scores on the mixture sets may include shared source audio. In particular, 15 SINS and 14 hospital mixtures contain a Freesound ID also listed in the public Infineon training manifest.

## Model artifacts

1. **NXP.** Extract the byte array `g_model` from `micro_speech_model_data.c` inside the [official NXP patch](https://github.com/nxp-imx-support/nxp-demo-experience-assets/tree/lf-6.12.3_1.0.0/patches). It is 11,368 bytes with SHA-256 `d050ea03150ee80f72bcef57495ccae2f6d88b4d7da9d15a8ebe5622216eb347`. The frontend implements the published per-frame FFT magnitude, per-band peak and normalization in NumPy. Fully silent FFT frames use −128. The `nxp_before_softmax` arm recomputes softmax from the dequantized INT8 input of that operation to preserve score distinctions lost at the exported output.
2. **Edge Impulse.** Use the INT8 WebAssembly deployment of [Zalmotek's public project](https://studio.edgeimpulse.com/public/139844/latest). The evaluated public browser launch ID is 145856 and deployment version is 2. Extract the two files named `edge-impulse-standalone.js` and `edge-impulse-standalone.wasm` from the archive's `node/` directory. The public deployment implements the vendor frontend and score readout. It reports 16,000 input samples at 16 kHz. The artifact size in the results includes the WebAssembly runtime.
3. **Infineon.** Convert [the published Keras model](https://github.com/Infineon/deepcraft-studio-accelerators/tree/main/GlassBreakDetection/Models/conv2d-medium-speed-1) to FP32 TFLite. The H5 mapping assigns glass to output 1. The serialized preprocessing lists 30 mel bands and the model consumes 20. The `infineon` arm builds a 20-band filterbank and the `infineon_crop20` arm reads the first 20 bands from the configured 30. Both results are exploratory. The distributed fixture reports a shorter duration and a different stride, so it could not establish numerical parity for this frontend.

All measurements are from PC replay using the published model files.

## Reproduce

Use the repository's prepared real recordings, source datasets, Strix feature caches and held-out heads. Run from the repo root. The Edge Impulse runner requires Node.js.

```bash
export PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
study=research/benchmark_results/labelled_hazards/pretrained_glass
.venv-export/bin/python "$study/score.py" nxp /path/to/nxp.tflite
.venv-export/bin/python "$study/score.py" nxp_before_softmax /path/to/nxp.tflite
.venv-export/bin/python "$study/score.py" edge_impulse /path/to/edge-impulse-standalone.js
.venv-export/bin/python "$study/score.py" infineon /path/to/infineon-fp32.tflite
.venv-export/bin/python "$study/score.py" infineon_crop20 /path/to/infineon-fp32.tflite
.venv-export/bin/python "$study/compare.py" --models nxp edge_impulse infineon infineon_crop20 nxp_before_softmax
```
