# Saved detector results · v1

[Tiếng Việt](../vi/results.md)

A run contains one detector’s predictions for one recording. To inspect predictions from another tool, import its event list alongside the audio. You can [try the supplied WAV and JSON pair](../../examples/detectors/README.md#review-events-without-installing-a-detector) without installing a model.

## Review a run

1. Follow the [Desktop installation instructions](../../README.md#quick-start) and open `rsed tui`.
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

## How scoring works

Press **E** to compare predictions with annotations for the period under review. The detector must declare all annotated class IDs except `other`.

RSED scores each profile separately. It processes predictions in order of end time. Each prediction matches the earliest-ending unused annotation of the same class with a positive overlap. Intervals that only touch at an endpoint do not overlap.

For example, if two predicted chirps overlap a single labeled chirp, only one prediction earns a match. Precision is 1/2 (matched predictions divided by all predictions). Recall is 1/1 (matched annotations divided by all annotations). F1 is their harmonic mean, about 0.67.

The [Strix benchmark](../../README.md#strix-40-results) uses decisions from audio windows and judgments about individual alerts. Compare scores only when the recordings and matching rules agree.

## File example

Start with a ten-second file named `garden.wav`. Run the following command once. If you already prepared the recording, skip this step.

```text
rsed real-life prepare garden.wav
```

Save the following example as `birds.json`. Check the recording ID and duration against the prepared recording’s `meta.json`. Both values must match.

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

Import the predictions from the same working directory.

```text
rsed real-life import-results garden birds.json
```

The import command prints a path under `predictions/<id>/`. Identical JSON content produces the same filename. To export the imported events, replace `FILE.json` with the filename from that path.

```text
rsed real-life export-results garden FILE.json --out birds.csv
```

The CSV contains one row for the chirp and one for the whistle.

If you also ran Strix 4.0 on `garden`, export that run with its original filename.

```text
rsed real-life export-results garden model_strix_4.0.json --out alerts.csv
```

## Format rules

- Use the [SDK clock and window policies](detector-api.md#windows-and-streaming). Times are finite seconds from the first recording frame. Intervals have positive duration. The marker uses `alert_s` when supplied and falls back to `start_s`. Playback stops at the actual end of the recording.
- `classes` gives unique class IDs in score order. Omit `profiles` and all `profile` fields for a detector without environment profiles. Use an empty events array for a run with no detections.
- Event scores and `evidence` (a list of explanations) are optional. Set `score_kind` to describe the scores, including `raw` for unscaled values. Probabilities must be in [0, 1].
- Optional `windows` contain `start_s`, `end_s`, `profile` when applicable and `values` with one score per class. Optional `windowing` declares `sample_rate`, `channels`, `window_frames`, `hop_frames` and `tail` (`align_end`, `pad` or `drop`). Optional `performance` maps measurement names including units to numbers.

### Python and file compatibility

Python adapters can call `rsed.recordings.results.result_document(info, prediction, slug, duration, runtime=..., hardware=...)`.

New native files keep the existing window arrays, decision masks and traces alongside the portable fields. Multi-label episodes share the original span and alert time. Legacy files are converted in memory only. Unknown v1 extensions survive import. Unsupported versions are rejected before saving.
