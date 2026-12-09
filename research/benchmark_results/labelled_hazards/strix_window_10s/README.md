# Strix window length at 2 s and 10 s

The two FP32 arms use the same MN04 AudioSet checkpoint and the Strix 3.5 feature layout and heads. The control uses 2 s audio windows and a 1 s hop. The long-window arm uses 10 s and a 2.5 s hop, the defaults in the upstream windowed inference CLI. The log-mel front end uses 128 mel bands, a 25 ms STFT window and a 10 ms frame hop in both arms. [EfficientAT windowed inference](https://github.com/fschmid56/EfficientAT/blob/main/windowed_inference.py)

## Results

| Audio window / hop | Class-aware ≤5 s | Class-aware ≤10 s | Class-aware any delay | Median delay of class-aware hits | SINS false alarms |
|---|---:|---:|---:|---:|---:|
| 2 s / 1 s | 261/353 (73.9%) | 275/353 (77.9%) | 281/353 (79.6%) | 2.00 s | 5 (0.37/h) |
| 10 s / 2.5 s | 182/353 (51.6%) | 223/353 (63.2%) | 250/353 (70.8%) | 2.20 s | 9 (0.66/h) |

Class-agnostic recall

| Audio window / hop | ≤5 s | ≤10 s | Any delay |
|---|---:|---:|---:|
| 2 s / 1 s | 281/353 (79.6%) | 295/353 (83.6%) | 300/353 (85.0%) |
| 10 s / 2.5 s | 219/353 (62.0%) | 274/353 (77.6%) | 303/353 (85.8%) |

Paired recall differences for 10 s minus 2 s in percentage points. The 95% intervals resample the 98 recordings with replacement (10,000 draws, seed 42).

| Class-aware metric | Difference | 95% interval |
|---|---:|---:|
| ≤5 s | -22.4 | -33.7 to -13.5 |
| ≤10 s | -14.7 | -22.9 to -9.0 |
| Any delay | -8.8 | -15.4 to -3.7 |

Class-aware recall by hazard

| Hazard | Events | 2 s ≤5 s | 10 s ≤5 s | 2 s any delay | 10 s any delay |
|---|---:|---:|---:|---:|---:|
| adult_cry | 63 | 49 | 38 | 55 | 55 |
| alarm | 6 | 5 | 2 | 6 | 5 |
| baby_cry | 56 | 52 | 30 | 53 | 49 |
| dog_bark | 52 | 46 | 46 | 49 | 48 |
| explosion | 66 | 52 | 56 | 58 | 64 |
| glass_break | 44 | 10 | 0 | 10 | 2 |
| scream | 50 | 32 | 5 | 34 | 15 |
| siren | 16 | 15 | 5 | 16 | 12 |

The long arm raised an alert of some class for 303 events, close to 300 for the control. It identified the correct class for 250 events, down from 281, and had nine false-alarm episodes on SINS, up from five. The largest losses in class-aware recall without a delay limit were scream (34 → 15) and glass break (10 → 2). Explosion improved (58 → 64). This compares the two window and hop settings as complete configurations at the same calibration budget.

## Protocol

- Fit the three heads separately with the Strix 3.5 training code and the same event mixture manifests. Take a fixed sample of 12,000 CochlScene Train background clips and use every window of those clips in both arms. The number of training windows per clip follows each arm's geometry. Labels use the actual audio window and the existing 0.2 s minimum overlap. The fit for adult crying selects weight decay on the existing held-out split.
- Calibrate both arms separately on the first 24 h of SINS home audio with the Strix 3.5 false-alarm budget of 0.0625 episodes per hour per hazard for each of the primary and fallback rules. Use its existing k-of-n rules, fallback and relabelling thresholds. Rules and adult-cry context are defined in windows, so their duration in seconds changes with the hop.
- Measure false-alarm episodes on the same 13.6 h of SINS test background. Score class-aware and class-agnostic recall on the same 98 labelled real-life recordings from the `4de640d` label snapshot, with alerts timed at the end of a window. Real-life playback follows the hop grid and zero-pads the final window when needed. Clips shorter than the window get one padded window.
- The real-life and continuous SINS background runs exercise multi-window rules. The 10 s isolated CochlScene mixtures contribute to training. They have one window in the long arm. The earlier 2–5 s screen used an older head recipe and a different label snapshot. Its adult-cry labels used a 2 s overlap window in the 4 s and 5 s arms too. [Earlier report](../window_length_screen/README.md) · [Earlier label helper](https://github.com/abcdef54/realtime-sound-event-detection/blob/0c19904/scripts/adult_cry_head.py#L222) · [Call in the earlier screen](https://github.com/abcdef54/realtime-sound-event-detection/blob/0c19904/scripts/window_length_screen.py#L163)
- This is a PC FP32 comparison. The study stores features in float16 and fits the heads in float32, as in the preceding FP32 screens. The 2 s arm reuses matching FP32 dataset features where available.

Of the 353 labelled events, 77 begin before the fifth second of their recording. The first 10 s window ends after the 5 s deadline for these events. The maximum possible recall at 5 s from the window grid alone is therefore 276/353 (78.2%) for the long-window arm.

## Run

From the repository root with the prepared recordings, benchmark manifests, datasets and EfficientAT checkpoint in place.

```bash
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2 \
  PYTHONPATH=src .venv/bin/python \
  research/benchmark_results/labelled_hazards/strix_window_10s/experiment.py
```

Feature tables are cached under `results/strix_window_study/`. The script writes aggregate, per-hazard and per-recording results to [results.json](results.json).
