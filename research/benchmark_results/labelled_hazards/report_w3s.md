# Branch A: labelled hazards from the AudioSet head (no context) — 3 s window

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
| mn02 | asc_full | one-shot | 0.5/h | 27.5% | 31.2% | 0.9 (3) | grocery_store 4.6 (21.9) | 63.7% | 99.6% | 0.431 |
| mn02 | asc_full | one-shot | 1/h | 27.5% | 31.2% | 0.9 (3) | grocery_store 4.6 (21.9) | 63.7% | 99.6% | 0.431 |
| mn02 | asc_full | one-shot | 3/h | 38.1% | 43.0% | 1.8 (6) | tram 13.8 (35.8) | 69.0% | 99.7% | 0.552 |
| mn02 | asc_full | one-shot | 6/h | 47.6% | 53.6% | 7.4 (24) | tram 32.3 (60.7) | 73.3% | 97.7% | 0.641 |
| mn02 | asc_full | one-shot | 12/h | 54.3% | 60.9% | 12.9 (42) | city_center 46.2 (78.3) | 76.1% | 96.3% | 0.694 |
| mn02 | asc_full | n-shots | 0.5/h | 33.2% | 37.3% | 2.8 (9) | city_center 9.2 (29.1) | 66.4% | 98.9% | 0.497 |
| mn02 | asc_full | n-shots | 1/h | 33.2% | 37.3% | 2.8 (9) | city_center 9.2 (29.1) | 66.4% | 98.9% | 0.497 |
| mn02 | asc_full | n-shots | 3/h | 42.5% | 48.2% | 4.6 (15) | tram 18.5 (42.2) | 70.9% | 98.5% | 0.594 |
| mn02 | asc_full | n-shots | 6/h | 49.3% | 55.8% | 11.1 (36) | city_center 50.8 (84.0) | 74.0% | 97.4% | 0.654 |
| mn02 | asc_full | n-shots | 12/h | 53.9% | 60.8% | 12.9 (42) | city_center 46.2 (78.3) | 75.8% | 95.8% | 0.690 |
| mn02 | asc_full | fixed | 0.5/h | 23.4% | 26.7% | 1.2 (4) | tram 9.2 (29.1) | 61.6% | 99.1% | 0.379 |
| mn02 | asc_full | fixed | 1/h | 23.4% | 26.7% | 1.2 (4) | tram 9.2 (29.1) | 61.6% | 99.1% | 0.379 |
| mn02 | asc_full | fixed | 3/h | 42.1% | 47.6% | 4.9 (16) | tram 18.5 (42.2) | 70.7% | 98.5% | 0.590 |
| mn02 | asc_full | fixed | 6/h | 46.7% | 52.6% | 10.5 (34) | city_center 50.8 (84.0) | 72.7% | 97.3% | 0.631 |
| mn02 | asc_full | fixed | 12/h | 51.1% | 58.0% | 14.8 (48) | city_center 60.0 (95.4) | 74.5% | 96.0% | 0.667 |
| mn02 | sins_8k | one-shot | 0.5/h | 81.3% | 89.9% | 0.7 (10) | home 0.7 (1.2) | 90.6% | 100.0% | 0.897 |
| mn02 | sins_8k | one-shot | 1/h | 81.5% | 90.3% | 1.3 (17) | home 1.3 (1.9) | 90.7% | 99.9% | 0.898 |
| mn02 | sins_8k | one-shot | 3/h | 84.6% | 92.6% | 3.0 (41) | home 3.0 (3.9) | 92.1% | 99.6% | 0.915 |
| mn02 | sins_8k | one-shot | 6/h | 88.6% | 94.6% | 6.1 (83) | home 6.1 (7.3) | 93.7% | 98.6% | 0.934 |
| mn02 | sins_8k | one-shot | 12/h | 90.5% | 95.6% | 9.2 (125) | home 9.2 (10.7) | 93.8% | 97.0% | 0.936 |
| mn02 | sins_8k | n-shots | 0.5/h | 81.7% | 89.9% | 0.9 (12) | home 0.9 (1.4) | 90.8% | 99.9% | 0.899 |
| mn02 | sins_8k | n-shots | 1/h | 83.6% | 90.8% | 2.5 (34) | home 2.5 (3.3) | 91.5% | 99.3% | 0.908 |
| mn02 | sins_8k | n-shots | 3/h | 85.9% | 93.0% | 4.3 (58) | home 4.3 (5.3) | 92.6% | 99.3% | 0.921 |
| mn02 | sins_8k | n-shots | 6/h | 89.1% | 94.7% | 5.9 (80) | home 5.9 (7.1) | 93.7% | 98.1% | 0.934 |
| mn02 | sins_8k | n-shots | 12/h | 90.8% | 95.7% | 8.8 (120) | home 8.8 (10.3) | 94.0% | 97.0% | 0.938 |
| mn02 | sins_8k | fixed | 0.5/h | 78.5% | 85.7% | 1.0 (13) | home 1.0 (1.5) | 89.2% | 99.9% | 0.880 |
| mn02 | sins_8k | fixed | 1/h | 80.7% | 88.3% | 1.7 (23) | home 1.7 (2.4) | 90.3% | 99.9% | 0.892 |
| mn02 | sins_8k | fixed | 3/h | 83.9% | 90.3% | 3.8 (52) | home 3.8 (4.8) | 91.6% | 99.2% | 0.909 |
| mn02 | sins_8k | fixed | 6/h | 87.4% | 92.6% | 6.3 (86) | home 6.3 (7.6) | 92.8% | 98.1% | 0.924 |
| mn02 | sins_8k | fixed | 12/h | 88.8% | 94.1% | 10.1 (137) | home 10.1 (11.6) | 93.0% | 97.0% | 0.927 |
| mn04 | asc_full | one-shot | 0.5/h | 35.6% | 38.9% | 0.0 (0) | beach 0.0 (13.8) | 67.8% | 99.9% | 0.525 |
| mn04 | asc_full | one-shot | 1/h | 35.6% | 38.9% | 0.0 (0) | beach 0.0 (13.8) | 67.8% | 99.9% | 0.525 |
| mn04 | asc_full | one-shot | 3/h | 50.0% | 54.8% | 1.8 (6) | beach 4.6 (21.9) | 74.9% | 99.5% | 0.666 |
| mn04 | asc_full | one-shot | 6/h | 55.5% | 60.5% | 4.3 (14) | city_center 13.8 (35.8) | 77.3% | 98.6% | 0.710 |
| mn04 | asc_full | one-shot | 12/h | 61.0% | 66.4% | 10.8 (35) | bus 36.9 (66.6) | 79.7% | 97.2% | 0.750 |
| mn04 | asc_full | n-shots | 0.5/h | 39.0% | 42.6% | 0.6 (2) | bus 4.6 (21.9) | 69.5% | 99.9% | 0.561 |
| mn04 | asc_full | n-shots | 1/h | 39.0% | 42.6% | 0.6 (2) | bus 4.6 (21.9) | 69.5% | 99.9% | 0.561 |
| mn04 | asc_full | n-shots | 3/h | 51.7% | 55.9% | 4.0 (13) | bus 23.1 (48.5) | 75.7% | 99.5% | 0.681 |
| mn04 | asc_full | n-shots | 6/h | 55.2% | 59.7% | 5.5 (18) | bus 18.5 (42.2) | 77.2% | 98.4% | 0.707 |
| mn04 | asc_full | n-shots | 12/h | 61.0% | 66.5% | 12.3 (40) | bus 55.4 (89.7) | 79.5% | 96.8% | 0.749 |
| mn04 | asc_full | fixed | 0.5/h | 29.9% | 32.8% | 0.6 (2) | bus 4.6 (21.9) | 64.9% | 99.8% | 0.460 |
| mn04 | asc_full | fixed | 1/h | 29.9% | 32.8% | 0.6 (2) | bus 4.6 (21.9) | 64.9% | 99.8% | 0.460 |
| mn04 | asc_full | fixed | 3/h | 48.2% | 51.5% | 2.2 (7) | city_center 9.2 (29.1) | 73.8% | 99.0% | 0.648 |
| mn04 | asc_full | fixed | 6/h | 51.2% | 54.7% | 4.0 (13) | bus 9.2 (29.1) | 75.2% | 98.3% | 0.673 |
| mn04 | asc_full | fixed | 12/h | 55.2% | 60.0% | 8.9 (29) | bus 23.1 (48.5) | 77.0% | 97.9% | 0.706 |
| mn04 | sins_8k | one-shot | 0.5/h | 63.5% | 75.6% | 0.9 (12) | home 0.9 (1.4) | 81.7% | 99.9% | 0.777 |
| mn04 | sins_8k | one-shot | 1/h | 63.6% | 75.7% | 0.9 (12) | home 0.9 (1.4) | 81.8% | 99.9% | 0.777 |
| mn04 | sins_8k | one-shot | 3/h | 73.7% | 85.8% | 1.7 (23) | home 1.7 (2.4) | 86.6% | 99.4% | 0.846 |
| mn04 | sins_8k | one-shot | 6/h | 77.2% | 89.6% | 3.5 (47) | home 3.5 (4.4) | 88.1% | 98.6% | 0.866 |
| mn04 | sins_8k | one-shot | 12/h | 83.1% | 93.0% | 9.3 (126) | home 9.3 (10.8) | 90.3% | 97.0% | 0.895 |
| mn04 | sins_8k | n-shots | 0.5/h | 64.9% | 75.9% | 1.3 (17) | home 1.3 (1.9) | 82.4% | 99.8% | 0.786 |
| mn04 | sins_8k | n-shots | 1/h | 66.5% | 77.1% | 1.2 (16) | home 1.2 (1.8) | 83.2% | 99.8% | 0.798 |
| mn04 | sins_8k | n-shots | 3/h | 75.8% | 86.0% | 1.5 (21) | home 1.5 (2.2) | 87.7% | 99.5% | 0.860 |
| mn04 | sins_8k | n-shots | 6/h | 79.5% | 89.5% | 3.8 (51) | home 3.8 (4.7) | 89.4% | 99.1% | 0.882 |
| mn04 | sins_8k | n-shots | 12/h | 84.2% | 92.8% | 7.9 (107) | home 7.9 (9.3) | 91.2% | 97.9% | 0.905 |
| mn04 | sins_8k | fixed | 0.5/h | 60.6% | 71.2% | 1.0 (13) | home 1.0 (1.5) | 80.3% | 99.8% | 0.754 |
| mn04 | sins_8k | fixed | 1/h | 67.2% | 76.8% | 1.8 (24) | home 1.8 (2.5) | 83.5% | 99.8% | 0.803 |
| mn04 | sins_8k | fixed | 3/h | 73.7% | 83.1% | 2.4 (32) | home 2.4 (3.2) | 86.7% | 99.5% | 0.847 |
| mn04 | sins_8k | fixed | 6/h | 76.5% | 86.2% | 4.7 (64) | home 4.7 (5.8) | 87.7% | 98.6% | 0.861 |
| mn04 | sins_8k | fixed | 12/h | 82.0% | 90.2% | 8.9 (121) | home 8.9 (10.4) | 89.7% | 97.0% | 0.889 |
| mn02-int8 | asc_full | one-shot | 0.5/h | 24.4% | 28.1% | 1.5 (5) | tram 9.2 (29.1) | 62.1% | 98.7% | 0.392 |
| mn02-int8 | asc_full | one-shot | 1/h | 24.4% | 28.1% | 1.5 (5) | tram 9.2 (29.1) | 62.1% | 98.7% | 0.392 |
| mn02-int8 | asc_full | one-shot | 3/h | 37.2% | 42.4% | 1.8 (6) | tram 9.2 (29.1) | 68.3% | 98.5% | 0.540 |
| mn02-int8 | asc_full | one-shot | 6/h | 43.7% | 49.8% | 4.3 (14) | tram 18.5 (42.2) | 71.4% | 98.0% | 0.605 |
| mn02-int8 | asc_full | one-shot | 12/h | 52.8% | 59.5% | 10.2 (33) | library 23.1 (48.5) | 75.6% | 96.9% | 0.684 |
| mn02-int8 | asc_full | n-shots | 0.5/h | 33.2% | 37.1% | 1.2 (4) | bus 4.6 (21.9) | 66.4% | 99.1% | 0.497 |
| mn02-int8 | asc_full | n-shots | 1/h | 33.2% | 37.1% | 1.2 (4) | bus 4.6 (21.9) | 66.4% | 99.1% | 0.497 |
| mn02-int8 | asc_full | n-shots | 3/h | 39.3% | 44.3% | 2.2 (7) | library 9.2 (29.1) | 69.5% | 99.3% | 0.563 |
| mn02-int8 | asc_full | n-shots | 6/h | 45.0% | 50.8% | 4.9 (16) | bus 18.5 (42.2) | 72.1% | 98.2% | 0.617 |
| mn02-int8 | asc_full | n-shots | 12/h | 53.3% | 59.5% | 11.1 (36) | bus 27.7 (54.7) | 75.7% | 96.5% | 0.686 |
| mn02-int8 | asc_full | fixed | 0.5/h | 22.6% | 25.7% | 0.0 (0) | beach 0.0 (13.8) | 61.3% | 99.5% | 0.368 |
| mn02-int8 | asc_full | fixed | 1/h | 22.6% | 25.7% | 0.0 (0) | beach 0.0 (13.8) | 61.3% | 99.5% | 0.368 |
| mn02-int8 | asc_full | fixed | 3/h | 37.5% | 41.9% | 1.5 (5) | library 9.2 (29.1) | 68.6% | 99.3% | 0.545 |
| mn02-int8 | asc_full | fixed | 6/h | 43.8% | 49.2% | 5.2 (17) | cafe/restaurant 13.8 (35.8) | 71.6% | 98.5% | 0.607 |
| mn02-int8 | asc_full | fixed | 12/h | 48.7% | 55.4% | 10.2 (33) | tram 27.7 (54.7) | 73.6% | 96.9% | 0.648 |
| mn02-int8 | sins_8k | one-shot | 0.5/h | 77.4% | 86.0% | 0.5 (7) | home 0.5 (1.0) | 88.7% | 100.0% | 0.873 |
| mn02-int8 | sins_8k | one-shot | 1/h | 80.1% | 87.7% | 1.2 (16) | home 1.2 (1.8) | 90.0% | 99.9% | 0.889 |
| mn02-int8 | sins_8k | one-shot | 3/h | 85.3% | 91.4% | 2.9 (40) | home 2.9 (3.8) | 92.5% | 99.6% | 0.919 |
| mn02-int8 | sins_8k | one-shot | 6/h | 87.9% | 93.3% | 4.2 (57) | home 4.2 (5.2) | 93.5% | 99.1% | 0.931 |
| mn02-int8 | sins_8k | one-shot | 12/h | 90.1% | 95.8% | 8.8 (119) | home 8.8 (10.2) | 94.2% | 98.2% | 0.940 |
| mn02-int8 | sins_8k | n-shots | 0.5/h | 79.8% | 87.9% | 0.8 (11) | home 0.8 (1.3) | 89.9% | 100.0% | 0.887 |
| mn02-int8 | sins_8k | n-shots | 1/h | 82.4% | 89.6% | 1.3 (18) | home 1.3 (2.0) | 91.2% | 99.9% | 0.903 |
| mn02-int8 | sins_8k | n-shots | 3/h | 85.5% | 92.0% | 3.1 (42) | home 3.1 (4.0) | 92.6% | 99.5% | 0.920 |
| mn02-int8 | sins_8k | n-shots | 6/h | 88.6% | 93.8% | 5.0 (68) | home 5.0 (6.1) | 93.8% | 99.0% | 0.935 |
| mn02-int8 | sins_8k | n-shots | 12/h | 90.5% | 96.1% | 7.8 (106) | home 7.8 (9.2) | 94.4% | 98.2% | 0.942 |
| mn02-int8 | sins_8k | fixed | 0.5/h | 76.8% | 84.0% | 0.5 (7) | home 0.5 (1.0) | 88.4% | 100.0% | 0.869 |
| mn02-int8 | sins_8k | fixed | 1/h | 79.7% | 86.3% | 1.0 (13) | home 1.0 (1.5) | 89.8% | 99.9% | 0.886 |
| mn02-int8 | sins_8k | fixed | 3/h | 83.2% | 89.3% | 2.0 (27) | home 2.0 (2.7) | 91.4% | 99.6% | 0.907 |
| mn02-int8 | sins_8k | fixed | 6/h | 86.3% | 91.9% | 4.1 (56) | home 4.1 (5.2) | 92.8% | 99.2% | 0.923 |
| mn02-int8 | sins_8k | fixed | 12/h | 88.6% | 93.6% | 7.2 (98) | home 7.2 (8.5) | 93.5% | 98.1% | 0.931 |
| mn04-int8 | asc_full | one-shot | 0.5/h | 30.0% | 32.8% | 0.6 (2) | city_center 4.6 (21.9) | 65.0% | 99.8% | 0.461 |
| mn04-int8 | asc_full | one-shot | 1/h | 30.0% | 32.8% | 0.6 (2) | city_center 4.6 (21.9) | 65.0% | 99.8% | 0.461 |
| mn04-int8 | asc_full | one-shot | 3/h | 42.8% | 46.8% | 1.2 (4) | city_center 9.2 (29.1) | 71.3% | 99.4% | 0.599 |
| mn04-int8 | asc_full | one-shot | 6/h | 50.7% | 55.6% | 4.3 (14) | city_center 18.5 (42.2) | 74.9% | 98.3% | 0.669 |
| mn04-int8 | asc_full | one-shot | 12/h | 56.3% | 62.6% | 7.7 (25) | bus 36.9 (66.6) | 77.2% | 96.8% | 0.712 |
| mn04-int8 | asc_full | n-shots | 0.5/h | 32.7% | 35.5% | 0.9 (3) | bus 4.6 (21.9) | 66.2% | 99.2% | 0.492 |
| mn04-int8 | asc_full | n-shots | 1/h | 32.7% | 35.5% | 0.9 (3) | bus 4.6 (21.9) | 66.2% | 99.2% | 0.492 |
| mn04-int8 | asc_full | n-shots | 3/h | 45.5% | 50.2% | 2.8 (9) | bus 13.8 (35.8) | 72.6% | 99.3% | 0.624 |
| mn04-int8 | asc_full | n-shots | 6/h | 52.1% | 57.7% | 6.5 (21) | bus 27.7 (54.7) | 75.6% | 98.5% | 0.681 |
| mn04-int8 | asc_full | n-shots | 12/h | 56.2% | 62.4% | 8.9 (29) | bus 27.7 (54.7) | 77.2% | 96.8% | 0.711 |
| mn04-int8 | asc_full | fixed | 0.5/h | 27.8% | 29.5% | 0.9 (3) | city_center 9.2 (29.1) | 63.8% | 99.4% | 0.434 |
| mn04-int8 | asc_full | fixed | 1/h | 27.8% | 29.5% | 0.9 (3) | city_center 9.2 (29.1) | 63.8% | 99.4% | 0.434 |
| mn04-int8 | asc_full | fixed | 3/h | 43.3% | 46.6% | 1.8 (6) | city_center 13.8 (35.8) | 71.5% | 99.4% | 0.603 |
| mn04-int8 | asc_full | fixed | 6/h | 48.6% | 53.1% | 4.0 (13) | bus 18.5 (42.2) | 73.9% | 98.6% | 0.651 |
| mn04-int8 | asc_full | fixed | 12/h | 51.8% | 57.2% | 8.6 (28) | bus 27.7 (54.7) | 75.2% | 97.4% | 0.676 |
| mn04-int8 | sins_8k | one-shot | 0.5/h | 70.8% | 81.2% | 0.8 (11) | home 0.8 (1.3) | 85.3% | 99.8% | 0.828 |
| mn04-int8 | sins_8k | one-shot | 1/h | 72.6% | 82.5% | 1.0 (14) | home 1.0 (1.6) | 86.2% | 99.7% | 0.840 |
| mn04-int8 | sins_8k | one-shot | 3/h | 79.1% | 89.0% | 2.7 (37) | home 2.7 (3.6) | 89.1% | 98.8% | 0.879 |
| mn04-int8 | sins_8k | one-shot | 6/h | 82.1% | 91.5% | 4.3 (58) | home 4.3 (5.3) | 90.3% | 98.2% | 0.894 |
| mn04-int8 | sins_8k | one-shot | 12/h | 86.1% | 94.0% | 7.8 (106) | home 7.8 (9.2) | 91.8% | 97.2% | 0.913 |
| mn04-int8 | sins_8k | n-shots | 0.5/h | 72.1% | 82.9% | 1.3 (18) | home 1.3 (2.0) | 86.0% | 99.7% | 0.837 |
| mn04-int8 | sins_8k | n-shots | 1/h | 74.0% | 84.1% | 1.9 (26) | home 1.9 (2.7) | 86.9% | 99.6% | 0.849 |
| mn04-int8 | sins_8k | n-shots | 3/h | 79.6% | 89.3% | 2.5 (34) | home 2.5 (3.3) | 89.6% | 99.4% | 0.884 |
| mn04-int8 | sins_8k | n-shots | 6/h | 83.1% | 90.9% | 4.9 (67) | home 4.9 (6.0) | 91.0% | 98.7% | 0.902 |
| mn04-int8 | sins_8k | n-shots | 12/h | 87.2% | 94.2% | 8.4 (114) | home 8.4 (9.8) | 92.7% | 98.0% | 0.923 |
| mn04-int8 | sins_8k | fixed | 0.5/h | 66.5% | 77.5% | 0.9 (12) | home 0.9 (1.4) | 83.2% | 99.8% | 0.798 |
| mn04-int8 | sins_8k | fixed | 1/h | 72.2% | 83.3% | 1.3 (18) | home 1.3 (2.0) | 86.0% | 99.6% | 0.837 |
| mn04-int8 | sins_8k | fixed | 3/h | 77.5% | 86.3% | 2.7 (36) | home 2.7 (3.5) | 88.5% | 99.3% | 0.870 |
| mn04-int8 | sins_8k | fixed | 6/h | 81.4% | 88.7% | 4.6 (62) | home 4.6 (5.6) | 90.2% | 98.9% | 0.893 |
| mn04-int8 | sins_8k | fixed | 12/h | 85.4% | 91.8% | 7.1 (97) | home 7.1 (8.5) | 92.1% | 98.5% | 0.915 |

## Decision rules compared (system recall own / FA per hour on test)

| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |
|---|---|---|---|---|---|
| mn02 | asc_full | 0.5/h | 27.5% / 0.9 | 33.2% / 2.8 | 23.4% / 1.2 |
| mn02 | asc_full | 1/h | 27.5% / 0.9 | 33.2% / 2.8 | 23.4% / 1.2 |
| mn02 | asc_full | 3/h | 38.1% / 1.8 | 42.5% / 4.6 | 42.1% / 4.9 |
| mn02 | asc_full | 6/h | 47.6% / 7.4 | 49.3% / 11.1 | 46.7% / 10.5 |
| mn02 | asc_full | 12/h | 54.3% / 12.9 | 53.9% / 12.9 | 51.1% / 14.8 |
| mn02 | sins_8k | 0.5/h | 81.3% / 0.7 | 81.7% / 0.9 | 78.5% / 1.0 |
| mn02 | sins_8k | 1/h | 81.5% / 1.3 | 83.6% / 2.5 | 80.7% / 1.7 |
| mn02 | sins_8k | 3/h | 84.6% / 3.0 | 85.9% / 4.3 | 83.9% / 3.8 |
| mn02 | sins_8k | 6/h | 88.6% / 6.1 | 89.1% / 5.9 | 87.4% / 6.3 |
| mn02 | sins_8k | 12/h | 90.5% / 9.2 | 90.8% / 8.8 | 88.8% / 10.1 |
| mn02-int8 | asc_full | 0.5/h | 24.4% / 1.5 | 33.2% / 1.2 | 22.6% / 0.0 |
| mn02-int8 | asc_full | 1/h | 24.4% / 1.5 | 33.2% / 1.2 | 22.6% / 0.0 |
| mn02-int8 | asc_full | 3/h | 37.2% / 1.8 | 39.3% / 2.2 | 37.5% / 1.5 |
| mn02-int8 | asc_full | 6/h | 43.7% / 4.3 | 45.0% / 4.9 | 43.8% / 5.2 |
| mn02-int8 | asc_full | 12/h | 52.8% / 10.2 | 53.3% / 11.1 | 48.7% / 10.2 |
| mn02-int8 | sins_8k | 0.5/h | 77.4% / 0.5 | 79.8% / 0.8 | 76.8% / 0.5 |
| mn02-int8 | sins_8k | 1/h | 80.1% / 1.2 | 82.4% / 1.3 | 79.7% / 1.0 |
| mn02-int8 | sins_8k | 3/h | 85.3% / 2.9 | 85.5% / 3.1 | 83.2% / 2.0 |
| mn02-int8 | sins_8k | 6/h | 87.9% / 4.2 | 88.6% / 5.0 | 86.3% / 4.1 |
| mn02-int8 | sins_8k | 12/h | 90.1% / 8.8 | 90.5% / 7.8 | 88.6% / 7.2 |
| mn04 | asc_full | 0.5/h | 35.6% / 0.0 | 39.0% / 0.6 | 29.9% / 0.6 |
| mn04 | asc_full | 1/h | 35.6% / 0.0 | 39.0% / 0.6 | 29.9% / 0.6 |
| mn04 | asc_full | 3/h | 50.0% / 1.8 | 51.7% / 4.0 | 48.2% / 2.2 |
| mn04 | asc_full | 6/h | 55.5% / 4.3 | 55.2% / 5.5 | 51.2% / 4.0 |
| mn04 | asc_full | 12/h | 61.0% / 10.8 | 61.0% / 12.3 | 55.2% / 8.9 |
| mn04 | sins_8k | 0.5/h | 63.5% / 0.9 | 64.9% / 1.3 | 60.6% / 1.0 |
| mn04 | sins_8k | 1/h | 63.6% / 0.9 | 66.5% / 1.2 | 67.2% / 1.8 |
| mn04 | sins_8k | 3/h | 73.7% / 1.7 | 75.8% / 1.5 | 73.7% / 2.4 |
| mn04 | sins_8k | 6/h | 77.2% / 3.5 | 79.5% / 3.8 | 76.5% / 4.7 |
| mn04 | sins_8k | 12/h | 83.1% / 9.3 | 84.2% / 7.9 | 82.0% / 8.9 |
| mn04-int8 | asc_full | 0.5/h | 30.0% / 0.6 | 32.7% / 0.9 | 27.8% / 0.9 |
| mn04-int8 | asc_full | 1/h | 30.0% / 0.6 | 32.7% / 0.9 | 27.8% / 0.9 |
| mn04-int8 | asc_full | 3/h | 42.8% / 1.2 | 45.5% / 2.8 | 43.3% / 1.8 |
| mn04-int8 | asc_full | 6/h | 50.7% / 4.3 | 52.1% / 6.5 | 48.6% / 4.0 |
| mn04-int8 | asc_full | 12/h | 56.3% / 7.7 | 56.2% / 8.9 | 51.8% / 8.6 |
| mn04-int8 | sins_8k | 0.5/h | 70.8% / 0.8 | 72.1% / 1.3 | 66.5% / 0.9 |
| mn04-int8 | sins_8k | 1/h | 72.6% / 1.0 | 74.0% / 1.9 | 72.2% / 1.3 |
| mn04-int8 | sins_8k | 3/h | 79.1% / 2.7 | 79.6% / 2.5 | 77.5% / 2.7 |
| mn04-int8 | sins_8k | 6/h | 82.1% / 4.3 | 83.1% / 4.9 | 81.4% / 4.6 |
| mn04-int8 | sins_8k | 12/h | 86.1% / 7.8 | 87.2% / 8.4 | 85.4% / 7.1 |

## Per hazard at a system budget of 1/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 35.8% | 46.5% | 8.2% | 1.56 s | 0.31 (1) | - | fireworks 23%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | gunshot 17%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 33.0% | 33.7% | 7.9% | 1.51 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |
| scream | 1-of-1 | 273 | 25.6% | 30.8% | 4.8% | 1.86 s | 0.00 (0) | - | siren 8%, shout_yell 1% |
| alarm | 1-of-1 | 51 | 13.7% | 31.4% | 0.0% | 2.55 s | 0.00 (0) | Buzzer | siren 18% |
| baby_cry | 1-of-1 | 120 | 30.8% | 35.0% | 0.0% | 3.47 s | 0.00 (0) | - | scream 15%, shout_yell 1% |
| siren | 1-of-1 | 141 | 70.9% | 70.9% | 2.8% | 2.23 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 1.2% | 3.1% | 0.0% | 3.48 s | 0.00 (0) | - | fireworks 2%, gunshot 1% |
| fireworks | 1-of-1 | 210 | 49.0% | 50.5% | 11.0% | 1.97 s | 0.62 (2) | - | gunshot 7%, explosion 0%, fire 0% |
| dog_bark | 1-of-1 | 243 | 9.9% | 9.9% | 0.8% | 2.26 s | 0.00 (0) | - | - |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 35.0% | 44.0% | 0.0% | 2.73 s | 0.31 (1) | - | fireworks 23%, glass_break 1% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 11% |
| glass_break | 2-of-3 | 279 | 31.5% | 32.6% | 0.0% | 2.74 s | 0.31 (1) | - | gunshot 1%, fireworks 0% |
| scream | 2-of-3 | 273 | 28.2% | 32.6% | 0.0% | 2.80 s | 0.31 (1) | - | siren 5%, shout_yell 1% |
| alarm | 3-of-4 | 51 | 29.4% | 41.2% | 0.0% | 5.27 s | 0.00 (0) | Buzzer | siren 14% |
| baby_cry | 2-of-2 | 120 | 14.2% | 27.5% | 0.0% | 4.89 s | 0.00 (0) | - | scream 22%, shout_yell 1% |
| siren | 3-of-4 | 141 | 66.7% | 66.7% | 0.0% | 4.86 s | 0.62 (2) | - | alarm 11% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 3-of-4 | 255 | 4.7% | 7.5% | 0.0% | 6.20 s | 0.62 (2) | - | fireworks 2%, gunshot 1% |
| fireworks | 1-of-1 | 210 | 49.0% | 51.9% | 11.0% | 1.97 s | 0.62 (2) | - | gunshot 9%, fire 1%, explosion 0% |
| dog_bark | 3-of-4 | 243 | 58.0% | 58.0% | 0.0% | 4.48 s | 0.00 (0) | - | fire 0% |

### mn02, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 34.6% | 37.0% | 0.0% | 2.72 s | 0.31 (1) | - | fireworks 9%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | gunshot 11% |
| glass_break | 2-of-2 | 279 | 31.2% | 32.3% | 0.0% | 2.75 s | 0.31 (1) | - | gunshot 1% |
| scream | 2-of-2 | 273 | 28.2% | 33.0% | 0.0% | 2.80 s | 0.31 (1) | - | siren 5%, shout_yell 2% |
| alarm | 2-of-2 | 51 | 7.8% | 23.5% | 0.0% | 5.16 s | 0.00 (0) | Buzzer | siren 16% |
| baby_cry | 2-of-2 | 120 | 14.2% | 27.5% | 0.0% | 4.89 s | 0.00 (0) | - | scream 22% |
| siren | 2-of-2 | 141 | 63.1% | 63.1% | 0.0% | 3.53 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 1.6% | 2.7% | 0.0% | 5.22 s | 0.00 (0) | - | gunshot 1% |
| fireworks | 2-of-2 | 210 | 33.3% | 38.1% | 0.0% | 3.31 s | 0.31 (1) | - | gunshot 8%, fire 0% |
| dog_bark | 2-of-2 | 243 | 5.3% | 5.3% | 0.0% | 3.27 s | 0.00 (0) | - | - |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.4% | 98.4% | 23.0% | 1.42 s | 0.00 (0) | Cap gun | fireworks 96%, explosion 66%, glass_break 24% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 66.7% | 0.73 s | 0.00 (0) | - | fireworks 100%, gunshot 44%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 88.9% | 92.1% | 28.7% | 1.34 s | 0.00 (0) | - | fireworks 18%, gunshot 12%, explosion 5% |
| scream | 1-of-1 | 273 | 81.7% | 86.4% | 25.3% | 1.34 s | 0.15 (2) | - | baby_cry 25%, siren 25%, shout_yell 11% |
| alarm | 1-of-1 | 51 | 49.0% | 76.5% | 2.0% | 1.83 s | 0.00 (0) | Alarm, Buzzer | siren 39%, dog_bark 10%, fireworks 8% |
| baby_cry | 1-of-1 | 120 | 97.5% | 98.3% | 5.0% | 2.21 s | 0.07 (1) | - | scream 33%, dog_bark 5%, siren 2% |
| siren | 1-of-1 | 141 | 98.6% | 98.6% | 12.8% | 1.87 s | 0.52 (7) | - | alarm 20%, dog_bark 6%, scream 4% |
| shout_yell | 1-of-1 | 69 | 0.0% | 20.3% | 0.0% | nan s | 0.07 (1) | - | baby_cry 10%, scream 3%, fireworks 3% |
| fire | 1-of-1 | 255 | 65.1% | 85.9% | 2.7% | 2.29 s | 0.22 (3) | - | fireworks 65%, explosion 47%, gunshot 8% |
| fireworks | 1-of-1 | 210 | 99.5% | 99.5% | 41.4% | 1.13 s | 0.29 (4) | - | explosion 85%, gunshot 23%, fire 20% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.7% | 21.8% | 1.48 s | 0.07 (1) | - | explosion 1%, scream 1%, siren 1% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 73.3% | 97.9% | 0.0% | 2.57 s | 0.00 (0) | Cap gun | fireworks 96%, explosion 66%, glass_break 24% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 66.7% | 0.73 s | 0.00 (0) | - | fireworks 100%, gunshot 50%, glass_break 17% |
| glass_break | 1-of-1 | 279 | 88.9% | 91.8% | 28.7% | 1.34 s | 0.00 (0) | - | fireworks 18%, gunshot 11%, explosion 5% |
| scream | 1-of-1 | 273 | 81.7% | 85.0% | 25.3% | 1.34 s | 0.15 (2) | - | siren 25%, baby_cry 21%, shout_yell 18% |
| alarm | 3-of-4 | 51 | 72.5% | 84.3% | 0.0% | 4.83 s | 0.81 (11) | Alarm, Buzzer | siren 39%, dog_bark 10%, fireworks 8% |
| baby_cry | 2-of-2 | 120 | 98.3% | 99.2% | 0.0% | 3.43 s | 0.07 (1) | - | scream 33%, dog_bark 5%, siren 2% |
| siren | 1-of-1 | 141 | 98.6% | 98.6% | 12.8% | 1.87 s | 0.52 (7) | - | alarm 43%, dog_bark 6%, scream 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 18.8% | 0.0% | 2.85 s | 0.29 (4) | - | baby_cry 9%, scream 3%, fireworks 3% |
| fire | 2-of-3 | 255 | 74.5% | 90.2% | 0.0% | 3.45 s | 0.52 (7) | - | fireworks 65%, explosion 47%, gunshot 9% |
| fireworks | 1-of-1 | 210 | 99.5% | 99.5% | 41.4% | 1.13 s | 0.29 (4) | - | explosion 85%, fire 35%, gunshot 32% |
| dog_bark | 1-of-1 | 243 | 94.2% | 94.7% | 21.8% | 1.48 s | 0.07 (1) | - | explosion 1%, scream 1%, siren 1% |

### mn02, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 73.3% | 96.7% | 0.0% | 2.57 s | 0.00 (0) | Cap gun | fireworks 93%, explosion 66%, glass_break 17% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 2.23 s | 0.07 (1) | - | fireworks 78%, gunshot 50%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 78.9% | 82.1% | 0.0% | 2.53 s | 0.00 (0) | - | gunshot 11%, fireworks 9%, explosion 4% |
| scream | 2-of-2 | 273 | 76.2% | 82.1% | 0.0% | 2.61 s | 0.07 (1) | - | siren 22%, baby_cry 21%, shout_yell 18% |
| alarm | 2-of-2 | 51 | 47.1% | 74.5% | 0.0% | 3.36 s | 0.22 (3) | Alarm, Buzzer | siren 45%, fireworks 10%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 98.3% | 98.3% | 0.0% | 3.43 s | 0.07 (1) | - | scream 30%, dog_bark 6%, siren 1% |
| siren | 2-of-2 | 141 | 97.9% | 97.9% | 0.0% | 3.24 s | 0.22 (3) | - | alarm 17%, dog_bark 4%, fireworks 3% |
| shout_yell | 2-of-2 | 69 | 1.4% | 14.5% | 0.0% | 2.85 s | 0.29 (4) | - | scream 9%, baby_cry 9% |
| fire | 2-of-2 | 255 | 73.3% | 88.6% | 0.0% | 3.44 s | 0.52 (7) | - | fireworks 58%, explosion 49%, gunshot 9% |
| fireworks | 2-of-2 | 210 | 99.0% | 99.5% | 0.0% | 2.59 s | 0.15 (2) | - | explosion 86%, fire 34%, gunshot 32% |
| dog_bark | 2-of-2 | 243 | 96.3% | 96.3% | 0.0% | 2.79 s | 0.15 (2) | - | explosion 0%, fireworks 0% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 41.2% | 49.8% | 10.7% | 1.57 s | 0.00 (0) | - | fireworks 13%, glass_break 2%, fire 0% |
| explosion | 1-of-1 | 18 | 0.0% | 38.9% | 0.0% | nan s | 0.00 (0) | - | gunshot 22%, glass_break 11%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 63.4% | 64.9% | 20.1% | 1.39 s | 0.00 (0) | - | gunshot 4%, fireworks 0% |
| scream | 1-of-1 | 273 | 33.3% | 34.4% | 4.4% | 1.78 s | 0.00 (0) | - | shout_yell 3%, baby_cry 3% |
| alarm | 1-of-1 | 51 | 15.7% | 25.5% | 0.0% | 2.27 s | 0.00 (0) | - | siren 12% |
| baby_cry | 1-of-1 | 120 | 66.7% | 70.0% | 0.8% | 2.93 s | 0.00 (0) | - | scream 14% |
| siren | 1-of-1 | 141 | 65.2% | 66.0% | 0.7% | 2.92 s | 0.00 (0) | - | alarm 5% |
| shout_yell | 1-of-1 | 69 | 4.3% | 7.2% | 0.0% | 3.55 s | 0.00 (0) | - | scream 3%, dog_bark 1% |
| fire | 1-of-1 | 255 | 5.1% | 9.0% | 0.0% | 3.18 s | 0.00 (0) | - | gunshot 2%, glass_break 2%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 41.4% | 44.3% | 9.0% | 1.88 s | 0.00 (0) | - | gunshot 5%, glass_break 1%, explosion 0% |
| dog_bark | 1-of-1 | 243 | 10.7% | 10.7% | 1.6% | 2.06 s | 0.00 (0) | - | - |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 41.2% | 53.9% | 10.7% | 1.57 s | 0.00 (0) | - | fireworks 25%, glass_break 2%, fire 0% |
| explosion | 2-of-2 | 18 | 11.1% | 44.4% | 0.0% | 2.59 s | 0.00 (0) | - | gunshot 22%, fireworks 17%, glass_break 11% |
| glass_break | 1-of-1 | 279 | 63.4% | 65.2% | 20.1% | 1.39 s | 0.00 (0) | - | gunshot 4%, fireworks 0% |
| scream | 1-of-1 | 273 | 33.3% | 34.1% | 4.4% | 1.78 s | 0.00 (0) | - | shout_yell 3% |
| alarm | 2-of-2 | 51 | 21.6% | 31.4% | 0.0% | 3.78 s | 0.00 (0) | - | siren 12% |
| baby_cry | 2-of-2 | 120 | 49.2% | 54.2% | 0.0% | 3.97 s | 0.00 (0) | - | scream 14% |
| siren | 3-of-4 | 141 | 63.8% | 64.5% | 0.0% | 4.86 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 1-of-1 | 69 | 4.3% | 5.8% | 0.0% | 3.55 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.1% | 8.2% | 0.0% | 3.18 s | 0.00 (0) | - | gunshot 2%, glass_break 2%, fireworks 1% |
| fireworks | 2-of-2 | 210 | 48.1% | 49.5% | 0.0% | 3.03 s | 0.62 (2) | - | gunshot 5%, glass_break 1%, explosion 0% |
| dog_bark | 3-of-4 | 243 | 39.1% | 39.1% | 0.0% | 4.60 s | 0.00 (0) | - | - |

### mn04, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 34.6% | 47.3% | 0.0% | 2.70 s | 0.00 (0) | - | fireworks 25%, glass_break 1% |
| explosion | 2-of-2 | 18 | 11.1% | 38.9% | 0.0% | 2.59 s | 0.00 (0) | - | fireworks 17%, gunshot 11%, glass_break 6% |
| glass_break | 2-of-2 | 279 | 49.1% | 49.8% | 0.0% | 2.63 s | 0.00 (0) | - | gunshot 2%, fireworks 0% |
| scream | 2-of-2 | 273 | 20.5% | 21.2% | 0.0% | 2.82 s | 0.00 (0) | - | shout_yell 2% |
| alarm | 2-of-2 | 51 | 21.6% | 31.4% | 0.0% | 3.78 s | 0.00 (0) | - | siren 10% |
| baby_cry | 2-of-2 | 120 | 49.2% | 51.7% | 0.0% | 3.97 s | 0.00 (0) | - | scream 4% |
| siren | 2-of-2 | 141 | 70.2% | 70.9% | 0.0% | 3.51 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 1.4% | 2.9% | 0.0% | 6.85 s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 1.6% | 3.5% | 0.0% | 4.56 s | 0.00 (0) | - | fireworks 1%, gunshot 1%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 48.1% | 48.6% | 0.0% | 3.03 s | 0.62 (2) | - | gunshot 2%, explosion 0%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 5.8% | 5.8% | 0.0% | 3.09 s | 0.00 (0) | - | - |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 12.8% | 69.1% | 3.7% | 1.54 s | 0.00 (0) | - | fireworks 55%, explosion 26%, glass_break 2% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.00 (0) | - | fireworks 44% |
| glass_break | 1-of-1 | 279 | 62.4% | 65.2% | 9.0% | 1.87 s | 0.00 (0) | Glass, Chink, clink | fireworks 4%, explosion 2%, fire 1% |
| scream | 1-of-1 | 273 | 71.4% | 74.0% | 17.6% | 1.47 s | 0.00 (0) | - | shout_yell 21%, baby_cry 1%, alarm 1% |
| alarm | 1-of-1 | 51 | 80.4% | 84.3% | 2.0% | 2.35 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 1-of-1 | 120 | 69.2% | 70.0% | 0.0% | 3.19 s | 0.00 (0) | - | scream 15% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 7.8% | 2.24 s | 0.22 (3) | - | alarm 21%, scream 1%, fire 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 10.1% | 0.0% | 4.80 s | 0.15 (2) | - | scream 3%, baby_cry 3%, dog_bark 1% |
| fire | 1-of-1 | 255 | 39.2% | 65.5% | 0.0% | 3.06 s | 0.44 (6) | - | explosion 33%, fireworks 22%, siren 1% |
| fireworks | 1-of-1 | 210 | 95.7% | 96.2% | 33.3% | 1.25 s | 0.00 (0) | - | explosion 45%, fire 5%, gunshot 1% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 21.4% | 1.49 s | 0.07 (1) | - | explosion 0%, scream 0%, shout_yell 0% |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 32.9% | 75.3% | 0.0% | 2.85 s | 0.00 (0) | - | fireworks 55%, explosion 26%, glass_break 1% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.00 (0) | - | fireworks 44% |
| glass_break | 2-of-2 | 279 | 59.9% | 63.4% | 0.0% | 2.74 s | 0.66 (9) | Glass, Chink, clink | fireworks 4%, explosion 2%, gunshot 1% |
| scream | 2-of-3 | 273 | 73.3% | 75.5% | 0.0% | 2.68 s | 0.00 (0) | - | shout_yell 21%, baby_cry 6%, siren 1% |
| alarm | 3-of-4 | 51 | 92.2% | 94.1% | 0.0% | 5.07 s | 0.00 (0) | Alarm | siren 24% |
| baby_cry | 2-of-2 | 120 | 81.7% | 81.7% | 0.0% | 3.74 s | 0.00 (0) | - | scream 12% |
| siren | 2-of-2 | 141 | 92.9% | 92.9% | 0.0% | 3.35 s | 0.15 (2) | - | alarm 33% |
| shout_yell | 1-of-1 | 69 | 2.9% | 11.6% | 0.0% | 4.80 s | 0.15 (2) | - | scream 6%, baby_cry 3%, dog_bark 1% |
| fire | 3-of-4 | 255 | 33.3% | 62.4% | 0.0% | 5.30 s | 0.15 (2) | - | explosion 33%, fireworks 22%, siren 1% |
| fireworks | 1-of-1 | 210 | 95.7% | 97.1% | 33.3% | 1.25 s | 0.00 (0) | - | explosion 45%, gunshot 4%, fire 1% |
| dog_bark | 1-of-1 | 243 | 96.7% | 96.7% | 21.4% | 1.49 s | 0.07 (1) | - | explosion 0%, shout_yell 0% |

### mn04, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 32.9% | 76.1% | 0.0% | 2.85 s | 0.00 (0) | - | fireworks 53%, explosion 28%, glass_break 1% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 2.26 s | 0.29 (4) | - | fireworks 33% |
| glass_break | 2-of-2 | 279 | 59.9% | 62.4% | 0.0% | 2.74 s | 0.66 (9) | Glass, Chink, clink | fireworks 2%, explosion 1%, gunshot 1% |
| scream | 2-of-2 | 273 | 72.5% | 75.1% | 0.0% | 2.67 s | 0.00 (0) | - | shout_yell 13%, baby_cry 6%, alarm 2% |
| alarm | 2-of-2 | 51 | 84.3% | 92.2% | 0.0% | 3.74 s | 0.00 (0) | Alarm | siren 24%, explosion 2%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 81.7% | 81.7% | 0.0% | 3.74 s | 0.00 (0) | - | scream 12% |
| siren | 2-of-2 | 141 | 92.9% | 93.6% | 0.0% | 3.35 s | 0.15 (2) | - | alarm 18%, explosion 1%, fire 1% |
| shout_yell | 2-of-2 | 69 | 2.9% | 11.6% | 0.0% | 6.85 s | 0.15 (2) | - | scream 6%, baby_cry 3% |
| fire | 2-of-2 | 255 | 41.6% | 62.0% | 0.0% | 3.90 s | 0.37 (5) | - | explosion 29%, fireworks 13%, siren 1% |
| fireworks | 2-of-2 | 210 | 94.8% | 95.2% | 0.0% | 2.66 s | 0.15 (2) | - | explosion 59%, fire 4%, gunshot 4% |
| dog_bark | 2-of-2 | 243 | 97.1% | 97.1% | 0.0% | 2.85 s | 0.07 (1) | - | - |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 50.2% | 11.5% | 1.55 s | 0.62 (2) | - | fireworks 21%, glass_break 2%, explosion 1% |
| explosion | 1-of-1 | 18 | 5.6% | 16.7% | 0.0% | 1.96 s | 0.00 (0) | - | gunshot 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 28.7% | 30.5% | 5.0% | 1.64 s | 0.31 (1) | - | gunshot 3%, fireworks 0% |
| scream | 1-of-1 | 273 | 22.3% | 24.5% | 3.7% | 1.91 s | 0.00 (0) | - | siren 2%, shout_yell 1%, baby_cry 0% |
| alarm | 1-of-1 | 51 | 3.9% | 11.8% | 0.0% | 2.11 s | 0.00 (0) | - | siren 8% |
| baby_cry | 1-of-1 | 120 | 25.0% | 33.3% | 0.0% | 3.31 s | 0.00 (0) | - | scream 18%, shout_yell 1% |
| siren | 1-of-1 | 141 | 50.4% | 50.4% | 0.0% | 3.23 s | 0.00 (0) | - | alarm 1% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 1%, baby_cry 1% |
| fire | 1-of-1 | 255 | 3.9% | 6.7% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 2%, fireworks 1% |
| fireworks | 1-of-1 | 210 | 41.0% | 48.1% | 11.0% | 1.70 s | 0.62 (2) | - | gunshot 15%, explosion 2%, glass_break 0% |
| dog_bark | 1-of-1 | 243 | 7.4% | 8.2% | 0.0% | 2.22 s | 0.00 (0) | - | gunshot 1%, fireworks 0% |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 43.6% | 51.0% | 11.5% | 1.55 s | 0.62 (2) | - | fireworks 26%, explosion 1%, glass_break 1% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 2.78 s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 35.5% | 37.3% | 0.0% | 2.75 s | 0.00 (0) | - | gunshot 3% |
| scream | 2-of-3 | 273 | 24.9% | 28.2% | 0.0% | 2.84 s | 0.00 (0) | - | siren 4%, shout_yell 1%, baby_cry 0% |
| alarm | 3-of-4 | 51 | 21.6% | 35.3% | 0.0% | 5.26 s | 0.00 (0) | - | siren 12%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 20.0% | 30.0% | 0.0% | 4.81 s | 0.00 (0) | - | scream 17%, shout_yell 1% |
| siren | 3-of-4 | 141 | 63.1% | 63.1% | 0.0% | 4.92 s | 0.62 (2) | - | alarm 8% |
| shout_yell | 1-of-1 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 3.9% | 6.3% | 0.0% | 5.11 s | 0.00 (0) | - | gunshot 2%, fireworks 1% |
| fireworks | 2-of-3 | 210 | 48.6% | 53.8% | 0.0% | 3.17 s | 0.00 (0) | - | gunshot 15%, explosion 1%, glass_break 1% |
| dog_bark | 3-of-4 | 243 | 49.8% | 50.2% | 0.0% | 4.54 s | 0.00 (0) | - | gunshot 1% |

### mn02-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 28.8% | 38.3% | 0.0% | 2.77 s | 0.00 (0) | - | fireworks 22%, explosion 1%, glass_break 1% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 2.78 s | 0.00 (0) | - | gunshot 11%, glass_break 6%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 35.5% | 35.8% | 0.0% | 2.75 s | 0.00 (0) | - | gunshot 0% |
| scream | 2-of-2 | 273 | 24.5% | 25.6% | 0.0% | 2.84 s | 0.00 (0) | - | shout_yell 2%, siren 1%, baby_cry 0% |
| alarm | 2-of-2 | 51 | 2.0% | 9.8% | 0.0% | 3.46 s | 0.00 (0) | - | siren 8% |
| baby_cry | 2-of-2 | 120 | 20.0% | 30.0% | 0.0% | 4.81 s | 0.00 (0) | - | scream 16%, shout_yell 1% |
| siren | 2-of-2 | 141 | 39.7% | 39.7% | 0.0% | 4.26 s | 0.00 (0) | - | - |
| shout_yell | 2-of-2 | 69 | 0.0% | 2.9% | 0.0% | nan s | 0.00 (0) | - | scream 3% |
| fire | 2-of-2 | 255 | 0.8% | 2.7% | 0.0% | 6.34 s | 0.00 (0) | - | fireworks 1%, gunshot 1% |
| fireworks | 2-of-2 | 210 | 47.6% | 50.0% | 0.0% | 3.14 s | 0.00 (0) | - | gunshot 7%, explosion 1%, glass_break 1% |
| dog_bark | 2-of-2 | 243 | 4.1% | 4.1% | 0.0% | 3.09 s | 0.00 (0) | - | - |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 66.3% | 93.0% | 22.2% | 1.42 s | 0.00 (0) | - | fireworks 80%, explosion 46%, glass_break 37% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.07 (1) | - | fireworks 56%, gunshot 44%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 90.7% | 91.8% | 32.3% | 1.26 s | 0.00 (0) | - | gunshot 7%, fireworks 6%, alarm 3% |
| scream | 1-of-1 | 273 | 88.6% | 91.2% | 28.6% | 1.30 s | 0.15 (2) | - | baby_cry 28%, shout_yell 21%, siren 20% |
| alarm | 1-of-1 | 51 | 60.8% | 84.3% | 3.9% | 2.01 s | 0.66 (9) | Alarm, Buzzer, Beep, bleep | siren 33%, dog_bark 12%, fireworks 2% |
| baby_cry | 1-of-1 | 120 | 96.7% | 97.5% | 7.5% | 2.05 s | 0.00 (0) | - | scream 39%, dog_bark 9%, siren 2% |
| siren | 1-of-1 | 141 | 97.9% | 97.9% | 11.3% | 2.03 s | 0.22 (3) | - | alarm 27%, scream 9%, dog_bark 8% |
| shout_yell | 1-of-1 | 69 | 1.4% | 18.8% | 0.0% | 1.35 s | 0.00 (0) | - | scream 12%, baby_cry 12%, dog_bark 4% |
| fire | 1-of-1 | 255 | 49.4% | 66.7% | 1.6% | 2.69 s | 0.00 (0) | - | explosion 22%, fireworks 19%, gunshot 7% |
| fireworks | 1-of-1 | 210 | 97.1% | 97.6% | 33.3% | 1.29 s | 0.00 (0) | - | explosion 58%, gunshot 24%, glass_break 23% |
| dog_bark | 1-of-1 | 243 | 95.9% | 96.3% | 24.7% | 1.44 s | 0.07 (1) | - | siren 2%, scream 1%, alarm 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 69.5% | 96.7% | 0.0% | 2.51 s | 0.00 (0) | - | fireworks 88%, explosion 46%, glass_break 37% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 55.6% | 0.83 s | 0.07 (1) | - | fireworks 67%, gunshot 44%, glass_break 28% |
| glass_break | 1-of-1 | 279 | 90.7% | 92.8% | 32.3% | 1.26 s | 0.00 (0) | - | gunshot 7%, fireworks 7%, fire 3% |
| scream | 1-of-1 | 273 | 88.6% | 91.6% | 28.6% | 1.30 s | 0.15 (2) | - | shout_yell 32%, baby_cry 27%, siren 15% |
| alarm | 1-of-1 | 51 | 60.8% | 84.3% | 3.9% | 2.01 s | 0.66 (9) | Alarm, Buzzer, Beep, bleep | siren 39%, dog_bark 12%, fireworks 4% |
| baby_cry | 2-of-2 | 120 | 96.7% | 97.5% | 0.0% | 3.28 s | 0.00 (0) | - | scream 39%, dog_bark 9%, alarm 1% |
| siren | 2-of-3 | 141 | 95.0% | 95.0% | 0.0% | 3.38 s | 0.07 (1) | - | alarm 27%, scream 9%, dog_bark 8% |
| shout_yell | 2-of-3 | 69 | 2.9% | 17.4% | 0.0% | 3.01 s | 0.15 (2) | - | scream 12%, baby_cry 10%, dog_bark 4% |
| fire | 2-of-3 | 255 | 64.7% | 76.5% | 0.0% | 3.54 s | 0.29 (4) | - | fireworks 25%, explosion 22%, gunshot 7% |
| fireworks | 2-of-3 | 210 | 97.6% | 98.6% | 0.0% | 2.59 s | 0.00 (0) | - | explosion 58%, fire 37%, gunshot 30% |
| dog_bark | 1-of-1 | 243 | 95.9% | 96.3% | 24.7% | 1.44 s | 0.07 (1) | - | scream 1%, alarm 0%, siren 0% |

### mn02-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 69.1% | 94.2% | 0.0% | 2.51 s | 0.00 (0) | - | fireworks 86%, explosion 41%, glass_break 21% |
| explosion | 2-of-2 | 18 | 94.4% | 94.4% | 0.0% | 2.23 s | 0.00 (0) | - | fireworks 61%, gunshot 44%, glass_break 17% |
| glass_break | 2-of-2 | 279 | 77.1% | 79.2% | 0.0% | 2.52 s | 0.00 (0) | - | fireworks 7%, gunshot 6%, fire 3% |
| scream | 2-of-2 | 273 | 85.7% | 89.0% | 0.0% | 2.62 s | 0.15 (2) | - | shout_yell 31%, baby_cry 27%, siren 14% |
| alarm | 2-of-2 | 51 | 52.9% | 78.4% | 0.0% | 3.33 s | 0.22 (3) | Alarm, Buzzer, Beep, bleep | siren 39%, dog_bark 10%, fireworks 4% |
| baby_cry | 2-of-2 | 120 | 96.7% | 99.2% | 0.0% | 3.28 s | 0.00 (0) | - | scream 42%, dog_bark 10%, siren 1% |
| siren | 2-of-2 | 141 | 95.0% | 95.7% | 0.0% | 3.38 s | 0.07 (1) | - | alarm 20%, dog_bark 9%, scream 3% |
| shout_yell | 2-of-2 | 69 | 2.9% | 15.9% | 0.0% | 3.01 s | 0.15 (2) | - | baby_cry 10%, scream 7% |
| fire | 2-of-2 | 255 | 62.7% | 72.2% | 0.0% | 3.50 s | 0.29 (4) | - | fireworks 24%, explosion 17%, gunshot 7% |
| fireworks | 2-of-2 | 210 | 97.6% | 98.1% | 0.0% | 2.59 s | 0.00 (0) | - | explosion 50%, fire 35%, gunshot 29% |
| dog_bark | 2-of-2 | 243 | 97.5% | 97.5% | 0.0% | 2.79 s | 0.22 (3) | - | scream 0%, siren 0% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 40.3% | 48.6% | 13.2% | 1.50 s | 0.31 (1) | - | fireworks 18%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 27.8% | 0.0% | nan s | 0.00 (0) | - | gunshot 22%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 51.6% | 53.8% | 15.8% | 1.42 s | 0.00 (0) | - | gunshot 4%, explosion 0% |
| scream | 1-of-1 | 273 | 32.2% | 33.0% | 4.0% | 1.85 s | 0.00 (0) | - | shout_yell 5%, baby_cry 1% |
| alarm | 1-of-1 | 51 | 9.8% | 13.7% | 0.0% | 5.28 s | 0.00 (0) | - | siren 4% |
| baby_cry | 1-of-1 | 120 | 52.5% | 55.8% | 0.0% | 3.17 s | 0.00 (0) | - | scream 12% |
| siren | 1-of-1 | 141 | 43.3% | 44.7% | 0.0% | 3.15 s | 0.00 (0) | - | alarm 1%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 4.3% | 0.0% | 5.20 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.1% | 7.5% | 0.0% | 3.60 s | 0.31 (1) | - | gunshot 1%, fireworks 1%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 35.7% | 38.1% | 8.1% | 1.86 s | 0.00 (0) | - | gunshot 5%, glass_break 1%, explosion 1% |
| dog_bark | 1-of-1 | 243 | 8.6% | 9.1% | 0.8% | 2.25 s | 0.00 (0) | - | scream 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-3 | 243 | 41.6% | 47.7% | 0.0% | 2.45 s | 0.31 (1) | - | fireworks 18%, glass_break 2% |
| explosion | 1-of-1 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 51.6% | 53.0% | 15.8% | 1.42 s | 0.00 (0) | - | gunshot 3%, explosion 0%, siren 0% |
| scream | 1-of-1 | 273 | 32.2% | 34.4% | 4.0% | 1.85 s | 0.00 (0) | - | shout_yell 5%, siren 1%, baby_cry 0% |
| alarm | 2-of-2 | 51 | 27.5% | 45.1% | 0.0% | 3.79 s | 0.00 (0) | - | siren 18% |
| baby_cry | 2-of-2 | 120 | 53.3% | 56.7% | 0.0% | 3.89 s | 0.00 (0) | - | scream 12% |
| siren | 3-of-4 | 141 | 70.9% | 70.9% | 0.0% | 4.78 s | 0.31 (1) | - | alarm 4%, dog_bark 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 4.3% | 0.0% | 5.20 s | 0.00 (0) | - | scream 3% |
| fire | 1-of-1 | 255 | 5.1% | 6.7% | 0.0% | 3.60 s | 0.31 (1) | - | fireworks 1%, gunshot 0%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 35.7% | 38.6% | 8.1% | 1.86 s | 0.00 (0) | - | gunshot 6%, glass_break 1%, explosion 1% |
| dog_bark | 1-of-1 | 243 | 8.6% | 9.1% | 0.8% | 2.25 s | 0.00 (0) | - | scream 0% |

### mn04-int8, asc_full, fixed (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 41.6% | 46.5% | 0.0% | 2.45 s | 0.31 (1) | - | fireworks 21%, glass_break 1% |
| explosion | 2-of-2 | 18 | 0.0% | 27.8% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, glass_break 11%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 48.0% | 48.7% | 0.0% | 2.50 s | 0.00 (0) | - | gunshot 3% |
| scream | 2-of-2 | 273 | 15.8% | 16.5% | 0.0% | 2.83 s | 0.00 (0) | - | shout_yell 1%, baby_cry 0% |
| alarm | 2-of-2 | 51 | 27.5% | 31.4% | 0.0% | 3.79 s | 0.00 (0) | - | siren 4% |
| baby_cry | 2-of-2 | 120 | 53.3% | 53.3% | 0.0% | 3.89 s | 0.00 (0) | - | scream 1% |
| siren | 2-of-2 | 141 | 51.8% | 53.9% | 0.0% | 3.82 s | 0.00 (0) | - | alarm 4% |
| shout_yell | 2-of-2 | 69 | 0.0% | 1.4% | 0.0% | nan s | 0.00 (0) | - | scream 1% |
| fire | 2-of-2 | 255 | 3.1% | 4.7% | 0.0% | 5.64 s | 0.62 (2) | - | fireworks 1%, gunshot 0%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 39.0% | 40.5% | 0.0% | 2.98 s | 0.00 (0) | - | gunshot 5%, glass_break 0% |
| dog_bark | 2-of-2 | 243 | 3.7% | 3.7% | 0.0% | 3.64 s | 0.00 (0) | - | - |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 45.7% | 87.7% | 11.5% | 1.60 s | 0.00 (0) | - | fireworks 67%, explosion 41%, glass_break 12% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 61.1% | 0.76 s | 0.22 (3) | - | fireworks 39%, glass_break 22%, gunshot 11% |
| glass_break | 1-of-1 | 279 | 79.9% | 83.5% | 16.8% | 1.61 s | 0.00 (0) | - | gunshot 5%, fireworks 5%, explosion 3% |
| scream | 1-of-1 | 273 | 70.3% | 74.4% | 15.8% | 1.55 s | 0.00 (0) | - | shout_yell 25%, alarm 2%, baby_cry 2% |
| alarm | 1-of-1 | 51 | 90.2% | 94.1% | 3.9% | 2.18 s | 0.00 (0) | Alarm | siren 24%, dog_bark 4% |
| baby_cry | 1-of-1 | 120 | 65.8% | 67.5% | 0.0% | 3.39 s | 0.00 (0) | - | scream 14%, dog_bark 1% |
| siren | 1-of-1 | 141 | 92.2% | 92.9% | 5.7% | 2.40 s | 0.07 (1) | - | alarm 25%, explosion 3%, scream 1% |
| shout_yell | 1-of-1 | 69 | 7.2% | 10.1% | 0.0% | 3.24 s | 0.07 (1) | - | dog_bark 4%, scream 1% |
| fire | 1-of-1 | 255 | 53.3% | 76.5% | 0.4% | 2.56 s | 0.52 (7) | - | explosion 42%, fireworks 17%, glass_break 4% |
| fireworks | 1-of-1 | 210 | 96.7% | 97.1% | 35.2% | 1.23 s | 0.00 (0) | - | explosion 59%, fire 14%, gunshot 6% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 20.6% | 1.50 s | 0.15 (2) | - | explosion 1%, scream 0%, alarm 0% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 45.7% | 88.5% | 11.5% | 1.60 s | 0.00 (0) | - | fireworks 67%, explosion 41%, glass_break 17% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 61.1% | 0.76 s | 0.22 (3) | - | fireworks 39%, glass_break 28%, gunshot 11% |
| glass_break | 2-of-2 | 279 | 78.5% | 82.4% | 0.0% | 2.58 s | 0.15 (2) | - | gunshot 5%, fireworks 5%, explosion 3% |
| scream | 2-of-3 | 273 | 74.4% | 77.3% | 0.0% | 2.67 s | 0.07 (1) | - | shout_yell 40%, baby_cry 5%, alarm 2% |
| alarm | 3-of-4 | 51 | 90.2% | 94.1% | 0.0% | 5.09 s | 0.00 (0) | Alarm | siren 33%, dog_bark 4% |
| baby_cry | 2-of-2 | 120 | 76.7% | 77.5% | 0.0% | 3.76 s | 0.00 (0) | - | scream 19%, shout_yell 2%, dog_bark 1% |
| siren | 3-of-4 | 141 | 92.9% | 92.9% | 0.0% | 4.72 s | 0.37 (5) | - | alarm 37%, explosion 3%, scream 1% |
| shout_yell | 2-of-3 | 69 | 15.9% | 26.1% | 0.0% | 3.79 s | 0.44 (6) | - | scream 9%, dog_bark 4%, baby_cry 3% |
| fire | 1-of-1 | 255 | 53.3% | 76.5% | 0.4% | 2.56 s | 0.52 (7) | - | explosion 42%, fireworks 17%, gunshot 2% |
| fireworks | 1-of-1 | 210 | 96.7% | 97.1% | 35.2% | 1.23 s | 0.00 (0) | - | explosion 59%, fire 14%, glass_break 6% |
| dog_bark | 1-of-1 | 243 | 97.5% | 97.5% | 20.6% | 1.50 s | 0.15 (2) | - | explosion 1%, siren 1%, scream 0% |

### mn04-int8, sins_8k, fixed (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 39.1% | 88.9% | 0.0% | 2.71 s | 0.00 (0) | - | fireworks 77%, explosion 28%, glass_break 17% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 0.0% | 2.26 s | 0.07 (1) | - | fireworks 72%, glass_break 28% |
| glass_break | 2-of-2 | 279 | 78.5% | 79.9% | 0.0% | 2.58 s | 0.15 (2) | - | fireworks 4%, gunshot 1%, explosion 1% |
| scream | 2-of-2 | 273 | 73.6% | 78.4% | 0.0% | 2.67 s | 0.07 (1) | - | shout_yell 39%, baby_cry 5%, siren 5% |
| alarm | 2-of-2 | 51 | 80.4% | 88.2% | 0.0% | 3.54 s | 0.00 (0) | Alarm | siren 25%, dog_bark 2% |
| baby_cry | 2-of-2 | 120 | 76.7% | 77.5% | 0.0% | 3.76 s | 0.00 (0) | - | scream 19%, shout_yell 2%, dog_bark 1% |
| siren | 2-of-2 | 141 | 96.5% | 96.5% | 0.0% | 3.48 s | 0.15 (2) | - | alarm 19%, explosion 1%, scream 1% |
| shout_yell | 2-of-2 | 69 | 15.9% | 26.1% | 0.0% | 3.79 s | 0.29 (4) | - | scream 9%, baby_cry 3%, dog_bark 1% |
| fire | 2-of-2 | 255 | 47.1% | 71.0% | 0.0% | 3.79 s | 0.37 (5) | - | explosion 28%, fireworks 28%, glass_break 2% |
| fireworks | 2-of-2 | 210 | 98.1% | 98.1% | 0.0% | 2.61 s | 0.07 (1) | - | explosion 53%, fire 13%, glass_break 6% |
| dog_bark | 2-of-2 | 243 | 96.3% | 96.3% | 0.0% | 2.87 s | 0.15 (2) | - | scream 0% |

