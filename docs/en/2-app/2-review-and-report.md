# Review alerts and share a report

[Documentation](../README.md) › Part 2. Use the app › Page 2 of 6 · [Tiếng Việt](../../vi/2-app/2-review-and-report.md)

After a detector ran on a recording, you can check each alert in the browser, label the real events and share the result.

## Review in the browser

1. On page **3**, select a recording or one of its alerts. Press **V** to choose the PC or the ESP32 result.
2. Press **W**. The browser opens at the time and the profile of the alert. If the recording has no result, RSED first runs the detector on the PC.
3. Press **[** and **]** to go through the windows. Look at the scores and the spectrogram.

Keep the app open while you use the web page. When you look at both devices, the web page shows the PC result unless only the board alerted.

For a custom detector, open **Xem mọi mô hình** (all detectors) on the web page. There you choose a run and a profile, see the window scores and edit the event labels.

Strix needs a window of 2 seconds. If a recording is shorter, RSED adds silence at the end for the detector, on the PC and on the ESP32. Page 3 shows how much it added. The file and its playback do not change.

## Label the events

RSED needs labels to calculate recall and precision. Follow [Label in the RSED web page](../6-reference/3-label-files.md#label-in-the-rsed-web-page) to mark the start and the end of each sound. Then press **E** on page **4** to [score your recordings](3-score-a-folder.md#score-the-recordings-on-page-3).

## Compare the PC and the ESP32 on one recording

1. Connect a board that runs the [same detector](../4-esp32/2-install-a-detector.md).
2. Select the recording and press **B**. RSED runs the detector on the PC and then sends the same audio to the board.
3. Press **V** to see the PC result, the ESP32 result or both.
4. Press **D** to show only the alerts that differ. Press it again to show all.
5. Press **X** to save all alerts to a CSV file in the folder of the recording.

Two alerts match when they have the same time, profile and sounds, and the same interval if both sides report one. If USB fails, the PC result stays. The [ESP32 guide](../4-esp32/2-install-a-detector.md#step-6-compare-the-board-with-the-computer) has a picture of this step.

## Open or import other results

1. Select the recording and press **K** for **Saved runs**. The heading shows the recording ID, which a result file needs.
2. Press **A** and paste the path of a [result file](../6-reference/5-result-files.md) from another program.
3. Press **Enter** to show the selected run, or **B** to show all runs on one time axis.

| Key | Action |
|---|---|
| **←**, **→** | Go to the previous or next alert |
| **P** | Switch between results with the same time and sound |
| **Space** | Listen around the alert |
| **W** | Open the spectrogram and the list of events |
| **X** | Export one CSV row for each event |
| **E** | Score the run against your labels |

Results of the built-in detectors are already in the list. An import does not change your files or the selected detector.

## Share a report

1. Select a recording that has results and press **F9**. The report contains the PC and ESP32 results of the selected detector. To report one saved or imported run, press **K**, select the run and press **F9**.
2. Choose **No audio** to share the title, the spectrogram and the alerts. Choose **Include full audio** only if everyone who receives the file may hear the whole recording.
3. Select **Open report** and check the file before you share it.

The report is one HTML file. It opens in a browser without RSED and without the internet. This command writes the same report. Add `--include-audio` to include the audio.

```text
rsed real-life report glass_break --out report.html
```

---

**Previous:** [Work with recordings](1-recordings.md) · **Next:** [Score a folder of audio](3-score-a-folder.md)
