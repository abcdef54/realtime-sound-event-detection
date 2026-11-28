# Branch A: labelled hazards from the AudioSet head (no context) — 4 s window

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
| mn02 | asc_full | one-shot | 0.5/h | 28.4% | 32.2% | 1.2 (4) | train 9.2 (29.1) | 64.1% | 99.4% | 0.442 |
| mn02 | asc_full | one-shot | 1/h | 28.4% | 32.2% | 1.2 (4) | train 9.2 (29.1) | 64.1% | 99.4% | 0.442 |
| mn02 | asc_full | one-shot | 3/h | 40.5% | 44.9% | 4.0 (13) | city_center 23.1 (48.5) | 69.9% | 98.5% | 0.574 |
| mn02 | asc_full | one-shot | 6/h | 48.5% | 54.3% | 6.8 (22) | city_center 27.7 (54.7) | 73.5% | 97.1% | 0.647 |
| mn02 | asc_full | one-shot | 12/h | 53.4% | 60.4% | 10.8 (35) | city_center 32.3 (60.7) | 75.6% | 95.9% | 0.686 |
| mn02 | asc_full | n-shots | 0.5/h | 27.6% | 31.7% | 1.5 (5) | tram 13.8 (35.8) | 63.7% | 99.1% | 0.432 |
| mn02 | asc_full | n-shots | 1/h | 27.6% | 31.7% | 1.5 (5) | tram 13.8 (35.8) | 63.7% | 99.1% | 0.432 |
| mn02 | asc_full | n-shots | 3/h | 40.8% | 45.3% | 4.9 (16) | city_center 23.1 (48.5) | 70.0% | 98.1% | 0.576 |
| mn02 | asc_full | n-shots | 6/h | 48.1% | 53.8% | 9.8 (32) | city_center 50.8 (84.0) | 73.2% | 96.6% | 0.642 |
| mn02 | asc_full | n-shots | 12/h | 52.9% | 59.8% | 15.1 (49) | city_center 60.0 (95.4) | 75.3% | 95.8% | 0.682 |
| mn02 | asc_full | fixed | 0.5/h | 25.3% | 28.9% | 2.2 (7) | home 18.5 (42.2) | 62.6% | 99.4% | 0.403 |
| mn02 | asc_full | fixed | 1/h | 25.3% | 28.9% | 2.2 (7) | home 18.5 (42.2) | 62.6% | 99.4% | 0.403 |
| mn02 | asc_full | fixed | 3/h | 38.7% | 42.9% | 5.2 (17) | city_center 18.5 (42.2) | 69.0% | 97.9% | 0.555 |
| mn02 | asc_full | fixed | 6/h | 42.8% | 47.7% | 9.8 (32) | city_center 50.8 (84.0) | 70.7% | 96.9% | 0.594 |
| mn02 | asc_full | fixed | 12/h | 48.4% | 54.5% | 15.1 (49) | city_center 60.0 (95.4) | 73.2% | 96.1% | 0.644 |
| mn02 | sins_8k | one-shot | 0.5/h | 80.2% | 89.8% | 1.4 (19) | home 1.4 (2.1) | 90.0% | 99.6% | 0.889 |
| mn02 | sins_8k | one-shot | 1/h | 80.3% | 89.9% | 1.6 (22) | home 1.6 (2.3) | 90.0% | 99.6% | 0.889 |
| mn02 | sins_8k | one-shot | 3/h | 85.2% | 92.5% | 3.3 (45) | home 3.3 (4.2) | 92.2% | 99.1% | 0.916 |
| mn02 | sins_8k | one-shot | 6/h | 89.1% | 94.8% | 6.0 (82) | home 6.0 (7.3) | 94.0% | 98.7% | 0.937 |
| mn02 | sins_8k | one-shot | 12/h | 90.7% | 95.9% | 9.9 (135) | home 9.9 (11.5) | 94.0% | 97.0% | 0.938 |
| mn02 | sins_8k | n-shots | 0.5/h | 79.7% | 89.2% | 1.3 (18) | home 1.3 (2.0) | 89.7% | 99.6% | 0.885 |
| mn02 | sins_8k | n-shots | 1/h | 81.2% | 90.2% | 1.8 (24) | home 1.8 (2.5) | 90.4% | 99.4% | 0.894 |
| mn02 | sins_8k | n-shots | 3/h | 85.6% | 92.6% | 3.8 (52) | home 3.8 (4.8) | 92.4% | 99.0% | 0.918 |
| mn02 | sins_8k | n-shots | 6/h | 89.0% | 94.7% | 5.8 (79) | home 5.8 (7.0) | 93.9% | 98.7% | 0.936 |
| mn02 | sins_8k | n-shots | 12/h | 90.6% | 95.6% | 10.1 (137) | home 10.1 (11.6) | 93.9% | 97.0% | 0.937 |
| mn02 | sins_8k | fixed | 0.5/h | 73.3% | 82.0% | 0.8 (11) | home 0.8 (1.3) | 86.6% | 99.9% | 0.845 |
| mn02 | sins_8k | fixed | 1/h | 76.9% | 84.9% | 1.8 (25) | home 1.8 (2.6) | 88.2% | 99.4% | 0.867 |
| mn02 | sins_8k | fixed | 3/h | 81.1% | 87.5% | 3.5 (48) | home 3.5 (4.5) | 90.0% | 98.6% | 0.890 |
| mn02 | sins_8k | fixed | 6/h | 84.3% | 89.6% | 6.2 (84) | home 6.2 (7.4) | 91.2% | 97.8% | 0.906 |
| mn02 | sins_8k | fixed | 12/h | 85.5% | 90.5% | 10.8 (146) | home 10.8 (12.3) | 91.4% | 96.9% | 0.909 |
| mn04 | asc_full | one-shot | 0.5/h | 36.8% | 40.4% | 0.3 (1) | city_center 4.6 (21.9) | 68.3% | 99.6% | 0.537 |
| mn04 | asc_full | one-shot | 1/h | 36.8% | 40.4% | 0.3 (1) | city_center 4.6 (21.9) | 68.3% | 99.6% | 0.537 |
| mn04 | asc_full | one-shot | 3/h | 47.3% | 51.1% | 0.6 (2) | city_center 4.6 (21.9) | 73.5% | 99.3% | 0.641 |
| mn04 | asc_full | one-shot | 6/h | 54.0% | 59.3% | 3.4 (11) | bus 18.5 (42.2) | 76.6% | 98.4% | 0.698 |
| mn04 | asc_full | one-shot | 12/h | 59.8% | 65.2% | 8.0 (26) | bus 32.3 (60.7) | 79.1% | 97.5% | 0.741 |
| mn04 | asc_full | n-shots | 0.5/h | 35.5% | 39.4% | 0.3 (1) | city_center 4.6 (21.9) | 67.7% | 99.6% | 0.524 |
| mn04 | asc_full | n-shots | 1/h | 35.5% | 39.4% | 0.3 (1) | city_center 4.6 (21.9) | 67.7% | 99.6% | 0.524 |
| mn04 | asc_full | n-shots | 3/h | 47.9% | 51.8% | 0.6 (2) | city_center 4.6 (21.9) | 73.8% | 99.1% | 0.646 |
| mn04 | asc_full | n-shots | 6/h | 53.5% | 58.3% | 3.7 (12) | bus 23.1 (48.5) | 76.3% | 98.4% | 0.693 |
| mn04 | asc_full | n-shots | 12/h | 59.1% | 64.5% | 8.0 (26) | bus 36.9 (66.6) | 78.9% | 97.7% | 0.737 |
| mn04 | asc_full | fixed | 0.5/h | 30.0% | 32.5% | 0.6 (2) | bus 4.6 (21.9) | 65.0% | 99.7% | 0.461 |
| mn04 | asc_full | fixed | 1/h | 30.0% | 32.5% | 0.6 (2) | bus 4.6 (21.9) | 65.0% | 99.7% | 0.461 |
| mn04 | asc_full | fixed | 3/h | 40.9% | 43.7% | 0.9 (3) | bus 9.2 (29.1) | 70.3% | 99.2% | 0.579 |
| mn04 | asc_full | fixed | 6/h | 49.1% | 53.1% | 4.0 (13) | bus 23.1 (48.5) | 74.2% | 98.8% | 0.656 |
| mn04 | asc_full | fixed | 12/h | 52.4% | 56.9% | 7.7 (25) | bus 23.1 (48.5) | 75.7% | 98.0% | 0.683 |
| mn04 | sins_8k | one-shot | 0.5/h | 61.9% | 75.1% | 0.5 (7) | home 0.5 (1.0) | 80.9% | 99.9% | 0.764 |
| mn04 | sins_8k | one-shot | 1/h | 62.8% | 76.1% | 0.5 (7) | home 0.5 (1.0) | 81.4% | 99.9% | 0.771 |
| mn04 | sins_8k | one-shot | 3/h | 72.0% | 84.7% | 1.5 (21) | home 1.5 (2.2) | 85.8% | 99.3% | 0.835 |
| mn04 | sins_8k | one-shot | 6/h | 77.7% | 88.6% | 3.2 (44) | home 3.2 (4.2) | 88.4% | 98.9% | 0.870 |
| mn04 | sins_8k | one-shot | 12/h | 81.4% | 92.0% | 8.3 (113) | home 8.3 (9.7) | 89.4% | 97.0% | 0.885 |
| mn04 | sins_8k | n-shots | 0.5/h | 62.3% | 75.8% | 0.5 (7) | home 0.5 (1.0) | 81.1% | 99.9% | 0.767 |
| mn04 | sins_8k | n-shots | 1/h | 64.8% | 78.0% | 0.5 (7) | home 0.5 (1.0) | 82.4% | 99.9% | 0.786 |
| mn04 | sins_8k | n-shots | 3/h | 72.2% | 85.3% | 1.7 (23) | home 1.7 (2.4) | 85.9% | 99.3% | 0.836 |
| mn04 | sins_8k | n-shots | 6/h | 77.4% | 88.3% | 3.6 (49) | home 3.6 (4.6) | 88.2% | 98.7% | 0.868 |
| mn04 | sins_8k | n-shots | 12/h | 81.7% | 91.6% | 8.7 (118) | home 8.7 (10.1) | 89.7% | 97.2% | 0.888 |
| mn04 | sins_8k | fixed | 0.5/h | 54.1% | 65.0% | 0.5 (7) | home 0.5 (1.0) | 77.0% | 99.9% | 0.702 |
| mn04 | sins_8k | fixed | 1/h | 61.4% | 73.7% | 1.7 (23) | home 1.7 (2.4) | 80.5% | 99.5% | 0.759 |
| mn04 | sins_8k | fixed | 3/h | 66.1% | 78.7% | 2.5 (34) | home 2.5 (3.3) | 82.8% | 99.1% | 0.793 |
| mn04 | sins_8k | fixed | 6/h | 70.8% | 82.1% | 4.5 (61) | home 4.5 (5.6) | 84.9% | 98.5% | 0.824 |
| mn04 | sins_8k | fixed | 12/h | 76.7% | 85.2% | 9.4 (127) | home 9.4 (10.8) | 87.3% | 97.3% | 0.857 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 25.2% | 28.8% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.5% | 99.2% | 0.402 |
| mn02-int8 | asc_full | one-shot | 1/h | 25.2% | 28.8% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.5% | 99.2% | 0.402 |
| mn02-int8 | asc_full | one-shot | 3/h | 35.6% | 40.3% | 1.5 (5) | grocery_store 4.6 (21.9) | 67.5% | 98.4% | 0.523 |
| mn02-int8 | asc_full | one-shot | 6/h | 45.9% | 52.3% | 4.9 (16) | tram 18.5 (42.2) | 72.5% | 98.0% | 0.625 |
| mn02-int8 | asc_full | one-shot | 12/h | 51.1% | 57.9% | 8.0 (26) | home 23.1 (48.5) | 74.6% | 96.5% | 0.668 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 25.1% | 29.2% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.4% | 99.2% | 0.400 |
| mn02-int8 | asc_full | n-shots | 1/h | 25.1% | 29.2% | 1.2 (4) | grocery_store 4.6 (21.9) | 62.4% | 99.2% | 0.400 |
| mn02-int8 | asc_full | n-shots | 3/h | 37.3% | 42.1% | 3.1 (10) | tram 13.8 (35.8) | 68.3% | 98.3% | 0.541 |
| mn02-int8 | asc_full | n-shots | 6/h | 45.7% | 51.8% | 5.8 (19) | bus 18.5 (42.2) | 72.3% | 97.5% | 0.623 |
| mn02-int8 | asc_full | n-shots | 12/h | 50.3% | 56.4% | 8.0 (26) | home 23.1 (48.5) | 74.3% | 96.6% | 0.662 |
| mn02-int8 | asc_full | fixed | 0.5/h | 21.0% | 24.5% | 1.2 (4) | city_center 9.2 (29.1) | 60.4% | 99.0% | 0.347 |
| mn02-int8 | asc_full | fixed | 1/h | 21.0% | 24.5% | 1.2 (4) | city_center 9.2 (29.1) | 60.4% | 99.0% | 0.347 |
| mn02-int8 | asc_full | fixed | 3/h | 32.6% | 36.8% | 2.8 (9) | tram 13.8 (35.8) | 66.1% | 98.4% | 0.490 |
| mn02-int8 | asc_full | fixed | 6/h | 41.6% | 46.8% | 6.5 (21) | home 23.1 (48.5) | 70.3% | 97.9% | 0.584 |
| mn02-int8 | asc_full | fixed | 12/h | 46.5% | 52.4% | 8.9 (29) | home 27.7 (54.7) | 72.5% | 96.7% | 0.628 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 83.3% | 89.7% | 1.0 (14) | home 1.0 (1.6) | 91.6% | 99.9% | 0.908 |
| mn02-int8 | sins_8k | one-shot | 1/h | 84.2% | 90.7% | 1.6 (22) | home 1.6 (2.3) | 92.0% | 99.8% | 0.914 |
| mn02-int8 | sins_8k | one-shot | 3/h | 86.6% | 93.1% | 3.3 (45) | home 3.3 (4.2) | 93.2% | 99.6% | 0.927 |
| mn02-int8 | sins_8k | one-shot | 6/h | 88.3% | 94.7% | 5.0 (68) | home 5.0 (6.1) | 93.8% | 99.2% | 0.935 |
| mn02-int8 | sins_8k | one-shot | 12/h | 91.4% | 95.9% | 8.8 (119) | home 8.8 (10.2) | 94.7% | 97.8% | 0.945 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 82.9% | 89.4% | 1.1 (15) | home 1.1 (1.7) | 91.4% | 99.9% | 0.906 |
| mn02-int8 | sins_8k | n-shots | 1/h | 84.6% | 91.0% | 1.5 (20) | home 1.5 (2.1) | 92.2% | 99.8% | 0.916 |
| mn02-int8 | sins_8k | n-shots | 3/h | 87.0% | 93.2% | 3.4 (46) | home 3.4 (4.3) | 93.2% | 99.3% | 0.927 |
| mn02-int8 | sins_8k | n-shots | 6/h | 89.5% | 95.3% | 5.6 (76) | home 5.6 (6.8) | 94.2% | 98.9% | 0.940 |
| mn02-int8 | sins_8k | n-shots | 12/h | 91.7% | 95.8% | 8.2 (111) | home 8.2 (9.6) | 94.8% | 97.7% | 0.946 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 75.0% | 80.6% | 0.5 (7) | home 0.5 (1.0) | 87.5% | 99.9% | 0.857 |
| mn02-int8 | sins_8k | fixed | 1/h | 79.6% | 85.5% | 1.9 (26) | home 1.9 (2.7) | 89.7% | 99.8% | 0.886 |
| mn02-int8 | sins_8k | fixed | 3/h | 80.5% | 86.4% | 2.6 (35) | home 2.6 (3.4) | 90.2% | 99.8% | 0.891 |
| mn02-int8 | sins_8k | fixed | 6/h | 84.6% | 89.4% | 5.4 (73) | home 5.4 (6.5) | 91.6% | 98.4% | 0.910 |
| mn02-int8 | sins_8k | fixed | 12/h | 85.9% | 90.1% | 7.4 (100) | home 7.4 (8.7) | 92.0% | 97.8% | 0.915 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 29.4% | 31.9% | 0.3 (1) | city_center 4.6 (21.9) | 64.7% | 99.8% | 0.454 |
| mn04-int8 | asc_full | one-shot | 1/h | 29.4% | 31.9% | 0.3 (1) | city_center 4.6 (21.9) | 64.7% | 99.8% | 0.454 |
| mn04-int8 | asc_full | one-shot | 3/h | 41.3% | 45.1% | 1.2 (4) | city_center 9.2 (29.1) | 70.5% | 99.4% | 0.583 |
| mn04-int8 | asc_full | one-shot | 6/h | 51.1% | 55.8% | 3.4 (11) | bus 18.5 (42.2) | 75.0% | 97.9% | 0.671 |
| mn04-int8 | asc_full | one-shot | 12/h | 57.5% | 63.1% | 8.6 (28) | bus 32.3 (60.7) | 77.6% | 96.2% | 0.720 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 30.2% | 33.1% | 0.3 (1) | city_center 4.6 (21.9) | 65.1% | 99.8% | 0.464 |
| mn04-int8 | asc_full | n-shots | 1/h | 30.2% | 33.1% | 0.3 (1) | city_center 4.6 (21.9) | 65.1% | 99.8% | 0.464 |
| mn04-int8 | asc_full | n-shots | 3/h | 42.7% | 46.7% | 0.9 (3) | bus 4.6 (21.9) | 71.2% | 99.1% | 0.597 |
| mn04-int8 | asc_full | n-shots | 6/h | 51.3% | 55.9% | 4.0 (13) | bus 32.3 (60.7) | 75.1% | 98.0% | 0.673 |
| mn04-int8 | asc_full | n-shots | 12/h | 57.6% | 63.0% | 10.2 (33) | bus 50.8 (84.0) | 77.6% | 96.1% | 0.720 |
| mn04-int8 | asc_full | fixed | 0.5/h | 23.7% | 26.1% | 0.3 (1) | city_center 4.6 (21.9) | 61.8% | 99.6% | 0.383 |
| mn04-int8 | asc_full | fixed | 1/h | 23.7% | 26.1% | 0.3 (1) | city_center 4.6 (21.9) | 61.8% | 99.6% | 0.383 |
| mn04-int8 | asc_full | fixed | 3/h | 38.3% | 41.8% | 1.5 (5) | bus 4.6 (21.9) | 68.8% | 98.5% | 0.551 |
| mn04-int8 | asc_full | fixed | 6/h | 45.3% | 48.9% | 4.3 (14) | bus 27.7 (54.7) | 72.2% | 98.2% | 0.620 |
| mn04-int8 | asc_full | fixed | 12/h | 51.1% | 56.2% | 9.2 (30) | bus 46.2 (78.3) | 74.7% | 96.7% | 0.669 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 61.6% | 75.0% | 0.8 (11) | home 0.8 (1.3) | 80.7% | 99.7% | 0.762 |
| mn04-int8 | sins_8k | one-shot | 1/h | 65.2% | 81.2% | 1.1 (15) | home 1.1 (1.7) | 82.5% | 99.5% | 0.788 |
| mn04-int8 | sins_8k | one-shot | 3/h | 75.5% | 88.1% | 2.1 (28) | home 2.1 (2.8) | 87.5% | 99.2% | 0.858 |
| mn04-int8 | sins_8k | one-shot | 6/h | 78.5% | 90.8% | 4.1 (56) | home 4.1 (5.2) | 88.7% | 98.6% | 0.874 |
| mn04-int8 | sins_8k | one-shot | 12/h | 83.1% | 93.3% | 6.8 (93) | home 6.8 (8.1) | 90.4% | 97.2% | 0.896 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 64.5% | 75.9% | 0.8 (11) | home 0.8 (1.3) | 82.2% | 99.7% | 0.783 |
| mn04-int8 | sins_8k | n-shots | 1/h | 66.6% | 81.3% | 1.3 (18) | home 1.3 (2.0) | 83.1% | 99.6% | 0.798 |
| mn04-int8 | sins_8k | n-shots | 3/h | 75.3% | 88.0% | 2.7 (36) | home 2.7 (3.5) | 87.3% | 99.1% | 0.856 |
| mn04-int8 | sins_8k | n-shots | 6/h | 79.6% | 91.0% | 4.4 (60) | home 4.4 (5.5) | 89.2% | 98.6% | 0.881 |
| mn04-int8 | sins_8k | n-shots | 12/h | 84.6% | 93.2% | 7.4 (101) | home 7.4 (8.8) | 91.1% | 97.3% | 0.905 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 53.3% | 61.1% | 0.4 (5) | home 0.4 (0.8) | 76.6% | 99.9% | 0.695 |
| mn04-int8 | sins_8k | fixed | 1/h | 59.8% | 72.0% | 1.3 (18) | home 1.3 (2.0) | 79.8% | 99.6% | 0.747 |
| mn04-int8 | sins_8k | fixed | 3/h | 70.3% | 82.4% | 3.0 (41) | home 3.0 (3.9) | 84.8% | 99.0% | 0.823 |
| mn04-int8 | sins_8k | fixed | 6/h | 74.3% | 84.4% | 4.5 (61) | home 4.5 (5.6) | 86.6% | 98.5% | 0.847 |
| mn04-int8 | sins_8k | fixed | 12/h | 79.9% | 87.5% | 8.1 (110) | home 8.1 (9.5) | 88.7% | 97.1% | 0.877 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 28.4% / 1.2 | 27.6% / 1.5 | 25.3% / 2.2 |
| mn02 | asc_full | 1/h | 28.4% / 1.2 | 27.6% / 1.5 | 25.3% / 2.2 |
| mn02 | asc_full | 3/h | 40.5% / 4.0 | 40.8% / 4.9 | 38.7% / 5.2 |
| mn02 | asc_full | 6/h | 48.5% / 6.8 | 48.1% / 9.8 | 42.8% / 9.8 |
| mn02 | asc_full | 12/h | 53.4% / 10.8 | 52.9% / 15.1 | 48.4% / 15.1 |
| mn02 | sins_8k | 0.5/h | 80.2% / 1.4 | 79.7% / 1.3 | 73.3% / 0.8 |
| mn02 | sins_8k | 1/h | 80.3% / 1.6 | 81.2% / 1.8 | 76.9% / 1.8 |
| mn02 | sins_8k | 3/h | 85.2% / 3.3 | 85.6% / 3.8 | 81.1% / 3.5 |
| mn02 | sins_8k | 6/h | 89.1% / 6.0 | 89.0% / 5.8 | 84.3% / 6.2 |
| mn02 | sins_8k | 12/h | 90.7% / 9.9 | 90.6% / 10.1 | 85.5% / 10.8 |
| mn02-int8 | asc_full | 0.5/h | 25.2% / 1.2 | 25.1% / 1.2 | 21.0% / 1.2 |
| mn02-int8 | asc_full | 1/h | 25.2% / 1.2 | 25.1% / 1.2 | 21.0% / 1.2 |
| mn02-int8 | asc_full | 3/h | 35.6% / 1.5 | 37.3% / 3.1 | 32.6% / 2.8 |
| mn02-int8 | asc_full | 6/h | 45.9% / 4.9 | 45.7% / 5.8 | 41.6% / 6.5 |
| mn02-int8 | asc_full | 12/h | 51.1% / 8.0 | 50.3% / 8.0 | 46.5% / 8.9 |
| mn02-int8 | sins_8k | 0.5/h | 83.3% / 1.0 | 82.9% / 1.1 | 75.0% / 0.5 |
| mn02-int8 | sins_8k | 1/h | 84.2% / 1.6 | 84.6% / 1.5 | 79.6% / 1.9 |
| mn02-int8 | sins_8k | 3/h | 86.6% / 3.3 | 87.0% / 3.4 | 80.5% / 2.6 |
| mn02-int8 | sins_8k | 6/h | 88.3% / 5.0 | 89.5% / 5.6 | 84.6% / 5.4 |
| mn02-int8 | sins_8k | 12/h | 91.4% / 8.8 | 91.7% / 8.2 | 85.9% / 7.4 |
| mn04 | asc_full | 0.5/h | 36.8% / 0.3 | 35.5% / 0.3 | 30.0% / 0.6 |
| mn04 | asc_full | 1/h | 36.8% / 0.3 | 35.5% / 0.3 | 30.0% / 0.6 |
| mn04 | asc_full | 3/h | 47.3% / 0.6 | 47.9% / 0.6 | 40.9% / 0.9 |
| mn04 | asc_full | 6/h | 54.0% / 3.4 | 53.5% / 3.7 | 49.1% / 4.0 |
| mn04 | asc_full | 12/h | 59.8% / 8.0 | 59.1% / 8.0 | 52.4% / 7.7 |
| mn04 | sins_8k | 0.5/h | 61.9% / 0.5 | 62.3% / 0.5 | 54.1% / 0.5 |
| mn04 | sins_8k | 1/h | 62.8% / 0.5 | 64.8% / 0.5 | 61.4% / 1.7 |
| mn04 | sins_8k | 3/h | 72.0% / 1.5 | 72.2% / 1.7 | 66.1% / 2.5 |
| mn04 | sins_8k | 6/h | 77.7% / 3.2 | 77.4% / 3.6 | 70.8% / 4.5 |
| mn04 | sins_8k | 12/h | 81.4% / 8.3 | 81.7% / 8.7 | 76.7% / 9.4 |
| mn04-int8 | asc_full | 0.5/h | 29.4% / 0.3 | 30.2% / 0.3 | 23.7% / 0.3 |
| mn04-int8 | asc_full | 1/h | 29.4% / 0.3 | 30.2% / 0.3 | 23.7% / 0.3 |
| mn04-int8 | asc_full | 3/h | 41.3% / 1.2 | 42.7% / 0.9 | 38.3% / 1.5 |
| mn04-int8 | asc_full | 6/h | 51.1% / 3.4 | 51.3% / 4.0 | 45.3% / 4.3 |
| mn04-int8 | asc_full | 12/h | 57.5% / 8.6 | 57.6% / 10.2 | 51.1% / 9.2 |
| mn04-int8 | sins_8k | 0.5/h | 61.6% / 0.8 | 64.5% / 0.8 | 53.3% / 0.4 |
| mn04-int8 | sins_8k | 1/h | 65.2% / 1.1 | 66.6% / 1.3 | 59.8% / 1.3 |
| mn04-int8 | sins_8k | 3/h | 75.5% / 2.1 | 75.3% / 2.7 | 70.3% / 3.0 |
| mn04-int8 | sins_8k | 6/h | 78.5% / 4.1 | 79.6% / 4.4 | 74.3% / 4.5 |
| mn04-int8 | sins_8k | 12/h | 83.1% / 6.8 | 84.6% / 7.4 | 79.9% / 8.1 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 36.6% | 43.2% | 6.6% | 2.14 s | 0.31 (1) | - | fireworks 16%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 36.6% | 37.6% | 5.0% | 2.04 s | 0.31 (1) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 33.0% | 38.1% | 3.7% | 2.23 s | 0.00 (0) | - | siren 5%, shout_yell 3%, glass_break 0% |
| alarm | 1-of-1 | 51 | 23.5% | 35.3% | 0.0% | 3.77 s | 0.00 (0) | - | siren 12% |
| baby_cry | 1-of-1 | 120 | 24.2% | 35.8% | 0.0% | 3.86 s | 0.00 (0) | - | scream 26% |
| siren | 1-of-1 | 141 | 63.1% | 63.1% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 2.7% | 4.3% | 0.0% | 5.10 s | 0.31 (1) | - | gunshot 2% |
| fireworks | 1-of-1 | 210 | 42.9% | 46.7% | 2.4% | 2.87 s | 0.31 (1) | - | gunshot 9%, glass_break 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 13.6% | 13.6% | 0.4% | 2.94 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 36.2% | 41.6% | 0.0% | 3.56 s | 0.31 (1) | - | fireworks 18%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 36.6% | 37.6% | 5.0% | 2.04 s | 0.31 (1) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 33.0% | 38.1% | 3.7% | 2.23 s | 0.00 (0) | - | siren 5%, shout_yell 3%, glass_break 0% |
| alarm | 2-of-2 | 51 | 27.5% | 39.2% | 0.0% | 5.15 s | 0.00 (0) | - | siren 12% |
| baby_cry | 2-of-2 | 120 | 10.8% | 28.3% | 0.0% | 5.26 s | 0.00 (0) | - | scream 26% |
| siren | 1-of-1 | 141 | 63.1% | 63.8% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 9% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 2.7% | 6.3% | 0.0% | 5.10 s | 0.31 (1) | - | fireworks 2%, gunshot 2% |
| fireworks | 2-of-2 | 210 | 42.4% | 44.8% | 0.0% | 4.27 s | 0.62 (2) | - | gunshot 10%, glass_break 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 13.6% | 13.6% | 0.4% | 2.94 s | 0.00 (0) | - | - |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 36.2% | 42.0% | 0.0% | 3.56 s | 0.31 (1) | - | fireworks 18%, glass_break 4% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 36.2% | 36.6% | 0.0% | 3.57 s | 1.23 (4) | - | gunshot 1% |
| scream | 2-of-2 | 273 | 21.6% | 26.4% | 0.0% | 3.81 s | 0.00 (0) | - | siren 5%, shout_yell 1%, glass_break 0% |
| alarm | 2-of-2 | 51 | 27.5% | 43.1% | 0.0% | 5.15 s | 0.00 (0) | - | siren 18% |
| baby_cry | 2-of-2 | 120 | 10.8% | 20.8% | 0.0% | 5.26 s | 0.00 (0) | - | scream 15%, shout_yell 1% |
| siren | 2-of-2 | 141 | 66.0% | 66.0% | 0.0% | 4.45 s | 0.00 (0) | - | alarm 9% |
| shout_yell | 2-of-2 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 1.6% | 5.5% | 0.0% | 7.89 s | 0.00 (0) | - | fireworks 2%, gunshot 2%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 42.4% | 45.7% | 0.0% | 4.27 s | 0.62 (2) | - | gunshot 10%, glass_break 3%, fire 0% |
| dog_bark | 2-of-2 | 243 | 8.2% | 8.2% | 0.0% | 4.25 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 65.0% | 96.7% | 11.9% | 1.90 s | 0.00 (0) | - | fireworks 88%, explosion 87%, glass_break 14% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.15 (2) | - | fireworks 83%, gunshot 44%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 84.9% | 88.5% | 17.6% | 1.76 s | 0.00 (0) | - | explosion 13%, fireworks 9%, gunshot 6% |
| scream | 1-of-1 | 273 | 82.1% | 86.4% | 15.0% | 1.83 s | 0.00 (0) | - | siren 21%, baby_cry 19%, shout_yell 9% |
| alarm | 1-of-1 | 51 | 64.7% | 88.2% | 2.0% | 3.01 s | 0.37 (5) | Alarm, Beep, bleep | siren 41%, dog_bark 10%, explosion 6% |
| baby_cry | 1-of-1 | 120 | 97.5% | 98.3% | 0.0% | 2.53 s | 0.07 (1) | - | scream 36%, dog_bark 6%, siren 3% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 5.7% | 2.48 s | 0.52 (7) | - | alarm 26%, explosion 9%, dog_bark 5% |
| shout_yell | 1-of-1 | 69 | 1.4% | 17.4% | 0.0% | 2.35 s | 0.07 (1) | - | scream 12%, baby_cry 6%, fire 1% |
| fire | 1-of-1 | 255 | 63.5% | 87.1% | 2.0% | 2.98 s | 0.37 (5) | - | explosion 74%, fireworks 47%, gunshot 5% |
| fireworks | 1-of-1 | 210 | 98.1% | 98.1% | 22.4% | 1.72 s | 0.00 (0) | - | explosion 94%, fire 23%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 2% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 65.0% | 96.7% | 11.9% | 1.90 s | 0.00 (0) | - | fireworks 88%, explosion 87%, glass_break 14% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.15 (2) | - | fireworks 83%, gunshot 44%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 84.9% | 88.5% | 17.6% | 1.76 s | 0.00 (0) | - | explosion 13%, fireworks 9%, gunshot 6% |
| scream | 1-of-1 | 273 | 82.1% | 86.4% | 15.0% | 1.83 s | 0.00 (0) | - | siren 21%, baby_cry 18%, shout_yell 12% |
| alarm | 1-of-1 | 51 | 64.7% | 88.2% | 2.0% | 3.01 s | 0.37 (5) | Alarm, Beep, bleep | siren 41%, dog_bark 10%, explosion 6% |
| baby_cry | 2-of-2 | 120 | 95.0% | 96.7% | 0.0% | 4.20 s | 0.00 (0) | - | scream 36%, dog_bark 6%, siren 3% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 5.7% | 2.48 s | 0.52 (7) | - | alarm 26%, explosion 9%, dog_bark 5% |
| shout_yell | 2-of-2 | 69 | 2.9% | 15.9% | 0.0% | 3.76 s | 0.22 (3) | - | scream 12%, baby_cry 6%, dog_bark 1% |
| fire | 2-of-3 | 255 | 71.0% | 90.6% | 0.0% | 4.81 s | 0.44 (6) | - | explosion 74%, fireworks 47%, gunshot 5% |
| fireworks | 1-of-1 | 210 | 98.1% | 98.1% | 22.4% | 1.72 s | 0.00 (0) | - | explosion 94%, fire 30%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 2% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 66.7% | 90.5% | 0.0% | 3.48 s | 0.00 (0) | - | fireworks 89%, explosion 79%, glass_break 25% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.63 s | 0.22 (3) | - | fireworks 67%, gunshot 56%, glass_break 17% |
| glass_break | 2-of-2 | 279 | 73.1% | 76.7% | 0.0% | 3.37 s | 0.00 (0) | - | explosion 10%, fireworks 9%, gunshot 5% |
| scream | 2-of-2 | 273 | 66.7% | 74.4% | 0.0% | 3.61 s | 0.00 (0) | - | siren 19%, baby_cry 18%, shout_yell 12% |
| alarm | 2-of-2 | 51 | 54.9% | 78.4% | 0.0% | 4.77 s | 0.22 (3) | Alarm, Beep, bleep | siren 47%, fireworks 12%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 95.0% | 96.7% | 0.0% | 4.20 s | 0.00 (0) | - | scream 24%, dog_bark 4%, siren 1% |
| siren | 2-of-2 | 141 | 95.7% | 95.7% | 0.0% | 4.23 s | 0.29 (4) | - | alarm 23%, explosion 1%, dog_bark 1% |
| shout_yell | 2-of-2 | 69 | 2.9% | 13.0% | 0.0% | 3.76 s | 0.22 (3) | - | baby_cry 6%, scream 4%, dog_bark 1% |
| fire | 2-of-2 | 255 | 70.6% | 86.3% | 0.0% | 4.81 s | 0.44 (6) | - | explosion 50%, fireworks 50%, gunshot 6% |
| fireworks | 2-of-2 | 210 | 97.6% | 99.0% | 0.0% | 3.60 s | 0.29 (4) | - | explosion 90%, fire 30%, gunshot 24% |
| dog_bark | 2-of-2 | 243 | 95.5% | 95.5% | 0.0% | 3.93 s | 0.15 (2) | - | fireworks 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.2% | 56.0% | 9.5% | 1.86 s | 0.00 (0) | - | fireworks 27%, glass_break 3%, explosion 1% |
| explosion | 1-of-1 | 18 | 27.8% | 44.4% | 5.6% | 1.28 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 63.1% | 63.8% | 10.8% | 1.93 s | 0.00 (0) | - | gunshot 5%, fireworks 0% |
| scream | 1-of-1 | 273 | 29.3% | 30.4% | 2.2% | 2.33 s | 0.00 (0) | - | shout_yell 4%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 23.5% | 35.3% | 0.0% | 3.27 s | 0.00 (0) | - | siren 16% |
| baby_cry | 1-of-1 | 120 | 64.2% | 65.8% | 0.0% | 3.48 s | 0.00 (0) | - | scream 11% |
| siren | 1-of-1 | 141 | 68.1% | 69.5% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 1.4% | 5.8% | 0.0% | 7.35 s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 10.2% | 0.0% | 3.51 s | 0.31 (1) | - | gunshot 4%, fireworks 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 51.4% | 52.4% | 5.2% | 2.68 s | 0.00 (0) | - | gunshot 8%, glass_break 1%, explosion 1% |
| dog_bark | 1-of-1 | 243 | 11.5% | 11.5% | 0.0% | 2.84 s | 0.00 (0) | - | - |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.2% | 56.0% | 9.5% | 1.86 s | 0.00 (0) | - | fireworks 27%, glass_break 3%, explosion 1% |
| explosion | 2-of-2 | 18 | 22.2% | 44.4% | 0.0% | 3.19 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 63.1% | 63.8% | 10.8% | 1.93 s | 0.00 (0) | - | gunshot 5%, fireworks 0% |
| scream | 1-of-1 | 273 | 29.3% | 30.4% | 2.2% | 2.33 s | 0.00 (0) | - | shout_yell 4% |
| alarm | 1-of-1 | 51 | 23.5% | 35.3% | 0.0% | 3.27 s | 0.00 (0) | - | siren 16% |
| baby_cry | 2-of-2 | 120 | 45.0% | 50.0% | 0.0% | 5.29 s | 0.00 (0) | - | scream 11% |
| siren | 1-of-1 | 141 | 68.1% | 69.5% | 2.1% | 3.01 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 1.4% | 5.8% | 0.0% | 7.35 s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 10.2% | 0.0% | 3.51 s | 0.31 (1) | - | gunshot 4%, fireworks 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 51.4% | 52.4% | 5.2% | 2.68 s | 0.00 (0) | - | gunshot 8%, explosion 1%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 11.5% | 11.5% | 0.0% | 2.84 s | 0.00 (0) | - | - |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 39.5% | 44.4% | 0.0% | 3.55 s | 0.00 (0) | - | fireworks 17%, explosion 1%, glass_break 1% |
| explosion | 2-of-2 | 18 | 22.2% | 38.9% | 0.0% | 3.19 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 47.7% | 49.1% | 0.0% | 3.56 s | 0.00 (0) | - | gunshot 4% |
| scream | 2-of-2 | 273 | 22.7% | 22.7% | 0.0% | 3.80 s | 0.00 (0) | - | shout_yell 1% |
| alarm | 2-of-2 | 51 | 25.5% | 37.3% | 0.0% | 5.28 s | 0.31 (1) | - | siren 14% |
| baby_cry | 2-of-2 | 120 | 45.0% | 49.2% | 0.0% | 5.29 s | 0.00 (0) | - | scream 7% |
| siren | 2-of-2 | 141 | 67.4% | 68.1% | 0.0% | 4.56 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 4.3% | 0.0% | 9.35 s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 1.2% | 5.1% | 0.0% | 4.68 s | 0.31 (1) | - | gunshot 3%, glass_break 1%, fireworks 1% |
| fireworks | 2-of-2 | 210 | 44.3% | 45.7% | 0.0% | 4.02 s | 0.00 (0) | - | gunshot 9%, explosion 1% |
| dog_bark | 2-of-2 | 243 | 7.0% | 7.4% | 0.0% | 4.25 s | 0.00 (0) | - | glass_break 0% |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 9.5% | 75.3% | 2.1% | 1.94 s | 0.00 (0) | - | fireworks 61%, explosion 30%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 44% |
| glass_break | 1-of-1 | 279 | 69.5% | 72.0% | 9.0% | 2.00 s | 0.15 (2) | Chink, clink | explosion 4%, fireworks 3%, alarm 1% |
| scream | 1-of-1 | 273 | 75.1% | 76.2% | 11.0% | 1.93 s | 0.00 (0) | - | shout_yell 21%, baby_cry 2%, siren 0% |
| alarm | 1-of-1 | 51 | 52.9% | 60.8% | 2.0% | 3.10 s | 0.00 (0) | Alarm, Buzzer, Beep, bleep | siren 22% |
| baby_cry | 1-of-1 | 120 | 80.0% | 80.8% | 0.8% | 3.29 s | 0.00 (0) | - | scream 13% |
| siren | 1-of-1 | 141 | 91.5% | 91.5% | 2.8% | 3.02 s | 0.07 (1) | - | alarm 15%, explosion 1%, scream 1% |
| shout_yell | 1-of-1 | 69 | 5.8% | 14.5% | 0.0% | 5.50 s | 0.15 (2) | - | scream 7%, baby_cry 3% |
| fire | 1-of-1 | 255 | 31.8% | 59.6% | 0.0% | 3.49 s | 0.15 (2) | - | explosion 32%, fireworks 23%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 94.8% | 94.8% | 20.5% | 1.72 s | 0.00 (0) | - | explosion 46%, fire 3%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 90.1% | 90.1% | 12.8% | 2.22 s | 0.00 (0) | - | - |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 15.2% | 77.4% | 0.0% | 3.93 s | 0.00 (0) | - | fireworks 61%, explosion 30%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 44% |
| glass_break | 1-of-1 | 279 | 69.5% | 71.3% | 9.0% | 2.00 s | 0.15 (2) | Chink, clink | explosion 4%, fireworks 3%, fire 1% |
| scream | 1-of-1 | 273 | 75.1% | 77.7% | 11.0% | 1.93 s | 0.00 (0) | - | shout_yell 21%, baby_cry 10%, siren 1% |
| alarm | 2-of-2 | 51 | 66.7% | 80.4% | 0.0% | 5.03 s | 0.00 (0) | Alarm, Buzzer, Beep, bleep | siren 25% |
| baby_cry | 2-of-2 | 120 | 87.5% | 87.5% | 0.0% | 4.25 s | 0.00 (0) | - | scream 13% |
| siren | 2-of-2 | 141 | 92.2% | 92.2% | 0.0% | 4.45 s | 0.07 (1) | - | alarm 12%, explosion 1%, scream 1% |
| shout_yell | 1-of-1 | 69 | 5.8% | 15.9% | 0.0% | 5.50 s | 0.15 (2) | - | scream 7%, baby_cry 6% |
| fire | 2-of-2 | 255 | 34.5% | 63.5% | 0.0% | 4.98 s | 0.15 (2) | - | explosion 32%, fireworks 23%, siren 1% |
| fireworks | 1-of-1 | 210 | 94.8% | 94.8% | 20.5% | 1.72 s | 0.00 (0) | - | explosion 46%, fire 2%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 90.1% | 90.1% | 12.8% | 2.22 s | 0.00 (0) | - | - |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 15.2% | 71.2% | 0.0% | 3.93 s | 0.00 (0) | - | fireworks 51%, explosion 34%, glass_break 2% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.63 s | 0.66 (9) | Bang | fireworks 33% |
| glass_break | 2-of-2 | 279 | 58.8% | 61.6% | 0.0% | 3.58 s | 0.37 (5) | Chink, clink | explosion 13%, fireworks 2%, fire 1% |
| scream | 2-of-2 | 273 | 61.2% | 63.0% | 0.0% | 3.70 s | 0.00 (0) | - | baby_cry 10%, shout_yell 9%, siren 1% |
| alarm | 2-of-2 | 51 | 66.7% | 82.4% | 0.0% | 5.03 s | 0.00 (0) | Alarm, Buzzer, Beep, bleep | siren 25%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 87.5% | 87.5% | 0.0% | 4.25 s | 0.00 (0) | - | scream 8% |
| siren | 2-of-2 | 141 | 92.2% | 92.2% | 0.0% | 4.45 s | 0.07 (1) | - | alarm 12%, explosion 1%, fire 1% |
| shout_yell | 2-of-2 | 69 | 1.4% | 10.1% | 0.0% | 9.26 s | 0.07 (1) | - | baby_cry 6%, scream 4% |
| fire | 2-of-2 | 255 | 34.5% | 61.2% | 0.0% | 4.98 s | 0.15 (2) | - | explosion 33%, fireworks 12%, siren 1% |
| fireworks | 2-of-2 | 210 | 91.0% | 92.4% | 0.0% | 3.60 s | 0.00 (0) | - | explosion 70%, fire 2%, gunshot 1% |
| dog_bark | 2-of-2 | 243 | 95.9% | 95.9% | 0.0% | 3.88 s | 0.37 (5) | - | - |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 38.3% | 47.3% | 7.0% | 2.07 s | 0.62 (2) | Burst, pop | fireworks 21%, explosion 4%, glass_break 0% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 20.1% | 21.1% | 1.8% | 2.32 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 27.8% | 32.2% | 2.9% | 2.50 s | 0.00 (0) | - | shout_yell 6%, siren 5%, fireworks 0% |
| alarm | 1-of-1 | 51 | 15.7% | 29.4% | 0.0% | 3.28 s | 0.00 (0) | Beep, bleep | siren 14% |
| baby_cry | 1-of-1 | 120 | 30.0% | 38.3% | 0.0% | 3.83 s | 0.00 (0) | - | scream 22%, shout_yell 2% |
| siren | 1-of-1 | 141 | 58.9% | 58.9% | 0.7% | 3.12 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 2.9% | 5.8% | 0.0% | 2.97 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.9% | 7.1% | 0.0% | 4.98 s | 0.00 (0) | - | gunshot 1%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 43.3% | 46.2% | 3.3% | 2.55 s | 0.62 (2) | - | gunshot 10%, explosion 2%, fire 1% |
| dog_bark | 1-of-1 | 243 | 7.8% | 7.8% | 0.4% | 3.09 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 38.3% | 47.7% | 7.0% | 2.07 s | 0.62 (2) | Burst, pop | fireworks 21%, explosion 3%, glass_break 2% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 3.28 s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-3 | 279 | 24.7% | 25.8% | 0.0% | 3.66 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 27.8% | 32.2% | 2.9% | 2.50 s | 0.00 (0) | - | shout_yell 6%, siren 5%, fireworks 0% |
| alarm | 2-of-2 | 51 | 21.6% | 35.3% | 0.0% | 5.27 s | 0.00 (0) | Beep, bleep | siren 14% |
| baby_cry | 2-of-2 | 120 | 14.2% | 26.7% | 0.0% | 5.26 s | 0.00 (0) | - | scream 22%, shout_yell 2% |
| siren | 1-of-1 | 141 | 58.9% | 58.9% | 0.7% | 3.12 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 2.9% | 5.8% | 0.0% | 2.97 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.9% | 8.2% | 0.0% | 4.98 s | 0.00 (0) | - | gunshot 1%, explosion 1%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 43.3% | 46.7% | 3.3% | 2.55 s | 0.62 (2) | - | gunshot 10%, explosion 3%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 7.8% | 7.8% | 0.4% | 3.09 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 27.6% | 39.1% | 0.0% | 3.54 s | 0.00 (0) | Burst, pop | fireworks 21%, explosion 3%, glass_break 2% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 0.0% | 3.28 s | 0.00 (0) | - | gunshot 6%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 24.7% | 24.7% | 0.0% | 3.66 s | 0.00 (0) | - | fireworks 0% |
| scream | 2-of-2 | 273 | 19.8% | 22.0% | 0.0% | 3.77 s | 0.00 (0) | - | shout_yell 3%, siren 2%, fireworks 0% |
| alarm | 2-of-2 | 51 | 21.6% | 31.4% | 0.0% | 5.27 s | 0.00 (0) | Beep, bleep | siren 10% |
| baby_cry | 2-of-2 | 120 | 14.2% | 26.7% | 0.0% | 5.26 s | 0.00 (0) | - | scream 20%, shout_yell 2% |
| siren | 2-of-2 | 141 | 48.9% | 48.9% | 0.0% | 4.76 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 2.9% | 0.0% | 5.38 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 4.7% | 6.7% | 0.0% | 5.30 s | 0.62 (2) | - | gunshot 1%, explosion 1%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 42.4% | 44.3% | 0.0% | 4.31 s | 0.62 (2) | - | gunshot 5%, explosion 3%, glass_break 1% |
| dog_bark | 2-of-2 | 243 | 4.1% | 4.1% | 0.0% | 4.26 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 77.8% | 97.5% | 16.9% | 1.74 s | 0.07 (1) | Burst, pop | fireworks 90%, explosion 78%, glass_break 26% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | - | gunshot 100%, fireworks 78%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 91.0% | 18.6% | 1.76 s | 0.00 (0) | - | fireworks 8%, gunshot 8%, explosion 7% |
| scream | 1-of-1 | 273 | 92.3% | 93.8% | 19.0% | 1.81 s | 0.07 (1) | - | shout_yell 35%, siren 25%, baby_cry 17% |
| alarm | 1-of-1 | 51 | 62.7% | 84.3% | 2.0% | 2.79 s | 0.59 (8) | Alarm, Buzzer, Beep, bleep | siren 37%, dog_bark 8% |
| baby_cry | 1-of-1 | 120 | 95.0% | 97.5% | 3.3% | 2.56 s | 0.00 (0) | - | scream 60%, dog_bark 6%, siren 4% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 6.4% | 2.46 s | 0.29 (4) | - | alarm 28%, scream 8%, dog_bark 5% |
| shout_yell | 1-of-1 | 69 | 4.3% | 24.6% | 0.0% | 2.35 s | 0.22 (3) | - | scream 22%, baby_cry 6%, fire 1% |
| fire | 1-of-1 | 255 | 69.8% | 84.3% | 1.6% | 2.94 s | 0.37 (5) | - | explosion 42%, fireworks 31%, gunshot 13% |
| fireworks | 1-of-1 | 210 | 97.6% | 98.6% | 21.9% | 1.72 s | 0.07 (1) | - | explosion 87%, gunshot 65%, fire 39% |
| dog_bark | 1-of-1 | 243 | 92.6% | 92.6% | 14.8% | 2.12 s | 0.00 (0) | - | scream 1%, explosion 0%, siren 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 77.8% | 97.5% | 16.9% | 1.74 s | 0.07 (1) | Burst, pop | fireworks 90%, explosion 78%, glass_break 26% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | - | gunshot 100%, fireworks 78%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 90.7% | 18.6% | 1.76 s | 0.00 (0) | - | fireworks 8%, gunshot 8%, explosion 7% |
| scream | 1-of-1 | 273 | 92.3% | 93.8% | 19.0% | 1.81 s | 0.07 (1) | - | shout_yell 31%, siren 25%, baby_cry 18% |
| alarm | 1-of-1 | 51 | 62.7% | 84.3% | 2.0% | 2.79 s | 0.59 (8) | Alarm, Buzzer, Beep, bleep | siren 37%, dog_bark 8% |
| baby_cry | 2-of-2 | 120 | 95.0% | 96.7% | 0.0% | 4.26 s | 0.00 (0) | - | scream 60%, dog_bark 6%, siren 4% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 6.4% | 2.46 s | 0.29 (4) | - | alarm 28%, scream 8%, dog_bark 5% |
| shout_yell | 2-of-3 | 69 | 5.8% | 23.2% | 0.0% | 3.51 s | 0.15 (2) | - | scream 22%, baby_cry 9%, dog_bark 1% |
| fire | 2-of-3 | 255 | 72.2% | 87.5% | 0.0% | 4.81 s | 0.22 (3) | - | explosion 42%, fireworks 31%, gunshot 13% |
| fireworks | 1-of-1 | 210 | 97.6% | 98.6% | 21.9% | 1.72 s | 0.07 (1) | - | explosion 87%, gunshot 65%, fire 42% |
| dog_bark | 1-of-1 | 243 | 92.6% | 92.6% | 14.8% | 2.12 s | 0.00 (0) | - | scream 1%, explosion 0%, siren 0% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 72.0% | 88.9% | 0.0% | 3.44 s | 0.00 (0) | Burst, pop | fireworks 81%, explosion 62%, glass_break 29% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.68 s | 0.00 (0) | - | gunshot 94%, fireworks 56%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 75.3% | 77.4% | 0.0% | 3.37 s | 0.00 (0) | - | fireworks 5%, gunshot 4%, explosion 4% |
| scream | 2-of-2 | 273 | 78.8% | 81.3% | 0.0% | 3.59 s | 0.15 (2) | - | shout_yell 30%, siren 26%, baby_cry 18% |
| alarm | 2-of-2 | 51 | 68.6% | 92.2% | 0.0% | 4.66 s | 0.59 (8) | Alarm, Buzzer, Beep, bleep | siren 51%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 95.0% | 97.5% | 0.0% | 4.26 s | 0.00 (0) | - | scream 46%, dog_bark 7%, siren 3% |
| siren | 2-of-2 | 141 | 97.9% | 97.9% | 0.0% | 4.15 s | 0.66 (9) | - | alarm 33%, scream 4%, shout_yell 1% |
| shout_yell | 2-of-2 | 69 | 5.8% | 15.9% | 0.0% | 3.51 s | 0.15 (2) | - | scream 13%, baby_cry 9%, alarm 3% |
| fire | 2-of-2 | 255 | 69.8% | 82.4% | 0.0% | 4.75 s | 0.22 (3) | - | explosion 29%, fireworks 24%, gunshot 11% |
| fireworks | 2-of-2 | 210 | 95.7% | 97.1% | 0.0% | 3.60 s | 0.29 (4) | - | explosion 72%, gunshot 60%, fire 40% |
| dog_bark | 2-of-2 | 243 | 93.0% | 93.4% | 0.0% | 3.93 s | 0.00 (0) | - | siren 3% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 27.6% | 32.9% | 4.1% | 2.19 s | 0.00 (0) | - | fireworks 5%, glass_break 2% |
| explosion | 1-of-1 | 18 | 5.6% | 22.2% | 0.0% | 2.96 s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 60.6% | 60.9% | 9.3% | 1.97 s | 0.00 (0) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 30.8% | 31.1% | 1.1% | 2.39 s | 0.00 (0) | - | shout_yell 1%, glass_break 0% |
| alarm | 1-of-1 | 51 | 9.8% | 23.5% | 0.0% | 3.29 s | 0.00 (0) | - | siren 16% |
| baby_cry | 1-of-1 | 120 | 44.2% | 50.8% | 0.0% | 3.77 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 70.9% | 70.9% | 2.1% | 3.09 s | 0.31 (1) | - | alarm 3%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 7.1% | 0.0% | 3.98 s | 0.00 (0) | - | glass_break 1%, gunshot 1%, explosion 0% |
| fireworks | 1-of-1 | 210 | 28.6% | 31.0% | 2.4% | 2.81 s | 0.00 (0) | - | gunshot 2%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 3.3% | 3.3% | 0.0% | 2.28 s | 0.00 (0) | - | - |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 33.3% | 37.0% | 0.0% | 3.51 s | 0.00 (0) | - | fireworks 5%, glass_break 2% |
| explosion | 1-of-1 | 18 | 5.6% | 27.8% | 0.0% | 2.96 s | 0.00 (0) | - | gunshot 17%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 60.6% | 60.6% | 9.3% | 1.97 s | 0.00 (0) | - | gunshot 3% |
| scream | 1-of-1 | 273 | 30.8% | 31.1% | 1.1% | 2.39 s | 0.00 (0) | - | shout_yell 1%, glass_break 0% |
| alarm | 2-of-2 | 51 | 13.7% | 27.5% | 0.0% | 5.28 s | 0.00 (0) | - | siren 16% |
| baby_cry | 2-of-2 | 120 | 44.2% | 50.0% | 0.0% | 5.18 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 70.9% | 71.6% | 2.1% | 3.09 s | 0.31 (1) | - | alarm 2%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 4.7% | 9.0% | 0.0% | 3.98 s | 0.00 (0) | - | gunshot 3%, glass_break 1%, explosion 0% |
| fireworks | 1-of-1 | 210 | 28.6% | 34.3% | 2.4% | 2.81 s | 0.00 (0) | - | gunshot 6%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 3.3% | 3.3% | 0.0% | 2.28 s | 0.00 (0) | - | - |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 32.9% | 35.8% | 0.0% | 3.48 s | 0.00 (0) | - | fireworks 2%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 43.4% | 44.8% | 0.0% | 3.62 s | 0.00 (0) | - | gunshot 3%, fire 0% |
| scream | 2-of-2 | 273 | 18.3% | 18.3% | 0.0% | 3.80 s | 0.00 (0) | - | shout_yell 0% |
| alarm | 2-of-2 | 51 | 13.7% | 21.6% | 0.0% | 5.28 s | 0.00 (0) | - | siren 8% |
| baby_cry | 2-of-2 | 120 | 44.2% | 46.7% | 0.0% | 5.18 s | 0.00 (0) | - | scream 5% |
| siren | 2-of-2 | 141 | 58.9% | 60.3% | 0.0% | 4.88 s | 0.00 (0) | - | alarm 2% |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 5.9% | 9.0% | 0.0% | 5.49 s | 0.31 (1) | - | gunshot 3%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 18.1% | 23.3% | 0.0% | 4.72 s | 0.00 (0) | - | gunshot 6% |
| dog_bark | 2-of-2 | 243 | 1.6% | 1.6% | 0.0% | 4.92 s | 0.00 (0) | - | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 12.8% | 87.7% | 2.5% | 1.93 s | 0.00 (0) | - | fireworks 78%, explosion 32%, glass_break 5% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 78%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 67.7% | 72.8% | 10.0% | 1.94 s | 0.44 (6) | Glass, Chink, clink | fireworks 7%, alarm 3%, explosion 2% |
| scream | 1-of-1 | 273 | 77.7% | 81.0% | 11.7% | 1.92 s | 0.00 (0) | - | shout_yell 22%, baby_cry 4%, alarm 1% |
| alarm | 1-of-1 | 51 | 51.0% | 62.7% | 2.0% | 3.17 s | 0.00 (0) | Buzzer, Beep, bleep | siren 20%, dog_bark 2% |
| baby_cry | 1-of-1 | 120 | 81.7% | 81.7% | 0.8% | 3.34 s | 0.00 (0) | - | scream 21%, shout_yell 1% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 2.8% | 3.12 s | 0.00 (0) | - | alarm 12%, scream 2%, explosion 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 15.9% | 0.0% | 7.26 s | 0.15 (2) | - | scream 6%, baby_cry 3%, dog_bark 3% |
| fire | 1-of-1 | 255 | 38.0% | 70.6% | 0.0% | 3.26 s | 0.37 (5) | - | explosion 37%, fireworks 36%, siren 1% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 23.3% | 1.64 s | 0.07 (1) | - | explosion 53%, fire 5%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 95.5% | 95.5% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 0%, scream 0% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 34.2% | 89.7% | 0.0% | 3.55 s | 0.00 (0) | - | fireworks 78%, explosion 32%, glass_break 5% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 22.2% | 1.68 s | 0.00 (0) | Bang | fireworks 78%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 67.7% | 73.5% | 10.0% | 1.94 s | 0.44 (6) | Glass, Chink, clink | fireworks 7%, alarm 3%, explosion 2% |
| scream | 1-of-1 | 273 | 77.7% | 81.0% | 11.7% | 1.92 s | 0.00 (0) | - | shout_yell 27%, baby_cry 5%, siren 1% |
| alarm | 1-of-1 | 51 | 51.0% | 64.7% | 2.0% | 3.17 s | 0.00 (0) | Buzzer, Beep, bleep | siren 25%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 80.8% | 80.8% | 0.0% | 4.44 s | 0.00 (0) | - | scream 21% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 4.48 s | 0.29 (4) | - | alarm 12%, scream 2%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 18.8% | 0.0% | 3.74 s | 0.37 (5) | - | scream 6%, baby_cry 3%, dog_bark 3% |
| fire | 2-of-3 | 255 | 25.1% | 67.1% | 0.0% | 5.19 s | 0.07 (1) | - | explosion 37%, fireworks 36%, siren 1% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 23.3% | 1.64 s | 0.07 (1) | - | explosion 53%, fire 2%, gunshot 2% |
| dog_bark | 1-of-1 | 243 | 95.5% | 95.5% | 15.6% | 2.12 s | 0.07 (1) | - | explosion 0%, scream 0% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 33.7% | 81.9% | 0.0% | 3.55 s | 0.00 (0) | - | fireworks 65%, explosion 37%, glass_break 1% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 3.63 s | 0.22 (3) | Bang | fireworks 44%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 46.2% | 49.1% | 0.0% | 3.56 s | 0.15 (2) | Glass, Chink, clink | explosion 7%, fireworks 2%, gunshot 1% |
| scream | 2-of-2 | 273 | 59.3% | 62.3% | 0.0% | 3.70 s | 0.00 (0) | - | shout_yell 27%, baby_cry 5%, siren 1% |
| alarm | 2-of-2 | 51 | 49.0% | 66.7% | 0.0% | 4.87 s | 0.00 (0) | Buzzer, Beep, bleep | siren 25%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 80.8% | 80.8% | 0.0% | 4.44 s | 0.00 (0) | - | scream 5% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 4.48 s | 0.29 (4) | - | alarm 11%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 14.5% | 0.0% | 3.74 s | 0.37 (5) | - | scream 4%, baby_cry 3% |
| fire | 2-of-2 | 255 | 22.7% | 56.9% | 0.0% | 5.01 s | 0.07 (1) | - | explosion 33%, fireworks 20%, siren 1% |
| fireworks | 2-of-2 | 210 | 94.8% | 95.2% | 0.0% | 3.60 s | 0.07 (1) | - | explosion 64%, fire 2%, gunshot 2% |
| dog_bark | 2-of-2 | 243 | 93.4% | 93.4% | 0.0% | 3.93 s | 0.22 (3) | - | - |

