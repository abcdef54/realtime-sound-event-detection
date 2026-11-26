# Branch A: labelled hazards from the AudioSet head (milestone 1, no context)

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
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.

## System: all enabled hazards together (test)

| model | condition | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h (95 % upper) | clip acc | clip prec | clip F1 |
|---|---|---|---|---|---|---|---|---|---|
| mn02 | asc_full | 3/h | 15.7% | 18.8% | 2.8 (9) | park 13.8 (35.8) | 57.4% | 94.9% | 0.270 |
| mn02 | asc_full | 6/h | 25.3% | 31.1% | 9.2 (30) | tram 36.9 (66.6) | 61.8% | 93.8% | 0.399 |
| mn02 | asc_full | 12/h | 32.0% | 38.9% | 14.2 (46) | tram 41.5 (72.5) | 64.6% | 91.9% | 0.475 |
| mn02 | asc_8k | 3/h | 14.0% | 16.2% | 1.8 (6) | metro_station 9.2 (29.1) | 56.8% | 97.1% | 0.244 |
| mn02 | asc_8k | 6/h | 24.4% | 29.2% | 4.9 (16) | park 23.1 (48.5) | 61.6% | 95.5% | 0.389 |
| mn02 | asc_8k | 12/h | 29.6% | 35.8% | 12.3 (40) | park 41.5 (72.5) | 63.3% | 91.0% | 0.447 |
| mn02 | sins_8k | 3/h | 68.3% | 80.8% | 3.0 (41) | home 3.0 (3.9) | 83.8% | 99.1% | 0.809 |
| mn02 | sins_8k | 6/h | 74.3% | 85.0% | 5.7 (77) | home 5.7 (6.9) | 86.6% | 98.7% | 0.848 |
| mn02 | sins_8k | 12/h | 79.0% | 88.9% | 10.2 (139) | home 10.2 (11.8) | 88.6% | 97.8% | 0.874 |
| mn04 | asc_full | 3/h | 31.7% | 36.8% | 3.4 (11) | home 13.8 (35.8) | 65.4% | 97.1% | 0.477 |
| mn04 | asc_full | 6/h | 42.8% | 49.9% | 7.4 (24) | home 18.5 (42.2) | 70.4% | 95.5% | 0.591 |
| mn04 | asc_full | 12/h | 47.7% | 55.2% | 10.2 (33) | home 32.3 (60.7) | 72.5% | 94.4% | 0.634 |
| mn04 | asc_8k | 3/h | 27.2% | 30.9% | 1.8 (6) | home 9.2 (29.1) | 63.0% | 96.1% | 0.424 |
| mn04 | asc_8k | 6/h | 40.2% | 46.0% | 5.2 (17) | home 18.5 (42.2) | 69.0% | 94.9% | 0.564 |
| mn04 | asc_8k | 12/h | 44.6% | 51.8% | 11.1 (36) | home 32.3 (60.7) | 70.6% | 93.0% | 0.603 |
| mn04 | sins_8k | 3/h | 68.9% | 83.5% | 2.8 (38) | home 2.8 (3.7) | 84.1% | 98.9% | 0.812 |
| mn04 | sins_8k | 6/h | 75.3% | 88.3% | 4.0 (54) | home 4.0 (5.0) | 87.0% | 98.4% | 0.853 |
| mn04 | sins_8k | 12/h | 81.0% | 91.8% | 8.2 (112) | home 8.2 (9.6) | 89.4% | 97.4% | 0.885 |
| mn02-int8 | asc_full | 3/h | 12.8% | 15.3% | 2.8 (9) | train 18.5 (42.2) | 56.2% | 96.4% | 0.226 |
| mn02-int8 | asc_full | 6/h | 19.5% | 24.5% | 5.8 (19) | park 32.3 (60.7) | 59.0% | 93.4% | 0.322 |
| mn02-int8 | asc_full | 12/h | 27.2% | 34.6% | 12.6 (41) | park 46.2 (78.3) | 62.2% | 90.5% | 0.418 |
| mn02-int8 | asc_8k | 3/h | 14.5% | 18.5% | 2.5 (8) | park 18.5 (42.2) | 56.9% | 95.2% | 0.252 |
| mn02-int8 | asc_8k | 6/h | 22.1% | 26.7% | 5.5 (18) | park 32.3 (60.7) | 60.3% | 93.5% | 0.357 |
| mn02-int8 | asc_8k | 12/h | 27.9% | 35.2% | 11.4 (37) | park 46.2 (78.3) | 62.7% | 91.6% | 0.428 |
| mn02-int8 | sins_8k | 3/h | 63.4% | 75.8% | 3.1 (42) | home 3.1 (4.0) | 81.5% | 99.3% | 0.774 |
| mn02-int8 | sins_8k | 6/h | 67.9% | 80.9% | 4.0 (55) | home 4.0 (5.1) | 83.5% | 98.8% | 0.805 |
| mn02-int8 | sins_8k | 12/h | 74.5% | 85.6% | 8.8 (119) | home 8.8 (10.2) | 86.4% | 97.7% | 0.845 |
| mn04-int8 | asc_full | 3/h | 30.3% | 34.6% | 3.1 (10) | office 18.5 (42.2) | 64.5% | 96.0% | 0.461 |
| mn04-int8 | asc_full | 6/h | 39.9% | 46.6% | 8.6 (28) | office 36.9 (66.6) | 68.4% | 92.7% | 0.558 |
| mn04-int8 | asc_full | 12/h | 46.0% | 53.6% | 15.4 (50) | office 41.5 (72.5) | 70.5% | 90.1% | 0.609 |
| mn04-int8 | asc_8k | 3/h | 30.4% | 35.6% | 4.9 (16) | train 18.5 (42.2) | 64.5% | 95.7% | 0.461 |
| mn04-int8 | asc_8k | 6/h | 37.9% | 44.1% | 6.8 (22) | tram 23.1 (48.5) | 67.7% | 94.0% | 0.540 |
| mn04-int8 | asc_8k | 12/h | 43.3% | 51.4% | 13.8 (45) | home 50.8 (84.0) | 69.8% | 92.3% | 0.590 |
| mn04-int8 | sins_8k | 3/h | 70.9% | 82.2% | 2.0 (27) | home 2.0 (2.7) | 85.2% | 99.3% | 0.827 |
| mn04-int8 | sins_8k | 6/h | 76.0% | 88.4% | 6.3 (86) | home 6.3 (7.6) | 87.3% | 98.2% | 0.857 |
| mn04-int8 | sins_8k | 12/h | 80.9% | 91.3% | 9.2 (125) | home 9.2 (10.7) | 89.2% | 97.2% | 0.883 |

## Per hazard at a system budget of 6/h (test)

### mn02, asc_full (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 3.7% | 7.4% | 1.6% | 1.33 s | 2.15 (7) | - | fireworks 4% |
| explosion | 18 | 0.0% | 0.0% | 0.0% | nan s | 1.23 (4) | - | - |
| glass_break | 279 | 11.5% | 11.5% | 5.4% | 1.04 s | 0.62 (2) | Glass, Chink, clink | - |
| scream | 273 | 29.3% | 52.7% | 20.9% | 0.84 s | 0.62 (2) | - | siren 19%, shout_yell 10%, baby_cry 9% |
| alarm | 51 | 27.5% | 43.1% | 11.8% | 1.21 s | 1.23 (4) | Alarm, Buzzer | siren 16% |
| baby_cry | 120 | 50.0% | 61.7% | 8.3% | 2.03 s | 0.00 (0) | - | scream 33%, shout_yell 3%, gunshot 1% |
| siren | 141 | 51.8% | 53.2% | 18.4% | 1.31 s | 0.92 (3) | - | alarm 16%, scream 1%, baby_cry 1% |
| shout_yell | 69 | 5.8% | 18.8% | 0.0% | 2.36 s | 0.92 (3) | - | scream 10%, baby_cry 9%, gunshot 3% |
| fire | 255 | 7.5% | 8.2% | 0.4% | 2.38 s | 1.54 (5) | - | gunshot 0%, alarm 0%, fireworks 0% |
| fireworks | 210 | 26.2% | 26.7% | 8.1% | 2.26 s | 0.00 (0) | - | fire 1%, gunshot 0% |
| dog_bark | 243 | 56.0% | 56.0% | 26.3% | 1.12 s | 0.31 (1) | Dog | scream 0%, alarm 0% |

### mn02, asc_8k (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 1.6% | 3.7% | 0.4% | 1.49 s | 0.62 (2) | - | fireworks 2% |
| explosion | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.92 (3) | - | - |
| glass_break | 279 | 13.3% | 13.6% | 9.3% | 0.79 s | 0.00 (0) | Chink, clink | fireworks 0% |
| scream | 273 | 34.8% | 56.0% | 25.3% | 0.85 s | 0.62 (2) | - | baby_cry 17%, siren 16%, alarm 7% |
| alarm | 51 | 13.7% | 27.5% | 7.8% | 0.80 s | 1.23 (4) | Alarm, Buzzer | siren 14%, scream 2% |
| baby_cry | 120 | 69.2% | 72.5% | 13.3% | 1.73 s | 0.00 (0) | - | scream 28%, shout_yell 2%, fireworks 1% |
| siren | 141 | 46.1% | 48.2% | 15.6% | 1.27 s | 0.31 (1) | - | alarm 9%, baby_cry 2%, scream 1% |
| shout_yell | 69 | 2.9% | 18.8% | 0.0% | 1.44 s | 0.00 (0) | - | scream 10%, baby_cry 9%, gunshot 1% |
| fire | 255 | 1.2% | 1.6% | 0.0% | 2.81 s | 0.62 (2) | - | gunshot 0% |
| fireworks | 210 | 17.1% | 17.6% | 5.7% | 1.70 s | 0.31 (1) | - | gunshot 0%, explosion 0% |
| dog_bark | 243 | 54.7% | 54.7% | 28.0% | 0.99 s | 0.31 (1) | Dog | scream 1% |

### mn02, sins_8k (13.6 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 77.8% | 82.7% | 62.1% | 0.55 s | 0.44 (6) | - | fireworks 18%, fire 14%, explosion 3% |
| explosion | 18 | 66.7% | 83.3% | 16.7% | 1.44 s | 0.96 (13) | - | gunshot 33%, fire 11%, fireworks 6% |
| glass_break | 279 | 71.7% | 86.4% | 58.8% | 0.65 s | 0.29 (4) | - | gunshot 44%, fire 7%, fireworks 2% |
| scream | 273 | 72.2% | 96.0% | 62.3% | 0.74 s | 0.22 (3) | - | siren 44%, baby_cry 41%, shout_yell 15% |
| alarm | 51 | 43.1% | 66.7% | 41.2% | 0.63 s | 1.84 (25) | Alarm | siren 24%, dog_bark 8%, scream 2% |
| baby_cry | 120 | 97.5% | 100.0% | 37.5% | 1.19 s | 0.22 (3) | - | scream 58%, dog_bark 28%, siren 10% |
| siren | 141 | 95.7% | 96.5% | 36.2% | 1.12 s | 0.22 (3) | - | alarm 18%, dog_bark 13%, scream 5% |
| shout_yell | 69 | 14.5% | 42.0% | 5.8% | 1.54 s | 0.15 (2) | - | baby_cry 17%, scream 13%, gunshot 9% |
| fire | 255 | 54.1% | 64.7% | 18.4% | 1.45 s | 0.96 (13) | - | gunshot 24%, fireworks 7%, explosion 5% |
| fireworks | 210 | 79.0% | 88.1% | 34.3% | 1.14 s | 0.37 (5) | - | gunshot 44%, fire 32%, explosion 3% |
| dog_bark | 243 | 93.4% | 93.8% | 72.4% | 0.69 s | 0.29 (4) | - | scream 3%, baby_cry 1%, siren 0% |

### mn04, asc_full (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 37.9% | 54.3% | 28.0% | 0.54 s | 0.62 (2) | - | fireworks 33%, glass_break 1%, explosion 0% |
| explosion | 18 | 0.0% | 22.2% | 0.0% | nan s | 0.00 (0) | - | fireworks 22%, gunshot 6% |
| glass_break | 279 | 30.8% | 36.2% | 22.6% | 0.80 s | 0.92 (3) | - | gunshot 7%, fireworks 4% |
| scream | 273 | 56.0% | 61.5% | 44.7% | 0.74 s | 0.31 (1) | - | shout_yell 14%, baby_cry 6%, siren 6% |
| alarm | 51 | 9.8% | 27.5% | 0.0% | 1.19 s | 0.31 (1) | Beep, bleep | siren 16%, scream 2% |
| baby_cry | 120 | 76.7% | 85.0% | 18.3% | 1.52 s | 0.00 (0) | - | scream 36%, shout_yell 2%, alarm 1% |
| siren | 141 | 72.3% | 75.2% | 12.1% | 1.45 s | 0.31 (1) | - | alarm 2%, dog_bark 2%, baby_cry 1% |
| shout_yell | 69 | 1.4% | 11.6% | 0.0% | 1.55 s | 0.00 (0) | - | scream 10%, dog_bark 3% |
| fire | 255 | 12.2% | 19.6% | 1.2% | 2.72 s | 1.23 (4) | - | fireworks 5%, gunshot 3%, glass_break 1% |
| fireworks | 210 | 52.9% | 56.2% | 32.9% | 0.55 s | 3.08 (10) | - | gunshot 8%, glass_break 1%, explosion 0% |
| dog_bark | 243 | 58.0% | 60.1% | 35.4% | 0.75 s | 0.62 (2) | - | scream 1%, fireworks 1%, glass_break 0% |

### mn04, asc_8k (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 30.9% | 42.8% | 22.6% | 0.61 s | 0.92 (3) | - | fireworks 21%, explosion 0% |
| explosion | 18 | 0.0% | 11.1% | 0.0% | nan s | 0.00 (0) | - | fireworks 11%, gunshot 6% |
| glass_break | 279 | 16.8% | 21.5% | 12.9% | 0.65 s | 0.92 (3) | Glass | gunshot 4%, fireworks 1% |
| scream | 273 | 63.4% | 70.7% | 47.6% | 0.75 s | 0.31 (1) | - | shout_yell 13%, baby_cry 12%, siren 7% |
| alarm | 51 | 31.4% | 45.1% | 19.6% | 0.68 s | 0.31 (1) | - | siren 12%, glass_break 2%, scream 2% |
| baby_cry | 120 | 80.0% | 85.0% | 26.7% | 1.42 s | 0.00 (0) | - | scream 40%, shout_yell 2%, siren 1% |
| siren | 141 | 63.8% | 65.2% | 9.9% | 1.45 s | 0.00 (0) | - | alarm 9%, scream 3%, gunshot 1% |
| shout_yell | 69 | 4.3% | 15.9% | 0.0% | 1.63 s | 0.00 (0) | - | scream 9%, baby_cry 6%, dog_bark 3% |
| fire | 255 | 4.7% | 11.4% | 0.0% | 2.64 s | 0.92 (3) | - | fireworks 4%, gunshot 3%, explosion 0% |
| fireworks | 210 | 45.2% | 47.1% | 26.2% | 0.73 s | 1.54 (5) | - | gunshot 7%, explosion 0%, scream 0% |
| dog_bark | 243 | 64.6% | 65.4% | 38.7% | 0.75 s | 0.31 (1) | - | scream 1%, baby_cry 0% |

### mn04, sins_8k (13.6 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 42.8% | 83.5% | 28.8% | 0.80 s | 0.07 (1) | - | fireworks 64%, explosion 51%, glass_break 30% |
| explosion | 18 | 100.0% | 100.0% | 100.0% | 0.51 s | 0.74 (10) | Bang | fireworks 39%, glass_break 33%, gunshot 28% |
| glass_break | 279 | 80.6% | 84.6% | 71.0% | 0.68 s | 0.59 (8) | - | explosion 18%, fireworks 12%, gunshot 4% |
| scream | 273 | 84.2% | 92.3% | 75.1% | 0.56 s | 0.22 (3) | - | shout_yell 34%, baby_cry 31%, siren 30% |
| alarm | 51 | 78.4% | 90.2% | 47.1% | 0.75 s | 0.29 (4) | Alarm | siren 31% |
| baby_cry | 120 | 100.0% | 100.0% | 42.5% | 1.08 s | 0.07 (1) | - | scream 47%, siren 20%, alarm 6% |
| siren | 141 | 99.3% | 99.3% | 39.0% | 1.10 s | 1.25 (17) | - | alarm 43%, scream 9%, shout_yell 6% |
| shout_yell | 69 | 17.4% | 33.3% | 2.9% | 2.36 s | 0.22 (3) | - | scream 13%, baby_cry 13%, alarm 4% |
| fire | 255 | 43.5% | 79.6% | 11.8% | 1.58 s | 0.29 (4) | - | explosion 51%, fireworks 33%, glass_break 10% |
| fireworks | 210 | 94.3% | 97.1% | 64.8% | 0.62 s | 0.44 (6) | - | explosion 66%, gunshot 15%, glass_break 12% |
| dog_bark | 243 | 96.3% | 96.3% | 80.7% | 0.60 s | 0.15 (2) | - | siren 2%, scream 1%, explosion 0% |

### mn02-int8, asc_full (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 2.1% | 2.9% | 0.0% | 1.46 s | 1.23 (4) | - | fireworks 1% |
| explosion | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.31 (1) | - | - |
| glass_break | 279 | 8.6% | 9.0% | 3.9% | 1.04 s | 0.31 (1) | Glass, Chink, clink | fire 0% |
| scream | 273 | 17.6% | 41.4% | 12.1% | 0.85 s | 0.00 (0) | - | baby_cry 15%, siren 14%, shout_yell 6% |
| alarm | 51 | 21.6% | 33.3% | 9.8% | 1.16 s | 1.23 (4) | - | siren 12% |
| baby_cry | 120 | 56.7% | 62.5% | 12.5% | 1.69 s | 0.31 (1) | - | scream 18%, shout_yell 5%, fireworks 2% |
| siren | 141 | 37.6% | 39.0% | 7.8% | 1.31 s | 0.62 (2) | - | alarm 13%, dog_bark 1%, baby_cry 1% |
| shout_yell | 69 | 2.9% | 13.0% | 0.0% | 2.32 s | 0.31 (1) | - | scream 6%, baby_cry 6%, gunshot 3% |
| fire | 255 | 7.8% | 8.6% | 0.4% | 2.43 s | 1.23 (4) | - | gunshot 0%, alarm 0%, fireworks 0% |
| fireworks | 210 | 13.3% | 14.3% | 2.4% | 2.46 s | 0.00 (0) | - | fire 1% |
| dog_bark | 243 | 45.7% | 46.5% | 23.0% | 0.99 s | 0.31 (1) | - | alarm 0%, fireworks 0% |

### mn02-int8, asc_8k (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 0.0% | 0.4% | 0.0% | nan s | 0.62 (2) | - | fireworks 0% |
| explosion | 18 | 0.0% | 0.0% | 0.0% | nan s | 0.00 (0) | - | - |
| glass_break | 279 | 16.5% | 16.5% | 12.5% | 0.75 s | 1.23 (4) | Glass, Chink, clink | - |
| scream | 273 | 31.5% | 54.2% | 20.9% | 0.85 s | 0.00 (0) | - | baby_cry 17%, siren 16%, shout_yell 9% |
| alarm | 51 | 19.6% | 33.3% | 11.8% | 0.72 s | 1.85 (6) | Buzzer | siren 14%, baby_cry 2% |
| baby_cry | 120 | 68.3% | 70.8% | 15.8% | 1.66 s | 0.31 (1) | - | scream 22%, dog_bark 3%, shout_yell 2% |
| siren | 141 | 38.3% | 39.7% | 9.9% | 1.19 s | 0.31 (1) | - | alarm 12%, baby_cry 2%, fire 1% |
| shout_yell | 69 | 1.4% | 17.4% | 0.0% | 4.10 s | 0.31 (1) | - | baby_cry 10%, scream 6%, dog_bark 3% |
| fire | 255 | 3.9% | 4.3% | 0.0% | 2.14 s | 0.31 (1) | - | gunshot 0% |
| fireworks | 210 | 8.6% | 8.6% | 1.4% | 2.41 s | 0.31 (1) | - | fire 0% |
| dog_bark | 243 | 46.5% | 46.5% | 26.7% | 0.86 s | 0.31 (1) | - | scream 0%, alarm 0% |

### mn02-int8, sins_8k (13.6 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 72.8% | 75.7% | 59.3% | 0.53 s | 0.29 (4) | - | glass_break 11%, fireworks 7%, fire 5% |
| explosion | 18 | 44.4% | 66.7% | 16.7% | 1.43 s | 0.44 (6) | - | gunshot 22%, glass_break 22%, fireworks 6% |
| glass_break | 279 | 74.9% | 87.1% | 60.2% | 0.64 s | 0.37 (5) | - | gunshot 43%, fire 3%, fireworks 1% |
| scream | 273 | 70.0% | 95.6% | 61.5% | 0.73 s | 0.29 (4) | - | siren 48%, baby_cry 46%, shout_yell 21% |
| alarm | 51 | 43.1% | 70.6% | 41.2% | 0.63 s | 1.25 (17) | Alarm | siren 33%, dog_bark 8%, scream 6% |
| baby_cry | 120 | 98.3% | 100.0% | 39.2% | 1.19 s | 0.15 (2) | - | scream 57%, dog_bark 38%, siren 19% |
| siren | 141 | 95.7% | 97.2% | 42.6% | 1.06 s | 0.37 (5) | - | dog_bark 23%, alarm 18%, scream 6% |
| shout_yell | 69 | 14.5% | 46.4% | 4.3% | 1.54 s | 0.29 (4) | - | baby_cry 29%, scream 14%, dog_bark 12% |
| fire | 255 | 27.8% | 44.3% | 7.8% | 2.00 s | 0.22 (3) | - | gunshot 20%, fireworks 4%, explosion 3% |
| fireworks | 210 | 56.7% | 79.5% | 12.9% | 1.62 s | 0.44 (6) | - | gunshot 42%, fire 21%, glass_break 5% |
| dog_bark | 243 | 95.5% | 95.9% | 74.1% | 0.67 s | 0.37 (5) | - | scream 3%, baby_cry 2%, gunshot 0% |

### mn04-int8, asc_full (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 44.0% | 57.2% | 32.9% | 0.46 s | 0.31 (1) | - | fireworks 36%, glass_break 3%, explosion 1% |
| explosion | 18 | 5.6% | 22.2% | 0.0% | 1.49 s | 0.00 (0) | - | gunshot 17%, fireworks 17% |
| glass_break | 279 | 28.3% | 34.4% | 19.7% | 0.84 s | 0.92 (3) | - | gunshot 7%, fireworks 6%, explosion 0% |
| scream | 273 | 53.8% | 56.4% | 39.9% | 0.78 s | 0.31 (1) | - | baby_cry 4%, siren 4%, dog_bark 2% |
| alarm | 51 | 3.9% | 23.5% | 0.0% | 2.54 s | 0.00 (0) | - | siren 14%, scream 4%, dog_bark 2% |
| baby_cry | 120 | 65.0% | 76.7% | 15.0% | 1.68 s | 0.00 (0) | - | scream 35%, dog_bark 2%, alarm 1% |
| siren | 141 | 61.0% | 63.1% | 8.5% | 1.53 s | 0.62 (2) | - | dog_bark 2%, alarm 1%, gunshot 1% |
| shout_yell | 69 | 1.4% | 13.0% | 0.0% | 1.55 s | 2.46 (8) | - | scream 12%, dog_bark 3%, gunshot 1% |
| fire | 255 | 5.1% | 13.7% | 1.2% | 2.41 s | 0.62 (2) | - | fireworks 6%, gunshot 3%, glass_break 1% |
| fireworks | 210 | 52.4% | 56.2% | 28.6% | 0.72 s | 2.77 (9) | - | gunshot 13%, glass_break 1%, scream 1% |
| dog_bark | 243 | 55.6% | 57.2% | 28.4% | 0.95 s | 0.62 (2) | - | scream 2%, glass_break 0%, baby_cry 0% |

### mn04-int8, asc_8k (3.3 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 36.2% | 47.7% | 26.3% | 0.59 s | 1.85 (6) | - | fireworks 23%, glass_break 5%, explosion 1% |
| explosion | 18 | 5.6% | 27.8% | 5.6% | 0.46 s | 0.00 (0) | - | gunshot 17%, fireworks 11%, glass_break 6% |
| glass_break | 279 | 17.9% | 23.7% | 10.8% | 0.86 s | 0.92 (3) | - | gunshot 10%, fireworks 3%, fire 0% |
| scream | 273 | 56.8% | 63.0% | 43.6% | 0.70 s | 0.31 (1) | - | siren 8%, baby_cry 8%, shout_yell 3% |
| alarm | 51 | 17.6% | 37.3% | 5.9% | 1.19 s | 0.00 (0) | Buzzer | siren 18%, scream 2% |
| baby_cry | 120 | 76.7% | 82.5% | 23.3% | 1.50 s | 0.00 (0) | - | scream 35%, dog_bark 4%, siren 2% |
| siren | 141 | 72.3% | 73.0% | 14.2% | 1.48 s | 0.31 (1) | - | dog_bark 3%, alarm 1%, gunshot 1% |
| shout_yell | 69 | 1.4% | 14.5% | 0.0% | 1.55 s | 0.31 (1) | - | scream 12%, dog_bark 4%, baby_cry 3% |
| fire | 255 | 3.9% | 9.4% | 0.4% | 2.83 s | 1.23 (4) | - | fireworks 5%, gunshot 1%, glass_break 0% |
| fireworks | 210 | 39.0% | 42.9% | 23.3% | 0.48 s | 2.46 (8) | - | gunshot 7%, glass_break 1%, explosion 1% |
| dog_bark | 243 | 53.9% | 55.1% | 28.8% | 0.82 s | 0.31 (1) | - | scream 2%, baby_cry 1% |

### mn04-int8, sins_8k (13.6 h test streams, 1902 test events)

| hazard | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes added on tune | most confused with |
|---|---|---|---|---|---|---|---|---|
| gunshot | 243 | 51.0% | 88.9% | 35.0% | 0.78 s | 0.29 (4) | Burst, pop | fireworks 72%, explosion 47%, glass_break 38% |
| explosion | 18 | 100.0% | 100.0% | 83.3% | 0.53 s | 0.37 (5) | Bang | glass_break 61%, gunshot 56%, fireworks 50% |
| glass_break | 279 | 78.1% | 81.7% | 63.1% | 0.73 s | 0.44 (6) | - | fireworks 20%, explosion 16%, gunshot 6% |
| scream | 273 | 85.7% | 92.7% | 73.6% | 0.56 s | 0.29 (4) | Battle cry | shout_yell 48%, baby_cry 33%, siren 24% |
| alarm | 51 | 80.4% | 88.2% | 45.1% | 0.75 s | 0.66 (9) | Alarm | siren 27% |
| baby_cry | 120 | 99.2% | 100.0% | 38.3% | 1.13 s | 0.22 (3) | - | scream 49%, siren 11%, alarm 10% |
| siren | 141 | 97.9% | 97.9% | 31.9% | 1.18 s | 2.65 (36) | - | alarm 33%, scream 9%, shout_yell 9% |
| shout_yell | 69 | 21.7% | 42.0% | 7.2% | 1.67 s | 0.22 (3) | - | scream 20%, baby_cry 13%, alarm 4% |
| fire | 255 | 44.7% | 80.8% | 20.0% | 1.09 s | 0.37 (5) | - | fireworks 36%, explosion 36%, alarm 14% |
| fireworks | 210 | 94.3% | 95.7% | 64.8% | 0.52 s | 0.81 (11) | - | explosion 51%, alarm 12%, gunshot 12% |
| dog_bark | 243 | 93.4% | 93.4% | 74.1% | 0.63 s | 0.22 (3) | - | scream 3%, shout_yell 2%, fireworks 1% |

