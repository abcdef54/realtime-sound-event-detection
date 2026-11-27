# Branch-A hazard detectors (beyond the AudioSet-only baselines)

**Current detector: `detector_v3_hybrid_linear3_w2s_site24h.json`** (2026-11-27). Same as baseline v2
(`../hazard_baselines/baseline_v2_mn04_fp32_w2s_site24h.json`: MN04 fp32, 2 s windows, N-shots, thresholds re-chosen
after 24 h at the site, 0.5 false alarms/h budget) except that **glass break, scream and fire** are scored by a
supervised linear head on the 527 AudioSet logits (`linear_head_audioset_logits_w2s.npz`, 9 outputs, about 4.7k
parameters, trained on CochlScene Train only). The other hazards keep the max of their AudioSet classes, where the
AudioSet head was already good. The three hazards were picked because baseline v2 was known to be weak on them
(SINS / ASC validation), before the head existed.

| | near (+20/+30 dB) | mid (+6/+10 dB) | very far (0 dB) | false alarms |
|---|---|---|---|---|
| SINS home, 24 h site calibration | 69.3 % (v2: 58.8 %) | 31.2 % (25.1 %) | 14.4 % (13.6 %) | 2 in 13.6 h (v2: 1) |
| unseen site (ASC, full band) | 82.6 % (v2: 75.1 %) | 57.3 % (44.6 %) | 37.6 % (28.8 %) | 2 in 3.25 h (v2: 1) |

CochlScene (thresholds calibrated on Val, tested on Test): research/benchmark_results/labelled_hazards/
logit_head_v5_fp32.md. CochlScene Test has been looked at several times during the 2026-11-27 work, so it is no
longer an untouched final test; a fresh dataset is needed for that.

Reproduce: `scripts/logit_head_experiment.py` (trains the head; it is deterministic up to GPU nondeterminism) then
`scripts/freeze_site_baseline.py --head ... --head-for glass_break scream fire --name detector_v3_hybrid_linear3`.
fp32 only: no 2 s int8 export exists yet.
