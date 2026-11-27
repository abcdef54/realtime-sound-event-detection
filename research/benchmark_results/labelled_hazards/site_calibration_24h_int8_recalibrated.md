# Site calibration with 24 h at the site: old vs new int8 export (MN04, SINS test days, 8 kHz)

Old int8 = calibrated on ESC-50 (the model of baseline v1); new int8 = neutral calibration (CochlScene Train +
FSD50K dev, baseline v1.1). global = thresholds from TUT ASC dev 8 kHz; site 24h = from the first 24 contiguous
hours at the site; max 24h = higher of the two. Classes and k-of-n rules (n-shots) are those chosen on ASC.

Cells: system recall (own detector) / false alarms per hour on the SINS test days, 13.6 h (episodes).

| budget | window | model | global | site 24h | max 24h |
|---|---|---|---|---|---|
| 3/h | 5 s | int8 old (ESC-50 calib) | 69.0% / 2.58 (35) | 71.1% / 1.62 (22) | 62.7% / 1.03 (14) |
| 3/h | 5 s | int8 new (neutral calib) | 68.2% / 4.86 (66) | 72.0% / 2.80 (38) | 62.3% / 1.47 (20) |
| 3/h | 3 s | int8 old (ESC-50 calib) | 71.5% / 2.87 (39) | 74.2% / 2.28 (31) | 66.8% / 0.81 (11) |
| 3/h | 3 s | int8 new (neutral calib) | 69.4% / 1.69 (23) | 73.9% / 2.72 (37) | 64.6% / 0.74 (10) |
| 1/h | 5 s | int8 old (ESC-50 calib) | 61.6% / 1.18 (16) | 65.4% / 0.66 (9) | 54.2% / 0.44 (6) |
| 1/h | 5 s | int8 new (neutral calib) | 60.1% / 3.31 (45) | 64.6% / 0.88 (12) | 50.9% / 0.52 (7) |
| 1/h | 3 s | int8 old (ESC-50 calib) | 61.4% / 0.88 (12) | 62.4% / 1.03 (14) | 52.2% / 0.22 (3) |
| 1/h | 3 s | int8 new (neutral calib) | 59.0% / 1.18 (16) | 63.8% / 0.96 (13) | 51.4% / 0.29 (4) |
| 0.5/h | 5 s | int8 old (ESC-50 calib) | 61.6% / 1.18 (16) | 62.9% / 0.66 (9) | 53.1% / 0.44 (6) |
| 0.5/h | 5 s | int8 new (neutral calib) | 60.1% / 3.31 (45) | 62.2% / 0.88 (12) | 49.1% / 0.52 (7) |
| 0.5/h | 3 s | int8 old (ESC-50 calib) | 61.4% / 0.88 (12) | 55.4% / 0.81 (11) | 46.8% / 0.22 (3) |
| 0.5/h | 3 s | int8 new (neutral calib) | 59.0% / 1.18 (16) | 59.4% / 0.37 (5) | 48.3% / 0.29 (4) |

The old-model rows reproduce site_calibration_24h_windows.md exactly (same caches, same code).

## Findings (2026-11-27)
- **With 24 h of site calibration the two exports are equivalent.** 5 s, 1/h budget: old 65.4 % / 0.66 FA/h (9),
  new 64.6 % / 0.88 (12), not significant (exact binomial test p = 0.66). At 3 s, 0.5/h, the new one is better
  (59.4 % / 0.37 (5) vs 55.4 % / 0.81 (11)).
- **Without site calibration (global ASC 8 kHz thresholds) at 5 s, the new export transfers worse to the home:**
  1/h budget, 16 -> 45 false alarms (p = 0.0003). Almost all of it is voice: shout/yell 12 -> 30 and scream 1 -> 13.
  The thresholds of the voice classes chosen on ASC (streets, public places) do not fit speech in a home for this
  export. Site calibration removes it (scream 0, shout/yell 7 vs 6 with the old model). At 3 s the new export is
  better without calibration (3/h: 39 -> 23 false alarms).
- Practical reading: for a fixed install (home, hospital ward) with 24 h of listening, either export works; the
  thresholds of a generic, uncalibrated detector depend on the export, mostly for the voice hazards.

## Why gunshot recall collapses with site calibration (5 s, new int8, 1/h budget)
- Gunshot classes: Gunshot/gunfire, Machine gun, Fusillade, Artillery fire; one-shot. The per-hazard budget is 1/11 per
  hour, i.e. about 2 episodes allowed in the 24 h at the site, so the site threshold sits just under the 3rd loudest
  gunshot-like episode of that day.
- In the first 24 h the highest gunshot scores (0.35-0.62) are **all kitchen sounds**: dishwashing and cooking
  (SINS labels; the top 50 windows: 18 dishwashing, 16 cooking, 10 working). Pots and dishes clanking score higher
  than most real gunshots: the 243 gunshot test events have a median max score of 0.13 (75th percentile 0.26).
- The site threshold therefore rises from 0.169 (ASC 8 kHz) to **0.560**, and recall falls from 39 % to 11 %.
  With the generic threshold the same 24 h would have given 27 gunshot false-alarm episodes (about 1.1 per hour).
- So the home does produce gunshot-like impulses every day; neither threshold is good. The levers are hazard-specific:
  a supervised head with kitchen impacts as hard negatives (SINS cooking/dishwashing, CochlScene Kitchen), context
  (kitchen activity), or merging gunshot/explosion/fireworks.
