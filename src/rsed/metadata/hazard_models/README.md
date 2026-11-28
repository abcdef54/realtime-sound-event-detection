# Branch-A hazard detectors

Every model has a name. **Branch A (labelled hazards, this folder): owl genera** (owls hunt by ear). **Branch B
(unlabelled anomaly heads): bat genera** (bats sense what they cannot see), e.g. Plecotus, Myotis, Nyctalus,
Pipistrellus, Rhinolophus, Kerivoula; the fused system will get its own name. Older numbered files keep their file
names and carry the name in their `codename` field.

Use **backbone + head family** as the display name. MN02 and MN04 identify the smaller and larger backbones.
Use **Strix base** for the original detector and **Strix 1** for the variant that adds evidence accumulation as a fallback after the primary rule misses. Both versions use the same trained weights for a given backbone. Use the backbone prefix when reporting a result, for example **MN02 Strix 1** or **MN04 Strix base**.

The Strix 1 benchmark reports two calibration settings. The improved MN02 result of **60.2% near recall, 20.3% mid recall and 3 false alarms in 13.58 hours** uses a separate allowance for the fallback. The joint calibration rate in that setting was 0.67 false alarms/hour. [Strix base and Strix 1 results](../../../../research/benchmark_results/labelled_hazards/strix_sins_fallback.md).
The [Strix base snapshot](strix_base_fp32_site24h.json) and [Strix 1 snapshot](strix_1_fp32_site24h.json) contain both backbone configurations and their SINS example thresholds. The head files are stored alongside them.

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
