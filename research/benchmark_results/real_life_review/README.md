# Real-life review: event-level results (Strix 3.1)

Produced by `scripts/real_life_event_eval.py`. Data: 22 YouTube recordings (47.7 min, 2848 windows of 2 s, hop 1 s), labelled and judged by the user in `tools/real_life_review`. Recordings the user removed are not included. Labels: `research/real_life_labels/`.

Rules (user decisions, 2026-12-01):
- A labelled hazard counts as detected if an alert of its hazard starts within 5 s of the label start. Delay = end of the first firing 2 s window minus the label start, so about 2 s is the smallest possible delay.
- Alarm and siren stay separate hazards. Until there is training data that separates them, an alert of the other class also counts if the labelled class scores >= 0.9 in the firing window (both classes high together).
- Precision = the user's verdicts on the alerts: ok / (ok + bad). Unsure and unjudged alerts are left out. Each verdict is stored under its alert onset. If a model change moved the onset by 1-2 s, the verdict is matched to the alert within 3 s with a common hazard.
- Window-level metrics are not reported. The application needs one timely alert per event, not an alert in every 2 s window.

## Event recall

| Hazard | Events | Hospital thresholds: <= 5 s | any time | median delay | Home thresholds: <= 5 s | any time | median delay |
|---|---|---|---|---|---|---|---|
| **all** | 75 | 37/75 (49%) | 46/75 (61%) | 2.5 s | 49/75 (65%) | 58/75 (77%) | 2.0 s |
| adult_cry | 34 | 11/34 (32%) | 16/34 (47%) | 2.6 s | 20/34 (59%) | 25/34 (74%) | 2.1 s |
| scream | 19 | 10/19 (53%) | 11/19 (58%) | 2.9 s | 11/19 (58%) | 12/19 (63%) | 2.8 s |
| siren | 10 | 8/10 (80%) | 10/10 (100%) | 2.5 s | 8/10 (80%) | 10/10 (100%) | 2.0 s |
| alarm | 5 | 4/5 (80%) | 5/5 (100%) | 1.0 s | 4/5 (80%) | 5/5 (100%) | 0.5 s |
| explosion | 3 | 2/3 (67%) | 2/3 (67%) | 1.1 s | 2/3 (67%) | 2/3 (67%) | 1.1 s |
| dog_bark | 2 | 2/2 (100%) | 2/2 (100%) | 2.1 s | 2/2 (100%) | 2/2 (100%) | 2.1 s |
| baby_cry | 1 | 0/1 (0%) | 0/1 (0%) | - | 1/1 (100%) | 1/1 (100%) | 1.8 s |
| glass_break | 1 | 0/1 (0%) | 0/1 (0%) | - | 1/1 (100%) | 1/1 (100%) | 2.7 s |

## Alert precision (user verdicts)

| Hazard | Hospital: ok / bad / unsure / unjudged | precision | Home: ok / bad / unsure / unjudged | precision |
|---|---|---|---|---|
| **all** | 67 / 11 / 2 / 3 | 67/78 (86%) | 82 / 30 / 1 / 16 | 82/112 (73%) |
| adult_cry | 35 / 3 / 2 / 2 | 35/38 (92%) | 49 / 13 / 0 / 6 | 49/62 (79%) |
| scream | 22 / 2 / 0 / 1 | 22/24 (92%) | 32 / 3 / 1 / 0 | 32/35 (91%) |
| siren | 21 / 3 / 0 / 0 | 21/24 (88%) | 20 / 1 / 0 / 2 | 20/21 (95%) |
| alarm | 13 / 2 / 0 / 0 | 13/15 (87%) | 12 / 0 / 0 / 1 | 12/12 (100%) |
| explosion | 2 / 2 / 0 / 0 | 2/4 (50%) | 2 / 2 / 0 / 0 | 2/4 (50%) |
| baby_cry | 3 / 0 / 0 / 1 | 3/3 (100%) | 32 / 9 / 0 / 6 | 32/41 (78%) |
| dog_bark | 3 / 0 / 0 / 0 | 3/3 (100%) | 4 / 1 / 0 / 1 | 4/5 (80%) |
| fireworks | 0 / 0 / 0 / 0 | - | 1 / 0 / 0 / 0 | 1/1 (100%) |
| glass_break | 0 / 0 / 0 / 0 | - | 1 / 9 / 0 / 2 | 1/10 (10%) |

An alert can carry several hazards, so the per-hazard rows add up to more than the totals.

## How to read these numbers

- The recordings are film, TV and game clips chosen because they contain hazards, with background music and acted voices. Precision here says how often an alert on this kind of audio is right. It is not a false-alarm rate on ordinary background. For that, use the frozen numbers: 1.23 false alarms per hour on CochlScene Val hospital-like (hospital thresholds), 0.44 per hour on SINS test (home thresholds).
- There are few events per hazard (1-34), so per-hazard percentages move a lot with one event.
- Some clips (the VTV ones) were also used while developing the model, so they are not a clean test set.
