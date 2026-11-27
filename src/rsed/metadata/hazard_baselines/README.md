# Branch-A hazard baselines

**Current baseline: `baseline_v1.1_mn04_int8_w5s.json`** (fallback: `alternative_v1.1_mn04_int8_w3s.json`).

| file | int8 model | thresholds tuned on | status |
|---|---|---|---|
| `baseline_v1.1_mn04_int8_w5s.json` | `exports/calib_neutral/mn04_w5s_audioset_int8.tflite`, neutral calibration (CochlScene Train + FSD50K dev) | TUT ASC 2016 dev, full band, 9.75 h | **current** |
| `alternative_v1.1_mn04_int8_w3s.json` | same, 3 s | same | current fallback (smaller arena: 540 KB vs 845 KB) |
| `site24h_v1.1_mn04_int8_w3s_0.5perh.json` | same model as the 3 s v1.1 | classes/rules: ASC dev 8 kHz; thresholds: first 24 h at the SINS home, budget 0.5/h | site-calibrated example: 59.4 % recall, 0.37 FA/h (5 in 13.6 h) on the SINS test days; thresholds valid for that home only |
| `baseline_v1_mn04_int8_w5s.json` | `exports/mn04_w5s_audioset_int8.tflite`, calibrated on ESC-50 | same | superseded: ESC-50 clips are also hazard test events (data leak) |
| `alternative_v1_mn04_int8_w3s.json` | same, 3 s | same | superseded (same reason) |

All files except `site24h_*` are **generic** detectors: one threshold set, chosen on TUT ASC (other places), no site calibration.
In each file, `validation.asc_full` uses those thresholds; `validation.sins_8k` is a separate tuning on the SINS
tune days (every 6th minute), not those thresholds.

Site calibration (thresholds re-chosen on the first 24 h at the install site) is a procedure; `site24h_*` freezes
its result for the SINS home as an example, and those thresholds do not transfer to another site.
Results: `research/benchmark_results/labelled_hazards/site_calibration_24h_int8_recalibrated.md`
(new model, 5 s, 1/h budget: 64.6 % recall, 0.88 FA/h on the SINS test days).

**Hazard list changed after v1.1 (2026-11-27):** gunshot is disabled (the system targets Viet Nam, and in a home
the gunshot classes fire on kitchen impacts); explosion keeps its own classes. Merging gunshot into explosion was
tried the same day and dropped: it made explosion use the gunshot classes. The files above were frozen with
gunshot enabled (11 hazards) and keep their own classes and thresholds. Later the same day shout/yell was disabled
(mostly mislabelled speech) and fire kept on with its recall unscored (ambiguous test clips). Current results:
`research/benchmark_results/labelled_hazards/site_windows_v5_fp32_9hz.md` (site-calibrated, by window) and
`report_v5_fp32.md`.

**Invalid SINS recall in these files (found 2026-11-27, fixed in commit f87bea7):** SINS audio carries a +0.52 DC
offset that the mixer counted as background level, so every SINS mixture had its event 37-50 dB above the real
background. All SINS **recall** numbers in these files (`validation.sins_8k`, `site_calibration_24h`, and the whole
validation of `site24h_v1.1_mn04_int8_w3s_0.5perh.json`) describe "very loud events in a quiet home", not the
stated -6/0/+6 dB. SINS false-alarm numbers (background only) and all ASC numbers are unaffected.
