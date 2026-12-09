var e=`# Real-life review: event-level results (Strix 3.2)

Numbers from \`results.json\` in this folder, written by \`rsed real-life eval\`. Data: 98 YouTube recordings (99.8 min, 5909 windows of 2 s, hop 1 s), labelled and judged by the user in the review app (\`rsed review real-life\`). Recordings the user removed are not included, nor the 0 prepared but not yet labelled. Labels: \`research/real_life_labels/\`.

Rules (user decisions, 2026-12-01):
- A labelled hazard event counts as detected within D s (D = 5 s and 10 s) if a 2 s window that overlaps the event (or the 2 s after it) fires within D s of the label start. Delay = end of the first firing window minus the label start.
- **Class-aware recall@D**: the firing window is decided as the labelled hazard. Two pairs are not yet separable with the training data (alarm / siren, scream / adult crying): a window of the other class of the pair also counts if the labelled class scores >= 0.9 in that window (both high together).
- **Class-agnostic recall@D**: the firing window is decided as any hazard, i.e. an alert was raised.
- Precision = the user's verdicts on the alerts: ok / (ok + bad). Unsure and unjudged alerts are left out. Each verdict is stored under its alert onset. If a model change moved the onset by 1-2 s, the verdict is matched to the alert within 3 s with a common hazard.
- Window-level metrics are not reported. The application needs one timely alert per event, not an alert in every 2 s window.

## Event recall

| Hazard | Events | Hospital: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay | Home: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **all** | 353 | 206/353 (58%) | 223/353 (63%) | 241/353 (68%) | 254/353 (72%) | 2.1 s | 265/353 (75%) | 284/353 (80%) | 300/353 (85%) | 313/353 (89%) | 1.9 s |
| explosion | 66 | 46/66 (70%) | 49/66 (74%) | 52/66 (79%) | 55/66 (83%) | 1.3 s | 58/66 (88%) | 60/66 (91%) | 63/66 (95%) | 65/66 (98%) | 1.1 s |
| adult_cry | 63 | 29/63 (46%) | 31/63 (49%) | 29/63 (46%) | 31/63 (49%) | 3.0 s | 40/63 (63%) | 49/63 (78%) | 46/63 (73%) | 54/63 (86%) | 2.9 s |
| baby_cry | 56 | 30/56 (54%) | 36/56 (64%) | 44/56 (79%) | 47/56 (84%) | 3.0 s | 51/56 (91%) | 52/56 (93%) | 56/56 (100%) | 56/56 (100%) | 2.0 s |
| dog_bark | 52 | 44/52 (85%) | 46/52 (88%) | 47/52 (90%) | 48/52 (92%) | 1.1 s | 45/52 (87%) | 47/52 (90%) | 48/52 (92%) | 49/52 (94%) | 1.1 s |
| scream | 50 | 29/50 (58%) | 31/50 (62%) | 33/50 (66%) | 36/50 (72%) | 2.7 s | 33/50 (66%) | 36/50 (72%) | 40/50 (80%) | 42/50 (84%) | 2.4 s |
| glass_break | 44 | 9/44 (20%) | 9/44 (20%) | 16/44 (36%) | 16/44 (36%) | 2.2 s | 19/44 (43%) | 19/44 (43%) | 26/44 (59%) | 26/44 (59%) | 2.1 s |
| siren | 16 | 14/16 (88%) | 16/16 (100%) | 15/16 (94%) | 16/16 (100%) | 1.7 s | 14/16 (88%) | 16/16 (100%) | 16/16 (100%) | 16/16 (100%) | 1.7 s |
| alarm | 6 | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 1.1 s | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 0.8 s |

## Alert precision (user verdicts)

| Hazard | Hospital: ok / bad / unsure / unjudged | precision | Home: ok / bad / unsure / unjudged | precision |
|---|---|---|---|---|
| **all** | 244 / 40 / 12 / 79 | 244/284 (86%) | 278 / 63 / 10 / 87 | 278/341 (82%) |
| adult_cry | 87 / 19 / 3 / 18 | 87/106 (82%) | 117 / 17 / 1 / 27 | 117/134 (87%) |
| explosion | 80 / 15 / 0 / 18 | 80/95 (84%) | 104 / 17 / 2 / 13 | 104/121 (86%) |
| scream | 73 / 5 / 0 / 5 | 73/78 (94%) | 75 / 2 / 1 / 8 | 75/77 (97%) |
| dog_bark | 11 / 0 / 10 / 48 | 11/11 (100%) | 12 / 4 / 6 / 49 | 12/16 (75%) |
| baby_cry | 50 / 1 / 0 / 3 | 50/51 (98%) | 86 / 10 / 0 / 15 | 86/96 (90%) |
| siren | 24 / 1 / 0 / 0 | 24/25 (96%) | 26 / 1 / 0 / 2 | 26/27 (96%) |
| alarm | 15 / 3 / 0 / 0 | 15/18 (83%) | 14 / 0 / 0 / 1 | 14/14 (100%) |
| glass_break | 9 / 3 / 0 / 4 | 9/12 (75%) | 23 / 15 / 0 / 8 | 23/38 (61%) |

An alert can carry several hazards, so the per-hazard rows add up to more than the totals.

## How to read these numbers

- The recordings are film, TV and game clips chosen because they contain hazards, with background music and acted voices. Precision here says how often an alert on this kind of audio is right. It is not a false-alarm rate on ordinary background. For that, use the dataset numbers of the frozen model: 1.23 false alarms per hour on CochlScene Val hospital-like (hospital thresholds), 0.29 per hour on SINS test (home thresholds).
- There are few events per hazard (1 to 66), so per-hazard percentages move a lot with one event.
- Some clips (the VTV ones) were also used while developing the model, so they are not a clean test set.
`,t=`# Real-life review: event-level results (Strix 3.2)

Numbers from \`results.json\` in this folder, written by \`rsed real-life eval\`. Data: 98 YouTube recordings (99.8 min, 5909 windows of 2 s, hop 1 s), labelled and judged by the user in the review app (\`rsed review real-life\`). Recordings the user removed are not included, nor the 0 prepared but not yet labelled. Labels: \`research/real_life_labels/\`.

Rules (user decisions, 2026-12-01):
- A labelled hazard event counts as detected within D s (D = 5 s and 10 s) if a 2 s window that overlaps the event (or the 2 s after it) fires within D s of the label start. Delay = end of the first firing window minus the label start.
- **Class-aware recall@D**: the firing window is decided as the labelled hazard. Two pairs are not yet separable with the training data (alarm / siren, scream / adult crying): a window of the other class of the pair also counts if the labelled class scores >= 0.9 in that window (both high together).
- **Class-agnostic recall@D**: the firing window is decided as any hazard, i.e. an alert was raised.
- Precision = the user's verdicts on the alerts: ok / (ok + bad). Unsure and unjudged alerts are left out. Each verdict is stored under its alert onset. If a model change moved the onset by 1-2 s, the verdict is matched to the alert within 3 s with a common hazard.
- Window-level metrics are not reported. The application needs one timely alert per event, not an alert in every 2 s window.

## Event recall

| Hazard | Events | Hospital: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay | Home: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **all** | 353 | 200/353 (57%) | 217/353 (61%) | 238/353 (67%) | 250/353 (71%) | 2.2 s | 263/353 (75%) | 281/353 (80%) | 298/353 (84%) | 310/353 (88%) | 1.8 s |
| explosion | 66 | 44/66 (67%) | 48/66 (73%) | 50/66 (76%) | 53/66 (80%) | 1.2 s | 58/66 (88%) | 60/66 (91%) | 63/66 (95%) | 65/66 (98%) | 1.1 s |
| adult_cry | 63 | 27/63 (43%) | 29/63 (46%) | 28/63 (44%) | 30/63 (48%) | 3.0 s | 37/63 (59%) | 46/63 (73%) | 44/63 (70%) | 51/63 (81%) | 2.5 s |
| baby_cry | 56 | 29/56 (52%) | 34/56 (61%) | 45/56 (80%) | 47/56 (84%) | 3.0 s | 50/56 (89%) | 51/56 (91%) | 55/56 (98%) | 55/56 (98%) | 2.0 s |
| dog_bark | 52 | 45/52 (87%) | 47/52 (90%) | 47/52 (90%) | 48/52 (92%) | 1.0 s | 46/52 (88%) | 48/52 (92%) | 48/52 (92%) | 49/52 (94%) | 1.0 s |
| scream | 50 | 27/50 (54%) | 29/50 (58%) | 33/50 (66%) | 36/50 (72%) | 2.7 s | 33/50 (66%) | 35/50 (70%) | 40/50 (80%) | 42/50 (84%) | 2.4 s |
| glass_break | 44 | 9/44 (20%) | 9/44 (20%) | 15/44 (34%) | 15/44 (34%) | 2.5 s | 20/44 (45%) | 20/44 (45%) | 27/44 (61%) | 27/44 (61%) | 2.1 s |
| siren | 16 | 14/16 (88%) | 16/16 (100%) | 15/16 (94%) | 16/16 (100%) | 2.1 s | 14/16 (88%) | 16/16 (100%) | 16/16 (100%) | 16/16 (100%) | 1.7 s |
| alarm | 6 | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 1.1 s | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 5/6 (83%) | 0.8 s |

## Alert precision (user verdicts)

| Hazard | Hospital: ok / bad / unsure / unjudged | precision | Home: ok / bad / unsure / unjudged | precision |
|---|---|---|---|---|
| **all** | 238 / 36 / 10 / 88 | 238/274 (87%) | 272 / 63 / 9 / 94 | 272/335 (81%) |
| adult_cry | 82 / 17 / 0 / 24 | 82/99 (83%) | 115 / 16 / 1 / 29 | 115/131 (88%) |
| explosion | 80 / 12 / 0 / 14 | 80/92 (87%) | 101 / 20 / 1 / 13 | 101/121 (83%) |
| scream | 69 / 5 / 0 / 10 | 69/74 (93%) | 73 / 2 / 1 / 10 | 73/75 (97%) |
| dog_bark | 11 / 0 / 10 / 50 | 11/11 (100%) | 11 / 4 / 6 / 48 | 11/15 (73%) |
| baby_cry | 45 / 1 / 0 / 5 | 45/46 (98%) | 85 / 10 / 0 / 18 | 85/95 (89%) |
| siren | 25 / 1 / 0 / 1 | 25/26 (96%) | 24 / 1 / 0 / 3 | 24/25 (96%) |
| alarm | 14 / 3 / 0 / 2 | 14/17 (82%) | 15 / 0 / 0 / 2 | 15/15 (100%) |
| glass_break | 8 / 4 / 0 / 4 | 8/12 (67%) | 22 / 15 / 0 / 10 | 22/37 (59%) |

An alert can carry several hazards, so the per-hazard rows add up to more than the totals.

## How to read these numbers

- The recordings are film, TV and game clips chosen because they contain hazards, with background music and acted voices. Precision here says how often an alert on this kind of audio is right. It is not a false-alarm rate on ordinary background. For that, use the dataset numbers of the frozen model: 1.23 false alarms per hour on CochlScene Val hospital-like (hospital thresholds), 0.29 per hour on SINS test (home thresholds).
- There are few events per hazard (1 to 66), so per-hazard percentages move a lot with one event.
- Some clips (the VTV ones) were also used while developing the model, so they are not a clean test set.
`,n=`# Real-life review: event-level results (Tyto 3.2)

Numbers from \`results.json\` in this folder, written by \`rsed real-life eval\`. Data: 98 YouTube recordings (99.8 min, 5909 windows of 2 s, hop 1 s), labelled and judged by the user in the review app (\`rsed review real-life\`). Recordings the user removed are not included, nor the 0 prepared but not yet labelled. Labels: \`research/real_life_labels/\`.

Rules (user decisions, 2026-12-01):
- A labelled hazard event counts as detected within D s (D = 5 s and 10 s) if a 2 s window that overlaps the event (or the 2 s after it) fires within D s of the label start. Delay = end of the first firing window minus the label start.
- **Class-aware recall@D**: the firing window is decided as the labelled hazard. Two pairs are not yet separable with the training data (alarm / siren, scream / adult crying): a window of the other class of the pair also counts if the labelled class scores >= 0.9 in that window (both high together).
- **Class-agnostic recall@D**: the firing window is decided as any hazard, i.e. an alert was raised.
- Precision = the user's verdicts on the alerts: ok / (ok + bad). Unsure and unjudged alerts are left out. Each verdict is stored under its alert onset. If a model change moved the onset by 1-2 s, the verdict is matched to the alert within 3 s with a common hazard.
- Window-level metrics are not reported. The application needs one timely alert per event, not an alert in every 2 s window.

## Event recall

| Hazard | Events | Hospital: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay | Home: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **all** | 353 | 117/353 (33%) | 146/353 (41%) | 159/353 (45%) | 184/353 (52%) | 3.0 s | 208/353 (59%) | 228/353 (65%) | 247/353 (70%) | 262/353 (74%) | 2.1 s |
| explosion | 66 | 16/66 (24%) | 18/66 (27%) | 23/66 (35%) | 27/66 (41%) | 2.6 s | 37/66 (56%) | 41/66 (62%) | 47/66 (71%) | 50/66 (76%) | 1.7 s |
| adult_cry | 63 | 10/63 (16%) | 13/63 (21%) | 12/63 (19%) | 16/63 (25%) | 4.7 s | 27/63 (43%) | 33/63 (52%) | 29/63 (46%) | 36/63 (57%) | 3.8 s |
| baby_cry | 56 | 28/56 (50%) | 33/56 (59%) | 47/56 (84%) | 49/56 (88%) | 3.0 s | 47/56 (84%) | 49/56 (88%) | 52/56 (93%) | 53/56 (95%) | 1.7 s |
| dog_bark | 52 | 35/52 (67%) | 41/52 (79%) | 41/52 (79%) | 45/52 (87%) | 2.0 s | 44/52 (85%) | 47/52 (90%) | 49/52 (94%) | 50/52 (96%) | 1.9 s |
| scream | 50 | 17/50 (34%) | 24/50 (48%) | 22/50 (44%) | 27/50 (54%) | 3.0 s | 40/50 (80%) | 42/50 (84%) | 43/50 (86%) | 44/50 (88%) | 1.9 s |
| glass_break | 44 | 0/44 (0%) | 0/44 (0%) | 1/44 (2%) | 1/44 (2%) | - | 7/44 (16%) | 7/44 (16%) | 11/44 (25%) | 11/44 (25%) | 2.6 s |
| siren | 16 | 9/16 (56%) | 13/16 (81%) | 10/16 (62%) | 15/16 (94%) | 3.6 s | 4/16 (25%) | 6/16 (38%) | 12/16 (75%) | 13/16 (81%) | 3.4 s |
| alarm | 6 | 2/6 (33%) | 4/6 (67%) | 3/6 (50%) | 4/6 (67%) | 6.2 s | 2/6 (33%) | 3/6 (50%) | 4/6 (67%) | 5/6 (83%) | 6.1 s |

## Alert precision (user verdicts)

| Hazard | Hospital: ok / bad / unsure / unjudged | precision | Home: ok / bad / unsure / unjudged | precision |
|---|---|---|---|---|
| **all** | 119 / 14 / 3 / 117 | 119/133 (89%) | 162 / 15 / 2 / 139 | 162/177 (92%) |
| adult_cry | 61 / 10 / 2 / 44 | 61/71 (86%) | 75 / 9 / 0 / 54 | 75/84 (89%) |
| scream | 52 / 9 / 1 / 17 | 52/61 (85%) | 92 / 8 / 1 / 49 | 92/100 (92%) |
| dog_bark | 6 / 0 / 0 / 48 | 6/6 (100%) | 10 / 0 / 1 / 53 | 10/10 (100%) |
| siren | 17 / 2 / 1 / 26 | 17/19 (89%) | 12 / 1 / 0 / 8 | 12/13 (92%) |
| baby_cry | 25 / 6 / 0 / 4 | 25/31 (81%) | 45 / 4 / 0 / 15 | 45/49 (92%) |
| explosion | 24 / 3 / 0 / 6 | 24/27 (89%) | 49 / 3 / 0 / 14 | 49/52 (94%) |
| alarm | 4 / 2 / 0 / 3 | 4/6 (67%) | 4 / 1 / 0 / 1 | 4/5 (80%) |
| glass_break | 0 / 0 / 0 / 0 | - | 8 / 1 / 0 / 8 | 8/9 (89%) |

An alert can carry several hazards, so the per-hazard rows add up to more than the totals.

## How to read these numbers

- The recordings are film, TV and game clips chosen because they contain hazards, with background music and acted voices. Precision here says how often an alert on this kind of audio is right. It is not a false-alarm rate on ordinary background. For that, use the dataset numbers of the frozen model: 1.23 false alarms per hour on CochlScene Val hospital-like (hospital thresholds), 0.37 per hour on SINS test (home thresholds).
- There are few events per hazard (1 to 66), so per-hazard percentages move a lot with one event.
- Some clips (the VTV ones) were also used while developing the model, so they are not a clean test set.
`;export{t as n,e as r,n as t};