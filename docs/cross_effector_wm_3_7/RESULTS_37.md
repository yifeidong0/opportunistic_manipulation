# Phase 3.7 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-12 01:48 CET. Status legend: FINAL (all planned records present), PARTIAL (n of N), PENDING, FAILED.

## 1. Starting-point audit (from Phase 3.6 records, FINAL)
Phase 3.6 SMOKE36 (288 trials per controller): ours36 133 successes; failure classes (FAILURES_36): object lost 39, workspace stop 3, timeout without contact 7, timeout without progress 56, timeout with partial progress 48, invalid start 1. On face-change strata (192 trials) ours36 succeeds in 38. Causal reading (REPORT_36 Q2/Q6/§9): prediction quality was not the bottleneck (three low-fixture models within 0.05°, W36-GR swap changed nothing on 540 paired trials); failures are dominated by *no progress / partial progress* on face changes (useful action absent or short-sighted ranking) and object losses on 5–10 mm fixtures (contact execution). Phase 3.7 therefore tests (i) longer-horizon primitive composition, (ii) contact-feedback execution, (iii) macro prediction — separately.

## 2. Macro-segment dataset and observed contact-primitive graph (FINAL, seg37.json)
| arm | charged ticks | segments | φ nodes | distinct macro edges | edges with face change | face-change segments | distinct edges / 1k ticks |
|---|---|---|---|---|---|---|---|
| U (uniform) | 426,807 | 7,652 | 75 | 718 | 285 | 761 | 1.68 |
| G (local best child) | 437,632 | 7,790 | 81 | 900 | 467 | 1,171 | 2.06 |
| GR (global fine reset) | 473,402 | 8,222 | 82 | 994 | 417 | 938 | 2.10 |
| DG37 | PENDING (collection running) | | | | | | |

## 3. Gate B — prediction, composition, ranking (held-out segments; val = 4,486 root-disjoint, 702 face changes; 4 unseen contexts = 2,909 / 115)
**v0 models (world-frame targets, 60 / 200 epochs, no input-variance floor) — FAILED the gate; kept as the record of the first attempt (results/phase_3_7/analysis/gateB.json).**

| predictor | val settled-rotation error (°) | val face-change segments (°) | unseen contexts (°) / face | ranking: Spearman / top-1 regret (°), 612 groups | composition (3,515 pairs): imagined (°) | latency ms/row |
|---|---|---|---|---|---|---|
| no motion | 31.7 | 67.8 | 25.6 / 83.7 | — / 35.3 | — | — |
| **L1 unrolled (W36-G over recorded actions)** | **24.7** | **47.3** | **20.7 / 68.5** | **0.36 / 19.8** | 39.7 (two-segment unroll) | 4.0 |
| L2-MLP v0 (seed 0 / 1) | 32.3 / 32.4 | 68.2 / 68.4 | 26.2 / 84.3 | 0.05 / 31.5 | 42.1 (teacher-forced second step 28.5) | 0.003 |
| L2-DIFF v0 (seed 0, 10 / 25 / 50 steps) | 62.9 / 62.1 / 54.1 | 84.5 / 85.9 / 81.4 | — | 0.02–0.07 / 30.7–35.5 | 82–90 | 0.02–0.12 |

Reading: the v0 macro MLP reproduces the no-motion error (it predicts the conditional mean, which for rare tips is "no tip": face-change recall 0.13) and its ranking is uninformative; the v0 diffusion model is numerically broken (position errors of 35–100 cm: DDIM without x0 clipping at an ᾱ floor of 1e-5). Diagnosis in RUN_LOG 01:46: (a) targets in the world frame make the mapping from body-frame primitive parameters frame-dependent; (b) the input normalisation divided near-constant contact-token features by 1e-6, so the planner's in-contact decisions produced astronomically large macro costs (trace: sequence cost 2.8 × 10⁵, spread 3,098°). **v1** (body-frame inputs/targets, std floor 0.1 with ±6 clipping, 200 / 600 epochs, x0 clipping, ᾱ floor 1e-3) is training; its table will be added here as a separate development round (the v0 numbers stay).

## 4. Gate C — paired control on the 48-trial prefix of SMOKE36 (development, previously evaluated by ours36)
PENDING: ours36_cf and flath2_cf running (queue q37_p48_flat); hmlp37 / hdiff37 wait for the v1 macro models (the L2 used in control is chosen by the Gate B v1 primary metric before any control record is read).
Reference on the same 48 ids (from Phase 3.6 records): to be tabulated with the first paired result.
