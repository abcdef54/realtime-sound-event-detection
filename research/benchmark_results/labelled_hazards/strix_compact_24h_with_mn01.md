# Compact Strix 1 on SINS, 24h independent fallback budget

MN03 is unmeasured. No pretrained AudioSet checkpoint was available. All measured backbones use identical SINS manifests and window counts.

All variants use the frozen per-hazard k-of-n rules, SINS Node1 first-day calibration, and the same held-out mixtures and 13.58 h of background. 1A and 1B recalibrate only the three supervised hazards (both thresholds). Folded uses all original thresholds. Fire contributes to false alarms only. Mid includes +12 dB for scream.

| Backbone | Variant | Parameters | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---|---:|---:|---:|---:|---:|---:|
| MN01 | Reference | 129,039 | 46.0% | 16.9% | 4.8% | 17 | 1.25 |
| MN01 | 1A sliced | 58,347 | 37.2% | 10.4% | 4.8% | 16 | 1.18 |
| MN01 | 1B refit | 58,347 | 48.5% | 16.6% | 4.8% | 19 | 1.40 |
| MN01 | 2 folded | 58,677 | 46.0% | 16.9% | 4.8% | 17 | 1.25 |
| MN02 | Reference | 330,311 | 60.2% | 20.3% | 5.9% | 3 | 0.22 |
| MN02 | 1A sliced | 194,227 | 48.9% | 12.7% | 5.9% | 14 | 1.03 |
| MN02 | 1B refit | 194,227 | 62.9% | 21.8% | 5.9% | 5 | 0.37 |
| MN02 | 2 folded | 194,941 | 60.1% | 20.3% | 5.9% | 3 | 0.22 |
| MN04 | Reference | 990,079 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |
| MN04 | 1A sliced | 723,631 | 61.2% | 31.0% | 16.7% | 5 | 0.37 |
| MN04 | 1B refit | 723,631 | 75.9% | 41.1% | 17.2% | 7 | 0.52 |
| MN04 | 2 folded | 725,110 | 77.5% | 41.2% | 17.5% | 6 | 0.44 |

## Projection and decision checks

- MN01 folded vs published-cache reference: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN01 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN01 maximum absolute FP32 logit difference from the matched full projection across all three splits: 2.67029e-05.
- MN02 folded vs published-cache reference: 1 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN02 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN02 maximum absolute FP32 logit difference from the matched full projection across all three splits: 2.47955e-05.
- MN04 folded vs published-cache reference: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN04 folded vs matched full projection: 0 changed event decisions (including fire), 0 changed per-hazard background window decisions.
- MN04 maximum absolute FP32 logit difference from the matched full projection across all three splits: 3.05176e-05.

The backbone ran in FP32 when the caches were created. The historical cache stores logits, pooled features and block features in float16. 1A and 1B slice cached direct logits. Folded computes the selected direct outputs and three fused outputs from cached pooled and block features in FP32. Matched full recomputes all 527 outputs from the same pooled features before applying the original linear head. Detector inputs use the original float16 cache convention.

## Supervised hazards

| Backbone | Hazard | Variant | Loud hits | Mid hits | 0 dB hits | Background episodes |
|---|---|---|---:|---:|---:|---:|
| MN01 | glass_break | Reference | 12/186 | 0/186 | 0/93 | 0 |
| MN01 | glass_break | 1A sliced | 4/186 | 0/186 | 0/93 | 0 |
| MN01 | glass_break | 1B refit | 24/186 | 4/186 | 0/93 | 3 |
| MN01 | glass_break | 2 folded | 12/186 | 0/186 | 0/93 | 0 |
| MN01 | scream | Reference | 89/182 | 75/273 | 0/0 | 2 |
| MN01 | scream | 1A sliced | 22/182 | 11/273 | 0/0 | 0 |
| MN01 | scream | 1B refit | 98/182 | 68/273 | 0/0 | 0 |
| MN01 | scream | 2 folded | 89/182 | 75/273 | 0/0 | 2 |
| MN01 | fire | Reference | 3/170 | 0/170 | 0/85 | 0 |
| MN01 | fire | 1A sliced | 4/170 | 0/170 | 0/85 | 0 |
| MN01 | fire | 1B refit | 3/170 | 0/170 | 0/85 | 0 |
| MN01 | fire | 2 folded | 3/170 | 0/170 | 0/85 | 0 |
| MN02 | glass_break | Reference | 31/186 | 4/186 | 0/93 | 0 |
| MN02 | glass_break | 1A sliced | 18/186 | 3/186 | 0/93 | 11 |
| MN02 | glass_break | 1B refit | 51/186 | 5/186 | 0/93 | 1 |
| MN02 | glass_break | 2 folded | 30/186 | 4/186 | 0/93 | 0 |
| MN02 | scream | Reference | 143/182 | 90/273 | 0/0 | 0 |
| MN02 | scream | 1A sliced | 60/182 | 17/273 | 0/0 | 0 |
| MN02 | scream | 1B refit | 146/182 | 104/273 | 0/0 | 1 |
| MN02 | scream | 2 folded | 143/182 | 90/273 | 0/0 | 0 |
| MN02 | fire | Reference | 18/170 | 2/170 | 0/85 | 0 |
| MN02 | fire | 1A sliced | 11/170 | 2/170 | 0/85 | 0 |
| MN02 | fire | 1B refit | 6/170 | 1/170 | 0/85 | 0 |
| MN02 | fire | 2 folded | 18/170 | 2/170 | 0/85 | 0 |
| MN04 | glass_break | Reference | 125/186 | 42/186 | 3/93 | 3 |
| MN04 | glass_break | 1A sliced | 20/186 | 5/186 | 0/93 | 0 |
| MN04 | glass_break | 1B refit | 105/186 | 27/186 | 2/93 | 3 |
| MN04 | glass_break | 2 folded | 125/186 | 42/186 | 3/93 | 3 |
| MN04 | scream | Reference | 149/182 | 142/273 | 0/0 | 0 |
| MN04 | scream | 1A sliced | 115/182 | 79/273 | 0/0 | 2 |
| MN04 | scream | 1B refit | 155/182 | 156/273 | 0/0 | 1 |
| MN04 | scream | 2 folded | 149/182 | 142/273 | 0/0 | 0 |
| MN04 | fire | Reference | 3/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 1A sliced | 3/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 1B refit | 2/170 | 0/170 | 0/85 | 0 |
| MN04 | fire | 2 folded | 3/170 | 0/170 | 0/85 | 0 |

1B repeats the original CochlScene Train recipe, user/event holdout for weight-decay selection, 150,000 background windows, and final refit. Only the three deployed supervised outputs count toward compact inference parameters. This is a cached-feature benchmark on one home.

Run `scripts/strix_compact_benchmark.py` with the project Python and committed refitted weights. To repeat training, run `scripts/strix_compact_train.py` first. For MN01, run `scripts/strix_mn01_train.py` and benchmark with `--include-mn01`.
