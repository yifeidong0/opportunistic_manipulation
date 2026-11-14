# Phase 3.9 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-14 04:27 CET. Status legend: FINAL, PARTIAL (n of N), PENDING, FAILED.

## 1. Benchmark FULL39 (FINAL, MANIFEST_39_full.json, scripts/v39/manifest39.py)
521 fresh trials (36 cells × 15 draws, salt :39; 19 thin-upright goals removed before any outcome). DEV39 = 180 (5 per cell by sha256(id + ":39dev")); LOCKED39 = 341, untouched. DEV39 marginals: fixtures none 60 / low_wall 45 / low_step 37 / low_block 28 / low_rail 10; heights 0 mm 60 / 2 mm 33 / 5 mm 36 / 8 mm 31 / 10 mm 20; strata reorientation/yaw 31, reorientation/face 29, repose/yaw 33, repose/face 27, reposition 60; 36 objects, 20 tools, 118 distinct grasps (G39-new 124 trials, CATALOG_35 40, reference 16). Randomized physics (min / median / max over DEV39): object mass 0.01 / 0.18 / 3.22 kg; density 152 / 412 / ≈ 1,000 kg/m³; scale, frictions as drawn (PLAN §2 ranges).

## 2. Grasp bank G39 (FINAL, CATALOG_39.json)
233 grasps on the 20 core tools (CATALOG_35's 76 plus 157 new), families A-handle, T-handle, T-head, A-head, T-mid; sugar box and tomato soup can have one feasible family (7 and 10 grasps).

## 2b. Grasp choice by repertoire capability (FINAL, GRASP_OPT_39.json; results/phase_3_9/graspcap; 12 shared training-object states per tool, randomized physics)
| tool | chosen grasp | capability | reference g0 rank | reference capability | bank mean |
|---|---|---|---|---|---|
| 004_sugar_box | h4 (A-handle) | 0.309 | 7 / 7 | 0.226 | 0.273 |
| 005_tomato_soup_can | h6 (A-handle) | 0.402 | 5 / 10 | 0.043 | 0.080 |
| 007_tuna_fish_can | h4 (A-handle) | 0.394 | 4 / 12 | 0.269 | 0.233 |
| 011_banana | g2 (T-head) | 0.383 | 4 / 12 | 0.349 | 0.318 |
| 013_apple | h1 (T-handle) | 0.350 | 6 / 12 | 0.260 | 0.270 |
| 026_sponge | g2 (T-head) | 0.357 | 7 / 12 | 0.255 | 0.205 |
| 030_fork | h0 (A-handle) | 0.349 | 4 / 12 | 0.326 | 0.305 |
| 031_spoon | g0 (T-handle) | 0.306 | 1 / 12 | 0.306 | 0.251 |
| 032_knife | g0 (T-handle) | 0.432 | 1 / 12 | 0.432 | 0.273 |
| 037_scissors | g0 (T-handle) | 0.425 | 1 / 12 | 0.425 | 0.311 |
| 040_large_marker | g3 (T-mid) | 0.458 | 2 / 12 | 0.439 | 0.372 |
| 042_adjustable_wrench | g0 (T-handle) | 0.436 | 1 / 12 | 0.436 | 0.374 |
| 043_phillips_screwdriver | g3 (T-mid) | 0.395 | 2 / 12 | 0.365 | 0.326 |
| 044_flat_screwdriver | g0 (T-handle) | 0.370 | 1 / 12 | 0.370 | 0.320 |
| 050_medium_clamp | g3 (T-mid) | 0.490 | 2 / 12 | 0.382 | 0.223 |
| 051_large_clamp | g3 (T-mid) | 0.357 | 5 / 12 | 0.289 | 0.280 |
| 055_baseball | g2 (T-head) | 0.330 | 4 / 12 | 0.287 | 0.250 |
| 056_tennis_ball | g1 (T-head) | 0.387 | 3 / 12 | 0.351 | 0.277 |
| 065-a_cups | h6 (T-mid) | 0.422 | 2 / 12 | 0.412 | 0.265 |
| 072-b_toy_airplane | g0 (T-handle) | 0.437 | 1 / 12 | 0.437 | 0.357 |

Mean over tools: chosen 0.389, reference 0.333, bank 0.278. The reference is kept for 6 tools; 6 tools get a new G39 grasp and 8 another CATALOG_35 grasp. Chosen families: T-handle 7, T-mid 5, A-handle 4, T-head 4. The chosen score is the maximum of 7–12 noisy estimates (12 states each) and is optimistically biased; the closed-loop test is hyb39_gopt on DEV39. Grasp sheets with the chosen grasp framed: results/phase_3_9/figures/grasps/sheet_<tool>.jpg (tiles rendered later in the queue).

## 3. Play P39 (FINAL, results/phase_3_9/play/P39; scripts/v39/play39.py, jobs in jobs/q39_main.txt)
93 contexts (32 Phase 3.6 play contexts × 3 grasps from the G39 bank; five grasp families: A-handle 27, T-handle 23, T-head 17, A-head 15, T-mid 11; 20 new h-grasps), per-context object scale U[0.85, 1.15], per-scene randomized physics. 878,952 charged ticks, 1,041 scenes, 9,355 decisions, 19,691 branches; 3,863 settled face changes, 637 seat handoffs, 438 objects lost, 36,437 proposals rejected at entry.

| play round | contexts | ticks | face changes / 1,000 ticks | handoffs / 1,000 | lost / 1,000 | branches / 1,000 |
|---|---|---|---|---|---|---|
| Phase 3.8 F (fixture-leaning, nominal physics, reference grasps) | 32 | 394,258 | 4.07 | 0.77 | 0.52 | 22.5 |
| Phase 3.9 P39 (same collector, randomized physics, three grasps per context) | 93 | 878,952 | 4.40 | 0.72 | 0.50 | 22.4 |

Reading: randomized physics and non-reference grasps do not degrade collection (rates within 10 %; contexts differ, not a matched test).
## 4. Models (FINAL for training; results/phase_3_9/models/l1_39, results/phase_3_8/models/l2_39all_s0; held-out table results/phase_3_9/analysis/gateB_39.json pending)
l1_39: GeomWM31 tick model, 5 members × 512, 5,000 steps, all Phase 3.8 play + P39 (8.03 M ticks, 191,571 episodes, 128 object tables incl. scaled ones), fixture yaw in training (--nfix 1). l2_39all_s0: Macro38 on seg38_39all (Phase 3.8 recipe: 120 epochs, Huber, balance 3); validation ranking regret 9.8 (its own split).
## 5. DEV39 evaluations (PARTIAL; results/phase_3_9/eval/dev39/<ctrl>; seed 0)
### 5.0 Baseline ours38b_s (FINAL, 180 / 180)
109 / 180 = 60.6 % (face-change tasks 10 / 56, yaw 43 / 64, reposition 56 / 60); objects lost 21, invalid starts 19 (pre-registered rule), 1 start collision, 1 workspace stop. By drawn grasp source: reference g0 8 / 16, other CATALOG_35 grasps 26 / 40, new G39 grasps 75 / 124. Heavier half (mass ≥ median) 58 / 90, lighter half 51 / 90. Reference point (not paired, different trials and nominal physics): 243 / 360 = 67.5 % on SMOKE38_DEV, face 32 / 121.
### 5.1 H1 ranking variants (hyb39_top99, hyb39_sig10) — PENDING
### 5.2 H2 grasp choice (hyb39_gopt) — PENDING
### 5.3 H3 retrained models (hyb39_m39) — PENDING
### 5.4 ours36 reference — PENDING
## 6. LOCKED39 final comparison — PENDING
