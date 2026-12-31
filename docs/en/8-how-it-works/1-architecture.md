# From sound to alert

[Documentation](../README.md) › Part 8. How RSED works › Page 1 of 7 · [Tiếng Việt](../../vi/8-how-it-works/1-architecture.md)

This page explains every step inside Strix 4.0, the default detector. The other built-in detectors take the same steps with a different network size or different rules.

## The whole system

```mermaid
flowchart TB
	A["Audio<br/>32 kHz, mono"] --> B["2-second window<br/>a new one every second"]
	B --> C["Log-mel spectrum<br/>128 bands × 200 frames"]
	C --> D["EfficientAT MN04, INT8<br/>one run per window"]
	D --> E["192 block features<br/>blocks 5, 11, 13 and 15"]
	D --> F["29 AudioSet scores"]
	E --> G["221 features"]
	F --> G
	G --> H1["Linear head: scream,<br/>alarm, siren, dog bark"]
	G --> H2["Linear head:<br/>breaking glass"]
	G --> H3["Linear head:<br/>baby crying"]
	G --> H4["Linear head: adult crying<br/>uses 2 windows"]
	F --> H5["Explosion<br/>AudioSet scores only"]
	H1 --> S["8 scores, shifted<br/>for each profile"]
	H2 --> S
	H3 --> S
	H4 --> S
	H5 --> S
	S --> R1["k-of-n rule"]
	S --> R2["Accumulation rule"]
	S --> R3["Early alert"]
	R1 --> O["Any rule is enough"]
	R2 --> O
	R3 --> O
	O --> N["Rename similar sounds"]
	N --> Z["Alert"]
```

## Step 1. Cut the audio into windows

RSED converts the audio to one channel at 32 kHz. It keeps the last 2 seconds and analyzes them again every second. Neighboring windows overlap by 1 second, so a sound of up to 1 second is complete in at least one window.

## Step 2. Draw the spectrum

The network does not read the samples. It reads a log-mel spectrum, which is an image with time on one axis and pitch on the other. Each column covers 25 ms, and a new column starts every 10 ms. A window becomes 128 pitch bands × 200 columns.

## Step 3. Create the features

EfficientAT MN04 is a neural network that learned to recognize 527 kinds of sound from AudioSet, a large public dataset. RSED runs an INT8 copy of 969,552 bytes. The network gives two groups of numbers for each window. Together they are called the features, or the embedding.

| Group | Count | What it contains |
|---|---:|---|
| Block features | 192 | The averages of the channels after blocks 5, 11, 13 and 15, with 16, 48, 64 and 64 values. They describe the sound without naming it |
| AudioSet scores | 29 | The network's own scores for 29 classes, such as a siren, crying, shattering glass, and dishes |

The network does most of the calculation, and it runs once for each window. On an ESP32, [the RSED engine](7-engine.md) runs it. Everything after it takes less than 2 ms on the ESP32-S3.

## Step 4. Score each sound

A linear head multiplies each feature by a trained weight and adds the results. RSED trains only these heads. The network stays the same.

| Head | Inputs | Trained numbers | Sounds |
|---|---:|---:|---|
| Main | 221 | 1,554 | Scream, alarm, siren, dog bark. Its three other outputs are not used |
| Glass | 221 | 222 | Breaking glass |
| Baby crying | 221 | 222 | Baby crying |
| Adult crying | 442 | 443 | Adult crying. It also reads the mean of the last 2 windows |

Explosion has no head. Its score is the larger one of two groups of AudioSet classes, explosion and fireworks. Each group has its own reference level.

The result is a logit, a number without limits. The selected [profile](2-profiles-and-tuning.md) adds a small shift to it. The sigmoid function then turns it into a score from 0 to 1.

## Step 5. Decide with three rules

One high score can be an accident, and a real sound can stay slightly below the threshold. Three rules cover these cases. RSED alerts when **any** of them is true.

### k-of-n rule

At least k of the last n windows must reach the threshold.

| Sound | Rule |
|---|---|
| Explosion, siren | 1 of 1 |
| Breaking glass, scream, baby crying | 2 of 3 |
| Adult crying | 2 of 2 |
| Alarm, dog bark | 3 of 4 |

An example with breaking glass in the Quiet profile, where the threshold is 0.921:

| Window | Score | Above the threshold | Windows above, of the last 3 | Alert |
|---:|---:|---|---:|---|
| 1 | 0.30 | No | 0 | No |
| 2 | 0.95 | Yes | 1 | No |
| 3 | 0.40 | No | 1 | No |
| 4 | 0.97 | Yes | 2 | **Yes** |

### Accumulation rule

This rule finds a sound that stays just below the threshold. RSED changes each score to log-odds, `ln(score / (1 - score))`, and adds the last 3 windows. It alerts when the sum reaches a second threshold.

An example with a scream in the Quiet profile, where the first threshold is 0.968 and the sum must reach 8.08:

| Window | Score | Log-odds | Sum | Alert |
|---:|---:|---:|---:|---|
| 1 | 0.95 | 2.94 | 2.94 | No |
| 2 | 0.95 | 2.94 | 5.89 | No |
| 3 | 0.95 | 2.94 | 8.83 | **Yes** |

The sum starts again from zero after the k-of-n rule is true.

### Early alert

Some sounds are so clear that one window is enough. The early alert compares the logit of the current window with a high threshold. For most sounds it also looks at up to 8 earlier windows, so a score that rises suddenly counts differently from a score that is always high.

| Profile | Sounds with an early alert |
|---|---|
| Quiet | Breaking glass, scream, dog bark |
| Hospital | Breaking glass, scream, dog bark, baby crying |

In the Hospital profile, one window with a baby crying score of 0.998 alerts at once. In the Quiet profile the same window waits for a second one.

## Step 6. Rename similar sounds

Two pairs of sounds are easy to confuse. When a window alerts for a dog bark and the adult crying score is at least 0.99, the alert says adult crying. A scream becomes baby crying in the same way. This step changes the name and never removes an alert.

## Step 7. Create one alert

Consecutive windows with an alert become one alert with a start time. A sound of 10 seconds therefore gives one alert, not ten.

## Why RSED uses this design

- **One network for all sounds.** The ESP32-S3 has time for one network per second. A linear head is so small that eight sounds cost almost the same as one.
- **Frozen network, small heads.** You can train one sound again without changing the others, and with much less audio.
- **Rules outside the network.** A threshold changes without new training. Two profiles therefore share one model.
- **Windows of 2 seconds.** A shorter window has less sound to judge. A longer one costs more time and delays the alert.

## Where to find it in the code

| Step | File |
|---|---|
| Rules, thresholds and shifts of Strix 4.0 | [`spec.json`](../../../src/rsed/resources/detectors/strix_4.0/spec.json) |
| The three rules and the renaming | [`decision.py`](../../../src/rsed/detector/decision.py) |
| Scores of the sounds | [`sources.py`](../../../src/rsed/detector/sources.py) |
| The same decisions in C | [`rsed_detector.c`](../../../rsed_c/core/rsed_detector.c) |

[Source code structure](../7-development/1-source-structure.md) describes the rest of the code.

---

**Previous:** [Find the thresholds for your own place](../7-development/10-tune-thresholds.md) · **Next:** [The two profiles and their tuning](2-profiles-and-tuning.md)
