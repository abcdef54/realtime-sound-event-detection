# Sound detection benchmarks

Choose a report by the question you want to answer. The Strix 4.0 release used recordings that also informed model tuning. The results describe those recordings. Performance at a new site requires a separate evaluation.

| Question | Report |
|---|---|
| What changed in Strix 4.0? | [Release results and changes to the Hospital profile](labelled_hazards/strix_4.0/README.md) |
| How often did Strix detect a labeled sound? | [PC and ESP32-S3 results on the same recordings](esp32s3_detector/strix_4.0/README.md) |
| How much time and memory did the board use? | [Strix 4.0 replay measurements](esp32s3_detector/strix_4.0/README.md) |
| How long does the neural network take on its own? | [ESP32-S3 inference benchmarks](esp32s3_latency/README.md) |
| How do I check a runtime change? | [Regression tests and reference data](../../docs/detector-testing.md) |

## Interpret the results

Recall is the fraction of labeled events the detector found. In class-aware mode, the detected sound must match the label under the [evaluation rules](../../src/rsed/reallife/evaluate.py). The `@5s` column requires a detection within five seconds of the event start. The `@any` column removes the deadline and still requires a time match.

For comparisons, check the detector version, profile, label set, and timing rule. For board measurements, check whether the report includes audio processing and USB transfers. PC replay over USB does not measure microphone capture.

## Add a report

Create a subdirectory for each experiment. Include the final report and the files needed to check its results. Record the model version, input data, settings, and commands. Keep intermediate files out of this directory.
