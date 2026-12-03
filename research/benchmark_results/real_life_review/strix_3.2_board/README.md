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
