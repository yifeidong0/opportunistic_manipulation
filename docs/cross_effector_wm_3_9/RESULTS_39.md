# Phase 3.9 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-14 16:47 CET (final; §7 geometry erratum added after closing). Status legend: FINAL, PARTIAL (n of N), PENDING, FAILED.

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

Capability by grasp family over all 233 bank grasps (mean / median / max): transverse mid-shaft (T-mid, 26 grasps) 0.339 / 0.329 / 0.490; transverse head (T-head, 45) 0.320 / 0.320 / 0.415; transverse handle (T-handle, 49) 0.319 / 0.326 / 0.439; axial handle (A-handle, 66) 0.236 / 0.253 / 0.414; axial head (A-head, 47) 0.230 / 0.230 / 0.423. Of the 18 tools with both orientations, the best transverse grasp beats the best axial one in 16 (tie: fork; reverse: tuna fish can). Reading: holding the tool across the gripper, so that its long side can sweep and lift along the table, gives the route pool more reach than holding it pointing down; the sugar box and tomato soup can have only axial grasps in the bank.

Mean over tools: chosen 0.389, reference 0.333, bank 0.278. The reference is kept for 6 tools; 6 tools get a new G39 grasp and 8 another CATALOG_35 grasp. Chosen families: T-handle 7, T-mid 5, A-handle 4, T-head 4. The chosen score is the maximum of 7–12 noisy estimates (12 states each) and is optimistically biased; the closed-loop test is hyb39_gopt on DEV39. Grasp sheets with the chosen grasp framed: results/phase_3_9/figures/grasps/sheet_<tool>.jpg (tiles rendered later in the queue).

## 3. Play P39 (FINAL, results/phase_3_9/play/P39; scripts/v39/play39.py, jobs in jobs/q39_main.txt)
93 contexts (32 Phase 3.6 play contexts × 3 grasps from the G39 bank; five grasp families: A-handle 27, T-handle 23, T-head 17, A-head 15, T-mid 11; 20 new h-grasps), per-context object scale U[0.85, 1.15], per-scene randomized physics. 878,952 charged ticks, 1,041 scenes, 9,355 decisions, 19,691 branches; 3,863 settled face changes, 637 seat handoffs, 438 objects lost, 36,437 proposals rejected at entry.

| play round | contexts | ticks | face changes / 1,000 ticks | handoffs / 1,000 | lost / 1,000 | branches / 1,000 |
|---|---|---|---|---|---|---|
| Phase 3.8 F (fixture-leaning, nominal physics, reference grasps) | 32 | 394,258 | 4.07 | 0.77 | 0.52 | 22.5 |
| Phase 3.9 P39 (same collector, randomized physics, three grasps per context) | 93 | 878,952 | 4.40 | 0.72 | 0.50 | 22.4 |

Reading: randomized physics and non-reference grasps do not degrade collection (rates within 10 %; contexts differ, not a matched test).
## 4. Models (FINAL; results/phase_3_9/models/l1_39, results/phase_3_8/models/l2_39all_s0; held-out table results/phase_3_9/analysis/gateB_39.json)
l1_39: GeomWM31 tick model, 5 members × 512, 5,000 steps, all Phase 3.8 play + P39 (8.03 M ticks, 191,571 episodes, 128 object tables incl. scaled ones), fixture yaw in training (--nfix 1). l2_39all_s0: Macro38 on seg38_39all (Phase 3.8 recipe: 120 epochs, Huber, balance 3); validation ranking regret 9.8 (its own split).

Held-out macro-model table on the Phase 3.8 + P39 segment set (scripts/v38/gateB38.py; `val` = held-out episodes, `ctx_holdout` = play contexts excluded from every model's training; lower is better except recall / precision / ρ):

| macro model (L2) | split | segments (face) | settled rotation error, all / face-change (deg) | position error (cm) | face-change recall / precision | rank ρ | ranking regret (deg) |
|---|---|---|---|---|---|---|---|
| no-motion baseline | val | 36,599 (4,966) | 27.2 / 79.9 | 6.12 | – | – | 25.0 |
| 38b_all_s0 (Phase 3.8, deployed in ours38b) | val | same | 25.2 / 58.6 | 4.25 | 0.52 / 0.66 | 0.18 | 17.5 |
| 38b_allprev_s0 (Phase 3.8, all earlier segments) | val | same | 22.9 / 51.9 | 3.93 | 0.56 / 0.69 | 0.23 | 16.1 |
| **39all_s0 (Phase 3.9, + P39)** | val | same | 22.7 / 50.6 | 3.91 | 0.57 / 0.69 | 0.23 | 16.0 |
| no-motion baseline | ctx_holdout | 10,562 (828) | 27.5 / 79.5 | 5.55 | – | – | 28.0 |
| 38b_all_s0 | ctx_holdout | same | 27.3 / 72.9 | 3.87 | 0.27 / 0.50 | 0.16 | 22.1 |
| 38b_allprev_s0 | ctx_holdout | same | 25.7 / 69.0 | 3.66 | 0.31 / 0.56 | 0.20 | 20.7 |
| **39all_s0** | ctx_holdout | same | 25.5 / 68.9 | 3.63 | 0.27 / 0.55 | 0.18 | 21.3 |

Reading: the P39-trained macro model is better than the deployed Phase 3.8 model on both splits (held-out contexts: face-change rotation error 68.9 vs 72.9 deg, regret 21.3 vs 22.1) but level with the Phase 3.8 model trained on all earlier segments; on unseen contexts every model stays far from useful face-change prediction (recall ≤ 0.31). The closed-loop test is hyb39_m39 (§5.3).
## 5. DEV39 evaluations (FINAL for every reported controller; results/phase_3_9/eval/dev39/<ctrl>; seed 0; hyb39_tg_edge3 was stopped at 55 / 180 and never analysed, §5.5)
### 5.0 Baseline ours38b_s (FINAL, 180 / 180)
109 / 180 = 60.6 % (face-change tasks 10 / 56, yaw 43 / 64, reposition 56 / 60); objects lost 21, invalid starts 19 (pre-registered rule), 1 start collision, 1 workspace stop. By drawn grasp source: reference g0 8 / 16, other CATALOG_35 grasps 26 / 40, new G39 grasps 75 / 124. Heavier half (mass ≥ median) 58 / 90, lighter half 51 / 90. Reference point (not paired, different trials and nominal physics): 243 / 360 = 67.5 % on SMOKE38_DEV, face 32 / 121.
### 5.1 H1 ranking variants (FINAL, 180 / 180 each; paired with ours38b_s; exact McNemar; results/phase_3_9/analysis/cmp_ours38b_s_<v>_dev39.json)
| controller | what changes vs ours38b_s | success | face-change (56) | yaw (64) | reposition (60) | wins / losses vs ours38b_s | p | objects lost | freeze rule (PLAN §5b) |
|---|---|---|---|---|---|---|---|---|---|
| ours38b_s (baseline) | – | 109 / 180 | 10 | 43 | 56 | – | – | 21 | – |
| **hyb39_top99** | tick-model imagination scores every route candidate (n_top = all) instead of the macro model's top 2 | **116 / 180 (+7, +3.9 pp)** | 14 (+4) | 46 (+3) | 56 (0) | 12 / 5 | 0.14 | 16 | **kept** (≥ +4, no stratum loss) |
| hyb39_sig10 | gate spread threshold 1.0 instead of 0.6 | 107 / 180 (−2) | 11 (+1) | 43 (0) | 53 (−3) | 9 / 11 | 0.82 | 19 | not kept |

By finer stratum (hyb39_top99 − ours38b_s): reorientation/face 8 → 8, repose/face 2 → 6, reorientation/yaw 27 → 28, repose/yaw 16 → 18; by fixture: none 39 → 41, low wall 27 → 28, low step 22 → 24, low block 16 → 18, low rail 5 → 5. Not significant on its own (p 0.14); the gain is spread over face and yaw goals rather than concentrated in one cell. **H1 as pre-registered (face-change success +≥ 8 pp, no yaw / reposition loss > 2 pp): not met** — face +7.1 pp (4 of 56), yaw +4.7 pp, reposition 0; the change is still kept by the separate freeze rule (§5b), which uses the overall difference.

By drawn grasp and randomized physics (hyb39_top99 − ours38b_s, same trials): reference grasp 8 → 10 / 16, other CATALOG_35 grasps 26 → 25 / 40, new G39 grasps 75 → 81 / 124; mass ≥ median 58 → 60 / 90, < median 51 → 56 / 90; object friction < 0.6 55 → 59 / 85, ≥ 0.6 54 → 57 / 95; scale < 1 47 → 49 / 78, ≥ 1 62 → 67 / 102; test-split objects 51 → 56 / 90, training-split 58 → 60 / 90. No bin carries the gain alone.

Route usage (all 180 trials; ticks in which a route primitive acts / route adoptions per trial / trials with ≥ 1 route): ours38b_s 33.9 % / 0.77 / 83; hyb39_top99 34.9 % / 0.74 / 86; hyb39_sig10 55.7 % / 0.76 / 76. Scoring every candidate keeps the route rate unchanged and changes which route is taken; loosening the spread threshold lengthens route execution without more successes. Mean planning time per decision 1.35 s (ours38b_s) vs 1.61 s (hyb39_top99).

Failure classes under hyb39_top99: object pushed out of reach (`cube_lost`, xy > 0.42 m) 16, of which 11 while the MPC36 anchor acts and 5 within 20 ticks of a route; 13 of 16 in repose goals; workspace stop 2; start collision 1. Loss is not associated with the randomized physics (median object mass 0.20 kg lost vs 0.18 kg not lost; object friction 0.65 vs 0.61). Route endings (333 executed routes): settled 222, ended without the primitive finishing ("chunk" label) 78, acquisition timeout 19, navigation timeout 7, settle timeout 4, seat without support 2, seated 1. **Correction (09:03):** the 78 "chunk" endings were first read as cuts by the 80-tick cap and motivated the chunk-cap sweep (PLAN §5c); the label also covers the goal being reached during the route (51) and the episode budget ending (10); only 17 routes reached the cap (1 under hyb39_gopt).

### 5.2 H2 grasp choice (FINAL, 180 / 180; paired with ours38b_s; results/phase_3_9/analysis/cmp_ours38b_s_hyb39_gopt_dev39.json)
hyb39_gopt = ours38b_s with each tool held in its capability-optimized grasp (GRASP_OPT_39.json, §2b) instead of the trial's drawn G39 grasp; start, goal and physics identical. The optimized grasp equals the drawn one in 17 of 180 trials (9 → 9 successes there); in the other 163 the success count rises from 100 to 116.

| stratum | n | ours38b_s | hyb39_gopt | wins / losses | p (exact McNemar) |
|---|---|---|---|---|---|
| **all** | 180 | 109 | **125 (+16, +8.9 pp)** | 24 / 8 | **0.007** |
| face-change goals | 56 | 10 | 15 | 8 / 3 | 0.23 |
| yaw goals | 64 | 43 | 50 | 12 / 5 | 0.14 |
| reposition | 60 | 56 | 60 | 4 / 0 | 0.13 |
| repose / yaw | 33 | 16 | 23 | 10 / 3 | 0.09 |
| starts valid under both controllers | 157 | 94 | 109 | 22 / 7 | 0.008 |
| test-split object / training-split object | 90 / 90 | 51 / 58 | 63 / 62 | 15 / 3, 9 / 5 | – |
| test-split tool / training-split tool | 90 / 90 | 53 / 56 | 63 / 62 | 13 / 3, 11 / 5 | – |
| drawn grasp new G39 / other CATALOG_35 / reference | 124 / 40 / 16 | 75 / 26 / 8 | 86 / 30 / 9 | – | – |
| mass ≥ / < median | 90 / 90 | 58 / 51 | 66 / 59 | – | – |
| object friction ≥ 0.6 / < 0.6 | 95 / 85 | 54 / 55 | 67 / 58 | – | – |

Objects pushed out of reach fall from 21 to 12 (repose / yaw 8 → 1). Flagged starts (validity rule: not settled, drifted, or within 1.5 tolerances of the goal) are 19 under both; 8 trials change flag because the arm and tool settle differently, hence the valid-under-both row. Fixture rail (10 trials) is the only bin that drops (5 → 4).
**H2 as pre-registered (≥ +5 pp over the drawn grasp, paired): met on DEV39** (+8.9 pp, p 0.007). Kept by the freeze rule (§5b). The grasp choice used only training-split objects and simulated route-pool progress, no DEV39 or LOCKED39 outcome; one grasp policy was tested, so this DEV39 difference is not inflated by selection among grasp policies.

### 5.3 H3 retrained models (FINAL, 180 / 180; paired with ours38b_s; results/phase_3_9/analysis/cmp_ours38b_s_hyb39_m39_dev39.json)
hyb39_m39 = ours38b_s with the tick model l1_39 (anchor and route imagination) and the macro model l2_39all_s0 (§4), both trained with the randomized multi-grasp play P39; planner, gate and drawn grasp unchanged.

| stratum | n | ours38b_s | hyb39_m39 | wins / losses | p |
|---|---|---|---|---|---|
| **all** | 180 | 109 | 111 (+2, +1.1 pp) | 14 / 12 | 0.85 |
| face-change goals | 56 | 10 | 12 | 6 / 4 | 0.75 |
| yaw goals | 64 | 43 | 46 | 7 / 4 | 0.55 |
| reposition | 60 | 56 | 53 (−5.0 pp) | 1 / 4 | 0.38 |
| starts valid under both | 160 | 95 | 97 | – | – |

Objects pushed out of reach fall from 21 to 11, the route share of ticks rises from 33.9 % to 39.8 % and planning time per decision falls from 1.35 to 1.08 s, but the success count does not move. **H3 as pre-registered (≥ +3 pp): not met.** Not kept (freeze rule: < +4 of 180); reposition loses 5.0 pp, at the stratum limit. Reading: the retrained models predict held-out play better (§4) and lose fewer objects, yet the controller's decisions do not convert that into more successes, as with every model-only change since Phase 3.4.

### 5.4 ours36 reference on DEV39 (FINAL, 180 / 180; read after LOCKED39 was frozen and compared; results/phase_3_9/analysis/cmp_ours36_<B>_dev39.json)
The frozen Phase 3.6 controller ran on DEV39 as a reference only. Its jobs were queued last (PLAN §5d), so its DEV39 count was not available, and was not used, for any Phase 3.9 decision: 99 of its records existed when ours39 was frozen (09:03), and the rest finished at 12:04, after the LOCKED39 comparison.

| comparison (same 180 trials) | ours36 | B | wins / losses for B | p | face-change goals | yaw goals | reposition |
|---|---|---|---|---|---|---|---|
| B = ours38b_s (the development baseline) | **123** | 109 (−14, −7.8 pp) | 5 / 19 | **0.007** | 13 → 10 | 51 → 43 (p 0.039) | 59 → 56 |
| B = hyb39_gopt (= ours39) | 123 | 125 (+2, +1.1 pp) | 14 / 12 | 0.85 | 13 → 15 | 51 → 50 | 59 → 60 |
| B = hyb39_gopt, starts valid under both | 106 / 157 | 109 / 157 | 13 / 10 | – | – | – | – |

ours36 fails by timeout 42, object pushed out of reach 14, start collision 1. Its largest lead over ours38b_s is in repose / yaw goals (25 vs 16 of 33, 9 / 0) and on test-split tools (65 vs 53 of 90, p 0.002).

**Reading.** On these 180 development trials the Phase 3.8 hybrid was below the Phase 3.6 controller. Most of the grasp change's development gain (+16 over ours38b_s) recovers that deficit: hyb39_gopt is level with ours36 here (+2, p 0.85), including repose / yaw (23 vs 25). On LOCKED39, ours36 and ours38b_s are level (230 vs 231 of 341) and ours39 beats both by 19–20 (§6). The ours36-vs-ours38b_s difference therefore changes by about 8 pp between the two disjoint draws of the same 36 cells (−7.8 pp on DEV39, +0.3 pp on LOCKED39). This is large for paired binomial noise alone (≈ 2.4 standard errors), so it is a warning about the variance of single-seed comparisons on a few hundred trials. The seed-1 replication of LOCKED39 (PLAN §5h, §6b) is the test of whether the H4 margin is stable.
### 5.5 Two-change combination (FINAL, 180 / 180) and sweeps (PLAN §5d → §5e)
hyb39_t99g = hyb39_top99 + hyb39_gopt (every route candidate scored by the tick model, and the optimized grasp):

| comparison (same 180 trials) | A | B = hyb39_t99g | wins / losses for B | p | face-change goals A → B | yaw A → B | reposition A → B |
|---|---|---|---|---|---|---|---|
| vs ours38b_s | 109 | 118 (+9) | 19 / 10 | 0.14 | 10 → 10 | 43 → 48 | 56 → 60 |
| vs hyb39_top99 | 116 | 118 (+2) | 13 / 11 | 0.84 | 14 → 10 | 46 → 48 | 56 → 60 |
| vs hyb39_gopt | 125 | 118 (−7) | 7 / 14 | 0.19 | 15 → 10 | 50 → 48 | 60 → 60 |

The two kept changes do not add up: the combination keeps the grasp's reposition gain but loses the face-change gains of both (reorientation / face 5 of 29, vs 8 and 9). With 56 face-change trials, differences of 4–5 are within the trial-to-trial noise seen throughout (each single change flips 4–8 face trials in each direction), so this is evidence of no additivity, not of a harmful interaction. **Decision (PLAN §5e): ours39 is built on hyb39_gopt; hyb39_top99 is not part of it.**

Sweeps on hyb39_gopt (registered in §5e before any sweep result was read; hyb39_tg_edge3, a first version on hyb39_t99g, was stopped at 55 / 180 records and never analysed): hyb39_go_edge3 (edge risk weight 3.0), hyb39_go_re5 (routes every 5 ticks), hyb39_go_ch120 (route chunk cap 120), each paired with hyb39_gopt (results/phase_3_9/analysis/cmp_hyb39_gopt_hyb39_go_<x>_dev39.json):

| sweep on hyb39_gopt (125 / 180) | success | wins / losses | p | face / yaw / reposition | objects lost | status | rule (§5e) |
|---|---|---|---|---|---|---|---|
| hyb39_go_edge3 | 123 (−2) | 0 / 2 | 0.50 | 15 / 48 / 60 (gopt 15 / 50 / 60) | 11 (gopt 12) | FINAL 180 / 180 | not kept |
| hyb39_go_re5 | 124 (−1) | 0 / 1 | 1.00 | 15 / 49 / 60 | 12 | FINAL 180 / 180 | not kept |
| hyb39_go_ch120 | 125 (0) | 0 / 0 | 1.00 | 15 / 50 / 60 | 12 | FINAL 180 / 180 | not kept |

Edge risk 3.0 does act (36 of 180 trajectories differ, including 11 of the 12 trials in which hyb39_gopt loses the object), but only one loss is avoided and two yaw trials (5 mm step) are lost; a stronger penalty on the predicted end position does not stop the push-out, which suggests the loss happens inside a chosen action (prediction error) rather than by choosing an end state near the edge. Routes every 5 ticks barely binds (3 of 180 trajectories differ): routes are proposed only when MPC36 starts a new intention, and adoptions rise from 0.78 to 0.80 per trial (route share of ticks 32.3 → 32.5 %); one repose / yaw trial is lost. Chunk cap 120 changes 1 of 180 trajectories: under hyb39_gopt only 1 route ever reached the 80-tick cap (see the correction in §5.1), so the setting had nothing to act on.

**Freeze (PLAN §5e, 09:03): no sweep setting is kept → ours39 = hyb39_gopt** (the Phase 3.8 hybrid ours38b with each tool's capability-optimized grasp; models, gate, route ranking and planner parameters unchanged). Frozen in CONTROLLERS_39.json as `ours39` (identical copy, `frozen_from: hyb39_gopt`); DEV39: 125 / 180 = 69.4 % (ours38b_s 109 = 60.6 %). Selection bias: chosen among 9 configurations on these 180 trials; LOCKED39 is the unbiased test.

### 5.6 Physics probe (FINAL, diagnosis only; hyb39_top99; MANIFEST_39_drprobe.json, results/phase_3_9/eval/drprobe)
8 DEV39 trials (2 face, 2 yaw, 2 reposition, 2 face with a fixture; hash-chosen) re-run with start, goal, grasp and object scale fixed under three physics settings: light / slippery (density 150, friction object 0.35, table 0.40, tool 0.40, fixture 0.35), nominal (Phase 3.8 values, density 300, all 0.60), heavy / grippy (density 1,000; 0.90 / 0.80 / 0.90 / 0.90). Successes: light 5 / 8, nominal 5 / 8, heavy 4 / 8. Three trials change outcome across settings: a reposition trial succeeds only light (0.50 kg; fails at 0.99 and 3.3 kg), a face-change trial with a wall loses the object when light (0.39 kg) and succeeds nominal and heavy, a yaw trial fails only heavy (2.0 kg). Five trials have the same outcome in all three settings. The planner's random stream is keyed by trial id and so also differs between settings; with 8 trials this is a qualitative check (video probe39), not a sensitivity estimate. The paired physics bins in §5.1 (90 vs 90 trials) are the quantitative check.

### 5.7 Diagnostic D3 — oracle route ranking on the 56 DEV39 face-change trials (FINAL, PRIVILEGED; PLAN §5f; results/phase_3_9/eval/dev39/hyb39_gopt_orc)
hyb39_gopt_orc = hyb39_gopt with every route candidate executed in the simulator from the saved state (true randomized physics) and ranked by its measured outcome; same route pool, executor and gate margin. Not deployable, never eligible as ours39.

| face-change trials | n | hyb39_gopt (learned ranking) | oracle ranking | only learned / only oracle |
|---|---|---|---|---|
| **all** | 56 | 15 | **22 (+7)** | 1 / 8 (p 0.039) |
| reorientation / face | 29 | 9 | 14 | – |
| repose / face | 27 | 6 | 8 | – |
| with a fixture (2–10 mm) | 39 | 10 | 17 | – |
| no fixture | 17 | 5 | 5 | – |

Under the oracle, routes run in 36 of 56 trials (learned: 28) and take 37.1 % of ticks (learned: 13.3 %); objects lost 9 (10). Remaining oracle failures: 24 time out, 9 objects lost, 1 start collision. **Reading (rule written before the run: ≥ 6 extra successes ⇒ ranking remains a bottleneck): ranking remains a bottleneck after grasp optimization and under randomized physics**, with a smaller gap than in Phase 3.8 D1 (+7 of 56 here vs +16 of 121), and the whole gain is in fixture scenes: the oracle finds fixture-assisted face changes that the learned ranking rejects. Even with oracle ranking, 34 of 56 face trials fail, so proposal coverage or execution limits the rest.

## 6. LOCKED39 final comparison (FINAL, 341 / 341 per controller; seed 0; results/phase_3_9/eval/locked39/<ctrl>; paired exact McNemar; results/phase_3_9/analysis/cmp_<baseline>_ours39_locked39.json)
LOCKED39 was not read for any decision before ours39 was frozen (09:03, PLAN §5g). The three controllers ran on the same 341 trials: same starts, goals, randomized physics and fixture. ours38b_s and ours36 hold the trial's drawn grasp; ours39 holds its tool's capability-optimized grasp (part of the method, §2b). The two grasps coincide in 33 trials (18 successes for both ours38b_s and ours39 there).

| stratum | n | ours36 | ours38b_s | **ours39** | ours39 vs ours38b_s: wins / losses, p | ours39 vs ours36: wins / losses, p |
|---|---|---|---|---|---|---|
| **all** | 341 | 230 (67.4 %) | 231 (67.7 %) | **250 (73.3 %)** | **+19: 34 / 15, p 0.009** | **+20: 37 / 17, p 0.009** |
| starts valid under both controllers (pair with ours38b_s / pair with ours36) | 302 / 300 | 200 of 300 | 205 of 302 | 224 of 302 / 221 of 300 | +19: 30 / 11, p 0.004 | +21: 33 / 12, p 0.002 |
| reorientation / face change | 43 | 17 | 19 | 19 | 3 / 3, p 1.0 | 4 / 2, p 0.69 |
| reorientation / yaw | 65 | 56 | 58 | 60 | 4 / 2, p 0.69 | 6 / 2, p 0.29 |
| repose / face change | 50 | 8 | 6 | 9 | 7 / 4, p 0.55 | 5 / 4, p 1.0 |
| repose / yaw | 63 | 40 | 37 | 45 | 12 / 4, p 0.077 | 13 / 8, p 0.38 |
| reposition | 120 | 109 | 111 | 117 | 8 / 2, p 0.11 | 9 / 1, p 0.021 |
| no fixture | 111 | 79 | 74 | 83 | 13 / 4, p 0.049 | 11 / 7, p 0.48 |
| fixture wall / step / block / rail | 84 / 86 / 45 / 15 | 57 / 58 / 26 / 10 | 61 / 57 / 28 / 11 | 64 / 61 / 30 / 12 | – | – |
| fixture 10 mm | 47 | 18 | 21 | 20 | 2 / 3, p 1.0 | 2 / 0, p 0.50 |
| training-split object / test-split object | 175 / 166 | 114 / 116 | 114 / 117 | 122 / 128 | 14 / 6, 20 / 9 | 19 / 11, 18 / 6 |
| training-split tool / test-split tool | 169 / 172 | 118 / 112 | 117 / 114 | 133 / 117 | 21 / 5 (p 0.002), 13 / 10 (p 0.68) | 22 / 7 (p 0.008), 15 / 10 (p 0.42) |
| drawn grasp new G39 / CATALOG_35 / reference | 226 / 78 / 37 | 156 / 49 / 25 | 158 / 49 / 24 | 169 / 55 / 26 | – | – |
| drawn grasp family A-handle / A-head / T-handle / T-head / T-mid | 94 / 66 / 66 / 70 / 45 | 64 / 42 / 50 / 45 / 29 | 65 / 41 / 49 / 46 / 30 | 72 / 46 / 49 / 51 / 32 | – | – |
| object mass ≥ / < median | 171 / 170 | 113 / 117 | 115 / 116 | 126 / 124 | 17 / 6 (p 0.035), 17 / 9 | 21 / 8 (p 0.024), 16 / 9 |
| object friction < / ≥ 0.6 | 147 / 194 | 97 / 133 | 99 / 132 | 111 / 139 | 18 / 6 (p 0.023), 16 / 9 | 18 / 4 (p 0.004), 19 / 13 |

(The "wins / losses" columns count trials that only ours39 / only the baseline solves. Valid-under-both: the eval210 start-validity rule flags 32–33 starts per controller, because the arm and tool settle differently per grasp and controller; flagged trials keep their measured outcome in the "all" row.)

**H4 as pre-registered (frozen ours39 ≥ +5 pp over both ours38b and ours36 on LOCKED39, paired): met on seed 0; the pre-registered seed-1 replication did not reach the bar (two-seed gain +3.7 pp over each baseline, §6b).** +5.6 pp over ours38b_s and +5.9 pp over ours36, both p 0.009 (exact McNemar, two-sided). On starts valid under both controllers the gains are +6.3 pp (p 0.004) and +7.0 pp (p 0.002). The DEV39 gain of the grasp change (+8.9 pp over ours38b_s on 180) shrinks to +5.6 pp on the untouched set, as expected after selecting among ≥ 7 configurations on DEV39.

Where the gain comes from: yaw goals (repose / yaw +8 and +5) and reposition (+6 and +8); face-change goals stay level (28 of 93 vs 25 and 25). The gain is concentrated on training-split tools (+16 vs ours38b_s, p 0.002); on test-split tools it is +3 (p 0.68). The tools' optimized grasps were chosen on training objects only (§2b), but each tool's grasp is chosen for that tool, so a held-out tool is not "unseen" for grasp choice; part of the smaller test-tool gain is explained by smaller capability gaps between drawn and chosen grasps on those LOCKED39 trials (§6a). The gain appears in every drawn grasp family except T-handle (49 → 49 vs ours38b_s), the family that most optimized grasps belong to (144 of 341 ours39 trials hold a T-handle grasp).

Failure classes (failed trials 91 / 110 / 111 for ours39 / ours38b_s / ours36): no goal by the 600-tick budget 70 / 94 / 89; object pushed out of reach (`cube_lost`) 19 / 16 / 21; workspace stop 1 / 0 / 1; force limit 1 / 0 / 0. Unlike on DEV39 (21 → 12), the optimized grasp does not reduce lost objects on LOCKED39 (16 → 19); 16 of ours39's 19 losses are in face-change goals (repose / face 10, reorientation / face 6). Three-way agreement: all three succeed in 199 trials and all fail in 66; ours39 alone succeeds in 20, ours39 alone fails in 7.

Cost: median wall time per trial 45 s (ours39), 47 s (ours38b_s), 32 s (ours36); median time to success 106 / 126 / 84 ticks (10 Hz). Mean planning time per decision 1.29 s (ours39), 1.03 s (ours38b_s), 0.44 s (ours36).

## 6a. Mechanism check: does the capability gap predict where the optimized grasp helps? (EXPLORATORY, post hoc; no new runs; scripts/v39/capgain39.py → results/phase_3_9/analysis/capgain39.json)
Per trial, gap = capability of the tool's chosen grasp − capability of the trial's drawn grasp (both from GRASP_OPT_39.json, measured on training-object states before any evaluation). Pairs: ours38b_s (drawn grasp) vs the same controller with the chosen grasp (hyb39_gopt on DEV39, ours39 on LOCKED39 seed 0). The bins were chosen at analysis time, after the LOCKED39 result, so this is exploratory evidence about the mechanism, not a pre-registered test.

| capability gap | DEV39: n, drawn → chosen, wins / losses | LOCKED39: n, drawn → chosen, wins / losses | both sets: wins / losses, p (exact McNemar) |
|---|---|---|---|
| 0 (chosen = drawn grasp) | 17, 9 → 9, 0 / 0 | 33, 18 → 18, 0 / 0 | 0 / 0 |
| 0–0.05 | 46, 30 → 32, 4 / 2 | 73, 54 → 58, 7 / 3 | 11 / 5, p 0.21 |
| 0.05–0.10 | 59, 38 → 38, 5 / 5 | 107, 74 → 75, 7 / 6 | 12 / 11, p 1.0 |
| 0.10–0.20 | 27, 15 → 21, 7 / 1 | 77, 59 → 62, 7 / 4 | 14 / 5, p 0.064 |
| ≥ 0.20 | 31, 17 → 25, 8 / 0 | 51, 26 → 37, 13 / 2 | **21 / 2, p < 0.001** |

Rank correlation between the gap and the paired outcome change (−1 / 0 / +1) over trials whose grasp differs: DEV39 ρ = +0.23 (163 trials, p 0.003), LOCKED39 ρ = +0.12 (308, p 0.040), both +0.16 (471, p < 0.001).

Reading: (1) Where the chosen grasp equals the drawn one, the two controllers have identical outcomes on every trial (same seed), so the grasp is the only difference between them. (2) The gain concentrates where the training-object capability score says the drawn grasp is much worse: 82 trials with a gap ≥ 0.20 carry 21 of the 58 wins and 2 of the 23 losses. Gaps under 0.10 (285 trials) are a wash (23 / 16).

Tool split: on LOCKED39 the drawn grasps of test-split tools happen to lie closer to the chosen ones (mean gap 0.092 vs 0.124 for training-split tools; gap ≥ 0.20 in 12 vs 39 trials), and the large-gap trials carry 11 / 0 wins / losses on training-split tools vs 2 / 2 on test-split tools. On DEV39 the test-split tools gained as much as the training-split ones (13 / 3 vs 11 / 5). So part of the smaller test-tool gain on LOCKED39 comes from fewer badly drawn grasps there, not necessarily from a tool-generalization deficit; note that every tool's grasp was chosen with training-split objects, whichever split the tool belongs to. So the offline capability score transfers to closed-loop success on new objects, starts and physics, but only as a coarse signal: it separates clearly bad grasps from good ones, not good grasps from each other. Face-change goals gain little from the grasp change (§6); whether the capability score under-represents face-change progress was not tested.

## 6b. Seed-1 replication of LOCKED39 (FINAL, 341 / 341 per controller; PLAN §5h, written before any seed-1 job; results/phase_3_9/eval/locked39_s1/<ctrl>; scripts/v39/pool39.py → results/phase_3_9/analysis/pool39_locked39.json; cmp_<baseline>_ours39_locked39_s1.json)
Seed 1 changes only the controllers' random streams and the simulator reset seed (PLAN §5h). Starts, goals, physics draws, fixtures and drawn grasps are those of seed 0. Nothing was tuned or changed between the seeds.

| set | n | ours39 | ours38b_s | ours36 | ours39 vs ours38b_s | ours39 vs ours36 |
|---|---|---|---|---|---|---|
| seed 0 (FINAL, §6) | 341 | 250 | 231 | 230 | +19 (+5.6 pp): 34 / 15, p 0.009 | +20 (+5.9 pp): 37 / 17, p 0.009 |
| seed 1 (FINAL) | 341 | 237 | 231 | 232 | +6 (+1.8 pp): 26 / 20, p 0.46 | +5 (+1.5 pp): 29 / 24, p 0.58 |
| seed 1, starts valid under both controllers | 306 / 300 | 217 / 214 | 212 of 306 | 208 of 300 | +5: 22 / 17, p 0.52 | +6: 25 / 19, p 0.45 |
| **both seeds (682 trial–seed pairs; pre-registered test)** | 682 | **487** | 462 | 462 | **+25 (+3.7 pp): 60 / 35, p 0.013** | **+25 (+3.7 pp): 66 / 41, p 0.020** |
| both seeds, trial-clustered check (per-trial sum over the two seeds) | 341 trials | – | – | – | trials better / worse 44 / 27, exact sign-flip p 0.031 | 49 / 32, p 0.034 |

**Reading rule (PLAN §5h): not replicated.** The two-seed gain is +3.7 pp over each baseline, below the +5 pp bar. The seed-1 gain is positive over both baselines (+6 and +5 of 341) but small and not significant. As pre-registered, the H4 verdict stays the seed-0 verdict (met); the report states that the seed-0 margin did not replicate. The best estimate of ours39's advantage on LOCKED39 is the two-seed +3.7 pp (25 of 682 trial–seed pairs over each baseline), not the seed-0 +5.6 / +5.9 pp. The pre-registered pooled McNemar treats the two seeds of a trial as independent; the trial-clustered sign-flip test does not and gives p 0.031 and 0.034.

Seed-to-seed variation: own counts ours39 250 → 237, ours38b_s 231 → 231, ours36 230 → 232; 41, 46 and 40 of 341 trials change outcome between seeds. Of ours39's 34 seed-0 wins over ours38b_s, 13 are wins again on seed 1 (vs ours36: 12 of 37); 5 trials are losses on both seeds (vs ours36: 4).

| stratum | trials per seed | seed 1: ours39 / ours38b_s / ours36 | seed 1 wins / losses vs ours38b_s; vs ours36 | both seeds: ours39 / ours38b_s / ours36 | both seeds wins / losses (p) vs ours38b_s; vs ours36 |
|---|---|---|---|---|---|
| face-change goals | 93 | 22 / 24 / 21 | 5 / 7; 9 / 8 | 50 / 49 / 46 of 186 | 15 / 14 (p 1.0); 18 / 14 (p 0.60) |
| yaw goals | 128 | 98 / 97 / 102 | 13 / 12; 11 / 15 | 203 / 192 / 198 of 256 | 29 / 18 (p 0.14); 30 / 25 (p 0.59) |
| reposition | 120 | 117 / 110 / 109 | 8 / 1; 9 / 1 | 234 / 221 / 218 of 240 | **16 / 3 (p 0.004); 18 / 2 (p < 0.001)** |
| training-split tools | 169 | 125 / 118 / 120 | 16 / 9; 16 / 11 | 258 / 235 / 238 of 338 | **37 / 14 (p 0.002); 38 / 18 (p 0.011)** |
| test-split tools | 172 | 112 / 113 / 112 | 10 / 11; 13 / 13 | 229 / 227 / 224 of 344 | 23 / 21 (p 0.88); 28 / 23 (p 0.58) |
| no fixture | 111 | 76 / 73 / 75 | 9 / 6; 8 / 7 | 159 / 147 / 154 of 222 | 22 / 10 (p 0.050); 19 / 14 (p 0.49) |
| one fixture | 230 | 161 / 158 / 157 | 17 / 14; 21 / 17 | 328 / 315 / 308 of 460 | 38 / 25 (p 0.13); 47 / 27 (p 0.027) |

(Stratum p values: exact McNemar over trial–seed pairs, uncorrected for the 7 strata; descriptive.)

What holds on both seeds: the gain in reposition goals (8 / 1 and 9 / 1 on seed 1 alone) and on training-split tools. What does not: the seed-0 yaw-goal gain (repose / yaw 12 / 4 on seed 0) is absent on seed 1 (13 / 12 over yaw goals vs ours38b_s), and face-change goals are level on both seeds. Test-split tools show no gain on either seed.

Failure classes on seed 1 (failed trials 104 / 110 / 109 for ours39 / ours38b_s / ours36): no goal by the 600-tick budget 76 / 90 / 87; object pushed out of reach 26 / 17 / 22; force limit 2 / 0 / 0; workspace stop 0 / 3 / 0. Over both seeds ours39 times out less than ours38b_s (146 vs 184 of 682) but loses more objects (45 vs 33); 15 of its 26 seed-1 losses are in face-change goals.

Mechanism check on seed 1 (§6a analysis applied unchanged to locked39_s1; scripts/v39/capgain39.py): where the chosen grasp equals the drawn one (33 trials) outcomes are again identical (23 / 23); rank correlation of the capability gap with the paired outcome change ρ = +0.16 (308 trials with different grasps, p 0.004; seed 0: +0.12); gap ≥ 0.20: 11 / 4 wins / losses (p 0.12; seed 0: 13 / 2); gap 0–0.05: 1 / 4; 0.05–0.10: 8 / 9; 0.10–0.20: 6 / 3. The gap still predicts the direction of the change, with a weaker top bin.

## 7. Geometry erratum (found 2026-11-14 15:10 by the user, after the phase closed; scripts/geom_audit.py → results/object_decomp/audit.json)
**What was wrong.** Since the mesh objects were introduced (2026-10-29, `src/opportunistic_play/envs/cube_scene.py`), every target object collided in the simulator as **one convex hull** of its collision mesh: for YCB objects the hull of ManiSkill's decomposed collision.ply, for Google Scanned Objects the hull of the scan (`scripts/v2/audit_assets.py` had written collision.ply as that hull). Cavities, overhangs and gaps between parts did not exist physically; mass was the declared value, but centre of mass and inertia were the hull's. Every result of Phases 2.7–3.9 with mesh target objects, including all of this phase, was obtained with this geometry. The held tools were not affected (non-convex tools used CoACD pieces since Phase 3.1).
**Render.** Objects with scale ≠ 1 were drawn as the hull in flat orange instead of the textured scan. Phase 3.9 randomizes scale in every trial, so every Phase 3.9 video shows orange hulls. The orange hull is the geometry the simulator actually used, so the videos are faithful to the physics, but not to the object. Earlier phases (scale 1) drew the textured scan over hull physics.

How much the hull differs from the object (36 benchmark objects of Phases 3.5–3.9; pieces = convex decomposition, fill = piece volume / hull volume):

| class | objects | FULL39 trials (of 521) | examples (fill) |
|---|---|---|---|
| strongly concave: fill < 0.75 | 12 | 181 | plant pot (0.28), Rahzar figure (0.25), Lego Friends playset (0.29), bunny rattle (0.35), dollhouse swing (0.39), Rocket Raccoon figure (0.40), letter holder (0.40), Nintendo 3DS XL (0.44), toothbrush holder (0.53), rhino (0.62), wagon (0.63), Thomas engine (0.74) |
| moderately concave: 0.75 ≤ fill < 0.90 | 5 | – | boat (0.75), Vtech turtle (0.82), triceratops (0.83), Duplo brick (0.86), dollhouse sink (0.89) |
| near-convex or concave by surface gap only | 19 | – | boxes, cartridges, cosmetics bottles, crayon box |

(23 of 36 objects, 334 of 521 trials, fail the stricter rule "fill ≥ 0.90 and hull within 5 mm of the scan on 95 % of its area"; the fill of near-convex objects exceeds 1 by up to 12 % because pieces overlap slightly.) One object, the Lego Friends playset scan, is several separate pieces; as one rigid body it is implausible under either geometry and should leave future benchmarks.

**Fix (commits 1212f2d9, f6b4aad6).** `src/opportunistic_play/objdecomp.py`: YCB objects use ManiSkill's decomposed collision.ply; Google Scanned Objects are decomposed with CoACD (threshold 0.04, ≤ 32 pieces, seed 0), cached once per object with sha256 in results/object_decomp/<asset>. `cube_scene` (`object_collision`, default "decomp"; "hull" or OPLAY_OBJ_COLLISION=hull reproduces every earlier record): one convex shape per piece, mass at the trial's value, centre of mass and inertia of the pieces, the textured scan scaled like the simulated object. Every new record carries `object_collision`. Tests: tests/test_objdecomp.py (a downward ray reaches inside the pot only with the decomposition; mass, centre of mass and inertia scale correctly; pieces and scan share one frame and extent). Planner side unchanged: the planners' object model (resting faces, signed distance) remains the hull; resting faces on a flat table are exactly the hull's, the signed distance is conservative near cavities.

**Sensitivity (FINAL, 16:32; scripts/v39/geomcmp39.py → results/phase_3_9/analysis/geomcmp39.json).** On DEV39 the corrected geometry leaves both controllers' success counts and the grasp gain essentially unchanged. Setup: DEV39 (180 trials, seed 0) re-run with the convex decomposition for hyb39_gopt (= ours39's configuration) and ours38b_s, paired trial by trial with the hull records of §5 (results/phase_3_9/eval/dev39_decomp/<ctrl>; queue q_geom39b, commit f6b4aad6; all 360 records carry `object_collision` = "decomp"). Nothing else changed: play data, world models, outcome models and the planners' hull object model are the ones built under hull physics (no retraining).

| controller | trials | hull | decomposition | decomp-only / hull-only successes | exact McNemar p |
|---|---|---|---|---|---|
| hyb39_gopt (ours39's configuration) | all 180 | 125 | 123 | 10 / 12 | 0.83 |
| | strongly concave objects (fill < 0.75), 58 | 40 | 38 | 2 / 4 | 0.69 |
| | other objects, 122 | 85 | 85 | 8 / 8 | 1 |
| ours38b_s (Phase 3.8 baseline) | all 180 | 109 | 111 | 15 / 13 | 0.85 |
| | strongly concave objects, 58 | 37 | 40 | 5 / 2 | 0.45 |
| | other objects, 122 | 72 | 71 | 10 / 11 | 1 |

Grasp gain (hyb39_gopt vs ours38b_s, same geometry, wins / losses):

| trials | under the hull | under the decomposition |
|---|---|---|
| all 180 | 125 vs 109, 24 / 8, p 0.007 | 123 vs 111, 19 / 7, p 0.029 |
| strongly concave objects, 58 | 40 vs 37, 5 / 2, p 0.45 | 38 vs 40, 2 / 4, p 0.69 |
| other objects, 122 | 85 vs 72, 19 / 6, p 0.015 | 85 vs 71, 17 / 3, p 0.003 |
| face-change goals, 56 | 15 vs 10, 8 / 3, p 0.23 | 13 vs 11, 5 / 3, p 0.73 |
| yaw goals, 64 | 50 vs 43, 12 / 5, p 0.14 | 50 vs 46, 8 / 4, p 0.39 |
| reposition, 60 | 60 vs 56, 4 / 0, p 0.13 | 60 vs 54, 6 / 0, p 0.031 |

How much the geometry moves single outcomes: 22 / 180 (12 %) trials change outcome for hyb39_gopt and 28 / 180 (16 %) for ours38b_s, with no net direction. For scale, re-running the same controller with another seed on LOCKED39 (hull) changes 41 / 341 (12 %, ours39), 46 / 341 (13 %, ours38b_s) and 40 / 341 (12 %, ours36) outcomes. Failure classes, hull → decomposition: hyb39_gopt object lost 12 → 16, timeout 40 → 38, force limit 0 → 1, workspace stop 2 → 2, start-state collision 1 → 0; ours38b_s object lost 21 → 15, timeout 48 → 50, workspace stop 1 → 2, start-state collision 1 → 2.

Reading and limits. On DEV39 the Phase 3.9 totals and the grasp gain hold under the corrected geometry. The gain on strongly concave objects was small under the hull (5 / 2) and reverses under the decomposition (2 / 4); with 58 trials neither is distinguishable from zero. Limits: one seed; DEV39 only, which is previously evaluated (it selected ours39's configuration); LOCKED39 was not re-run under the decomposition; the models were trained on hull physics and the planner still models the object as its hull, so this measures the evaluated controllers' sensitivity to the simulator geometry, not what a pipeline built on the corrected geometry would reach.

Video: results/phase_3_9/videos/geom39/compare.mp4 (571 s at 1.0×; 12 DEV39 trials of strongly concave objects, hyb39_gopt, same trial per row with the hull (left) and the decomposition (right): the 2 decomposition-only successes, the 4 hull-only successes, then 6 more in hash order). Curated rows, not a rate.

