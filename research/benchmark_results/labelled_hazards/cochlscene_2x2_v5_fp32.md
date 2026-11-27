# CochlScene: baseline v2's method on many places, full band (MN04 fp32, 2 s, N-shots)

CochlScene check of baseline v2's method (MN04 fp32, 2 s windows, N-shots), full band. The 2x2 experiment:
thresholds re-chosen on CochlScene Train {all 13 scenes, hospital-like scenes} and scored on CochlScene Test
{all, hospital-like}; plus no calibration (generic thresholds from TUT ASC dev). AudioSet classes and k-of-n rules
always come from TUT ASC dev (full band). CochlScene Test is the project's final test set: nothing is chosen on it.

Cells: recall per loudness band (near +20/+30 dB, mid +6/+10 dB, very far 0 dB) and false alarms per hour on CochlScene Test backgrounds (count, hours). Fire is a bonus (not in the recall).

## Summary (2026-11-27)
- **Without calibration the generic thresholds do not hold on CochlScene:** about 80 % near recall but 4.4-7.5
  false alarms per hour (fireworks 54, siren 34 in 21 h; worst scene SubwayStation 16/h). Calibrating to the
  environment is required, as on SINS.
- **2x2 at 1/h (near recall / FA per hour):** tuned on hospital-like -> tested on hospital-like **60 % / 0.76**;
  tuned on all scenes -> hospital-like 54 % / 0.76; hospital-like -> all scenes 57 % / 2.58; all -> all 51 % / 1.03.
  Tuning on the target environment gains about 6 points at the same false-alarm rate; thresholds tuned on the
  hospital-like scenes do not transfer to other places (2.5x the false alarms elsewhere).
- At 0.5/h: hospital-like -> hospital-like 54 % near, 0.45 FA/h (3 in 6.6 h).
- Per hazard (hospital-like -> hospital-like, 1/h, near): explosion 100 % (few clips), baby cry 92 %, alarm 83 %,
  dog bark 67 %, siren 67 %, glass break 57 %, fireworks 51 %, scream 45 %; fire (bonus) 12 %.
- Calibrating on all scenes costs siren (47 %) and dog bark (29 %): streets contain sirens and dogs, which push
  those thresholds up.
- Caveats: CochlScene is 10 s clips from many recorders, so this is calibration to an environment type, not to one
  install; only 6.6 h of hospital-like test background (a handful of false alarms).

## Results

| budget | thresholds chosen on | tested on | near | mid | very far | FA per hour (count) | worst scene FA/h | fire near (bonus) |
|---|---|---|---|---|---|---|---|---|
| 1/h | none (generic ASC thresholds) | all scenes | **79%** | 47% | 23% | 7.49 (160, 21.4 h) | SubwayStation 16.31 | 7% |
| 1/h | none (generic ASC thresholds) | hospital-like | **81%** | 49% | 19% | 6.66 (44, 6.6 h) | CrowdedIndoor 13.38 | 6% |
| 1/h | CochlScene Train, all scenes (169 h) | all scenes | **51%** | 21% | 9% | 1.03 (22, 21.4 h) | CrowdedIndoor 3.04 | 10% |
| 1/h | CochlScene Train, all scenes (169 h) | hospital-like | **54%** | 24% | 6% | 0.76 (5, 6.6 h) | CrowdedIndoor 3.04 | 6% |
| 1/h | CochlScene Train, hospital-like (52 h) | all scenes | **57%** | 26% | 14% | 2.58 (55, 21.4 h) | ResidentialArea 6.20 | 19% |
| 1/h | CochlScene Train, hospital-like (52 h) | hospital-like | **60%** | 27% | 9% | 0.76 (5, 6.6 h) | CrowdedIndoor 3.04 | 12% |
| 0.5/h | none (generic ASC thresholds) | all scenes | **75%** | 42% | 22% | 5.43 (116, 21.4 h) | SubwayStation 14.50 | 5% |
| 0.5/h | none (generic ASC thresholds) | hospital-like | **76%** | 44% | 18% | 4.39 (29, 6.6 h) | CrowdedIndoor 7.30 | 2% |
| 0.5/h | CochlScene Train, all scenes (169 h) | all scenes | **49%** | 19% | 5% | 0.47 (10, 21.4 h) | Street 1.87 | 6% |
| 0.5/h | CochlScene Train, all scenes (169 h) | hospital-like | **53%** | 19% | 4% | 0.30 (2, 6.6 h) | CrowdedIndoor 1.22 | 6% |
| 0.5/h | CochlScene Train, hospital-like (52 h) | all scenes | **53%** | 22% | 10% | 0.94 (20, 21.4 h) | Street 1.87 | 5% |
| 0.5/h | CochlScene Train, hospital-like (52 h) | hospital-like | **54%** | 22% | 7% | 0.45 (3, 6.6 h) | CrowdedIndoor 1.82 | 4% |

## Per hazard, budget 1/h: near recall / false alarms

| hazard | none → all scenes | none → hospital-like | CochlScene Train, all scenes → all scenes | CochlScene Train, all scenes → hospital-like | CochlScene Train, hospital-like → all scenes | CochlScene Train, hospital-like → hospital-like |
|---|---|---|---|---|---|---|
| explosion | 50% / 0 | 100% / 0 | 58% / 0 | 100% / 0 | 92% / 11 | 100% / 0 |
| glass_break | 71% / 13 | 77% / 5 | 59% / 4 | 64% / 0 | 54% / 1 | 57% / 0 |
| scream | 71% / 19 | 69% / 12 | 49% / 1 | 46% / 0 | 43% / 1 | 45% / 0 |
| alarm | 56% / 15 | 92% / 0 | 41% / 1 | 83% / 0 | 47% / 6 | 83% / 0 |
| baby_cry | 92% / 11 | 100% / 7 | 82% / 6 | 92% / 4 | 82% / 6 | 92% / 4 |
| siren | 83% / 34 | 83% / 1 | 50% / 2 | 47% / 0 | 74% / 12 | 67% / 0 |
| fire (bonus) | 7% / 2 | 6% / 0 | 10% / 4 | 6% / 0 | 19% / 14 | 12% / 0 |
| fireworks | 89% / 54 | 87% / 17 | 56% / 1 | 56% / 1 | 48% / 1 | 51% / 1 |
| dog_bark | 88% / 17 | 83% / 4 | 35% / 3 | 29% / 0 | 68% / 3 | 67% / 0 |

## Per hazard, budget 0.5/h: near recall / false alarms

| hazard | none → all scenes | none → hospital-like | CochlScene Train, all scenes → all scenes | CochlScene Train, all scenes → hospital-like | CochlScene Train, hospital-like → all scenes | CochlScene Train, hospital-like → hospital-like |
|---|---|---|---|---|---|---|
| explosion | 50% / 0 | 100% / 0 | 50% / 0 | 100% / 0 | 75% / 2 | 100% / 0 |
| glass_break | 70% / 13 | 77% / 5 | 51% / 1 | 52% / 0 | 47% / 1 | 52% / 0 |
| scream | 63% / 4 | 64% / 2 | 42% / 0 | 46% / 0 | 37% / 0 | 42% / 0 |
| alarm | 50% / 10 | 83% / 0 | 35% / 0 | 75% / 0 | 35% / 1 | 75% / 0 |
| baby_cry | 88% / 9 | 92% / 6 | 65% / 1 | 83% / 1 | 82% / 5 | 92% / 3 |
| siren | 79% / 22 | 72% / 0 | 36% / 2 | 33% / 0 | 73% / 6 | 67% / 0 |
| fire (bonus) | 5% / 2 | 2% / 0 | 6% / 4 | 6% / 0 | 5% / 4 | 4% / 0 |
| fireworks | 89% / 54 | 87% / 17 | 36% / 1 | 44% / 1 | 29% / 0 | 30% / 0 |
| dog_bark | 82% / 4 | 71% / 0 | 74% / 1 | 65% / 0 | 79% / 1 | 68% / 0 |
