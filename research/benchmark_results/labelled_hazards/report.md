# Branch A: labelled hazards from the AudioSet head (no context)

Protocol (same alert logic as the TUT Rare anomaly benchmark and `context.alerts`):
  * one detector per enabled hazard; score of a window = max sigmoid over the hazard's AudioSet classes
  * consecutive windows above a detector's threshold form one alert episode; the system alarm is the union
  * thresholds: per hazard, the lowest threshold whose episodes on the TUNE background streams stay within
    `budget / n_hazards` per hour (system budgets 3 / 6 / 12 per hour); fixed on test
  * optional classes (`Hazard.audioset_optional`) are added greedily when they raise the TUNE recall of
    that hazard at its budget; never chosen on test
  * an event is detected when an episode of the hazard's own detector STARTS in a window overlapping it
    (`recall`); `recall_any` accepts any detector; delay = end of that window - event onset
  * false alarms per hour on the TEST background streams (whole ASC clips / SINS minutes), overall and per
    scene, with episode counts and a Poisson 95 % upper bound (few hours per scene)
  * decision rules ("shots"): one-shot = a window above threshold alerts; N-shots k-of-n = at least k of the
    last n windows (of the same stream) are above threshold. Impulsive hazards may use one-shot or 2-of-2 (the
    two overlapping windows that contain a short event); continuous hazards choose among RULES["continuous"].
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept
    ("n-shots"), or a fixed rule per kind is used without tuning ("fixed", see fixed_rule).
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 0.5/h | 8.3% | 9.6% | 0.9 (3) | city_center 4.6 (21.9) | 53.9% | 95.7% | 0.152 |
| mn02 | asc_full | one-shot | 1/h | 8.3% | 9.6% | 0.9 (3) | city_center 4.6 (21.9) | 53.9% | 95.7% | 0.152 |
| mn02 | asc_full | one-shot | 3/h | 15.7% | 18.8% | 2.8 (9) | park 13.8 (35.8) | 57.4% | 94.9% | 0.270 |
| mn02 | asc_full | one-shot | 6/h | 25.3% | 31.1% | 9.2 (30) | tram 36.9 (66.6) | 61.8% | 93.8% | 0.399 |
| mn02 | asc_full | one-shot | 12/h | 32.0% | 38.9% | 14.2 (46) | tram 41.5 (72.5) | 64.6% | 91.9% | 0.475 |
| mn02 | asc_full | n-shots | 0.5/h | 17.3% | 19.7% | 1.2 (4) | city_center 9.2 (29.1) | 58.6% | 100.0% | 0.295 |
| mn02 | asc_full | n-shots | 1/h | 17.3% | 19.7% | 1.2 (4) | city_center 9.2 (29.1) | 58.6% | 100.0% | 0.295 |
| mn02 | asc_full | n-shots | 3/h | 24.0% | 28.8% | 4.0 (13) | city_center 18.5 (42.2) | 61.6% | 96.6% | 0.385 |
| mn02 | asc_full | n-shots | 6/h | 29.3% | 34.6% | 6.2 (20) | metro_station 18.5 (42.2) | 63.8% | 94.7% | 0.447 |
| mn02 | asc_full | n-shots | 12/h | 34.6% | 42.2% | 15.4 (50) | city_center 50.8 (84.0) | 65.7% | 91.6% | 0.502 |
| mn02 | asc_full | fixed | 0.5/h | 13.6% | 15.5% | 0.9 (3) | city_center 9.2 (29.1) | 56.8% | 100.0% | 0.240 |
| mn02 | asc_full | fixed | 1/h | 13.6% | 15.5% | 0.9 (3) | city_center 9.2 (29.1) | 56.8% | 100.0% | 0.240 |
| mn02 | asc_full | fixed | 3/h | 21.8% | 25.5% | 2.8 (9) | city_center 13.8 (35.8) | 60.5% | 96.3% | 0.356 |
| mn02 | asc_full | fixed | 6/h | 25.1% | 29.8% | 4.9 (16) | city_center 23.1 (48.5) | 61.9% | 95.0% | 0.397 |
| mn02 | asc_full | fixed | 12/h | 30.0% | 35.3% | 11.1 (36) | cafe/restaurant 27.7 (54.7) | 63.7% | 92.4% | 0.453 |
| mn02 | asc_8k | one-shot | 0.5/h | 8.0% | 9.1% | 0.3 (1) | train 4.6 (21.9) | 54.0% | 99.3% | 0.148 |
| mn02 | asc_8k | one-shot | 1/h | 8.0% | 9.1% | 0.3 (1) | train 4.6 (21.9) | 54.0% | 99.3% | 0.148 |
| mn02 | asc_8k | one-shot | 3/h | 14.0% | 16.2% | 1.8 (6) | metro_station 9.2 (29.1) | 56.8% | 97.1% | 0.244 |
| mn02 | asc_8k | one-shot | 6/h | 24.4% | 29.2% | 4.9 (16) | park 23.1 (48.5) | 61.6% | 95.5% | 0.389 |
| mn02 | asc_8k | one-shot | 12/h | 29.6% | 35.8% | 12.3 (40) | park 41.5 (72.5) | 63.3% | 91.0% | 0.447 |
| mn02 | asc_8k | n-shots | 0.5/h | 15.5% | 17.2% | 1.2 (4) | city_center 9.2 (29.1) | 57.7% | 99.3% | 0.268 |
| mn02 | asc_8k | n-shots | 1/h | 15.5% | 17.2% | 1.2 (4) | city_center 9.2 (29.1) | 57.7% | 99.3% | 0.268 |
| mn02 | asc_8k | n-shots | 3/h | 21.5% | 25.2% | 4.6 (15) | metro_station 13.8 (35.8) | 60.3% | 96.5% | 0.351 |
| mn02 | asc_8k | n-shots | 6/h | 27.4% | 32.9% | 5.8 (19) | metro_station 23.1 (48.5) | 63.0% | 95.4% | 0.426 |
| mn02 | asc_8k | n-shots | 12/h | 32.3% | 39.2% | 12.0 (39) | tram 41.5 (72.5) | 64.8% | 92.1% | 0.479 |
| mn02 | asc_8k | fixed | 0.5/h | 13.1% | 15.0% | 0.6 (2) | city_center 4.6 (21.9) | 56.6% | 100.0% | 0.232 |
| mn02 | asc_8k | fixed | 1/h | 13.1% | 15.0% | 0.6 (2) | city_center 4.6 (21.9) | 56.6% | 100.0% | 0.232 |
| mn02 | asc_8k | fixed | 3/h | 18.7% | 21.7% | 4.3 (14) | metro_station 18.5 (42.2) | 59.1% | 97.3% | 0.314 |
| mn02 | asc_8k | fixed | 6/h | 23.6% | 27.4% | 5.2 (17) | metro_station 18.5 (42.2) | 61.3% | 95.9% | 0.378 |
| mn02 | asc_8k | fixed | 12/h | 28.0% | 33.2% | 7.4 (24) | cafe/restaurant 18.5 (42.2) | 63.0% | 93.2% | 0.430 |
| mn02 | sins_8k | one-shot | 0.5/h | 60.6% | 72.0% | 1.2 (16) | home 1.2 (1.8) | 80.1% | 99.5% | 0.753 |
| mn02 | sins_8k | one-shot | 1/h | 60.6% | 72.0% | 1.2 (16) | home 1.2 (1.8) | 80.2% | 99.5% | 0.753 |
| mn02 | sins_8k | one-shot | 3/h | 68.3% | 80.8% | 3.0 (41) | home 3.0 (3.9) | 83.8% | 99.1% | 0.809 |
| mn02 | sins_8k | one-shot | 6/h | 74.3% | 85.0% | 5.7 (77) | home 5.7 (6.9) | 86.6% | 98.7% | 0.848 |
| mn02 | sins_8k | one-shot | 12/h | 79.0% | 88.9% | 10.2 (139) | home 10.2 (11.8) | 88.6% | 97.8% | 0.874 |
| mn02 | sins_8k | n-shots | 0.5/h | 63.1% | 72.2% | 3.3 (45) | home 3.3 (4.2) | 81.2% | 98.9% | 0.770 |
| mn02 | sins_8k | n-shots | 1/h | 68.7% | 77.6% | 4.7 (64) | home 4.7 (5.8) | 83.9% | 98.6% | 0.810 |
| mn02 | sins_8k | n-shots | 3/h | 73.3% | 82.9% | 6.3 (86) | home 6.3 (7.6) | 86.1% | 98.4% | 0.841 |
| mn02 | sins_8k | n-shots | 6/h | 76.4% | 85.7% | 8.8 (119) | home 8.8 (10.2) | 87.1% | 97.1% | 0.856 |
| mn02 | sins_8k | n-shots | 12/h | 80.9% | 89.1% | 13.4 (182) | home 13.4 (15.2) | 88.8% | 96.2% | 0.879 |
| mn02 | sins_8k | fixed | 0.5/h | 49.5% | 57.1% | 2.1 (29) | home 2.1 (2.9) | 74.6% | 99.2% | 0.661 |
| mn02 | sins_8k | fixed | 1/h | 57.4% | 65.8% | 4.2 (57) | home 4.2 (5.2) | 78.4% | 98.8% | 0.726 |
| mn02 | sins_8k | fixed | 3/h | 61.5% | 69.8% | 6.3 (85) | home 6.3 (7.5) | 80.2% | 98.2% | 0.756 |
| mn02 | sins_8k | fixed | 6/h | 64.9% | 73.5% | 8.7 (118) | home 8.7 (10.1) | 81.5% | 97.0% | 0.778 |
| mn02 | sins_8k | fixed | 12/h | 69.2% | 76.9% | 14.6 (198) | home 14.6 (16.4) | 83.0% | 95.5% | 0.803 |
| mn04 | asc_full | one-shot | 0.5/h | 21.3% | 24.9% | 1.8 (6) | home 9.2 (29.1) | 60.4% | 97.8% | 0.350 |
| mn04 | asc_full | one-shot | 1/h | 21.3% | 24.9% | 1.8 (6) | home 9.2 (29.1) | 60.4% | 97.8% | 0.350 |
| mn04 | asc_full | one-shot | 3/h | 31.7% | 36.8% | 3.4 (11) | home 13.8 (35.8) | 65.4% | 97.1% | 0.477 |
| mn04 | asc_full | one-shot | 6/h | 42.8% | 49.9% | 7.4 (24) | home 18.5 (42.2) | 70.4% | 95.5% | 0.591 |
| mn04 | asc_full | one-shot | 12/h | 47.7% | 55.2% | 10.2 (33) | home 32.3 (60.7) | 72.5% | 94.4% | 0.634 |
| mn04 | asc_full | n-shots | 0.5/h | 32.8% | 37.2% | 0.9 (3) | tram 9.2 (29.1) | 66.3% | 99.7% | 0.493 |
| mn04 | asc_full | n-shots | 1/h | 32.8% | 37.2% | 0.9 (3) | tram 9.2 (29.1) | 66.3% | 99.7% | 0.493 |
| mn04 | asc_full | n-shots | 3/h | 40.3% | 45.5% | 2.5 (8) | city_center 9.2 (29.1) | 70.0% | 99.1% | 0.573 |
| mn04 | asc_full | n-shots | 6/h | 46.7% | 52.8% | 5.2 (17) | park 13.8 (35.8) | 72.7% | 97.4% | 0.631 |
| mn04 | asc_full | n-shots | 12/h | 49.9% | 56.3% | 9.8 (32) | city_center 23.1 (48.5) | 73.7% | 95.2% | 0.655 |
| mn04 | asc_full | fixed | 0.5/h | 27.9% | 32.1% | 0.6 (2) | city_center 4.6 (21.9) | 63.9% | 99.3% | 0.436 |
| mn04 | asc_full | fixed | 1/h | 27.9% | 32.1% | 0.6 (2) | city_center 4.6 (21.9) | 63.9% | 99.3% | 0.436 |
| mn04 | asc_full | fixed | 3/h | 35.9% | 41.2% | 2.5 (8) | home 9.2 (29.1) | 67.6% | 98.0% | 0.525 |
| mn04 | asc_full | fixed | 6/h | 41.3% | 47.5% | 4.6 (15) | train 13.8 (35.8) | 70.0% | 97.0% | 0.579 |
| mn04 | asc_full | fixed | 12/h | 44.0% | 50.9% | 7.4 (24) | tram 18.5 (42.2) | 70.9% | 95.4% | 0.602 |
| mn04 | asc_8k | one-shot | 0.5/h | 19.3% | 22.2% | 1.2 (4) | home 9.2 (29.1) | 59.4% | 97.3% | 0.322 |
| mn04 | asc_8k | one-shot | 1/h | 19.3% | 22.2% | 1.2 (4) | home 9.2 (29.1) | 59.4% | 97.3% | 0.322 |
| mn04 | asc_8k | one-shot | 3/h | 27.2% | 30.9% | 1.8 (6) | home 9.2 (29.1) | 63.0% | 96.1% | 0.424 |
| mn04 | asc_8k | one-shot | 6/h | 40.2% | 46.0% | 5.2 (17) | home 18.5 (42.2) | 69.0% | 94.9% | 0.564 |
| mn04 | asc_8k | one-shot | 12/h | 44.6% | 51.8% | 11.1 (36) | home 32.3 (60.7) | 70.6% | 93.0% | 0.603 |
| mn04 | asc_8k | n-shots | 0.5/h | 28.2% | 31.4% | 1.2 (4) | bus 4.6 (21.9) | 63.7% | 97.1% | 0.437 |
| mn04 | asc_8k | n-shots | 1/h | 28.2% | 31.4% | 1.2 (4) | bus 4.6 (21.9) | 63.7% | 97.1% | 0.437 |
| mn04 | asc_8k | n-shots | 3/h | 36.0% | 40.3% | 2.2 (7) | home 9.2 (29.1) | 67.5% | 97.3% | 0.525 |
| mn04 | asc_8k | n-shots | 6/h | 43.4% | 49.1% | 6.8 (22) | city_center 18.5 (42.2) | 70.8% | 96.2% | 0.598 |
| mn04 | asc_8k | n-shots | 12/h | 46.7% | 53.6% | 11.7 (38) | home 32.3 (60.7) | 71.9% | 94.1% | 0.625 |
| mn04 | asc_8k | fixed | 0.5/h | 28.4% | 31.3% | 0.9 (3) | city_center 4.6 (21.9) | 64.0% | 98.4% | 0.441 |
| mn04 | asc_8k | fixed | 1/h | 28.4% | 31.3% | 0.9 (3) | city_center 4.6 (21.9) | 64.0% | 98.4% | 0.441 |
| mn04 | asc_8k | fixed | 3/h | 33.3% | 37.5% | 4.0 (13) | cafe/restaurant 18.5 (42.2) | 66.2% | 97.4% | 0.496 |
| mn04 | asc_8k | fixed | 6/h | 37.6% | 43.6% | 7.4 (24) | city_center 23.1 (48.5) | 68.3% | 97.2% | 0.543 |
| mn04 | asc_8k | fixed | 12/h | 40.1% | 46.7% | 9.2 (30) | city_center 23.1 (48.5) | 69.1% | 95.3% | 0.565 |
| mn04 | sins_8k | one-shot | 0.5/h | 50.9% | 59.4% | 0.3 (4) | home 0.3 (0.7) | 75.4% | 99.9% | 0.674 |
| mn04 | sins_8k | one-shot | 1/h | 51.3% | 61.0% | 0.5 (7) | home 0.5 (1.0) | 75.6% | 99.8% | 0.678 |
| mn04 | sins_8k | one-shot | 3/h | 68.9% | 83.5% | 2.8 (38) | home 2.8 (3.7) | 84.1% | 98.9% | 0.812 |
| mn04 | sins_8k | one-shot | 6/h | 75.3% | 88.3% | 4.0 (54) | home 4.0 (5.0) | 87.0% | 98.4% | 0.853 |
| mn04 | sins_8k | one-shot | 12/h | 81.0% | 91.8% | 8.2 (112) | home 8.2 (9.6) | 89.4% | 97.4% | 0.885 |
| mn04 | sins_8k | n-shots | 0.5/h | 56.2% | 70.1% | 0.7 (9) | home 0.7 (1.2) | 78.1% | 100.0% | 0.720 |
| mn04 | sins_8k | n-shots | 1/h | 62.9% | 78.2% | 2.1 (28) | home 2.1 (2.8) | 81.3% | 99.4% | 0.770 |
| mn04 | sins_8k | n-shots | 3/h | 72.6% | 82.9% | 2.0 (27) | home 2.0 (2.7) | 86.1% | 99.6% | 0.839 |
| mn04 | sins_8k | n-shots | 6/h | 77.2% | 87.8% | 3.8 (52) | home 3.8 (4.8) | 88.1% | 98.7% | 0.866 |
| mn04 | sins_8k | n-shots | 12/h | 80.7% | 91.6% | 8.7 (118) | home 8.7 (10.1) | 89.1% | 97.0% | 0.881 |
| mn04 | sins_8k | fixed | 0.5/h | 50.7% | 66.4% | 0.7 (9) | home 0.7 (1.2) | 75.3% | 99.9% | 0.672 |
| mn04 | sins_8k | fixed | 1/h | 60.5% | 75.4% | 2.6 (35) | home 2.6 (3.4) | 80.0% | 99.4% | 0.752 |
| mn04 | sins_8k | fixed | 3/h | 67.0% | 78.9% | 3.3 (45) | home 3.3 (4.2) | 83.3% | 99.3% | 0.800 |
| mn04 | sins_8k | fixed | 6/h | 70.9% | 81.8% | 5.8 (79) | home 5.8 (7.0) | 84.9% | 98.5% | 0.825 |
| mn04 | sins_8k | fixed | 12/h | 74.4% | 84.4% | 10.9 (148) | home 10.9 (12.5) | 86.1% | 97.0% | 0.842 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 7.1% | 8.7% | 0.3 (1) | park 4.6 (21.9) | 53.5% | 98.5% | 0.132 |
| mn02-int8 | asc_full | one-shot | 1/h | 7.1% | 8.7% | 0.3 (1) | park 4.6 (21.9) | 53.5% | 98.5% | 0.132 |
| mn02-int8 | asc_full | one-shot | 3/h | 12.8% | 15.3% | 2.8 (9) | train 18.5 (42.2) | 56.2% | 96.4% | 0.226 |
| mn02-int8 | asc_full | one-shot | 6/h | 19.5% | 24.5% | 5.8 (19) | park 32.3 (60.7) | 59.0% | 93.4% | 0.322 |
| mn02-int8 | asc_full | one-shot | 12/h | 27.2% | 34.6% | 12.6 (41) | park 46.2 (78.3) | 62.2% | 90.5% | 0.418 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 13.7% | 15.1% | 0.0 (0) | beach 0.0 (13.8) | 56.8% | 99.6% | 0.240 |
| mn02-int8 | asc_full | n-shots | 1/h | 13.7% | 15.1% | 0.0 (0) | beach 0.0 (13.8) | 56.8% | 99.6% | 0.240 |
| mn02-int8 | asc_full | n-shots | 3/h | 18.8% | 22.0% | 1.5 (5) | metro_station 4.6 (21.9) | 59.2% | 98.1% | 0.316 |
| mn02-int8 | asc_full | n-shots | 6/h | 23.4% | 27.5% | 4.3 (14) | metro_station 18.5 (42.2) | 61.2% | 95.9% | 0.376 |
| mn02-int8 | asc_full | n-shots | 12/h | 28.0% | 34.2% | 9.8 (32) | park 32.3 (60.7) | 62.9% | 92.8% | 0.430 |
| mn02-int8 | asc_full | fixed | 0.5/h | 11.5% | 13.4% | 0.0 (0) | beach 0.0 (13.8) | 55.7% | 99.5% | 0.206 |
| mn02-int8 | asc_full | fixed | 1/h | 11.5% | 13.4% | 0.0 (0) | beach 0.0 (13.8) | 55.7% | 99.5% | 0.206 |
| mn02-int8 | asc_full | fixed | 3/h | 16.7% | 19.1% | 1.5 (5) | metro_station 9.2 (29.1) | 58.2% | 98.5% | 0.286 |
| mn02-int8 | asc_full | fixed | 6/h | 21.0% | 24.4% | 3.7 (12) | metro_station 13.8 (35.8) | 60.1% | 96.2% | 0.345 |
| mn02-int8 | asc_full | fixed | 12/h | 23.3% | 27.4% | 6.2 (20) | tram 23.1 (48.5) | 60.8% | 93.3% | 0.373 |
| mn02-int8 | asc_8k | one-shot | 0.5/h | 11.4% | 13.9% | 0.9 (3) | park 9.2 (29.1) | 55.5% | 96.9% | 0.203 |
| mn02-int8 | asc_8k | one-shot | 1/h | 11.4% | 13.9% | 0.9 (3) | park 9.2 (29.1) | 55.5% | 96.9% | 0.203 |
| mn02-int8 | asc_8k | one-shot | 3/h | 14.5% | 18.5% | 2.5 (8) | park 18.5 (42.2) | 56.9% | 95.2% | 0.252 |
| mn02-int8 | asc_8k | one-shot | 6/h | 22.1% | 26.7% | 5.5 (18) | park 32.3 (60.7) | 60.3% | 93.5% | 0.357 |
| mn02-int8 | asc_8k | one-shot | 12/h | 27.9% | 35.2% | 11.4 (37) | park 46.2 (78.3) | 62.7% | 91.6% | 0.428 |
| mn02-int8 | asc_8k | n-shots | 0.5/h | 13.9% | 16.3% | 0.3 (1) | train 4.6 (21.9) | 56.8% | 97.4% | 0.244 |
| mn02-int8 | asc_8k | n-shots | 1/h | 13.9% | 16.3% | 0.3 (1) | train 4.6 (21.9) | 56.8% | 97.4% | 0.244 |
| mn02-int8 | asc_8k | n-shots | 3/h | 17.6% | 20.7% | 1.5 (5) | train 9.2 (29.1) | 58.3% | 94.6% | 0.297 |
| mn02-int8 | asc_8k | n-shots | 6/h | 23.7% | 28.9% | 5.2 (17) | cafe/restaurant 13.8 (35.8) | 61.2% | 94.9% | 0.379 |
| mn02-int8 | asc_8k | n-shots | 12/h | 27.3% | 34.1% | 9.8 (32) | park 27.7 (54.7) | 62.5% | 92.2% | 0.422 |
| mn02-int8 | asc_8k | fixed | 0.5/h | 11.9% | 13.9% | 0.0 (0) | beach 0.0 (13.8) | 55.9% | 99.6% | 0.212 |
| mn02-int8 | asc_8k | fixed | 1/h | 11.9% | 13.9% | 0.0 (0) | beach 0.0 (13.8) | 55.9% | 99.6% | 0.212 |
| mn02-int8 | asc_8k | fixed | 3/h | 15.4% | 17.9% | 1.8 (6) | tram 9.2 (29.1) | 57.5% | 97.3% | 0.265 |
| mn02-int8 | asc_8k | fixed | 6/h | 19.1% | 22.2% | 3.4 (11) | metro_station 9.2 (29.1) | 59.2% | 96.3% | 0.319 |
| mn02-int8 | asc_8k | fixed | 12/h | 22.6% | 26.9% | 7.7 (25) | metro_station 23.1 (48.5) | 60.4% | 92.3% | 0.363 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 50.2% | 63.8% | 0.7 (10) | home 0.7 (1.2) | 75.0% | 99.7% | 0.668 |
| mn02-int8 | sins_8k | one-shot | 1/h | 52.0% | 66.5% | 1.1 (15) | home 1.1 (1.7) | 75.9% | 99.5% | 0.683 |
| mn02-int8 | sins_8k | one-shot | 3/h | 63.4% | 75.8% | 3.1 (42) | home 3.1 (4.0) | 81.5% | 99.3% | 0.774 |
| mn02-int8 | sins_8k | one-shot | 6/h | 67.9% | 80.9% | 4.0 (55) | home 4.0 (5.1) | 83.5% | 98.8% | 0.805 |
| mn02-int8 | sins_8k | one-shot | 12/h | 74.5% | 85.6% | 8.8 (119) | home 8.8 (10.2) | 86.4% | 97.7% | 0.845 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 57.3% | 67.7% | 2.1 (28) | home 2.1 (2.8) | 78.4% | 99.4% | 0.726 |
| mn02-int8 | sins_8k | n-shots | 1/h | 62.9% | 71.5% | 3.3 (45) | home 3.3 (4.2) | 81.2% | 99.0% | 0.770 |
| mn02-int8 | sins_8k | n-shots | 3/h | 68.7% | 78.3% | 6.9 (94) | home 6.9 (8.2) | 83.8% | 98.3% | 0.809 |
| mn02-int8 | sins_8k | n-shots | 6/h | 72.4% | 82.1% | 8.2 (111) | home 8.2 (9.6) | 85.2% | 97.3% | 0.830 |
| mn02-int8 | sins_8k | n-shots | 12/h | 76.7% | 86.3% | 11.3 (153) | home 11.3 (12.9) | 87.0% | 96.6% | 0.855 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 46.0% | 52.6% | 2.3 (31) | home 2.3 (3.1) | 72.7% | 99.0% | 0.628 |
| mn02-int8 | sins_8k | fixed | 1/h | 52.5% | 60.6% | 3.1 (42) | home 3.1 (4.0) | 75.9% | 98.8% | 0.685 |
| mn02-int8 | sins_8k | fixed | 3/h | 55.4% | 64.4% | 5.0 (68) | home 5.0 (6.1) | 77.1% | 98.0% | 0.708 |
| mn02-int8 | sins_8k | fixed | 6/h | 59.3% | 69.1% | 8.0 (108) | home 8.0 (9.3) | 78.8% | 97.2% | 0.737 |
| mn02-int8 | sins_8k | fixed | 12/h | 62.5% | 72.3% | 10.5 (143) | home 10.5 (12.1) | 80.0% | 96.4% | 0.758 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 19.6% | 22.3% | 1.5 (5) | office 13.8 (35.8) | 59.5% | 96.9% | 0.326 |
| mn04-int8 | asc_full | one-shot | 1/h | 19.6% | 22.3% | 1.5 (5) | office 13.8 (35.8) | 59.5% | 96.9% | 0.326 |
| mn04-int8 | asc_full | one-shot | 3/h | 30.3% | 34.6% | 3.1 (10) | office 18.5 (42.2) | 64.5% | 96.0% | 0.461 |
| mn04-int8 | asc_full | one-shot | 6/h | 39.9% | 46.6% | 8.6 (28) | office 36.9 (66.6) | 68.4% | 92.7% | 0.558 |
| mn04-int8 | asc_full | one-shot | 12/h | 46.0% | 53.6% | 15.4 (50) | office 41.5 (72.5) | 70.5% | 90.1% | 0.609 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 29.8% | 33.3% | 1.5 (5) | office 13.8 (35.8) | 64.7% | 98.6% | 0.457 |
| mn04-int8 | asc_full | n-shots | 1/h | 29.8% | 33.3% | 1.5 (5) | office 13.8 (35.8) | 64.7% | 98.6% | 0.457 |
| mn04-int8 | asc_full | n-shots | 3/h | 35.4% | 39.6% | 2.2 (7) | office 18.5 (42.2) | 67.2% | 97.3% | 0.519 |
| mn04-int8 | asc_full | n-shots | 6/h | 42.3% | 49.4% | 8.0 (26) | office 36.9 (66.6) | 69.7% | 93.6% | 0.583 |
| mn04-int8 | asc_full | n-shots | 12/h | 47.1% | 54.5% | 17.8 (58) | tram 55.4 (89.7) | 71.2% | 90.9% | 0.620 |
| mn04-int8 | asc_full | fixed | 0.5/h | 23.7% | 27.0% | 0.6 (2) | office 9.2 (29.1) | 61.8% | 99.6% | 0.383 |
| mn04-int8 | asc_full | fixed | 1/h | 23.7% | 27.0% | 0.6 (2) | office 9.2 (29.1) | 61.8% | 99.6% | 0.383 |
| mn04-int8 | asc_full | fixed | 3/h | 32.8% | 37.5% | 3.1 (10) | office 27.7 (54.7) | 65.9% | 97.2% | 0.491 |
| mn04-int8 | asc_full | fixed | 6/h | 35.2% | 41.9% | 7.1 (23) | office 55.4 (89.7) | 66.7% | 95.0% | 0.514 |
| mn04-int8 | asc_full | fixed | 12/h | 38.3% | 46.1% | 9.5 (31) | office 55.4 (89.7) | 67.9% | 93.9% | 0.544 |
| mn04-int8 | asc_8k | one-shot | 0.5/h | 21.3% | 25.1% | 1.8 (6) | home 9.2 (29.1) | 60.3% | 96.9% | 0.350 |
| mn04-int8 | asc_8k | one-shot | 1/h | 21.3% | 25.1% | 1.8 (6) | home 9.2 (29.1) | 60.3% | 96.9% | 0.350 |
| mn04-int8 | asc_8k | one-shot | 3/h | 30.4% | 35.6% | 4.9 (16) | train 18.5 (42.2) | 64.5% | 95.7% | 0.461 |
| mn04-int8 | asc_8k | one-shot | 6/h | 37.9% | 44.1% | 6.8 (22) | tram 23.1 (48.5) | 67.7% | 94.0% | 0.540 |
| mn04-int8 | asc_8k | one-shot | 12/h | 43.3% | 51.4% | 13.8 (45) | home 50.8 (84.0) | 69.8% | 92.3% | 0.590 |
| mn04-int8 | asc_8k | n-shots | 0.5/h | 30.5% | 34.1% | 1.5 (5) | beach 4.6 (21.9) | 65.0% | 98.1% | 0.465 |
| mn04-int8 | asc_8k | n-shots | 1/h | 30.5% | 34.1% | 1.5 (5) | beach 4.6 (21.9) | 65.0% | 98.1% | 0.465 |
| mn04-int8 | asc_8k | n-shots | 3/h | 34.2% | 39.1% | 3.4 (11) | beach 9.2 (29.1) | 66.7% | 97.5% | 0.507 |
| mn04-int8 | asc_8k | n-shots | 6/h | 38.7% | 44.3% | 6.8 (22) | office 18.5 (42.2) | 68.3% | 94.8% | 0.550 |
| mn04-int8 | asc_8k | n-shots | 12/h | 43.6% | 51.2% | 12.0 (39) | home 46.2 (78.3) | 70.2% | 93.0% | 0.594 |
| mn04-int8 | asc_8k | fixed | 0.5/h | 23.3% | 25.6% | 0.3 (1) | office 4.6 (21.9) | 61.6% | 99.6% | 0.378 |
| mn04-int8 | asc_8k | fixed | 1/h | 23.3% | 25.6% | 0.3 (1) | office 4.6 (21.9) | 61.6% | 99.6% | 0.378 |
| mn04-int8 | asc_8k | fixed | 3/h | 30.6% | 35.5% | 4.0 (13) | office 32.3 (60.7) | 64.8% | 96.8% | 0.465 |
| mn04-int8 | asc_8k | fixed | 6/h | 32.9% | 38.9% | 5.5 (18) | office 32.3 (60.7) | 65.5% | 94.7% | 0.488 |
| mn04-int8 | asc_8k | fixed | 12/h | 36.1% | 44.2% | 11.1 (36) | office 64.6 (101.0) | 66.4% | 91.6% | 0.518 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 54.4% | 61.8% | 0.3 (4) | home 0.3 (0.7) | 77.2% | 99.9% | 0.704 |
| mn04-int8 | sins_8k | one-shot | 1/h | 56.2% | 63.5% | 0.4 (6) | home 0.4 (0.9) | 78.0% | 99.9% | 0.719 |
| mn04-int8 | sins_8k | one-shot | 3/h | 70.9% | 82.2% | 2.0 (27) | home 2.0 (2.7) | 85.2% | 99.3% | 0.827 |
| mn04-int8 | sins_8k | one-shot | 6/h | 76.0% | 88.4% | 6.3 (86) | home 6.3 (7.6) | 87.3% | 98.2% | 0.857 |
| mn04-int8 | sins_8k | one-shot | 12/h | 80.9% | 91.3% | 9.2 (125) | home 9.2 (10.7) | 89.2% | 97.2% | 0.883 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 63.1% | 77.0% | 1.3 (17) | home 1.3 (1.9) | 81.4% | 99.5% | 0.772 |
| mn04-int8 | sins_8k | n-shots | 1/h | 66.7% | 80.3% | 1.2 (16) | home 1.2 (1.8) | 83.2% | 99.7% | 0.799 |
| mn04-int8 | sins_8k | n-shots | 3/h | 75.3% | 86.0% | 2.4 (33) | home 2.4 (3.2) | 87.4% | 99.4% | 0.857 |
| mn04-int8 | sins_8k | n-shots | 6/h | 79.9% | 90.5% | 5.7 (78) | home 5.7 (6.9) | 89.5% | 98.8% | 0.883 |
| mn04-int8 | sins_8k | n-shots | 12/h | 83.5% | 92.4% | 10.5 (143) | home 10.5 (12.1) | 90.8% | 97.8% | 0.901 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 51.3% | 69.0% | 0.4 (5) | home 0.4 (0.8) | 75.6% | 99.8% | 0.678 |
| mn04-int8 | sins_8k | fixed | 1/h | 58.6% | 73.4% | 0.7 (10) | home 0.7 (1.2) | 79.3% | 99.8% | 0.739 |
| mn04-int8 | sins_8k | fixed | 3/h | 67.0% | 79.9% | 3.4 (46) | home 3.4 (4.3) | 83.3% | 99.5% | 0.801 |
| mn04-int8 | sins_8k | fixed | 6/h | 72.6% | 83.5% | 5.2 (70) | home 5.2 (6.3) | 85.8% | 98.7% | 0.836 |
| mn04-int8 | sins_8k | fixed | 12/h | 76.2% | 85.6% | 10.5 (142) | home 10.5 (12.0) | 87.0% | 97.1% | 0.854 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_8k | 0.5/h | 8.0% / 0.3 | 15.5% / 1.2 | 13.1% / 0.6 |
| mn02 | asc_8k | 1/h | 8.0% / 0.3 | 15.5% / 1.2 | 13.1% / 0.6 |
| mn02 | asc_8k | 3/h | 14.0% / 1.8 | 21.5% / 4.6 | 18.7% / 4.3 |
| mn02 | asc_8k | 6/h | 24.4% / 4.9 | 27.4% / 5.8 | 23.6% / 5.2 |
| mn02 | asc_8k | 12/h | 29.6% / 12.3 | 32.3% / 12.0 | 28.0% / 7.4 |
| mn02 | asc_full | 0.5/h | 8.3% / 0.9 | 17.3% / 1.2 | 13.6% / 0.9 |
| mn02 | asc_full | 1/h | 8.3% / 0.9 | 17.3% / 1.2 | 13.6% / 0.9 |
| mn02 | asc_full | 3/h | 15.7% / 2.8 | 24.0% / 4.0 | 21.8% / 2.8 |
| mn02 | asc_full | 6/h | 25.3% / 9.2 | 29.3% / 6.2 | 25.1% / 4.9 |
| mn02 | asc_full | 12/h | 32.0% / 14.2 | 34.6% / 15.4 | 30.0% / 11.1 |
| mn02 | sins_8k | 0.5/h | 60.6% / 1.2 | 63.1% / 3.3 | 49.5% / 2.1 |
| mn02 | sins_8k | 1/h | 60.6% / 1.2 | 68.7% / 4.7 | 57.4% / 4.2 |
| mn02 | sins_8k | 3/h | 68.3% / 3.0 | 73.3% / 6.3 | 61.5% / 6.3 |
| mn02 | sins_8k | 6/h | 74.3% / 5.7 | 76.4% / 8.8 | 64.9% / 8.7 |
| mn02 | sins_8k | 12/h | 79.0% / 10.2 | 80.9% / 13.4 | 69.2% / 14.6 |
| mn02-int8 | asc_8k | 0.5/h | 11.4% / 0.9 | 13.9% / 0.3 | 11.9% / 0.0 |
| mn02-int8 | asc_8k | 1/h | 11.4% / 0.9 | 13.9% / 0.3 | 11.9% / 0.0 |
| mn02-int8 | asc_8k | 3/h | 14.5% / 2.5 | 17.6% / 1.5 | 15.4% / 1.8 |
| mn02-int8 | asc_8k | 6/h | 22.1% / 5.5 | 23.7% / 5.2 | 19.1% / 3.4 |
| mn02-int8 | asc_8k | 12/h | 27.9% / 11.4 | 27.3% / 9.8 | 22.6% / 7.7 |
| mn02-int8 | asc_full | 0.5/h | 7.1% / 0.3 | 13.7% / 0.0 | 11.5% / 0.0 |
| mn02-int8 | asc_full | 1/h | 7.1% / 0.3 | 13.7% / 0.0 | 11.5% / 0.0 |
| mn02-int8 | asc_full | 3/h | 12.8% / 2.8 | 18.8% / 1.5 | 16.7% / 1.5 |
| mn02-int8 | asc_full | 6/h | 19.5% / 5.8 | 23.4% / 4.3 | 21.0% / 3.7 |
| mn02-int8 | asc_full | 12/h | 27.2% / 12.6 | 28.0% / 9.8 | 23.3% / 6.2 |
| mn02-int8 | sins_8k | 0.5/h | 50.2% / 0.7 | 57.3% / 2.1 | 46.0% / 2.3 |
| mn02-int8 | sins_8k | 1/h | 52.0% / 1.1 | 62.9% / 3.3 | 52.5% / 3.1 |
| mn02-int8 | sins_8k | 3/h | 63.4% / 3.1 | 68.7% / 6.9 | 55.4% / 5.0 |
| mn02-int8 | sins_8k | 6/h | 67.9% / 4.0 | 72.4% / 8.2 | 59.3% / 8.0 |
| mn02-int8 | sins_8k | 12/h | 74.5% / 8.8 | 76.7% / 11.3 | 62.5% / 10.5 |
| mn04 | asc_8k | 0.5/h | 19.3% / 1.2 | 28.2% / 1.2 | 28.4% / 0.9 |
| mn04 | asc_8k | 1/h | 19.3% / 1.2 | 28.2% / 1.2 | 28.4% / 0.9 |
| mn04 | asc_8k | 3/h | 27.2% / 1.8 | 36.0% / 2.2 | 33.3% / 4.0 |
| mn04 | asc_8k | 6/h | 40.2% / 5.2 | 43.4% / 6.8 | 37.6% / 7.4 |
| mn04 | asc_8k | 12/h | 44.6% / 11.1 | 46.7% / 11.7 | 40.1% / 9.2 |
| mn04 | asc_full | 0.5/h | 21.3% / 1.8 | 32.8% / 0.9 | 27.9% / 0.6 |
| mn04 | asc_full | 1/h | 21.3% / 1.8 | 32.8% / 0.9 | 27.9% / 0.6 |
| mn04 | asc_full | 3/h | 31.7% / 3.4 | 40.3% / 2.5 | 35.9% / 2.5 |
| mn04 | asc_full | 6/h | 42.8% / 7.4 | 46.7% / 5.2 | 41.3% / 4.6 |
| mn04 | asc_full | 12/h | 47.7% / 10.2 | 49.9% / 9.8 | 44.0% / 7.4 |
| mn04 | sins_8k | 0.5/h | 50.9% / 0.3 | 56.2% / 0.7 | 50.7% / 0.7 |
| mn04 | sins_8k | 1/h | 51.3% / 0.5 | 62.9% / 2.1 | 60.5% / 2.6 |
| mn04 | sins_8k | 3/h | 68.9% / 2.8 | 72.6% / 2.0 | 67.0% / 3.3 |
| mn04 | sins_8k | 6/h | 75.3% / 4.0 | 77.2% / 3.8 | 70.9% / 5.8 |
| mn04 | sins_8k | 12/h | 81.0% / 8.2 | 80.7% / 8.7 | 74.4% / 10.9 |
| mn04-int8 | asc_8k | 0.5/h | 21.3% / 1.8 | 30.5% / 1.5 | 23.3% / 0.3 |
| mn04-int8 | asc_8k | 1/h | 21.3% / 1.8 | 30.5% / 1.5 | 23.3% / 0.3 |
| mn04-int8 | asc_8k | 3/h | 30.4% / 4.9 | 34.2% / 3.4 | 30.6% / 4.0 |
| mn04-int8 | asc_8k | 6/h | 37.9% / 6.8 | 38.7% / 6.8 | 32.9% / 5.5 |
| mn04-int8 | asc_8k | 12/h | 43.3% / 13.8 | 43.6% / 12.0 | 36.1% / 11.1 |
| mn04-int8 | asc_full | 0.5/h | 19.6% / 1.5 | 29.8% / 1.5 | 23.7% / 0.6 |
| mn04-int8 | asc_full | 1/h | 19.6% / 1.5 | 29.8% / 1.5 | 23.7% / 0.6 |
| mn04-int8 | asc_full | 3/h | 30.3% / 3.1 | 35.4% / 2.2 | 32.8% / 3.1 |
| mn04-int8 | asc_full | 6/h | 39.9% / 8.6 | 42.3% / 8.0 | 35.2% / 7.1 |
| mn04-int8 | asc_full | 12/h | 46.0% / 15.4 | 47.1% / 17.8 | 38.3% / 9.5 |
| mn04-int8 | sins_8k | 0.5/h | 54.4% / 0.3 | 63.1% / 1.3 | 51.3% / 0.4 |
| mn04-int8 | sins_8k | 1/h | 56.2% / 0.4 | 66.7% / 1.2 | 58.6% / 0.7 |
| mn04-int8 | sins_8k | 3/h | 70.9% / 2.0 | 75.3% / 2.4 | 67.0% / 3.4 |
| mn04-int8 | sins_8k | 6/h | 76.0% / 6.3 | 79.9% / 5.7 | 72.6% / 5.2 |
| mn04-int8 | sins_8k | 12/h | 80.9% / 9.2 | 83.5% / 10.5 | 76.2% / 10.5 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.4% | 0.4% | 0.0% | 1.61 s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 1.8% | 1.8% | 0.4% | 1.23 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 8.4% | 12.8% | 5.1% | 0.78 s | 0.00 (0) | - | baby_cry 3%, siren 2%, shout_yell 2% |
| alarm | 1-of-1 | 51 | 9.8% | 9.8% | 5.9% | 0.80 s | 0.31 (1) | Buzzer, Beep, bleep | - |
| baby_cry | 1-of-1 | 120 | 30.0% | 32.5% | 5.8% | 1.89 s | 0.00 (0) | - | scream 8%, explosion 1% |
| siren | 1-of-1 | 141 | 12.1% | 17.0% | 1.4% | 1.45 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | gunshot 3%, scream 1% |
| fire | 1-of-1 | 255 | 4.7% | 4.7% | 0.4% | 2.40 s | 0.31 (1) | - | - |
| fireworks | 1-of-1 | 210 | 4.3% | 4.3% | 1.0% | 2.59 s | 0.00 (0) | - | fire 0% |
| dog_bark | 1-of-1 | 243 | 20.2% | 20.6% | 10.3% | 0.98 s | 0.00 (0) | - | alarm 0% |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 1% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 1.8% | 1.8% | 0.4% | 1.23 s | 0.00 (0) | Glass | - |
| scream | 2-of-3 | 273 | 19.0% | 27.1% | 1.1% | 1.33 s | 0.00 (0) | - | siren 8%, alarm 2%, explosion 1% |
| alarm | 8-of-10 | 51 | 41.2% | 52.9% | 0.0% | 4.06 s | 0.00 (0) | Buzzer, Beep, bleep | siren 12% |
| baby_cry | 4-of-5 | 120 | 34.2% | 44.2% | 0.0% | 2.70 s | 0.00 (0) | - | scream 22%, explosion 1%, fireworks 1% |
| siren | 4-of-6 | 141 | 48.2% | 48.2% | 0.0% | 2.46 s | 0.00 (0) | - | alarm 16%, dog_bark 1% |
| shout_yell | 3-of-4 | 69 | 1.4% | 7.2% | 0.0% | 2.33 s | 0.00 (0) | - | scream 4%, baby_cry 1% |
| fire | 3-of-4 | 255 | 4.3% | 4.3% | 0.0% | 2.39 s | 0.92 (3) | - | - |
| fireworks | 2-of-2 | 210 | 13.3% | 13.3% | 2.4% | 2.87 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-6 | 243 | 42.0% | 42.0% | 0.0% | 2.36 s | 0.00 (0) | - | scream 0% |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 1% |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 2-of-2 | 279 | 0.7% | 0.7% | 0.4% | 1.74 s | 0.00 (0) | Glass | - |
| scream | 4-of-5 | 273 | 4.8% | 11.7% | 0.0% | 2.38 s | 0.00 (0) | - | siren 7%, baby_cry 1%, alarm 0% |
| alarm | 4-of-5 | 51 | 11.8% | 23.5% | 0.0% | 1.97 s | 0.00 (0) | Buzzer, Beep, bleep | siren 12% |
| baby_cry | 4-of-5 | 120 | 34.2% | 38.3% | 0.0% | 2.70 s | 0.00 (0) | - | scream 15%, fireworks 1%, dog_bark 1% |
| siren | 4-of-5 | 141 | 47.5% | 47.5% | 0.0% | 2.46 s | 0.00 (0) | - | alarm 6%, dog_bark 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 3%, baby_cry 1% |
| fire | 4-of-5 | 255 | 4.3% | 4.3% | 0.0% | 3.49 s | 0.62 (2) | - | - |
| fireworks | 2-of-2 | 210 | 13.3% | 13.3% | 2.4% | 2.87 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-5 | 243 | 37.4% | 37.4% | 0.0% | 2.17 s | 0.00 (0) | - | - |

### mn02, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 4.3% | 4.3% | 3.2% | 0.82 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 7.7% | 11.7% | 4.0% | 0.92 s | 0.00 (0) | - | baby_cry 3%, shout_yell 3%, siren 1% |
| alarm | 1-of-1 | 51 | 3.9% | 3.9% | 0.0% | 2.61 s | 0.00 (0) | - | - |
| baby_cry | 1-of-1 | 120 | 37.5% | 38.3% | 4.2% | 2.25 s | 0.00 (0) | - | scream 4%, shout_yell 1% |
| siren | 1-of-1 | 141 | 8.5% | 10.6% | 1.4% | 1.76 s | 0.00 (0) | - | alarm 2% |
| shout_yell | 1-of-1 | 69 | 0.0% | 8.7% | 0.0% | nan s | 0.00 (0) | - | baby_cry 6%, gunshot 1%, scream 1% |
| fire | 1-of-1 | 255 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| fireworks | 1-of-1 | 210 | 1.9% | 1.9% | 0.0% | 2.48 s | 0.00 (0) | - | - |
| dog_bark | 1-of-1 | 243 | 23.0% | 23.0% | 11.9% | 0.98 s | 0.00 (0) | - | - |

### mn02, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 4.3% | 4.3% | 3.2% | 0.82 s | 0.00 (0) | Glass | - |
| scream | 3-of-4 | 273 | 11.7% | 18.3% | 0.0% | 1.86 s | 0.00 (0) | - | siren 5%, alarm 3%, baby_cry 2% |
| alarm | 8-of-10 | 51 | 39.2% | 43.1% | 0.0% | 3.95 s | 0.31 (1) | - | siren 4% |
| baby_cry | 4-of-5 | 120 | 42.5% | 46.7% | 0.0% | 2.65 s | 0.00 (0) | - | scream 17%, dog_bark 1% |
| siren | 6-of-8 | 141 | 42.6% | 42.6% | 0.0% | 3.38 s | 0.00 (0) | - | alarm 23%, dog_bark 1% |
| shout_yell | 2-of-2 | 69 | 1.4% | 8.7% | 0.0% | 2.33 s | 0.00 (0) | - | scream 3%, baby_cry 3%, gunshot 1% |
| fire | 2-of-3 | 255 | 0.4% | 1.2% | 0.0% | 1.70 s | 0.62 (2) | - | alarm 0%, siren 0% |
| fireworks | 2-of-2 | 210 | 4.8% | 5.2% | 0.5% | 3.13 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-6 | 243 | 44.0% | 44.0% | 0.0% | 2.14 s | 0.00 (0) | - | - |

### mn02, asc_8k, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 2-of-2 | 279 | 0.7% | 0.7% | 0.0% | 1.21 s | 0.00 (0) | Glass | - |
| scream | 4-of-5 | 273 | 8.1% | 15.0% | 0.0% | 2.38 s | 0.00 (0) | - | siren 6%, baby_cry 2%, shout_yell 1% |
| alarm | 4-of-5 | 51 | 11.8% | 25.5% | 0.0% | 2.13 s | 0.00 (0) | - | siren 12%, scream 2% |
| baby_cry | 4-of-5 | 120 | 42.5% | 47.5% | 0.0% | 2.65 s | 0.00 (0) | - | scream 20%, dog_bark 1% |
| siren | 4-of-5 | 141 | 44.0% | 44.0% | 0.0% | 2.46 s | 0.00 (0) | - | alarm 7%, dog_bark 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | baby_cry 3%, scream 1% |
| fire | 4-of-5 | 255 | 0.8% | 0.8% | 0.0% | 2.83 s | 0.31 (1) | - | - |
| fireworks | 2-of-2 | 210 | 4.8% | 4.8% | 0.5% | 3.13 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-5 | 243 | 39.1% | 39.1% | 0.0% | 2.09 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 68.7% | 71.6% | 53.5% | 0.60 s | 0.15 (2) | - | fireworks 8%, fire 5%, explosion 2% |
| explosion | 1-of-1 | 18 | 50.0% | 61.1% | 16.7% | 1.58 s | 0.15 (2) | - | gunshot 11%, fire 11% |
| glass_break | 1-of-1 | 279 | 48.7% | 68.1% | 35.8% | 0.73 s | 0.07 (1) | - | gunshot 28%, fire 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 65.2% | 90.8% | 55.7% | 0.77 s | 0.00 (0) | - | siren 37%, baby_cry 30%, shout_yell 12% |
| alarm | 1-of-1 | 51 | 39.2% | 62.7% | 23.5% | 0.75 s | 0.07 (1) | Alarm | siren 24%, dog_bark 4% |
| baby_cry | 1-of-1 | 120 | 90.8% | 100.0% | 19.2% | 1.44 s | 0.07 (1) | - | scream 42%, dog_bark 13%, siren 7% |
| siren | 1-of-1 | 141 | 85.1% | 88.7% | 31.2% | 1.13 s | 0.15 (2) | - | dog_bark 8%, alarm 7%, scream 3% |
| shout_yell | 1-of-1 | 69 | 10.1% | 24.6% | 2.9% | 1.35 s | 0.15 (2) | - | baby_cry 10%, scream 6%, gunshot 4% |
| fire | 1-of-1 | 255 | 41.2% | 48.6% | 10.6% | 1.60 s | 0.22 (3) | - | gunshot 10%, fireworks 4%, explosion 3% |
| fireworks | 1-of-1 | 210 | 63.8% | 76.7% | 21.9% | 1.40 s | 0.15 (2) | - | gunshot 30%, fire 20%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 69.1% | 69.1% | 42.4% | 0.79 s | 0.00 (0) | - | scream 2%, baby_cry 0% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 68.7% | 74.5% | 53.5% | 0.60 s | 0.15 (2) | - | fireworks 14%, fire 9%, glass_break 5% |
| explosion | 1-of-1 | 18 | 50.0% | 66.7% | 16.7% | 1.58 s | 0.15 (2) | - | fire 17%, gunshot 11%, glass_break 11% |
| glass_break | 2-of-3 | 279 | 65.6% | 77.8% | 29.0% | 1.03 s | 0.22 (3) | - | gunshot 28%, fire 4%, fireworks 1% |
| scream | 1-of-1 | 273 | 65.2% | 80.6% | 55.7% | 0.77 s | 0.00 (0) | - | siren 31%, baby_cry 13%, shout_yell 12% |
| alarm | 2-of-2 | 51 | 35.3% | 70.6% | 9.8% | 1.09 s | 1.03 (14) | Alarm | siren 41% |
| baby_cry | 4-of-5 | 120 | 83.3% | 96.7% | 0.0% | 2.32 s | 0.00 (0) | - | scream 42%, dog_bark 14%, siren 7% |
| siren | 4-of-6 | 141 | 98.6% | 98.6% | 0.0% | 2.32 s | 1.69 (23) | - | alarm 12%, fire 9%, dog_bark 8% |
| shout_yell | 1-of-1 | 69 | 10.1% | 21.7% | 2.9% | 1.35 s | 0.15 (2) | - | scream 6%, baby_cry 6%, gunshot 4% |
| fire | 3-of-4 | 255 | 57.3% | 62.7% | 0.0% | 1.92 s | 0.66 (9) | - | gunshot 10%, fireworks 4%, explosion 3% |
| fireworks | 2-of-2 | 210 | 72.4% | 82.4% | 21.9% | 1.41 s | 0.74 (10) | - | fire 32%, gunshot 30%, explosion 2% |
| dog_bark | 2-of-3 | 243 | 85.2% | 85.2% | 24.3% | 1.16 s | 0.07 (1) | - | scream 2%, siren 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 48.6% | 57.6% | 24.3% | 1.01 s | 0.07 (1) | - | fireworks 14%, glass_break 6%, fire 5% |
| explosion | 2-of-2 | 18 | 50.0% | 66.7% | 5.6% | 1.78 s | 0.07 (1) | - | fire 17%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 65.9% | 70.3% | 30.8% | 1.03 s | 0.29 (4) | - | gunshot 10%, fire 1%, fireworks 1% |
| scream | 4-of-5 | 273 | 27.8% | 49.5% | 0.0% | 2.11 s | 0.07 (1) | - | siren 31%, baby_cry 13%, dog_bark 2% |
| alarm | 4-of-5 | 51 | 29.4% | 68.6% | 0.0% | 2.02 s | 0.81 (11) | Alarm | siren 41%, scream 6%, dog_bark 2% |
| baby_cry | 4-of-5 | 120 | 83.3% | 90.0% | 0.0% | 2.32 s | 0.00 (0) | - | scream 32%, dog_bark 8%, siren 8% |
| siren | 4-of-5 | 141 | 95.0% | 95.7% | 0.0% | 2.28 s | 1.55 (21) | - | alarm 9%, fire 7%, dog_bark 4% |
| shout_yell | 4-of-5 | 69 | 1.4% | 11.6% | 0.0% | 2.35 s | 0.15 (2) | - | baby_cry 6%, scream 4%, gunshot 3% |
| fire | 4-of-5 | 255 | 51.8% | 56.5% | 0.0% | 2.38 s | 0.37 (5) | - | fireworks 4%, gunshot 3%, siren 2% |
| fireworks | 2-of-2 | 210 | 72.4% | 78.6% | 21.9% | 1.41 s | 0.74 (10) | - | fire 26%, gunshot 20%, glass_break 1% |
| dog_bark | 4-of-5 | 243 | 70.4% | 71.2% | 0.0% | 2.18 s | 0.44 (6) | - | scream 1%, siren 1% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.8% | 37.4% | 20.6% | 0.64 s | 0.31 (1) | - | fireworks 14% |
| explosion | 1-of-1 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | fireworks 6% |
| glass_break | 1-of-1 | 279 | 15.8% | 19.4% | 11.8% | 0.79 s | 0.00 (0) | - | gunshot 4%, fireworks 1% |
| scream | 1-of-1 | 273 | 22.7% | 27.5% | 18.7% | 0.78 s | 0.00 (0) | Battle cry | shout_yell 10%, baby_cry 2%, siren 2% |
| alarm | 1-of-1 | 51 | 0.0% | 9.8% | 0.0% | nan s | 0.00 (0) | - | siren 10% |
| baby_cry | 1-of-1 | 120 | 52.5% | 55.8% | 7.5% | 1.92 s | 0.00 (0) | - | scream 8% |
| siren | 1-of-1 | 141 | 41.1% | 41.8% | 3.5% | 1.92 s | 0.00 (0) | - | shout_yell 1%, fireworks 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 2.9% | 0.0% | 1.55 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.9% | 8.2% | 0.4% | 2.81 s | 0.62 (2) | - | gunshot 2%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 41.9% | 44.8% | 23.3% | 0.81 s | 0.92 (3) | - | gunshot 6%, glass_break 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 2.1% | 2.1% | 1.2% | 0.61 s | 0.00 (0) | - | - |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.8% | 38.3% | 20.6% | 0.64 s | 0.31 (1) | - | fireworks 18%, explosion 0% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11% |
| glass_break | 1-of-1 | 279 | 15.8% | 19.4% | 11.8% | 0.79 s | 0.00 (0) | - | gunshot 4%, fireworks 1% |
| scream | 2-of-3 | 273 | 43.2% | 47.6% | 19.4% | 1.04 s | 0.00 (0) | Battle cry | shout_yell 10%, siren 7%, baby_cry 0% |
| alarm | 6-of-8 | 51 | 11.8% | 23.5% | 0.0% | 3.79 s | 0.00 (0) | - | siren 12% |
| baby_cry | 4-of-5 | 120 | 39.2% | 50.8% | 0.0% | 2.70 s | 0.00 (0) | - | scream 30% |
| siren | 4-of-6 | 141 | 75.2% | 75.2% | 0.0% | 2.48 s | 0.00 (0) | - | dog_bark 1%, shout_yell 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 8.7% | 0.0% | 1.55 s | 0.00 (0) | - | scream 9%, baby_cry 1% |
| fire | 2-of-3 | 255 | 4.7% | 7.5% | 0.4% | 2.64 s | 0.62 (2) | - | gunshot 2%, siren 0%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 40.0% | 42.4% | 17.1% | 1.41 s | 0.00 (0) | - | gunshot 6%, glass_break 0% |
| dog_bark | 4-of-6 | 243 | 55.6% | 56.0% | 0.0% | 2.14 s | 0.00 (0) | - | scream 0% |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.9% | 35.0% | 17.7% | 0.87 s | 0.00 (0) | - | fireworks 18%, explosion 0% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | fireworks 11%, gunshot 6% |
| glass_break | 2-of-2 | 279 | 5.7% | 7.5% | 1.4% | 1.13 s | 0.00 (0) | - | gunshot 1%, fireworks 1% |
| scream | 4-of-5 | 273 | 21.2% | 27.1% | 0.0% | 2.12 s | 0.00 (0) | Battle cry | siren 6%, dog_bark 1%, baby_cry 0% |
| alarm | 4-of-5 | 51 | 11.8% | 25.5% | 0.0% | 2.15 s | 0.00 (0) | - | siren 12%, scream 2% |
| baby_cry | 4-of-5 | 120 | 39.2% | 52.5% | 0.0% | 2.70 s | 0.00 (0) | - | scream 28%, dog_bark 2% |
| siren | 4-of-5 | 141 | 73.8% | 73.8% | 0.0% | 2.47 s | 0.00 (0) | - | dog_bark 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 7.2% | 0.0% | nan s | 0.00 (0) | - | scream 6%, baby_cry 1% |
| fire | 4-of-5 | 255 | 6.3% | 7.1% | 0.0% | 3.07 s | 0.62 (2) | - | siren 0%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 40.0% | 41.0% | 17.1% | 1.41 s | 0.00 (0) | - | gunshot 3%, scream 0% |
| dog_bark | 4-of-5 | 243 | 56.4% | 56.8% | 0.0% | 2.12 s | 0.00 (0) | - | scream 0% |

### mn04, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 18.9% | 23.5% | 13.2% | 0.76 s | 0.31 (1) | - | fireworks 6% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 11.8% | 14.0% | 9.3% | 0.75 s | 0.31 (1) | Glass, Chink, clink | gunshot 2%, fireworks 0% |
| scream | 1-of-1 | 273 | 24.5% | 31.5% | 19.0% | 0.78 s | 0.00 (0) | - | shout_yell 10%, baby_cry 4%, siren 3% |
| alarm | 1-of-1 | 51 | 19.6% | 31.4% | 9.8% | 0.99 s | 0.00 (0) | Alarm | siren 8%, glass_break 2%, scream 2% |
| baby_cry | 1-of-1 | 120 | 65.8% | 69.2% | 13.3% | 1.96 s | 0.00 (0) | - | scream 11% |
| siren | 1-of-1 | 141 | 46.8% | 48.2% | 2.8% | 1.91 s | 0.00 (0) | - | alarm 4%, baby_cry 1%, shout_yell 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 7.2% | 0.0% | 1.63 s | 0.00 (0) | - | scream 3%, dog_bark 1% |
| fire | 1-of-1 | 255 | 0.0% | 0.8% | 0.0% | nan s | 0.31 (1) | - | gunshot 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 25.2% | 26.7% | 13.3% | 0.95 s | 0.31 (1) | - | gunshot 3% |
| dog_bark | 1-of-1 | 243 | 4.1% | 4.1% | 1.6% | 1.21 s | 0.00 (0) | - | - |

### mn04, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 27.6% | 31.7% | 16.5% | 0.94 s | 0.00 (0) | - | fireworks 8% |
| explosion | 1-of-1 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 1-of-1 | 279 | 11.8% | 15.8% | 9.3% | 0.75 s | 0.31 (1) | Glass, Chink, clink | gunshot 3%, fireworks 1% |
| scream | 3-of-4 | 273 | 28.2% | 35.2% | 0.0% | 1.57 s | 0.00 (0) | - | shout_yell 10%, siren 4%, alarm 0% |
| alarm | 2-of-3 | 51 | 23.5% | 33.3% | 11.8% | 1.08 s | 0.31 (1) | Alarm | siren 8%, glass_break 2% |
| baby_cry | 4-of-5 | 120 | 50.0% | 52.5% | 0.0% | 2.56 s | 0.00 (0) | - | scream 21% |
| siren | 4-of-6 | 141 | 62.4% | 63.8% | 0.0% | 2.58 s | 0.00 (0) | - | alarm 4%, shout_yell 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 5.8% | 0.0% | 1.63 s | 0.00 (0) | - | scream 1%, baby_cry 1% |
| fire | 2-of-2 | 255 | 1.6% | 4.3% | 0.4% | 3.17 s | 0.62 (2) | - | gunshot 2%, fireworks 1%, siren 0% |
| fireworks | 2-of-2 | 210 | 35.2% | 36.2% | 15.2% | 1.41 s | 0.00 (0) | - | gunshot 6% |
| dog_bark | 4-of-6 | 243 | 48.6% | 48.6% | 0.0% | 2.19 s | 0.00 (0) | - | - |

### mn04, asc_8k, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 26.7% | 30.9% | 16.5% | 0.92 s | 0.00 (0) | - | fireworks 8% |
| explosion | 2-of-2 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | gunshot 6% |
| glass_break | 2-of-2 | 279 | 5.7% | 9.3% | 3.2% | 0.98 s | 0.00 (0) | Glass, Chink, clink | gunshot 3%, fireworks 1% |
| scream | 4-of-5 | 273 | 23.1% | 25.6% | 0.0% | 2.06 s | 0.00 (0) | - | siren 3%, alarm 1%, baby_cry 0% |
| alarm | 4-of-5 | 51 | 25.5% | 33.3% | 0.0% | 2.06 s | 0.00 (0) | Alarm | siren 8% |
| baby_cry | 4-of-5 | 120 | 50.0% | 58.3% | 0.0% | 2.56 s | 0.00 (0) | - | scream 30%, dog_bark 1% |
| siren | 4-of-5 | 141 | 61.0% | 62.4% | 0.0% | 2.55 s | 0.00 (0) | - | alarm 3%, dog_bark 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 3%, baby_cry 1% |
| fire | 4-of-5 | 255 | 1.6% | 3.9% | 0.0% | 3.29 s | 0.62 (2) | - | gunshot 1%, fireworks 1%, siren 0% |
| fireworks | 2-of-2 | 210 | 35.2% | 36.2% | 15.2% | 1.41 s | 0.00 (0) | - | gunshot 5% |
| dog_bark | 4-of-5 | 243 | 65.8% | 65.8% | 0.0% | 2.12 s | 0.31 (1) | - | scream 0% |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 16.5% | 44.9% | 8.2% | 1.01 s | 0.00 (0) | - | fireworks 25%, glass_break 10%, explosion 3% |
| explosion | 1-of-1 | 18 | 77.8% | 77.8% | 44.4% | 0.98 s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 60.2% | 61.6% | 48.0% | 0.75 s | 0.07 (1) | - | fireworks 2%, gunshot 1%, alarm 1% |
| scream | 1-of-1 | 273 | 45.1% | 66.7% | 35.2% | 0.79 s | 0.00 (0) | - | alarm 20%, shout_yell 15%, siren 10% |
| alarm | 1-of-1 | 51 | 76.5% | 84.3% | 43.1% | 0.83 s | 0.22 (3) | Alarm | siren 22% |
| baby_cry | 1-of-1 | 120 | 86.7% | 90.0% | 15.8% | 1.66 s | 0.00 (0) | - | scream 8%, alarm 6%, siren 2% |
| siren | 1-of-1 | 141 | 90.1% | 90.8% | 13.5% | 1.32 s | 0.15 (2) | - | alarm 39%, shout_yell 3%, scream 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 10.1% | 2.9% | 0.89 s | 0.07 (1) | - | alarm 4%, baby_cry 3% |
| fire | 1-of-1 | 255 | 3.5% | 18.8% | 0.4% | 2.40 s | 0.00 (0) | - | fireworks 7%, explosion 5%, alarm 2% |
| fireworks | 1-of-1 | 210 | 87.1% | 87.1% | 42.4% | 1.01 s | 0.00 (0) | - | explosion 4%, gunshot 2%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 68.3% | 68.3% | 40.7% | 0.79 s | 0.00 (0) | Dog | - |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 28.0% | 81.5% | 8.6% | 1.16 s | 0.00 (0) | - | fireworks 63%, explosion 41%, glass_break 23% |
| explosion | 2-of-3 | 18 | 100.0% | 100.0% | 61.1% | 0.92 s | 0.66 (9) | - | fireworks 67%, glass_break 39%, gunshot 11% |
| glass_break | 2-of-3 | 279 | 67.4% | 68.8% | 23.7% | 1.08 s | 0.22 (3) | - | fireworks 8%, explosion 5%, gunshot 1% |
| scream | 3-of-4 | 273 | 60.1% | 70.3% | 0.0% | 1.49 s | 0.07 (1) | - | alarm 20%, baby_cry 16%, shout_yell 15% |
| alarm | 1-of-1 | 51 | 76.5% | 92.2% | 43.1% | 0.83 s | 0.22 (3) | Alarm | siren 33% |
| baby_cry | 4-of-5 | 120 | 90.8% | 92.5% | 0.0% | 2.21 s | 0.00 (0) | - | scream 33%, alarm 6%, siren 3% |
| siren | 4-of-6 | 141 | 96.5% | 96.5% | 0.0% | 2.30 s | 0.29 (4) | - | alarm 39%, scream 4%, shout_yell 3% |
| shout_yell | 1-of-1 | 69 | 4.3% | 8.7% | 2.9% | 0.89 s | 0.07 (1) | - | alarm 4%, baby_cry 3%, siren 3% |
| fire | 3-of-4 | 255 | 29.0% | 72.5% | 0.0% | 2.38 s | 0.29 (4) | - | explosion 45%, fireworks 35%, glass_break 4% |
| fireworks | 2-of-3 | 210 | 91.9% | 93.8% | 46.7% | 0.99 s | 0.52 (7) | - | explosion 62%, glass_break 7%, gunshot 6% |
| dog_bark | 2-of-2 | 243 | 84.0% | 84.8% | 32.1% | 1.09 s | 0.07 (1) | Dog | explosion 1%, scream 0%, baby_cry 0% |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.9% | 79.8% | 8.6% | 1.14 s | 0.00 (0) | - | fireworks 60%, explosion 38%, glass_break 21% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 61.1% | 0.92 s | 0.52 (7) | - | fireworks 61%, glass_break 39%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 67.0% | 69.2% | 23.7% | 1.07 s | 0.22 (3) | - | fireworks 7%, explosion 4%, shout_yell 3% |
| scream | 4-of-5 | 273 | 43.6% | 48.0% | 0.0% | 1.97 s | 0.00 (0) | - | baby_cry 16%, siren 12%, alarm 8% |
| alarm | 4-of-5 | 51 | 76.5% | 90.2% | 0.0% | 2.02 s | 0.15 (2) | Alarm | siren 33% |
| baby_cry | 4-of-5 | 120 | 90.8% | 91.7% | 0.0% | 2.21 s | 0.00 (0) | - | scream 37%, dog_bark 4%, siren 3% |
| siren | 4-of-5 | 141 | 96.5% | 96.5% | 0.0% | 2.30 s | 0.22 (3) | - | alarm 33%, scream 5%, explosion 2% |
| shout_yell | 4-of-5 | 69 | 5.8% | 13.0% | 0.0% | 3.25 s | 0.00 (0) | - | scream 4%, baby_cry 3% |
| fire | 4-of-5 | 255 | 29.0% | 74.1% | 0.0% | 2.63 s | 0.22 (3) | - | explosion 40%, fireworks 30%, shout_yell 10% |
| fireworks | 2-of-2 | 210 | 91.4% | 94.8% | 46.7% | 0.98 s | 0.29 (4) | - | explosion 58%, shout_yell 9%, glass_break 7% |
| dog_bark | 4-of-5 | 243 | 86.0% | 86.4% | 0.0% | 2.03 s | 1.10 (15) | Dog | explosion 1%, scream 1%, baby_cry 0% |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 3.6% | 3.6% | 1.1% | 1.10 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 11.4% | 17.2% | 7.7% | 0.85 s | 0.00 (0) | - | baby_cry 5%, shout_yell 3%, siren 1% |
| alarm | 1-of-1 | 51 | 7.8% | 7.8% | 3.9% | 1.14 s | 0.00 (0) | - | - |
| baby_cry | 1-of-1 | 120 | 34.2% | 37.5% | 5.0% | 2.22 s | 0.31 (1) | - | scream 12%, shout_yell 2% |
| siren | 1-of-1 | 141 | 8.5% | 13.5% | 0.7% | 1.83 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 1%, baby_cry 1% |
| fire | 1-of-1 | 255 | 1.6% | 2.0% | 0.0% | 2.66 s | 0.00 (0) | - | alarm 0% |
| fireworks | 1-of-1 | 210 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| dog_bark | 1-of-1 | 243 | 13.6% | 13.6% | 6.2% | 1.26 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 3.6% | 3.6% | 1.1% | 1.10 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 11.4% | 17.6% | 7.7% | 0.85 s | 0.00 (0) | - | siren 5%, baby_cry 2%, shout_yell 2% |
| alarm | 4-of-6 | 51 | 11.8% | 13.7% | 0.0% | 2.17 s | 0.00 (0) | - | siren 2% |
| baby_cry | 4-of-5 | 120 | 44.2% | 47.5% | 0.0% | 2.81 s | 0.00 (0) | - | scream 12% |
| siren | 6-of-8 | 141 | 32.6% | 34.8% | 0.0% | 3.46 s | 0.00 (0) | - | alarm 9%, baby_cry 1% |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 1%, baby_cry 1% |
| fire | 1-of-1 | 255 | 1.6% | 1.6% | 0.0% | 2.66 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 3.3% | 3.3% | 0.5% | 3.12 s | 0.00 (0) | - | - |
| dog_bark | 3-of-4 | 243 | 42.4% | 42.4% | 0.0% | 2.14 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 2-of-2 | 279 | 2.2% | 2.2% | 0.0% | 1.42 s | 0.00 (0) | Glass | - |
| scream | 4-of-5 | 273 | 5.9% | 13.2% | 0.0% | 2.32 s | 0.00 (0) | - | siren 6%, baby_cry 2% |
| alarm | 4-of-5 | 51 | 9.8% | 19.6% | 0.0% | 2.00 s | 0.00 (0) | - | siren 10% |
| baby_cry | 4-of-5 | 120 | 44.2% | 48.3% | 0.0% | 2.81 s | 0.00 (0) | - | scream 12% |
| siren | 4-of-5 | 141 | 35.5% | 36.9% | 0.0% | 2.50 s | 0.00 (0) | - | alarm 9%, baby_cry 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 3%, baby_cry 1% |
| fire | 4-of-5 | 255 | 0.8% | 0.8% | 0.0% | 2.66 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 3.3% | 3.3% | 0.5% | 3.12 s | 0.00 (0) | - | - |
| dog_bark | 4-of-5 | 243 | 32.9% | 32.9% | 0.0% | 2.45 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 2.5% | 2.5% | 2.2% | 0.62 s | 0.00 (0) | - | - |
| scream | 1-of-1 | 273 | 12.5% | 25.6% | 7.7% | 0.87 s | 0.00 (0) | - | baby_cry 14%, shout_yell 5%, siren 0% |
| alarm | 1-of-1 | 51 | 13.7% | 15.7% | 2.0% | 2.00 s | 0.31 (1) | Buzzer | baby_cry 2% |
| baby_cry | 1-of-1 | 120 | 60.0% | 60.8% | 11.7% | 1.69 s | 0.31 (1) | - | scream 10%, shout_yell 2% |
| siren | 1-of-1 | 141 | 7.8% | 12.1% | 0.0% | 1.99 s | 0.00 (0) | - | alarm 4%, baby_cry 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 8.7% | 0.0% | 4.10 s | 0.00 (0) | - | baby_cry 6%, scream 1% |
| fire | 1-of-1 | 255 | 1.6% | 1.6% | 0.0% | 2.48 s | 0.00 (0) | - | - |
| fireworks | 1-of-1 | 210 | 1.0% | 1.0% | 0.0% | 2.90 s | 0.00 (0) | - | - |
| dog_bark | 1-of-1 | 243 | 32.1% | 32.1% | 13.6% | 1.41 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 2-of-2 | 279 | 3.2% | 3.2% | 1.1% | 1.12 s | 0.00 (0) | - | - |
| scream | 1-of-1 | 273 | 12.5% | 22.0% | 7.7% | 0.87 s | 0.00 (0) | - | siren 8%, baby_cry 3%, shout_yell 3% |
| alarm | 8-of-10 | 51 | 37.3% | 49.0% | 0.0% | 3.99 s | 0.00 (0) | Buzzer | siren 12% |
| baby_cry | 4-of-5 | 120 | 44.2% | 48.3% | 0.0% | 2.67 s | 0.00 (0) | - | scream 10%, shout_yell 1% |
| siren | 4-of-6 | 141 | 44.0% | 45.4% | 0.0% | 2.50 s | 0.00 (0) | - | alarm 20%, baby_cry 1% |
| shout_yell | 2-of-3 | 69 | 0.0% | 5.8% | 0.0% | nan s | 0.00 (0) | - | baby_cry 4%, scream 1% |
| fire | 1-of-1 | 255 | 1.6% | 1.6% | 0.0% | 2.48 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 2.9% | 3.8% | 0.5% | 3.33 s | 0.00 (0) | - | alarm 1% |
| dog_bark | 1-of-1 | 243 | 32.1% | 32.1% | 13.6% | 1.41 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_8k, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 2-of-2 | 279 | 3.2% | 3.2% | 1.1% | 1.12 s | 0.00 (0) | - | - |
| scream | 4-of-5 | 273 | 6.6% | 15.4% | 0.0% | 2.32 s | 0.00 (0) | - | siren 7%, baby_cry 3%, shout_yell 1% |
| alarm | 4-of-5 | 51 | 7.8% | 21.6% | 0.0% | 2.14 s | 0.00 (0) | Buzzer | siren 12%, scream 2% |
| baby_cry | 4-of-5 | 120 | 44.2% | 46.7% | 0.0% | 2.67 s | 0.00 (0) | - | scream 13% |
| siren | 4-of-5 | 141 | 43.3% | 44.7% | 0.0% | 2.49 s | 0.00 (0) | - | alarm 4%, baby_cry 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | baby_cry 4% |
| fire | 4-of-5 | 255 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 2.9% | 2.9% | 0.5% | 3.33 s | 0.00 (0) | - | - |
| dog_bark | 4-of-5 | 243 | 30.9% | 30.9% | 0.0% | 2.43 s | 0.00 (0) | Dog | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 60.1% | 60.9% | 44.0% | 0.60 s | 0.07 (1) | - | fireworks 4%, fire 2%, explosion 1% |
| explosion | 1-of-1 | 18 | 27.8% | 38.9% | 11.1% | 1.08 s | 0.07 (1) | - | gunshot 17% |
| glass_break | 1-of-1 | 279 | 40.9% | 58.8% | 29.4% | 0.73 s | 0.00 (0) | - | gunshot 25%, fire 2%, fireworks 1% |
| scream | 1-of-1 | 273 | 48.0% | 87.9% | 38.8% | 0.78 s | 0.00 (0) | - | siren 37%, baby_cry 36%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 41.2% | 64.7% | 41.2% | 0.63 s | 0.59 (8) | Alarm | siren 24%, dog_bark 6% |
| baby_cry | 1-of-1 | 120 | 93.3% | 99.2% | 27.5% | 1.33 s | 0.07 (1) | - | scream 26%, dog_bark 19%, siren 6% |
| siren | 1-of-1 | 141 | 81.6% | 84.4% | 30.5% | 1.14 s | 0.07 (1) | - | alarm 16%, dog_bark 6%, scream 3% |
| shout_yell | 1-of-1 | 69 | 2.9% | 24.6% | 1.4% | 1.33 s | 0.00 (0) | - | baby_cry 16%, dog_bark 6%, gunshot 4% |
| fire | 1-of-1 | 255 | 16.5% | 28.6% | 5.5% | 1.81 s | 0.15 (2) | - | gunshot 10%, fireworks 3%, explosion 2% |
| fireworks | 1-of-1 | 210 | 43.8% | 64.3% | 6.2% | 2.24 s | 0.15 (2) | - | gunshot 28%, fire 10%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 86.0% | 86.0% | 57.2% | 0.75 s | 0.00 (0) | Dog | scream 0%, baby_cry 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 60.1% | 65.0% | 44.0% | 0.60 s | 0.07 (1) | - | fireworks 8%, glass_break 6%, fire 5% |
| explosion | 1-of-1 | 18 | 27.8% | 44.4% | 11.1% | 1.08 s | 0.07 (1) | - | gunshot 17%, glass_break 11% |
| glass_break | 2-of-3 | 279 | 64.9% | 73.1% | 29.7% | 1.03 s | 0.15 (2) | - | gunshot 25%, fire 1%, alarm 0% |
| scream | 2-of-3 | 273 | 64.5% | 74.7% | 19.0% | 1.15 s | 0.37 (5) | - | baby_cry 15%, siren 12%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 41.2% | 68.6% | 41.2% | 0.63 s | 0.59 (8) | Alarm | siren 35%, dog_bark 6%, scream 2% |
| baby_cry | 4-of-5 | 120 | 86.7% | 96.7% | 0.0% | 2.28 s | 0.00 (0) | - | scream 52%, dog_bark 19%, gunshot 2% |
| siren | 6-of-8 | 141 | 93.6% | 93.6% | 0.0% | 3.26 s | 0.74 (10) | - | alarm 16%, dog_bark 6%, fire 5% |
| shout_yell | 1-of-1 | 69 | 2.9% | 27.5% | 1.4% | 1.33 s | 0.00 (0) | - | scream 14%, baby_cry 9%, dog_bark 6% |
| fire | 3-of-4 | 255 | 34.5% | 43.5% | 0.0% | 2.13 s | 0.37 (5) | - | gunshot 10%, fireworks 4%, glass_break 2% |
| fireworks | 2-of-2 | 210 | 63.3% | 77.1% | 15.7% | 1.83 s | 0.96 (13) | - | gunshot 28%, fire 24%, glass_break 6% |
| dog_bark | 1-of-1 | 243 | 86.0% | 86.4% | 57.2% | 0.75 s | 0.00 (0) | Dog | scream 2%, siren 0% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 33.7% | 41.6% | 16.0% | 1.02 s | 0.00 (0) | - | fireworks 8%, glass_break 5%, fire 5% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 0.0% | 2.74 s | 0.00 (0) | - | glass_break 11% |
| glass_break | 2-of-2 | 279 | 64.2% | 66.7% | 29.7% | 1.03 s | 0.15 (2) | - | gunshot 6%, fire 1%, fireworks 0% |
| scream | 4-of-5 | 273 | 25.3% | 46.5% | 0.0% | 2.10 s | 0.00 (0) | - | siren 27%, baby_cry 15%, shout_yell 4% |
| alarm | 4-of-5 | 51 | 33.3% | 70.6% | 0.0% | 2.05 s | 0.44 (6) | Alarm | siren 41%, scream 6%, dog_bark 2% |
| baby_cry | 4-of-5 | 120 | 86.7% | 90.8% | 0.0% | 2.28 s | 0.00 (0) | - | scream 34%, dog_bark 11%, siren 6% |
| siren | 4-of-5 | 141 | 95.0% | 96.5% | 0.0% | 2.33 s | 0.59 (8) | - | alarm 10%, dog_bark 8%, fire 6% |
| shout_yell | 4-of-5 | 69 | 1.4% | 15.9% | 0.0% | 2.35 s | 0.22 (3) | - | baby_cry 9%, scream 7%, gunshot 1% |
| fire | 4-of-5 | 255 | 38.4% | 43.1% | 0.0% | 2.42 s | 0.74 (10) | - | fireworks 4%, gunshot 3%, glass_break 2% |
| fireworks | 2-of-2 | 210 | 63.3% | 71.9% | 15.7% | 1.83 s | 0.96 (13) | - | fire 24%, gunshot 9%, glass_break 4% |
| dog_bark | 4-of-5 | 243 | 74.1% | 74.9% | 0.0% | 2.16 s | 0.00 (0) | Dog | scream 1%, siren 0% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 29.2% | 34.2% | 22.2% | 0.58 s | 0.31 (1) | - | fireworks 7% |
| explosion | 1-of-1 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 1-of-1 | 279 | 17.2% | 19.7% | 10.8% | 0.89 s | 0.00 (0) | - | gunshot 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 26.4% | 28.2% | 19.4% | 0.85 s | 0.00 (0) | - | baby_cry 1%, siren 1%, dog_bark 0% |
| alarm | 1-of-1 | 51 | 0.0% | 13.7% | 0.0% | nan s | 0.00 (0) | - | siren 12%, scream 2% |
| baby_cry | 1-of-1 | 120 | 51.7% | 58.3% | 6.7% | 2.14 s | 0.00 (0) | - | scream 13%, alarm 1% |
| siren | 1-of-1 | 141 | 39.0% | 40.4% | 1.4% | 2.41 s | 0.00 (0) | - | fireworks 1%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.92 (3) | - | scream 1% |
| fire | 1-of-1 | 255 | 1.6% | 2.7% | 0.0% | 2.42 s | 0.31 (1) | - | gunshot 0%, glass_break 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 26.7% | 28.6% | 11.4% | 1.81 s | 0.00 (0) | - | gunshot 4%, alarm 0% |
| dog_bark | 1-of-1 | 243 | 2.1% | 2.5% | 1.2% | 0.61 s | 0.00 (0) | - | baby_cry 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 29.2% | 37.4% | 22.2% | 0.58 s | 0.31 (1) | - | fireworks 16% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 17.2% | 19.7% | 10.8% | 0.89 s | 0.00 (0) | - | gunshot 3% |
| scream | 2-of-3 | 273 | 27.1% | 32.2% | 12.8% | 1.02 s | 0.00 (0) | - | siren 5%, baby_cry 1%, dog_bark 1% |
| alarm | 6-of-8 | 51 | 13.7% | 27.5% | 0.0% | 3.66 s | 0.00 (0) | - | siren 12%, scream 2% |
| baby_cry | 4-of-5 | 120 | 49.2% | 55.0% | 0.0% | 2.78 s | 0.00 (0) | - | scream 18%, dog_bark 2% |
| siren | 4-of-6 | 141 | 73.8% | 74.5% | 0.0% | 2.48 s | 0.00 (0) | - | dog_bark 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.92 (3) | - | scream 4%, baby_cry 1% |
| fire | 1-of-1 | 255 | 1.6% | 2.7% | 0.0% | 2.42 s | 0.31 (1) | - | gunshot 0%, glass_break 0%, fireworks 0% |
| fireworks | 2-of-3 | 210 | 33.8% | 34.3% | 13.3% | 1.36 s | 0.00 (0) | - | gunshot 4% |
| dog_bark | 4-of-6 | 243 | 52.7% | 53.1% | 0.0% | 2.19 s | 0.00 (0) | - | scream 0% |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 13.6% | 25.5% | 9.9% | 0.83 s | 0.00 (0) | - | fireworks 15%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11% |
| glass_break | 2-of-2 | 279 | 16.1% | 16.1% | 3.2% | 1.20 s | 0.00 (0) | - | - |
| scream | 4-of-5 | 273 | 8.8% | 15.0% | 0.0% | 2.16 s | 0.00 (0) | - | siren 5%, baby_cry 1%, dog_bark 1% |
| alarm | 4-of-5 | 51 | 5.9% | 17.6% | 0.0% | 2.79 s | 0.00 (0) | - | siren 12% |
| baby_cry | 4-of-5 | 120 | 49.2% | 50.8% | 0.0% | 2.78 s | 0.00 (0) | - | scream 7%, dog_bark 2% |
| siren | 4-of-5 | 141 | 70.9% | 72.3% | 0.0% | 2.46 s | 0.00 (0) | - | dog_bark 4%, glass_break 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.62 (2) | - | baby_cry 1% |
| fire | 4-of-5 | 255 | 1.2% | 1.6% | 0.0% | 4.02 s | 0.00 (0) | - | glass_break 0%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 31.4% | 32.4% | 13.3% | 1.50 s | 0.00 (0) | - | gunshot 2% |
| dog_bark | 4-of-5 | 243 | 48.6% | 48.6% | 0.0% | 2.14 s | 0.00 (0) | - | - |

### mn04-int8, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 25.1% | 31.7% | 18.9% | 0.64 s | 0.62 (2) | - | fireworks 8%, glass_break 3% |
| explosion | 1-of-1 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | gunshot 6% |
| glass_break | 1-of-1 | 279 | 11.8% | 15.8% | 7.2% | 0.84 s | 0.31 (1) | - | gunshot 5%, fireworks 1% |
| scream | 1-of-1 | 273 | 29.7% | 35.2% | 22.3% | 0.80 s | 0.00 (0) | - | baby_cry 4%, siren 4%, shout_yell 1% |
| alarm | 1-of-1 | 51 | 7.8% | 23.5% | 2.0% | 1.56 s | 0.00 (0) | - | siren 16% |
| baby_cry | 1-of-1 | 120 | 65.8% | 70.0% | 16.7% | 1.67 s | 0.00 (0) | - | scream 13%, shout_yell 1%, dog_bark 1% |
| siren | 1-of-1 | 141 | 53.2% | 54.6% | 5.7% | 1.54 s | 0.00 (0) | - | alarm 1%, gunshot 1%, fireworks 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 4.3% | 0.0% | 1.55 s | 0.00 (0) | - | scream 3%, baby_cry 1%, dog_bark 1% |
| fire | 1-of-1 | 255 | 0.8% | 1.6% | 0.0% | 2.96 s | 0.31 (1) | - | fireworks 1% |
| fireworks | 1-of-1 | 210 | 30.5% | 34.3% | 17.1% | 0.75 s | 0.62 (2) | - | gunshot 4%, glass_break 1%, alarm 0% |
| dog_bark | 1-of-1 | 243 | 2.5% | 3.3% | 1.6% | 0.59 s | 0.00 (0) | - | scream 0%, baby_cry 0% |

### mn04-int8, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 20.2% | 26.3% | 11.5% | 0.94 s | 0.00 (0) | - | fireworks 8%, glass_break 3% |
| explosion | 2-of-2 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | gunshot 6% |
| glass_break | 1-of-1 | 279 | 11.8% | 14.7% | 7.2% | 0.84 s | 0.31 (1) | - | gunshot 4%, fireworks 1% |
| scream | 2-of-3 | 273 | 49.8% | 53.1% | 20.9% | 1.05 s | 0.00 (0) | - | siren 5%, baby_cry 1%, shout_yell 1% |
| alarm | 4-of-6 | 51 | 15.7% | 31.4% | 0.0% | 2.24 s | 0.31 (1) | - | siren 14%, scream 2% |
| baby_cry | 4-of-5 | 120 | 55.8% | 63.3% | 0.0% | 2.65 s | 0.00 (0) | - | scream 28%, shout_yell 1% |
| siren | 3-of-4 | 141 | 70.9% | 71.6% | 0.0% | 2.25 s | 0.00 (0) | - | dog_bark 2%, alarm 1%, fireworks 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 11.6% | 0.0% | 1.55 s | 0.00 (0) | - | scream 12%, baby_cry 1% |
| fire | 2-of-2 | 255 | 0.4% | 1.6% | 0.0% | 3.31 s | 0.31 (1) | - | fireworks 1%, gunshot 0% |
| fireworks | 1-of-1 | 210 | 30.5% | 32.9% | 17.1% | 0.75 s | 0.62 (2) | - | gunshot 2%, glass_break 1% |
| dog_bark | 4-of-6 | 243 | 49.8% | 51.0% | 0.0% | 2.18 s | 0.00 (0) | - | scream 2% |

### mn04-int8, asc_8k, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 18.9% | 20.2% | 11.5% | 0.93 s | 0.00 (0) | - | fireworks 2% |
| explosion | 2-of-2 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | gunshot 6% |
| glass_break | 2-of-2 | 279 | 5.0% | 7.5% | 0.4% | 1.24 s | 0.00 (0) | - | gunshot 3% |
| scream | 4-of-5 | 273 | 12.1% | 18.3% | 0.0% | 2.06 s | 0.00 (0) | - | siren 5%, baby_cry 1%, dog_bark 1% |
| alarm | 4-of-5 | 51 | 15.7% | 27.5% | 0.0% | 2.24 s | 0.31 (1) | - | siren 12% |
| baby_cry | 4-of-5 | 120 | 55.8% | 56.7% | 0.0% | 2.65 s | 0.00 (0) | - | scream 11%, dog_bark 2% |
| siren | 4-of-5 | 141 | 68.8% | 69.5% | 0.0% | 2.50 s | 0.00 (0) | - | dog_bark 4%, alarm 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | baby_cry 1% |
| fire | 4-of-5 | 255 | 0.4% | 1.2% | 0.0% | 3.81 s | 0.00 (0) | - | gunshot 0%, siren 0% |
| fireworks | 2-of-2 | 210 | 20.0% | 21.9% | 10.5% | 0.99 s | 0.00 (0) | - | gunshot 2% |
| dog_bark | 4-of-5 | 243 | 55.6% | 55.6% | 0.0% | 2.14 s | 0.00 (0) | - | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 32.9% | 58.4% | 19.3% | 0.93 s | 0.15 (2) | - | fireworks 26%, glass_break 16%, explosion 4% |
| explosion | 1-of-1 | 18 | 83.3% | 83.3% | 16.7% | 1.23 s | 0.00 (0) | - | glass_break 22%, gunshot 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 60.2% | 63.1% | 43.7% | 0.81 s | 0.15 (2) | - | fireworks 3%, gunshot 2%, fire 1% |
| scream | 1-of-1 | 273 | 65.9% | 72.5% | 54.6% | 0.70 s | 0.00 (0) | - | shout_yell 13%, alarm 4%, siren 3% |
| alarm | 1-of-1 | 51 | 49.0% | 58.8% | 19.6% | 1.24 s | 0.00 (0) | Buzzer | siren 16% |
| baby_cry | 1-of-1 | 120 | 70.0% | 75.0% | 8.3% | 1.90 s | 0.00 (0) | - | scream 29%, alarm 1%, shout_yell 1% |
| siren | 1-of-1 | 141 | 87.9% | 87.9% | 7.8% | 1.49 s | 0.07 (1) | - | alarm 4%, scream 2%, shout_yell 2% |
| shout_yell | 1-of-1 | 69 | 5.8% | 7.2% | 2.9% | 1.21 s | 0.00 (0) | - | scream 1%, baby_cry 1% |
| fire | 1-of-1 | 255 | 21.2% | 35.7% | 9.4% | 1.26 s | 0.00 (0) | - | explosion 7%, fireworks 7%, glass_break 3% |
| fireworks | 1-of-1 | 210 | 77.6% | 78.1% | 37.6% | 1.02 s | 0.00 (0) | - | gunshot 7%, explosion 5%, glass_break 2% |
| dog_bark | 1-of-1 | 243 | 70.4% | 70.8% | 36.6% | 0.94 s | 0.07 (1) | Dog | scream 1%, shout_yell 0% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 32.9% | 81.5% | 19.3% | 0.93 s | 0.15 (2) | - | fireworks 59%, explosion 41%, glass_break 16% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 44.4% | 1.03 s | 0.22 (3) | - | fireworks 50%, glass_break 22%, gunshot 11% |
| glass_break | 1-of-1 | 279 | 60.2% | 68.5% | 43.7% | 0.81 s | 0.15 (2) | - | shout_yell 9%, explosion 6%, fireworks 6% |
| scream | 2-of-3 | 273 | 72.9% | 78.0% | 39.2% | 0.97 s | 0.00 (0) | - | shout_yell 29%, baby_cry 12%, siren 7% |
| alarm | 1-of-1 | 51 | 49.0% | 66.7% | 19.6% | 1.24 s | 0.00 (0) | Buzzer | siren 25% |
| baby_cry | 4-of-5 | 120 | 87.5% | 90.8% | 0.0% | 2.37 s | 0.00 (0) | - | scream 32%, shout_yell 2%, dog_bark 2% |
| siren | 4-of-6 | 141 | 95.7% | 95.7% | 0.0% | 2.36 s | 0.00 (0) | - | alarm 4%, scream 4%, shout_yell 4% |
| shout_yell | 2-of-3 | 69 | 18.8% | 21.7% | 0.0% | 1.85 s | 0.22 (3) | - | scream 6%, explosion 1%, baby_cry 1% |
| fire | 3-of-4 | 255 | 49.8% | 80.0% | 0.0% | 2.09 s | 0.29 (4) | - | explosion 32%, shout_yell 25%, fireworks 19% |
| fireworks | 2-of-2 | 210 | 90.0% | 95.2% | 45.2% | 1.00 s | 0.22 (3) | - | explosion 41%, shout_yell 23%, fire 12% |
| dog_bark | 2-of-2 | 243 | 86.0% | 86.4% | 32.9% | 1.09 s | 0.07 (1) | Dog | shout_yell 2%, scream 1%, explosion 0% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.1% | 79.8% | 8.6% | 1.16 s | 0.00 (0) | - | fireworks 59%, explosion 41%, glass_break 14% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 44.4% | 1.03 s | 0.22 (3) | - | fireworks 50%, glass_break 39%, gunshot 6% |
| glass_break | 2-of-2 | 279 | 48.0% | 58.4% | 12.9% | 1.14 s | 0.00 (0) | - | shout_yell 11%, explosion 6%, fireworks 6% |
| scream | 4-of-5 | 273 | 45.8% | 46.9% | 0.0% | 1.95 s | 0.00 (0) | - | shout_yell 18%, baby_cry 12%, siren 7% |
| alarm | 4-of-5 | 51 | 60.8% | 74.5% | 0.0% | 2.01 s | 0.07 (1) | Buzzer | siren 24% |
| baby_cry | 4-of-5 | 120 | 87.5% | 88.3% | 0.0% | 2.37 s | 0.00 (0) | - | scream 41%, shout_yell 2%, dog_bark 1% |
| siren | 4-of-5 | 141 | 93.6% | 93.6% | 0.0% | 2.34 s | 0.00 (0) | - | alarm 11%, scream 4%, shout_yell 2% |
| shout_yell | 4-of-5 | 69 | 10.1% | 15.9% | 0.0% | 3.59 s | 0.00 (0) | - | scream 4%, explosion 1%, baby_cry 1% |
| fire | 4-of-5 | 255 | 41.6% | 78.0% | 0.0% | 2.56 s | 0.00 (0) | - | explosion 32%, shout_yell 24%, fireworks 19% |
| fireworks | 2-of-2 | 210 | 90.0% | 95.2% | 45.2% | 1.00 s | 0.22 (3) | - | explosion 41%, shout_yell 21%, fire 8% |
| dog_bark | 4-of-5 | 243 | 85.2% | 85.6% | 0.0% | 2.03 s | 0.22 (3) | Dog | shout_yell 4%, scream 1%, explosion 0% |

