# Generation 3 heads: 7 hazards + baby cry + adult crying, 2 s / 3 s context, 4 new AudioSet inputs

Produced by `scripts/gen3_heads.py` on the features of `scripts/gen3_features.py` (protocol in its docstring). Medians over the five hospital-like calibration draws; home = SINS 24 h. Loud = +20/+30 dB (baby cry +20), mid = +6/+10 dB (+12 scream). FA = alert episodes of the 8 hazards → with adult crying (9). Val = CochlScene Val hospital-like (used for choosing, with the Train hold-out); Test numbers are reported, not used to choose.

| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |
|---|---|---|---|---|---|---|---|---|---|
| D0-2s | 74.2% / 34.7% | 5 → 7 | 80.3% / 48.4% | 9 → 9 | 8 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D0-3s_all | 72.1% / 33.5% | 3 → 5 | 79.2% / 40.8% | 5 → 5 | 5 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 68% / 75% | 5/7 |
| D0-3s_long | 74.8% / 35.5% | 4 → 6 | 79.9% / 45.7% | 8 → 8 | 7 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D1-2s | 70.8% / 34.6% | 6 → 8 | 75.8% / 43.8% | 3 → 3 | 5 | 90%, 52% / 75%, 46% | 61%, 25% / 44%, 14% | 20% / 33% | 5/7 |
| D1-3s_all | 71.2% / 35.3% | 2 → 4 | 83.0% / 42.4% | 10 → 10 | 1 | 88%, 42% / 83%, 57% | 61%, 25% / 44%, 14% | 18% / 8% | 5/7 |
| D1-3s_long | 71.4% / 34.5% | 4 → 6 | 76.9% / 43.8% | 6 → 6 | 3 | 88%, 42% / 83%, 57% | 61%, 25% / 44%, 14% | 20% / 33% | 5/7 |
| D2-2s | 74.7% / 37.9% | 7 → 9 | 81.8% / 50.3% | 9 → 9 | 7 | 60%, 41% / 92%, 54% | 58%, 19% / 33%, 19% | 75% / 75% | 4/7 |
| D2-3s_all | 74.9% / 38.0% | 4 → 5 | 80.3% / 44.7% | 10 → 10 | 4 | 60%, 41% / 92%, 54% | 58%, 11% / 42%, 19% | 68% / 75% | 5/7 |
| D2-3s_long | 74.4% / 39.4% | 7 → 8 | 80.7% / 49.7% | 8 → 8 | 5 | 60%, 41% / 92%, 54% | 58%, 11% / 44%, 22% | 75% / 75% | 5/7 |
| D3-2s | 74.1% / 38.4% | 6 → 8 | 81.8% / 50.0% | 5 → 5 | 7 | 90%, 62% / 83%, 54% | 67%, 19% / 31%, 11% | 10% / 8% | 3/7 |
| D3-3s_all | 68.4% / 31.3% | 0 → 2 | 77.7% / 44.7% | 5 → 5 | 3 | 88%, 49% / 75%, 46% | 61%, 19% / 31%, 8% | 8% / 0% | 3/7 |
| D3-3s_long | 72.5% / 36.7% | 3 → 5 | 80.3% / 48.7% | 3 → 3 | 6 | 88%, 49% / 75%, 46% | 61%, 19% / 31%, 8% | 10% / 8% | 3/7 |
| D3-2s-no4 | 74.8% / 37.2% | 6 → 9 | 83.3% / 48.4% | 6 → 6 | 6 | 90%, 62% / 83%, 50% | 58%, 22% / 28%, 11% | 10% / 8% | 1/7 |
| D3-3s_all-no4 | 67.4% / 31.6% | 1 → 3 | 78.0% / 45.4% | 6 → 6 | 3 | 85%, 46% / 75%, 50% | 58%, 22% / 28%, 8% | 8% / 0% | 3/7 |
| D3-3s_long-no4 | 71.1% / 34.9% | 4 → 7 | 81.4% / 49.7% | 4 → 4 | 5 | 85%, 46% / 75%, 50% | 58%, 22% / 28%, 8% | 10% / 8% | 5/7 |
| baseline-Strix 2.1 | 76.6% / 37.5% | 3 → 5 | 80.7% / 49.0% | 9 → 9 | 8 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |

Per-hazard loud recall (home / hospital):

| Variant | explosion | glass_break | scream | alarm | baby_cry | siren | fireworks | dog_bark |
|---|---|---|---|---|---|---|---|---|
| D0-2s | 100% / 100% | 54% / 85% | 84% / 69% | 56% / 100% | 60% / 92% | 80% / 85% | 68% / 63% | 94% / 98% |
| D0-3s_all | 25% / 100% | 50% / 74% | 86% / 67% | 56% / 100% | 60% / 92% | 83% / 85% | 61% / 76% | 96% / 93% |
| D0-3s_long | 100% / 100% | 54% / 85% | 84% / 69% | 56% / 100% | 60% / 92% | 83% / 89% | 68% / 63% | 96% / 93% |
| D1-2s | 100% / 100% | 35% / 74% | 85% / 76% | 62% / 100% | 90% / 75% | 81% / 85% | 61% / 53% | 94% / 93% |
| D1-3s_all | 75% / 75% | 39% / 85% | 83% / 71% | 76% / 100% | 88% / 83% | 84% / 85% | 59% / 78% | 92% / 98% |
| D1-3s_long | 100% / 100% | 35% / 74% | 85% / 76% | 76% / 100% | 88% / 83% | 84% / 85% | 62% / 53% | 92% / 98% |
| D2-2s | 100% / 100% | 52% / 83% | 86% / 80% | 71% / 100% | 60% / 92% | 84% / 89% | 64% / 57% | 95% / 100% |
| D2-3s_all | 100% / 100% | 58% / 77% | 78% / 75% | 59% / 100% | 60% / 92% | 85% / 85% | 69% / 69% | 95% / 95% |
| D2-3s_long | 100% / 100% | 52% / 83% | 86% / 80% | 59% / 100% | 60% / 92% | 85% / 85% | 64% / 57% | 95% / 95% |
| D3-2s | 100% / 100% | 50% / 78% | 81% / 76% | 74% / 100% | 90% / 83% | 87% / 85% | 58% / 75% | 94% / 95% |
| D3-3s_all | 42% / 50% | 49% / 78% | 66% / 69% | 47% / 100% | 88% / 75% | 88% / 78% | 58% / 73% | 91% / 91% |
| D3-3s_long | 100% / 100% | 50% / 78% | 81% / 76% | 47% / 100% | 88% / 75% | 88% / 78% | 58% / 75% | 91% / 91% |
| D3-2s-no4 | 100% / 100% | 56% / 80% | 78% / 75% | 71% / 100% | 90% / 83% | 86% / 89% | 59% / 78% | 94% / 98% |
| D3-3s_all-no4 | 33% / 50% | 48% / 77% | 66% / 71% | 59% / 100% | 85% / 75% | 86% / 78% | 55% / 73% | 91% / 95% |
| D3-3s_long-no4 | 100% / 100% | 46% / 80% | 78% / 75% | 59% / 100% | 85% / 75% | 86% / 78% | 59% / 78% | 90% / 95% |
| baseline-Strix 2.1 | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 57% / 92% | 83% / 93% | 72% / 67% | 85% / 84% |
| baseline-Strix 2.1 + baby head | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 92% / 83% | 83% / 93% | 72% / 67% | 85% / 84% |

Selection numbers (no test data): hold-out average precision of the head outputs (CochlScene user / event-clip hold-out, head refitted without it), held-out loud+mid recall of the chosen rule at the calibration-draw thresholds (median of the five draws, held-out head), and CochlScene Val hospital-like false alarms (9 hazards). AP mean 7 = the 7 hazards every variant trains, on the variant's own hold-out windows (D1-D3 add their crying mixtures' hold-out as extra negatives), so it compares contexts within a direction, not directions; the held-out recall uses the same mixtures, thresholds and calibration windows in every variant and compares everything. Where a variant has no head for baby cry (AudioSet output 23) or adult crying (the frozen Strix 2.1 crying head, which was trained on every crying clip, so its held-out recall is optimistic) the AP column is empty. Baselines use their frozen rules, so they have no held-out numbers.

| Variant | AP mean 7 | AP baby cry | AP adult crying | Held-out recall mean 9 | baby cry | adult crying | Val FA (h) |
|---|---|---|---|---|---|---|---|
| D0-2s | 0.511 |  |  | 0.486 | 0.337 | 0.458 | 8 (6.5) |
| D0-3s_all | 0.540 |  |  | 0.489 | 0.337 | 0.458 | 5 (6.5) |
| D0-3s_long | 0.520 |  |  | 0.477 | 0.337 | 0.458 | 7 (6.5) |
| D1-2s | 0.479 | 0.707 |  | 0.513 | 0.447 | 0.458 | 5 (6.5) |
| D1-3s_all | 0.518 | 0.733 |  | 0.476 | 0.500 | 0.458 | 1 (6.5) |
| D1-3s_long | 0.499 | 0.733 |  | 0.506 | 0.499 | 0.458 | 3 (6.5) |
| D2-2s | 0.496 |  | 0.425 | 0.507 | 0.337 | 0.388 | 7 (6.5) |
| D2-3s_all | 0.518 |  | 0.434 | 0.469 | 0.337 | 0.425 | 4 (6.5) |
| D2-3s_long | 0.511 |  | 0.434 | 0.492 | 0.337 | 0.425 | 5 (6.5) |
| D3-2s | 0.458 | 0.609 | 0.324 | 0.502 | 0.410 | 0.463 | 7 (6.5) |
| D3-3s_all | 0.479 | 0.654 | 0.331 | 0.463 | 0.492 | 0.477 | 3 (6.5) |
| D3-3s_long | 0.468 | 0.654 | 0.330 | 0.479 | 0.492 | 0.474 | 6 (6.5) |
| D3-2s-no4 | 0.458 | 0.614 | 0.292 | 0.486 | 0.412 | 0.341 | 6 (6.5) |
| D3-3s_all-no4 | 0.476 | 0.654 | 0.286 | 0.470 | 0.488 | 0.472 | 3 (6.5) |
| D3-3s_long-no4 | 0.466 | 0.655 | 0.286 | 0.479 | 0.489 | 0.467 | 5 (6.5) |
| baseline-Strix 2.1 |  |  |  |  |  |  | 8 (6.5) |
| baseline-Strix 2.1 + baby head |  |  |  |  |  |  | 8 (6.5) |
