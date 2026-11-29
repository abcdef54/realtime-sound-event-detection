# Generation 2 heads: a linear head for every hazard, FP32 vs int8 (ESP32-S3)

Fire disabled (8 hazards). Heads: linear, on the pooled block features + the detectors' AudioSet logits, trained on CochlScene Train (strix_compact_train recipe) for the 7 hazards with training events; baby cry always uses its AudioSet output (no training events). int8 = the exact board feature models (`exports/features`, TFLite Micro reference kernels, bit-exact with the board), heads in float on the dequantised int8 features. Every variant recalibrates all thresholds on its own scores over the first 24 h of SINS (0.5 false alarms per hour per branch, split over 8 hazards) and keeps the k-of-n rules and fallback of Strix 1 / Tyto 1. Test: 13.58 h of home background and the SINS mixtures. Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream).

| Model | Variant | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | FP32, heads: glass break, scream | 63.6% | 20.9% | 5.9% | 5 | 0.37 |
| Tyto | FP32, heads: all 7 | 59.9% | 21.7% | 5.6% | 3 | 0.22 |
| Tyto | int8, heads: glass break, scream | 59.9% | 20.1% | 7.9% | 10 | 0.74 |
| Tyto | int8, heads: all 7 | 59.4% | 19.5% | 4.2% | 4 | 0.29 |
| Tyto | int8, heads: glass break, scream (heads trained on int8) | 60.2% | 20.1% | 7.9% | 13 | 0.96 |
| Tyto | int8, heads: all 7 (heads trained on int8) | 61.6% | 22.1% | 6.5% | 7 | 0.52 |
| Strix | FP32, heads: glass break, scream | 77.3% | 39.8% | 17.2% | 7 | 0.52 |
| Strix | FP32, heads: all 7 | 76.9% | 39.3% | 10.7% | 7 | 0.52 |
| Strix | int8, heads: glass break, scream | 74.0% | 35.7% | 13.0% | 7 | 0.52 |
| Strix | int8, heads: all 7 | 73.5% | 36.2% | 7.3% | 6 | 0.44 |
| Strix | int8, heads: glass break, scream (heads trained on int8) | 75.1% | 36.2% | 13.6% | 7 | 0.52 |
| Strix | int8, heads: all 7 (heads trained on int8) | 72.8% | 35.6% | 8.8% | 5 | 0.37 |

## Loud recall per hazard (false alarms in brackets)

| Model | Hazard | FP32, heads: glass break, scream | FP32, heads: all 7 | int8, heads: glass break, scream | int8, heads: all 7 | int8, heads: glass break, scream (heads trained on int8) | int8, heads: all 7 (heads trained on int8) |
|---|---|---:|---:|---:|---:|---:|---:|
| Tyto | explosion | 91.7% (0) | 83.3% (0) | 83.3% (0) | 66.7% (0) | 83.3% (0) | 66.7% (0) |
| Tyto | glass_break | 31.7% (1) | 31.7% (1) | 35.5% (1) | 35.5% (1) | 39.2% (1) | 39.2% (1) |
| Tyto | scream | 79.1% (1) | 79.1% (1) | 75.3% (1) | 75.3% (1) | 73.1% (4) | 73.1% (4) |
| Tyto | alarm | 32.4% (1) | 50.0% (0) | 35.3% (4) | 52.9% (0) | 35.3% (4) | 50.0% (0) |
| Tyto | baby_cry (no head) | 52.5% (1) | 52.5% (1) | 52.5% (2) | 52.5% (2) | 52.5% (2) | 52.5% (2) |
| Tyto | siren | 84.0% (0) | 50.0% (0) | 89.4% (0) | 52.1% (0) | 89.4% (0) | 61.7% (0) |
| Tyto | fireworks | 74.3% (1) | 66.4% (0) | 68.6% (1) | 57.9% (0) | 68.6% (1) | 56.4% (0) |
| Tyto | dog_bark | 69.1% (0) | 72.8% (0) | 51.2% (1) | 77.2% (0) | 51.2% (1) | 83.3% (0) |
| Strix | explosion | 83.3% (0) | 58.3% (1) | 100.0% (0) | 75.0% (0) | 100.0% (0) | 41.7% (0) |
| Strix | glass_break | 67.2% (3) | 67.2% (3) | 58.1% (1) | 58.1% (1) | 65.6% (1) | 65.6% (1) |
| Strix | scream | 80.8% (1) | 80.8% (1) | 89.0% (2) | 89.0% (2) | 86.3% (2) | 86.3% (2) |
| Strix | alarm | 41.2% (0) | 58.8% (0) | 52.9% (0) | 64.7% (0) | 52.9% (0) | 73.5% (1) |
| Strix | baby_cry (no head) | 85.0% (0) | 85.0% (0) | 57.5% (0) | 57.5% (0) | 57.5% (0) | 57.5% (0) |
| Strix | siren | 94.7% (2) | 92.6% (2) | 95.7% (4) | 90.4% (3) | 95.7% (4) | 78.7% (1) |
| Strix | fireworks | 74.3% (0) | 72.9% (0) | 72.1% (0) | 60.7% (0) | 72.1% (0) | 56.4% (0) |
| Strix | dog_bark | 82.7% (1) | 81.5% (0) | 71.0% (0) | 80.9% (0) | 71.0% (0) | 82.7% (0) |

Loud events per hazard: explosion 12, glass break 186, scream 182, alarm 34, baby cry 40, siren 94, fireworks 140, dog bark 162. Hazards with few events (explosion, alarm, baby cry) swing by several points for one or two events.

## What it shows

- **Heads for all 7 hazards do not help overall,** in FP32 or in int8. Loud recall is about the same or 0.5–2 points lower, 0 dB recall drops (Strix 17.2 → 10.7% in FP32), and false alarms fall slightly. Per hazard the effect is mixed:
  - heads help **alarm** (Strix FP32 41 → 59%, int8 53 → 65–74%) and recover **dog bark** in int8 (71 → 81–83%);
  - they hurt **siren** (int8-trained: 96 → 79%), **fireworks** (72 → 56–61%) and **explosion** (only 12 events).
  - Choosing a head per hazard from these SINS numbers would tune on the test set, so any per-hazard choice must be made on CochlScene Val, as it was for Generation 1.
- **Training the heads on the int8 features helps a little, where heads are used.** Strix glass break recovers from 58.1% to 65.6% (FP32 67.2%). The glass break + scream variant goes from 74.0 to 75.1% loud with the same 7 false alarms. Tyto glass break goes from 35.5 to 39.2%.
- **The best int8 Strix here is heads for glass break + scream, trained on int8: 75.1 / 36.2 / 13.6% with 7 false alarms (0.52/h).** The same variant in FP32 gives 77.3 / 39.8 / 17.2% with 7 false alarms. So int8 costs about 2 / 4 / 4 points and no false alarms.
- **The int8 calibration set moves the trade-off between hazards.** Compared with the first int8 run (`strix_int8_board_24h.md`: neutral calibration, heads inside the int8 graph, fire still on), the new calibration with hazard sounds:
  - cuts Strix's false alarms from 13 to 7;
  - but raises the int8 background scores of baby cry, dog bark and alarm. Their 24 h thresholds rise (baby cry 0.086 → 0.245) and their recall falls (baby cry 77.5 → 57.5%, dog bark 79.6 → 71.0%, alarm 61.8 → 52.9%).
  - The two runs also differ in the fire budget and where the heads run, so this comparison is indicative. Choosing the calibration set is itself a lever, and could be selected on CochlScene Val.
- **Baby cry (no head, 40 events) is the largest single int8 loss for Strix:** 85.0% in FP32 against 57.5% in int8 with this calibration.

## Choosing heads per hazard on validation

The Generation 1 rule keeps a hazard's head when its average precision on the CochlScene user hold-out beats the hazard's AudioSet columns (`select` stage, heads refit on the training users only; `gen2_heads/validation_selection.json`). **On that hold-out the head wins for every hazard,** in FP32 and in int8, for both models. For Strix int8 the AP of head vs AudioSet is: explosion 0.320 vs 0.277, alarm 0.558 vs 0.202, siren 0.507 vs 0.201, fireworks 0.571 vs 0.482, dog bark 0.743 vs 0.574. So the rule selects "heads: all 7", which is worse on the SINS home test than heads for glass break and scream only.

The heads are trained and validated on the same kind of data (FSD50K dev events mixed into CochlScene scenes), so the hold-out cannot show where they fail on a home recording. Adding only the heads that look better on SINS (alarm, dog bark) would be a choice made on the test set. A fair per-hazard choice needs validation data that resembles the deployment site, for example training events mixed into the site's own first 24 h.

## Heads for glass break, scream, alarm and dog bark (chosen with knowledge of the SINS test)

At the user's request, heads for alarm and dog bark were added to glass break and scream; the other four hazards use their AudioSet outputs. Heads were trained on the matching features (FP32 or int8), with the same protocol as above (`scripts/hazard_heads_alarm_dogbark.py`).

| Model | Variant | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|
| Tyto | FP32, heads: glass break, scream, alarm, dog bark | 65.1% | 25.8% | 7.6% | 4 | 0.29 |
| Tyto | int8, heads: glass break, scream, alarm, dog bark (trained on int8) | 66.9% | 27.1% | 10.7% | 8 | 0.59 |
| Strix | FP32, heads: glass break, scream, alarm, dog bark | 77.8% | 40.0% | 16.1% | 6 | 0.44 |
| Strix | int8, heads: glass break, scream, alarm, dog bark (trained on int8) | 78.1% | 40.2% | 15.3% | 8 | 0.59 |

Strix int8 loud recall per hazard: alarm 73.5%, dog bark 82.7%, siren 95.7%, baby cry 57.5%.

**These numbers are optimistic.** Alarm and dog bark were chosen because their heads looked better on this SINS test. The CochlScene hold-out would have chosen heads for all 7 hazards, which is worse on SINS. The choice should be confirmed on separate data, for example training events mixed into a site's own first 24 h, before it is reported as a result.

Produced by `scripts/hazard_heads_int8_experiment.py`; numbers in `gen2_heads_int8.json`, heads in `gen2_heads/`.
