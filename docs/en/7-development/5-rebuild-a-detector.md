# Rebuild a built-in detector

[Documentation](../README.md) › Part 7. Development › Page 5 of 10 · [Tiếng Việt](../../vi/7-development/5-rebuild-a-detector.md)

Use Linux or WSL 2 with the profile `full`.

```bash
uv sync --locked --python 3.12 --extra full
.venv/bin/python -m pytest
```

Run `rsed build recipes` to list the models you can train and calibrate with the CLI. The example below rebuilds Strix 3.5. Strix 4.0 has separate [release and verification scripts](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/research/benchmark_results/labelled_hazards/strix_4.0).

Training requires `background_review.csv`, `fsd50k_alarm_review.csv`, and `fsd50k_crying_review.csv` in `results/reviews/`. Use your own labels or copy the [original training reviews](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/src/rsed/metadata). Built-in detectors run without these files.

Checkpoints download to `checkpoints/` unless you set `RSED_CHECKPOINT_DIR`.

- Put the [CochlScene](https://zenodo.org/records/7080122) volumes `CochlScene.z01` through `.z05` and `CochlScene.zip` in one directory. RSED reads `data/cochlscene/` unless you set `RSED_COCHLSCENE`.
- Place [Dataset-AOB](https://zenodo.org/records/4319802) metadata at `data/aob/downloads/metadata_DatasetEVAL-AOB.csv` and extract the evaluation audio to `data/aob/extracted/EVALUATION_dataset_AOB/`.
- The download command fetches [SINS Node 1](https://zenodo.org/records/2546677), [FSD50K](https://zenodo.org/records/4060432) and [ESC-50](https://github.com/karolpiczak/ESC-50).

```bash
export RSED_COCHLSCENE=/path/to/cochlscene
.venv/bin/rsed data download all
.venv/bin/rsed hazards select

render_windows() {
  .venv/bin/rsed hazards extract --taggers mn04 --cache-dir cache/v6 \
    --window-seconds 2 --hop-seconds 1 "$@"
}

render_windows --conditions sins_8k --splits tune --kinds stream \
  --sins-stride 1 --sins-first-hours 24 --cache-suffix _first24h
render_windows --conditions sins_8k --splits test --kinds mix stream
render_windows --conditions cochl_full --splits tune --kinds mix \
  --repeats-tune 3 --cache-suffix _r3
render_windows --conditions cochl_full --splits tune val --kinds stream

.venv/bin/rsed build mixtures
.venv/bin/rsed build export --recipe strix_3.5
.venv/bin/rsed build features --recipe strix_3.5
.venv/bin/rsed build freeze --recipe strix_3.5
```

The [site protocols](../../../src/rsed/build/sites.py) use SINS for quiet rooms and CochlScene for crowded spaces. `rsed build freeze` uses them to [find the thresholds](../8-how-it-works/2-profiles-and-tuning.md#find-it-in-the-code). Evaluation measures recall on mixtures and false alarms on background recordings.

---

**Previous:** [Test changes to a detector](4-tests.md) · **Next:** [Build the ESP32-S3 firmware](6-firmware.md)
