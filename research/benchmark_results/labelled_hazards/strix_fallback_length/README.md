# Strix 3.5 evidence accumulation over 3 to 12 windows

**Keep 3 windows with equal weights.** Selection on development data picks the released 3 windows with equal weights at hospital-like settings. At home it picks 3 windows with weights decaying by 0.7, which ties the release on real recordings: 268 against 267 hits, with 6 against 5 test background episodes. Longer accumulation moves the operating point rather than improving it:
- **Home:** it finds more real events, but also raises test background alarms. At the same test alarm count of 8, the release at 2 alarms per hazard per day finds 282 real events. The best longer setting at 1 per day finds 277.
- **Hospital-like:** it lowers both test background alarms and detections. One exception at 2 per day is described below as an open lead.

This repeats the [fallback_length](../fallback_length/README.md) study, made on Strix 3 with probabilities and without labelled real events, on Strix 3.5 with its log-odds. Only the fallback length and weights vary:
- **Lengths:** 3, 5, 8 and 12 windows.
- **Weights:** equal, or decaying by 0.7 per window, newest first.

Everything else follows the released detector and the [fallback-formula](../strix_fallback_variants/README.md) protocol:
- Fixed: heads, score sources, primary rules and thresholds, relabelling, the fallback's eligibility and its segment reset.
- Recalibrated for each setting: the fallback threshold, at the same budget and on the same background.

The 3-window equal-weight row reproduces the released detector exactly. Every setting is frozen before test data and real-life labels are loaded.

## Results at 1 alarm per hazard per day (released budget)

Each site replays the same 353 labelled events from 98 recordings. Home background is SINS test, 13.58 h. Hospital-like background is reviewed CochlScene Val, 6.475 h, with the released draw 2. Calibration and test background counts are combined alert episodes across all hazards. Development hits are within 5 s on 1,700 development mixtures.

| Profile | Fallback | Development hits | Calibration episodes | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s | Real gained / lost | 95% interval, real recall difference |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Home | **3 windows, equal (released)** | 1,197 | 14 | 5 | 1,142 / 2,275 | **267 / 353** | | |
| Home | 5 windows, equal | 1,157 | 15 | 6 | 1,107 | 272 | +12 / −7 | −0.87 to +4.56 pts |
| Home | 8 windows, equal | 1,131 | 14 | 6 | 1,078 | 265 | +8 / −10 | −2.74 to +1.84 pts |
| Home | 12 windows, equal | 1,157 | 14 | 7 | 1,079 | 271 | +14 / −10 | −2.01 to +4.80 pts |
| Home | 3 windows, decay 0.7 | **1,207** | 12 | 6 | 1,147 | 268 | +3 / −2 | −0.90 to +1.79 pts |
| Home | 5 windows, decay 0.7 | 1,189 | 13 | 8 | 1,153 | 273 | +10 / −4 | −0.50 to +4.47 pts |
| Home | 8 windows, decay 0.7 | 1,173 | 14 | 8 | 1,138 | 275 | +14 / −6 | −1.04 to +5.90 pts |
| Home | 12 windows, decay 0.7 | 1,182 | 15 | 8 | 1,145 | 277 | +14 / −4 | 0.00 to +6.27 pts |
| Hospital-like | **3 windows, equal (released)** | **951** | 15 | 8 | 1,330 / 2,185 | **227 / 353** | | |
| Hospital-like | 5 windows, equal | 905 | 14 | 7 | 1,254 | 220 | +4 / −11 | −3.95 to 0.00 pts |
| Hospital-like | 8 windows, equal | 876 | 15 | 8 | 1,212 | 221 | +7 / −13 | −4.57 to +1.50 pts |
| Hospital-like | 12 windows, equal | 876 | 15 | 8 | 1,212 | 227 | +12 / −12 | −3.19 to +4.06 pts |
| Hospital-like | 3 windows, decay 0.7 | 943 | 15 | 7 | 1,285 | 221 | +1 / −7 | −3.26 to −0.25 pts |
| Hospital-like | 5 windows, decay 0.7 | 923 | 15 | 7 | 1,243 | 224 | +4 / −7 | −2.98 to +1.40 pts |
| Hospital-like | 8 windows, decay 0.7 | 908 | 15 | 6 | 1,235 | 223 | +4 / −8 | −3.41 to +1.25 pts |
| Hospital-like | 12 windows, decay 0.7 | 908 | 15 | 6 | 1,235 | 223 | +4 / −8 | −3.41 to +1.25 pts |

Bold development hits mark the setting the development data selects at each site. The intervals pair events and resample 54 source recordings, keeping excerpts of the same video together. The other four hospital-like calibration draws change any real count by at most one.

## Results at 2 alarms per hazard per day

Each setting is recalibrated at 2.5/24 per hour, including source offsets.

| Profile | Fallback | Calibration episodes | Test background episodes | Test mixture hits within 5 s | Real hits within 5 s | Real gained / lost | 95% interval, real recall difference |
|---|---|---:|---:|---:|---:|---:|---|
| Home | **3 windows, equal (released)** | 31 | 8 | 1,218 / 2,275 | **282 / 353** | | |
| Home | 5 windows, equal | 31 | 12 | 1,183 | 289 | +11 / −4 | −0.21 to +4.82 pts |
| Home | 8 windows, equal | 29 | 12 | 1,174 | 284 | +7 / −5 | −1.30 to +3.06 pts |
| Home | 12 windows, equal | 30 | 15 | 1,219 | 290 | +12 / −4 | −0.32 to +6.13 pts |
| Home | 3 windows, decay 0.7 | 29 | 8 | 1,209 | 283 | +3 / −2 | −0.91 to +1.65 pts |
| Home | 5 windows, decay 0.7 | 29 | 12 | 1,217 | 290 | +10 / −2 | 0.00 to +4.99 pts |
| Home | 8 windows, decay 0.7 | 29 | 12 | 1,214 | 292 | +12 / −2 | +0.67 to +5.63 pts |
| Home | 12 windows, decay 0.7 | 29 | 13 | 1,221 | 292 | +12 / −2 | +0.64 to +5.75 pts |
| Hospital-like | **3 windows, equal (released)** | 30 | 16 | 1,424 / 2,185 | **240 / 353** | | |
| Hospital-like | 5 windows, equal | 30 | 12 | 1,362 | 237 | +4 / −7 | −2.35 to +1.15 pts |
| Hospital-like | 8 windows, equal | 29 | 12 | 1,333 | 236 | +5 / −9 | −2.51 to +0.41 pts |
| Hospital-like | 12 windows, equal | 29 | 12 | 1,333 | 241 | +9 / −8 | −1.77 to +3.10 pts |
| Hospital-like | 3 windows, decay 0.7 | 30 | 15 | 1,435 | 240 | +1 / −1 | −0.70 to +0.93 pts |
| Hospital-like | 5 windows, decay 0.7 | 29 | 13 | 1,405 | 239 | +4 / −5 | −1.75 to +1.63 pts |
| Hospital-like | 8 windows, decay 0.7 | 30 | 12 | 1,402 | 241 | +8 / −7 | −1.49 to +2.79 pts |
| Hospital-like | 12 windows, decay 0.7 | 30 | 13 | 1,402 | 241 | +8 / −7 | −1.49 to +2.79 pts |

### Home: more real detections only with more test alarms

At home, 8 or 12 windows with decaying weights detect 10 more real events at 2 per day. Their intervals exclude zero. The gains are crying and glass, which are long or repeated events:

| Hazard | Released, 2 per day | 12 windows decay 0.7, 2 per day |
|---|---:|---:|
| Adult cry | 42 | 48 |
| Baby cry | 51 | 54 |
| Glass break | 22 | 24 |

The same settings also raise the SINS test background from 8 to 12–13 episodes, although calibration episodes stay comparable (29 against 31). On the test mixtures they score 1,214–1,221 against 1,218. The longer settings therefore move to a different operating point on test audio, more alerts in both events and background, rather than detecting more at the same alarm count. At 8 test background episodes, the release at 2 per day detects 282 real events. The 5, 8 and 12-window decaying settings at 1 per day detect 273–277 at the same count. A release point at 12 test alarms would need about 3 per day, outside the compared budgets.

### Hospital-like: an open lead at 2 per day

At 2 per day, 8 windows with decaying weights keep the release's real count while lowering CochlScene Val episodes:

| | Released | 8 windows, decay 0.7 |
|---|---:|---:|
| Real hits | 240 | 241 |
| Val episodes | 16 | 12 |
| Draws with this result | four of five (17 episodes in the fifth) | four of five (13 in the fifth) |
| Test mixture hits | 1,424 | 1,402 |

12 windows with equal weights also reach 241 real hits with 12 episodes, but score 91 fewer mixtures.

At 1 per day, the same longer settings lose 4 real events for 2 fewer Val episodes. Development data does not favour them either: 908 hits against 951. This is a candidate for a separate check, not a result to adopt.

## Why longer accumulation behaves this way

In log-odds, more windows sharply lower the average evidence each window needs to reach the recalibrated threshold. The table gives the fallback threshold divided by the sum of weights, at 1 per day:

| Fallback | Home glass break | Home adult cry | Hospital-like glass break | Hospital-like adult cry |
|---|---:|---:|---:|---:|
| 3 windows, equal (released) | 2.67 | 4.03 | 4.54 | 5.30 |
| 5 windows, equal | 1.91 | 3.19 | 3.53 | 4.49 |
| 8 windows, equal | 1.30 | 2.38 | 2.78 | 3.17 |
| 12 windows, equal | 0.76 | 1.49 | 1.76 | 2.11 |
| 12 windows, decay 0.7 | 1.65 | 2.79 | 3.45 | 4.26 |

For comparison, the glass-break primary threshold is 2.85 at home and 4.86 at hospital-like settings. This differs from the Strix 3 study, where probability sums barely loosened with length. The required evidence must now last for the whole span, for example 12 seconds of glass-break log-odds averaging 0.76. That suits long real events such as crying. It does not suit short mixture events: 719 of the 2,275 home test mixtures start their event in the first window of a clip, so a long sum over such a clip is mostly the background around the event.

## Protocol

Same as the [fallback-formula study](../strix_fallback_variants/README.md). The hospital-like test mixtures are the CochlScene Test hospital-like manifest used there and in the joint calibration study. There is no parameter to select within a setting. Development hits and calibration episodes were recorded for every setting before test data was loaded. [results.json](results.json) holds every setting, draw, per-class count and gained and lost real event with its log-odds path.

## Reproduce

Run from a checkout with the standard Strix 3.5 INT8 window cache, both CochlScene Test hospital-like manifests and feature caches, and the cached features for the 98 labelled recordings. The recorded results use the labels at `06a2dc2`. The run takes under a minute.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python research/benchmark_results/labelled_hazards/strix_fallback_variants/experiment.py \
  results/strix_fallback_length --sweep length
```
