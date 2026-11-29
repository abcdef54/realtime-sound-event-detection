# Branch A: labelled hazards from the AudioSet head (no context) — 1 s window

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
| mn02 | asc_full | one-shot | 0.5/h | 9.4% | 10.7% | 0.9 (3) | city_center 4.6 (21.9) | 54.5% | 96.2% | 0.171 |
| mn02 | asc_full | one-shot | 1/h | 9.4% | 10.7% | 0.9 (3) | city_center 4.6 (21.9) | 54.5% | 96.2% | 0.171 |
| mn02 | asc_full | one-shot | 3/h | 17.4% | 20.4% | 2.8 (9) | park 13.8 (35.8) | 58.3% | 95.4% | 0.294 |
| mn02 | asc_full | one-shot | 6/h | 26.1% | 31.6% | 9.2 (30) | tram 36.9 (66.6) | 62.2% | 94.0% | 0.409 |
| mn02 | asc_full | one-shot | 12/h | 32.7% | 39.4% | 14.2 (46) | tram 41.5 (72.5) | 64.9% | 92.0% | 0.483 |
| mn02 | asc_full | n-shots | 0.5/h | 17.2% | 19.3% | 1.2 (4) | city_center 9.2 (29.1) | 58.6% | 100.0% | 0.294 |
| mn02 | asc_full | n-shots | 1/h | 17.2% | 19.3% | 1.2 (4) | city_center 9.2 (29.1) | 58.6% | 100.0% | 0.294 |
| mn02 | asc_full | n-shots | 3/h | 25.5% | 30.3% | 4.3 (14) | city_center 18.5 (42.2) | 62.4% | 97.0% | 0.404 |
| mn02 | asc_full | n-shots | 6/h | 29.9% | 34.1% | 6.8 (22) | tram 27.7 (54.7) | 64.1% | 94.5% | 0.454 |
| mn02 | asc_full | n-shots | 12/h | 34.9% | 40.5% | 15.4 (50) | city_center 41.5 (72.5) | 65.9% | 91.8% | 0.505 |
| mn02 | asc_full | fixed | 0.5/h | 14.9% | 16.9% | 0.9 (3) | city_center 9.2 (29.1) | 57.4% | 100.0% | 0.259 |
| mn02 | asc_full | fixed | 1/h | 14.9% | 16.9% | 0.9 (3) | city_center 9.2 (29.1) | 57.4% | 100.0% | 0.259 |
| mn02 | asc_full | fixed | 3/h | 22.9% | 26.6% | 2.8 (9) | city_center 13.8 (35.8) | 61.0% | 96.5% | 0.370 |
| mn02 | asc_full | fixed | 6/h | 26.2% | 31.1% | 4.9 (16) | city_center 23.1 (48.5) | 62.5% | 95.2% | 0.411 |
| mn02 | asc_full | fixed | 12/h | 31.0% | 36.4% | 11.1 (36) | cafe/restaurant 27.7 (54.7) | 64.2% | 92.6% | 0.464 |
| mn02 | sins_8k | one-shot | 0.5/h | 62.5% | 74.1% | 1.2 (16) | home 1.2 (1.8) | 81.1% | 99.5% | 0.768 |
| mn02 | sins_8k | one-shot | 1/h | 62.6% | 74.2% | 1.2 (16) | home 1.2 (1.8) | 81.1% | 99.5% | 0.768 |
| mn02 | sins_8k | one-shot | 3/h | 70.5% | 82.9% | 3.1 (42) | home 3.1 (4.0) | 84.9% | 99.1% | 0.824 |
| mn02 | sins_8k | one-shot | 6/h | 75.8% | 86.5% | 5.7 (77) | home 5.7 (6.9) | 87.4% | 98.7% | 0.858 |
| mn02 | sins_8k | one-shot | 12/h | 80.4% | 89.6% | 10.2 (139) | home 10.2 (11.8) | 89.3% | 97.8% | 0.883 |
| mn02 | sins_8k | n-shots | 0.5/h | 65.9% | 74.8% | 3.3 (45) | home 3.3 (4.2) | 82.6% | 98.9% | 0.791 |
| mn02 | sins_8k | n-shots | 1/h | 69.1% | 78.8% | 4.9 (67) | home 4.9 (6.0) | 84.0% | 98.6% | 0.812 |
| mn02 | sins_8k | n-shots | 3/h | 75.2% | 84.2% | 6.2 (84) | home 6.2 (7.4) | 87.0% | 98.5% | 0.853 |
| mn02 | sins_8k | n-shots | 6/h | 78.0% | 86.3% | 9.3 (126) | home 9.3 (10.8) | 87.9% | 97.2% | 0.865 |
| mn02 | sins_8k | n-shots | 12/h | 82.5% | 89.9% | 13.8 (188) | home 13.8 (15.6) | 89.6% | 96.1% | 0.888 |
| mn02 | sins_8k | fixed | 0.5/h | 52.0% | 59.5% | 2.1 (29) | home 2.1 (2.9) | 75.8% | 99.2% | 0.682 |
| mn02 | sins_8k | fixed | 1/h | 60.2% | 68.4% | 4.2 (57) | home 4.2 (5.2) | 79.8% | 98.9% | 0.748 |
| mn02 | sins_8k | fixed | 3/h | 64.6% | 72.6% | 6.3 (86) | home 6.3 (7.6) | 81.7% | 98.2% | 0.780 |
| mn02 | sins_8k | fixed | 6/h | 66.9% | 75.2% | 8.7 (118) | home 8.7 (10.1) | 82.4% | 97.1% | 0.792 |
| mn02 | sins_8k | fixed | 12/h | 70.8% | 78.4% | 14.6 (198) | home 14.6 (16.4) | 83.8% | 95.6% | 0.813 |
| mn04 | asc_full | one-shot | 0.5/h | 22.2% | 25.8% | 1.8 (6) | home 9.2 (29.1) | 60.9% | 97.9% | 0.362 |
| mn04 | asc_full | one-shot | 1/h | 22.2% | 25.8% | 1.8 (6) | home 9.2 (29.1) | 60.9% | 97.9% | 0.362 |
| mn04 | asc_full | one-shot | 3/h | 33.1% | 38.3% | 3.4 (11) | home 13.8 (35.8) | 66.1% | 97.2% | 0.494 |
| mn04 | asc_full | one-shot | 6/h | 44.0% | 51.2% | 7.1 (23) | home 18.5 (42.2) | 71.0% | 95.7% | 0.603 |
| mn04 | asc_full | one-shot | 12/h | 49.3% | 57.1% | 10.2 (33) | home 32.3 (60.7) | 73.2% | 94.6% | 0.648 |
| mn04 | asc_full | n-shots | 0.5/h | 33.6% | 38.1% | 0.6 (2) | park 4.6 (21.9) | 66.7% | 99.2% | 0.503 |
| mn04 | asc_full | n-shots | 1/h | 33.6% | 38.1% | 0.6 (2) | park 4.6 (21.9) | 66.7% | 99.2% | 0.503 |
| mn04 | asc_full | n-shots | 3/h | 40.6% | 45.1% | 2.2 (7) | home 9.2 (29.1) | 70.0% | 98.6% | 0.575 |
| mn04 | asc_full | n-shots | 6/h | 46.4% | 51.9% | 4.9 (16) | park 13.8 (35.8) | 72.6% | 97.6% | 0.629 |
| mn04 | asc_full | n-shots | 12/h | 50.3% | 56.8% | 10.5 (34) | tram 27.7 (54.7) | 74.0% | 95.6% | 0.659 |
| mn04 | asc_full | fixed | 0.5/h | 29.1% | 33.5% | 0.6 (2) | city_center 4.6 (21.9) | 64.5% | 99.3% | 0.450 |
| mn04 | asc_full | fixed | 1/h | 29.1% | 33.5% | 0.6 (2) | city_center 4.6 (21.9) | 64.5% | 99.3% | 0.450 |
| mn04 | asc_full | fixed | 3/h | 37.1% | 41.8% | 2.5 (8) | home 9.2 (29.1) | 68.2% | 98.1% | 0.538 |
| mn04 | asc_full | fixed | 6/h | 43.3% | 49.4% | 4.3 (14) | train 13.8 (35.8) | 71.0% | 97.2% | 0.599 |
| mn04 | asc_full | fixed | 12/h | 45.3% | 52.2% | 7.4 (24) | tram 18.5 (42.2) | 71.6% | 95.6% | 0.614 |
| mn04 | sins_8k | one-shot | 0.5/h | 51.9% | 60.0% | 0.3 (4) | home 0.3 (0.7) | 75.9% | 99.9% | 0.683 |
| mn04 | sins_8k | one-shot | 1/h | 52.5% | 61.5% | 0.5 (7) | home 0.5 (1.0) | 76.2% | 99.8% | 0.688 |
| mn04 | sins_8k | one-shot | 3/h | 69.9% | 84.3% | 2.8 (38) | home 2.8 (3.7) | 84.6% | 99.0% | 0.819 |
| mn04 | sins_8k | one-shot | 6/h | 76.1% | 89.2% | 4.0 (54) | home 4.0 (5.0) | 87.4% | 98.4% | 0.858 |
| mn04 | sins_8k | one-shot | 12/h | 81.4% | 92.8% | 8.2 (112) | home 8.2 (9.6) | 89.6% | 97.4% | 0.887 |
| mn04 | sins_8k | n-shots | 0.5/h | 58.8% | 71.7% | 1.0 (13) | home 1.0 (1.5) | 79.4% | 100.0% | 0.740 |
| mn04 | sins_8k | n-shots | 1/h | 64.5% | 80.0% | 2.1 (28) | home 2.1 (2.8) | 82.1% | 99.4% | 0.783 |
| mn04 | sins_8k | n-shots | 3/h | 74.2% | 84.4% | 2.2 (30) | home 2.2 (3.0) | 87.0% | 99.6% | 0.851 |
| mn04 | sins_8k | n-shots | 6/h | 78.5% | 88.9% | 4.0 (54) | home 4.0 (5.0) | 88.7% | 98.7% | 0.874 |
| mn04 | sins_8k | n-shots | 12/h | 82.4% | 91.9% | 8.8 (120) | home 8.8 (10.3) | 90.0% | 97.1% | 0.891 |
| mn04 | sins_8k | fixed | 0.5/h | 52.0% | 67.0% | 0.7 (9) | home 0.7 (1.2) | 76.0% | 99.9% | 0.684 |
| mn04 | sins_8k | fixed | 1/h | 62.0% | 76.6% | 2.6 (35) | home 2.6 (3.4) | 80.8% | 99.4% | 0.764 |
| mn04 | sins_8k | fixed | 3/h | 68.5% | 80.0% | 3.3 (45) | home 3.3 (4.2) | 84.0% | 99.3% | 0.810 |
| mn04 | sins_8k | fixed | 6/h | 72.1% | 82.9% | 5.8 (79) | home 5.8 (7.0) | 85.5% | 98.6% | 0.833 |
| mn04 | sins_8k | fixed | 12/h | 75.3% | 85.1% | 10.9 (148) | home 10.9 (12.5) | 86.5% | 97.0% | 0.848 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 8.0% | 9.4% | 0.3 (1) | park 4.6 (21.9) | 53.9% | 98.7% | 0.148 |
| mn02-int8 | asc_full | one-shot | 1/h | 8.0% | 9.4% | 0.3 (1) | park 4.6 (21.9) | 53.9% | 98.7% | 0.148 |
| mn02-int8 | asc_full | one-shot | 3/h | 14.5% | 16.9% | 2.8 (9) | train 18.5 (42.2) | 57.0% | 96.8% | 0.252 |
| mn02-int8 | asc_full | one-shot | 6/h | 21.0% | 25.7% | 5.5 (18) | park 27.7 (54.7) | 59.8% | 94.1% | 0.343 |
| mn02-int8 | asc_full | one-shot | 12/h | 28.1% | 35.6% | 12.0 (39) | park 46.2 (78.3) | 62.7% | 91.1% | 0.429 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 15.0% | 16.2% | 0.0 (0) | beach 0.0 (13.8) | 57.5% | 99.7% | 0.261 |
| mn02-int8 | asc_full | n-shots | 1/h | 15.0% | 16.2% | 0.0 (0) | beach 0.0 (13.8) | 57.5% | 99.7% | 0.261 |
| mn02-int8 | asc_full | n-shots | 3/h | 19.7% | 22.7% | 1.5 (5) | metro_station 4.6 (21.9) | 59.6% | 97.9% | 0.327 |
| mn02-int8 | asc_full | n-shots | 6/h | 25.4% | 29.5% | 4.0 (13) | metro_station 13.8 (35.8) | 62.2% | 96.2% | 0.402 |
| mn02-int8 | asc_full | n-shots | 12/h | 28.6% | 33.4% | 9.2 (30) | park 23.1 (48.5) | 63.2% | 93.2% | 0.438 |
| mn02-int8 | asc_full | fixed | 0.5/h | 12.5% | 13.9% | 0.0 (0) | beach 0.0 (13.8) | 56.2% | 99.6% | 0.221 |
| mn02-int8 | asc_full | fixed | 1/h | 12.5% | 13.9% | 0.0 (0) | beach 0.0 (13.8) | 56.2% | 99.6% | 0.221 |
| mn02-int8 | asc_full | fixed | 3/h | 17.2% | 19.8% | 1.5 (5) | metro_station 9.2 (29.1) | 58.5% | 98.5% | 0.294 |
| mn02-int8 | asc_full | fixed | 6/h | 22.0% | 26.1% | 3.7 (12) | metro_station 13.8 (35.8) | 60.6% | 96.3% | 0.359 |
| mn02-int8 | asc_full | fixed | 12/h | 24.8% | 29.2% | 6.5 (21) | tram 23.1 (48.5) | 61.5% | 93.5% | 0.392 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 51.1% | 65.3% | 0.7 (10) | home 0.7 (1.2) | 75.5% | 99.7% | 0.676 |
| mn02-int8 | sins_8k | one-shot | 1/h | 53.3% | 68.0% | 1.1 (15) | home 1.1 (1.7) | 76.5% | 99.5% | 0.694 |
| mn02-int8 | sins_8k | one-shot | 3/h | 65.2% | 77.9% | 3.1 (42) | home 3.1 (4.0) | 82.4% | 99.3% | 0.787 |
| mn02-int8 | sins_8k | one-shot | 6/h | 70.1% | 82.9% | 4.0 (55) | home 4.0 (5.1) | 84.6% | 98.8% | 0.820 |
| mn02-int8 | sins_8k | one-shot | 12/h | 76.0% | 87.0% | 8.8 (119) | home 8.8 (10.2) | 87.1% | 97.7% | 0.855 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 59.4% | 69.8% | 2.1 (29) | home 2.1 (2.9) | 79.5% | 99.3% | 0.743 |
| mn02-int8 | sins_8k | n-shots | 1/h | 65.2% | 75.1% | 3.2 (43) | home 3.2 (4.1) | 82.3% | 99.1% | 0.787 |
| mn02-int8 | sins_8k | n-shots | 3/h | 69.7% | 78.7% | 6.0 (81) | home 6.0 (7.2) | 84.1% | 97.9% | 0.814 |
| mn02-int8 | sins_8k | n-shots | 6/h | 74.6% | 83.9% | 8.2 (111) | home 8.2 (9.6) | 86.3% | 97.5% | 0.845 |
| mn02-int8 | sins_8k | n-shots | 12/h | 78.2% | 87.1% | 11.3 (153) | home 11.3 (12.9) | 87.8% | 96.7% | 0.865 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 48.6% | 55.1% | 2.3 (31) | home 2.3 (3.1) | 74.1% | 99.0% | 0.652 |
| mn02-int8 | sins_8k | fixed | 1/h | 55.0% | 63.1% | 3.1 (42) | home 3.1 (4.0) | 77.2% | 98.9% | 0.707 |
| mn02-int8 | sins_8k | fixed | 3/h | 57.8% | 66.7% | 5.0 (68) | home 5.0 (6.1) | 78.3% | 98.0% | 0.728 |
| mn02-int8 | sins_8k | fixed | 6/h | 61.7% | 71.4% | 8.0 (108) | home 8.0 (9.3) | 80.0% | 97.3% | 0.755 |
| mn02-int8 | sins_8k | fixed | 12/h | 64.7% | 74.4% | 10.5 (143) | home 10.5 (12.1) | 81.2% | 96.5% | 0.775 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 20.2% | 22.8% | 1.5 (5) | office 13.8 (35.8) | 59.8% | 97.0% | 0.335 |
| mn04-int8 | asc_full | one-shot | 1/h | 20.2% | 22.8% | 1.5 (5) | office 13.8 (35.8) | 59.8% | 97.0% | 0.335 |
| mn04-int8 | asc_full | one-shot | 3/h | 31.5% | 35.3% | 3.1 (10) | office 18.5 (42.2) | 65.1% | 96.2% | 0.475 |
| mn04-int8 | asc_full | one-shot | 6/h | 41.4% | 48.3% | 8.6 (28) | office 36.9 (66.6) | 69.1% | 92.9% | 0.573 |
| mn04-int8 | asc_full | one-shot | 12/h | 48.0% | 55.8% | 15.1 (49) | office 41.5 (72.5) | 71.6% | 90.8% | 0.628 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 30.7% | 34.6% | 1.2 (4) | office 13.8 (35.8) | 65.1% | 98.8% | 0.468 |
| mn04-int8 | asc_full | n-shots | 1/h | 30.7% | 34.6% | 1.2 (4) | office 13.8 (35.8) | 65.1% | 98.8% | 0.468 |
| mn04-int8 | asc_full | n-shots | 3/h | 34.9% | 38.5% | 1.8 (6) | office 18.5 (42.2) | 67.0% | 97.6% | 0.514 |
| mn04-int8 | asc_full | n-shots | 6/h | 42.8% | 49.4% | 8.0 (26) | office 41.5 (72.5) | 70.0% | 93.8% | 0.588 |
| mn04-int8 | asc_full | n-shots | 12/h | 46.8% | 54.4% | 16.3 (53) | tram 55.4 (89.7) | 70.8% | 90.2% | 0.616 |
| mn04-int8 | asc_full | fixed | 0.5/h | 24.4% | 27.9% | 0.6 (2) | office 9.2 (29.1) | 62.2% | 99.6% | 0.393 |
| mn04-int8 | asc_full | fixed | 1/h | 24.4% | 27.9% | 0.6 (2) | office 9.2 (29.1) | 62.2% | 99.6% | 0.393 |
| mn04-int8 | asc_full | fixed | 3/h | 33.8% | 38.5% | 3.1 (10) | office 27.7 (54.7) | 66.4% | 97.1% | 0.501 |
| mn04-int8 | asc_full | fixed | 6/h | 36.4% | 43.2% | 7.1 (23) | office 55.4 (89.7) | 67.3% | 95.2% | 0.526 |
| mn04-int8 | asc_full | fixed | 12/h | 39.1% | 47.2% | 10.2 (33) | office 64.6 (101.0) | 68.3% | 94.1% | 0.552 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 55.6% | 63.2% | 0.3 (4) | home 0.3 (0.7) | 77.8% | 99.9% | 0.715 |
| mn04-int8 | sins_8k | one-shot | 1/h | 57.7% | 65.6% | 0.4 (6) | home 0.4 (0.9) | 78.8% | 99.9% | 0.731 |
| mn04-int8 | sins_8k | one-shot | 3/h | 71.7% | 82.6% | 1.9 (26) | home 1.9 (2.7) | 85.6% | 99.3% | 0.832 |
| mn04-int8 | sins_8k | one-shot | 6/h | 76.9% | 89.0% | 6.3 (85) | home 6.3 (7.5) | 87.7% | 98.2% | 0.863 |
| mn04-int8 | sins_8k | one-shot | 12/h | 82.2% | 92.2% | 9.2 (125) | home 9.2 (10.7) | 89.9% | 97.2% | 0.891 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 64.9% | 76.3% | 1.2 (16) | home 1.2 (1.8) | 82.3% | 99.5% | 0.785 |
| mn04-int8 | sins_8k | n-shots | 1/h | 68.6% | 81.2% | 1.3 (17) | home 1.3 (1.9) | 84.2% | 99.7% | 0.812 |
| mn04-int8 | sins_8k | n-shots | 3/h | 76.6% | 86.4% | 2.4 (32) | home 2.4 (3.2) | 88.0% | 99.3% | 0.865 |
| mn04-int8 | sins_8k | n-shots | 6/h | 80.6% | 90.7% | 6.4 (87) | home 6.4 (7.7) | 89.7% | 98.6% | 0.887 |
| mn04-int8 | sins_8k | n-shots | 12/h | 84.4% | 93.0% | 9.2 (125) | home 9.2 (10.7) | 91.2% | 97.7% | 0.906 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 52.3% | 69.4% | 0.4 (5) | home 0.4 (0.8) | 76.1% | 99.8% | 0.686 |
| mn04-int8 | sins_8k | fixed | 1/h | 60.0% | 74.1% | 0.7 (9) | home 0.7 (1.2) | 80.0% | 99.8% | 0.750 |
| mn04-int8 | sins_8k | fixed | 3/h | 68.4% | 80.5% | 3.4 (46) | home 3.4 (4.3) | 84.0% | 99.5% | 0.811 |
| mn04-int8 | sins_8k | fixed | 6/h | 73.8% | 84.2% | 5.1 (69) | home 5.1 (6.2) | 86.4% | 98.7% | 0.845 |
| mn04-int8 | sins_8k | fixed | 12/h | 77.8% | 86.3% | 10.5 (142) | home 10.5 (12.0) | 87.8% | 97.2% | 0.864 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 9.4% / 0.9 | 17.2% / 1.2 | 14.9% / 0.9 |
| mn02 | asc_full | 1/h | 9.4% / 0.9 | 17.2% / 1.2 | 14.9% / 0.9 |
| mn02 | asc_full | 3/h | 17.4% / 2.8 | 25.5% / 4.3 | 22.9% / 2.8 |
| mn02 | asc_full | 6/h | 26.1% / 9.2 | 29.9% / 6.8 | 26.2% / 4.9 |
| mn02 | asc_full | 12/h | 32.7% / 14.2 | 34.9% / 15.4 | 31.0% / 11.1 |
| mn02 | sins_8k | 0.5/h | 62.5% / 1.2 | 65.9% / 3.3 | 52.0% / 2.1 |
| mn02 | sins_8k | 1/h | 62.6% / 1.2 | 69.1% / 4.9 | 60.2% / 4.2 |
| mn02 | sins_8k | 3/h | 70.5% / 3.1 | 75.2% / 6.2 | 64.6% / 6.3 |
| mn02 | sins_8k | 6/h | 75.8% / 5.7 | 78.0% / 9.3 | 66.9% / 8.7 |
| mn02 | sins_8k | 12/h | 80.4% / 10.2 | 82.5% / 13.8 | 70.8% / 14.6 |
| mn02-int8 | asc_full | 0.5/h | 8.0% / 0.3 | 15.0% / 0.0 | 12.5% / 0.0 |
| mn02-int8 | asc_full | 1/h | 8.0% / 0.3 | 15.0% / 0.0 | 12.5% / 0.0 |
| mn02-int8 | asc_full | 3/h | 14.5% / 2.8 | 19.7% / 1.5 | 17.2% / 1.5 |
| mn02-int8 | asc_full | 6/h | 21.0% / 5.5 | 25.4% / 4.0 | 22.0% / 3.7 |
| mn02-int8 | asc_full | 12/h | 28.1% / 12.0 | 28.6% / 9.2 | 24.8% / 6.5 |
| mn02-int8 | sins_8k | 0.5/h | 51.1% / 0.7 | 59.4% / 2.1 | 48.6% / 2.3 |
| mn02-int8 | sins_8k | 1/h | 53.3% / 1.1 | 65.2% / 3.2 | 55.0% / 3.1 |
| mn02-int8 | sins_8k | 3/h | 65.2% / 3.1 | 69.7% / 6.0 | 57.8% / 5.0 |
| mn02-int8 | sins_8k | 6/h | 70.1% / 4.0 | 74.6% / 8.2 | 61.7% / 8.0 |
| mn02-int8 | sins_8k | 12/h | 76.0% / 8.8 | 78.2% / 11.3 | 64.7% / 10.5 |
| mn04 | asc_full | 0.5/h | 22.2% / 1.8 | 33.6% / 0.6 | 29.1% / 0.6 |
| mn04 | asc_full | 1/h | 22.2% / 1.8 | 33.6% / 0.6 | 29.1% / 0.6 |
| mn04 | asc_full | 3/h | 33.1% / 3.4 | 40.6% / 2.2 | 37.1% / 2.5 |
| mn04 | asc_full | 6/h | 44.0% / 7.1 | 46.4% / 4.9 | 43.3% / 4.3 |
| mn04 | asc_full | 12/h | 49.3% / 10.2 | 50.3% / 10.5 | 45.3% / 7.4 |
| mn04 | sins_8k | 0.5/h | 51.9% / 0.3 | 58.8% / 1.0 | 52.0% / 0.7 |
| mn04 | sins_8k | 1/h | 52.5% / 0.5 | 64.5% / 2.1 | 62.0% / 2.6 |
| mn04 | sins_8k | 3/h | 69.9% / 2.8 | 74.2% / 2.2 | 68.5% / 3.3 |
| mn04 | sins_8k | 6/h | 76.1% / 4.0 | 78.5% / 4.0 | 72.1% / 5.8 |
| mn04 | sins_8k | 12/h | 81.4% / 8.2 | 82.4% / 8.8 | 75.3% / 10.9 |
| mn04-int8 | asc_full | 0.5/h | 20.2% / 1.5 | 30.7% / 1.2 | 24.4% / 0.6 |
| mn04-int8 | asc_full | 1/h | 20.2% / 1.5 | 30.7% / 1.2 | 24.4% / 0.6 |
| mn04-int8 | asc_full | 3/h | 31.5% / 3.1 | 34.9% / 1.8 | 33.8% / 3.1 |
| mn04-int8 | asc_full | 6/h | 41.4% / 8.6 | 42.8% / 8.0 | 36.4% / 7.1 |
| mn04-int8 | asc_full | 12/h | 48.0% / 15.1 | 46.8% / 16.3 | 39.1% / 10.2 |
| mn04-int8 | sins_8k | 0.5/h | 55.6% / 0.3 | 64.9% / 1.2 | 52.3% / 0.4 |
| mn04-int8 | sins_8k | 1/h | 57.7% / 0.4 | 68.6% / 1.3 | 60.0% / 0.7 |
| mn04-int8 | sins_8k | 3/h | 71.7% / 1.9 | 76.6% / 2.4 | 68.4% / 3.4 |
| mn04-int8 | sins_8k | 6/h | 76.9% / 6.3 | 80.6% / 6.4 | 73.8% / 5.1 |
| mn04-int8 | sins_8k | 12/h | 82.2% / 9.2 | 84.4% / 9.2 | 77.8% / 10.5 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.4% | 0.4% | 0.0% | 1.61 s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 1.8% | 1.8% | 0.4% | 1.23 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 8.1% | 13.2% | 4.8% | 0.81 s | 0.00 (0) | - | baby_cry 3%, siren 3%, explosion 1% |
| alarm | 1-of-1 | 51 | 11.8% | 11.8% | 5.9% | 2.03 s | 0.31 (1) | Buzzer | - |
| baby_cry | 1-of-1 | 120 | 37.5% | 40.8% | 2.5% | 2.59 s | 0.00 (0) | - | scream 10%, explosion 1% |
| siren | 1-of-1 | 141 | 17.0% | 20.6% | 1.4% | 1.68 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | gunshot 1%, scream 1% |
| fire | 1-of-1 | 255 | 6.7% | 6.7% | 0.4% | 3.33 s | 0.31 (1) | - | - |
| fireworks | 1-of-1 | 210 | 4.3% | 4.3% | 1.0% | 2.59 s | 0.00 (0) | - | fire 0% |
| dog_bark | 1-of-1 | 243 | 20.2% | 20.2% | 10.3% | 0.98 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 1% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 1.8% | 1.8% | 0.4% | 1.23 s | 0.00 (0) | Glass | - |
| scream | 2-of-3 | 273 | 20.1% | 27.8% | 1.5% | 1.35 s | 0.00 (0) | - | siren 7%, alarm 3%, shout_yell 1% |
| alarm | 8-of-10 | 51 | 37.3% | 41.2% | 0.0% | 4.05 s | 0.00 (0) | Buzzer | siren 4% |
| baby_cry | 4-of-5 | 120 | 38.3% | 46.7% | 0.0% | 2.59 s | 0.00 (0) | - | scream 25%, shout_yell 2%, explosion 1% |
| siren | 6-of-8 | 141 | 41.8% | 41.8% | 0.0% | 3.38 s | 0.00 (0) | - | alarm 16%, dog_bark 1% |
| shout_yell | 3-of-4 | 69 | 2.9% | 7.2% | 0.0% | 1.87 s | 0.00 (0) | - | scream 4% |
| fire | 3-of-4 | 255 | 4.7% | 5.1% | 0.0% | 3.04 s | 0.92 (3) | - | alarm 0% |
| fireworks | 2-of-2 | 210 | 13.3% | 13.3% | 2.4% | 2.87 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-6 | 243 | 42.0% | 42.0% | 0.0% | 2.39 s | 0.00 (0) | - | scream 0% |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 1% |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 2-of-2 | 279 | 0.7% | 0.7% | 0.4% | 1.74 s | 0.00 (0) | Glass | - |
| scream | 4-of-5 | 273 | 4.8% | 12.8% | 0.0% | 2.38 s | 0.00 (0) | - | siren 8%, baby_cry 1%, alarm 1% |
| alarm | 4-of-5 | 51 | 21.6% | 37.3% | 0.0% | 2.25 s | 0.00 (0) | Buzzer | siren 16% |
| baby_cry | 4-of-5 | 120 | 38.3% | 42.5% | 0.0% | 2.59 s | 0.00 (0) | - | scream 14%, shout_yell 1%, dog_bark 1% |
| siren | 4-of-5 | 141 | 47.5% | 47.5% | 0.0% | 2.52 s | 0.00 (0) | - | alarm 9% |
| shout_yell | 4-of-5 | 69 | 1.4% | 2.9% | 0.0% | 2.88 s | 0.00 (0) | - | scream 3% |
| fire | 4-of-5 | 255 | 4.7% | 4.7% | 0.0% | 3.41 s | 0.62 (2) | - | - |
| fireworks | 2-of-2 | 210 | 13.3% | 13.3% | 2.4% | 2.87 s | 0.00 (0) | - | fire 0% |
| dog_bark | 4-of-5 | 243 | 42.4% | 42.4% | 0.0% | 2.34 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 68.7% | 71.6% | 53.5% | 0.60 s | 0.15 (2) | - | fireworks 8%, fire 5%, explosion 2% |
| explosion | 1-of-1 | 18 | 50.0% | 61.1% | 16.7% | 1.58 s | 0.15 (2) | - | gunshot 11%, fire 11% |
| glass_break | 1-of-1 | 279 | 48.7% | 68.1% | 35.8% | 0.73 s | 0.07 (1) | - | gunshot 28%, fire 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 66.7% | 90.8% | 55.3% | 0.77 s | 0.00 (0) | - | siren 37%, baby_cry 30%, shout_yell 13% |
| alarm | 1-of-1 | 51 | 35.3% | 58.8% | 25.5% | 0.67 s | 0.07 (1) | Alarm | siren 25%, dog_bark 4%, scream 2% |
| baby_cry | 1-of-1 | 120 | 90.0% | 97.5% | 27.5% | 1.43 s | 0.07 (1) | - | scream 49%, dog_bark 14%, siren 8% |
| siren | 1-of-1 | 141 | 87.2% | 89.4% | 34.8% | 1.09 s | 0.15 (2) | - | alarm 9%, dog_bark 9%, scream 4% |
| shout_yell | 1-of-1 | 69 | 11.6% | 29.0% | 2.9% | 1.51 s | 0.15 (2) | - | baby_cry 13%, gunshot 7%, scream 6% |
| fire | 1-of-1 | 255 | 49.4% | 60.0% | 10.6% | 1.90 s | 0.22 (3) | - | gunshot 15%, explosion 6%, fireworks 4% |
| fireworks | 1-of-1 | 210 | 63.8% | 76.7% | 21.9% | 1.40 s | 0.15 (2) | - | gunshot 30%, fire 20%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 73.7% | 74.5% | 42.8% | 0.80 s | 0.00 (0) | - | scream 2%, siren 1%, fire 0% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 68.7% | 74.5% | 53.5% | 0.60 s | 0.15 (2) | - | fireworks 14%, fire 9%, glass_break 5% |
| explosion | 1-of-1 | 18 | 50.0% | 66.7% | 16.7% | 1.58 s | 0.15 (2) | - | fire 17%, gunshot 11%, glass_break 11% |
| glass_break | 2-of-3 | 279 | 65.6% | 77.8% | 29.0% | 1.03 s | 0.22 (3) | - | gunshot 28%, fire 4%, fireworks 1% |
| scream | 2-of-2 | 273 | 64.8% | 82.4% | 20.1% | 1.13 s | 0.37 (5) | - | siren 31%, baby_cry 13%, shout_yell 13% |
| alarm | 2-of-2 | 51 | 39.2% | 74.5% | 9.8% | 1.13 s | 1.03 (14) | Alarm | siren 45%, scream 6%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 90.8% | 99.2% | 0.0% | 2.31 s | 0.00 (0) | - | scream 56%, dog_bark 14%, siren 10% |
| siren | 4-of-6 | 141 | 98.6% | 98.6% | 0.0% | 2.29 s | 1.69 (23) | - | alarm 12%, fire 10%, dog_bark 9% |
| shout_yell | 1-of-1 | 69 | 11.6% | 30.4% | 2.9% | 1.51 s | 0.15 (2) | - | scream 14%, gunshot 7%, baby_cry 6% |
| fire | 3-of-4 | 255 | 67.1% | 74.1% | 0.0% | 1.97 s | 0.66 (9) | - | gunshot 15%, fireworks 8%, explosion 6% |
| fireworks | 2-of-2 | 210 | 72.4% | 82.9% | 21.9% | 1.41 s | 0.74 (10) | - | fire 32%, gunshot 30%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 73.7% | 75.3% | 42.8% | 0.80 s | 0.00 (0) | - | scream 3%, siren 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 48.6% | 57.6% | 24.3% | 1.01 s | 0.07 (1) | - | fireworks 14%, glass_break 6%, fire 5% |
| explosion | 2-of-2 | 18 | 50.0% | 66.7% | 5.6% | 1.78 s | 0.07 (1) | - | fire 17%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 65.9% | 70.3% | 30.8% | 1.03 s | 0.29 (4) | - | gunshot 10%, fire 1%, fireworks 1% |
| scream | 4-of-5 | 273 | 27.8% | 49.5% | 0.0% | 2.08 s | 0.07 (1) | - | siren 31%, baby_cry 13%, dog_bark 2% |
| alarm | 4-of-5 | 51 | 37.3% | 74.5% | 0.0% | 2.10 s | 0.81 (11) | Alarm | siren 41%, scream 10%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 90.8% | 95.0% | 0.0% | 2.31 s | 0.00 (0) | - | scream 37%, dog_bark 11%, siren 10% |
| siren | 4-of-5 | 141 | 97.9% | 97.9% | 0.0% | 2.29 s | 1.55 (21) | - | alarm 11%, fire 8%, dog_bark 5% |
| shout_yell | 4-of-5 | 69 | 4.3% | 13.0% | 0.0% | 3.16 s | 0.15 (2) | - | scream 7%, baby_cry 6%, gunshot 1% |
| fire | 4-of-5 | 255 | 60.8% | 67.5% | 0.0% | 2.42 s | 0.37 (5) | - | fireworks 8%, gunshot 7%, explosion 5% |
| fireworks | 2-of-2 | 210 | 72.4% | 78.6% | 21.9% | 1.41 s | 0.74 (10) | - | fire 26%, gunshot 20%, glass_break 1% |
| dog_bark | 4-of-5 | 243 | 74.9% | 74.9% | 0.0% | 2.15 s | 0.44 (6) | - | siren 1%, scream 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.8% | 37.4% | 20.6% | 0.64 s | 0.31 (1) | - | fireworks 14% |
| explosion | 1-of-1 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | fireworks 6% |
| glass_break | 1-of-1 | 279 | 15.8% | 19.4% | 11.8% | 0.79 s | 0.00 (0) | - | gunshot 4%, fireworks 1% |
| scream | 1-of-1 | 273 | 22.7% | 27.5% | 18.7% | 0.78 s | 0.00 (0) | Battle cry | shout_yell 8%, siren 2%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 0.0% | 5.9% | 0.0% | nan s | 0.00 (0) | - | siren 6% |
| baby_cry | 1-of-1 | 120 | 58.3% | 60.8% | 5.8% | 1.82 s | 0.00 (0) | - | scream 9%, shout_yell 2% |
| siren | 1-of-1 | 141 | 45.4% | 45.4% | 2.1% | 2.48 s | 0.00 (0) | - | scream 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 2.9% | 0.0% | 1.55 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 7.8% | 11.0% | 2.0% | 2.45 s | 0.62 (2) | - | gunshot 3%, alarm 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 41.9% | 44.8% | 23.3% | 0.81 s | 0.92 (3) | - | gunshot 6%, glass_break 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 1.6% | 2.1% | 0.8% | 1.11 s | 0.00 (0) | - | fireworks 0% |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.8% | 38.3% | 20.6% | 0.64 s | 0.31 (1) | - | fireworks 18%, explosion 0% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11% |
| glass_break | 1-of-1 | 279 | 15.8% | 19.4% | 11.8% | 0.79 s | 0.00 (0) | - | gunshot 4%, fireworks 1% |
| scream | 2-of-3 | 273 | 44.3% | 48.4% | 20.1% | 1.04 s | 0.00 (0) | Battle cry | shout_yell 8%, siren 5% |
| alarm | 8-of-10 | 51 | 27.5% | 27.5% | 0.0% | 4.81 s | 0.00 (0) | - | - |
| baby_cry | 4-of-5 | 120 | 45.0% | 59.2% | 0.0% | 2.94 s | 0.00 (0) | - | scream 36%, shout_yell 2%, dog_bark 1% |
| siren | 8-of-10 | 141 | 62.4% | 62.4% | 0.0% | 4.30 s | 0.00 (0) | - | dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 8.7% | 0.0% | 1.55 s | 0.00 (0) | - | scream 9%, baby_cry 1% |
| fire | 8-of-10 | 255 | 7.1% | 11.4% | 0.0% | 5.32 s | 0.31 (1) | - | gunshot 3%, siren 1%, fireworks 1% |
| fireworks | 2-of-2 | 210 | 40.0% | 42.4% | 17.1% | 1.41 s | 0.00 (0) | - | gunshot 6%, glass_break 0% |
| dog_bark | 4-of-6 | 243 | 60.1% | 60.1% | 0.0% | 2.25 s | 0.00 (0) | - | scream 0% |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.9% | 35.0% | 17.7% | 0.87 s | 0.00 (0) | - | fireworks 18%, explosion 0% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | fireworks 11%, gunshot 6% |
| glass_break | 2-of-2 | 279 | 5.7% | 7.5% | 1.4% | 1.13 s | 0.00 (0) | - | gunshot 1%, fireworks 1% |
| scream | 4-of-5 | 273 | 21.6% | 28.2% | 0.0% | 2.11 s | 0.00 (0) | Battle cry | siren 7%, dog_bark 1% |
| alarm | 4-of-5 | 51 | 15.7% | 31.4% | 0.0% | 3.95 s | 0.00 (0) | - | siren 16%, scream 2% |
| baby_cry | 4-of-5 | 120 | 45.0% | 56.7% | 0.0% | 2.94 s | 0.00 (0) | - | scream 35%, dog_bark 2% |
| siren | 4-of-5 | 141 | 75.9% | 75.9% | 0.0% | 2.53 s | 0.00 (0) | - | dog_bark 2% |
| shout_yell | 4-of-5 | 69 | 0.0% | 7.2% | 0.0% | nan s | 0.00 (0) | - | scream 6%, baby_cry 1% |
| fire | 4-of-5 | 255 | 7.5% | 9.4% | 0.0% | 3.68 s | 0.62 (2) | - | fireworks 1%, gunshot 0%, explosion 0% |
| fireworks | 2-of-2 | 210 | 40.0% | 41.0% | 17.1% | 1.41 s | 0.00 (0) | - | gunshot 3%, scream 0% |
| dog_bark | 4-of-5 | 243 | 59.3% | 59.7% | 0.0% | 2.13 s | 0.00 (0) | - | scream 0% |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 16.5% | 44.9% | 8.2% | 1.01 s | 0.00 (0) | - | fireworks 25%, glass_break 10%, explosion 3% |
| explosion | 1-of-1 | 18 | 77.8% | 77.8% | 44.4% | 0.98 s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 60.2% | 61.6% | 48.0% | 0.75 s | 0.07 (1) | - | fireworks 2%, gunshot 1%, alarm 1% |
| scream | 1-of-1 | 273 | 46.5% | 66.7% | 35.2% | 0.78 s | 0.00 (0) | - | alarm 19%, shout_yell 17%, siren 13% |
| alarm | 1-of-1 | 51 | 84.3% | 90.2% | 45.1% | 0.89 s | 0.22 (3) | Alarm | siren 24% |
| baby_cry | 1-of-1 | 120 | 87.5% | 89.2% | 15.0% | 1.68 s | 0.00 (0) | - | scream 9%, alarm 8%, siren 1% |
| siren | 1-of-1 | 141 | 95.0% | 95.7% | 14.9% | 1.37 s | 0.15 (2) | - | alarm 44%, shout_yell 3%, scream 1% |
| shout_yell | 1-of-1 | 69 | 5.8% | 11.6% | 2.9% | 1.21 s | 0.07 (1) | - | alarm 3%, baby_cry 3% |
| fire | 1-of-1 | 255 | 3.9% | 15.7% | 0.4% | 2.59 s | 0.00 (0) | - | fireworks 5%, explosion 5%, alarm 2% |
| fireworks | 1-of-1 | 210 | 87.1% | 87.1% | 42.4% | 1.01 s | 0.00 (0) | - | explosion 4%, gunshot 2%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 70.4% | 71.2% | 34.2% | 1.14 s | 0.00 (0) | Dog | alarm 0%, shout_yell 0% |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 28.0% | 81.5% | 8.6% | 1.16 s | 0.00 (0) | - | fireworks 63%, explosion 41%, glass_break 23% |
| explosion | 2-of-3 | 18 | 100.0% | 100.0% | 61.1% | 0.92 s | 0.66 (9) | - | fireworks 67%, glass_break 39%, gunshot 11% |
| glass_break | 2-of-3 | 279 | 67.4% | 68.8% | 23.7% | 1.08 s | 0.22 (3) | - | fireworks 8%, explosion 5%, gunshot 1% |
| scream | 3-of-4 | 273 | 60.1% | 70.3% | 0.0% | 1.47 s | 0.07 (1) | - | alarm 19%, baby_cry 18%, shout_yell 17% |
| alarm | 1-of-1 | 51 | 84.3% | 94.1% | 45.1% | 0.89 s | 0.22 (3) | Alarm | siren 35% |
| baby_cry | 4-of-5 | 120 | 93.3% | 95.8% | 0.0% | 2.23 s | 0.00 (0) | - | scream 30%, alarm 8%, siren 4% |
| siren | 4-of-6 | 141 | 97.9% | 97.9% | 0.0% | 2.29 s | 0.29 (4) | - | alarm 44%, scream 5%, shout_yell 3% |
| shout_yell | 1-of-1 | 69 | 5.8% | 10.1% | 2.9% | 1.21 s | 0.07 (1) | - | alarm 3%, siren 3%, baby_cry 1% |
| fire | 3-of-4 | 255 | 35.3% | 81.2% | 0.0% | 2.55 s | 0.29 (4) | - | explosion 54%, fireworks 37%, glass_break 5% |
| fireworks | 2-of-3 | 210 | 91.9% | 93.8% | 46.7% | 0.99 s | 0.52 (7) | - | explosion 62%, glass_break 7%, gunshot 6% |
| dog_bark | 2-of-2 | 243 | 86.0% | 86.4% | 33.7% | 1.08 s | 0.07 (1) | Dog | explosion 2%, siren 1%, scream 0% |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.9% | 79.8% | 8.6% | 1.14 s | 0.00 (0) | - | fireworks 60%, explosion 38%, glass_break 21% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 61.1% | 0.92 s | 0.52 (7) | - | fireworks 61%, glass_break 39%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 67.0% | 69.2% | 23.7% | 1.07 s | 0.22 (3) | - | fireworks 7%, explosion 4%, shout_yell 3% |
| scream | 4-of-5 | 273 | 43.6% | 48.0% | 0.0% | 1.97 s | 0.00 (0) | - | baby_cry 18%, siren 12%, shout_yell 10% |
| alarm | 4-of-5 | 51 | 86.3% | 94.1% | 0.0% | 2.24 s | 0.15 (2) | Alarm | siren 35% |
| baby_cry | 4-of-5 | 120 | 93.3% | 95.8% | 0.0% | 2.23 s | 0.00 (0) | - | scream 36%, dog_bark 5%, siren 4% |
| siren | 4-of-5 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.22 (3) | - | alarm 40%, scream 5%, baby_cry 1% |
| shout_yell | 4-of-5 | 69 | 7.2% | 13.0% | 0.0% | 2.67 s | 0.00 (0) | - | scream 4%, baby_cry 1% |
| fire | 4-of-5 | 255 | 35.3% | 78.4% | 0.0% | 2.81 s | 0.22 (3) | - | explosion 47%, fireworks 29%, glass_break 5% |
| fireworks | 2-of-2 | 210 | 91.4% | 94.8% | 46.7% | 0.98 s | 0.29 (4) | - | explosion 58%, shout_yell 9%, glass_break 7% |
| dog_bark | 4-of-5 | 243 | 87.2% | 87.7% | 0.0% | 2.01 s | 1.10 (15) | Dog | explosion 2%, scream 1%, siren 1% |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 3.6% | 3.6% | 1.1% | 1.10 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 11.0% | 17.6% | 7.7% | 0.85 s | 0.00 (0) | - | baby_cry 5%, shout_yell 3%, siren 1% |
| alarm | 1-of-1 | 51 | 11.8% | 11.8% | 5.9% | 1.13 s | 0.00 (0) | - | - |
| baby_cry | 1-of-1 | 120 | 43.3% | 43.3% | 3.3% | 2.85 s | 0.31 (1) | - | scream 11% |
| siren | 1-of-1 | 141 | 7.8% | 11.3% | 1.4% | 1.70 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 3%, gunshot 1%, baby_cry 1% |
| fire | 1-of-1 | 255 | 3.9% | 3.9% | 0.4% | 3.12 s | 0.00 (0) | - | - |
| fireworks | 1-of-1 | 210 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| dog_bark | 1-of-1 | 243 | 13.6% | 13.6% | 4.1% | 1.77 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 3.6% | 3.6% | 1.1% | 1.10 s | 0.00 (0) | Glass | - |
| scream | 1-of-1 | 273 | 11.0% | 17.9% | 7.7% | 0.85 s | 0.00 (0) | - | siren 5%, baby_cry 2%, alarm 1% |
| alarm | 8-of-10 | 51 | 29.4% | 29.4% | 0.0% | 4.55 s | 0.00 (0) | - | - |
| baby_cry | 4-of-5 | 120 | 47.5% | 47.5% | 0.0% | 2.57 s | 0.00 (0) | - | scream 11%, shout_yell 1% |
| siren | 6-of-8 | 141 | 36.2% | 36.9% | 0.0% | 3.38 s | 0.00 (0) | - | alarm 15%, baby_cry 1% |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 3.9% | 4.3% | 0.4% | 3.12 s | 0.00 (0) | - | siren 0% |
| fireworks | 2-of-2 | 210 | 3.3% | 3.3% | 0.5% | 3.12 s | 0.00 (0) | - | - |
| dog_bark | 3-of-4 | 243 | 43.6% | 43.6% | 0.0% | 2.05 s | 0.00 (0) | Dog | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| explosion | 2-of-2 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 2-of-2 | 279 | 2.2% | 2.2% | 0.0% | 1.42 s | 0.00 (0) | Glass | - |
| scream | 4-of-5 | 273 | 6.6% | 13.2% | 0.0% | 2.38 s | 0.00 (0) | - | siren 5%, baby_cry 2%, alarm 0% |
| alarm | 4-of-5 | 51 | 17.6% | 25.5% | 0.0% | 2.05 s | 0.00 (0) | - | siren 8% |
| baby_cry | 4-of-5 | 120 | 47.5% | 50.0% | 0.0% | 2.57 s | 0.00 (0) | - | scream 12% |
| siren | 4-of-5 | 141 | 38.3% | 39.0% | 0.0% | 2.60 s | 0.00 (0) | - | alarm 8%, baby_cry 1% |
| shout_yell | 4-of-5 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 4-of-5 | 255 | 1.2% | 1.2% | 0.0% | 3.52 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 3.3% | 3.3% | 0.5% | 3.12 s | 0.00 (0) | - | - |
| dog_bark | 4-of-5 | 243 | 34.2% | 34.2% | 0.0% | 2.44 s | 0.00 (0) | Dog | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 60.1% | 60.9% | 44.0% | 0.60 s | 0.07 (1) | - | fireworks 4%, fire 2%, explosion 1% |
| explosion | 1-of-1 | 18 | 27.8% | 38.9% | 11.1% | 1.08 s | 0.07 (1) | - | gunshot 17% |
| glass_break | 1-of-1 | 279 | 40.9% | 58.8% | 29.4% | 0.73 s | 0.00 (0) | - | gunshot 25%, fire 2%, fireworks 1% |
| scream | 1-of-1 | 273 | 48.7% | 87.9% | 39.2% | 0.77 s | 0.00 (0) | - | siren 37%, baby_cry 36%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 47.1% | 70.6% | 35.3% | 0.67 s | 0.59 (8) | Alarm | siren 24%, dog_bark 4% |
| baby_cry | 1-of-1 | 120 | 91.7% | 98.3% | 30.8% | 1.37 s | 0.07 (1) | - | scream 28%, dog_bark 22%, siren 7% |
| siren | 1-of-1 | 141 | 82.3% | 85.1% | 33.3% | 1.10 s | 0.07 (1) | - | alarm 15%, dog_bark 11%, scream 3% |
| shout_yell | 1-of-1 | 69 | 4.3% | 29.0% | 1.4% | 1.79 s | 0.00 (0) | - | baby_cry 19%, gunshot 7%, dog_bark 6% |
| fire | 1-of-1 | 255 | 23.9% | 37.6% | 2.4% | 2.20 s | 0.15 (2) | - | gunshot 13%, explosion 2%, fireworks 2% |
| fireworks | 1-of-1 | 210 | 43.8% | 64.3% | 6.2% | 2.24 s | 0.15 (2) | - | gunshot 28%, fire 10%, explosion 2% |
| dog_bark | 1-of-1 | 243 | 86.0% | 86.4% | 60.1% | 0.74 s | 0.00 (0) | Dog | scream 1%, siren 1%, baby_cry 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 60.1% | 65.0% | 44.0% | 0.60 s | 0.07 (1) | - | fireworks 8%, glass_break 6%, fire 5% |
| explosion | 1-of-1 | 18 | 27.8% | 44.4% | 11.1% | 1.08 s | 0.07 (1) | - | gunshot 17%, glass_break 11% |
| glass_break | 2-of-3 | 279 | 64.9% | 73.1% | 29.7% | 1.03 s | 0.15 (2) | - | gunshot 25%, fire 1%, alarm 0% |
| scream | 2-of-3 | 273 | 64.8% | 83.2% | 19.8% | 1.14 s | 0.37 (5) | - | siren 28%, baby_cry 16%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 47.1% | 76.5% | 35.3% | 0.67 s | 0.59 (8) | Alarm | siren 41%, scream 6%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 93.3% | 99.2% | 0.0% | 2.28 s | 0.00 (0) | - | scream 52%, dog_bark 22%, siren 7% |
| siren | 4-of-6 | 141 | 98.6% | 98.6% | 0.0% | 2.35 s | 0.59 (8) | - | alarm 15%, dog_bark 11%, fire 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 33.3% | 1.4% | 1.79 s | 0.00 (0) | - | scream 19%, gunshot 7%, baby_cry 7% |
| fire | 3-of-4 | 255 | 43.9% | 54.5% | 0.0% | 2.19 s | 0.37 (5) | - | gunshot 13%, fireworks 5%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 63.3% | 77.1% | 15.7% | 1.83 s | 0.96 (13) | - | gunshot 28%, fire 24%, glass_break 6% |
| dog_bark | 1-of-1 | 243 | 86.0% | 86.8% | 60.1% | 0.74 s | 0.00 (0) | Dog | scream 2%, siren 1% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 33.7% | 41.6% | 16.0% | 1.02 s | 0.00 (0) | - | fireworks 8%, glass_break 5%, fire 5% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 0.0% | 2.74 s | 0.00 (0) | - | glass_break 11% |
| glass_break | 2-of-2 | 279 | 64.2% | 66.7% | 29.7% | 1.03 s | 0.15 (2) | - | gunshot 6%, fire 1%, fireworks 0% |
| scream | 4-of-5 | 273 | 26.4% | 46.5% | 0.0% | 2.09 s | 0.00 (0) | - | siren 28%, baby_cry 16%, shout_yell 5% |
| alarm | 4-of-5 | 51 | 37.3% | 74.5% | 0.0% | 2.13 s | 0.44 (6) | Alarm | siren 41%, scream 12%, dog_bark 4% |
| baby_cry | 4-of-5 | 120 | 93.3% | 97.5% | 0.0% | 2.28 s | 0.00 (0) | - | scream 38%, dog_bark 13%, siren 7% |
| siren | 4-of-5 | 141 | 96.5% | 97.9% | 0.0% | 2.34 s | 0.59 (8) | - | alarm 11%, dog_bark 11%, fire 7% |
| shout_yell | 4-of-5 | 69 | 4.3% | 17.4% | 0.0% | 3.16 s | 0.22 (3) | - | scream 10%, baby_cry 7%, gunshot 1% |
| fire | 4-of-5 | 255 | 47.1% | 54.5% | 0.0% | 2.58 s | 0.74 (10) | - | gunshot 5%, fireworks 5%, glass_break 3% |
| fireworks | 2-of-2 | 210 | 63.3% | 71.9% | 15.7% | 1.83 s | 0.96 (13) | - | fire 24%, gunshot 9%, glass_break 4% |
| dog_bark | 4-of-5 | 243 | 77.8% | 77.8% | 0.0% | 2.12 s | 0.00 (0) | Dog | scream 1%, siren 0% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 29.2% | 34.2% | 22.2% | 0.58 s | 0.31 (1) | - | fireworks 7% |
| explosion | 1-of-1 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 1-of-1 | 279 | 17.2% | 19.7% | 10.8% | 0.89 s | 0.00 (0) | - | gunshot 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 27.1% | 28.9% | 20.1% | 0.82 s | 0.00 (0) | - | baby_cry 1%, siren 1%, dog_bark 0% |
| alarm | 1-of-1 | 51 | 2.0% | 9.8% | 0.0% | 4.79 s | 0.00 (0) | - | siren 8% |
| baby_cry | 1-of-1 | 120 | 55.0% | 60.8% | 5.0% | 2.10 s | 0.00 (0) | - | scream 15%, shout_yell 1% |
| siren | 1-of-1 | 141 | 40.4% | 40.4% | 1.4% | 2.38 s | 0.00 (0) | - | scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.92 (3) | - | scream 1% |
| fire | 1-of-1 | 255 | 3.1% | 5.1% | 0.0% | 3.63 s | 0.31 (1) | - | gunshot 2%, glass_break 0%, alarm 0% |
| fireworks | 1-of-1 | 210 | 26.7% | 28.6% | 11.4% | 1.81 s | 0.00 (0) | - | gunshot 4%, alarm 0% |
| dog_bark | 1-of-1 | 243 | 1.6% | 2.5% | 0.8% | 1.11 s | 0.00 (0) | - | scream 0%, fireworks 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 29.2% | 37.4% | 22.2% | 0.58 s | 0.31 (1) | - | fireworks 16% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 17.2% | 19.7% | 10.8% | 0.89 s | 0.00 (0) | - | gunshot 3% |
| scream | 2-of-3 | 273 | 27.8% | 35.2% | 12.8% | 1.04 s | 0.00 (0) | - | siren 7%, dog_bark 1%, baby_cry 1% |
| alarm | 3-of-4 | 51 | 15.7% | 35.3% | 0.0% | 2.44 s | 0.00 (0) | - | siren 16%, scream 2%, dog_bark 2% |
| baby_cry | 4-of-5 | 120 | 50.0% | 55.8% | 0.0% | 3.15 s | 0.00 (0) | - | scream 22%, dog_bark 2%, shout_yell 1% |
| siren | 3-of-4 | 141 | 78.0% | 78.0% | 0.0% | 2.21 s | 0.00 (0) | - | dog_bark 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.92 (3) | - | scream 4%, baby_cry 1% |
| fire | 6-of-8 | 255 | 1.6% | 3.5% | 0.0% | 5.35 s | 0.00 (0) | - | gunshot 2%, glass_break 0% |
| fireworks | 2-of-3 | 210 | 33.8% | 34.3% | 13.3% | 1.36 s | 0.00 (0) | - | gunshot 4% |
| dog_bark | 4-of-6 | 243 | 55.6% | 55.6% | 0.0% | 2.33 s | 0.00 (0) | - | - |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 13.6% | 25.5% | 9.9% | 0.83 s | 0.00 (0) | - | fireworks 15%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11% |
| glass_break | 2-of-2 | 279 | 16.1% | 16.1% | 3.2% | 1.20 s | 0.00 (0) | - | - |
| scream | 4-of-5 | 273 | 8.8% | 16.1% | 0.0% | 2.32 s | 0.00 (0) | - | siren 6%, baby_cry 1%, dog_bark 1% |
| alarm | 4-of-5 | 51 | 13.7% | 29.4% | 0.0% | 3.81 s | 0.00 (0) | - | siren 14%, dog_bark 2% |
| baby_cry | 4-of-5 | 120 | 50.0% | 51.7% | 0.0% | 3.15 s | 0.00 (0) | - | scream 9%, dog_bark 2% |
| siren | 4-of-5 | 141 | 76.6% | 77.3% | 0.0% | 2.60 s | 0.00 (0) | - | dog_bark 4% |
| shout_yell | 4-of-5 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.62 (2) | - | baby_cry 1% |
| fire | 4-of-5 | 255 | 2.0% | 2.0% | 0.0% | 5.49 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 31.4% | 32.4% | 13.3% | 1.50 s | 0.00 (0) | - | gunshot 2% |
| dog_bark | 4-of-5 | 243 | 48.1% | 48.1% | 0.0% | 2.17 s | 0.00 (0) | - | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 32.9% | 58.4% | 19.3% | 0.93 s | 0.15 (2) | - | fireworks 26%, glass_break 16%, explosion 4% |
| explosion | 1-of-1 | 18 | 83.3% | 83.3% | 16.7% | 1.23 s | 0.00 (0) | - | glass_break 22%, gunshot 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 60.2% | 63.1% | 43.7% | 0.81 s | 0.15 (2) | - | fireworks 3%, gunshot 2%, fire 1% |
| scream | 1-of-1 | 273 | 66.3% | 73.3% | 54.9% | 0.68 s | 0.00 (0) | - | shout_yell 17%, alarm 6%, siren 4% |
| alarm | 1-of-1 | 51 | 54.9% | 72.5% | 27.5% | 0.99 s | 0.00 (0) | - | siren 24% |
| baby_cry | 1-of-1 | 120 | 73.3% | 78.3% | 5.0% | 2.31 s | 0.00 (0) | - | scream 29%, alarm 3%, siren 1% |
| siren | 1-of-1 | 141 | 92.2% | 92.2% | 10.6% | 1.49 s | 0.07 (1) | - | alarm 13%, scream 5%, shout_yell 3% |
| shout_yell | 1-of-1 | 69 | 7.2% | 8.7% | 2.9% | 1.53 s | 0.00 (0) | - | scream 1%, alarm 1% |
| fire | 1-of-1 | 255 | 24.7% | 42.4% | 7.5% | 2.19 s | 0.00 (0) | - | alarm 8%, explosion 6%, fireworks 5% |
| fireworks | 1-of-1 | 210 | 77.6% | 78.1% | 37.6% | 1.02 s | 0.00 (0) | - | gunshot 7%, explosion 5%, glass_break 2% |
| dog_bark | 1-of-1 | 243 | 72.4% | 72.4% | 35.0% | 1.11 s | 0.07 (1) | Dog | scream 2%, shout_yell 1%, alarm 0% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 32.9% | 81.5% | 19.3% | 0.93 s | 0.15 (2) | - | fireworks 59%, explosion 41%, glass_break 16% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 44.4% | 1.03 s | 0.22 (3) | - | fireworks 50%, glass_break 22%, gunshot 11% |
| glass_break | 1-of-1 | 279 | 60.2% | 68.5% | 43.7% | 0.81 s | 0.15 (2) | - | shout_yell 9%, explosion 6%, fireworks 6% |
| scream | 2-of-3 | 273 | 73.3% | 77.7% | 39.6% | 0.97 s | 0.00 (0) | - | shout_yell 29%, baby_cry 13%, siren 10% |
| alarm | 2-of-3 | 51 | 60.8% | 76.5% | 23.5% | 1.25 s | 0.07 (1) | - | siren 27% |
| baby_cry | 4-of-5 | 120 | 92.5% | 94.2% | 0.0% | 2.41 s | 0.00 (0) | - | scream 33%, alarm 4%, explosion 2% |
| siren | 4-of-6 | 141 | 95.0% | 95.0% | 0.0% | 2.43 s | 0.00 (0) | - | alarm 25%, shout_yell 4%, scream 3% |
| shout_yell | 2-of-3 | 69 | 20.3% | 23.2% | 0.0% | 1.73 s | 0.22 (3) | - | scream 6%, explosion 1%, alarm 1% |
| fire | 3-of-4 | 255 | 58.4% | 83.1% | 0.0% | 2.13 s | 0.29 (4) | - | explosion 36%, fireworks 19%, shout_yell 18% |
| fireworks | 2-of-2 | 210 | 90.0% | 95.2% | 45.2% | 1.00 s | 0.22 (3) | - | explosion 41%, shout_yell 23%, fire 12% |
| dog_bark | 2-of-2 | 243 | 86.4% | 86.8% | 34.2% | 1.07 s | 0.07 (1) | Dog | shout_yell 3%, explosion 2%, scream 1% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 25.1% | 79.8% | 8.6% | 1.16 s | 0.00 (0) | - | fireworks 59%, explosion 41%, glass_break 14% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 44.4% | 1.03 s | 0.22 (3) | - | fireworks 50%, glass_break 39%, gunshot 6% |
| glass_break | 2-of-2 | 279 | 48.0% | 58.4% | 12.9% | 1.14 s | 0.00 (0) | - | shout_yell 11%, explosion 6%, fireworks 6% |
| scream | 4-of-5 | 273 | 46.2% | 47.3% | 0.0% | 1.94 s | 0.00 (0) | - | shout_yell 19%, baby_cry 13%, siren 8% |
| alarm | 4-of-5 | 51 | 60.8% | 78.4% | 0.0% | 1.99 s | 0.00 (0) | - | siren 27% |
| baby_cry | 4-of-5 | 120 | 92.5% | 95.0% | 0.0% | 2.41 s | 0.00 (0) | - | scream 37%, dog_bark 4%, shout_yell 3% |
| siren | 4-of-5 | 141 | 95.0% | 95.0% | 0.0% | 2.43 s | 0.00 (0) | - | alarm 18%, scream 4%, explosion 1% |
| shout_yell | 4-of-5 | 69 | 10.1% | 15.9% | 0.0% | 2.48 s | 0.00 (0) | - | scream 4%, explosion 1%, baby_cry 1% |
| fire | 4-of-5 | 255 | 47.1% | 76.9% | 0.0% | 2.63 s | 0.00 (0) | - | explosion 36%, fireworks 19%, shout_yell 12% |
| fireworks | 2-of-2 | 210 | 90.0% | 95.2% | 45.2% | 1.00 s | 0.22 (3) | - | explosion 41%, shout_yell 21%, fire 8% |
| dog_bark | 4-of-5 | 243 | 86.8% | 86.8% | 0.0% | 2.01 s | 0.22 (3) | Dog | shout_yell 3%, explosion 2%, scream 1% |

