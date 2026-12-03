# Real-life review: event-level results (Strix 3.2)

Numbers from `results.json` in this folder, written by `rsed real-life eval`. Data: 98 YouTube recordings (99.8 min, 5909 windows of 2 s, hop 1 s), labelled and judged by the user in the review app (`rsed review real-life`). Recordings the user removed are not included, nor the 0 prepared but not yet labelled. Labels: `research/real_life_labels/`.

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
