# Compare two detectors

[Tiếng Việt](comparing-detectors.vi.md) · [Dashboard setup](../README.md)

To find out which sounds a new detector caught or missed, run both detectors on the same recordings in tab 3. Then open **7 · Compare**. RSED reads the saved results, so you can try several scoring rules without running inference again.

1. Press **S** to switch between local results and published benchmarks. Published totals have no playable events. Press **F5** to rescan after a new run.
2. Choose a baseline with **A** and a candidate with **B**. For a device comparison, pair a PC result with its `_board` result.
3. Choose a shared profile with **P**. Use **C** to require a matching sound class or accept any class. Use **T** to count detections within five seconds of the labeled start or at any eligible time.
4. Press **R**. Changes are B minus A, calculated before rounding. For example, Strix 3.8 and 4.0 found 247 and 251 of 355 events on 98 recordings under Hospital, class-aware, @5s. That is a gain of **1.13 percentage points** in recall.

**I** shows recall, precision and F1 by sound. **O** lists included, missing and excluded recordings, plus median timing and memory figures when both runs recorded the same measurements.

For an ESP32 example, choose the published `strix_3.2_board` and `strix_4.0_board` results. Press **O** to compare median processing times and the tensor arena (working memory used by TensorFlow Lite Micro). RSED checks that both replays used the same recordings and window counts. These hardware measurements remain available even when the reference labels changed.

## Inspect changes

Press **F** to see counts and filter by newly detected events, lost detections, earlier or later alerts, false alarms, device disagreements or missed events. One alert can appear under multiple filters. Use **U** to resume pending reviews.

| Key | In the timeline |
|---|---|
| Enter from the table | Inspect the waveform, reference labels and both runs together |
| Space | Play or pause up to three seconds on either side of the selected time |
| A / B | Listen around that detector’s alert |
| + / − | Zoom in or out |
| ← / → or N | Go back or skip ahead without marking the row |
| W | Open the local web viewer for B, or A when only A detected the event |
| D | Mark reviewed without changing labels |
| E | Correct the sound class of an existing reference event for both runs |
| 1 / 2 / 3 | For an unjudged native B alert, record correct, wrong sound or false alarm |
| Esc | Return to the table |

RSED asks before saving label corrections or judgments. It saves the original annotation file under `original/` in the comparison folder. Press **R** again to recalculate scores after editing. **H** reopens earlier measurements and their review progress. Playback still needs the local recording.

## How scoring works

Local scores use only shared recordings with compatible annotations, class mappings and detector revisions. If profiles differ, use **K** in Recordings to overlay individual results. Published comparisons hide changes when the recording sets or scoring rules cannot be matched.

- **Window decisions** use the existing native benchmark rules. Precision uses human judgments when available and infers the rest from reference events. Check inferred false alarms against the audio, especially with incomplete labels.
- **Interval overlap** applies to both sides when comparing portable predictions. Each prediction can match one overlapping reference event. The five-second limit affects recall. Precision still uses the full intervals.

## Command line and exports

```sh
rsed real-life compare --list-runs
rsed real-life compare strix_3.8 strix_4.0 --profile hospital --within-5s --published
rsed real-life compare strix_3.8 strix_4.0 --profile hospital --within-5s --export
```

Use `--store NAME` for another library, `--agnostic` to accept any sound class or `--json` for structured output. Quote run names containing spaces. Each comparison saves a snapshot in `results/<store>/.comparisons/<id>/`. **X** or `--export` creates a new folder containing `metrics.csv`, `events.csv` and `comparison.json`. These files include recording IDs and review information. Audio stays on your machine.
