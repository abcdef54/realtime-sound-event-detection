# One reviewed interval per trial with Strix 3.6

This diagnostic measures whether a fresh glass alert follows an isolated
insertion. The unit is one reviewed interval, which may contain several
impacts. No model or threshold was fitted.

## Results

Each level has 69 positives and 29 hard negatives per profile. Counts are
new glass decisions within the matched window. There were no glass alerts
before insertion and no eligible glass alerts in the paired controls.

| dB | Hospital hits | Hospital false alerts | Home hits | Home false alerts |
|---:|---:|---:|---:|---:|
| 0 | 7 | 3 | 11 | 2 |
| 6 | 16 | 5 | 23 | 7 |
| 10 | 20 | 5 | 37 | 11 |
| 20 | 39 | 10 | 54 | 18 |
| 30 | 51 | 17 | 62 | 23 |

Averaging the five levels equally gives 133/345 (38.6%) hospital and
187/345 (54.2%) home on positives. Glass decisions on hard negatives
also rise with level, reaching 40/145 (27.6%) and 61/145 (42.1%) overall.
These are stress-test proportions. They cannot estimate alerts per day.

The 980 trial rows reuse 98 sounds. Positives come from only 13 recordings
and negatives from seven. The home and hospital measurements also differ
in background and bandwidth. Each sound has only one background per site.
At +10 dB, giving equal weight to each recording instead of each interval
yields hospital 26.6% hits, 24.5% false alerts and home 58.8% hits, 21.2%
false alerts. In particular, three recordings supply 23 of the 29 negatives.
Keep all intervals of each recording together when comparing training runs.

### Listening priorities (recording times in seconds)

- Three positive clips missed across both profiles at every level are
  S-0087 48.67–52.18, S-0407 2.02–3.30 and S-0408 37.70–41.60.
- Three negative clips triggered eight of ten times each. These are
  S-0090 32.79–34.14 and 69.49–71.63, and S-0408 9.52–10.71.
  Verify the precise impact bounds before using them for training.

## Protocol

- Select all 69 positive and 29 hard-negative DataSED clips up to 5 seconds
  from the [review](strix_3.6_review.md). Use the reviewed bounds without
  searching for a high-scoring subclip. Exclude all longer clips, including
  the three Kaggle positives, until the actual shattering times are marked.
- Mix one clip into 21 seconds of continuous background, starting between
  10.01 and 10.99 s. Give each clip a separate background per profile.
  Reuse that pair and placement for the five levels. Reset the detector at
  the beginning of every trial. No earlier inserted glass is in its history.
- Home uses SINS Node1 minute files from 2017-02-01, after first-day
  calibration. Each background starts at second 15. Limit the inserted
  sound to 8 kHz to match SINS. Hospital uses CochlScene Val cafe,
  crowded indoor, elevator and restaurant recordings outside CochlScene
  Train. Join three consecutive segments of one recording before resampling
  and take seconds 2–23. Exclude segments reviewed as hazardous or unsure.
  Neither profile uses the project’s final test split for this diagnostic.
- Remove DC, taper the inserted edges over 5 ms and set the difference
  between the loudest 400 ms of the inserted sound and integrated background
  loudness using the repository's K-weighted meters. The original clip's own
  ambient noise is scaled along with the sound. Use identical peak limiting
  for each mixture and its background-only control.
- Run the shipped INT8 bundle on 2 s windows at 1 s hops. A new glass
  decision must follow a non-glass decision, overlap the inserted interval
  and arrive within 5 s of its start. Reject credit if glass fired anywhere
  before insertion or on the control in any eligible window. These trials
  stay in the denominator. Timing is relative to the annotated interval,
  not an independently measured impact onset.
- In [isolated.csv](isolated.csv), start and end give inserted bounds in
  seconds, ebr is the target dB difference, and new_at is the first
  qualifying decision time before the two exclusions. The pre and control
  flags record those exclusions. A clean value of 1 counts as a detection
  on a positive and a false glass alert on a hard negative.

## Reproduction

Run from the repository root with the extracted review WAVs, SINS Node1,
CochlScene volumes and the export environment. The measured run used the
optional host delegate with TFLite Micro checks. The reference kernels
work without the delegate variable.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so \
.venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/isolated.py
```
