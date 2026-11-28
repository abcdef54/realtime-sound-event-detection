var e=`# Contextual anomaly: scene-event matrix (dymn20, 10 s windows)

Command: \`rsed context all --no-progress --workers 2 --max-rss-mb 3000\`

## Scene-event matrix (occurrence, threshold 0.2, alpha 1)

Tagger \`dymn20\`, windows 10 s (hop 10 s), 1162 clips, 3431 windows (79 dropped for annotated recording errors). Built from: asc2016-dev; excluded recordings: 0 clips.

Most scene-typical events (lift = P(e|c) / P(e), among events seen in >= 5% of the scene's windows):

| scene | top events (P(e\\|c), lift) |
|---|---|
| beach | Rowboat, canoe, kayak (0.53, x14.6); Boat, Water vehicle (0.69, x14.4); Sailboat, sailing ship (0.08, x14.2); Ocean (0.17, x14.1); Waves, surf (0.09, x13.7); Wind noise (microphone) (0.15, x13.7) |
| bus | Bus (0.62, x9.2); Car (0.31, x4.3); Vehicle (0.98, x2.4); Rumble (0.08, x1.7); Music (0.07, x1.4); Speech (0.46, x1.3) |
| cafe/restaurant | Chink, clink (0.12, x11.5); Music (0.27, x5.5); Speech (0.95, x2.7) |
| car | Field recording (0.27, x13.4); Rumble (0.56, x11.2); Car (0.49, x6.8); Aircraft (0.09, x6.2); Vehicle (0.97, x2.4); Speech (0.07, x0.2) |
| city_center | Traffic noise, roadway noise (0.06, x10.7); Vehicle (0.75, x1.9); Car (0.10, x1.4); Bus (0.05, x0.8); Speech (0.24, x0.7) |
| forest_path | Walk, footsteps (0.07, x8.0); Silence (0.31, x3.4); Animal (0.15, x3.1); Speech (0.06, x0.2) |
| grocery_store | Music (0.29, x6.0); Speech (0.67, x1.9) |
| home | Water (0.08, x14.2); Water tap, faucet (0.06, x14.1); Sink (filling or washing) (0.05, x14.0); Dishes, pots, and pans (0.09, x11.5); Door (0.07, x6.4); Music (0.06, x1.1) |
| library | Sliding door (0.06, x6.1); Silence (0.29, x3.2); Speech (0.36, x1.0) |
| metro_station | Subway, metro, underground (0.30, x12.4); Railroad car, train wagon (0.25, x7.6); Rail transport (0.28, x7.2); Train (0.35, x5.5); Clip-clop (0.08, x4.9); Speech (0.62, x1.7) |
| office | Clicking (0.20, x13.3); Computer keyboard (0.06, x8.6); Tick-tock (0.06, x8.6); Typing (0.06, x8.3); Tick (0.06, x7.8); Silence (0.52, x5.7) |
| park | Bird (0.14, x7.9); Animal (0.24, x5.0); Silence (0.09, x1.0); Vehicle (0.11, x0.3) |
| residential_area | Bird (0.11, x5.8); Animal (0.09, x1.7); Car (0.12, x1.7); Vehicle (0.44, x1.1); Speech (0.14, x0.4) |
| train | Fixed-wing aircraft, airplane (0.05, x6.1); Aircraft (0.06, x4.6); Train (0.15, x2.4); Vehicle (0.85, x2.1); Railroad car, train wagon (0.07, x2.1); Rumble (0.10, x1.9) |
| tram | Train (0.45, x7.1); Rail transport (0.24, x6.3); Railroad car, train wagon (0.18, x5.6); Bus (0.26, x3.9); Speech (0.84, x2.4); Vehicle (0.95, x2.4) |

## Sanity check: naive-Bayes scene classification from the matrix (TUT ASC 2016 dev, 4 folds)

Accuracy **0.511** (chance 0.067); per fold 1: 0.493, 2: 0.548, 3: 0.480, 4: 0.524.

| scene | accuracy |
|---|---|
| beach | 0.76 |
| bus | 0.77 |
| cafe/restaurant | 0.67 |
| car | 0.88 |
| city_center | 0.58 |
| forest_path | 0.29 |
| grocery_store | 0.31 |
| home | 0.59 |
| library | 0.28 |
| metro_station | 0.42 |
| office | 0.67 |
| park | 0.22 |
| residential_area | 0.23 |
| train | 0.33 |
| tram | 0.67 |

## Matrix quality on held-out normal audio: TUT ASC 2016 dev, 4-fold CV

TUT ASC 2016 dev, 4-fold CV; threshold 0.2, alpha 1, occurrence. 3431 test windows (10 s hop), 2573 training windows per matrix.

### False alarms on normal audio (true scene known)

Fraction of held-out windows of ordinary scene audio in which some detected event (p >= tau) is called rare. Every one of these would be a false alarm of a pure contextual-rarity detector.

| rule | windows flagged | per hour |
|---|---|---|
| event never detected in the training windows of this scene | 5.3% | 19 |
| event never detected in any training scene | 1.4% | 5 |
| P(e|c) <0.001 | 5.0% | 18 |
| P(e) <0.001 | 2.7% | 10 |
| P(e|c) <0.01 | 9.6% | 35 |
| P(e) <0.01 | 15.0% | 54 |
| P(e|c) <0.05 | 20.0% | 72 |
| P(e) <0.05 | 35.7% | 129 |

Per scene (unseen rule / P(e|c) < 0.01):

| scene | unseen | P(e\\|c) < 0.01 |
|---|---|---|
| beach | 1.7% | 6.8% |
| bus | 3.1% | 4.0% |
| cafe/restaurant | 11.5% | 11.5% |
| car | 2.6% | 10.3% |
| city_center | 3.8% | 6.4% |
| forest_path | 8.6% | 13.3% |
| grocery_store | 2.6% | 6.0% |
| home | 8.5% | 27.8% |
| library | 4.7% | 4.7% |
| metro_station | 3.7% | 3.7% |
| office | 3.4% | 4.3% |
| park | 14.1% | 26.5% |
| residential_area | 6.0% | 10.3% |
| train | 5.1% | 5.1% |
| tram | 0.0% | 2.7% |

Most frequent (scene, event) pairs behind the unseen flags:

| scene | event | flagged windows |
|---|---|---|
| park | Walk, footsteps | 10 |
| cafe/restaurant | Children playing | 9 |
| home | Typing | 9 |
| home | Computer keyboard | 9 |
| cafe/restaurant | Chatter | 8 |
| park | Fowl | 6 |
| train | Subway, metro, underground | 5 |
| park | Crowing, cock-a-doodle-doo | 5 |
| park | Chicken, rooster | 5 |
| residential_area | Bus | 4 |

### Out of place: own scene row vs another scene's row

AUC of the novelty score max_j p_j * -log P(e_j|c) when a window is scored under a wrong scene b vs its true scene a. 0.5 = rows a and b say the same thing about this audio.

Macro AUC over all (a, b) pairs: **0.792**

| true scene a | mean AUC over b |
|---|---|
| beach | 0.954 |
| bus | 0.868 |
| cafe/restaurant | 0.772 |
| car | 0.904 |
| city_center | 0.750 |
| forest_path | 0.747 |
| grocery_store | 0.760 |
| home | 0.658 |
| library | 0.757 |
| metro_station | 0.816 |
| office | 0.857 |
| park | 0.642 |
| residential_area | 0.695 |
| train | 0.790 |
| tram | 0.907 |

Hardest pairs (a scored as b): train as bus 0.53; residential_area as park 0.53; train as tram 0.54; park as residential_area 0.56; bus as tram 0.56; city_center as residential_area 0.56

Easiest pairs: tram as office 0.99; tram as forest_path 0.99; bus as office 0.98; bus as forest_path 0.98; tram as home 0.98; tram as park 0.98

### Held-out log-likelihood (nats per window, 527 events)

| alpha | P(.\\|true scene) | pooled P(.) | gain | windows where scene row is better |
|---|---|---|---|---|
| 0.1 | -4.29 | -5.89 | +1.60 | 81.3% |
| 1 | -4.12 | -5.89 | +1.77 | 81.5% |
| 10 | -3.98 | -5.89 | +1.91 | 82.9% |
| 100 | -4.19 | -5.89 | +1.70 | 86.6% |

### Reliability of the entries

Matrix entries binned by predicted P(e|c) (\`count 0\` = never detected in that scene's training windows); held-out rate = detections / held-out windows of the scene.

| bin | entries | mean predicted | held-out rate | held-out detections |
|---|---|---|---|---|
| count 0 | 30595 | 0.0000 | 0.0001 | 247 |
| [0.003, 0.01) | 295 | 0.0059 | 0.0109 | 186 |
| [0.01, 0.03) | 296 | 0.0174 | 0.0178 | 300 |
| [0.03, 0.1) | 219 | 0.0571 | 0.0510 | 639 |
| [0.1, 0.3) | 109 | 0.1868 | 0.1746 | 1084 |
| [0.3, 1) | 106 | 0.5920 | 0.5634 | 3398 |

### Learning curve (matrix from 1-3 training folds, same test folds)

| training folds | training windows | unseen flags | P(e\\|c) < 0.01 flags | out-of-place AUC | loglik gain |
|---|---|---|---|---|---|
| 1 | 858 | 15.3% | 15.3% | 0.739 | +1.29 |
| 2 | 1716 | 8.9% | 12.2% | 0.772 | +1.57 |
| 3 | 2573 | 5.3% | 9.6% | 0.792 | +1.77 |

## Matrix quality on held-out normal audio: TUT ASC 2016 dev -> eval

matrix from all of asc2016-dev, tested on asc2016-eval; threshold 0.2, alpha 1, occurrence. 1170 test windows (10 s hop), 3431 training windows per matrix.

### False alarms on normal audio (true scene known)

Fraction of held-out windows of ordinary scene audio in which some detected event (p >= tau) is called rare. Every one of these would be a false alarm of a pure contextual-rarity detector.

| rule | windows flagged | per hour |
|---|---|---|
| event never detected in the training windows of this scene | 7.7% | 28 |
| event never detected in any training scene | 1.3% | 5 |
| P(e|c) <0.001 | 7.5% | 27 |
| P(e) <0.001 | 2.8% | 10 |
| P(e|c) <0.01 | 10.2% | 37 |
| P(e) <0.01 | 15.0% | 54 |
| P(e|c) <0.05 | 18.0% | 65 |
| P(e) <0.05 | 40.2% | 145 |

Per scene (unseen rule / P(e|c) < 0.01):

| scene | unseen | P(e\\|c) < 0.01 |
|---|---|---|
| beach | 11.5% | 11.5% |
| bus | 1.3% | 1.3% |
| cafe/restaurant | 10.3% | 11.5% |
| car | 2.6% | 7.7% |
| city_center | 9.0% | 11.5% |
| forest_path | 19.2% | 25.6% |
| grocery_store | 1.3% | 6.4% |
| home | 9.0% | 15.4% |
| library | 25.6% | 26.9% |
| metro_station | 0.0% | 1.3% |
| office | 2.6% | 5.1% |
| park | 2.6% | 6.4% |
| residential_area | 11.5% | 12.8% |
| train | 7.7% | 7.7% |
| tram | 1.3% | 1.3% |

Most frequent (scene, event) pairs behind the unseen flags:

| scene | event | flagged windows |
|---|---|---|
| forest_path | Bird vocalization, bird call, bird song | 12 |
| library | Patter | 11 |
| beach | Silence | 7 |
| residential_area | Insect | 6 |
| cafe/restaurant | Silence | 5 |
| forest_path | Chirp, tweet | 5 |
| library | Crumpling, crinkling | 4 |
| train | Sliding door | 4 |
| home | Blender | 3 |
| home | Finger snapping | 2 |

### Out of place: own scene row vs another scene's row

AUC of the novelty score max_j p_j * -log P(e_j|c) when a window is scored under a wrong scene b vs its true scene a. 0.5 = rows a and b say the same thing about this audio.

Macro AUC over all (a, b) pairs: **0.788**

| true scene a | mean AUC over b |
|---|---|
| beach | 0.903 |
| bus | 0.918 |
| cafe/restaurant | 0.840 |
| car | 0.892 |
| city_center | 0.718 |
| forest_path | 0.668 |
| grocery_store | 0.692 |
| home | 0.728 |
| library | 0.640 |
| metro_station | 0.878 |
| office | 0.854 |
| park | 0.771 |
| residential_area | 0.663 |
| train | 0.734 |
| tram | 0.921 |

Hardest pairs (a scored as b): forest_path as park 0.38; residential_area as park 0.42; grocery_store as metro_station 0.52; train as tram 0.52; city_center as residential_area 0.52; train as bus 0.53

Easiest pairs: bus as office 1.00; bus as forest_path 1.00; bus as home 1.00; tram as office 1.00; tram as forest_path 1.00; bus as library 1.00

### Held-out log-likelihood (nats per window, 527 events)

| alpha | P(.\\|true scene) | pooled P(.) | gain | windows where scene row is better |
|---|---|---|---|---|
| 0.1 | -4.54 | -6.28 | +1.74 | 81.2% |
| 1 | -4.34 | -6.28 | +1.95 | 81.3% |
| 10 | -4.16 | -6.28 | +2.12 | 81.9% |
| 100 | -4.31 | -6.28 | +1.97 | 82.9% |

### Reliability of the entries

Matrix entries binned by predicted P(e|c) (\`count 0\` = never detected in that scene's training windows); held-out rate = detections / held-out windows of the scene.

| bin | entries | mean predicted | held-out rate | held-out detections |
|---|---|---|---|---|
| count 0 | 7616 | 0.0000 | 0.0002 | 106 |
| [0.003, 0.01) | 114 | 0.0056 | 0.0052 | 46 |
| [0.01, 0.03) | 67 | 0.0189 | 0.0235 | 123 |
| [0.03, 0.1) | 56 | 0.0582 | 0.0540 | 236 |
| [0.1, 0.3) | 27 | 0.1990 | 0.1728 | 364 |
| [0.3, 1) | 25 | 0.6044 | 0.6010 | 1172 |


## TUT Rare 2017 evaltest: AUC event-present vs background-only (oracle background scene)

| class | n (event) | target | target_x_ctx | target_broad | target_broad_x_ctx | novelty_global | novelty_scene |
|---|---|---|---|---|---|---|---|
| babycry | 500 (250) | 0.978 | 0.979 | 0.962 | 0.960 | 0.724 | 0.737 |
| glassbreak | 500 (250) | 0.923 | 0.923 | 0.947 | 0.959 | 0.753 | 0.751 |
| gunshot | 500 (250) | 0.802 | 0.802 | 0.718 | 0.718 | 0.528 | 0.529 |
| **mean** | | **0.901** | **0.901** | **0.876** | **0.879** | **0.668** | **0.672** |

By event-to-background ratio:

| class | EBR | target | target_x_ctx | target_broad | target_broad_x_ctx | novelty_global | novelty_scene |
|---|---|---|---|---|---|---|---|
| babycry | -6dB | 0.962 | 0.963 | 0.931 | 0.927 | 0.683 | 0.711 |
| babycry | +0dB | 0.983 | 0.983 | 0.973 | 0.972 | 0.738 | 0.747 |
| babycry | +6dB | 0.987 | 0.987 | 0.977 | 0.976 | 0.744 | 0.749 |
| glassbreak | -6dB | 0.887 | 0.887 | 0.911 | 0.919 | 0.758 | 0.710 |
| glassbreak | +0dB | 0.941 | 0.941 | 0.962 | 0.974 | 0.728 | 0.734 |
| glassbreak | +6dB | 0.940 | 0.940 | 0.967 | 0.982 | 0.770 | 0.802 |
| gunshot | -6dB | 0.681 | 0.681 | 0.594 | 0.594 | 0.533 | 0.521 |
| gunshot | +0dB | 0.839 | 0.839 | 0.755 | 0.755 | 0.510 | 0.533 |
| gunshot | +6dB | 0.899 | 0.899 | 0.818 | 0.818 | 0.543 | 0.534 |

### Does the tagger tag the event? (10 s windows)

hit@t: event mixtures whose mapped AudioSet p reaches t in a window overlapping the event. top1/top5: rank of that class among all 527 in that window. bg/h@t: background-only windows reaching t per hour of background audio.

| class | mapping | median p | hit@0.1 | hit@0.2 | hit@0.5 | top1 | top5 | bg/h@0.1 | bg/h@0.2 | bg/h@0.5 |
|---|---|---|---|---|---|---|---|---|---|---|
| babycry | strict | 0.028 | 30.8% | 21.2% | 2.8% | 14.4% | 38.4% | 0.0 | 0.0 | 0.0 |
| babycry | broad | 0.031 | 31.2% | 21.2% | 2.8% | 15.2% | 40.8% | 0.0 | 0.0 | 0.0 |
| glassbreak | strict | 0.002 | 5.2% | 2.4% | 0.8% | 0.4% | 12.0% | 0.0 | 0.0 | 0.0 |
| glassbreak | broad | 0.227 | 75.6% | 55.6% | 13.6% | 48.0% | 85.6% | 12.0 | 4.8 | 0.5 |
| gunshot | strict | 0.002 | 5.6% | 0.8% | 0.0% | 4.0% | 16.0% | 0.0 | 0.0 | 0.0 |
| gunshot | broad | 0.003 | 6.4% | 0.8% | 0.0% | 4.0% | 17.6% | 0.0 | 0.0 | 0.0 |

hit@0.2 by EBR:

| class | mapping | -6dB | +0dB | +6dB |
|---|---|---|---|---|
| babycry | strict | 14.5% | 22.5% | 25.5% |
| babycry | broad | 14.5% | 22.5% | 25.5% |
| glassbreak | strict | 1.2% | 2.6% | 3.3% |
| glassbreak | broad | 46.3% | 56.4% | 63.3% |
| gunshot | strict | 0.0% | 2.3% | 0.0% |
| gunshot | broad | 0.0% | 2.3% | 0.0% |

Tags (p >= 0.2) that rise most with the event (event windows vs background windows):

- babycry: Animal 34% vs 2%; Baby cry, infant cry 21% vs 0%; Cat 21% vs 0%; Domestic animals, pets 21% vs 0%; Meow 16% vs 0%; Crying, sobbing 7% vs 0%
- glassbreak: Chink, clink 45% vs 1%; Glass 27% vs 0%; Breaking 18% vs 0%; Shatter 2% vs 0%; Coin (dropping) 2% vs 0%; Boat, Water vehicle 6% vs 4%
- gunshot: Arrow 4% vs 0%; Whip 1% vs 0%; Gunshot, gunfire 1% vs 0%; Fire 1% vs 0%; Stream 0% vs 0%; Chatter 0% vs 0%
`;export{e as t};