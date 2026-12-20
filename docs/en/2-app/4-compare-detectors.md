# Compare two detectors

[Documentation](../README.md) › Part 2. Use the app › Page 4 of 6 · [Tiếng Việt](../../vi/2-app/4-compare-detectors.md)

## Step 1. Choose two detectors to compare

Page **Compare** shows what detector B finds or misses compared with detector A. You only need the recordings on page 3. If you have none, the app uses the three bundled samples.

The pictures in steps 1 to 3 use a new workspace with those three samples. Your numbers differ if page 3 has other recordings.

Press **7**.

![Compare page with the buttons for A, B, the profile and Compare](../../images/en/compare-open.png)

1. Page **7 Compare**.
2. Press **A** to choose the baseline.
3. Press **B** to choose the candidate.
4. Press **P** to change the profile.
5. Press **R** to compare.
6. This line shows the workspace, the number of recordings on page 3 and how many of them have a result from both A and B.

When you press **A** or **B**, the app opens a list of detectors and saved results.

![List of detectors for the baseline](../../images/en/compare-choose.png)

1. Select a row and press **Enter**. This example uses `tyto_3.6` as A and `strix_4.0` as B.

If a detector has not run on the recordings, the app asks before it runs them.

![Question to run the missing recordings](../../images/en/compare-run.png)

1. The two detectors and the number of recordings.
2. Select **Run and compare**.

### Choose the recordings

The comparison uses every recording that both detectors have. To use only some of them, press **N**.

![List of recordings with three marked](../../images/en/compare-recordings.png)

1. Press **Space** to select or clear a recording. The marks **A** and **B** show which detector already has a result for it.
2. Press **A** to select every recording, or none.
3. Press **Enter** to finish. If a result is missing, the app offers to run it when you press **R**.

The button **N** then shows how many recordings you selected.

## Step 2. Read the comparison

![Comparison of tyto_3.6 and strix_4.0 on three samples](../../images/en/compare-result.png)

1. The score of A, the score of B and the change. The change is B minus A. A positive number means that B is higher.
2. The number of recordings and changes.
3. Each row is one change. **Gained** means that B found an event that A missed. **Lost** is the opposite. The last two columns show the second when A and B alerted.
4. **F Filter** shows one kind of change.
5. **X Export** saves the result as CSV and JSON.

Press **I** to see the score of each sound.

![Scores by sound for both detectors](../../images/en/compare-sounds.png)

1. For breaking glass, A found 0% and B found 100% of the events. A dash means that there is no data for this number.

These three samples only show how the page works. Do not judge two detectors by three events.

## Step 3. Listen where the detectors differ

Select a row and press **Enter**.

![Timeline with the label, the result of A and the result of B](../../images/en/compare-listen.png)

1. The waveform, the label, the result of A and the result of B on one time axis.
2. Press **Space** to play the audio around the selected marker.
3. Press **A** to play the moment when A alerted. The button is gray when A did not alert.
4. Press **B** to play the moment when B alerted.

Press **→** for the next change. Press **Esc** to close.

## Step 4. Compare the scores of a folder

Use this step after you scored two detectors on the same folder, as in [Score a folder of audio](3-score-a-folder.md). On page 7, press **F5** and then **S**.

![Compare page with two runs on the sounds folder](../../images/en/compare-folders.png)

1. **S** shows the source. It switches between **Recordings on page 3** and **Dataset scores**.
2. **N** shows the dataset and its number of files. Press it to choose another folder that you scored.
3. Press **A** to choose the first run.
4. Press **B** to choose the second run.
5. Press **R** to compare.

Both runs must use the same audio and the same labels. If A and B come from different datasets, the line above the result names both, and the app shows no change. This way only compares totals. To listen to each change, add the files to page 3 and start again at step 1.

The next sections explain the other choices and the scoring rules. The [key list](../6-reference/1-app-pages-and-keys.md#7-compare) has every key.

## Change the rules of the comparison

- Press **P** to choose the profile for both detectors.
- Press **C** to require the correct sound or to accept any sound.
- Press **T** to count only alerts within 5 seconds after the event starts, or at any time.
- To compare the PC with the ESP32, choose the **PC** row as A and the **ESP32** row of the same detector as B.
- Press **O** to see which recordings count, which are missing and why. If both runs measured time and memory, this dialog also shows the median values.

RSED compares the recordings that both detectors have. It calculates the change before it rounds the numbers.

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

## Read performance measurements

RSED times each prediction, including any feature cache reads. The real-time factor (RTF) divides processing time by audio duration. An RTF of 0.1 means that ten seconds of audio took one second to process. If cache use differs, rerun both detectors before comparing speed.

On Windows and Linux, RSED samples resident memory (RSS) for the whole process every 20 milliseconds. The peak can miss short spikes and excludes child processes. For ESP32, RSED reports total USB replay time separately from on-board processing time. It also shows tensor arena size when the firmware supplies it.

## How scoring works

Local scores use only shared recordings with compatible annotations, class mappings and detector revisions. If profiles differ, use **K** in Recordings to overlay individual results. Imported comparisons hide changes when the recording sets or scoring rules cannot be matched.

- **Window decisions** use the existing native benchmark rules. Precision uses human judgments when available and infers the rest from reference events. Check inferred false alarms against the audio, especially with incomplete labels.
- **Interval overlap** applies to both sides when comparing portable predictions. Each prediction can match one overlapping reference event. The five-second limit affects recall. Precision still uses the full intervals.

---

**Previous:** [Score a folder of audio](3-score-a-folder.md) · **Next:** [Listen live with a microphone](5-live-listening.md)
