# Work with recordings

[Documentation](../README.md) › Part 2. Use the app › Page 1 of 6 · [Tiếng Việt](../../vi/2-app/1-recordings.md)

Page **3 Recordings** keeps the audio that you add, with the results of each detector. Use it to study a few files closely. To score many files at once, read [Score a folder of audio](3-score-a-folder.md).

## Add your own audio

On page **3**, press **A**.

![Dialog to add audio files with one file selected](../../images/en/add-files.png)

1. Paste the path of a file or folder here. You can also press **↓** to browse.
2. Press **Space** to select one or more files.
3. Press **Ctrl+Enter** or select **Add** to add the selected files to **Recordings**.
4. **Add folder** takes every file in the open folder.

Then select the new recording and press **R** to run the detector.

- If your terminal supports it, you can drop files into the path field.
- **Backspace** goes to the parent folder.
- **Add folder** also takes the files in subfolders.
- If a name already exists, RSED adds a suffix to the new one.

## Add a video

RSED can take the audio from an MP4, MOV, MKV or WebM file. It needs FFmpeg, which you can [install with **F2**](../1-get-started/2-installation.md#add-ffmpeg-for-the-microphone-and-sound-playback).

1. Press **A** and paste the path of the video.
2. Press **Y** to keep a preview that plays with the audio, or **N** to keep only the audio. The choice applies to every file that you add at the same time.

RSED uses the first audio track. Your original file does not change.

## Listen to a recording

1. Select a recording and press **Space**. You can listen before you run a detector.
2. Press **Enter** to open the list of alerts. Select an alert and press **Space** to hear three seconds before and after it.
3. Press **Esc** to return to the same recording.

RSED plays audio with `ffplay`, which is part of FFmpeg. If you hear nothing, press **F3** to check that RSED finds it. **F2** installs it. The [key list](../6-reference/1-app-pages-and-keys.md#3-recordings) shows how to pause, repeat or change the speed.

## See why the detector alerted

1. Select an alert and press **N**.
2. Press **←** and **→** to go through the alerts.
3. Press **P** to switch the device and the profile.

The dialog shows the first window that found each sound, its latest scores and the rule that gave the alert. A score is the output of the model, not a probability. Old results and results from the board can lack the rule. Run the recording on the PC again to save every detail.

When you look at one device, alerts with the same time and the same sounds appear as one event. The comparison table and the CSV file keep each profile separate.

## Rename, sort or remove a recording

- Press **J** to rename the recording, open its folder or remove it.
- Press **Ctrl+U** to restore the recording that you removed last.
- Press **Z** or select a column header to sort the list.

When you remove a recording, RSED moves its data to `recordings/.removed`, which still uses disk space. Your original file and your labels stay.

To run many recordings one after another, use the [queue](6-workspaces-and-queue.md).

---

**Previous:** [Get your first alert](../1-get-started/3-first-detection.md) · **Next:** [Review alerts and share a report](2-review-and-report.md)
