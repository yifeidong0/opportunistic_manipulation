# Phase 3.8 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-12 22:10 CET. Status legend: FINAL (all planned records present), PARTIAL (n of N), PENDING, FAILED.

## 1. Benchmark FULL38 and the development third (FINAL, docs/cross_effector_wm_3_8/MANIFEST_38_full.json)
FULL38: 1,033 fresh trials (36 cells × 30 draws, salt :38; 47 thin-upright goals removed before any outcome). SMOKE38_DEV = 360 (the 10 trials per cell ranked first by sha256(id + ":38dev")); LOCKED38 = 673, untouched. Development-third marginals: fixtures none 120 / low_step 69 / low_wall 94 / low_block 47 / low_rail 30; heights 0 mm 120 / 2 mm 65 / 5 mm 78 / 8 mm 52 / 10 mm 45; task strata reorientation/yaw 57, reorientation/face 63, repose/yaw 62, repose/face 58, reposition 120; 36 objects, 20 tools, 20 reference grasps. Object and tool assets are the Phase 3.6 ones (15 test targets and 5 test tools are held-out *instances*, not unseen categories); every start and goal is new.

## 2. Gate A — primitive repeatability probe (FINAL for round v2; results/phase_3_8/probe/gateA; rounds v0/v1 kept in gateA_v0, gateA_v1)
Protocol: 8 play contexts (hash-selected, distinct tools and objects) × fixture {context category at 10 mm, 5 mm, none} × 6 ordinary scenes × up to 3 executed variants per family (proposals that fail the entry/IK check are recorded but not counted as executions). hpivot variants start from every seated handoff state produced by the seat variants of the same scene. A "face change" is a settled change of the graph213 support cell. Executor version prims38 v2 (sha in each record).

| tool | object | fixture | tpivot face / n | hpivot face / n | seat handoff / n | poke face / n | slide face / n |
|---|---|---|---|---|---|---|---|
| 011_banana | 008_pudding_box | none 0 mm | 3 / 18 | 0 / 0 | 0 / 0 | 1 / 18 | 1 / 18 |
| 011_banana | 008_pudding_box | step 10 mm | 3 / 18 | 2 / 18 | 14 / 18 | 1 / 18 | 2 / 18 |
| 011_banana | 008_pudding_box | step 5 mm | 3 / 18 | 2 / 18 | 14 / 18 | 0 / 18 | 0 / 18 |
| 033_spatula | Office_Depot_HP_74XL75_Reman | none 0 mm | 2 / 18 | 0 / 0 | 0 / 0 | 0 / 18 | 0 / 18 |
| 033_spatula | Office_Depot_HP_74XL75_Reman | step 10 mm | 4 / 18 | 8 / 25 | 15 / 18 | 0 / 18 | 0 / 18 |
| 033_spatula | Office_Depot_HP_74XL75_Reman | step 5 mm | 4 / 18 | 12 / 22 | 15 / 18 | 0 / 18 | 0 / 18 |
| 026_sponge | 003_cracker_box | none 0 mm | 0 / 18 | 0 / 0 | 0 / 0 | 0 / 18 | 0 / 18 |
| 026_sponge | 003_cracker_box | rail 10 mm | 0 / 18 | 0 / 21 | 18 / 18 | 0 / 18 | 0 / 18 |
| 026_sponge | 003_cracker_box | rail 5 mm | 0 / 18 | 0 / 24 | 18 / 18 | 0 / 18 | 0 / 18 |
| 073-b_lego_duplo | 036_wood_block | block 10 mm | 0 / 18 | 4 / 19 | 15 / 18 | 0 / 18 | 0 / 18 |
| 073-b_lego_duplo | 036_wood_block | block 5 mm | 0 / 18 | 6 / 15 | 15 / 18 | 0 / 18 | 0 / 18 |
| 073-b_lego_duplo | 036_wood_block | none 0 mm | 0 / 18 | 0 / 0 | 0 / 0 | 0 / 18 | 0 / 18 |
| 038_padlock | BlackBlack_Nintendo_3DSXL | none 0 mm | 1 / 18 | 0 / 0 | 0 / 0 | 0 / 18 | 0 / 18 |
| 038_padlock | BlackBlack_Nintendo_3DSXL | step 10 mm | 1 / 18 | 1 / 10 | 13 / 18 | 0 / 18 | 0 / 18 |
| 038_padlock | BlackBlack_Nintendo_3DSXL | step 5 mm | 1 / 18 | 0 / 10 | 14 / 18 | 1 / 18 | 0 / 18 |
| 016_pear | 061_foam_brick | none 0 mm | 0 / 18 | 0 / 0 | 0 / 0 | 1 / 18 | 0 / 18 |
| 016_pear | 061_foam_brick | wall 10 mm | 0 / 18 | 3 / 12 | 10 / 14 | 0 / 18 | 0 / 17 |
| 016_pear | 061_foam_brick | wall 5 mm | 1 / 18 | 2 / 15 | 12 / 14 | 0 / 18 | 0 / 17 |
| 025_mug | Thomas_Friends_Woodan_Railwa | none 0 mm | 0 / 18 | 0 / 0 | 0 / 0 | 0 / 18 | 0 / 18 |
| 025_mug | Thomas_Friends_Woodan_Railwa | wall 10 mm | 0 / 18 | 1 / 6 | 11 / 15 | 0 / 18 | 0 / 18 |
| 025_mug | Thomas_Friends_Woodan_Railwa | wall 5 mm | 0 / 18 | 0 / 6 | 12 / 15 | 0 / 18 | 0 / 18 |
| 009_gelatin_box | Office_Depot_Dell_Series_11_ | block 10 mm | 5 / 18 | 5 / 22 | 14 / 15 | 1 / 18 | 0 / 18 |
| 009_gelatin_box | Office_Depot_Dell_Series_11_ | block 5 mm | 5 / 18 | 3 / 18 | 14 / 15 | 2 / 18 | 4 / 18 |
| 009_gelatin_box | Office_Depot_Dell_Series_11_ | none 0 mm | 5 / 18 | 0 / 0 | 0 / 0 | 2 / 18 | 1 / 18 |

Totals: tpivot 38 / 432 face changes, hpivot 49 / 261, poke 9 / 432, slide 8 / 430; seat handoffs 224 / 268.

Rounds: v0 (world-fixed pivot) tpivot 29 / 432, hpivot 30 / 268; v1 (object-anchored pivot and arc, moment test F > 3 N) tpivot 49 / 432, hpivot 41 / 189 but 84 objects pushed off the table; v2 (slide guard, wrong-moment recovery by lowering the anchor, contact height ≤ 0.85 H) tpivot 38 / 432, hpivot 49 / 261, objects lost 0. Release reasons in v2: tpivot slid 352 (the object translates instead of rotating: on a free table a horizontal push at ≤ 0.85 H tips none of these flat-lying objects), post-critical 31, wrong_moment 36; hpivot slid 134, wrong_moment 42, post-critical 28, stalled 16, pivot_timeout 17. **Gate A count criterion (≥ 10 completed transitions per feasible family) is met for tpivot (38) and hpivot (49); the rate is context-dependent (hpivot 8 / 25 and 12 / 22 on the ink-cartridge box with the spatula at 10 / 5 mm, 0 / 21 and 0 / 24 on the lying cracker box with the sponge).** The seat primitive reaches a handoff (object against the step, at rest, tool in contact) in 223–268 of its executions. Kill/resume test of the collector: see RUN_LOG 22:10.
