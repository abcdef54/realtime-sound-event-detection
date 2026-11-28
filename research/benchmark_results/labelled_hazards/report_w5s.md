# Branch A: labelled hazards from the AudioSet head (no context) — 5 s window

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
| mn02 | asc_full | one-shot | 0.5/h | 30.6% | 34.5% | 2.8 (9) | city_center 27.7 (54.7) | 65.0% | 98.3% | 0.467 |
| mn02 | asc_full | one-shot | 1/h | 30.6% | 34.5% | 2.8 (9) | city_center 27.7 (54.7) | 65.0% | 98.3% | 0.467 |
| mn02 | asc_full | one-shot | 3/h | 40.7% | 45.5% | 3.1 (10) | city_center 27.7 (54.7) | 70.0% | 98.4% | 0.576 |
| mn02 | asc_full | one-shot | 6/h | 46.0% | 51.7% | 7.4 (24) | city_center 36.9 (66.6) | 72.3% | 97.0% | 0.624 |
| mn02 | asc_full | one-shot | 12/h | 51.5% | 58.1% | 12.0 (39) | tram 60.0 (95.4) | 74.5% | 95.2% | 0.669 |
| mn02 | asc_full | n-shots | 0.5/h | 30.3% | 34.2% | 2.8 (9) | city_center 27.7 (54.7) | 64.9% | 98.3% | 0.464 |
| mn02 | asc_full | n-shots | 1/h | 30.3% | 34.2% | 2.8 (9) | city_center 27.7 (54.7) | 64.9% | 98.3% | 0.464 |
| mn02 | asc_full | n-shots | 3/h | 40.7% | 45.3% | 4.0 (13) | city_center 27.7 (54.7) | 69.9% | 97.9% | 0.575 |
| mn02 | asc_full | n-shots | 6/h | 45.3% | 50.6% | 9.5 (31) | city_center 36.9 (66.6) | 71.8% | 96.5% | 0.617 |
| mn02 | asc_full | n-shots | 12/h | 51.2% | 57.5% | 12.0 (39) | tram 60.0 (95.4) | 74.3% | 95.3% | 0.666 |
| mn02 | asc_full | fixed | 0.5/h | 20.5% | 23.4% | 1.8 (6) | city_center 13.8 (35.8) | 60.0% | 97.3% | 0.339 |
| mn02 | asc_full | fixed | 1/h | 20.5% | 23.4% | 1.8 (6) | city_center 13.8 (35.8) | 60.0% | 97.3% | 0.339 |
| mn02 | asc_full | fixed | 3/h | 34.1% | 37.9% | 3.4 (11) | city_center 13.8 (35.8) | 66.6% | 97.6% | 0.505 |
| mn02 | asc_full | fixed | 6/h | 39.1% | 43.7% | 6.8 (22) | tram 32.3 (60.7) | 69.0% | 97.3% | 0.558 |
| mn02 | asc_full | fixed | 12/h | 42.8% | 47.9% | 12.3 (40) | tram 46.2 (78.3) | 70.6% | 96.4% | 0.593 |
| mn02 | sins_8k | one-shot | 0.5/h | 80.9% | 88.2% | 1.6 (22) | home 1.6 (2.3) | 90.3% | 99.7% | 0.893 |
| mn02 | sins_8k | one-shot | 1/h | 83.1% | 90.2% | 3.2 (43) | home 3.2 (4.1) | 91.2% | 99.2% | 0.904 |
| mn02 | sins_8k | one-shot | 3/h | 86.4% | 92.3% | 4.6 (63) | home 4.6 (5.7) | 92.6% | 98.7% | 0.922 |
| mn02 | sins_8k | one-shot | 6/h | 88.4% | 93.8% | 6.2 (84) | home 6.2 (7.4) | 93.3% | 98.0% | 0.929 |
| mn02 | sins_8k | one-shot | 12/h | 89.9% | 94.8% | 10.0 (136) | home 10.0 (11.5) | 93.5% | 96.9% | 0.933 |
| mn02 | sins_8k | n-shots | 0.5/h | 80.1% | 87.5% | 1.6 (22) | home 1.6 (2.3) | 89.9% | 99.7% | 0.888 |
| mn02 | sins_8k | n-shots | 1/h | 83.1% | 89.7% | 3.2 (44) | home 3.2 (4.2) | 91.2% | 99.2% | 0.904 |
| mn02 | sins_8k | n-shots | 3/h | 86.3% | 92.0% | 4.7 (64) | home 4.7 (5.8) | 92.6% | 98.7% | 0.921 |
| mn02 | sins_8k | n-shots | 6/h | 87.9% | 93.4% | 6.0 (81) | home 6.0 (7.2) | 93.0% | 97.9% | 0.926 |
| mn02 | sins_8k | n-shots | 12/h | 89.7% | 94.5% | 9.4 (127) | home 9.4 (10.8) | 93.5% | 97.0% | 0.933 |
| mn02 | sins_8k | fixed | 0.5/h | 66.6% | 73.6% | 1.0 (13) | home 1.0 (1.5) | 83.2% | 99.8% | 0.799 |
| mn02 | sins_8k | fixed | 1/h | 73.3% | 79.0% | 2.7 (36) | home 2.7 (3.5) | 86.3% | 99.0% | 0.842 |
| mn02 | sins_8k | fixed | 3/h | 76.3% | 81.2% | 3.7 (50) | home 3.7 (4.7) | 87.7% | 98.8% | 0.861 |
| mn02 | sins_8k | fixed | 6/h | 79.0% | 84.0% | 6.3 (85) | home 6.3 (7.5) | 88.7% | 98.0% | 0.875 |
| mn02 | sins_8k | fixed | 12/h | 80.4% | 85.2% | 9.5 (129) | home 9.5 (11.0) | 89.1% | 97.3% | 0.880 |
| mn04 | asc_full | one-shot | 0.5/h | 36.3% | 39.5% | 1.2 (4) | home 9.2 (29.1) | 68.1% | 99.7% | 0.532 |
| mn04 | asc_full | one-shot | 1/h | 36.3% | 39.5% | 1.2 (4) | home 9.2 (29.1) | 68.1% | 99.7% | 0.532 |
| mn04 | asc_full | one-shot | 3/h | 49.7% | 53.6% | 2.2 (7) | home 9.2 (29.1) | 74.7% | 99.3% | 0.662 |
| mn04 | asc_full | one-shot | 6/h | 55.4% | 59.9% | 3.4 (11) | city_center 9.2 (29.1) | 77.2% | 98.3% | 0.708 |
| mn04 | asc_full | one-shot | 12/h | 60.0% | 65.1% | 8.6 (28) | bus 23.1 (48.5) | 79.1% | 97.1% | 0.742 |
| mn04 | asc_full | n-shots | 0.5/h | 36.9% | 40.5% | 1.2 (4) | home 9.2 (29.1) | 68.4% | 99.7% | 0.539 |
| mn04 | asc_full | n-shots | 1/h | 36.9% | 40.5% | 1.2 (4) | home 9.2 (29.1) | 68.4% | 99.7% | 0.539 |
| mn04 | asc_full | n-shots | 3/h | 49.4% | 53.6% | 2.5 (8) | home 9.2 (29.1) | 74.5% | 99.3% | 0.659 |
| mn04 | asc_full | n-shots | 6/h | 54.3% | 59.0% | 3.4 (11) | city_center 9.2 (29.1) | 76.7% | 98.3% | 0.700 |
| mn04 | asc_full | n-shots | 12/h | 59.3% | 64.6% | 8.3 (27) | bus 23.1 (48.5) | 78.8% | 97.2% | 0.737 |
| mn04 | asc_full | fixed | 0.5/h | 24.2% | 26.6% | 0.9 (3) | city_center 4.6 (21.9) | 62.1% | 100.0% | 0.390 |
| mn04 | asc_full | fixed | 1/h | 24.2% | 26.6% | 0.9 (3) | city_center 4.6 (21.9) | 62.1% | 100.0% | 0.390 |
| mn04 | asc_full | fixed | 3/h | 40.5% | 44.2% | 3.1 (10) | city_center 9.2 (29.1) | 70.2% | 99.9% | 0.577 |
| mn04 | asc_full | fixed | 6/h | 45.5% | 49.6% | 5.8 (19) | bus 13.8 (35.8) | 72.6% | 99.2% | 0.624 |
| mn04 | asc_full | fixed | 12/h | 49.6% | 54.2% | 8.6 (28) | bus 23.1 (48.5) | 74.4% | 98.2% | 0.659 |
| mn04 | sins_8k | one-shot | 0.5/h | 64.1% | 76.8% | 0.8 (11) | home 0.8 (1.3) | 82.0% | 99.8% | 0.780 |
| mn04 | sins_8k | one-shot | 1/h | 65.1% | 78.4% | 1.1 (15) | home 1.1 (1.7) | 82.4% | 99.4% | 0.787 |
| mn04 | sins_8k | one-shot | 3/h | 73.1% | 86.0% | 2.7 (37) | home 2.7 (3.6) | 86.3% | 99.1% | 0.842 |
| mn04 | sins_8k | one-shot | 6/h | 77.5% | 88.9% | 5.0 (68) | home 5.0 (6.1) | 88.1% | 98.3% | 0.867 |
| mn04 | sins_8k | one-shot | 12/h | 81.0% | 91.9% | 7.8 (106) | home 7.8 (9.2) | 89.3% | 97.1% | 0.883 |
| mn04 | sins_8k | n-shots | 0.5/h | 65.7% | 78.3% | 0.8 (11) | home 0.8 (1.3) | 82.8% | 99.8% | 0.792 |
| mn04 | sins_8k | n-shots | 1/h | 68.6% | 80.8% | 1.1 (15) | home 1.1 (1.7) | 84.1% | 99.4% | 0.811 |
| mn04 | sins_8k | n-shots | 3/h | 74.0% | 86.0% | 2.7 (36) | home 2.7 (3.5) | 86.7% | 99.2% | 0.847 |
| mn04 | sins_8k | n-shots | 6/h | 77.2% | 88.6% | 4.9 (67) | home 4.9 (6.0) | 88.0% | 98.4% | 0.865 |
| mn04 | sins_8k | n-shots | 12/h | 81.7% | 91.4% | 7.8 (106) | home 7.8 (9.2) | 89.6% | 97.1% | 0.887 |
| mn04 | sins_8k | fixed | 0.5/h | 53.7% | 62.4% | 1.0 (14) | home 1.0 (1.6) | 76.8% | 99.8% | 0.699 |
| mn04 | sins_8k | fixed | 1/h | 59.6% | 69.3% | 1.5 (20) | home 1.5 (2.1) | 79.7% | 99.6% | 0.745 |
| mn04 | sins_8k | fixed | 3/h | 66.4% | 76.6% | 2.9 (40) | home 2.9 (3.8) | 82.8% | 98.8% | 0.794 |
| mn04 | sins_8k | fixed | 6/h | 68.8% | 78.7% | 5.2 (71) | home 5.2 (6.4) | 83.7% | 98.0% | 0.809 |
| mn04 | sins_8k | fixed | 12/h | 73.3% | 81.6% | 9.1 (124) | home 9.1 (10.6) | 85.6% | 97.1% | 0.835 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 20.3% | 22.8% | 1.2 (4) | tram 9.2 (29.1) | 60.0% | 98.5% | 0.337 |
| mn02-int8 | asc_full | one-shot | 1/h | 20.3% | 22.8% | 1.2 (4) | tram 9.2 (29.1) | 60.0% | 98.5% | 0.337 |
| mn02-int8 | asc_full | one-shot | 3/h | 36.1% | 40.5% | 2.8 (9) | tram 13.8 (35.8) | 67.6% | 97.6% | 0.527 |
| mn02-int8 | asc_full | one-shot | 6/h | 44.1% | 49.1% | 7.4 (24) | tram 32.3 (60.7) | 71.4% | 97.1% | 0.607 |
| mn02-int8 | asc_full | one-shot | 12/h | 48.6% | 55.0% | 11.4 (37) | tram 46.2 (78.3) | 73.2% | 95.6% | 0.644 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 20.7% | 24.4% | 1.2 (4) | tram 9.2 (29.1) | 60.1% | 98.0% | 0.341 |
| mn02-int8 | asc_full | n-shots | 1/h | 20.7% | 24.4% | 1.2 (4) | tram 9.2 (29.1) | 60.1% | 98.0% | 0.341 |
| mn02-int8 | asc_full | n-shots | 3/h | 35.6% | 40.2% | 3.1 (10) | tram 13.8 (35.8) | 67.5% | 98.1% | 0.522 |
| mn02-int8 | asc_full | n-shots | 6/h | 43.3% | 47.7% | 7.4 (24) | tram 32.3 (60.7) | 71.2% | 97.9% | 0.600 |
| mn02-int8 | asc_full | n-shots | 12/h | 48.5% | 54.6% | 11.7 (38) | tram 50.8 (84.0) | 73.1% | 95.6% | 0.643 |
| mn02-int8 | asc_full | fixed | 0.5/h | 14.1% | 17.3% | 0.0 (0) | beach 0.0 (13.8) | 57.0% | 99.3% | 0.248 |
| mn02-int8 | asc_full | fixed | 1/h | 14.1% | 17.3% | 0.0 (0) | beach 0.0 (13.8) | 57.0% | 99.3% | 0.248 |
| mn02-int8 | asc_full | fixed | 3/h | 32.2% | 35.7% | 3.1 (10) | tram 13.8 (35.8) | 65.9% | 98.6% | 0.485 |
| mn02-int8 | asc_full | fixed | 6/h | 37.5% | 41.7% | 6.2 (20) | bus 18.5 (42.2) | 68.4% | 97.9% | 0.543 |
| mn02-int8 | asc_full | fixed | 12/h | 40.8% | 46.3% | 8.6 (28) | tram 27.7 (54.7) | 69.9% | 97.6% | 0.575 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 77.8% | 85.3% | 1.0 (14) | home 1.0 (1.6) | 88.9% | 99.9% | 0.875 |
| mn02-int8 | sins_8k | one-shot | 1/h | 80.7% | 88.0% | 1.3 (17) | home 1.3 (1.9) | 90.3% | 99.9% | 0.893 |
| mn02-int8 | sins_8k | one-shot | 3/h | 84.7% | 91.7% | 2.0 (27) | home 2.0 (2.7) | 92.2% | 99.6% | 0.916 |
| mn02-int8 | sins_8k | one-shot | 6/h | 87.1% | 93.8% | 4.8 (65) | home 4.8 (5.9) | 93.0% | 98.8% | 0.926 |
| mn02-int8 | sins_8k | one-shot | 12/h | 89.7% | 95.9% | 8.7 (118) | home 8.7 (10.1) | 93.7% | 97.5% | 0.935 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 77.6% | 85.0% | 1.0 (14) | home 1.0 (1.6) | 88.8% | 100.0% | 0.874 |
| mn02-int8 | sins_8k | n-shots | 1/h | 81.3% | 88.9% | 1.5 (21) | home 1.5 (2.2) | 90.6% | 99.9% | 0.896 |
| mn02-int8 | sins_8k | n-shots | 3/h | 85.0% | 92.1% | 2.8 (38) | home 2.8 (3.7) | 92.2% | 99.4% | 0.916 |
| mn02-int8 | sins_8k | n-shots | 6/h | 88.0% | 94.2% | 4.5 (61) | home 4.5 (5.6) | 93.3% | 98.4% | 0.929 |
| mn02-int8 | sins_8k | n-shots | 12/h | 90.1% | 96.0% | 7.9 (107) | home 7.9 (9.3) | 93.8% | 97.4% | 0.936 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 66.1% | 72.4% | 0.6 (8) | home 0.6 (1.1) | 83.0% | 99.9% | 0.796 |
| mn02-int8 | sins_8k | fixed | 1/h | 74.4% | 80.6% | 1.4 (19) | home 1.4 (2.1) | 87.1% | 99.8% | 0.853 |
| mn02-int8 | sins_8k | fixed | 3/h | 75.8% | 82.0% | 3.1 (42) | home 3.1 (4.0) | 87.6% | 99.3% | 0.860 |
| mn02-int8 | sins_8k | fixed | 6/h | 78.3% | 84.3% | 4.8 (65) | home 4.8 (5.9) | 88.5% | 98.3% | 0.872 |
| mn02-int8 | sins_8k | fixed | 12/h | 79.5% | 85.1% | 6.3 (85) | home 6.3 (7.5) | 88.9% | 97.9% | 0.878 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 35.5% | 39.2% | 1.2 (4) | tram 9.2 (29.1) | 67.7% | 99.7% | 0.524 |
| mn04-int8 | asc_full | one-shot | 1/h | 35.5% | 39.2% | 1.2 (4) | tram 9.2 (29.1) | 67.7% | 99.7% | 0.524 |
| mn04-int8 | asc_full | one-shot | 3/h | 48.3% | 52.7% | 1.5 (5) | tram 9.2 (29.1) | 74.1% | 99.7% | 0.651 |
| mn04-int8 | asc_full | one-shot | 6/h | 52.9% | 59.0% | 3.4 (11) | bus 9.2 (29.1) | 75.9% | 98.0% | 0.687 |
| mn04-int8 | asc_full | one-shot | 12/h | 58.8% | 65.2% | 8.6 (28) | bus 46.2 (78.3) | 78.4% | 96.8% | 0.731 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 34.3% | 38.1% | 1.2 (4) | tram 9.2 (29.1) | 67.1% | 99.7% | 0.510 |
| mn04-int8 | asc_full | n-shots | 1/h | 34.3% | 38.1% | 1.2 (4) | tram 9.2 (29.1) | 67.1% | 99.7% | 0.510 |
| mn04-int8 | asc_full | n-shots | 3/h | 47.1% | 51.6% | 1.5 (5) | tram 9.2 (29.1) | 73.5% | 99.7% | 0.640 |
| mn04-int8 | asc_full | n-shots | 6/h | 52.3% | 58.6% | 3.4 (11) | bus 9.2 (29.1) | 75.6% | 97.9% | 0.682 |
| mn04-int8 | asc_full | n-shots | 12/h | 58.4% | 64.8% | 8.9 (29) | bus 46.2 (78.3) | 78.3% | 96.9% | 0.729 |
| mn04-int8 | asc_full | fixed | 0.5/h | 26.7% | 30.5% | 1.2 (4) | bus 4.6 (21.9) | 63.3% | 99.8% | 0.421 |
| mn04-int8 | asc_full | fixed | 1/h | 26.7% | 30.5% | 1.2 (4) | bus 4.6 (21.9) | 63.3% | 99.8% | 0.421 |
| mn04-int8 | asc_full | fixed | 3/h | 38.1% | 42.0% | 2.2 (7) | city_center 9.2 (29.1) | 69.0% | 99.5% | 0.551 |
| mn04-int8 | asc_full | fixed | 6/h | 44.0% | 48.5% | 4.3 (14) | bus 13.8 (35.8) | 71.7% | 98.8% | 0.609 |
| mn04-int8 | asc_full | fixed | 12/h | 49.4% | 54.2% | 10.2 (33) | bus 27.7 (54.7) | 74.1% | 97.5% | 0.656 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 62.5% | 75.2% | 0.6 (8) | home 0.6 (1.1) | 81.2% | 99.7% | 0.769 |
| mn04-int8 | sins_8k | one-shot | 1/h | 63.9% | 76.9% | 0.7 (10) | home 0.7 (1.2) | 81.9% | 99.7% | 0.779 |
| mn04-int8 | sins_8k | one-shot | 3/h | 73.9% | 86.8% | 2.1 (28) | home 2.1 (2.8) | 86.7% | 99.4% | 0.847 |
| mn04-int8 | sins_8k | one-shot | 6/h | 79.0% | 90.7% | 4.5 (61) | home 4.5 (5.6) | 88.8% | 98.2% | 0.876 |
| mn04-int8 | sins_8k | one-shot | 12/h | 83.6% | 93.2% | 8.5 (116) | home 8.5 (10.0) | 90.5% | 97.0% | 0.898 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 66.6% | 77.5% | 0.7 (10) | home 0.7 (1.2) | 83.2% | 99.8% | 0.799 |
| mn04-int8 | sins_8k | n-shots | 1/h | 71.7% | 81.9% | 1.6 (22) | home 1.6 (2.3) | 85.7% | 99.6% | 0.834 |
| mn04-int8 | sins_8k | n-shots | 3/h | 76.7% | 87.0% | 2.1 (29) | home 2.1 (2.9) | 88.1% | 99.4% | 0.866 |
| mn04-int8 | sins_8k | n-shots | 6/h | 79.6% | 90.2% | 4.7 (64) | home 4.7 (5.8) | 89.0% | 98.1% | 0.879 |
| mn04-int8 | sins_8k | n-shots | 12/h | 83.3% | 92.8% | 8.0 (108) | home 8.0 (9.3) | 90.6% | 97.5% | 0.899 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 57.5% | 66.5% | 0.8 (11) | home 0.8 (1.3) | 78.7% | 99.8% | 0.730 |
| mn04-int8 | sins_8k | fixed | 1/h | 63.9% | 71.9% | 1.5 (20) | home 1.5 (2.1) | 81.9% | 99.8% | 0.779 |
| mn04-int8 | sins_8k | fixed | 3/h | 66.9% | 76.4% | 2.5 (34) | home 2.5 (3.3) | 83.1% | 99.1% | 0.799 |
| mn04-int8 | sins_8k | fixed | 6/h | 71.1% | 80.2% | 4.2 (57) | home 4.2 (5.2) | 85.0% | 98.5% | 0.826 |
| mn04-int8 | sins_8k | fixed | 12/h | 75.9% | 83.1% | 7.7 (104) | home 7.7 (9.0) | 87.1% | 97.7% | 0.854 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 30.6% / 2.8 | 30.3% / 2.8 | 20.5% / 1.8 |
| mn02 | asc_full | 1/h | 30.6% / 2.8 | 30.3% / 2.8 | 20.5% / 1.8 |
| mn02 | asc_full | 3/h | 40.7% / 3.1 | 40.7% / 4.0 | 34.1% / 3.4 |
| mn02 | asc_full | 6/h | 46.0% / 7.4 | 45.3% / 9.5 | 39.1% / 6.8 |
| mn02 | asc_full | 12/h | 51.5% / 12.0 | 51.2% / 12.0 | 42.8% / 12.3 |
| mn02 | sins_8k | 0.5/h | 80.9% / 1.6 | 80.1% / 1.6 | 66.6% / 1.0 |
| mn02 | sins_8k | 1/h | 83.1% / 3.2 | 83.1% / 3.2 | 73.3% / 2.7 |
| mn02 | sins_8k | 3/h | 86.4% / 4.6 | 86.3% / 4.7 | 76.3% / 3.7 |
| mn02 | sins_8k | 6/h | 88.4% / 6.2 | 87.9% / 6.0 | 79.0% / 6.3 |
| mn02 | sins_8k | 12/h | 89.9% / 10.0 | 89.7% / 9.4 | 80.4% / 9.5 |
| mn02-int8 | asc_full | 0.5/h | 20.3% / 1.2 | 20.7% / 1.2 | 14.1% / 0.0 |
| mn02-int8 | asc_full | 1/h | 20.3% / 1.2 | 20.7% / 1.2 | 14.1% / 0.0 |
| mn02-int8 | asc_full | 3/h | 36.1% / 2.8 | 35.6% / 3.1 | 32.2% / 3.1 |
| mn02-int8 | asc_full | 6/h | 44.1% / 7.4 | 43.3% / 7.4 | 37.5% / 6.2 |
| mn02-int8 | asc_full | 12/h | 48.6% / 11.4 | 48.5% / 11.7 | 40.8% / 8.6 |
| mn02-int8 | sins_8k | 0.5/h | 77.8% / 1.0 | 77.6% / 1.0 | 66.1% / 0.6 |
| mn02-int8 | sins_8k | 1/h | 80.7% / 1.3 | 81.3% / 1.5 | 74.4% / 1.4 |
| mn02-int8 | sins_8k | 3/h | 84.7% / 2.0 | 85.0% / 2.8 | 75.8% / 3.1 |
| mn02-int8 | sins_8k | 6/h | 87.1% / 4.8 | 88.0% / 4.5 | 78.3% / 4.8 |
| mn02-int8 | sins_8k | 12/h | 89.7% / 8.7 | 90.1% / 7.9 | 79.5% / 6.3 |
| mn04 | asc_full | 0.5/h | 36.3% / 1.2 | 36.9% / 1.2 | 24.2% / 0.9 |
| mn04 | asc_full | 1/h | 36.3% / 1.2 | 36.9% / 1.2 | 24.2% / 0.9 |
| mn04 | asc_full | 3/h | 49.7% / 2.2 | 49.4% / 2.5 | 40.5% / 3.1 |
| mn04 | asc_full | 6/h | 55.4% / 3.4 | 54.3% / 3.4 | 45.5% / 5.8 |
| mn04 | asc_full | 12/h | 60.0% / 8.6 | 59.3% / 8.3 | 49.6% / 8.6 |
| mn04 | sins_8k | 0.5/h | 64.1% / 0.8 | 65.7% / 0.8 | 53.7% / 1.0 |
| mn04 | sins_8k | 1/h | 65.1% / 1.1 | 68.6% / 1.1 | 59.6% / 1.5 |
| mn04 | sins_8k | 3/h | 73.1% / 2.7 | 74.0% / 2.7 | 66.4% / 2.9 |
| mn04 | sins_8k | 6/h | 77.5% / 5.0 | 77.2% / 4.9 | 68.8% / 5.2 |
| mn04 | sins_8k | 12/h | 81.0% / 7.8 | 81.7% / 7.8 | 73.3% / 9.1 |
| mn04-int8 | asc_full | 0.5/h | 35.5% / 1.2 | 34.3% / 1.2 | 26.7% / 1.2 |
| mn04-int8 | asc_full | 1/h | 35.5% / 1.2 | 34.3% / 1.2 | 26.7% / 1.2 |
| mn04-int8 | asc_full | 3/h | 48.3% / 1.5 | 47.1% / 1.5 | 38.1% / 2.2 |
| mn04-int8 | asc_full | 6/h | 52.9% / 3.4 | 52.3% / 3.4 | 44.0% / 4.3 |
| mn04-int8 | asc_full | 12/h | 58.8% / 8.6 | 58.4% / 8.9 | 49.4% / 10.2 |
| mn04-int8 | sins_8k | 0.5/h | 62.5% / 0.6 | 66.6% / 0.7 | 57.5% / 0.8 |
| mn04-int8 | sins_8k | 1/h | 63.9% / 0.7 | 71.7% / 1.6 | 63.9% / 1.5 |
| mn04-int8 | sins_8k | 3/h | 73.9% / 2.1 | 76.7% / 2.1 | 66.9% / 2.5 |
| mn04-int8 | sins_8k | 6/h | 79.0% / 4.5 | 79.6% / 4.7 | 71.1% / 4.2 |
| mn04-int8 | sins_8k | 12/h | 83.6% / 8.5 | 83.3% / 8.0 | 75.9% / 7.7 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 35.8% | 45.3% | 3.3% | 2.75 s | 0.31 (1) | - | fireworks 19%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 37.3% | 38.4% | 2.5% | 2.69 s | 0.62 (2) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 30.4% | 35.5% | 0.7% | 3.30 s | 0.00 (0) | - | siren 6%, shout_yell 2%, alarm 1% |
| alarm | 1-of-1 | 51 | 35.3% | 49.0% | 0.0% | 4.39 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 1-of-1 | 120 | 33.3% | 38.3% | 0.0% | 4.44 s | 0.00 (0) | - | scream 14% |
| siren | 1-of-1 | 141 | 66.7% | 66.7% | 1.4% | 3.70 s | 0.00 (0) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.3% | 9.8% | 0.0% | 5.49 s | 1.85 (6) | - | gunshot 2%, fireworks 2%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 45.2% | 48.6% | 3.8% | 3.38 s | 0.00 (0) | - | gunshot 9%, fire 1% |
| dog_bark | 1-of-1 | 243 | 18.5% | 18.5% | 0.0% | 3.56 s | 0.00 (0) | Dog | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 35.8% | 45.3% | 3.3% | 2.75 s | 0.31 (1) | - | fireworks 19%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 37.3% | 38.4% | 2.5% | 2.69 s | 0.62 (2) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 30.4% | 35.2% | 0.7% | 3.30 s | 0.00 (0) | - | siren 5%, shout_yell 2%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 35.3% | 47.1% | 0.0% | 4.39 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 32.5% | 38.3% | 0.0% | 5.81 s | 0.00 (0) | - | scream 14% |
| siren | 2-of-2 | 141 | 63.8% | 63.8% | 0.0% | 5.82 s | 0.00 (0) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.3% | 9.8% | 0.0% | 5.49 s | 1.85 (6) | - | gunshot 2%, fireworks 2%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 45.2% | 48.6% | 3.8% | 3.38 s | 0.00 (0) | - | gunshot 9%, fire 1% |
| dog_bark | 1-of-1 | 243 | 18.5% | 18.5% | 0.0% | 3.56 s | 0.00 (0) | Dog | - |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 20.2% | 27.6% | 0.0% | 4.56 s | 0.31 (1) | - | fireworks 15%, glass_break 0% |
| explosion | 2-of-2 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | fireworks 6% |
| glass_break | 2-of-2 | 279 | 17.9% | 18.6% | 0.0% | 4.56 s | 0.31 (1) | - | gunshot 1% |
| scream | 2-of-2 | 273 | 15.8% | 20.5% | 0.0% | 5.26 s | 0.00 (0) | - | siren 5%, baby_cry 1%, shout_yell 0% |
| alarm | 2-of-2 | 51 | 19.6% | 31.4% | 0.0% | 6.76 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 32.5% | 35.0% | 0.0% | 5.81 s | 0.00 (0) | - | scream 6% |
| siren | 2-of-2 | 141 | 63.8% | 63.8% | 0.0% | 5.82 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 2-of-2 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 1.6% | 5.5% | 0.0% | 6.77 s | 0.92 (3) | - | fireworks 3%, gunshot 1% |
| fireworks | 2-of-2 | 210 | 42.4% | 43.3% | 0.0% | 5.11 s | 0.31 (1) | - | gunshot 3%, fire 1% |
| dog_bark | 2-of-2 | 243 | 6.6% | 6.6% | 0.0% | 5.86 s | 0.00 (0) | Dog | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.8% | 94.7% | 7.4% | 2.35 s | 0.00 (0) | Cap gun | fireworks 87%, explosion 47%, glass_break 29% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | fireworks 72%, gunshot 50%, glass_break 22% |
| glass_break | 1-of-1 | 279 | 89.6% | 92.8% | 13.6% | 2.20 s | 0.07 (1) | - | gunshot 11%, fireworks 10%, fire 3% |
| scream | 1-of-1 | 273 | 80.2% | 85.0% | 5.5% | 2.56 s | 0.00 (0) | - | baby_cry 30%, siren 21%, shout_yell 7% |
| alarm | 1-of-1 | 51 | 72.5% | 84.3% | 0.0% | 3.75 s | 1.25 (17) | Alarm, Buzzer | siren 47%, fire 2%, fireworks 2% |
| baby_cry | 1-of-1 | 120 | 96.7% | 97.5% | 5.0% | 3.23 s | 0.15 (2) | - | scream 29%, dog_bark 4%, siren 3% |
| siren | 1-of-1 | 141 | 99.3% | 99.3% | 2.8% | 3.14 s | 1.10 (15) | - | alarm 43%, fire 5%, scream 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 17.4% | 0.0% | nan s | 0.07 (1) | - | baby_cry 9%, scream 6%, alarm 3% |
| fire | 1-of-1 | 255 | 71.4% | 87.5% | 2.0% | 3.84 s | 0.37 (5) | - | fireworks 53%, explosion 34%, glass_break 8% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 12.4% | 2.35 s | 0.07 (1) | - | explosion 65%, fire 29%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 11.1% | 2.64 s | 0.07 (1) | - | siren 1% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.8% | 94.7% | 7.4% | 2.35 s | 0.00 (0) | Cap gun | fireworks 87%, explosion 47%, glass_break 29% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | fireworks 72%, gunshot 50%, glass_break 22% |
| glass_break | 1-of-1 | 279 | 89.6% | 92.1% | 13.6% | 2.20 s | 0.07 (1) | - | gunshot 11%, fireworks 10%, fire 3% |
| scream | 1-of-1 | 273 | 80.2% | 83.2% | 5.5% | 2.56 s | 0.00 (0) | - | siren 21%, baby_cry 17%, shout_yell 8% |
| alarm | 1-of-1 | 51 | 72.5% | 84.3% | 0.0% | 3.75 s | 1.25 (17) | Alarm, Buzzer | siren 47%, fire 2%, fireworks 2% |
| baby_cry | 2-of-2 | 120 | 94.2% | 95.8% | 0.0% | 5.54 s | 0.15 (2) | - | scream 29%, dog_bark 4%, siren 3% |
| siren | 1-of-1 | 141 | 99.3% | 99.3% | 2.8% | 3.14 s | 1.10 (15) | - | alarm 43%, scream 4%, fire 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 13.0% | 0.0% | 4.67 s | 0.00 (0) | - | scream 6%, baby_cry 4%, alarm 3% |
| fire | 2-of-2 | 255 | 72.2% | 88.6% | 0.0% | 6.22 s | 0.52 (7) | - | fireworks 53%, explosion 34%, glass_break 8% |
| fireworks | 1-of-1 | 210 | 97.6% | 97.6% | 12.4% | 2.35 s | 0.07 (1) | - | explosion 65%, fire 29%, gunshot 18% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 11.1% | 2.64 s | 0.07 (1) | - | siren 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 66.3% | 82.3% | 0.0% | 4.47 s | 0.22 (3) | Cap gun | fireworks 79%, explosion 49%, glass_break 19% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 4.76 s | 0.15 (2) | - | gunshot 56%, fireworks 56%, glass_break 22% |
| glass_break | 2-of-2 | 279 | 59.9% | 63.1% | 0.0% | 4.33 s | 0.00 (0) | - | gunshot 6%, fireworks 6%, explosion 3% |
| scream | 2-of-2 | 273 | 60.1% | 64.5% | 0.0% | 4.33 s | 0.00 (0) | - | baby_cry 17%, siren 17%, shout_yell 8% |
| alarm | 2-of-2 | 51 | 72.5% | 84.3% | 0.0% | 6.24 s | 0.81 (11) | Alarm, Buzzer | siren 41%, fireworks 6%, explosion 2% |
| baby_cry | 2-of-2 | 120 | 94.2% | 95.8% | 0.0% | 5.54 s | 0.15 (2) | - | scream 27%, dog_bark 5%, siren 2% |
| siren | 2-of-2 | 141 | 96.5% | 96.5% | 0.0% | 5.40 s | 0.66 (9) | - | alarm 47%, fire 4%, explosion 3% |
| shout_yell | 2-of-2 | 69 | 1.4% | 7.2% | 0.0% | 4.67 s | 0.00 (0) | - | baby_cry 4%, scream 1%, alarm 1% |
| fire | 2-of-2 | 255 | 72.2% | 86.3% | 0.0% | 6.22 s | 0.52 (7) | - | fireworks 45%, explosion 31%, gunshot 6% |
| fireworks | 2-of-2 | 210 | 94.3% | 94.8% | 0.0% | 4.77 s | 0.00 (0) | - | explosion 73%, fire 29%, gunshot 25% |
| dog_bark | 2-of-2 | 243 | 88.5% | 88.5% | 0.0% | 4.78 s | 0.15 (2) | - | siren 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 47.3% | 3.3% | 2.60 s | 0.31 (1) | - | fireworks 5%, glass_break 4% |
| explosion | 1-of-1 | 18 | 11.1% | 33.3% | 0.0% | 3.37 s | 0.00 (0) | - | gunshot 11%, glass_break 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 66.7% | 68.1% | 4.3% | 2.48 s | 0.62 (2) | - | gunshot 6% |
| scream | 1-of-1 | 273 | 42.9% | 43.2% | 4.0% | 2.95 s | 0.00 (0) | - | shout_yell 7%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 23.5% | 31.4% | 0.0% | 4.20 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 1-of-1 | 120 | 60.0% | 64.2% | 0.0% | 3.87 s | 0.00 (0) | - | scream 17% |
| siren | 1-of-1 | 141 | 62.4% | 64.5% | 2.8% | 3.76 s | 0.00 (0) | - | alarm 6%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 3.95 s | 0.00 (0) | - | scream 7%, gunshot 1% |
| fire | 1-of-1 | 255 | 3.9% | 8.2% | 0.0% | 4.66 s | 0.31 (1) | - | gunshot 4%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 24.8% | 31.0% | 2.4% | 3.31 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 17.7% | 18.5% | 1.6% | 3.27 s | 0.00 (0) | - | glass_break 0%, scream 0% |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 50.6% | 3.3% | 2.60 s | 0.31 (1) | - | fireworks 16%, glass_break 4% |
| explosion | 1-of-1 | 18 | 11.1% | 44.4% | 0.0% | 3.37 s | 0.00 (0) | - | fireworks 17%, gunshot 11%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 66.7% | 68.1% | 4.3% | 2.48 s | 0.62 (2) | - | gunshot 6% |
| scream | 1-of-1 | 273 | 42.9% | 43.2% | 4.0% | 2.95 s | 0.00 (0) | - | shout_yell 7% |
| alarm | 1-of-1 | 51 | 23.5% | 31.4% | 0.0% | 4.20 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 2-of-2 | 120 | 37.5% | 45.0% | 0.0% | 5.93 s | 0.00 (0) | - | scream 17% |
| siren | 1-of-1 | 141 | 62.4% | 64.5% | 2.8% | 3.76 s | 0.00 (0) | - | alarm 6%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 3.95 s | 0.00 (0) | - | scream 7%, gunshot 1% |
| fire | 1-of-1 | 255 | 3.9% | 8.2% | 0.0% | 4.66 s | 0.31 (1) | - | gunshot 4%, glass_break 2%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 43.3% | 46.2% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 17.7% | 18.5% | 1.6% | 3.27 s | 0.00 (0) | - | glass_break 0%, scream 0% |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.4% | 30.9% | 0.0% | 4.53 s | 0.00 (0) | - | fireworks 16%, glass_break 1% |
| explosion | 2-of-2 | 18 | 16.7% | 33.3% | 0.0% | 4.90 s | 0.00 (0) | - | fireworks 17%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 35.5% | 36.9% | 0.0% | 4.43 s | 0.62 (2) | - | gunshot 2% |
| scream | 2-of-2 | 273 | 21.2% | 21.2% | 0.0% | 4.79 s | 0.00 (0) | - | shout_yell 1% |
| alarm | 2-of-2 | 51 | 19.6% | 21.6% | 0.0% | 6.66 s | 0.00 (0) | Buzzer | siren 2% |
| baby_cry | 2-of-2 | 120 | 37.5% | 41.7% | 0.0% | 5.93 s | 0.00 (0) | - | scream 8% |
| siren | 2-of-2 | 141 | 50.4% | 52.5% | 0.0% | 5.92 s | 0.00 (0) | - | alarm 2% |
| shout_yell | 2-of-2 | 69 | 1.4% | 4.3% | 0.0% | 6.85 s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 2.4% | 3.1% | 0.0% | 6.54 s | 0.31 (1) | - | glass_break 1%, gunshot 0%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 43.3% | 44.3% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 4%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 10.3% | 10.3% | 0.0% | 5.71 s | 0.00 (0) | - | - |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 10.3% | 77.4% | 1.6% | 2.16 s | 0.00 (0) | - | fireworks 61%, explosion 36%, glass_break 6% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 39%, fire 6% |
| glass_break | 1-of-1 | 279 | 78.9% | 81.0% | 9.3% | 2.32 s | 0.00 (0) | - | fireworks 3%, explosion 3%, alarm 1% |
| scream | 1-of-1 | 273 | 72.5% | 72.9% | 5.5% | 2.48 s | 0.00 (0) | - | shout_yell 14%, siren 3% |
| alarm | 1-of-1 | 51 | 66.7% | 68.6% | 0.0% | 4.03 s | 0.07 (1) | Beep, bleep | siren 24% |
| baby_cry | 1-of-1 | 120 | 44.2% | 50.0% | 0.0% | 4.25 s | 0.00 (0) | - | scream 8% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 3.5% | 3.14 s | 0.37 (5) | - | alarm 22%, explosion 3%, fire 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 5.00 s | 0.15 (2) | - | scream 4%, baby_cry 1%, siren 1% |
| fire | 1-of-1 | 255 | 46.3% | 73.3% | 0.0% | 4.04 s | 0.37 (5) | - | explosion 37%, fireworks 25%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 96.2% | 96.7% | 11.9% | 2.35 s | 0.00 (0) | - | explosion 51%, fire 4%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 97.9% | 97.9% | 12.8% | 2.51 s | 0.07 (1) | - | - |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.0% | 80.2% | 0.0% | 4.55 s | 0.00 (0) | - | fireworks 61%, explosion 36%, glass_break 6% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 39%, fire 6% |
| glass_break | 1-of-1 | 279 | 78.9% | 81.0% | 9.3% | 2.32 s | 0.00 (0) | - | fireworks 3%, explosion 3%, alarm 1% |
| scream | 1-of-1 | 273 | 72.5% | 73.6% | 5.5% | 2.48 s | 0.00 (0) | - | shout_yell 18%, baby_cry 5%, siren 3% |
| alarm | 1-of-1 | 51 | 66.7% | 68.6% | 0.0% | 4.03 s | 0.07 (1) | Beep, bleep | siren 24% |
| baby_cry | 2-of-2 | 120 | 73.3% | 74.2% | 0.0% | 5.73 s | 0.00 (0) | - | scream 8% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 3.5% | 3.14 s | 0.37 (5) | - | alarm 22%, explosion 3%, fire 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 17.4% | 0.0% | 5.74 s | 0.15 (2) | - | scream 4%, baby_cry 3%, siren 1% |
| fire | 1-of-1 | 255 | 46.3% | 73.3% | 0.0% | 4.04 s | 0.37 (5) | - | explosion 37%, fireworks 25%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 96.2% | 97.1% | 11.9% | 2.35 s | 0.00 (0) | - | explosion 51%, fire 4%, gunshot 3% |
| dog_bark | 1-of-1 | 243 | 97.9% | 97.9% | 12.8% | 2.51 s | 0.07 (1) | - | - |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.0% | 67.5% | 0.0% | 4.55 s | 0.00 (0) | - | fireworks 44%, explosion 26%, glass_break 9% |
| explosion | 2-of-2 | 18 | 94.4% | 94.4% | 0.0% | 4.74 s | 0.22 (3) | - | fireworks 28%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 59.9% | 61.3% | 0.0% | 4.45 s | 0.44 (6) | - | explosion 2%, fireworks 1%, gunshot 0% |
| scream | 2-of-2 | 273 | 50.5% | 51.6% | 0.0% | 4.31 s | 0.00 (0) | - | shout_yell 18%, baby_cry 5% |
| alarm | 2-of-2 | 51 | 51.0% | 56.9% | 0.0% | 6.44 s | 0.00 (0) | Beep, bleep | siren 24%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 73.3% | 74.2% | 0.0% | 5.73 s | 0.00 (0) | - | scream 5% |
| siren | 2-of-2 | 141 | 90.8% | 90.8% | 0.0% | 5.56 s | 0.15 (2) | - | alarm 13%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 10.1% | 14.5% | 0.0% | 5.74 s | 0.15 (2) | - | scream 3%, baby_cry 3%, explosion 1% |
| fire | 2-of-2 | 255 | 38.0% | 58.0% | 0.0% | 6.36 s | 0.22 (3) | - | explosion 25%, fireworks 10%, glass_break 2% |
| fireworks | 2-of-2 | 210 | 90.5% | 93.8% | 0.0% | 4.75 s | 0.00 (0) | - | explosion 50%, gunshot 3%, fire 2% |
| dog_bark | 2-of-2 | 243 | 92.2% | 92.2% | 0.0% | 4.78 s | 0.29 (4) | - | - |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 18.9% | 21.8% | 2.5% | 3.11 s | 0.92 (3) | - | fireworks 2%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 30.1% | 30.1% | 1.1% | 2.85 s | 0.31 (1) | - | - |
| scream | 1-of-1 | 273 | 27.5% | 29.7% | 1.8% | 3.30 s | 0.00 (0) | - | shout_yell 6%, siren 2% |
| alarm | 1-of-1 | 51 | 15.7% | 23.5% | 0.0% | 4.28 s | 0.00 (0) | Alarm | siren 8% |
| baby_cry | 1-of-1 | 120 | 21.7% | 32.5% | 0.0% | 5.18 s | 0.00 (0) | - | scream 22% |
| siren | 1-of-1 | 141 | 51.8% | 51.8% | 0.0% | 3.94 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.7% | 7.8% | 0.0% | 5.34 s | 0.00 (0) | - | glass_break 1%, gunshot 0% |
| fireworks | 1-of-1 | 210 | 22.4% | 25.7% | 2.4% | 3.42 s | 0.00 (0) | - | gunshot 2%, glass_break 1%, fire 1% |
| dog_bark | 1-of-1 | 243 | 4.1% | 4.1% | 0.0% | 3.78 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 18.9% | 29.2% | 2.5% | 3.11 s | 0.92 (3) | - | fireworks 13%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 30.1% | 30.1% | 1.1% | 2.85 s | 0.31 (1) | - | - |
| scream | 1-of-1 | 273 | 27.5% | 29.7% | 1.8% | 3.30 s | 0.00 (0) | - | shout_yell 6%, siren 2% |
| alarm | 1-of-1 | 51 | 15.7% | 23.5% | 0.0% | 4.28 s | 0.00 (0) | Alarm | siren 8% |
| baby_cry | 2-of-2 | 120 | 6.7% | 25.0% | 0.0% | 5.80 s | 0.00 (0) | - | scream 22% |
| siren | 1-of-1 | 141 | 51.8% | 51.8% | 0.0% | 3.94 s | 0.00 (0) | - | alarm 6% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 6.7% | 7.8% | 0.0% | 5.34 s | 0.00 (0) | - | glass_break 1%, gunshot 0% |
| fireworks | 2-of-2 | 210 | 34.3% | 36.7% | 0.0% | 4.98 s | 0.00 (0) | - | gunshot 2%, glass_break 1%, fire 1% |
| dog_bark | 1-of-1 | 243 | 4.1% | 4.1% | 0.0% | 3.78 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 7.8% | 21.0% | 0.0% | 4.69 s | 0.00 (0) | - | fireworks 13%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | glass_break 11% |
| glass_break | 2-of-2 | 279 | 16.5% | 16.5% | 0.0% | 4.34 s | 0.00 (0) | - | - |
| scream | 2-of-2 | 273 | 17.2% | 18.7% | 0.0% | 5.10 s | 0.00 (0) | - | shout_yell 3%, siren 1% |
| alarm | 2-of-2 | 51 | 7.8% | 13.7% | 0.0% | 6.62 s | 0.00 (0) | Alarm | siren 6% |
| baby_cry | 2-of-2 | 120 | 6.7% | 20.8% | 0.0% | 5.80 s | 0.00 (0) | - | scream 16% |
| siren | 2-of-2 | 141 | 45.4% | 45.4% | 0.0% | 5.91 s | 0.00 (0) | - | alarm 1% |
| shout_yell | 2-of-2 | 69 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| fire | 2-of-2 | 255 | 1.6% | 1.6% | 0.0% | 6.84 s | 0.00 (0) | - | - |
| fireworks | 2-of-2 | 210 | 34.3% | 35.2% | 0.0% | 4.98 s | 0.00 (0) | - | glass_break 1%, fire 0% |
| dog_bark | 2-of-2 | 243 | 2.1% | 2.1% | 0.0% | 5.58 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 59.7% | 89.3% | 5.8% | 2.63 s | 0.00 (0) | Burst, pop | fireworks 74%, glass_break 40%, explosion 36% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | gunshot 50%, fireworks 33%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 91.0% | 12.2% | 2.25 s | 0.07 (1) | - | gunshot 6%, fireworks 4%, explosion 1% |
| scream | 1-of-1 | 273 | 92.7% | 93.0% | 10.3% | 2.33 s | 0.07 (1) | - | shout_yell 33%, baby_cry 29%, siren 15% |
| alarm | 1-of-1 | 51 | 56.9% | 82.4% | 0.0% | 3.78 s | 0.29 (4) | Alarm, Beep, bleep | siren 43%, dog_bark 2% |
| baby_cry | 1-of-1 | 120 | 95.0% | 95.8% | 4.2% | 3.16 s | 0.00 (0) | - | scream 54%, glass_break 2%, siren 2% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 2.8% | 3.14 s | 0.52 (7) | - | alarm 21%, scream 10%, fire 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 21.7% | 0.0% | 3.24 s | 0.15 (2) | - | scream 14%, baby_cry 9%, fire 1% |
| fire | 1-of-1 | 255 | 63.1% | 74.5% | 1.6% | 3.86 s | 0.15 (2) | - | explosion 19%, fireworks 11%, glass_break 7% |
| fireworks | 1-of-1 | 210 | 93.8% | 97.1% | 11.0% | 2.44 s | 0.07 (1) | - | explosion 44%, fire 26%, glass_break 26% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.2% | 9.9% | 2.80 s | 0.00 (0) | - | siren 1% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 59.7% | 89.3% | 5.8% | 2.63 s | 0.00 (0) | Burst, pop | fireworks 74%, glass_break 40%, explosion 36% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 11.1% | 2.33 s | 0.00 (0) | - | gunshot 50%, fireworks 33%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 89.6% | 91.0% | 12.2% | 2.25 s | 0.07 (1) | - | gunshot 6%, fireworks 4%, fire 2% |
| scream | 1-of-1 | 273 | 92.7% | 93.0% | 10.3% | 2.33 s | 0.07 (1) | - | shout_yell 33%, baby_cry 26%, siren 15% |
| alarm | 1-of-1 | 51 | 56.9% | 82.4% | 0.0% | 3.78 s | 0.29 (4) | Alarm, Beep, bleep | siren 43%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 96.7% | 97.5% | 0.0% | 5.31 s | 0.15 (2) | - | scream 54%, glass_break 2%, siren 2% |
| siren | 1-of-1 | 141 | 96.5% | 96.5% | 2.8% | 3.14 s | 0.52 (7) | - | alarm 21%, scream 10%, fire 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 23.2% | 0.0% | 3.24 s | 0.15 (2) | - | scream 14%, baby_cry 13% |
| fire | 2-of-2 | 255 | 66.7% | 79.6% | 0.0% | 6.12 s | 0.29 (4) | - | explosion 19%, fireworks 11%, glass_break 7% |
| fireworks | 1-of-1 | 210 | 93.8% | 97.1% | 11.0% | 2.44 s | 0.07 (1) | - | explosion 44%, fire 36%, glass_break 26% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.2% | 9.9% | 2.80 s | 0.00 (0) | - | siren 1% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 64.6% | 82.7% | 0.0% | 4.51 s | 0.15 (2) | Burst, pop | fireworks 75%, explosion 37%, glass_break 37% |
| explosion | 2-of-2 | 18 | 83.3% | 83.3% | 0.0% | 4.64 s | 0.07 (1) | - | gunshot 72%, fireworks 28%, glass_break 22% |
| glass_break | 2-of-2 | 279 | 63.1% | 65.6% | 0.0% | 4.29 s | 0.00 (0) | - | gunshot 5%, fireworks 4%, fire 2% |
| scream | 2-of-2 | 273 | 75.5% | 75.8% | 0.0% | 4.31 s | 0.07 (1) | - | baby_cry 26%, shout_yell 15%, siren 12% |
| alarm | 2-of-2 | 51 | 51.0% | 80.4% | 0.0% | 6.25 s | 0.29 (4) | Alarm, Beep, bleep | siren 45%, dog_bark 4% |
| baby_cry | 2-of-2 | 120 | 96.7% | 97.5% | 0.0% | 5.31 s | 0.15 (2) | - | scream 48%, dog_bark 4% |
| siren | 2-of-2 | 141 | 96.5% | 97.9% | 0.0% | 5.44 s | 0.15 (2) | - | alarm 16%, scream 7%, dog_bark 6% |
| shout_yell | 2-of-2 | 69 | 2.9% | 21.7% | 0.0% | 5.26 s | 0.00 (0) | - | scream 16%, baby_cry 13% |
| fire | 2-of-2 | 255 | 66.7% | 78.4% | 0.0% | 6.12 s | 0.29 (4) | - | explosion 14%, fireworks 11%, gunshot 6% |
| fireworks | 2-of-2 | 210 | 91.4% | 93.3% | 0.0% | 4.75 s | 0.07 (1) | - | explosion 44%, fire 36%, gunshot 30% |
| dog_bark | 2-of-2 | 243 | 90.5% | 90.5% | 0.0% | 4.79 s | 0.22 (3) | - | - |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 39.5% | 50.2% | 3.3% | 2.63 s | 0.31 (1) | - | fireworks 23%, glass_break 3% |
| explosion | 1-of-1 | 18 | 5.6% | 33.3% | 0.0% | 3.96 s | 0.00 (0) | - | gunshot 22%, glass_break 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 62.4% | 64.2% | 3.9% | 2.47 s | 0.62 (2) | - | gunshot 5% |
| scream | 1-of-1 | 273 | 36.3% | 36.3% | 2.9% | 3.18 s | 0.00 (0) | - | shout_yell 4%, baby_cry 0%, siren 0% |
| alarm | 1-of-1 | 51 | 17.6% | 29.4% | 0.0% | 4.06 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 1-of-1 | 120 | 45.0% | 49.2% | 0.0% | 4.10 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 75.9% | 75.9% | 2.8% | 3.69 s | 0.00 (0) | - | alarm 5%, shout_yell 1%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 5.8% | 0.0% | nan s | 0.00 (0) | - | scream 4%, gunshot 1% |
| fire | 1-of-1 | 255 | 6.7% | 10.6% | 0.0% | 5.60 s | 0.31 (1) | - | gunshot 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 44.8% | 48.1% | 3.8% | 3.17 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 10.3% | 10.7% | 1.2% | 3.10 s | 0.00 (0) | - | glass_break 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 39.5% | 50.2% | 3.3% | 2.63 s | 0.31 (1) | - | fireworks 23%, glass_break 3% |
| explosion | 1-of-1 | 18 | 5.6% | 33.3% | 0.0% | 3.96 s | 0.00 (0) | - | gunshot 22%, glass_break 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 62.4% | 64.2% | 3.9% | 2.47 s | 0.62 (2) | - | gunshot 5% |
| scream | 1-of-1 | 273 | 36.3% | 36.3% | 2.9% | 3.18 s | 0.00 (0) | - | shout_yell 4%, siren 0% |
| alarm | 1-of-1 | 51 | 17.6% | 29.4% | 0.0% | 4.06 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 25.0% | 32.5% | 0.0% | 5.93 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 75.9% | 75.9% | 2.8% | 3.69 s | 0.00 (0) | - | alarm 5%, shout_yell 1%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 5.8% | 0.0% | nan s | 0.00 (0) | - | scream 4%, gunshot 1% |
| fire | 1-of-1 | 255 | 6.7% | 10.6% | 0.0% | 5.60 s | 0.31 (1) | - | gunshot 2%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 44.8% | 48.1% | 3.8% | 3.17 s | 0.00 (0) | - | gunshot 8%, glass_break 1% |
| dog_bark | 1-of-1 | 243 | 10.3% | 10.7% | 1.2% | 3.10 s | 0.00 (0) | - | glass_break 0% |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.4% | 38.3% | 0.0% | 4.60 s | 0.00 (0) | - | fireworks 29%, glass_break 2% |
| explosion | 2-of-2 | 18 | 0.0% | 27.8% | 0.0% | nan s | 0.00 (0) | - | fireworks 17%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 40.5% | 41.6% | 0.0% | 4.40 s | 0.31 (1) | - | gunshot 1%, fireworks 1% |
| scream | 2-of-2 | 273 | 25.3% | 25.3% | 0.0% | 4.68 s | 0.00 (0) | - | shout_yell 3% |
| alarm | 2-of-2 | 51 | 21.6% | 33.3% | 0.0% | 6.46 s | 0.00 (0) | Alarm | siren 14% |
| baby_cry | 2-of-2 | 120 | 25.0% | 31.7% | 0.0% | 5.93 s | 0.00 (0) | - | scream 11% |
| siren | 2-of-2 | 141 | 67.4% | 68.1% | 0.0% | 5.83 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 5.8% | 0.0% | 9.35 s | 0.00 (0) | - | scream 4% |
| fire | 2-of-2 | 255 | 4.3% | 5.9% | 0.0% | 6.37 s | 0.31 (1) | - | fireworks 1%, glass_break 1% |
| fireworks | 2-of-2 | 210 | 51.0% | 51.4% | 0.0% | 5.09 s | 0.62 (2) | - | gunshot 2%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 7.8% | 8.2% | 0.0% | 4.69 s | 0.00 (0) | - | fire 0% |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 13.6% | 78.6% | 1.2% | 2.86 s | 0.00 (0) | - | fireworks 62%, explosion 27%, glass_break 19% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 44%, glass_break 39% |
| glass_break | 1-of-1 | 279 | 88.5% | 88.5% | 11.1% | 2.31 s | 0.37 (5) | - | fireworks 3%, explosion 3%, fire 1% |
| scream | 1-of-1 | 273 | 61.5% | 62.3% | 4.4% | 2.60 s | 0.00 (0) | - | shout_yell 8%, siren 2%, alarm 0% |
| alarm | 1-of-1 | 51 | 68.6% | 74.5% | 0.0% | 4.22 s | 0.00 (0) | Alarm | siren 25% |
| baby_cry | 1-of-1 | 120 | 38.3% | 44.2% | 0.0% | 4.47 s | 0.00 (0) | - | scream 6% |
| siren | 1-of-1 | 141 | 93.6% | 93.6% | 3.5% | 3.14 s | 0.07 (1) | - | alarm 20%, explosion 2%, scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 39.2% | 67.8% | 0.0% | 4.14 s | 0.15 (2) | - | explosion 36%, fireworks 17%, glass_break 11% |
| fireworks | 1-of-1 | 210 | 96.2% | 97.6% | 10.5% | 2.38 s | 0.00 (0) | - | explosion 48%, glass_break 9%, fire 3% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 10.7% | 2.67 s | 0.07 (1) | - | - |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 47.3% | 88.1% | 0.0% | 4.66 s | 0.07 (1) | - | fireworks 62%, explosion 27%, glass_break 19% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 16.7% | 2.26 s | 0.07 (1) | - | fireworks 44%, glass_break 39% |
| glass_break | 1-of-1 | 279 | 88.5% | 89.2% | 11.1% | 2.31 s | 0.37 (5) | - | fireworks 3%, explosion 3%, gunshot 1% |
| scream | 1-of-1 | 273 | 61.5% | 65.6% | 4.4% | 2.60 s | 0.00 (0) | - | shout_yell 26%, baby_cry 8%, siren 3% |
| alarm | 2-of-2 | 51 | 82.4% | 86.3% | 0.0% | 6.34 s | 0.00 (0) | Alarm | siren 27% |
| baby_cry | 2-of-2 | 120 | 78.3% | 79.2% | 0.0% | 5.46 s | 0.00 (0) | - | scream 6%, shout_yell 1% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 5.64 s | 0.37 (5) | - | alarm 21%, explosion 2%, scream 1% |
| shout_yell | 2-of-2 | 69 | 13.0% | 15.9% | 0.0% | 5.85 s | 0.52 (7) | - | baby_cry 3%, scream 1% |
| fire | 1-of-1 | 255 | 39.2% | 68.2% | 0.0% | 4.14 s | 0.15 (2) | - | explosion 36%, fireworks 17%, glass_break 11% |
| fireworks | 1-of-1 | 210 | 96.2% | 97.6% | 10.5% | 2.38 s | 0.00 (0) | - | explosion 48%, glass_break 9%, gunshot 5% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 10.7% | 2.67 s | 0.07 (1) | - | - |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 47.3% | 76.5% | 0.0% | 4.66 s | 0.07 (1) | - | fireworks 47%, explosion 16%, glass_break 15% |
| explosion | 2-of-2 | 18 | 88.9% | 88.9% | 0.0% | 4.69 s | 0.00 (0) | - | glass_break 28%, fireworks 22% |
| glass_break | 2-of-2 | 279 | 63.8% | 64.9% | 0.0% | 4.45 s | 0.22 (3) | - | fireworks 2%, gunshot 1%, fire 1% |
| scream | 2-of-2 | 273 | 48.0% | 52.0% | 0.0% | 4.29 s | 0.00 (0) | - | shout_yell 26%, baby_cry 8%, siren 3% |
| alarm | 2-of-2 | 51 | 82.4% | 86.3% | 0.0% | 6.34 s | 0.00 (0) | Alarm | siren 27%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 78.3% | 79.2% | 0.0% | 5.46 s | 0.00 (0) | - | scream 6%, shout_yell 1% |
| siren | 2-of-2 | 141 | 94.3% | 94.3% | 0.0% | 5.64 s | 0.37 (5) | - | alarm 21%, explosion 1% |
| shout_yell | 2-of-2 | 69 | 13.0% | 15.9% | 0.0% | 5.85 s | 0.52 (7) | - | scream 3%, baby_cry 3% |
| fire | 2-of-2 | 255 | 34.9% | 57.6% | 0.0% | 6.49 s | 0.15 (2) | - | explosion 22%, fireworks 8%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 90.0% | 91.4% | 0.0% | 4.79 s | 0.00 (0) | - | explosion 34%, gunshot 5%, glass_break 5% |
| dog_bark | 2-of-2 | 243 | 90.5% | 90.5% | 0.0% | 4.84 s | 0.15 (2) | - | - |

