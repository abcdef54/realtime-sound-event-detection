# Strix window length at 1 s, 2 s and 10 s

The three FP32 arms use the same MN04 AudioSet checkpoint and the Strix 3.5 feature layout and three-head recipe. The short-window arm uses 1 s audio windows and a 0.5 s hop. The control uses 2 s audio windows and a 1 s hop. The long-window arm uses 10 s and a 2.5 s hop, the defaults in the upstream windowed inference CLI. The log-mel front end uses 128 mel bands, a 25 ms STFT window and a 10 ms frame hop in every arm. [EfficientAT windowed inference](https://github.com/fschmid56/EfficientAT/blob/main/windowed_inference.py)

## Results

| Audio window / hop | Class-aware ≤5 s | Class-aware ≤10 s | Class-aware any delay | Median delay of class-aware hits | SINS false alarms |
|---|---:|---:|---:|---:|---:|
| 1 s / 0.5 s | 248/353 (70.3%) | 260/353 (73.7%) | 266/353 (75.4%) | 1.35 s | 6 (0.44/h) |
| 2 s / 1 s | 261/353 (73.9%) | 275/353 (77.9%) | 281/353 (79.6%) | 2.00 s | 5 (0.37/h) |
| 10 s / 2.5 s | 182/353 (51.6%) | 223/353 (63.2%) | 250/353 (70.8%) | 2.20 s | 9 (0.66/h) |

Class-agnostic recall

| Audio window / hop | ≤5 s | ≤10 s | Any delay |
|---|---:|---:|---:|
| 1 s / 0.5 s | 277/353 (78.5%) | 284/353 (80.5%) | 290/353 (82.2%) |
| 2 s / 1 s | 281/353 (79.6%) | 295/353 (83.6%) | 300/353 (85.0%) |
| 10 s / 2.5 s | 219/353 (62.0%) | 274/353 (77.6%) | 303/353 (85.8%) |

Paired class-aware recall differences from the 2 s control, in percentage points. The 95% intervals resample the 98 recordings with replacement (10,000 draws, seed 42).

| Audio window / hop | Metric | Difference | 95% interval |
|---|---|---:|---:|
| 1 s / 0.5 s | ≤5 s | -3.7 | -9.6 to +2.3 |
| 1 s / 0.5 s | ≤10 s | -4.2 | -9.7 to +1.6 |
| 1 s / 0.5 s | Any delay | -4.2 | -10.3 to +1.9 |
| 10 s / 2.5 s | ≤5 s | -22.4 | -33.7 to -13.5 |
| 10 s / 2.5 s | ≤10 s | -14.7 | -22.9 to -9.0 |
| 10 s / 2.5 s | Any delay | -8.8 | -15.4 to -3.7 |

Class-aware recall by hazard. Each cell shows the number of events detected within 5 s and at any delay.

| Hazard | Events | 1 s ≤5 s / any | 2 s ≤5 s / any | 10 s ≤5 s / any |
|---|---:|---:|---:|---:|
| adult_cry | 63 | 50 / 54 | 49 / 55 | 38 / 55 |
| alarm | 6 | 5 / 6 | 5 / 6 | 2 / 5 |
| baby_cry | 56 | 52 / 53 | 52 / 53 | 30 / 49 |
| dog_bark | 52 | 48 / 50 | 46 / 49 | 46 / 48 |
| explosion | 66 | 36 / 41 | 52 / 58 | 56 / 64 |
| glass_break | 44 | 7 / 7 | 10 / 10 | 0 / 2 |
| scream | 50 | 35 / 39 | 32 / 34 | 5 / 15 |
| siren | 16 | 15 / 16 | 15 / 16 | 5 / 12 |

The 1 s arm had a 1.35 s median delay among its class-aware hits, compared with 2.00 s among the control's hits. Its class-aware recall within 5 s was 3.7 percentage points lower, with a paired interval spanning zero. Within 5 s, explosion detections went from 52 to 36 and scream detections went from 32 to 35. On the same SINS test background the arms raised six and five false-alarm episodes, respectively.

The 10 s arm raised an alert of some class for 303 events, compared with 300 for the control. It had 250 class-aware hits and nine false alarms on SINS. Its largest class-aware recall losses at any delay were scream (34 → 15) and glass break (10 → 2). Explosion improved (58 → 64).

## Protocol

- Fit the three heads separately with the Strix 3.5 training code and the same event mixture manifests. Take a fixed sample of 12,000 CochlScene Train background clips and use every window of those clips in every arm. The number of training windows per clip follows each arm's geometry. Labels use the actual audio window and the existing 0.2 s minimum overlap. The fit for adult crying selects weight decay on the existing held-out split.
- Calibrate each arm separately on the first 24 h of SINS home audio with the Strix 3.5 false-alarm budget of 0.0625 episodes per hour per hazard for each of the primary and fallback rules. Use its existing k-of-n rules, fallback and relabelling thresholds. Rules and adult-cry context are defined in windows, so their duration in seconds changes with the hop.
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

To rerun the 1 s arm separately, pass `--arm w1_h0p5 --out results/strix_window_study/w1_h0p5_results.json` to keep the combined results file available.
