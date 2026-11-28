# Branch A: labelled hazards from the AudioSet head (no context) — 2 s window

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
| mn02 | asc_full | one-shot | 0.5/h | 24.3% | 27.2% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.2% | 100.0% | 0.392 |
| mn02 | asc_full | one-shot | 1/h | 24.3% | 27.2% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.2% | 100.0% | 0.392 |
| mn02 | asc_full | one-shot | 3/h | 35.6% | 39.3% | 2.2 (7) | home 9.2 (29.1) | 67.7% | 99.1% | 0.524 |
| mn02 | asc_full | one-shot | 6/h | 43.5% | 49.9% | 5.2 (17) | home 18.5 (42.2) | 71.2% | 97.6% | 0.602 |
| mn02 | asc_full | one-shot | 12/h | 49.8% | 57.3% | 9.5 (31) | home 36.9 (66.6) | 74.0% | 96.5% | 0.657 |
| mn02 | asc_full | n-shots | 0.5/h | 28.7% | 32.7% | 2.5 (8) | home 9.2 (29.1) | 64.1% | 98.6% | 0.445 |
| mn02 | asc_full | n-shots | 1/h | 28.7% | 32.7% | 2.5 (8) | home 9.2 (29.1) | 64.1% | 98.6% | 0.445 |
| mn02 | asc_full | n-shots | 3/h | 41.1% | 46.7% | 4.9 (16) | home 18.5 (42.2) | 70.1% | 97.8% | 0.579 |
| mn02 | asc_full | n-shots | 6/h | 47.8% | 54.3% | 8.0 (26) | home 32.3 (60.7) | 73.2% | 97.0% | 0.641 |
| mn02 | asc_full | n-shots | 12/h | 50.5% | 57.4% | 11.4 (37) | city_center 41.5 (72.5) | 74.2% | 96.0% | 0.662 |
| mn02 | asc_full | fixed | 0.5/h | 23.6% | 27.2% | 1.8 (6) | home 13.8 (35.8) | 61.6% | 98.7% | 0.380 |
| mn02 | asc_full | fixed | 1/h | 23.6% | 27.2% | 1.8 (6) | home 13.8 (35.8) | 61.6% | 98.7% | 0.380 |
| mn02 | asc_full | fixed | 3/h | 40.4% | 45.3% | 4.0 (13) | home 18.5 (42.2) | 69.8% | 97.8% | 0.572 |
| mn02 | asc_full | fixed | 6/h | 46.6% | 52.8% | 6.8 (22) | home 23.1 (48.5) | 72.7% | 97.3% | 0.630 |
| mn02 | asc_full | fixed | 12/h | 50.2% | 57.5% | 11.4 (37) | city_center 41.5 (72.5) | 74.1% | 96.0% | 0.659 |
| mn02 | sins_8k | one-shot | 0.5/h | 76.7% | 87.9% | 0.8 (11) | home 0.8 (1.3) | 88.3% | 99.9% | 0.868 |
| mn02 | sins_8k | one-shot | 1/h | 79.0% | 88.7% | 1.3 (17) | home 1.3 (1.9) | 89.5% | 99.9% | 0.882 |
| mn02 | sins_8k | one-shot | 3/h | 83.9% | 92.6% | 2.7 (37) | home 2.7 (3.6) | 91.8% | 99.7% | 0.911 |
| mn02 | sins_8k | one-shot | 6/h | 87.1% | 94.0% | 6.0 (82) | home 6.0 (7.3) | 93.2% | 99.2% | 0.927 |
| mn02 | sins_8k | one-shot | 12/h | 90.3% | 95.9% | 10.8 (146) | home 10.8 (12.3) | 94.2% | 98.1% | 0.940 |
| mn02 | sins_8k | n-shots | 0.5/h | 81.9% | 90.0% | 1.6 (22) | home 1.6 (2.3) | 90.9% | 99.8% | 0.899 |
| mn02 | sins_8k | n-shots | 1/h | 82.9% | 91.0% | 2.4 (32) | home 2.4 (3.2) | 91.4% | 99.8% | 0.905 |
| mn02 | sins_8k | n-shots | 3/h | 84.9% | 92.9% | 3.4 (46) | home 3.4 (4.3) | 92.3% | 99.6% | 0.917 |
| mn02 | sins_8k | n-shots | 6/h | 87.4% | 94.1% | 7.7 (104) | home 7.7 (9.0) | 93.2% | 98.8% | 0.928 |
| mn02 | sins_8k | n-shots | 12/h | 91.0% | 96.3% | 10.5 (142) | home 10.5 (12.0) | 94.3% | 97.5% | 0.941 |
| mn02 | sins_8k | fixed | 0.5/h | 74.8% | 85.1% | 0.7 (10) | home 0.7 (1.2) | 87.4% | 100.0% | 0.856 |
| mn02 | sins_8k | fixed | 1/h | 81.6% | 89.1% | 1.8 (25) | home 1.8 (2.6) | 90.7% | 99.8% | 0.898 |
| mn02 | sins_8k | fixed | 3/h | 84.6% | 91.9% | 3.3 (45) | home 3.3 (4.2) | 92.1% | 99.6% | 0.915 |
| mn02 | sins_8k | fixed | 6/h | 86.7% | 93.3% | 5.7 (77) | home 5.7 (6.9) | 92.9% | 99.0% | 0.925 |
| mn02 | sins_8k | fixed | 12/h | 89.7% | 95.1% | 10.8 (147) | home 10.8 (12.4) | 93.8% | 97.8% | 0.936 |
| mn04 | asc_full | one-shot | 0.5/h | 28.1% | 32.1% | 0.3 (1) | home 4.6 (21.9) | 63.9% | 99.1% | 0.438 |
| mn04 | asc_full | one-shot | 1/h | 28.1% | 32.1% | 0.3 (1) | home 4.6 (21.9) | 63.9% | 99.1% | 0.438 |
| mn04 | asc_full | one-shot | 3/h | 40.0% | 44.7% | 2.5 (8) | home 13.8 (35.8) | 69.7% | 98.8% | 0.569 |
| mn04 | asc_full | one-shot | 6/h | 51.3% | 56.4% | 4.9 (16) | bus 13.8 (35.8) | 75.2% | 98.5% | 0.674 |
| mn04 | asc_full | one-shot | 12/h | 56.7% | 62.5% | 10.5 (34) | city_center 32.3 (60.7) | 77.5% | 97.1% | 0.716 |
| mn04 | asc_full | n-shots | 0.5/h | 36.0% | 40.2% | 0.6 (2) | city_center 4.6 (21.9) | 67.9% | 99.3% | 0.529 |
| mn04 | asc_full | n-shots | 1/h | 36.0% | 40.2% | 0.6 (2) | city_center 4.6 (21.9) | 67.9% | 99.3% | 0.529 |
| mn04 | asc_full | n-shots | 3/h | 46.8% | 50.9% | 3.7 (12) | home 13.8 (35.8) | 73.2% | 99.1% | 0.636 |
| mn04 | asc_full | n-shots | 6/h | 52.3% | 57.2% | 4.6 (15) | bus 13.8 (35.8) | 75.7% | 98.5% | 0.683 |
| mn04 | asc_full | n-shots | 12/h | 56.3% | 61.9% | 8.9 (29) | city_center 36.9 (66.6) | 77.4% | 97.5% | 0.714 |
| mn04 | asc_full | fixed | 0.5/h | 24.0% | 27.9% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.0% | 100.0% | 0.387 |
| mn04 | asc_full | fixed | 1/h | 24.0% | 27.9% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 62.0% | 100.0% | 0.387 |
| mn04 | asc_full | fixed | 3/h | 43.2% | 46.7% | 1.8 (6) | cafe/restaurant 9.2 (29.1) | 71.6% | 99.9% | 0.603 |
| mn04 | asc_full | fixed | 6/h | 48.2% | 52.7% | 4.3 (14) | bus 13.8 (35.8) | 74.0% | 99.6% | 0.649 |
| mn04 | asc_full | fixed | 12/h | 53.6% | 58.7% | 5.5 (18) | bus 23.1 (48.5) | 76.4% | 98.4% | 0.694 |
| mn04 | sins_8k | one-shot | 0.5/h | 57.7% | 70.3% | 1.0 (13) | home 1.0 (1.5) | 78.8% | 99.7% | 0.731 |
| mn04 | sins_8k | one-shot | 1/h | 60.0% | 71.9% | 1.8 (25) | home 1.8 (2.6) | 79.9% | 99.7% | 0.749 |
| mn04 | sins_8k | one-shot | 3/h | 69.7% | 82.8% | 1.5 (20) | home 1.5 (2.1) | 84.8% | 99.8% | 0.820 |
| mn04 | sins_8k | one-shot | 6/h | 78.7% | 89.1% | 3.6 (49) | home 3.6 (4.6) | 88.9% | 98.7% | 0.876 |
| mn04 | sins_8k | one-shot | 12/h | 83.1% | 92.4% | 9.2 (125) | home 9.2 (10.7) | 90.5% | 97.7% | 0.898 |
| mn04 | sins_8k | n-shots | 0.5/h | 59.5% | 72.7% | 1.0 (14) | home 1.0 (1.6) | 79.6% | 99.6% | 0.745 |
| mn04 | sins_8k | n-shots | 1/h | 68.8% | 77.8% | 2.0 (27) | home 2.0 (2.7) | 84.3% | 99.6% | 0.814 |
| mn04 | sins_8k | n-shots | 3/h | 76.3% | 85.9% | 2.5 (34) | home 2.5 (3.3) | 87.9% | 99.2% | 0.863 |
| mn04 | sins_8k | n-shots | 6/h | 81.1% | 89.8% | 4.4 (60) | home 4.4 (5.5) | 90.1% | 98.8% | 0.891 |
| mn04 | sins_8k | n-shots | 12/h | 85.2% | 92.4% | 7.7 (105) | home 7.7 (9.1) | 91.8% | 98.2% | 0.912 |
| mn04 | sins_8k | fixed | 0.5/h | 48.9% | 62.1% | 0.3 (4) | home 0.3 (0.7) | 74.5% | 100.0% | 0.657 |
| mn04 | sins_8k | fixed | 1/h | 66.6% | 76.9% | 1.4 (19) | home 1.4 (2.1) | 83.3% | 99.8% | 0.799 |
| mn04 | sins_8k | fixed | 3/h | 75.3% | 85.2% | 2.7 (36) | home 2.7 (3.5) | 87.4% | 99.2% | 0.857 |
| mn04 | sins_8k | fixed | 6/h | 80.4% | 89.0% | 4.5 (61) | home 4.5 (5.6) | 89.7% | 98.8% | 0.887 |
| mn04 | sins_8k | fixed | 12/h | 83.3% | 91.3% | 8.2 (111) | home 8.2 (9.6) | 90.7% | 97.7% | 0.899 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 19.8% | 22.2% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.9% | 99.5% | 0.331 |
| mn02-int8 | asc_full | one-shot | 1/h | 19.8% | 22.2% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.9% | 99.5% | 0.331 |
| mn02-int8 | asc_full | one-shot | 3/h | 36.4% | 41.3% | 1.8 (6) | home 9.2 (29.1) | 68.0% | 99.1% | 0.532 |
| mn02-int8 | asc_full | one-shot | 6/h | 44.8% | 50.3% | 4.0 (13) | metro_station 13.8 (35.8) | 72.0% | 98.2% | 0.615 |
| mn02-int8 | asc_full | one-shot | 12/h | 49.6% | 56.9% | 8.0 (26) | beach 18.5 (42.2) | 74.1% | 97.3% | 0.657 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 27.8% | 30.9% | 0.6 (2) | grocery_store 4.6 (21.9) | 63.8% | 99.6% | 0.434 |
| mn02-int8 | asc_full | n-shots | 1/h | 27.8% | 30.9% | 0.6 (2) | grocery_store 4.6 (21.9) | 63.8% | 99.6% | 0.434 |
| mn02-int8 | asc_full | n-shots | 3/h | 41.6% | 46.5% | 3.4 (11) | bus 9.2 (29.1) | 70.6% | 98.9% | 0.585 |
| mn02-int8 | asc_full | n-shots | 6/h | 45.6% | 52.2% | 5.5 (18) | city_center 18.5 (42.2) | 72.5% | 98.5% | 0.624 |
| mn02-int8 | asc_full | n-shots | 12/h | 50.0% | 57.3% | 10.5 (34) | bus 23.1 (48.5) | 74.2% | 96.8% | 0.660 |
| mn02-int8 | asc_full | fixed | 0.5/h | 18.9% | 22.0% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.4% | 99.7% | 0.318 |
| mn02-int8 | asc_full | fixed | 1/h | 18.9% | 22.0% | 0.6 (2) | grocery_store 4.6 (21.9) | 59.4% | 99.7% | 0.318 |
| mn02-int8 | asc_full | fixed | 3/h | 39.4% | 43.3% | 2.8 (9) | bus 9.2 (29.1) | 69.5% | 99.1% | 0.564 |
| mn02-int8 | asc_full | fixed | 6/h | 44.1% | 50.1% | 5.2 (17) | bus 13.8 (35.8) | 71.8% | 98.7% | 0.610 |
| mn02-int8 | asc_full | fixed | 12/h | 49.7% | 57.4% | 10.8 (35) | bus 27.7 (54.7) | 74.2% | 97.2% | 0.658 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 77.1% | 87.4% | 1.1 (15) | home 1.1 (1.7) | 88.5% | 99.9% | 0.871 |
| mn02-int8 | sins_8k | one-shot | 1/h | 79.1% | 89.0% | 1.2 (16) | home 1.2 (1.8) | 89.5% | 99.9% | 0.883 |
| mn02-int8 | sins_8k | one-shot | 3/h | 86.2% | 93.1% | 2.5 (34) | home 2.5 (3.3) | 93.0% | 99.8% | 0.925 |
| mn02-int8 | sins_8k | one-shot | 6/h | 88.2% | 94.6% | 4.9 (66) | home 4.9 (6.0) | 93.8% | 99.3% | 0.935 |
| mn02-int8 | sins_8k | one-shot | 12/h | 90.6% | 95.7% | 8.5 (115) | home 8.5 (9.9) | 94.5% | 98.3% | 0.943 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 81.5% | 89.1% | 1.4 (19) | home 1.4 (2.1) | 90.7% | 99.9% | 0.898 |
| mn02-int8 | sins_8k | n-shots | 1/h | 83.0% | 90.7% | 1.6 (22) | home 1.6 (2.3) | 91.5% | 99.9% | 0.907 |
| mn02-int8 | sins_8k | n-shots | 3/h | 85.6% | 92.7% | 2.5 (34) | home 2.5 (3.3) | 92.7% | 99.8% | 0.922 |
| mn02-int8 | sins_8k | n-shots | 6/h | 89.1% | 94.9% | 5.4 (74) | home 5.4 (6.6) | 94.1% | 98.9% | 0.938 |
| mn02-int8 | sins_8k | n-shots | 12/h | 90.4% | 95.2% | 8.8 (119) | home 8.8 (10.2) | 94.5% | 98.5% | 0.942 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 75.7% | 83.5% | 0.4 (6) | home 0.4 (0.9) | 87.8% | 100.0% | 0.861 |
| mn02-int8 | sins_8k | fixed | 1/h | 80.6% | 88.2% | 1.0 (13) | home 1.0 (1.5) | 90.3% | 99.9% | 0.892 |
| mn02-int8 | sins_8k | fixed | 3/h | 85.0% | 92.0% | 2.4 (32) | home 2.4 (3.2) | 92.4% | 99.8% | 0.918 |
| mn02-int8 | sins_8k | fixed | 6/h | 87.8% | 93.7% | 4.9 (66) | home 4.9 (6.0) | 93.6% | 99.2% | 0.932 |
| mn02-int8 | sins_8k | fixed | 12/h | 89.3% | 94.8% | 7.5 (102) | home 7.5 (8.9) | 93.9% | 98.4% | 0.936 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 21.3% | 24.1% | 0.9 (3) | cafe/restaurant 9.2 (29.1) | 60.5% | 98.8% | 0.351 |
| mn04-int8 | asc_full | one-shot | 1/h | 21.3% | 24.1% | 0.9 (3) | cafe/restaurant 9.2 (29.1) | 60.5% | 98.8% | 0.351 |
| mn04-int8 | asc_full | one-shot | 3/h | 32.3% | 35.6% | 3.7 (12) | cafe/restaurant 18.5 (42.2) | 65.8% | 97.8% | 0.486 |
| mn04-int8 | asc_full | one-shot | 6/h | 44.1% | 48.6% | 8.9 (29) | grocery_store 32.3 (60.7) | 71.2% | 96.3% | 0.605 |
| mn04-int8 | asc_full | one-shot | 12/h | 51.1% | 57.3% | 9.2 (30) | bus 27.7 (54.7) | 74.7% | 96.7% | 0.669 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 28.9% | 32.0% | 0.9 (3) | cafe/restaurant 4.6 (21.9) | 64.4% | 99.5% | 0.447 |
| mn04-int8 | asc_full | n-shots | 1/h | 28.9% | 32.0% | 0.9 (3) | cafe/restaurant 4.6 (21.9) | 64.4% | 99.5% | 0.447 |
| mn04-int8 | asc_full | n-shots | 3/h | 39.3% | 44.1% | 3.7 (12) | cafe/restaurant 23.1 (48.5) | 69.4% | 98.7% | 0.562 |
| mn04-int8 | asc_full | n-shots | 6/h | 46.0% | 51.0% | 9.8 (32) | grocery_store 36.9 (66.6) | 72.2% | 96.6% | 0.623 |
| mn04-int8 | asc_full | n-shots | 12/h | 51.9% | 57.5% | 9.2 (30) | bus 27.7 (54.7) | 74.9% | 96.3% | 0.674 |
| mn04-int8 | asc_full | fixed | 0.5/h | 22.7% | 25.5% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 61.3% | 99.5% | 0.369 |
| mn04-int8 | asc_full | fixed | 1/h | 22.7% | 25.5% | 0.6 (2) | cafe/restaurant 4.6 (21.9) | 61.3% | 99.5% | 0.369 |
| mn04-int8 | asc_full | fixed | 3/h | 36.4% | 40.2% | 3.7 (12) | bus 13.8 (35.8) | 68.1% | 99.4% | 0.533 |
| mn04-int8 | asc_full | fixed | 6/h | 44.6% | 49.8% | 7.1 (23) | grocery_store 27.7 (54.7) | 71.8% | 97.7% | 0.613 |
| mn04-int8 | asc_full | fixed | 12/h | 49.4% | 54.9% | 7.7 (25) | bus 18.5 (42.2) | 74.1% | 97.5% | 0.656 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 62.3% | 76.8% | 1.0 (13) | home 1.0 (1.5) | 81.1% | 99.8% | 0.767 |
| mn04-int8 | sins_8k | one-shot | 1/h | 63.2% | 77.4% | 1.3 (17) | home 1.3 (1.9) | 81.5% | 99.8% | 0.774 |
| mn04-int8 | sins_8k | one-shot | 3/h | 73.9% | 88.2% | 2.4 (32) | home 2.4 (3.2) | 86.8% | 99.5% | 0.848 |
| mn04-int8 | sins_8k | one-shot | 6/h | 80.5% | 90.6% | 3.3 (45) | home 3.3 (4.2) | 89.9% | 99.1% | 0.889 |
| mn04-int8 | sins_8k | one-shot | 12/h | 83.9% | 93.5% | 7.4 (101) | home 7.4 (8.8) | 90.8% | 97.4% | 0.901 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 64.9% | 80.4% | 0.7 (10) | home 0.7 (1.2) | 82.4% | 100.0% | 0.787 |
| mn04-int8 | sins_8k | n-shots | 1/h | 69.7% | 83.8% | 0.7 (10) | home 0.7 (1.2) | 84.8% | 99.9% | 0.821 |
| mn04-int8 | sins_8k | n-shots | 3/h | 77.9% | 89.5% | 2.6 (35) | home 2.6 (3.4) | 88.6% | 99.2% | 0.872 |
| mn04-int8 | sins_8k | n-shots | 6/h | 82.5% | 91.1% | 4.3 (58) | home 4.3 (5.3) | 90.8% | 98.8% | 0.899 |
| mn04-int8 | sins_8k | n-shots | 12/h | 86.3% | 93.3% | 7.6 (103) | home 7.6 (8.9) | 92.2% | 97.8% | 0.917 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 61.9% | 77.5% | 0.4 (5) | home 0.4 (0.8) | 80.9% | 99.8% | 0.764 |
| mn04-int8 | sins_8k | fixed | 1/h | 69.3% | 83.3% | 0.7 (9) | home 0.7 (1.2) | 84.6% | 99.9% | 0.818 |
| mn04-int8 | sins_8k | fixed | 3/h | 76.4% | 87.6% | 2.0 (27) | home 2.0 (2.7) | 87.9% | 99.3% | 0.864 |
| mn04-int8 | sins_8k | fixed | 6/h | 82.2% | 90.2% | 3.9 (53) | home 3.9 (4.9) | 90.6% | 98.9% | 0.898 |
| mn04-int8 | sins_8k | fixed | 12/h | 85.4% | 91.9% | 8.0 (109) | home 8.0 (9.4) | 91.7% | 97.8% | 0.912 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 24.3% / 0.6 | 28.7% / 2.5 | 23.6% / 1.8 |
| mn02 | asc_full | 1/h | 24.3% / 0.6 | 28.7% / 2.5 | 23.6% / 1.8 |
| mn02 | asc_full | 3/h | 35.6% / 2.2 | 41.1% / 4.9 | 40.4% / 4.0 |
| mn02 | asc_full | 6/h | 43.5% / 5.2 | 47.8% / 8.0 | 46.6% / 6.8 |
| mn02 | asc_full | 12/h | 49.8% / 9.5 | 50.5% / 11.4 | 50.2% / 11.4 |
| mn02 | sins_8k | 0.5/h | 76.7% / 0.8 | 81.9% / 1.6 | 74.8% / 0.7 |
| mn02 | sins_8k | 1/h | 79.0% / 1.3 | 82.9% / 2.4 | 81.6% / 1.8 |
| mn02 | sins_8k | 3/h | 83.9% / 2.7 | 84.9% / 3.4 | 84.6% / 3.3 |
| mn02 | sins_8k | 6/h | 87.1% / 6.0 | 87.4% / 7.7 | 86.7% / 5.7 |
| mn02 | sins_8k | 12/h | 90.3% / 10.8 | 91.0% / 10.5 | 89.7% / 10.8 |
| mn02-int8 | asc_full | 0.5/h | 19.8% / 0.6 | 27.8% / 0.6 | 18.9% / 0.6 |
| mn02-int8 | asc_full | 1/h | 19.8% / 0.6 | 27.8% / 0.6 | 18.9% / 0.6 |
| mn02-int8 | asc_full | 3/h | 36.4% / 1.8 | 41.6% / 3.4 | 39.4% / 2.8 |
| mn02-int8 | asc_full | 6/h | 44.8% / 4.0 | 45.6% / 5.5 | 44.1% / 5.2 |
| mn02-int8 | asc_full | 12/h | 49.6% / 8.0 | 50.0% / 10.5 | 49.7% / 10.8 |
| mn02-int8 | sins_8k | 0.5/h | 77.1% / 1.1 | 81.5% / 1.4 | 75.7% / 0.4 |
| mn02-int8 | sins_8k | 1/h | 79.1% / 1.2 | 83.0% / 1.6 | 80.6% / 1.0 |
| mn02-int8 | sins_8k | 3/h | 86.2% / 2.5 | 85.6% / 2.5 | 85.0% / 2.4 |
| mn02-int8 | sins_8k | 6/h | 88.2% / 4.9 | 89.1% / 5.4 | 87.8% / 4.9 |
| mn02-int8 | sins_8k | 12/h | 90.6% / 8.5 | 90.4% / 8.8 | 89.3% / 7.5 |
| mn04 | asc_full | 0.5/h | 28.1% / 0.3 | 36.0% / 0.6 | 24.0% / 0.6 |
| mn04 | asc_full | 1/h | 28.1% / 0.3 | 36.0% / 0.6 | 24.0% / 0.6 |
| mn04 | asc_full | 3/h | 40.0% / 2.5 | 46.8% / 3.7 | 43.2% / 1.8 |
| mn04 | asc_full | 6/h | 51.3% / 4.9 | 52.3% / 4.6 | 48.2% / 4.3 |
| mn04 | asc_full | 12/h | 56.7% / 10.5 | 56.3% / 8.9 | 53.6% / 5.5 |
| mn04 | sins_8k | 0.5/h | 57.7% / 1.0 | 59.5% / 1.0 | 48.9% / 0.3 |
| mn04 | sins_8k | 1/h | 60.0% / 1.8 | 68.8% / 2.0 | 66.6% / 1.4 |
| mn04 | sins_8k | 3/h | 69.7% / 1.5 | 76.3% / 2.5 | 75.3% / 2.7 |
| mn04 | sins_8k | 6/h | 78.7% / 3.6 | 81.1% / 4.4 | 80.4% / 4.5 |
| mn04 | sins_8k | 12/h | 83.1% / 9.2 | 85.2% / 7.7 | 83.3% / 8.2 |
| mn04-int8 | asc_full | 0.5/h | 21.3% / 0.9 | 28.9% / 0.9 | 22.7% / 0.6 |
| mn04-int8 | asc_full | 1/h | 21.3% / 0.9 | 28.9% / 0.9 | 22.7% / 0.6 |
| mn04-int8 | asc_full | 3/h | 32.3% / 3.7 | 39.3% / 3.7 | 36.4% / 3.7 |
| mn04-int8 | asc_full | 6/h | 44.1% / 8.9 | 46.0% / 9.8 | 44.6% / 7.1 |
| mn04-int8 | asc_full | 12/h | 51.1% / 9.2 | 51.9% / 9.2 | 49.4% / 7.7 |
| mn04-int8 | sins_8k | 0.5/h | 62.3% / 1.0 | 64.9% / 0.7 | 61.9% / 0.4 |
| mn04-int8 | sins_8k | 1/h | 63.2% / 1.3 | 69.7% / 0.7 | 69.3% / 0.7 |
| mn04-int8 | sins_8k | 3/h | 73.9% / 2.4 | 77.9% / 2.6 | 76.4% / 2.0 |
| mn04-int8 | sins_8k | 6/h | 80.5% / 3.3 | 82.5% / 4.3 | 82.2% / 3.9 |
| mn04-int8 | sins_8k | 12/h | 83.9% / 7.4 | 86.3% / 7.6 | 85.4% / 8.0 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 11.5% | 17.3% | 3.3% | 1.29 s | 0.00 (0) | - | fireworks 4%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 5.6% | 0.0% | nan s | 0.00 (0) | - | gunshot 6% |
| glass_break | 1-of-1 | 279 | 31.2% | 31.2% | 12.5% | 1.11 s | 0.31 (1) | - | - |
| scream | 1-of-1 | 273 | 30.0% | 37.0% | 11.0% | 1.18 s | 0.00 (0) | - | siren 10%, baby_cry 1%, shout_yell 1% |
| alarm | 1-of-1 | 51 | 5.9% | 19.6% | 2.0% | 1.26 s | 0.00 (0) | Buzzer | siren 14%, scream 2% |
| baby_cry | 1-of-1 | 120 | 34.2% | 40.8% | 0.0% | 2.47 s | 0.00 (0) | - | scream 22%, siren 1% |
| siren | 1-of-1 | 141 | 67.4% | 67.4% | 7.8% | 1.92 s | 0.00 (0) | - | alarm 5%, scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 1-of-1 | 255 | 2.0% | 2.4% | 0.0% | 3.68 s | 0.00 (0) | - | glass_break 0% |
| fireworks | 1-of-1 | 210 | 32.4% | 32.9% | 9.5% | 1.82 s | 0.31 (1) | - | glass_break 1%, gunshot 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 22.2% | 22.2% | 5.8% | 1.51 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.3% | 47.3% | 0.0% | 1.75 s | 1.54 (5) | - | fireworks 4%, glass_break 2% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17% |
| glass_break | 1-of-1 | 279 | 31.2% | 32.3% | 12.5% | 1.11 s | 0.31 (1) | - | gunshot 1% |
| scream | 1-of-1 | 273 | 30.0% | 37.0% | 11.0% | 1.18 s | 0.00 (0) | - | siren 10%, alarm 1%, shout_yell 1% |
| alarm | 3-of-4 | 51 | 37.3% | 51.0% | 0.0% | 3.31 s | 0.00 (0) | Buzzer | siren 14%, scream 2% |
| baby_cry | 2-of-3 | 120 | 16.7% | 29.2% | 0.0% | 3.33 s | 0.00 (0) | - | scream 22%, siren 1%, shout_yell 1% |
| siren | 1-of-1 | 141 | 67.4% | 68.1% | 7.8% | 1.92 s | 0.00 (0) | - | alarm 13%, scream 1% |
| shout_yell | 2-of-2 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | scream 4% |
| fire | 2-of-2 | 255 | 4.3% | 7.8% | 0.0% | 3.23 s | 0.31 (1) | - | gunshot 3%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 32.4% | 37.6% | 9.5% | 1.82 s | 0.31 (1) | - | gunshot 12%, glass_break 1%, fire 0% |
| dog_bark | 1-of-1 | 243 | 22.2% | 22.2% | 5.8% | 1.51 s | 0.00 (0) | - | - |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.3% | 46.5% | 0.0% | 1.75 s | 1.54 (5) | - | fireworks 2%, glass_break 2% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 29.7% | 31.2% | 0.0% | 1.90 s | 0.31 (1) | - | gunshot 1% |
| scream | 2-of-3 | 273 | 20.5% | 27.8% | 0.0% | 1.92 s | 0.00 (0) | - | siren 8%, shout_yell 1% |
| alarm | 2-of-3 | 51 | 15.7% | 25.5% | 0.0% | 2.50 s | 0.00 (0) | Buzzer | siren 10% |
| baby_cry | 2-of-3 | 120 | 16.7% | 24.2% | 0.0% | 3.33 s | 0.00 (0) | - | scream 17%, shout_yell 1% |
| siren | 2-of-3 | 141 | 64.5% | 64.5% | 0.0% | 2.63 s | 0.00 (0) | - | alarm 7% |
| shout_yell | 2-of-3 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-3 | 255 | 2.0% | 5.1% | 0.0% | 3.23 s | 0.00 (0) | - | gunshot 3% |
| fireworks | 2-of-2 | 210 | 22.9% | 30.0% | 0.0% | 2.55 s | 0.00 (0) | - | gunshot 12%, glass_break 0%, fire 0% |
| dog_bark | 2-of-3 | 243 | 11.1% | 11.1% | 0.0% | 2.53 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 66.3% | 97.9% | 35.4% | 0.94 s | 0.00 (0) | Burst, pop | fireworks 91%, explosion 77%, glass_break 16% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.00 (0) | - | fireworks 94%, gunshot 61%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 82.8% | 86.0% | 50.2% | 0.90 s | 0.07 (1) | - | explosion 10%, fireworks 9%, gunshot 5% |
| scream | 1-of-1 | 273 | 70.0% | 79.5% | 34.4% | 1.01 s | 0.00 (0) | - | baby_cry 23%, siren 14%, shout_yell 7% |
| alarm | 1-of-1 | 51 | 54.9% | 78.4% | 21.6% | 1.09 s | 0.22 (3) | Alarm | siren 24%, fireworks 10%, dog_bark 8% |
| baby_cry | 1-of-1 | 120 | 98.3% | 99.2% | 12.5% | 1.88 s | 0.00 (0) | - | scream 35%, dog_bark 10%, alarm 3% |
| siren | 1-of-1 | 141 | 92.2% | 94.3% | 12.8% | 1.84 s | 0.00 (0) | - | alarm 21%, explosion 4%, dog_bark 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 18.8% | 0.0% | nan s | 0.07 (1) | - | baby_cry 12%, scream 4%, dog_bark 4% |
| fire | 1-of-1 | 255 | 71.0% | 88.6% | 12.2% | 1.58 s | 0.52 (7) | - | explosion 67%, fireworks 52%, gunshot 6% |
| fireworks | 1-of-1 | 210 | 99.5% | 99.5% | 66.7% | 0.78 s | 0.29 (4) | - | explosion 91%, fire 31%, gunshot 28% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 57.2% | 0.90 s | 0.07 (1) | - | explosion 1%, fireworks 1%, scream 0% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 78.6% | 98.8% | 0.0% | 1.69 s | 0.00 (0) | Burst, pop | fireworks 91%, explosion 77%, glass_break 16% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.00 (0) | - | gunshot 78%, fireworks 78%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 82.8% | 85.7% | 50.2% | 0.90 s | 0.07 (1) | - | explosion 10%, fireworks 8%, gunshot 8% |
| scream | 2-of-3 | 273 | 78.4% | 88.3% | 0.0% | 1.80 s | 0.15 (2) | - | baby_cry 32%, siren 26%, shout_yell 7% |
| alarm | 3-of-4 | 51 | 45.1% | 78.4% | 0.0% | 3.07 s | 0.44 (6) | Alarm | siren 47%, fireworks 10%, dog_bark 8% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.22 s | 0.29 (4) | - | scream 42%, dog_bark 10%, siren 5% |
| siren | 2-of-2 | 141 | 98.6% | 98.6% | 0.0% | 2.23 s | 0.22 (3) | - | alarm 22%, fireworks 5%, explosion 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 23.2% | 0.0% | nan s | 0.07 (1) | - | baby_cry 14%, scream 13%, dog_bark 4% |
| fire | 3-of-4 | 255 | 77.3% | 91.8% | 0.0% | 3.17 s | 0.66 (9) | - | explosion 67%, fireworks 49%, gunshot 12% |
| fireworks | 2-of-2 | 210 | 99.0% | 99.5% | 0.0% | 1.71 s | 0.37 (5) | - | explosion 91%, gunshot 48%, fire 39% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 57.2% | 0.90 s | 0.07 (1) | - | explosion 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 77.4% | 98.4% | 0.0% | 1.67 s | 0.00 (0) | Burst, pop | fireworks 91%, explosion 70%, glass_break 16% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.76 s | 0.07 (1) | - | gunshot 78%, fireworks 78%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 81.4% | 83.2% | 0.0% | 1.75 s | 0.00 (0) | - | fireworks 8%, gunshot 8%, explosion 4% |
| scream | 2-of-3 | 273 | 78.4% | 87.9% | 0.0% | 1.80 s | 0.15 (2) | - | baby_cry 32%, siren 25%, shout_yell 10% |
| alarm | 2-of-3 | 51 | 47.1% | 74.5% | 0.0% | 2.04 s | 0.29 (4) | Alarm | siren 43%, fireworks 10%, dog_bark 4% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.22 s | 0.29 (4) | - | scream 42%, dog_bark 10%, siren 2% |
| siren | 2-of-3 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.15 (2) | - | alarm 18%, fireworks 5%, dog_bark 4% |
| shout_yell | 2-of-3 | 69 | 0.0% | 21.7% | 0.0% | nan s | 0.07 (1) | - | baby_cry 14%, scream 13% |
| fire | 2-of-3 | 255 | 71.4% | 83.9% | 0.0% | 2.38 s | 0.44 (6) | - | explosion 56%, fireworks 49%, gunshot 12% |
| fireworks | 2-of-2 | 210 | 99.0% | 99.0% | 0.0% | 1.71 s | 0.37 (5) | - | explosion 84%, gunshot 46%, fire 31% |
| dog_bark | 2-of-3 | 243 | 96.3% | 96.3% | 0.0% | 1.79 s | 0.00 (0) | - | explosion 1% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 33.7% | 49.0% | 16.5% | 1.13 s | 0.00 (0) | - | fireworks 26%, glass_break 1%, explosion 0% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 17% |
| glass_break | 1-of-1 | 279 | 49.1% | 50.9% | 19.7% | 1.12 s | 0.00 (0) | - | gunshot 3%, fireworks 1% |
| scream | 1-of-1 | 273 | 23.8% | 26.7% | 8.8% | 1.24 s | 0.00 (0) | - | shout_yell 4%, baby_cry 1%, siren 1% |
| alarm | 1-of-1 | 51 | 11.8% | 17.6% | 2.0% | 2.12 s | 0.00 (0) | Buzzer | siren 6% |
| baby_cry | 1-of-1 | 120 | 58.3% | 60.0% | 0.8% | 2.46 s | 0.00 (0) | - | scream 5%, shout_yell 1% |
| siren | 1-of-1 | 141 | 46.8% | 49.6% | 0.7% | 2.33 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 2.4% | 6.7% | 0.0% | 2.74 s | 0.00 (0) | - | fireworks 3%, gunshot 1%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 46.2% | 46.7% | 20.5% | 1.08 s | 0.31 (1) | - | gunshot 4% |
| dog_bark | 1-of-1 | 243 | 2.5% | 2.5% | 0.4% | 2.69 s | 0.00 (0) | - | - |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 33.7% | 49.0% | 16.5% | 1.13 s | 0.00 (0) | - | fireworks 26%, glass_break 1% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 1.49 s | 0.00 (0) | - | gunshot 17%, fireworks 17% |
| glass_break | 1-of-1 | 279 | 49.1% | 50.9% | 19.7% | 1.12 s | 0.00 (0) | - | gunshot 3%, fireworks 1% |
| scream | 3-of-4 | 273 | 24.2% | 27.8% | 0.0% | 2.82 s | 0.00 (0) | - | shout_yell 4%, baby_cry 1%, siren 1% |
| alarm | 1-of-1 | 51 | 11.8% | 17.6% | 2.0% | 2.12 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 2-of-3 | 120 | 65.0% | 68.3% | 0.0% | 2.92 s | 0.00 (0) | - | scream 22%, shout_yell 1% |
| siren | 3-of-4 | 141 | 71.6% | 71.6% | 0.0% | 3.29 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 5.8% | 0.0% | nan s | 0.00 (0) | - | scream 4%, baby_cry 3% |
| fire | 3-of-4 | 255 | 0.8% | 5.1% | 0.0% | 4.39 s | 0.31 (1) | - | fireworks 3%, gunshot 1%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 46.2% | 46.7% | 20.5% | 1.08 s | 0.31 (1) | - | gunshot 4%, explosion 0% |
| dog_bark | 3-of-4 | 243 | 47.3% | 47.7% | 0.0% | 3.16 s | 0.00 (0) | - | scream 0% |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 19.3% | 39.9% | 0.0% | 1.91 s | 0.00 (0) | - | fireworks 27% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 1.49 s | 0.00 (0) | - | fireworks 17%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 29.4% | 30.5% | 0.0% | 1.89 s | 0.00 (0) | - | fireworks 1%, gunshot 0% |
| scream | 2-of-3 | 273 | 18.7% | 20.9% | 0.0% | 1.97 s | 0.00 (0) | - | baby_cry 1%, shout_yell 1%, siren 0% |
| alarm | 2-of-3 | 51 | 13.7% | 21.6% | 0.0% | 2.44 s | 0.00 (0) | Buzzer | siren 8% |
| baby_cry | 2-of-3 | 120 | 65.0% | 65.0% | 0.0% | 2.92 s | 0.00 (0) | - | scream 3% |
| siren | 2-of-3 | 141 | 58.9% | 60.3% | 0.0% | 3.09 s | 0.00 (0) | - | alarm 2% |
| shout_yell | 2-of-3 | 69 | 0.0% | 4.3% | 0.0% | nan s | 0.00 (0) | - | baby_cry 3%, scream 1% |
| fire | 2-of-3 | 255 | 0.8% | 2.0% | 0.0% | 4.39 s | 0.00 (0) | - | fireworks 1%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 45.7% | 45.7% | 0.0% | 1.99 s | 0.62 (2) | - | gunshot 1%, explosion 0% |
| dog_bark | 2-of-3 | 243 | 4.1% | 4.1% | 0.0% | 2.33 s | 0.00 (0) | - | - |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 11.5% | 67.9% | 4.1% | 1.35 s | 0.00 (0) | - | fireworks 48%, explosion 36%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 61.1% | 0.86 s | 0.07 (1) | - | fireworks 11%, gunshot 6%, fire 6% |
| glass_break | 1-of-1 | 279 | 68.5% | 70.3% | 26.5% | 1.14 s | 0.74 (10) | Glass, Chink, clink | explosion 5%, fireworks 2%, fire 1% |
| scream | 1-of-1 | 273 | 62.3% | 67.8% | 25.3% | 1.17 s | 0.00 (0) | - | shout_yell 13%, siren 8%, alarm 3% |
| alarm | 1-of-1 | 51 | 84.3% | 88.2% | 21.6% | 1.78 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 1-of-1 | 120 | 59.2% | 61.7% | 0.0% | 2.72 s | 0.00 (0) | - | scream 7%, explosion 1%, alarm 1% |
| siren | 1-of-1 | 141 | 94.3% | 95.7% | 14.2% | 1.53 s | 0.59 (8) | - | alarm 27%, explosion 1%, scream 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 4.3% | 0.0% | 4.82 s | 0.07 (1) | - | scream 1% |
| fire | 1-of-1 | 255 | 40.4% | 62.7% | 1.6% | 2.13 s | 0.37 (5) | - | explosion 34%, fireworks 11%, siren 1% |
| fireworks | 1-of-1 | 210 | 92.4% | 93.8% | 51.9% | 0.89 s | 0.00 (0) | - | explosion 56%, fire 4%, gunshot 2% |
| dog_bark | 1-of-1 | 243 | 77.4% | 78.2% | 26.3% | 1.25 s | 0.00 (0) | Dog | explosion 0%, scream 0%, siren 0% |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 49.8% | 81.9% | 0.0% | 1.92 s | 0.00 (0) | - | fireworks 48%, explosion 36%, glass_break 2% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.81 s | 0.29 (4) | - | gunshot 11%, fireworks 11%, fire 6% |
| glass_break | 1-of-1 | 279 | 68.5% | 71.3% | 26.5% | 1.14 s | 0.74 (10) | Glass, Chink, clink | explosion 5%, fireworks 2%, gunshot 1% |
| scream | 2-of-3 | 273 | 71.8% | 76.2% | 0.0% | 1.88 s | 0.07 (1) | - | shout_yell 13%, baby_cry 9%, siren 8% |
| alarm | 3-of-4 | 51 | 80.4% | 94.1% | 0.0% | 3.14 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 2-of-3 | 120 | 93.3% | 93.3% | 0.0% | 2.81 s | 0.00 (0) | - | scream 19% |
| siren | 1-of-1 | 141 | 94.3% | 94.3% | 14.2% | 1.53 s | 0.59 (8) | - | alarm 27%, explosion 1%, fire 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 4.82 s | 0.07 (1) | - | baby_cry 4%, scream 3% |
| fire | 2-of-3 | 255 | 37.3% | 60.0% | 0.0% | 3.03 s | 0.22 (3) | - | explosion 33%, fireworks 11%, siren 1% |
| fireworks | 1-of-1 | 210 | 92.4% | 93.3% | 51.9% | 0.89 s | 0.00 (0) | - | explosion 64%, gunshot 5%, siren 1% |
| dog_bark | 2-of-3 | 243 | 84.8% | 84.8% | 0.0% | 1.90 s | 0.00 (0) | Dog | scream 0%, siren 0%, shout_yell 0% |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 47.7% | 84.0% | 0.0% | 1.91 s | 0.00 (0) | - | fireworks 58%, explosion 36%, glass_break 1% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.81 s | 0.29 (4) | - | fireworks 56%, gunshot 6%, fire 6% |
| glass_break | 2-of-2 | 279 | 57.0% | 61.6% | 0.0% | 1.96 s | 0.37 (5) | Glass, Chink, clink | explosion 5%, fireworks 3%, gunshot 1% |
| scream | 2-of-3 | 273 | 71.8% | 76.2% | 0.0% | 1.88 s | 0.07 (1) | - | shout_yell 16%, baby_cry 9%, siren 7% |
| alarm | 2-of-3 | 51 | 70.6% | 86.3% | 0.0% | 2.39 s | 0.00 (0) | Alarm | siren 25% |
| baby_cry | 2-of-3 | 120 | 93.3% | 93.3% | 0.0% | 2.81 s | 0.00 (0) | - | scream 19% |
| siren | 2-of-3 | 141 | 93.6% | 93.6% | 0.0% | 2.35 s | 0.29 (4) | - | alarm 17%, explosion 1%, fire 1% |
| shout_yell | 2-of-3 | 69 | 4.3% | 11.6% | 0.0% | 6.26 s | 0.07 (1) | - | baby_cry 4%, scream 3% |
| fire | 2-of-3 | 255 | 37.3% | 63.9% | 0.0% | 3.03 s | 0.22 (3) | - | explosion 33%, fireworks 21%, siren 1% |
| fireworks | 2-of-2 | 210 | 92.4% | 93.3% | 0.0% | 1.79 s | 0.07 (1) | - | explosion 64%, gunshot 5%, fire 1% |
| dog_bark | 2-of-3 | 243 | 84.8% | 84.8% | 0.0% | 1.90 s | 0.00 (0) | Dog | scream 0% |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 30.5% | 34.2% | 11.1% | 1.29 s | 0.31 (1) | - | fireworks 10%, glass_break 0% |
| explosion | 1-of-1 | 18 | 5.6% | 22.2% | 5.6% | 0.96 s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 25.8% | 25.8% | 9.7% | 1.12 s | 0.00 (0) | - | - |
| scream | 1-of-1 | 273 | 17.9% | 20.9% | 5.9% | 1.27 s | 0.00 (0) | - | siren 4%, shout_yell 1% |
| alarm | 1-of-1 | 51 | 9.8% | 15.7% | 2.0% | 1.29 s | 0.00 (0) | - | siren 6% |
| baby_cry | 1-of-1 | 120 | 23.3% | 30.0% | 0.0% | 3.00 s | 0.00 (0) | - | scream 13% |
| siren | 1-of-1 | 141 | 35.5% | 36.2% | 0.0% | 2.35 s | 0.00 (0) | - | alarm 3% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 7.1% | 7.8% | 0.0% | 3.33 s | 0.00 (0) | - | gunshot 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 33.3% | 38.6% | 11.4% | 1.42 s | 0.31 (1) | - | gunshot 6%, glass_break 1%, fire 1% |
| dog_bark | 1-of-1 | 243 | 4.1% | 4.1% | 0.4% | 1.79 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.7% | 46.1% | 0.0% | 1.72 s | 0.31 (1) | - | fireworks 10%, explosion 2%, glass_break 0% |
| explosion | 2-of-3 | 18 | 5.6% | 22.2% | 0.0% | 1.96 s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 25.8% | 27.6% | 9.7% | 1.12 s | 0.00 (0) | - | gunshot 2% |
| scream | 2-of-3 | 273 | 19.4% | 24.2% | 0.0% | 1.92 s | 0.00 (0) | - | siren 5%, alarm 1%, shout_yell 1% |
| alarm | 3-of-4 | 51 | 33.3% | 39.2% | 0.0% | 3.29 s | 0.00 (0) | - | siren 6% |
| baby_cry | 2-of-3 | 120 | 9.2% | 18.3% | 0.0% | 3.39 s | 0.00 (0) | - | scream 14% |
| siren | 3-of-4 | 141 | 46.1% | 46.1% | 0.0% | 3.65 s | 0.00 (0) | - | alarm 14% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 7.1% | 9.4% | 0.0% | 3.33 s | 0.00 (0) | - | gunshot 2%, explosion 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 33.3% | 41.0% | 11.4% | 1.42 s | 0.31 (1) | - | gunshot 15%, explosion 3%, glass_break 1% |
| dog_bark | 3-of-4 | 243 | 45.3% | 45.3% | 0.0% | 3.14 s | 0.00 (0) | - | - |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 45.7% | 45.7% | 0.0% | 1.72 s | 0.31 (1) | - | fireworks 8%, explosion 2% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 0.0% | 1.96 s | 0.00 (0) | - | gunshot 11%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 10.4% | 12.5% | 0.0% | 1.89 s | 0.00 (0) | - | gunshot 2% |
| scream | 2-of-3 | 273 | 19.4% | 24.5% | 0.0% | 1.92 s | 0.00 (0) | - | siren 6%, shout_yell 1% |
| alarm | 2-of-3 | 51 | 11.8% | 17.6% | 0.0% | 2.54 s | 0.00 (0) | - | siren 6% |
| baby_cry | 2-of-3 | 120 | 9.2% | 18.3% | 0.0% | 3.39 s | 0.00 (0) | - | scream 14%, shout_yell 1% |
| siren | 2-of-3 | 141 | 53.9% | 53.9% | 0.0% | 2.81 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 2-of-3 | 69 | 1.4% | 2.9% | 0.0% | 1.56 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-3 | 255 | 3.9% | 6.3% | 0.0% | 6.91 s | 0.00 (0) | - | gunshot 2%, explosion 0% |
| fireworks | 2-of-2 | 210 | 26.7% | 34.3% | 0.0% | 2.17 s | 0.31 (1) | - | gunshot 15%, explosion 3% |
| dog_bark | 2-of-3 | 243 | 2.5% | 2.5% | 0.0% | 2.35 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 63.4% | 96.7% | 32.5% | 0.96 s | 0.00 (0) | - | fireworks 86%, explosion 72%, glass_break 39% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.07 (1) | - | fireworks 78%, gunshot 44%, glass_break 33% |
| glass_break | 1-of-1 | 279 | 88.9% | 90.3% | 55.2% | 0.88 s | 0.00 (0) | - | fireworks 7%, explosion 6%, gunshot 6% |
| scream | 1-of-1 | 273 | 83.2% | 90.5% | 50.5% | 0.90 s | 0.07 (1) | - | baby_cry 37%, siren 17%, shout_yell 9% |
| alarm | 1-of-1 | 51 | 45.1% | 68.6% | 13.7% | 1.19 s | 0.66 (9) | Alarm, Buzzer | siren 24%, dog_bark 6%, fireworks 4% |
| baby_cry | 1-of-1 | 120 | 99.2% | 100.0% | 19.2% | 1.47 s | 0.00 (0) | - | scream 51%, dog_bark 8%, alarm 2% |
| siren | 1-of-1 | 141 | 92.9% | 93.6% | 13.5% | 1.91 s | 0.00 (0) | - | alarm 22%, dog_bark 6%, scream 6% |
| shout_yell | 1-of-1 | 69 | 1.4% | 24.6% | 0.0% | 3.17 s | 0.07 (1) | Children shouting | baby_cry 16%, scream 13%, dog_bark 3% |
| fire | 1-of-1 | 255 | 61.2% | 80.4% | 7.8% | 2.05 s | 0.15 (2) | - | explosion 51%, fireworks 24%, glass_break 7% |
| fireworks | 1-of-1 | 210 | 96.7% | 98.1% | 59.5% | 0.83 s | 0.15 (2) | - | explosion 81%, fire 27%, gunshot 24% |
| dog_bark | 1-of-1 | 243 | 92.6% | 93.0% | 53.9% | 0.90 s | 0.00 (0) | - | scream 2%, explosion 1%, alarm 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 80.2% | 97.1% | 0.0% | 1.69 s | 0.00 (0) | - | fireworks 86%, explosion 72%, glass_break 39% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 72.2% | 0.78 s | 0.07 (1) | - | gunshot 78%, fireworks 78%, glass_break 33% |
| glass_break | 1-of-1 | 279 | 88.9% | 91.4% | 55.2% | 0.88 s | 0.00 (0) | - | gunshot 10%, fireworks 7%, explosion 6% |
| scream | 1-of-1 | 273 | 83.2% | 93.0% | 50.5% | 0.90 s | 0.07 (1) | - | baby_cry 42%, siren 25%, shout_yell 16% |
| alarm | 1-of-1 | 51 | 45.1% | 74.5% | 13.7% | 1.19 s | 0.66 (9) | Alarm, Buzzer | siren 43%, dog_bark 6%, fireworks 4% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.12 s | 0.22 (3) | - | scream 51%, dog_bark 8%, alarm 2% |
| siren | 2-of-2 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.15 (2) | - | alarm 22%, dog_bark 6%, scream 6% |
| shout_yell | 2-of-3 | 69 | 0.0% | 24.6% | 0.0% | nan s | 0.00 (0) | Children shouting | baby_cry 17%, scream 13%, dog_bark 3% |
| fire | 3-of-4 | 255 | 71.8% | 85.5% | 0.0% | 3.31 s | 0.29 (4) | - | explosion 51%, fireworks 24%, gunshot 10% |
| fireworks | 1-of-1 | 210 | 96.7% | 98.6% | 59.5% | 0.83 s | 0.15 (2) | - | explosion 81%, gunshot 39%, fire 36% |
| dog_bark | 1-of-1 | 243 | 92.6% | 93.0% | 53.9% | 0.90 s | 0.00 (0) | - | scream 2%, explosion 1%, alarm 0% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 79.4% | 95.9% | 0.0% | 1.67 s | 0.00 (0) | - | fireworks 77%, explosion 59%, glass_break 27% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.73 s | 0.00 (0) | - | gunshot 72%, fireworks 56%, glass_break 17% |
| glass_break | 2-of-2 | 279 | 82.4% | 84.6% | 0.0% | 1.73 s | 0.00 (0) | - | gunshot 10%, fireworks 4%, explosion 4% |
| scream | 2-of-3 | 273 | 82.4% | 91.2% | 0.0% | 1.79 s | 0.07 (1) | - | baby_cry 42%, siren 25%, shout_yell 16% |
| alarm | 2-of-3 | 51 | 41.2% | 76.5% | 0.0% | 2.19 s | 0.15 (2) | Alarm, Buzzer | siren 45%, dog_bark 6%, fireworks 2% |
| baby_cry | 2-of-3 | 120 | 100.0% | 100.0% | 0.0% | 2.12 s | 0.22 (3) | - | scream 52%, dog_bark 12%, siren 2% |
| siren | 2-of-3 | 141 | 97.2% | 97.2% | 0.0% | 2.29 s | 0.37 (5) | - | alarm 16%, dog_bark 4%, scream 2% |
| shout_yell | 2-of-3 | 69 | 0.0% | 21.7% | 0.0% | nan s | 0.00 (0) | Children shouting | baby_cry 17%, scream 13% |
| fire | 2-of-3 | 255 | 62.4% | 76.1% | 0.0% | 2.55 s | 0.15 (2) | - | explosion 36%, fireworks 18%, gunshot 10% |
| fireworks | 2-of-2 | 210 | 94.3% | 97.6% | 0.0% | 1.73 s | 0.00 (0) | - | explosion 66%, gunshot 36%, fire 29% |
| dog_bark | 2-of-3 | 243 | 95.5% | 95.5% | 0.0% | 1.79 s | 0.00 (0) | - | explosion 1%, scream 1% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.0% | 36.2% | 11.1% | 1.28 s | 0.00 (0) | - | fireworks 12% |
| explosion | 1-of-1 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 1-of-1 | 279 | 19.0% | 21.5% | 6.5% | 1.29 s | 0.62 (2) | Glass, Chink, clink | gunshot 2%, fireworks 0% |
| scream | 1-of-1 | 273 | 29.3% | 31.5% | 10.6% | 1.28 s | 0.00 (0) | - | shout_yell 5%, siren 1% |
| alarm | 1-of-1 | 51 | 15.7% | 19.6% | 2.0% | 3.80 s | 0.00 (0) | - | siren 4% |
| baby_cry | 1-of-1 | 120 | 35.8% | 38.3% | 0.0% | 2.81 s | 0.00 (0) | - | scream 9%, shout_yell 1% |
| siren | 1-of-1 | 141 | 36.2% | 40.4% | 0.7% | 2.53 s | 0.00 (0) | - | alarm 5%, scream 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 5.5% | 6.3% | 0.0% | 3.97 s | 0.31 (1) | - | gunshot 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 31.9% | 33.8% | 11.0% | 1.53 s | 0.00 (0) | - | gunshot 3% |
| dog_bark | 1-of-1 | 243 | 9.1% | 9.1% | 2.1% | 1.98 s | 0.00 (0) | Dog | - |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 28.0% | 38.3% | 11.1% | 1.28 s | 0.00 (0) | - | fireworks 19% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 2-of-3 | 279 | 20.1% | 22.6% | 0.0% | 1.80 s | 0.62 (2) | Glass, Chink, clink | gunshot 2%, fireworks 0% |
| scream | 2-of-3 | 273 | 31.9% | 33.0% | 0.0% | 1.99 s | 0.00 (0) | - | shout_yell 4%, siren 1% |
| alarm | 2-of-3 | 51 | 25.5% | 37.3% | 0.0% | 3.39 s | 0.00 (0) | - | siren 10%, dog_bark 2% |
| baby_cry | 2-of-3 | 120 | 30.0% | 39.2% | 0.0% | 3.43 s | 0.00 (0) | - | scream 18% |
| siren | 2-of-2 | 141 | 61.7% | 63.1% | 0.0% | 2.83 s | 0.00 (0) | - | alarm 3% |
| shout_yell | 2-of-2 | 69 | 1.4% | 2.9% | 0.0% | 2.35 s | 0.00 (0) | - | scream 1% |
| fire | 1-of-1 | 255 | 5.5% | 6.3% | 0.0% | 3.97 s | 0.31 (1) | - | gunshot 0%, fireworks 0% |
| fireworks | 2-of-3 | 210 | 40.0% | 40.0% | 0.0% | 2.08 s | 0.00 (0) | - | gunshot 3% |
| dog_bark | 3-of-4 | 243 | 42.4% | 42.4% | 0.0% | 3.10 s | 0.00 (0) | Dog | - |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 21.4% | 32.5% | 0.0% | 1.80 s | 0.00 (0) | - | fireworks 17% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 2-of-2 | 279 | 18.6% | 19.0% | 0.0% | 1.77 s | 0.62 (2) | Glass, Chink, clink | fireworks 0% |
| scream | 2-of-3 | 273 | 31.9% | 33.0% | 0.0% | 1.99 s | 0.00 (0) | - | shout_yell 4%, siren 1% |
| alarm | 2-of-3 | 51 | 25.5% | 35.3% | 0.0% | 3.39 s | 0.00 (0) | - | siren 10% |
| baby_cry | 2-of-3 | 120 | 30.0% | 39.2% | 0.0% | 3.43 s | 0.00 (0) | - | scream 18% |
| siren | 2-of-3 | 141 | 65.2% | 66.0% | 0.0% | 2.89 s | 0.00 (0) | - | alarm 3% |
| shout_yell | 2-of-3 | 69 | 1.4% | 2.9% | 0.0% | 2.35 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-3 | 255 | 3.9% | 4.7% | 0.0% | 4.51 s | 0.00 (0) | - | gunshot 0%, fireworks 0% |
| fireworks | 2-of-2 | 210 | 39.0% | 39.0% | 0.0% | 2.05 s | 0.00 (0) | - | gunshot 3% |
| dog_bark | 2-of-3 | 243 | 2.5% | 2.5% | 0.0% | 2.29 s | 0.00 (0) | Dog | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 8.2% | 76.1% | 1.2% | 1.63 s | 0.00 (0) | - | explosion 54%, fireworks 37%, glass_break 21% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 66.7% | 0.81 s | 0.15 (2) | Bang | glass_break 22%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 79.9% | 81.7% | 35.5% | 1.07 s | 0.00 (0) | - | explosion 14%, fire 1%, fireworks 1% |
| scream | 1-of-1 | 273 | 74.0% | 77.7% | 38.5% | 0.97 s | 0.15 (2) | - | siren 12%, shout_yell 8%, alarm 2% |
| alarm | 1-of-1 | 51 | 72.5% | 78.4% | 17.6% | 1.99 s | 0.00 (0) | Buzzer | siren 25%, scream 2% |
| baby_cry | 1-of-1 | 120 | 80.0% | 82.5% | 0.8% | 2.54 s | 0.00 (0) | - | scream 26%, siren 2%, explosion 1% |
| siren | 1-of-1 | 141 | 95.7% | 95.7% | 15.6% | 1.60 s | 0.81 (11) | - | alarm 16%, scream 2%, explosion 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 11.6% | 0.0% | 2.48 s | 0.07 (1) | - | scream 6%, baby_cry 1%, dog_bark 1% |
| fire | 1-of-1 | 255 | 34.5% | 58.8% | 1.6% | 2.57 s | 0.15 (2) | - | explosion 39%, fireworks 4%, glass_break 2% |
| fireworks | 1-of-1 | 210 | 86.7% | 92.9% | 48.1% | 0.90 s | 0.00 (0) | - | explosion 64%, fire 7%, glass_break 5% |
| dog_bark | 1-of-1 | 243 | 81.5% | 83.1% | 37.4% | 1.05 s | 0.00 (0) | - | siren 2%, explosion 1%, scream 1% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 49.0% | 93.8% | 0.0% | 1.94 s | 0.00 (0) | - | fireworks 76%, explosion 69%, glass_break 25% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.73 s | 0.29 (4) | Bang | fireworks 72%, glass_break 28%, gunshot 22% |
| glass_break | 2-of-2 | 279 | 80.3% | 84.6% | 0.4% | 1.83 s | 0.00 (0) | - | explosion 29%, fireworks 5%, gunshot 1% |
| scream | 1-of-1 | 273 | 74.0% | 77.7% | 38.5% | 0.97 s | 0.15 (2) | - | shout_yell 16%, siren 7%, baby_cry 5% |
| alarm | 3-of-4 | 51 | 76.5% | 96.1% | 0.0% | 3.30 s | 0.00 (0) | Buzzer | siren 35%, explosion 2%, scream 2% |
| baby_cry | 2-of-3 | 120 | 86.7% | 88.3% | 0.0% | 3.02 s | 0.00 (0) | - | scream 26%, explosion 5%, shout_yell 1% |
| siren | 3-of-4 | 141 | 95.0% | 95.0% | 0.0% | 3.31 s | 0.22 (3) | - | alarm 15%, explosion 2%, scream 2% |
| shout_yell | 2-of-3 | 69 | 5.8% | 17.4% | 0.0% | 2.32 s | 0.07 (1) | - | scream 6%, explosion 3%, baby_cry 1% |
| fire | 2-of-3 | 255 | 32.5% | 74.5% | 0.0% | 3.49 s | 0.07 (1) | - | explosion 55%, fireworks 24%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 95.7% | 98.6% | 0.0% | 1.72 s | 0.00 (0) | - | explosion 72%, fire 8%, glass_break 5% |
| dog_bark | 1-of-1 | 243 | 81.5% | 82.7% | 37.4% | 1.05 s | 0.00 (0) | - | explosion 3%, siren 1%, scream 1% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 46.9% | 93.8% | 0.0% | 1.93 s | 0.00 (0) | - | fireworks 76%, explosion 69%, glass_break 25% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 1.73 s | 0.29 (4) | Bang | fireworks 72%, glass_break 28%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 80.3% | 84.6% | 0.4% | 1.83 s | 0.00 (0) | - | explosion 29%, fireworks 5%, gunshot 1% |
| scream | 2-of-3 | 273 | 68.9% | 72.2% | 0.0% | 1.83 s | 0.00 (0) | - | shout_yell 16%, baby_cry 5%, siren 4% |
| alarm | 2-of-3 | 51 | 64.7% | 80.4% | 0.0% | 2.87 s | 0.07 (1) | Buzzer | siren 24%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-3 | 120 | 86.7% | 88.3% | 0.0% | 3.02 s | 0.00 (0) | - | scream 25%, explosion 5%, shout_yell 1% |
| siren | 2-of-3 | 141 | 92.9% | 93.6% | 0.0% | 2.55 s | 0.15 (2) | - | alarm 8%, explosion 2% |
| shout_yell | 2-of-3 | 69 | 5.8% | 14.5% | 0.0% | 2.32 s | 0.07 (1) | - | explosion 3%, scream 3%, baby_cry 1% |
| fire | 2-of-3 | 255 | 32.5% | 74.5% | 0.0% | 3.49 s | 0.07 (1) | - | explosion 55%, fireworks 24%, glass_break 4% |
| fireworks | 2-of-2 | 210 | 95.7% | 98.6% | 0.0% | 1.72 s | 0.00 (0) | - | explosion 72%, fire 8%, glass_break 5% |
| dog_bark | 2-of-3 | 243 | 89.7% | 90.1% | 0.0% | 1.88 s | 0.00 (0) | - | explosion 3%, scream 1%, siren 1% |

