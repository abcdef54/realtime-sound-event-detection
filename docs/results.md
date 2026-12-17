# Saved detector results · v1

A run is one detector’s set of predictions for one recording. You can review a run from another tool by pairing the original audio with a JSON file containing the predicted events.

1. Follow the [Desktop installation instructions](../README.md#quick-start) and open `rsed tui`.
2. Press **3** for Recordings. Press **A** to add the audio if it is missing from the list.
3. Select the recording and press **K** for Saved runs. The heading shows the recording ID to use in the JSON file.
4. Press **A** in this dialog to import the [JSON file](#file-example). Press **Enter** to inspect it.

Existing Strix results appear automatically. Reviewing or importing a run leaves the original files and active detector unchanged.

| Key | Action |
|---|---|
| A | Paste a path to a v1 JSON file. |
| Enter / B | Show the selected run / all runs on the same timeline. |
| ← → / P | Move between markers / cycle results at the same time and class. |
| Space / W | Listen around the marker / open a read-only spectrogram and event list. |
| X | Export one CSV row per event from the selected run. |
| E | Score the selected run against compatible annotations. |

**E** uses one-to-one interval matching, separately per profile. Each prediction can match one annotation of the same class with positive overlap. Predictions are visited in order of end time and take the earliest-ending eligible annotation. The recording must have annotations for the period being evaluated. All class IDs except `other` must be declared by the detector. Precision counts matched predictions over all predictions, recall counts matched annotations over all annotations, and F1 is their harmonic mean. These numbers use different matching rules from the Strix benchmark, which uses window decisions and alert verdicts.

[Try a complete WAV and JSON pair](../examples/detectors/README.md#review-events-without-installing-a-detector) before preparing your own files.

## File example

For a prepared recording named `garden` that lasts 10 seconds, save this as `birds.json`. Use the exact recording ID and duration from its `meta.json`.

```json
{
  "result_version": 1,
  "time_unit": "seconds",
  "recording": {"id": "garden", "duration_s": 10},
  "detector": {"id": "birds", "version": "1.2", "fingerprint": "example-weights-v2"},
  "runtime": "ONNX Runtime",
  "hardware": "CPU",
  "classes": ["chirp", "whistle"],
  "profiles": ["outside"],
  "score_kind": "logit",
  "events": [
    {"label": "chirp", "profile": "outside", "start_s": 2, "end_s": 3.5, "score": 4.1},
    {"label": "whistle", "profile": "outside", "start_s": 6, "end_s": 8, "alert_s": 6.5}
  ]
}
```

```text
rsed real-life prepare garden.wav
rsed real-life import-results garden birds.json
rsed tui
```

Imported runs live in `results/<store>/<id>/predictions/<digest>.json`. The same JSON content produces the same path. Use the printed filename to export from the CLI. For a built-in run use its original filename.

```text
rsed real-life export-results garden model_strix_4.0.json --out alerts.csv
```

## Format rules

- Use the [SDK clock and window policies](detector-api.md#windows-and-streaming). Times are finite seconds from the first recording frame. Intervals have positive duration. The marker uses `alert_s` when supplied and falls back to `start_s`. Playback stops at the actual end of the recording.
- `classes` gives unique class IDs in score order. Omit `profiles` and all `profile` fields for a detector without environment profiles. Use an empty events array for a run with no detections.
- Event scores and `evidence` (a list of explanations) are optional. Set `score_kind` to describe the scores, including `raw` for unscaled values. Probabilities must be in [0, 1].
- Optional `windows` contain `start_s`, `end_s`, `profile` when applicable and `values` with one score per class. Optional `windowing` declares `sample_rate`, `channels`, `window_frames`, `hop_frames` and `tail` (`align_end`, `pad` or `drop`). Optional `performance` maps measurement names including units to numbers.
- Python adapters can call `rsed.recordings.results.result_document(info, prediction, slug, duration, runtime=..., hardware=...)`. New native files keep the existing window arrays, decision masks and traces alongside the portable fields. Multi-label episodes share the original span and alert time. Legacy files are converted in memory only. Unknown v1 extensions survive import. Unsupported versions are rejected before saving.
