# Real-life review: event-level results (Strix 3.1)

Produced by `scripts/real_life_event_eval.py`. Data: 98 YouTube recordings (99.8 min, 5909 windows of 2 s, hop 1 s), labelled and judged by the user in `tools/real_life_review`. Recordings the user removed are not included, nor the 0 prepared but not yet labelled. Labels: `research/real_life_labels/`.

Rules (user decisions, 2026-12-01):
- A labelled hazard counts as detected if an alert of its hazard starts within 5 s of the label start. Delay = end of the first firing 2 s window minus the label start, so about 2 s is the smallest possible delay.
- Alarm and siren stay separate hazards. Until there is training data that separates them, an alert of the other class also counts if the labelled class scores >= 0.9 in the firing window (both classes high together).
- Precision = the user's verdicts on the alerts: ok / (ok + bad). Unsure and unjudged alerts are left out. Each verdict is stored under its alert onset. If a model change moved the onset by 1-2 s, the verdict is matched to the alert within 3 s with a common hazard.
- Window-level metrics are not reported. The application needs one timely alert per event, not an alert in every 2 s window.

## Event recall

| Hazard | Events | Hospital thresholds: <= 5 s | any time | median delay | Home thresholds: <= 5 s | any time | median delay |
|---|---|---|---|---|---|---|---|
| **all** | 351 | 194/351 (55%) | 224/351 (64%) | 2.3 s | 258/351 (74%) | 283/351 (81%) | 2.0 s |
| adult_cry | 63 | 26/63 (41%) | 33/63 (52%) | 3.1 s | 39/63 (62%) | 49/63 (78%) | 2.8 s |
| baby_cry | 56 | 30/56 (54%) | 38/56 (68%) | 3.0 s | 51/56 (91%) | 53/56 (95%) | 2.0 s |
| dog_bark | 52 | 44/52 (85%) | 47/52 (90%) | 1.1 s | 45/52 (87%) | 48/52 (92%) | 1.1 s |
| scream | 49 | 26/49 (53%) | 28/49 (57%) | 2.7 s | 30/49 (61%) | 32/49 (65%) | 2.5 s |
| explosion | 47 | 35/47 (74%) | 38/47 (81%) | 1.3 s | 41/47 (87%) | 43/47 (91%) | 1.1 s |
| glass_break | 44 | 9/44 (20%) | 9/44 (20%) | 2.2 s | 19/44 (43%) | 19/44 (43%) | 2.1 s |
| fireworks | 18 | 5/18 (28%) | 9/18 (50%) | 2.1 s | 14/18 (78%) | 17/18 (94%) | 1.5 s |
| siren | 16 | 14/16 (88%) | 16/16 (100%) | 1.7 s | 14/16 (88%) | 16/16 (100%) | 1.7 s |
| alarm | 6 | 5/6 (83%) | 6/6 (100%) | 1.1 s | 5/6 (83%) | 6/6 (100%) | 0.8 s |

## Alert precision (user verdicts)

| Hazard | Hospital: ok / bad / unsure / unjudged | precision | Home: ok / bad / unsure / unjudged | precision |
|---|---|---|---|---|
| **all** | 245 / 40 / 12 / 69 | 245/285 (86%) | 284 / 71 / 10 / 82 | 284/355 (80%) |
| adult_cry | 86 / 19 / 3 / 19 | 86/105 (82%) | 116 / 17 / 1 / 28 | 116/133 (87%) |
| explosion | 77 / 14 / 0 / 0 | 77/91 (85%) | 90 / 23 / 0 / 2 | 90/113 (80%) |
| scream | 73 / 5 / 0 / 5 | 73/78 (94%) | 76 / 2 / 1 / 6 | 76/78 (97%) |
| dog_bark | 5 / 0 / 10 / 54 | 5/5 (100%) | 6 / 4 / 6 / 55 | 6/10 (60%) |
| baby_cry | 50 / 1 / 0 / 3 | 50/51 (98%) | 86 / 10 / 0 / 15 | 86/96 (90%) |
| siren | 24 / 1 / 0 / 0 | 24/25 (96%) | 26 / 1 / 0 / 2 | 26/27 (96%) |
| fireworks | 18 / 1 / 0 / 1 | 18/19 (95%) | 65 / 4 / 2 / 2 | 65/69 (94%) |
| alarm | 15 / 3 / 0 / 0 | 15/18 (83%) | 14 / 0 / 0 / 1 | 14/14 (100%) |
| glass_break | 10 / 3 / 0 / 3 | 10/13 (77%) | 24 / 15 / 0 / 7 | 24/39 (62%) |

An alert can carry several hazards, so the per-hazard rows add up to more than the totals.

## How to read these numbers

- The recordings are film, TV and game clips chosen because they contain hazards, with background music and acted voices. Precision here says how often an alert on this kind of audio is right. It is not a false-alarm rate on ordinary background. For that, use the frozen numbers: 1.23 false alarms per hour on CochlScene Val hospital-like (hospital thresholds), 0.44 per hour on SINS test (home thresholds).
- There are few events per hazard (1 to 63), so per-hazard percentages move a lot with one event.
- Some clips (the VTV ones) were also used while developing the model, so they are not a clean test set.
