# Strix 3.6 on the 286 retained glass review clips

The primary result is a clip screen. A glass alert anywhere in a positive clip
does **not** establish that the alert coincided with shattering. The separate
continuous replay below checks timing against the original DataSED intervals.
No thresholds or weights were fitted. Both profiles use the shipped bundle,
including its early alerts, fallback and relabelling. The hospital profile
here differs from the matched one-alarm/day setting of the earlier miss audit.

## Independent WAV replay

Each cell counts distinct clips with at least one final decision of the stated
kind. History resets between clips. All 134 drops, the Kaggle test set, curated
overlaps and disputed annotation were excluded. Three normal clips were cut
at the limit in the review note (20cf9968 and 3056405a at 10 s, 23c1e666 at 11 s).

| Selection | Hospital | Home |
|---|---:|---:|
| Glass alerts on positive clips, up to 2 s | 10/33 | 11/33 |
| Glass alerts on positive clips, over 2 through 5 s | 26/36 | 29/36 |
| Glass alerts on positive clips, over 5 s | 11/18 | 16/18 |
| Glass alerts on all positives | 47/87 | 56/87 |
| Glass alerts on hard negatives | 14/63 | 28/63 |
| Any alert on hard negatives | 17/63 | 31/63 |
| Glass alerts on normal clips | 6/136 | 29/136 |
| Any alert on normal clips | 15/136 | 43/136 |

Hard negatives are labelled against glass only. Other hazards on those clips
need independent verification. The 136 normal clips contain 33.46 minutes
selected from noisy Shatter tags. They cannot estimate daily false alarms in
an ordinary environment. A clip can trigger more than one class.

| Normal clips by decision | Hospital | Home |
|---|---:|---:|
| Glass break | 6 | 29 |
| Alarm | 5 | 1 |
| Scream | 3 | 4 |
| Explosion | 2 | 9 |
| Adult cry | 0 | 3 |
| Dog bark | 0 | 2 |
| Baby cry | 0 | 0 |
| Siren | 0 | 0 |

## Alignment and short clips

The file replay uses the repository's standard two-second windows at 1 s
hops, with a final window aligned to the end and short clips zero-padded.
One window cannot satisfy the primary glass rule (2 of 3). Two sensitivity
checks instead include every window touching the clip on a fixed 1 s grid
with silence outside it, first on whole seconds and then shifted by 0.5 s.

| Glass decisions (positive / hard negative / normal clip counts) | Hospital | Home |
|---|---:|---:|
| File | 47 / 14 / 6 | 56 / 28 / 29 |
| Padded | 51 / 19 / 6 | 69 / 38 / 29 |
| Shifted | 54 / 17 / 7 | 70 / 32 / 25 |

Across **both profiles and all three alignments**, 13 hard negatives and
6 normal clips consistently produced glass alerts. These 19 clips are good
candidates for checking the exact confusing windows before training.
The six normal Kaggle IDs are 0151c25a, 02dc3b7c, 31c89330, 4d0c1e3a,
59430ee6 and 9d998b00. The first two were described as walking with a
bell and music with a bell. The fifth was described as paper tearing.
The descriptions apply to recordings and cannot identify a causal sound
on their own. Avoid assigning the clip verdict to every window.

## Timing check against the 17 original DataSED recordings

The 69 positives up to 5 s are all DataSED intervals. In continuous replay
a qualifying window must overlap the interval, overlap no other reviewed
interval, and end within 5 s of the annotated start. The stricter column
requires a new glass decision after a non-glass window or at stream start.
These are different questions. An active decision may carry over from a
previous sound. Requiring a new decision can miss consecutive breaks in a
single sustained episode. Neither measure proves the exact instant of impact.

| Interval type | Hospital active | Hospital new | Home active | Home new |
|---|---:|---:|---:|---:|
| Positive up to 5 s | 51/69 | 30/69 | 62/69 | 31/69 |
| Positive over 5 s | 8/15 | 5/15 | 10/15 | 7/15 |
| Hard negative with eligible windows | 17/33 | 7/33 | 24/33 | 10/33 |

Three of 36 negative intervals have no unshared qualifying windows.
For example, 33 short positives give the primary rule only one window
when replayed independently. In continuous audio, 24/33 (hospital) and
30/33 (home) overlap an eligible active glass decision, but only 9/33
in each profile overlap a qualifying new decision. Repeated intervals
from one recording are correlated. Keep source recordings together in splits.

Four short intervals had no glass decision in either profile on any isolated
grid or on **any** overlapping window of the continuous recording, even
allowing shared windows. Prioritize these for checking missed shattering.

| DataSED recording | Original time (s) |
|---|---|
| S-0087 | 48.67–52.18 |
| S-0394 | 10.74–12.04 |
| S-0408 | 37.70–41.60 and 83.52–86.58 |

Keep all 18 long positives separate pending precise time labels. The 15
DataSED intervals have broad bounds. The three Kaggle clips have only
whole-clip verdicts. For 2e9eb567 the first file alert arrives at 8 s for
hospital and 3 s for home. Both first alert at 3 s for e2a54d79. Neither
alerts for 01cc2670. Do not use these predictions as ground truth for
cutting training examples.

## Reproduction

From the repository root with the original archives and extracted WAVs,
run the following in order. The first script uses the local review CSV if
available, otherwise the retained labels in the checked-in clip table.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
.venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/replay.py
.venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/context.py
```

The run used the optional [host INT8 delegate](../../../../rsed_c/host/int8/)
with TFLite Micro spot checks per stream. Replaying all 2,619 file windows
with reference kernels independently matched the first firing time of
each hazard and glass primary-rule status per clip for both profiles.

- [Clip table](strix_3.6_clips.csv) uses original WAV levels, mono 32 kHz.
  File, padded and shifted fields list each fired class and its first
  decision time in seconds relative to the clip. Glass ends lists all firing
  window ends for the file replay. Subtract 2 s for the window start.
  Primary indicates any primary-rule hit. Peak is the maximum glass score.
- [Continuous table](strix_3.6_context.csv) gives **window starts** in seconds
  relative to the original recording. Add 2 s for decision time. Window,
  matched and new columns cover any overlap, qualifying overlap and a
  qualifying new glass decision respectively. Empty cells mean no such firing.
