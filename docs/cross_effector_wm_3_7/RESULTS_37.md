# Phase 3.7 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-12 05:55 CET. Status: **phase closed; every table FINAL for its stated denominator (prefix ablations PARTIAL by design).** Status legend: FINAL (all planned records present), PARTIAL (n of N), PENDING, FAILED.

## 1. Starting-point audit (from Phase 3.6 records, FINAL)
Phase 3.6 SMOKE36 (288 trials per controller): ours36 133 successes; failure classes (FAILURES_36): object lost 39, workspace stop 3, timeout without contact 7, timeout without progress 56, timeout with partial progress 48, invalid start 1. On face-change strata (192 trials) ours36 succeeds in 38. Causal reading (REPORT_36 Q2/Q6/§9): prediction quality was not the bottleneck (three low-fixture models within 0.05°, W36-GR swap changed nothing on 540 paired trials); failures are dominated by *no progress / partial progress* on face changes (useful action absent or short-sighted ranking) and object losses on 5–10 mm fixtures (contact execution). Phase 3.7 therefore tests (i) longer-horizon primitive composition, (ii) contact-feedback execution, (iii) macro prediction — separately.

## 2. Macro-segment dataset and observed contact-primitive graph (FINAL, seg37.json)
| arm | charged ticks | segments | φ nodes | distinct macro edges | edges with face change | face-change segments | distinct edges / 1k ticks |
|---|---|---|---|---|---|---|---|
| U (uniform) | 426,807 | 7,652 | 75 | 718 | 285 | 761 | 1.68 |
| G (local best child) | 437,632 | 7,790 | 81 | 900 | 467 | 1,171 | 2.06 |
| GR (global fine reset) | 473,402 | 8,222 | 82 | 994 | 417 | 938 | 2.10 |
| DG37 (macro-edge-targeted global reset) | 460,974 | 8,105 | 74 | 946 | 402 | 924 | 2.05 |

## 2b. Collection comparison at matched budgets (gr37_coverage.json, FINAL; 32 contexts each; paired Wilcoxon over contexts)
DG37 finished 02:43 (32 / 32 contexts, 1,546 resets, restore validity 98.9 %, realised buckets: coverage 530 / macro 554 / uniform 220 / root 242; 12,000 charged ticks per context like GR, total 460,974 = −2.6 % vs GR, +8.0 % vs U, +5.3 % vs G).

| contrast | distinct graph nodes / session | settled face changes | rare transitions | distinct edges | ticks imbalance |
|---|---|---|---|---|---|
| DG37 vs GR37 | −0.78 (9 ↑ / 16 ↓, p 0.08) | −0.6 (p 0.72) | **−7.2 (8 / 22, p < 0.001)** | **−6.9 (6 / 22, p 0.002)** | −2.6 % |
| DG37 vs G0c (local continuation) | −2.5 (4 / 22, p < 0.001) | −8.2 (p 0.07) | −12.3 (p 0.004) | −10.4 (p 0.007) | +5.3 % |
| DG37 vs U (uniform) | +1.7 (22 / 5, p 0.003) | +5.2 (p 0.09) | +13.2 (p 0.001) | +12.3 (p < 0.001) | +8.0 % |
| GR37 vs U (Phase 3.6 §13, for reference) | +2.5 (p 0.001) | +5.8 (p 0.02) | +20.4 (p < 0.001) | +19.2 (p < 0.001) | +10.9 % |

Reading (H1 secondary metric rejected): steering 40 % of the resets toward under-covered macro-edge sources *reduces* fine-state diversity relative to the fine-state-only reset arm (fewer rare transitions and distinct edges, face changes unchanged) and stays below local continuation; versus uniform play both reset arms gain. At the macro level DG has 946 distinct (φ, family, φ′) edges vs 994 for GR and 900 for G (same denominator of 32 sessions) — no gain there either. **H1 primary metric (gateB_dg.json, FINAL):** macro MLPs trained on U+GR (10,870 segments) vs U+DG (11,030), two seeds each, same architecture / epochs / body frame, evaluated on the common held-out rows of U, G and GR (4,486; DG validation rows excluded so both sides see the same test set):

| training arms | seed | val settled-rotation (°) | val face (°) | U-val / G-val / GR-val (°) | unseen contexts (°) | ranking ρ / regret (°) |
|---|---|---|---|---|---|---|
| U + GR | 0 / 1 | 31.96 / 32.05 | 67.99 / 67.65 | 30.2 / 30.4 / 35.0 | 26.0 / 26.1 | 0.10 / 0.08, 29.8 / 31.5 |
| U + DG | 0 / 1 | 31.99 / 31.90 | 67.53 / 67.54 | 30.3 / 30.5 / 34.9 | 26.3 / 26.2 | 0.09 / 0.10, 29.9 / 30.9 |

Null: the two increments give identical models (differences ≤ 0.5°, within the seed spread), both at the no-motion level — H1 is not supported on either metric.

## 3. Gate B — prediction, composition, ranking (held-out segments; val = 4,486 root-disjoint, 702 face changes; 4 unseen contexts = 2,909 / 115)
**v0 models (world-frame targets, 60 / 200 epochs, no input-variance floor) — FAILED the gate; kept as the record of the first attempt (results/phase_3_7/analysis/gateB.json).**

| predictor | val settled-rotation error (°) | val face-change segments (°) | unseen contexts (°) / face | ranking: Spearman / top-1 regret (°), 612 groups | composition (3,515 pairs): imagined (°) | latency ms/row |
|---|---|---|---|---|---|---|
| no motion | 31.7 | 67.8 | 25.6 / 83.7 | — / 35.3 | — | — |
| **L1 unrolled (W36-G over recorded actions)** | **24.7** | **47.3** | **20.7 / 68.5** | **0.36 / 19.8** | 39.7 (two-segment unroll) | 4.0 |
| L2-MLP v0 (seed 0 / 1) | 32.3 / 32.4 | 68.2 / 68.4 | 26.2 / 84.3 | 0.05 / 31.5 | 42.1 (teacher-forced second step 28.5) | 0.003 |
| L2-DIFF v0 (seed 0, 10 / 25 / 50 steps) | 62.9 / 62.1 / 54.1 | 84.5 / 85.9 / 81.4 | — | 0.02–0.07 / 30.7–35.5 | 82–90 | 0.02–0.12 |

Reading: the v0 macro MLP reproduces the no-motion error (it predicts the conditional mean, which for rare tips is "no tip": face-change recall 0.13) and its ranking is uninformative; the v0 diffusion model is numerically broken (position errors of 35–100 cm: DDIM without x0 clipping at an ᾱ floor of 1e-5). Diagnosis in RUN_LOG 01:46: (a) targets in the world frame make the mapping from body-frame primitive parameters frame-dependent; (b) the input normalisation divided near-constant contact-token features by 1e-6, so the planner's in-contact decisions produced astronomically large macro costs (trace: sequence cost 2.8 × 10⁵, spread 3,098°). **v1** (body-frame inputs/targets, std floor 0.1 with ±6 clipping, 200 / 600 epochs, x0 clipping, ᾱ floor 1e-3) is training; its table will be added here as a separate development round (the v0 numbers stay).
**v1 (body-frame inputs/targets, std floor 0.1 + clipping, 200 / 600 epochs, diffusion x0 clipping) and v2 (v1 + the first 8 planned tick commands of the primitive) — both FAILED the gate (gateB_v1.json, gateB_v2.json; same held-out rows as v0).**

| predictor | val settled-rotation error (°) | val face-change (°) | unseen contexts (°) / face | ranking ρ / top-1 regret (°) | 90 % coverage of rotation magnitude / error–spread Spearman | composition imagined (°) / face | latency ms/row |
|---|---|---|---|---|---|---|---|
| no motion | 31.7 | 67.8 | 25.6 / 83.7 | — / 35.3 | — | — | — |
| L1 unrolled W36-G | 24.7 | 47.3 | 20.7 / 68.5 | 0.36 / 19.8 | — (spread–error Spearman on val: see gateB.json) | 39.7 / 67.2 | 4.0 |
| L2-MLP v1 (s0 / s1) | 32.0 / 32.0 | 68.0 / 67.7 | 26.0 / 83.3 | 0.09 / 31.3, 0.12 / 30.8 | 0.72 / 0.27 | 41.8 / 75.3 | 0.01 |
| L2-DIFF v1 s0 (10 / 25 / 50 steps) | 32.9 / 32.1 / 32.9 | 66.1 / 65.9 / 66.2 | 30.8 / 79.6 | 0.09 / 31.0 | 0.70 / 0.24 | 46.3 / 74.2 | 0.02–0.12 |
| L2-DIFF v1 s1 (10 / 25 / 50) | 32.8 / 32.1 / 32.8 | 65.6 / 65.6 / 66.3 | 31.9 / 81.5 | 0.07 / 32.0 | 0.71 / 0.30 | 47.0 / 75.2 | 0.03–0.14 |
| L2-MLP v2 plan8 (s0 / s1) | 32.1 / 32.1 | 67.9 / 67.8 | 25.9 / 83.4 | 0.09 / 31.2, 0.10 / 30.9 | 0.74 / 0.26 | 41.5 / 75.5 | 0.02 |
| L2-DIFF v2 plan8 s0 (10 / 25 / 50) | 32.7 / 31.9 / 32.7 | 66.1 / 65.8 / 66.2 | 29.0 / 82.5 | 0.09 / 30.6 | 0.70 / 0.25 | 44.9 / 74.3 | 0.03–0.13 |

Reading (H2 and H3 rejected on this data): three model generations, two families, two seeds and an extra planned-action input all stay at the no-motion level on the settled pose, with ranking correlations ≤ 0.12 against 0.36 for the tick model unrolled over the same primitives' recorded actions; fully imagined two-primitive composition (41.5–47°) is worse than the L1 two-segment unroll (39.7°). The diffusion sampler is now numerically sound (positions 5 cm like the MLP) but no more informative; its 10/25/50-step sweep changes nothing. Uncertainty proxies are weakly informative (error–spread Spearman ≈ 0.25; 90 % intervals cover 70–74 %). Promotion rule (≥ 10 % better than L1-unrolled on face-change endpoint and ranking regret): **not met by a wide margin**. A data-size curve (U only / U+G / all) is running as the diagnosis (gateB_curve.json).


## 4. Gate C — paired control on the 48-trial stratified prefix of SMOKE36 (development; previously evaluated by ours36; 16 reorientation/face, 16 repose/face, 8 yaw, 8 reposition; half with a 2–10 mm fixture)
Exact McNemar on discordant pairs; success = settled goal success (gate t1). FINAL for the flat arms (48 / 48 and 47 / 48 records), hierarchy arms PENDING (running).

| contrast | n | A | B | Δ | A-only / B-only | p | object lost A / B | face strata A / B (n 32) |
|---|---|---|---|---|---|---|---|---|
| ours36 vs ours36_cf (contact feedback) | 48 | 20 | 16 | −8.3 pp | 5 / 1 | 0.22 | 9 / 5 | 4 / 3 |
| ours36 vs flath2_cf (L1 depth-2 + contact feedback) | 47 | 19 | 18 | −2.1 pp | 2 / 1 | 1.00 | 9 / 5 | 3 / 3 (n 31) |
| ours36_cf vs flath2_cf | 47 | 16 | 18 | +4.3 pp | 1 / 3 | 0.63 | 5 / 5 | 3 / 3 |
| ours36 vs hmlp37 (OURS-HMLP, L2 = mlp_s1_b) | 48 | 20 | 18 | −4.2 pp | 3 / 1 | 0.63 | 9 / 5 | 4 / 2 |
| ours36 vs hdiff37 (OURS-HDIFF-M, L2 = diff_s1_b @ 10 steps) | 48 | 20 | 19 | −2.1 pp | 2 / 1 | 1.00 | 9 / 3 | 4 / 3 |
| ours36_cf vs hmlp37 (hierarchy on top of the executor) | 48 | 16 | 18 | +4.2 pp | 3 / 5 | 0.73 | 5 / 5 | 3 / 2 |
| ours36_cf vs hdiff37 | 48 | 16 | 19 | +6.2 pp | 2 / 5 | 0.45 | 5 / 3 | 3 / 3 |
| hmlp37 vs hdiff37 | 48 | 18 | 19 | +2.1 pp | 0 / 1 | 1.00 | 5 / 3 | 2 / 3 |

Macro search statistics (hmlp37 / hdiff37, per trial): 51 first-level macro evaluations, a two-primitive sequence preferred over stopping in 21 / 23 of them, 11.8 s / 10.1 s of macro search per trial (plan time 360 ms per decision vs 235–260 ms for the flat arms); the feature z-score guard stayed ≤ 10 (contact-token block) in every trial.

**Gate C verdict (48-trial prefix, FINAL): not promoted.** The face-change stratum (32 trials) is 4 (ours36) / 3 (ours36_cf) / 3 (flath2_cf) / 2 (hmlp37) / 3 (hdiff37): no arm reaches the +10 pp bar against ours36_cf; overall every new arm is within −4 … +6 pp of its comparator with p ≥ 0.22. The hierarchy arms recover exactly the three yaw tasks the executor broke (8 / 8 yaw under both hierarchy arms), which is the macro cost's time / loss terms favouring short direct candidates, not a face-change capability. The 288-configuration expansion of the four arms is running only to narrow the intervals of these null results (RESULTS §5 when complete), not as a promotion.

## 4b. 288-configuration smoke (SMOKE36, development, previously evaluated by ours36; FINAL for all four arms; cmp_ours36_<ctrl>_288.json)
Exact McNemar on discordant pairs; "object lost" counts from the failure taxonomy. Records: results/phase_3_7/eval/smoke/<ctrl>/ (288 each), frozen ours36 from results/phase_3_6/eval/smoke/ours36/.

| contrast | n | A | B | Δ | A-only / B-only | p (raw) | object lost A / B |
|---|---|---|---|---|---|---|---|
| ours36 vs ours36_cf, all | 288 | 133 | 120 | **−4.5 pp** | 20 / 7 | **0.019** | 39 / 18 |
| … reorientation/face | 96 | 19 | 15 | −4.2 pp | 4 / 0 | 0.125 | 11 / 6 |
| … repose/face | 96 | 19 | 13 | −6.2 pp | 12 / 6 | 0.24 | 27 / 10 |
| … yaw | 48 | 47 | 44 | −6.2 pp | 4 / 1 | 0.38 | 1 / 2 |
| … reposition | 48 | 48 | 48 | 0 | 0 / 0 | 1 | 0 / 0 |
| … face strata (192) | 192 | 38 | 28 | −5.2 pp | 16 / 6 | 0.052 | 38 / 16 |
| … no fixture (144) | 144 | 67 | 61 | −4.2 pp | 6 / 0 | 0.031 | 10 / 7 |
| ours36 vs flath2_cf (L1 depth-2 + executor), all | 288 | 133 | 122 | −3.8 pp | 22 / 11 | 0.080 | 39 / 22 |
| … reorientation/face | 96 | 19 | 14 | −5.2 pp | 5 / 0 | 0.062 | 11 / 10 |
| … yaw | 48 | 47 | 42 | −10.4 pp | 6 / 1 | 0.125 | 1 / 2 |
| … repose/face | 96 | 19 | 18 | −1.0 pp | 11 / 10 | 1.000 | 27 / 10 |
| … face strata | 192 | 38 | 32 | −3.1 pp | 16 / 10 | 0.327 | 38 / 20 |
| … no fixture | 144 | 67 | 59 | −5.6 pp | 10 / 2 | 0.039 | 10 / 8 |
| ours36 vs hmlp37 (L2 ensemble hierarchy), all | 288 | 133 | 123 | −3.5 pp | 17 / 7 | 0.064 | 39 / 22 |
| … reorientation/face | 96 | 19 | 14 | −5.2 pp | 7 / 2 | 0.180 | 11 / 5 |
| … yaw | 48 | 47 | 44 | −6.2 pp | 3 / 0 | 0.250 | 1 / 2 |
| … repose/face | 96 | 19 | 17 | −2.1 pp | 7 / 5 | 0.774 | 27 / 15 |
| … face strata | 192 | 38 | 31 | −3.6 pp | 14 / 7 | 0.189 | 38 / 20 |
| … no fixture | 144 | 67 | 61 | −4.2 pp | 9 / 3 | 0.146 | 10 / 6 |
| ours36 vs hdiff37 (L2 diffusion hierarchy), all | 288 | 133 | 123 | −3.5 pp | 21 / 11 | 0.110 | 39 / 19 |
| … reorientation/face | 96 | 19 | 13 | −6.2 pp | 10 / 4 | 0.180 | 11 / 8 |
| … yaw | 48 | 47 | 47 | 0 | 1 / 1 | 1.000 | 1 / 0 |
| … repose/face | 96 | 19 | 15 | −4.2 pp | 10 / 6 | 0.454 | 27 / 11 |
| … face strata | 192 | 38 | 28 | −5.2 pp | 20 / 10 | 0.099 | 38 / 19 |
| … no fixture | 144 | 67 | 60 | −4.9 pp | 11 / 4 | 0.118 | 10 / 6 |
| ours36_cf vs hmlp37 (hierarchy on top of the executor), all | 288 | 120 | 123 | +1.0 pp | 12 / 15 | 0.701 | 18 / 22 |
| … face strata | 192 | 28 | 31 | +1.6 pp | 8 / 11 | 0.648 | 16 / 20 |
| hmlp37 vs hdiff37, all | 288 | 123 | 123 | 0 | 11 / 11 | 1.000 | 22 / 19 |
| … face strata | 192 | 31 | 28 | −1.6 pp | 10 / 7 | 0.629 | 20 / 19 |

Predeclared P0 family (PLAN_37 §gates), Holm-corrected: ours36_cf vs ours36 raw p 0.019 → adjusted 0.057; hmlp37 vs ours36 raw 0.064 → 0.128; hmlp37 vs ours36_cf raw 0.701 → 0.701. **No contrast survives the family correction**; the only direction is that every Phase 3.7 arm is 3.5–4.5 pp below the frozen Phase 3.6 controller, never above it.

Ablations on the 48-trial prefix (PARTIAL: 48 / 288, not expanded because the parent arm was not promoted):

| contrast | n | A | B | Δ | A-only / B-only | p | object lost A / B |
|---|---|---|---|---|---|---|---|
| hmlp37 vs hmlp37_noepi (single-member L2, no spread term) | 48 | 18 | 19 | +2.1 pp | 0 / 1 | 1.000 | 5 / 5 |
| … face strata | 32 | 2 | 3 | +3.1 pp | 0 / 1 | 1.000 | 5 / 5 |
| hmlp37 vs hmlp37_nocf (hierarchy without the executor) | 48 | 18 | 17 | −2.1 pp | 1 / 0 | 1.000 | 5 / 5 |
| … face strata | 32 | 2 | 2 | 0 | 0 / 0 | 1.000 | 5 / 5 |
| ours36 vs hmlp37_nocf | 48 | 20 | 17 | −6.2 pp | 4 / 1 | 0.375 | 9 / 5 |
| … face strata | 32 | 4 | 2 | −6.2 pp | 3 / 1 | 0.625 | 9 / 5 |

Reading. (i) The event-guarded executor is the common factor of the three cf arms and costs 3.5–4.5 pp on its own: it halves object losses (39 → 18–22) but converts them and some successes into timeouts without progress (56 → 80–85), because slowing the tangential motion whenever the object tilts prevents the fast arcs that tip objects in this benchmark. (ii) Putting the L1 depth-2 search or either L2 macro search on top of the executor recovers nothing (120 → 122–123, one to three discordant pairs beyond chance) and the two L2 families are identical (123 vs 123, 11 / 11 discordant). (iii) Removing the executor from the hierarchy (hmlp37_nocf) does not bring the hierarchy back to the frozen controller on the prefix (17 vs 20), and removing the ensemble-spread term changes one trial. Failure classes per arm: FAILURES_37.md.

## 6. Proposal coverage versus ranking: privileged oracle probe (FINAL, 32 face-change prefix trials)
orc37 = the shared candidate generator ranked by executing every candidate (12 per decision) closed-loop in the simulator from the saved state and reading the measured goal error (privileged, one-primitive greedy; never a method). Paired against the frozen ours36 on the same 32 trials:

| | ours36 | orc37 (privileged) |
|---|---|---|
| successes / 32 | 4 | 4 (2 / 2 discordant, p 1.0) |
| object lost | 9 | 15 |
| trials whose orientation error ever drops below 60° | 9 | 8 |
| median of the best orientation error reached (°) | 122 | 117 |
| decisions per trial / ticks | — | 9.8 / 386 (0.78 s per decision) |

Reading: with the true simulator ranking the same pool, face changes are no more reachable than with the learned ranker — the useful action is **absent from the candidate pool** on ~75 % of these trials (the oracle's best pick loses the object or stalls), so improving prediction or ranking cannot fix them. This is the audit-table row "useful action absent → improve proposal coverage / primitive repertoire, not predictor size".

## 5. Gate B diagnosis — data-size curve (gateB_curve.json, FINAL)
| macro MLP trained on | n train | val settled-rotation (°) | val face (°) | ranking ρ / regret (°) |
|---|---|---|---|---|
| U only | 5,257 | 32.1 | 67.8 | 0.07 / 31.6 |
| U + G | 10,656 | 32.2 | 67.7 | 0.08 / 31.8 |
| U + G + GR | 16,269 | 32.0 | 67.7 | 0.12 / 30.8 |

Flat in data: tripling the segments does not move the held-out error, so the macro outcome of this executor is not predictable from (start state, primitive parameters, planned approach) at this abstraction — the information that lets the tick model succeed is in the realised contact-phase actions (reflex-modified commands), which only exist after execution.


Per stratum, ours36 vs ours36_cf: yaw 8 → 5 (3 A-only, 2 new object losses), reorientation/face 3 → 2, repose/face 1 → 1, reposition 8 → 8. Strict success (tighter tolerance): 5 vs 2. The inherited event-guarded executor halves object losses on face tasks (9 → 3 in the face strata) but turns three yaw successes into failures (it slows tangential motion whenever the object tilts); the flat depth-2 look-ahead recovers two of them. Neither mechanism moves the face-change strata (3–4 successes of 32 under every arm so far).
