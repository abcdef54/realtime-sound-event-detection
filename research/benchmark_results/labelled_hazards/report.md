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
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept.
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | one-shot | 3/h | 15.7% | 18.8% | 2.8 (9) | park 13.8 (35.8) | 57.4% | 94.9% | 0.270 |
| mn02 | asc_full | one-shot | 6/h | 25.3% | 31.1% | 9.2 (30) | tram 36.9 (66.6) | 61.8% | 93.8% | 0.399 |
| mn02 | asc_full | one-shot | 12/h | 32.0% | 38.9% | 14.2 (46) | tram 41.5 (72.5) | 64.6% | 91.9% | 0.475 |
| mn02 | asc_full | n-shots | 3/h | 23.3% | 27.8% | 4.0 (13) | city_center 18.5 (42.2) | 61.2% | 96.5% | 0.375 |
| mn02 | asc_full | n-shots | 6/h | 28.7% | 33.8% | 6.2 (20) | metro_station 18.5 (42.2) | 63.6% | 95.0% | 0.441 |
| mn02 | asc_full | n-shots | 12/h | 34.9% | 42.3% | 14.2 (46) | city_center 46.2 (78.3) | 65.9% | 91.8% | 0.506 |
| mn02 | asc_8k | one-shot | 3/h | 14.0% | 16.2% | 1.8 (6) | metro_station 9.2 (29.1) | 56.8% | 97.1% | 0.244 |
| mn02 | asc_8k | one-shot | 6/h | 24.4% | 29.2% | 4.9 (16) | park 23.1 (48.5) | 61.6% | 95.5% | 0.389 |
| mn02 | asc_8k | one-shot | 12/h | 29.6% | 35.8% | 12.3 (40) | park 41.5 (72.5) | 63.3% | 91.0% | 0.447 |
| mn02 | asc_8k | n-shots | 3/h | 20.7% | 24.2% | 3.1 (10) | city_center 9.2 (29.1) | 60.1% | 97.8% | 0.341 |
| mn02 | asc_8k | n-shots | 6/h | 26.8% | 32.2% | 6.2 (20) | metro_station 27.7 (54.7) | 62.8% | 95.7% | 0.418 |
| mn02 | asc_8k | n-shots | 12/h | 32.5% | 39.5% | 12.6 (41) | tram 41.5 (72.5) | 64.8% | 91.8% | 0.480 |
| mn02 | sins_8k | one-shot | 3/h | 68.3% | 80.8% | 3.0 (41) | home 3.0 (3.9) | 83.8% | 99.1% | 0.809 |
| mn02 | sins_8k | one-shot | 6/h | 74.3% | 85.0% | 5.7 (77) | home 5.7 (6.9) | 86.6% | 98.7% | 0.848 |
| mn02 | sins_8k | one-shot | 12/h | 79.0% | 88.9% | 10.2 (139) | home 10.2 (11.8) | 88.6% | 97.8% | 0.874 |
| mn02 | sins_8k | n-shots | 3/h | 73.8% | 83.3% | 6.5 (88) | home 6.5 (7.7) | 86.4% | 98.5% | 0.844 |
| mn02 | sins_8k | n-shots | 6/h | 76.7% | 86.1% | 9.7 (132) | home 9.7 (11.2) | 87.4% | 97.5% | 0.859 |
| mn02 | sins_8k | n-shots | 12/h | 80.9% | 89.2% | 13.5 (184) | home 13.5 (15.3) | 88.9% | 96.3% | 0.879 |
| mn04 | asc_full | one-shot | 3/h | 31.7% | 36.8% | 3.4 (11) | home 13.8 (35.8) | 65.4% | 97.1% | 0.477 |
| mn04 | asc_full | one-shot | 6/h | 42.8% | 49.9% | 7.4 (24) | home 18.5 (42.2) | 70.4% | 95.5% | 0.591 |
| mn04 | asc_full | one-shot | 12/h | 47.7% | 55.2% | 10.2 (33) | home 32.3 (60.7) | 72.5% | 94.4% | 0.634 |
| mn04 | asc_full | n-shots | 3/h | 40.0% | 45.1% | 2.5 (8) | city_center 9.2 (29.1) | 69.8% | 99.2% | 0.570 |
| mn04 | asc_full | n-shots | 6/h | 46.1% | 52.4% | 5.5 (18) | park 13.8 (35.8) | 72.4% | 97.3% | 0.625 |
| mn04 | asc_full | n-shots | 12/h | 50.1% | 57.0% | 10.2 (33) | city_center 23.1 (48.5) | 73.7% | 95.1% | 0.656 |
| mn04 | asc_8k | one-shot | 3/h | 27.2% | 30.9% | 1.8 (6) | home 9.2 (29.1) | 63.0% | 96.1% | 0.424 |
| mn04 | asc_8k | one-shot | 6/h | 40.2% | 46.0% | 5.2 (17) | home 18.5 (42.2) | 69.0% | 94.9% | 0.564 |
| mn04 | asc_8k | one-shot | 12/h | 44.6% | 51.8% | 11.1 (36) | home 32.3 (60.7) | 70.6% | 93.0% | 0.603 |
| mn04 | asc_8k | n-shots | 3/h | 35.9% | 40.6% | 2.2 (7) | home 9.2 (29.1) | 67.5% | 97.3% | 0.525 |
| mn04 | asc_8k | n-shots | 6/h | 43.2% | 48.9% | 6.8 (22) | city_center 18.5 (42.2) | 70.8% | 96.3% | 0.597 |
| mn04 | asc_8k | n-shots | 12/h | 47.6% | 54.7% | 11.4 (37) | home 32.3 (60.7) | 72.3% | 94.0% | 0.632 |
| mn04 | sins_8k | one-shot | 3/h | 68.9% | 83.5% | 2.8 (38) | home 2.8 (3.7) | 84.1% | 98.9% | 0.812 |
| mn04 | sins_8k | one-shot | 6/h | 75.3% | 88.3% | 4.0 (54) | home 4.0 (5.0) | 87.0% | 98.4% | 0.853 |
| mn04 | sins_8k | one-shot | 12/h | 81.0% | 91.8% | 8.2 (112) | home 8.2 (9.6) | 89.4% | 97.4% | 0.885 |
| mn04 | sins_8k | n-shots | 3/h | 73.0% | 83.8% | 2.2 (30) | home 2.2 (3.0) | 86.3% | 99.4% | 0.842 |
| mn04 | sins_8k | n-shots | 6/h | 76.9% | 88.2% | 3.8 (52) | home 3.8 (4.8) | 87.9% | 98.7% | 0.864 |
| mn04 | sins_8k | n-shots | 12/h | 80.7% | 91.6% | 8.8 (119) | home 8.8 (10.2) | 89.1% | 97.1% | 0.881 |
| mn02-int8 | asc_full | one-shot | 3/h | 12.8% | 15.3% | 2.8 (9) | train 18.5 (42.2) | 56.2% | 96.4% | 0.226 |
| mn02-int8 | asc_full | one-shot | 6/h | 19.5% | 24.5% | 5.8 (19) | park 32.3 (60.7) | 59.0% | 93.4% | 0.322 |
| mn02-int8 | asc_full | one-shot | 12/h | 27.2% | 34.6% | 12.6 (41) | park 46.2 (78.3) | 62.2% | 90.5% | 0.418 |
| mn02-int8 | asc_full | n-shots | 3/h | 19.1% | 22.5% | 1.5 (5) | park 9.2 (29.1) | 59.4% | 98.1% | 0.320 |
| mn02-int8 | asc_full | n-shots | 6/h | 23.4% | 27.9% | 4.3 (14) | metro_station 18.5 (42.2) | 61.2% | 96.1% | 0.376 |
| mn02-int8 | asc_full | n-shots | 12/h | 28.1% | 34.6% | 9.8 (32) | park 32.3 (60.7) | 63.0% | 92.9% | 0.432 |
| mn02-int8 | asc_8k | one-shot | 3/h | 14.5% | 18.5% | 2.5 (8) | park 18.5 (42.2) | 56.9% | 95.2% | 0.252 |
| mn02-int8 | asc_8k | one-shot | 6/h | 22.1% | 26.7% | 5.5 (18) | park 32.3 (60.7) | 60.3% | 93.5% | 0.357 |
| mn02-int8 | asc_8k | one-shot | 12/h | 27.9% | 35.2% | 11.4 (37) | park 46.2 (78.3) | 62.7% | 91.6% | 0.428 |
| mn02-int8 | asc_8k | n-shots | 3/h | 17.0% | 19.6% | 2.2 (7) | park 13.8 (35.8) | 58.0% | 94.7% | 0.288 |
| mn02-int8 | asc_8k | n-shots | 6/h | 24.2% | 29.5% | 5.8 (19) | cafe/restaurant 13.8 (35.8) | 61.5% | 95.2% | 0.386 |
| mn02-int8 | asc_8k | n-shots | 12/h | 28.1% | 35.0% | 9.8 (32) | park 27.7 (54.7) | 62.9% | 92.2% | 0.430 |
| mn02-int8 | sins_8k | one-shot | 3/h | 63.4% | 75.8% | 3.1 (42) | home 3.1 (4.0) | 81.5% | 99.3% | 0.774 |
| mn02-int8 | sins_8k | one-shot | 6/h | 67.9% | 80.9% | 4.0 (55) | home 4.0 (5.1) | 83.5% | 98.8% | 0.805 |
| mn02-int8 | sins_8k | one-shot | 12/h | 74.5% | 85.6% | 8.8 (119) | home 8.8 (10.2) | 86.4% | 97.7% | 0.845 |
| mn02-int8 | sins_8k | n-shots | 3/h | 68.7% | 78.5% | 6.8 (92) | home 6.8 (8.1) | 83.8% | 98.3% | 0.809 |
| mn02-int8 | sins_8k | n-shots | 6/h | 72.4% | 82.6% | 8.0 (109) | home 8.0 (9.4) | 85.3% | 97.5% | 0.831 |
| mn02-int8 | sins_8k | n-shots | 12/h | 76.4% | 86.2% | 11.4 (155) | home 11.4 (13.0) | 86.9% | 96.6% | 0.854 |
| mn04-int8 | asc_full | one-shot | 3/h | 30.3% | 34.6% | 3.1 (10) | office 18.5 (42.2) | 64.5% | 96.0% | 0.461 |
| mn04-int8 | asc_full | one-shot | 6/h | 39.9% | 46.6% | 8.6 (28) | office 36.9 (66.6) | 68.4% | 92.7% | 0.558 |
| mn04-int8 | asc_full | one-shot | 12/h | 46.0% | 53.6% | 15.4 (50) | office 41.5 (72.5) | 70.5% | 90.1% | 0.609 |
| mn04-int8 | asc_full | n-shots | 3/h | 35.9% | 39.9% | 2.2 (7) | office 18.5 (42.2) | 67.5% | 97.3% | 0.525 |
| mn04-int8 | asc_full | n-shots | 6/h | 43.0% | 49.7% | 8.0 (26) | office 36.9 (66.6) | 70.1% | 93.7% | 0.590 |
| mn04-int8 | asc_full | n-shots | 12/h | 47.2% | 54.8% | 16.6 (54) | office 41.5 (72.5) | 71.3% | 91.1% | 0.621 |
| mn04-int8 | asc_8k | one-shot | 3/h | 30.4% | 35.6% | 4.9 (16) | train 18.5 (42.2) | 64.5% | 95.7% | 0.461 |
| mn04-int8 | asc_8k | one-shot | 6/h | 37.9% | 44.1% | 6.8 (22) | tram 23.1 (48.5) | 67.7% | 94.0% | 0.540 |
| mn04-int8 | asc_8k | one-shot | 12/h | 43.3% | 51.4% | 13.8 (45) | home 50.8 (84.0) | 69.8% | 92.3% | 0.590 |
| mn04-int8 | asc_8k | n-shots | 3/h | 35.8% | 40.9% | 4.0 (13) | beach 13.8 (35.8) | 67.4% | 97.4% | 0.524 |
| mn04-int8 | asc_8k | n-shots | 6/h | 39.7% | 45.6% | 6.8 (22) | office 18.5 (42.2) | 68.8% | 94.9% | 0.560 |
| mn04-int8 | asc_8k | n-shots | 12/h | 45.3% | 53.2% | 12.6 (41) | home 50.8 (84.0) | 71.1% | 93.5% | 0.610 |
| mn04-int8 | sins_8k | one-shot | 3/h | 70.9% | 82.2% | 2.0 (27) | home 2.0 (2.7) | 85.2% | 99.3% | 0.827 |
| mn04-int8 | sins_8k | one-shot | 6/h | 76.0% | 88.4% | 6.3 (86) | home 6.3 (7.6) | 87.3% | 98.2% | 0.857 |
| mn04-int8 | sins_8k | one-shot | 12/h | 80.9% | 91.3% | 9.2 (125) | home 9.2 (10.7) | 89.2% | 97.2% | 0.883 |
| mn04-int8 | sins_8k | n-shots | 3/h | 75.0% | 86.1% | 2.5 (34) | home 2.5 (3.3) | 87.3% | 99.4% | 0.855 |
| mn04-int8 | sins_8k | n-shots | 6/h | 79.8% | 90.7% | 5.8 (79) | home 5.8 (7.0) | 89.4% | 98.8% | 0.883 |
| mn04-int8 | sins_8k | n-shots | 12/h | 84.1% | 92.8% | 10.5 (142) | home 10.5 (12.0) | 91.1% | 97.8% | 0.904 |

## Per hazard at a system budget of 6/h (test)

### mn02, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 3.7% | 7.4% | 1.6% | 1.33 s | 2.15 (7) | - | fireworks 4% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 1.23 (4) | - | - |
| glass_break | 1-of-1 | 279 | 11.5% | 11.5% | 5.4% | 1.04 s | 0.62 (2) | Glass, Chink, clink | - |
| scream | 1-of-1 | 273 | 29.3% | 52.7% | 20.9% | 0.84 s | 0.62 (2) | - | siren 19%, shout_yell 10%, baby_cry 9% |
| alarm | 1-of-1 | 51 | 27.5% | 43.1% | 11.8% | 1.21 s | 1.23 (4) | Alarm, Buzzer | siren 16% |
| baby_cry | 1-of-1 | 120 | 50.0% | 61.7% | 8.3% | 2.03 s | 0.00 (0) | - | scream 33%, shout_yell 3%, gunshot 1% |
| siren | 1-of-1 | 141 | 51.8% | 53.2% | 18.4% | 1.31 s | 0.92 (3) | - | alarm 16%, scream 1%, baby_cry 1% |
| shout_yell | 1-of-1 | 69 | 5.8% | 18.8% | 0.0% | 2.36 s | 0.92 (3) | - | scream 10%, baby_cry 9%, gunshot 3% |
| fire | 1-of-1 | 255 | 7.5% | 8.2% | 0.4% | 2.38 s | 1.54 (5) | - | gunshot 0%, alarm 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 26.2% | 26.7% | 8.1% | 2.26 s | 0.00 (0) | - | fire 1%, gunshot 0% |
| dog_bark | 1-of-1 | 243 | 56.0% | 56.0% | 26.3% | 1.12 s | 0.31 (1) | Dog | scream 0%, alarm 0% |

### mn02, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 7.0% | 11.1% | 2.9% | 1.94 s | 1.23 (4) | - | fireworks 4%, fire 0% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 1.23 (4) | - | - |
| glass_break | 2-of-2 | 279 | 18.3% | 18.3% | 5.0% | 1.20 s | 0.31 (1) | Glass, Chink, clink | - |
| scream | 1-of-1 | 273 | 29.3% | 47.6% | 20.9% | 0.84 s | 0.62 (2) | - | siren 18%, baby_cry 8%, alarm 5% |
| alarm | 4-of-6 | 51 | 41.2% | 52.9% | 0.0% | 2.00 s | 0.92 (3) | Alarm, Buzzer | siren 12% |
| baby_cry | 3-of-4 | 120 | 62.5% | 70.8% | 0.0% | 2.27 s | 0.00 (0) | - | scream 33%, shout_yell 3%, explosion 1% |
| siren | 3-of-4 | 141 | 56.7% | 61.0% | 0.0% | 1.94 s | 0.00 (0) | - | alarm 31%, baby_cry 2%, scream 1% |
| shout_yell | 2-of-2 | 69 | 4.3% | 17.4% | 0.0% | 2.33 s | 0.31 (1) | - | scream 10%, baby_cry 6%, gunshot 1% |
| fire | 4-of-6 | 255 | 11.0% | 12.2% | 0.0% | 2.76 s | 1.54 (5) | - | gunshot 0%, alarm 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 26.2% | 27.1% | 8.1% | 2.26 s | 0.00 (0) | - | fire 1%, alarm 0% |
| dog_bark | 1-of-1 | 243 | 56.0% | 56.4% | 26.3% | 1.12 s | 0.31 (1) | Dog | scream 0%, alarm 0% |

### mn02, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 1.6% | 3.7% | 0.4% | 1.49 s | 0.62 (2) | - | fireworks 2% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.92 (3) | - | - |
| glass_break | 1-of-1 | 279 | 13.3% | 13.6% | 9.3% | 0.79 s | 0.00 (0) | Chink, clink | fireworks 0% |
| scream | 1-of-1 | 273 | 34.8% | 56.0% | 25.3% | 0.85 s | 0.62 (2) | - | baby_cry 17%, siren 16%, alarm 7% |
| alarm | 1-of-1 | 51 | 13.7% | 27.5% | 7.8% | 0.80 s | 1.23 (4) | Alarm, Buzzer | siren 14%, scream 2% |
| baby_cry | 1-of-1 | 120 | 69.2% | 72.5% | 13.3% | 1.73 s | 0.00 (0) | - | scream 28%, shout_yell 2%, fireworks 1% |
| siren | 1-of-1 | 141 | 46.1% | 48.2% | 15.6% | 1.27 s | 0.31 (1) | - | alarm 9%, baby_cry 2%, scream 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 18.8% | 0.0% | 1.44 s | 0.00 (0) | - | scream 10%, baby_cry 9%, gunshot 1% |
| fire | 1-of-1 | 255 | 1.2% | 1.6% | 0.0% | 2.81 s | 0.62 (2) | - | gunshot 0% |
| fireworks | 1-of-1 | 210 | 17.1% | 17.6% | 5.7% | 1.70 s | 0.31 (1) | - | gunshot 0%, explosion 0% |
| dog_bark | 1-of-1 | 243 | 54.7% | 54.7% | 28.0% | 0.99 s | 0.31 (1) | Dog | scream 1% |

### mn02, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 4.5% | 6.6% | 1.6% | 1.18 s | 1.54 (5) | - | fireworks 2% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.92 (3) | - | - |
| glass_break | 1-of-1 | 279 | 13.3% | 13.6% | 9.3% | 0.79 s | 0.00 (0) | Chink, clink | alarm 0%, fireworks 0% |
| scream | 1-of-1 | 273 | 34.8% | 57.1% | 25.3% | 0.85 s | 0.62 (2) | - | siren 22%, baby_cry 14%, shout_yell 7% |
| alarm | 4-of-6 | 51 | 47.1% | 68.6% | 0.0% | 1.99 s | 0.92 (3) | Alarm, Buzzer | siren 24%, scream 2% |
| baby_cry | 3-of-4 | 120 | 68.3% | 72.5% | 0.0% | 2.00 s | 0.62 (2) | - | scream 28%, shout_yell 2%, fireworks 1% |
| siren | 2-of-2 | 141 | 58.2% | 62.4% | 2.8% | 1.52 s | 0.62 (2) | - | alarm 29%, baby_cry 4%, scream 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 17.4% | 0.0% | 1.44 s | 0.00 (0) | - | scream 10%, baby_cry 7% |
| fire | 4-of-6 | 255 | 2.7% | 2.7% | 0.0% | 3.71 s | 0.62 (2) | - | - |
| fireworks | 1-of-1 | 210 | 17.1% | 19.0% | 5.7% | 1.70 s | 0.31 (1) | - | gunshot 1%, alarm 1%, fire 1% |
| dog_bark | 1-of-1 | 243 | 54.7% | 54.7% | 28.0% | 0.99 s | 0.31 (1) | Dog | scream 1% |

### mn02, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 77.8% | 82.7% | 62.1% | 0.55 s | 0.44 (6) | - | fireworks 18%, fire 14%, explosion 3% |
| explosion | 1-of-1 | 18 | 66.7% | 83.3% | 16.7% | 1.44 s | 0.96 (13) | - | gunshot 33%, fire 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 71.7% | 86.4% | 58.8% | 0.65 s | 0.29 (4) | - | gunshot 44%, fire 7%, fireworks 2% |
| scream | 1-of-1 | 273 | 72.2% | 96.0% | 62.3% | 0.74 s | 0.22 (3) | - | siren 44%, baby_cry 41%, shout_yell 15% |
| alarm | 1-of-1 | 51 | 43.1% | 66.7% | 41.2% | 0.63 s | 1.84 (25) | Alarm | siren 24%, dog_bark 8%, scream 2% |
| baby_cry | 1-of-1 | 120 | 97.5% | 100.0% | 37.5% | 1.19 s | 0.22 (3) | - | scream 58%, dog_bark 28%, siren 10% |
| siren | 1-of-1 | 141 | 95.7% | 96.5% | 36.2% | 1.12 s | 0.22 (3) | - | alarm 18%, dog_bark 13%, scream 5% |
| shout_yell | 1-of-1 | 69 | 14.5% | 42.0% | 5.8% | 1.54 s | 0.15 (2) | - | baby_cry 17%, scream 13%, gunshot 9% |
| fire | 1-of-1 | 255 | 54.1% | 64.7% | 18.4% | 1.45 s | 0.96 (13) | - | gunshot 24%, fireworks 7%, explosion 5% |
| fireworks | 1-of-1 | 210 | 79.0% | 88.1% | 34.3% | 1.14 s | 0.37 (5) | - | gunshot 44%, fire 32%, explosion 3% |
| dog_bark | 1-of-1 | 243 | 93.4% | 93.8% | 72.4% | 0.69 s | 0.29 (4) | - | scream 3%, baby_cry 1%, siren 0% |

### mn02, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 77.8% | 85.2% | 62.1% | 0.55 s | 0.44 (6) | - | fireworks 22%, glass_break 18%, fire 15% |
| explosion | 1-of-1 | 18 | 66.7% | 88.9% | 16.7% | 1.44 s | 0.96 (13) | - | gunshot 33%, fire 22%, glass_break 11% |
| glass_break | 2-of-2 | 279 | 77.4% | 86.0% | 43.7% | 0.96 s | 0.59 (8) | - | gunshot 44%, fire 6%, alarm 1% |
| scream | 1-of-1 | 273 | 72.2% | 90.8% | 62.3% | 0.74 s | 0.22 (3) | - | siren 41%, baby_cry 29%, shout_yell 15% |
| alarm | 1-of-1 | 51 | 43.1% | 76.5% | 41.2% | 0.63 s | 1.84 (25) | Alarm | siren 43%, dog_bark 8%, scream 2% |
| baby_cry | 3-of-4 | 120 | 94.2% | 99.2% | 0.8% | 1.77 s | 0.29 (4) | - | scream 58%, dog_bark 28%, siren 12% |
| siren | 3-of-4 | 141 | 100.0% | 100.0% | 0.0% | 1.83 s | 2.43 (33) | - | alarm 18%, dog_bark 13%, fire 11% |
| shout_yell | 1-of-1 | 69 | 14.5% | 40.6% | 5.8% | 1.54 s | 0.15 (2) | - | baby_cry 14%, scream 13%, gunshot 9% |
| fire | 3-of-4 | 255 | 67.1% | 74.1% | 0.0% | 1.88 s | 1.40 (19) | - | gunshot 24%, glass_break 9%, fireworks 7% |
| fireworks | 2-of-2 | 210 | 76.7% | 87.6% | 28.1% | 1.30 s | 1.91 (26) | - | gunshot 44%, fire 40%, glass_break 8% |
| dog_bark | 1-of-1 | 243 | 93.4% | 93.4% | 72.4% | 0.69 s | 0.29 (4) | - | scream 3%, siren 1% |

### mn04, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 37.9% | 54.3% | 28.0% | 0.54 s | 0.62 (2) | - | fireworks 33%, glass_break 1%, explosion 0% |
| explosion | 1-of-1 | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | fireworks 22%, gunshot 6% |
| glass_break | 1-of-1 | 279 | 30.8% | 36.2% | 22.6% | 0.80 s | 0.92 (3) | - | gunshot 7%, fireworks 4% |
| scream | 1-of-1 | 273 | 56.0% | 61.5% | 44.7% | 0.74 s | 0.31 (1) | - | shout_yell 14%, baby_cry 6%, siren 6% |
| alarm | 1-of-1 | 51 | 9.8% | 27.5% | 0.0% | 1.19 s | 0.31 (1) | Beep, bleep | siren 16%, scream 2% |
| baby_cry | 1-of-1 | 120 | 76.7% | 85.0% | 18.3% | 1.52 s | 0.00 (0) | - | scream 36%, shout_yell 2%, alarm 1% |
| siren | 1-of-1 | 141 | 72.3% | 75.2% | 12.1% | 1.45 s | 0.31 (1) | - | alarm 2%, dog_bark 2%, baby_cry 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 11.6% | 0.0% | 1.55 s | 0.00 (0) | - | scream 10%, dog_bark 3% |
| fire | 1-of-1 | 255 | 12.2% | 19.6% | 1.2% | 2.72 s | 1.23 (4) | - | fireworks 5%, gunshot 3%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 52.9% | 56.2% | 32.9% | 0.55 s | 3.08 (10) | - | gunshot 8%, glass_break 1%, explosion 0% |
| dog_bark | 1-of-1 | 243 | 58.0% | 60.1% | 35.4% | 0.75 s | 0.62 (2) | - | scream 1%, fireworks 1%, glass_break 0% |

### mn04, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 44.9% | 55.1% | 32.5% | 0.83 s | 0.62 (2) | - | fireworks 34%, explosion 2%, glass_break 1% |
| explosion | 2-of-2 | 18 | 5.6% | 16.7% | 5.6% | 0.99 s | 0.00 (0) | - | gunshot 17%, fireworks 11% |
| glass_break | 1-of-1 | 279 | 30.8% | 35.1% | 22.6% | 0.80 s | 0.92 (3) | - | gunshot 9%, fireworks 2% |
| scream | 2-of-3 | 273 | 57.1% | 65.9% | 26.7% | 1.01 s | 0.31 (1) | - | shout_yell 14%, siren 11%, baby_cry 7% |
| alarm | 4-of-6 | 51 | 41.2% | 62.7% | 0.0% | 2.20 s | 0.62 (2) | Beep, bleep | siren 20%, scream 2% |
| baby_cry | 3-of-4 | 120 | 74.2% | 80.8% | 0.0% | 2.19 s | 0.00 (0) | - | scream 49%, shout_yell 2%, dog_bark 2% |
| siren | 3-of-4 | 141 | 79.4% | 80.1% | 0.0% | 1.98 s | 0.00 (0) | - | alarm 1%, glass_break 1%, shout_yell 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 13.0% | 0.0% | 1.55 s | 0.00 (0) | - | scream 12%, baby_cry 3%, dog_bark 1% |
| fire | 4-of-6 | 255 | 12.2% | 21.2% | 0.0% | 2.78 s | 1.23 (4) | - | fireworks 5%, gunshot 4%, glass_break 1% |
| fireworks | 2-of-2 | 210 | 52.9% | 54.8% | 25.2% | 1.05 s | 1.54 (5) | - | gunshot 15%, glass_break 1%, explosion 1% |
| dog_bark | 2-of-3 | 243 | 65.4% | 66.3% | 22.6% | 1.16 s | 0.31 (1) | - | scream 1%, glass_break 0%, baby_cry 0% |

### mn04, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 30.9% | 42.8% | 22.6% | 0.61 s | 0.92 (3) | - | fireworks 21%, explosion 0% |
| explosion | 1-of-1 | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11%, gunshot 6% |
| glass_break | 1-of-1 | 279 | 16.8% | 21.5% | 12.9% | 0.65 s | 0.92 (3) | Glass | gunshot 4%, fireworks 1% |
| scream | 1-of-1 | 273 | 63.4% | 70.7% | 47.6% | 0.75 s | 0.31 (1) | - | shout_yell 13%, baby_cry 12%, siren 7% |
| alarm | 1-of-1 | 51 | 31.4% | 45.1% | 19.6% | 0.68 s | 0.31 (1) | - | siren 12%, glass_break 2%, scream 2% |
| baby_cry | 1-of-1 | 120 | 80.0% | 85.0% | 26.7% | 1.42 s | 0.00 (0) | - | scream 40%, shout_yell 2%, siren 1% |
| siren | 1-of-1 | 141 | 63.8% | 65.2% | 9.9% | 1.45 s | 0.00 (0) | - | alarm 9%, scream 3%, gunshot 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 15.9% | 0.0% | 1.63 s | 0.00 (0) | - | scream 9%, baby_cry 6%, dog_bark 3% |
| fire | 1-of-1 | 255 | 4.7% | 11.4% | 0.0% | 2.64 s | 0.92 (3) | - | fireworks 4%, gunshot 3%, explosion 0% |
| fireworks | 1-of-1 | 210 | 45.2% | 47.1% | 26.2% | 0.73 s | 1.54 (5) | - | gunshot 7%, explosion 0%, scream 0% |
| dog_bark | 1-of-1 | 243 | 64.6% | 65.4% | 38.7% | 0.75 s | 0.31 (1) | - | scream 1%, baby_cry 0% |

### mn04, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 40.7% | 49.0% | 28.0% | 0.87 s | 1.23 (4) | - | fireworks 27% |
| explosion | 2-of-2 | 18 | 0.0% | 16.7% | 0.0% | nan s | 0.00 (0) | - | gunshot 11%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 16.8% | 25.8% | 12.9% | 0.65 s | 0.92 (3) | Glass | gunshot 8%, fireworks 2% |
| scream | 1-of-1 | 273 | 63.4% | 69.6% | 47.6% | 0.75 s | 0.31 (1) | - | baby_cry 16%, shout_yell 13%, siren 10% |
| alarm | 3-of-4 | 51 | 45.1% | 56.9% | 0.0% | 1.87 s | 0.62 (2) | - | siren 18%, glass_break 2%, scream 2% |
| baby_cry | 3-of-4 | 120 | 81.7% | 83.3% | 0.0% | 1.77 s | 0.00 (0) | - | scream 40%, shout_yell 2%, fireworks 1% |
| siren | 4-of-6 | 141 | 78.0% | 78.7% | 0.0% | 2.40 s | 0.62 (2) | - | alarm 19%, scream 3%, baby_cry 1% |
| shout_yell | 1-of-1 | 69 | 4.3% | 15.9% | 0.0% | 1.63 s | 0.00 (0) | - | scream 9%, baby_cry 7%, dog_bark 3% |
| fire | 3-of-4 | 255 | 3.1% | 11.4% | 0.0% | 3.20 s | 1.23 (4) | - | fireworks 5%, gunshot 3%, siren 0% |
| fireworks | 2-of-2 | 210 | 49.5% | 51.4% | 24.8% | 1.00 s | 1.54 (5) | - | gunshot 9%, explosion 0%, scream 0% |
| dog_bark | 1-of-1 | 243 | 64.6% | 65.4% | 38.7% | 0.75 s | 0.31 (1) | - | scream 1%, baby_cry 0%, fireworks 0% |

### mn04, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 42.8% | 83.5% | 28.8% | 0.80 s | 0.07 (1) | - | fireworks 64%, explosion 51%, glass_break 30% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 100.0% | 0.51 s | 0.74 (10) | Bang | fireworks 39%, glass_break 33%, gunshot 28% |
| glass_break | 1-of-1 | 279 | 80.6% | 84.6% | 71.0% | 0.68 s | 0.59 (8) | - | explosion 18%, fireworks 12%, gunshot 4% |
| scream | 1-of-1 | 273 | 84.2% | 92.3% | 75.1% | 0.56 s | 0.22 (3) | - | shout_yell 34%, baby_cry 31%, siren 30% |
| alarm | 1-of-1 | 51 | 78.4% | 90.2% | 47.1% | 0.75 s | 0.29 (4) | Alarm | siren 31% |
| baby_cry | 1-of-1 | 120 | 100.0% | 100.0% | 42.5% | 1.08 s | 0.07 (1) | - | scream 47%, siren 20%, alarm 6% |
| siren | 1-of-1 | 141 | 99.3% | 99.3% | 39.0% | 1.10 s | 1.25 (17) | - | alarm 43%, scream 9%, shout_yell 6% |
| shout_yell | 1-of-1 | 69 | 17.4% | 33.3% | 2.9% | 2.36 s | 0.22 (3) | - | scream 13%, baby_cry 13%, alarm 4% |
| fire | 1-of-1 | 255 | 43.5% | 79.6% | 11.8% | 1.58 s | 0.29 (4) | - | explosion 51%, fireworks 33%, glass_break 10% |
| fireworks | 1-of-1 | 210 | 94.3% | 97.1% | 64.8% | 0.62 s | 0.44 (6) | - | explosion 66%, gunshot 15%, glass_break 12% |
| dog_bark | 1-of-1 | 243 | 96.3% | 96.3% | 80.7% | 0.60 s | 0.15 (2) | - | siren 2%, scream 1%, explosion 0% |

### mn04, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 56.8% | 86.0% | 24.7% | 1.04 s | 0.29 (4) | - | fireworks 64%, explosion 51%, glass_break 38% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 100.0% | 0.51 s | 0.74 (10) | Bang | glass_break 56%, fireworks 39%, gunshot 33% |
| glass_break | 2-of-2 | 279 | 76.7% | 80.6% | 28.7% | 1.07 s | 0.44 (6) | - | explosion 18%, fireworks 12%, gunshot 6% |
| scream | 1-of-1 | 273 | 84.2% | 90.5% | 75.1% | 0.56 s | 0.22 (3) | - | baby_cry 38%, shout_yell 34%, alarm 19% |
| alarm | 2-of-3 | 51 | 90.2% | 94.1% | 33.3% | 1.06 s | 0.37 (5) | Alarm | siren 39% |
| baby_cry | 3-of-4 | 120 | 99.2% | 99.2% | 0.8% | 1.69 s | 0.15 (2) | - | scream 47%, alarm 11%, siren 8% |
| siren | 4-of-6 | 141 | 97.9% | 97.9% | 0.0% | 2.26 s | 0.74 (10) | - | alarm 48%, scream 9%, shout_yell 6% |
| shout_yell | 1-of-1 | 69 | 17.4% | 31.9% | 2.9% | 2.36 s | 0.22 (3) | - | scream 13%, baby_cry 7%, dog_bark 4% |
| fire | 4-of-6 | 255 | 45.5% | 83.1% | 0.0% | 2.63 s | 0.59 (8) | - | explosion 51%, fireworks 33%, glass_break 14% |
| fireworks | 1-of-1 | 210 | 94.3% | 97.6% | 64.8% | 0.62 s | 0.44 (6) | - | explosion 66%, gunshot 20%, glass_break 15% |
| dog_bark | 1-of-1 | 243 | 96.3% | 96.3% | 80.7% | 0.60 s | 0.15 (2) | - | scream 1%, baby_cry 1%, explosion 0% |

### mn02-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 2.1% | 2.9% | 0.0% | 1.46 s | 1.23 (4) | - | fireworks 1% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 1-of-1 | 279 | 8.6% | 9.0% | 3.9% | 1.04 s | 0.31 (1) | Glass, Chink, clink | fire 0% |
| scream | 1-of-1 | 273 | 17.6% | 41.4% | 12.1% | 0.85 s | 0.00 (0) | - | baby_cry 15%, siren 14%, shout_yell 6% |
| alarm | 1-of-1 | 51 | 21.6% | 33.3% | 9.8% | 1.16 s | 1.23 (4) | - | siren 12% |
| baby_cry | 1-of-1 | 120 | 56.7% | 62.5% | 12.5% | 1.69 s | 0.31 (1) | - | scream 18%, shout_yell 5%, fireworks 2% |
| siren | 1-of-1 | 141 | 37.6% | 39.0% | 7.8% | 1.31 s | 0.62 (2) | - | alarm 13%, dog_bark 1%, baby_cry 1% |
| shout_yell | 1-of-1 | 69 | 2.9% | 13.0% | 0.0% | 2.32 s | 0.31 (1) | - | scream 6%, baby_cry 6%, gunshot 3% |
| fire | 1-of-1 | 255 | 7.8% | 8.6% | 0.4% | 2.43 s | 1.23 (4) | - | gunshot 0%, alarm 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 13.3% | 14.3% | 2.4% | 2.46 s | 0.00 (0) | - | fire 1% |
| dog_bark | 1-of-1 | 243 | 45.7% | 46.5% | 23.0% | 0.99 s | 0.31 (1) | - | alarm 0%, fireworks 0% |

### mn02-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 3.7% | 4.1% | 1.2% | 1.94 s | 1.23 (4) | - | fireworks 1% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 2-of-2 | 279 | 16.5% | 16.5% | 4.7% | 1.22 s | 0.00 (0) | Glass, Chink, clink | - |
| scream | 2-of-3 | 273 | 20.9% | 39.6% | 4.0% | 1.27 s | 0.31 (1) | - | siren 15%, baby_cry 9%, alarm 7% |
| alarm | 4-of-6 | 51 | 39.2% | 51.0% | 0.0% | 1.99 s | 0.92 (3) | - | siren 12% |
| baby_cry | 3-of-4 | 120 | 59.2% | 66.7% | 0.0% | 2.31 s | 0.00 (0) | - | scream 24%, shout_yell 2%, fireworks 2% |
| siren | 3-of-4 | 141 | 53.9% | 58.2% | 0.0% | 2.00 s | 0.00 (0) | - | alarm 30%, baby_cry 3%, dog_bark 1% |
| shout_yell | 2-of-2 | 69 | 1.4% | 13.0% | 0.0% | 4.10 s | 0.31 (1) | - | scream 7%, baby_cry 6% |
| fire | 3-of-4 | 255 | 10.2% | 11.0% | 0.8% | 2.04 s | 0.92 (3) | - | gunshot 0%, fireworks 0% |
| fireworks | 1-of-1 | 210 | 13.3% | 14.3% | 2.4% | 2.46 s | 0.00 (0) | - | fire 1% |
| dog_bark | 1-of-1 | 243 | 45.7% | 46.1% | 23.0% | 0.99 s | 0.31 (1) | - | alarm 0%, fireworks 0% |

### mn02-int8, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 0.0% | 0.4% | 0.0% | nan s | 0.62 (2) | - | fireworks 0% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 16.5% | 16.5% | 12.5% | 0.75 s | 1.23 (4) | Glass, Chink, clink | - |
| scream | 1-of-1 | 273 | 31.5% | 54.2% | 20.9% | 0.85 s | 0.00 (0) | - | baby_cry 17%, siren 16%, shout_yell 9% |
| alarm | 1-of-1 | 51 | 19.6% | 33.3% | 11.8% | 0.72 s | 1.85 (6) | Buzzer | siren 14%, baby_cry 2% |
| baby_cry | 1-of-1 | 120 | 68.3% | 70.8% | 15.8% | 1.66 s | 0.31 (1) | - | scream 22%, dog_bark 3%, shout_yell 2% |
| siren | 1-of-1 | 141 | 38.3% | 39.7% | 9.9% | 1.19 s | 0.31 (1) | - | alarm 12%, baby_cry 2%, fire 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 17.4% | 0.0% | 4.10 s | 0.31 (1) | - | baby_cry 10%, scream 6%, dog_bark 3% |
| fire | 1-of-1 | 255 | 3.9% | 4.3% | 0.0% | 2.14 s | 0.31 (1) | - | gunshot 0% |
| fireworks | 1-of-1 | 210 | 8.6% | 8.6% | 1.4% | 2.41 s | 0.31 (1) | - | fire 0% |
| dog_bark | 1-of-1 | 243 | 46.5% | 46.5% | 26.7% | 0.86 s | 0.31 (1) | - | scream 0%, alarm 0% |

### mn02-int8, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 0.8% | 1.2% | 0.4% | 0.90 s | 1.54 (5) | - | fireworks 0% |
| explosion | 1-of-1 | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 1-of-1 | 279 | 16.5% | 16.5% | 12.5% | 0.75 s | 1.23 (4) | Glass, Chink, clink | - |
| scream | 1-of-1 | 273 | 31.5% | 54.9% | 20.9% | 0.85 s | 0.00 (0) | - | siren 24%, baby_cry 13%, shout_yell 9% |
| alarm | 4-of-6 | 51 | 43.1% | 64.7% | 0.0% | 1.99 s | 1.54 (5) | Buzzer | siren 22% |
| baby_cry | 3-of-4 | 120 | 64.2% | 70.8% | 0.0% | 2.21 s | 0.00 (0) | - | scream 22%, dog_bark 3%, shout_yell 2% |
| siren | 2-of-2 | 141 | 61.0% | 63.8% | 1.4% | 1.53 s | 0.62 (2) | - | alarm 27%, baby_cry 4%, scream 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 14.5% | 0.0% | 4.10 s | 0.31 (1) | - | baby_cry 7%, scream 6%, dog_bark 3% |
| fire | 4-of-6 | 255 | 5.5% | 5.5% | 0.0% | 3.55 s | 0.00 (0) | - | siren 0% |
| fireworks | 2-of-2 | 210 | 6.2% | 8.6% | 1.0% | 3.53 s | 0.31 (1) | - | fire 1%, alarm 1% |
| dog_bark | 1-of-1 | 243 | 46.5% | 46.5% | 26.7% | 0.86 s | 0.31 (1) | - | scream 0% |

### mn02-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.8% | 75.7% | 59.3% | 0.53 s | 0.29 (4) | - | glass_break 11%, fireworks 7%, fire 5% |
| explosion | 1-of-1 | 18 | 44.4% | 66.7% | 16.7% | 1.43 s | 0.44 (6) | - | gunshot 22%, glass_break 22%, fireworks 6% |
| glass_break | 1-of-1 | 279 | 74.9% | 87.1% | 60.2% | 0.64 s | 0.37 (5) | - | gunshot 43%, fire 3%, fireworks 1% |
| scream | 1-of-1 | 273 | 70.0% | 95.6% | 61.5% | 0.73 s | 0.29 (4) | - | siren 48%, baby_cry 46%, shout_yell 21% |
| alarm | 1-of-1 | 51 | 43.1% | 70.6% | 41.2% | 0.63 s | 1.25 (17) | Alarm | siren 33%, dog_bark 8%, scream 6% |
| baby_cry | 1-of-1 | 120 | 98.3% | 100.0% | 39.2% | 1.19 s | 0.15 (2) | - | scream 57%, dog_bark 38%, siren 19% |
| siren | 1-of-1 | 141 | 95.7% | 97.2% | 42.6% | 1.06 s | 0.37 (5) | - | dog_bark 23%, alarm 18%, scream 6% |
| shout_yell | 1-of-1 | 69 | 14.5% | 46.4% | 4.3% | 1.54 s | 0.29 (4) | - | baby_cry 29%, scream 14%, dog_bark 12% |
| fire | 1-of-1 | 255 | 27.8% | 44.3% | 7.8% | 2.00 s | 0.22 (3) | - | gunshot 20%, fireworks 4%, explosion 3% |
| fireworks | 1-of-1 | 210 | 56.7% | 79.5% | 12.9% | 1.62 s | 0.44 (6) | - | gunshot 42%, fire 21%, glass_break 5% |
| dog_bark | 1-of-1 | 243 | 95.5% | 95.9% | 74.1% | 0.67 s | 0.37 (5) | - | scream 3%, baby_cry 2%, gunshot 0% |

### mn02-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 72.8% | 78.6% | 59.3% | 0.53 s | 0.29 (4) | - | glass_break 19%, fireworks 12%, fire 10% |
| explosion | 1-of-1 | 18 | 44.4% | 61.1% | 16.7% | 1.43 s | 0.44 (6) | - | gunshot 22%, glass_break 17%, fireworks 6% |
| glass_break | 2-of-2 | 279 | 75.3% | 86.0% | 41.6% | 0.97 s | 0.88 (12) | - | gunshot 43%, fire 5%, fireworks 1% |
| scream | 1-of-1 | 273 | 70.0% | 89.4% | 61.5% | 0.73 s | 0.29 (4) | - | baby_cry 33%, siren 33%, shout_yell 21% |
| alarm | 4-of-6 | 51 | 41.2% | 74.5% | 0.0% | 2.02 s | 1.47 (20) | Alarm | siren 45%, dog_bark 8%, scream 6% |
| baby_cry | 3-of-4 | 120 | 96.7% | 100.0% | 0.0% | 1.74 s | 0.07 (1) | - | scream 57%, dog_bark 38%, gunshot 11% |
| siren | 4-of-6 | 141 | 100.0% | 100.0% | 0.0% | 2.30 s | 1.62 (22) | - | alarm 28%, dog_bark 23%, fire 11% |
| shout_yell | 1-of-1 | 69 | 14.5% | 37.7% | 4.3% | 1.54 s | 0.29 (4) | - | baby_cry 16%, scream 14%, dog_bark 12% |
| fire | 3-of-4 | 255 | 50.2% | 59.6% | 0.4% | 2.00 s | 1.47 (20) | - | gunshot 20%, glass_break 7%, fireworks 4% |
| fireworks | 2-of-2 | 210 | 68.1% | 83.8% | 19.0% | 1.69 s | 1.40 (19) | - | gunshot 42%, fire 31%, glass_break 11% |
| dog_bark | 1-of-1 | 243 | 95.5% | 95.9% | 74.1% | 0.67 s | 0.37 (5) | - | scream 3%, siren 1%, gunshot 0% |

### mn04-int8, asc_full, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 44.0% | 57.2% | 32.9% | 0.46 s | 0.31 (1) | - | fireworks 36%, glass_break 3%, explosion 1% |
| explosion | 1-of-1 | 18 | 5.6% | 22.2% | 0.0% | 1.49 s | 0.00 (0) | - | gunshot 17%, fireworks 17% |
| glass_break | 1-of-1 | 279 | 28.3% | 34.4% | 19.7% | 0.84 s | 0.92 (3) | - | gunshot 7%, fireworks 6%, explosion 0% |
| scream | 1-of-1 | 273 | 53.8% | 56.4% | 39.9% | 0.78 s | 0.31 (1) | - | baby_cry 4%, siren 4%, dog_bark 2% |
| alarm | 1-of-1 | 51 | 3.9% | 23.5% | 0.0% | 2.54 s | 0.00 (0) | - | siren 14%, scream 4%, dog_bark 2% |
| baby_cry | 1-of-1 | 120 | 65.0% | 76.7% | 15.0% | 1.68 s | 0.00 (0) | - | scream 35%, dog_bark 2%, alarm 1% |
| siren | 1-of-1 | 141 | 61.0% | 63.1% | 8.5% | 1.53 s | 0.62 (2) | - | dog_bark 2%, alarm 1%, gunshot 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 13.0% | 0.0% | 1.55 s | 2.46 (8) | - | scream 12%, dog_bark 3%, gunshot 1% |
| fire | 1-of-1 | 255 | 5.1% | 13.7% | 1.2% | 2.41 s | 0.62 (2) | - | fireworks 6%, gunshot 3%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 52.4% | 56.2% | 28.6% | 0.72 s | 2.77 (9) | - | gunshot 13%, glass_break 1%, scream 1% |
| dog_bark | 1-of-1 | 243 | 55.6% | 57.2% | 28.4% | 0.95 s | 0.62 (2) | - | scream 2%, glass_break 0%, baby_cry 0% |

### mn04-int8, asc_full, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 44.0% | 57.2% | 32.9% | 0.46 s | 0.31 (1) | - | fireworks 36%, glass_break 3%, explosion 0% |
| explosion | 2-of-2 | 18 | 5.6% | 22.2% | 0.0% | 1.49 s | 0.00 (0) | - | gunshot 17%, fireworks 17% |
| glass_break | 1-of-1 | 279 | 28.3% | 34.4% | 19.7% | 0.84 s | 0.92 (3) | - | gunshot 7%, fireworks 6% |
| scream | 1-of-1 | 273 | 53.8% | 59.3% | 39.9% | 0.78 s | 0.31 (1) | - | siren 9%, baby_cry 5%, dog_bark 2% |
| alarm | 1-of-1 | 51 | 3.9% | 21.6% | 0.0% | 2.54 s | 0.00 (0) | - | siren 14%, scream 4% |
| baby_cry | 3-of-4 | 120 | 70.0% | 73.3% | 0.0% | 2.24 s | 0.00 (0) | - | scream 35%, dog_bark 2%, alarm 1% |
| siren | 4-of-6 | 141 | 78.0% | 80.1% | 0.0% | 2.46 s | 0.31 (1) | - | dog_bark 5%, alarm 1%, gunshot 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 15.9% | 0.0% | 1.55 s | 2.46 (8) | - | scream 12%, dog_bark 4%, baby_cry 3% |
| fire | 1-of-1 | 255 | 5.1% | 14.5% | 1.2% | 2.41 s | 0.62 (2) | - | fireworks 6%, gunshot 3%, glass_break 1% |
| fireworks | 1-of-1 | 210 | 52.4% | 56.2% | 28.6% | 0.72 s | 2.77 (9) | - | gunshot 13%, glass_break 1%, scream 1% |
| dog_bark | 2-of-2 | 243 | 67.5% | 68.7% | 27.2% | 1.08 s | 0.31 (1) | - | scream 2%, glass_break 0% |

### mn04-int8, asc_8k, one-shot (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 36.2% | 47.7% | 26.3% | 0.59 s | 1.85 (6) | - | fireworks 23%, glass_break 5%, explosion 1% |
| explosion | 1-of-1 | 18 | 5.6% | 27.8% | 5.6% | 0.46 s | 0.00 (0) | - | gunshot 17%, fireworks 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 17.9% | 23.7% | 10.8% | 0.86 s | 0.92 (3) | - | gunshot 10%, fireworks 3%, fire 0% |
| scream | 1-of-1 | 273 | 56.8% | 63.0% | 43.6% | 0.70 s | 0.31 (1) | - | siren 8%, baby_cry 8%, shout_yell 3% |
| alarm | 1-of-1 | 51 | 17.6% | 37.3% | 5.9% | 1.19 s | 0.00 (0) | Buzzer | siren 18%, scream 2% |
| baby_cry | 1-of-1 | 120 | 76.7% | 82.5% | 23.3% | 1.50 s | 0.00 (0) | - | scream 35%, dog_bark 4%, siren 2% |
| siren | 1-of-1 | 141 | 72.3% | 73.0% | 14.2% | 1.48 s | 0.31 (1) | - | dog_bark 3%, alarm 1%, gunshot 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 14.5% | 0.0% | 1.55 s | 0.31 (1) | - | scream 12%, dog_bark 4%, baby_cry 3% |
| fire | 1-of-1 | 255 | 3.9% | 9.4% | 0.4% | 2.83 s | 1.23 (4) | - | fireworks 5%, gunshot 1%, glass_break 0% |
| fireworks | 1-of-1 | 210 | 39.0% | 42.9% | 23.3% | 0.48 s | 2.46 (8) | - | gunshot 7%, glass_break 1%, explosion 1% |
| dog_bark | 1-of-1 | 243 | 53.9% | 55.1% | 28.8% | 0.82 s | 0.31 (1) | - | scream 2%, baby_cry 1% |

### mn04-int8, asc_8k, n-shots (3.3 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 36.2% | 46.9% | 23.9% | 0.89 s | 0.92 (3) | - | fireworks 28%, glass_break 5%, explosion 2% |
| explosion | 2-of-2 | 18 | 0.0% | 27.8% | 0.0% | nan s | 0.62 (2) | - | gunshot 17%, fireworks 11%, glass_break 6% |
| glass_break | 1-of-1 | 279 | 17.9% | 23.3% | 10.8% | 0.86 s | 0.92 (3) | - | gunshot 8%, fireworks 1%, scream 0% |
| scream | 2-of-3 | 273 | 53.8% | 59.0% | 22.7% | 1.05 s | 0.62 (2) | - | baby_cry 13%, siren 9%, shout_yell 3% |
| alarm | 3-of-4 | 51 | 27.5% | 47.1% | 0.0% | 1.65 s | 0.92 (3) | Buzzer | siren 16%, scream 4% |
| baby_cry | 3-of-4 | 120 | 72.5% | 75.8% | 0.0% | 2.00 s | 0.00 (0) | - | scream 40%, shout_yell 2%, siren 1% |
| siren | 4-of-6 | 141 | 79.4% | 80.1% | 0.0% | 2.45 s | 0.00 (0) | - | dog_bark 3%, alarm 1% |
| shout_yell | 1-of-1 | 69 | 1.4% | 17.4% | 0.0% | 1.55 s | 0.31 (1) | - | scream 14%, baby_cry 4%, dog_bark 3% |
| fire | 1-of-1 | 255 | 3.9% | 11.4% | 0.4% | 2.83 s | 1.23 (4) | - | fireworks 4%, gunshot 4%, glass_break 0% |
| fireworks | 2-of-2 | 210 | 42.9% | 44.8% | 19.5% | 1.47 s | 1.23 (4) | - | gunshot 9%, glass_break 1%, explosion 0% |
| dog_bark | 2-of-2 | 243 | 64.6% | 65.8% | 24.3% | 1.12 s | 0.00 (0) | - | scream 2%, gunshot 0%, baby_cry 0% |

### mn04-int8, sins_8k, one-shot (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 1-of-1 | 243 | 51.0% | 88.9% | 35.0% | 0.78 s | 0.29 (4) | Burst, pop | fireworks 72%, explosion 47%, glass_break 38% |
| explosion | 1-of-1 | 18 | 100.0% | 100.0% | 83.3% | 0.53 s | 0.37 (5) | Bang | glass_break 61%, gunshot 56%, fireworks 50% |
| glass_break | 1-of-1 | 279 | 78.1% | 81.7% | 63.1% | 0.73 s | 0.44 (6) | - | fireworks 20%, explosion 16%, gunshot 6% |
| scream | 1-of-1 | 273 | 85.7% | 92.7% | 73.6% | 0.56 s | 0.29 (4) | Battle cry | shout_yell 48%, baby_cry 33%, siren 24% |
| alarm | 1-of-1 | 51 | 80.4% | 88.2% | 45.1% | 0.75 s | 0.66 (9) | Alarm | siren 27% |
| baby_cry | 1-of-1 | 120 | 99.2% | 100.0% | 38.3% | 1.13 s | 0.22 (3) | - | scream 49%, siren 11%, alarm 10% |
| siren | 1-of-1 | 141 | 97.9% | 97.9% | 31.9% | 1.18 s | 2.65 (36) | - | alarm 33%, scream 9%, shout_yell 9% |
| shout_yell | 1-of-1 | 69 | 21.7% | 42.0% | 7.2% | 1.67 s | 0.22 (3) | - | scream 20%, baby_cry 13%, alarm 4% |
| fire | 1-of-1 | 255 | 44.7% | 80.8% | 20.0% | 1.09 s | 0.37 (5) | - | fireworks 36%, explosion 36%, alarm 14% |
| fireworks | 1-of-1 | 210 | 94.3% | 95.7% | 64.8% | 0.52 s | 0.81 (11) | - | explosion 51%, alarm 12%, gunshot 12% |
| dog_bark | 1-of-1 | 243 | 93.4% | 93.4% | 74.1% | 0.63 s | 0.22 (3) | - | scream 3%, shout_yell 2%, fireworks 1% |

### mn04-int8, sins_8k, n-shots (13.6 h test streams, 1902 test events)

| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|---|
| gunshot | 2-of-2 | 243 | 59.3% | 92.6% | 28.0% | 1.02 s | 0.29 (4) | Burst, pop | fireworks 72%, explosion 61%, glass_break 51% |
| explosion | 2-of-2 | 18 | 100.0% | 100.0% | 55.6% | 0.98 s | 0.74 (10) | Bang | gunshot 89%, glass_break 83%, fireworks 50% |
| glass_break | 2-of-2 | 279 | 77.1% | 82.8% | 26.5% | 1.08 s | 0.74 (10) | - | explosion 27%, fireworks 20%, gunshot 10% |
| scream | 1-of-1 | 273 | 85.7% | 90.5% | 73.6% | 0.56 s | 0.29 (4) | Battle cry | shout_yell 45%, baby_cry 29%, siren 14% |
| alarm | 3-of-4 | 51 | 80.4% | 92.2% | 0.0% | 1.51 s | 0.88 (12) | Alarm | siren 33%, dog_bark 6% |
| baby_cry | 3-of-4 | 120 | 96.7% | 99.2% | 0.0% | 1.74 s | 0.07 (1) | - | scream 49%, shout_yell 8%, dog_bark 7% |
| siren | 3-of-4 | 141 | 97.9% | 97.9% | 0.0% | 1.84 s | 1.03 (14) | - | alarm 36%, scream 9%, dog_bark 6% |
| shout_yell | 2-of-2 | 69 | 27.5% | 43.5% | 1.4% | 1.67 s | 0.52 (7) | - | scream 20%, baby_cry 6%, dog_bark 4% |
| fire | 2-of-3 | 255 | 62.7% | 90.6% | 3.5% | 1.58 s | 0.52 (7) | - | explosion 59%, fireworks 36%, glass_break 26% |
| fireworks | 1-of-1 | 210 | 94.3% | 97.6% | 64.8% | 0.52 s | 0.81 (11) | - | explosion 64%, glass_break 20%, fire 17% |
| dog_bark | 2-of-2 | 243 | 96.7% | 96.7% | 46.9% | 1.01 s | 0.44 (6) | - | explosion 4%, scream 3%, shout_yell 1% |

