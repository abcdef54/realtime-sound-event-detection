# Branch-A hazard detectors

Every model has a name. **Branch A (labelled hazards, this folder): owl genera** (owls hunt by ear). **Branch B
(unlabelled anomaly heads): bat genera** (bats sense what they cannot see), e.g. Plecotus, Myotis, Nyctalus,
Pipistrellus, Rhinolophus, Kerivoula; the fused system will get its own name. Older numbered files keep their file
names and carry the name in their `codename` field.

Use **backbone + head family** as the display name. MN02 and MN04 identify the smaller and larger backbones.
Use **Strix base** for the original detector and **Strix 1** for the variant that adds evidence accumulation as a fallback after the primary rule misses. Both versions use the same trained weights for a given backbone. Use the backbone prefix when reporting a result, for example **MN02 Strix 1** or **MN04 Strix base**.

The Strix 1 benchmark reports two calibration settings. The improved MN02 result of **60.2% near recall, 20.3% mid recall and 3 false alarms in 13.58 hours** uses a separate allowance for the fallback. The joint calibration rate in that setting was 0.67 false alarms/hour. [Strix base and Strix 1 results](../../../../research/benchmark_results/labelled_hazards/strix_sins_fallback.md).
The [Strix base snapshot](strix_base_fp32_site24h.json) and [Strix 1 snapshot](strix_1_fp32_site24h.json) contain both backbone configurations and their SINS example thresholds. The head files are stored alongside them.

## Strix 3.1 (int8, PC only), frozen 2026-12-01

[`strix31_int8_site24h.json`](strix31_int8_site24h.json) is **Strix 3 with another evidence-accumulation fallback** (the user's choice, option B of [fallback_length/README.md](../../../../research/benchmark_results/labelled_hazards/fallback_length/README.md)). Everything else is Strix 3: feature model, heads, linear layer, primary rules and thresholds, relabelling (dog bark → adult crying at 0.9, scream → baby cry at 0.99).
- Strix 3 fallback: after two primary misses, s_t + 0.7 s_(t-1) + 0.49 s_(t-2) of the probabilities.
- Strix 3.1 fallback: the sum of the log-odds of the last 3 windows, equal weights (`scripts/strix_fallback.make_fallback(3, "equal", "logit")`); its thresholds were recalibrated with the same budget.

| | 8 hazards loud / mid | false alarms (9 hazards) |
|---|---|---|
| SINS home test (13.6 h): Strix 3.1 | 79.8% / 40.5% | 6 (0.44 / h) |
| SINS home test: Strix 3 | 78.2% / 40.8% | 6 (0.44 / h) |
| held-out mixtures, 9 hazards (hospital-like thresholds): Strix 3.1 | 64.9% / 43.7% | |
| held-out mixtures: Strix 3 | 62.2% / 43.8% | |
| CochlScene Val hospital-like (6.5 h): Strix 3.1 / Strix 3 | | 8 / 8 (1.23 / h) |

CochlScene Test was not used, so the Strix 3 hospital-like Test numbers do not apply to Strix 3.1. Reproduce with `scripts/fallback_length_experiment.py`, then `scripts/freeze_strix31.py`. The review app (`scripts/real_life_run.py`) uses Strix 3.1 by default.

## Strix 3 (int8, PC only), frozen 2026-12-01

[`strix3_int8_site24h.json`](strix3_int8_site24h.json) is **Strix 2.2 with an adult crying head that also reads the 4 new int8 AudioSet outputs**: Crying, sobbing (22); Whimper (24); Wail, moan (25); Groan (38). It covers 9 hazards and is not on the ESP32 yet.
- Feature model: `exports/features/strix_w2s_int8_cry4.tflite` (`rsed_c/host/export_features_cry4.py`). It is the Strix 2 int8 model plus 4 one-element output tensors; its 211 old outputs are byte-identical to Strix 2.
- Adult crying: the Strix 2.1 crying head recipe (3 s context, same data) on `[x_t, cry4_t, mean of both over the last 2 windows]`, file `strix3_adult_cry_cry4_context3s_int8.npz`. On the hold-out it beat the Strix 2.1 crying head: AP 0.519 vs 0.508, held-out recall 0.467 vs 0.424. The adoption rule was fixed before running; see [adult_cry/README.md](../../../../research/benchmark_results/labelled_hazards/adult_cry/README.md).
- Everything else is as Strix 2.2:
  - Strix 2.1 head for glass break, scream, alarm, siren and dog bark.
  - AudioSet outputs for explosion and fireworks.
  - The baby cry head.
  - Relabelling scream → baby cry (baby cry ≥ 0.99).
- Relabelling dog bark → adult crying when the crying score is ≥ 0.9. θ was checked again for the new crying head on held-out data: among the θ with at most 2 % of real dog barks relabelled, the largest crying gain, then the fewest dog barks relabelled. The scream → baby cry rule (smallest passing θ) gave 0.8, but the crying gain was flat from 0.5 to 0.95, so 0.8 only cost more; the user chose 0.9. See [strix3/README.md](../../../../research/benchmark_results/labelled_hazards/strix3/README.md). Strix 2.1 and 2.2 also use 0.9, picked on test data.
- One layer: `strix3_linear_int8.npz` is a 430 × 7 matrix over `[x_t (211), cry4_t (4), mean(x_(t-1), x_t), mean(cry4_(t-1), cry4_t)]`. Its max logit difference to the separate heads is 1.3e-5.

| | 8 hazards loud / mid | baby cry loud / mid | adult crying loud / mid | false alarms per hour (9 hazards) |
|---|---|---|---|---|
| SINS home test (13.6 h) | 78.2% / 40.8% | 92% / 71% | 64% / 31% | 0.44 |
| hospital-like CochlScene Test (6.6 h, median of 5 draws) | 80.3% / 51.0% | 83% / 64% | 53% / 19% | 1.06 |
| hospital-like CochlScene Val (6.5 h) | | | | 1.23 |

The numbers come from `scripts/gen3_heads.py` ("baseline-Strix 2.1 + baby head + 4-logit crying head"), with home thresholds from SINS 24 h and hospital-like thresholds from the calibration users. Reproduce with `scripts/adult_cry_audioset_inputs.py compare_int8`, then `scripts/gen3_heads.py`, then `scripts/strix3_dog_bark_relabel.py`, then `scripts/freeze_strix3.py`.

## Strix 2.2 (int8, PC only), frozen 2026-12-01

[`strix22_int8_site24h.json`](strix22_int8_site24h.json): **Strix 2.1 + a baby cry head + scream → baby cry relabelling** (9 hazards), not on the ESP32 yet (user decision 2026-12-01). Same int8 feature model as Strix 2 (byte-identical).
- glass break, scream, alarm, siren, dog bark: the Strix 2.1 head; explosion, fireworks: AudioSet outputs (as Strix 2); adult crying: the Strix 2.1 3 s head
- baby cry: linear head (`strix22_baby_cry_head_int8.npz`, `scripts/baby_cry_head.py`; 69 FSD50K baby cry clips found by ear) instead of AudioSet output 23
- one layer: the 7 linear outputs folded into one 422 × 7 matrix over `[x_t, mean(x_{t-1}, x_t)]` (`strix22_linear_int8.npz`; max logit difference to the separate heads 1.3e-5 on the 38 real-life recordings)
- relabelling: dog bark → adult crying when the crying score ≥ 0.9 (Strix 2.1); scream → baby cry when the baby cry score ≥ 0.99. θ was chosen on held-out mixtures by a rule fixed beforehand: the smallest θ with ≤ 2 % of real screams relabelled. Only the label changes; alerts stay the same. On the test mixtures, loud baby cries that also carry a scream label: 55 % → 42 % (home), 67 % → 42 % (hospital-like); real screams relabelled 1/325 and 2/86. This is a partial fix, because the baby cry head also scores high on many real screams.

| | 8 hazards loud / mid | baby cry loud / mid | adult crying loud / mid | false alarms per hour (9 hazards) |
|---|---|---|---|---|
| SINS home test (13.6 h) | 78.2 % / 40.8 % | 92 % / 71 % | 61 % / 25 % | 0.44 |
| hospital-like CochlScene Test (6.6 h, median of 5 draws) | 80.3 % / 51.0 % | 83 % / 64 % | 44 % / 14 % | 1.06 |
| hospital-like CochlScene Val (6.5 h) | | | | 1.23 |

Thresholds: SINS home 24 h. `hospital_like_draw2_thresholds` comes from draw 2 of the CochlScene Train calibration users (the Generation 3 protocol). The numbers are those of the Generation 3 comparison ([gen3_heads/README.md](../../../../research/benchmark_results/labelled_hazards/gen3_heads/README.md), "baseline-Strix 2.1 + baby head"). That comparison found no jointly trained Generation 3 head better on recall; the 9-output joint head (D3) mainly removes the scream label from baby cries. Reproduce: `scripts/baby_cry_head.py`, `scripts/gen3_heads.py`, then `scripts/freeze_strix22.py`. The review app (`scripts/real_life_run.py`) uses Strix 2.2 by default.

## Strix 2.1 (int8, PC only), frozen 2026-11-30

[`strix21_int8_site24h.json`](strix21_int8_site24h.json): **Strix 2 + adult crying** (9 hazards), not on the ESP32 yet (user decision 2026-11-30).
- the Strix 2 int8 head retrained with the adult crying mixtures as negatives (`strix21_heads_int8.npz`); same feature model, head choices, rules and fallback as Strix 2; thresholds recalibrated
- adult crying: linear head on `[x_t, mean(x_{t-1}, x_t)]` of the same int8 features, i.e. 3 s of audio (`strix21_adult_cry_context3s_int8.npz`), rule 2-of-2, its own budget share (0.0625/h; system 0.5625/h). Events: the by-ear review of every FSD50K Crying_and_sobbing clip (33 train, 18 test); laughter as hard negatives
- arbitration: a dog bark window is reported as adult crying when the crying score there is ≥ 0.9

| | 8 hazards loud / mid | adult crying loud / mid | false alarms, 8 → 9 hazards |
|---|---|---|---|
| SINS home test (13.6 h) | 76.6 % / 37.5 % | 61 % / 25 % | 3 → 5 |
| hospital-like CochlScene Test (6.6 h, median of 5 draws) | 72.3 % / 44.7 % | 44 % / 19 % | 7 → 7 |

Stored thresholds: SINS home; `hospital_like_draw2_thresholds` = CochlScene Train draw 2 for reference. Adult crying is data-limited (33 training clips). Reproduce: `scripts/adult_cry_head.py`, `scripts/adult_cry_context.py`, `scripts/strix21_crying_negatives.py`, `scripts/strix21_cry3s_system.py`, then `scripts/freeze_strix21.py`. Report: [adult_cry/README.md](../../../../research/benchmark_results/labelled_hazards/adult_cry/README.md).

## Generation 2 (int8, ESP32-S3), frozen 2026-11-29

[`gen2_int8_site24h.json`](gen2_int8_site24h.json) holds four int8 detectors for the ESP32-S3. The board runs the int8 feature model (`exports/features/<tyto|strix>_w2s_int8.tflite`: pooled block features + the detectors' AudioSet logits). Linear heads, trained on those int8 features (`gen2_<tyto|strix>_heads_int8.npz`), run in float on the device. Fire is disabled, leaving 8 hazards. Baby cry has no training events, so it always uses its AudioSet output. Rules and fallback are those of Strix 1 / Tyto 1. Thresholds are recalibrated on the first 24 h at the site; the stored thresholds are the SINS home example.

| name | heads for | SINS home, 24 h: loud / mid / 0 dB / false alarms in 13.6 h |
|---|---|---|
| **Strix 2** (MN04, main) | glass break, scream, alarm, siren, dog bark | 76.2 % / 36.7 % / 9.3 % / 5 |
| Strix 2 All (MN04) | all 7 except baby cry | 72.8 % / 35.6 % / 8.8 % / 5 |
| **Tyto 2** (MN02, main) | glass break, scream, alarm, siren, dog bark | 63.9 % / 22.7 % / 6.8 % / 8 |
| Tyto 2 All (MN02) | all 7 except baby cry | 61.6 % / 22.1 % / 6.5 % / 7 |

The main set of heads was chosen by the user from a head-vs-AudioSet comparison on hospital-like CochlScene Train users held out of training. The deployment target is hospital-like, and SINS home is only an approximation. On SINS, the siren head lowers siren recall, so Strix 2 is lower there than a variant without it. Confirmation on hospital-like CochlScene Val is pending. CochlScene Test is reserved for the final results. Reproduce: `scripts/hazard_heads_int8_experiment.py` (extract, train), then `scripts/freeze_gen2.py`. Report: [gen2_heads_int8.md](../../../../research/benchmark_results/labelled_hazards/gen2_heads_int8.md).

## Generation 1

The table lists frozen configurations. Both sizes of Tyto and Strix are covered in the [backbone comparison](../../../../research/benchmark_results/labelled_hazards/tyto_strix_mn02_vs_mn04_fp32.md).

| name | file | what it is | SINS home, 24 h calibration: near / mid / false alarms in 13.6 h | unseen ASC: near |
|---|---|---|---|---|
| **MN04 Strix base** | `strix_mn04_fp32_w2s_site24h.json` + `strix_head_blocks_logits_w2s.npz` | Scops + a linear head on the backbone `blocks` embedding (192-d) and the 527 AudioSet logits, used for glass break, scream and fire; 6,480 parameters | **74.8 %** / 38.1 % / 2 | 84.5 % |
| MN04 Tyto | `detector_v3_hybrid_linear3_w2s_site24h.json` + `linear_head_audioset_logits_w2s.npz` | Scops + a linear head on the AudioSet logits for the same three hazards; 4,752 parameters | 69.3 % / 31.2 % / 2 | 82.6 % |
| MN04 Scops | `../hazard_baselines/baseline_v2_mn04_fp32_w2s_site24h.json` | the baseline: max of each hazard's AudioSet classes | 58.8 % / 25.1 % / 1 | 75.1 % |
| Bubo | — | reserved for the final model chosen for deployment on the ESP32 (int8, edge-sized) | | |

Common to the frozen detectors in the table: MN04 fp32 (no 2 s int8 export yet), 2 s windows, N-shots, thresholds re-chosen after the first 24 h
at the site, 0.5 false alarms per hour system budget; hazards scored: explosion, glass break, scream, alarm, baby
cry, siren, fireworks, dog bark; fire is a bonus; gunshot and shout/yell are disabled. Near = +20/+30 dB, mid =
+6/+10 dB (perceived loudness over the background).

Heads are trained on CochlScene Train only (`scripts/embedding_head_experiment.py` for Strix,
`scripts/logit_head_experiment.py` for Tyto). Strix was the best of ten head variants compared on the same
validation sets (research/benchmark_results/labelled_hazards/embedding_heads_v6_fp32.md), so its numbers are
optimistic; CochlScene Test has been looked at several times. A fresh dataset is needed to confirm it.

Reproduce Strix base: `scripts/freeze_site_baseline.py --cache-dir cache/v6 --head strix_head_blocks_logits_w2s.npz
--head-for glass_break scream fire --codename Strix --name strix_mn04_fp32_w2s_site24h` on caches extracted with
`rsed hazards extract --embeddings`.
