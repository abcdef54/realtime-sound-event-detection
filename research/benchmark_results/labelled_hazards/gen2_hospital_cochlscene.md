# Generation 2 on hospital-like CochlScene (frozen models, reporting only)

Strix 2 / Tyto 2 (heads for glass break, scream, alarm, siren, dog bark) and their All variants (heads for all 7 trainable hazards), frozen in `src/rsed/metadata/hazard_models/gen2_int8_site24h.json`. int8 = the board feature model + int8-trained heads; FP32 reference = same backbone in FP32 + FP32-trained heads with the same head choices. Thresholds recalibrated on 24 h of hospital-like CochlScene Train background (6 h each of Cafe, CrowdedIndoor, Elevator, Restaurant; 5 seeded draws; medians, false-alarm range in brackets), as in `strix_hospital_calibration_fp32.md`. Test: hospital-like CochlScene Test, 6.61 h of background and the hazard mixtures. **CochlScene Test was used with the user's permission (2026-11-29) only to report these frozen models; nothing was chosen on it.** Rules, fallback and budget (0.5 false alarms per hour per branch, split over 8 hazards) are the frozen models'. Fire is disabled. Loud = +20/+30 dB, mid = +6/+10 dB (+12 dB scream).

| Model | Loud | Mid | 0 dB | False alarms | FA/h |
|---|---:|---:|---:|---:|---:|
| Tyto 2 FP32 reference | 57.6% | 21.4% | 8.2% | 10 (8–12) | 1.51 |
| Tyto 2 int8 | 59.1% | 22.4% | 7.3% | 7 (6–8) | 1.06 |
| Tyto 2 int8, SINS home thresholds (no recalibration) | 86.4% | 58.6% | 22.7% | 124 | 18.76 |
| Tyto 2 All FP32 reference | 59.1% | 20.4% | 8.2% | 5 (2–6) | 0.76 |
| Tyto 2 All int8 | 61.0% | 24.0% | 7.3% | 4 (4–5) | 0.61 |
| Strix 2 FP32 reference | 71.6% | 44.7% | 20.0% | 7 (6–12) | 1.06 |
| Strix 2 int8 | 70.5% | 41.8% | 18.2% | 5 (3–19) | 0.76 |
| Strix 2 int8, SINS home thresholds (no recalibration) | 86.7% | 63.2% | 31.8% | 93 | 14.07 |
| Strix 2 All FP32 reference | 73.5% | 45.4% | 20.9% | 8 (7–16) | 1.21 |
| Strix 2 All int8 | 72.3% | 43.4% | 19.1% | 6 (4–19) | 0.91 |

## Loud recall per hazard (median over the 5 draws)

| Hazard | Tyto 2 FP32 reference | Tyto 2 int8 | Tyto 2 All FP32 reference | Tyto 2 All int8 | Strix 2 FP32 reference | Strix 2 int8 | Strix 2 All FP32 reference | Strix 2 All int8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| explosion | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| glass_break | 32.3% | 32.3% | 32.3% | 32.3% | 63.1% | 56.9% | 63.1% | 56.9% |
| scream | 54.5% | 65.5% | 54.5% | 65.5% | 67.3% | 72.7% | 67.3% | 72.7% |
| alarm | 100.0% | 71.4% | 100.0% | 71.4% | 100.0% | 100.0% | 100.0% | 100.0% |
| baby_cry | 83.3% | 83.3% | 83.3% | 83.3% | 91.7% | 91.7% | 91.7% | 91.7% |
| siren | 92.6% | 88.9% | 92.6% | 88.9% | 88.9% | 85.2% | 88.9% | 85.2% |
| fireworks | 58.8% | 60.8% | 60.8% | 64.7% | 60.8% | 58.8% | 66.7% | 68.6% |
| dog_bark | 58.1% | 65.1% | 58.1% | 65.1% | 79.1% | 76.7% | 79.1% | 76.7% |

Loud test events per hazard (hospital-like scenes): explosion 4, glass break 65, scream 55, alarm 7, baby cry 12, siren 27, fireworks 51, dog bark 43. Explosion, alarm and baby cry rest on a handful of events.

## What it shows

- **Strix 2 int8 in hospital-like scenes: 70.5 / 41.8 / 18.2% recall with 5 false alarms in 6.6 h (0.76 per hour).** Strix 2 All int8: 72.3 / 43.4 / 19.1% with 6 (0.91 per hour).
- **int8 costs little in hospital-like scenes.** Against the FP32 references it loses about 1 point loud, 2–3 mid and 2 at 0 dB, with the same or fewer false alarms. Tyto 2 int8 is even slightly above its FP32 reference.
- **The All variants are slightly better here** (+1.8 points loud for Strix, +1.9 for Tyto), mostly through fireworks. On the SINS home test, the main models were better. This agrees with the CochlScene hold-out, which preferred heads for every hazard.
- **Calibrating on the deployment environment is required.** With the frozen SINS home thresholds, Strix 2 int8 gives 93 false alarms in 6.6 h (14 per hour) and Tyto 2 int8 gives 124. This confirms `strix_site_transfer.md`.
- **One calibration draw (seed 3) is much worse:** 19 false alarms, 8 from glass break and 9 from baby cry. The median hides it. With 24 h of pooled crowdsourced clips, the choice of calibration audio matters; a real site's own first day may behave differently.
- **Compared with Generation 1:** MN04 Strix base (FP32, 9 hazards, ASC rules; `strix_site_transfer.md`) gave 69.2 / 35.4 / 10.8% with 7 false alarms on the same test. Strix 2 int8 is higher on every band with fewer false alarms. The protocols differ in rules and hazard list, so this is indicative only.

Produced by `scripts/gen2_hospital_report.py`; per-draw numbers in `gen2_hospital_cochlscene.json`.
