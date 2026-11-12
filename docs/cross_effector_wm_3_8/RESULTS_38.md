# Phase 3.8 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-12 22:40 CET. Status legend: FINAL (all planned records present), PARTIAL (n of N), PENDING, FAILED.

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

## 3. Collection comparison, pilot round (FINAL for the pilot budget; results/phase_3_8/analysis/gr38_pilot.json; 16 contexts × ≈ 6,000 charged ticks per arm, same contexts, seeds, proposer, executor, K = 6)
"Rare transitions" = macro edges (cell|touching > family > cell|endpoint) seen ≤ 2 times in the pooled data of all five arms; "completed pivots" = tpivot/hpivot releases after the critical angle or the target rotation; overhead = root-validation + restore-validation ticks (charged).

| arm | charged ticks | reset overhead ticks | distinct fine nodes | distinct macro edges (pooled) | settled face changes | handoffs | completed pivots | rare transitions | objects lost | restore validity |
|---|---|---|---|---|---|---|---|---|---|---|
| A ordinary roots + uniform | 106,896 | 2,268 | 221 | 224 | 214 | 48 | 85 | 62 | 108 | 0.96 |
| B diverse roots + uniform (OmniReset-style) | 105,610 | 2,197 | 254 | 265 | 253 | 57 | 97 | 80 | 83 | 0.92 |
| C diverse + local best-child (G0c) | 107,262 | 2,161 | 257 | 293 | 359 | 60 | 151 | 89 | 53 | 0.95 |
| D diverse + fine-graph global reset (GR) | 100,333 | 2,138 | 285 | 271 | 299 | 57 | 116 | 75 | 50 | 0.90 |
| E diverse + coupled macro/fine (ours) | 104,605 | 4,209 | 312 | 319 | 352 | 73 | 118 | 138 | 48 | 0.84 |

| contrast (per 1,000 charged ticks, paired over 16 contexts: Δ (b>a / a>b, Wilcoxon p)) | fine nodes | macro edges | face changes | handoffs | rare transitions |
|---|---|---|---|---|---|
| A → B | +0.37 (12/4, p 0.039) | +0.45 (9/7, p 0.274) | +0.54 (9/7, p 0.231) | +0.08 (8/4, p 0.347) | +0.20 (8/6, p 0.397) |
| A → C | +0.38 (13/3, p 0.093) | +0.67 (12/4, p 0.083) | +1.35 (12/4, p 0.005) | +0.12 (7/5, p 0.308) | +0.27 (11/4, p 0.156) |
| A → D | +0.91 (15/1, p 0.001) | +0.76 (11/5, p 0.105) | +0.96 (10/6, p 0.074) | +0.14 (7/4, p 0.328) | +0.16 (8/5, p 0.249) |
| A → E | +0.83 (16/0, p 0.000) | +1.61 (14/2, p 0.000) | +1.26 (13/3, p 0.000) | +0.29 (9/3, p 0.060) | +0.78 (14/1, p 0.001) |
| B → E | +0.47 (12/4, p 0.005) | +1.16 (14/2, p 0.005) | +0.72 (12/4, p 0.021) | +0.20 (9/3, p 0.028) | +0.58 (11/4, p 0.023) |
| C → E | +0.45 (13/3, p 0.006) | +0.94 (10/6, p 0.044) | -0.09 (8/8, p 0.900) | +0.17 (8/4, p 0.347) | +0.51 (11/5, p 0.058) |
| D → E | -0.08 (9/7, p 0.860) | +0.86 (12/4, p 0.034) | +0.29 (8/8, p 0.495) | +0.14 (9/3, p 0.084) | +0.62 (11/4, p 0.020) |
| B → C | +0.01 (7/9, p 0.821) | +0.22 (11/5, p 0.375) | +0.82 (11/5, p 0.021) | +0.03 (6/5, p 0.657) | +0.06 (7/8, p 0.865) |
| B → D | +0.55 (12/4, p 0.011) | +0.31 (11/5, p 0.105) | +0.43 (11/4, p 0.047) | +0.06 (7/4, p 0.424) | -0.04 (7/7, p 0.826) |
| C → D | +0.53 (14/2, p 0.002) | +0.09 (9/7, p 0.632) | -0.39 (7/9, p 0.252) | +0.03 (6/5, p 0.929) | -0.11 (8/7, p 0.865) |

Root acceptance (E, all families, accepted / tried): partial 55/55, seated 16/64, partial_sup 46/53, balanced 51/51, near_step 79/86, near 34/66, ordinary 90/91, face 66/68. Realised E buckets: root 312, local 297, glob 291, err 326.

Reading (coverage; the primary H2/H3 metric — held-out L2 error — is in §4): the coupled collector E visits more distinct fine nodes than ordinary-root uniform play in 16 / 16 contexts and produces 1.6 more distinct macro edges, 1.3 more settled face changes and 0.8 more rare transitions per 1,000 ticks (all p ≤ 0.001). Root diversity alone (A → B) adds fine nodes (p 0.039) but not macro edges, face changes or rare transitions at this budget. Against fine-graph-only global resets (D → E) the coupling adds macro-edge coverage (+0.86, p 0.034) and rare transitions (+0.62, p 0.020) at equal fine-node coverage; against local best-child continuation (C → E) it adds fine nodes and macro edges but not face changes (C produces the most face changes and completed pivots: continuing from a tilted child is the cheapest way to finish a tip). Costs: E restores transient/handoff states, whose validity is 0.84 (settled-only arms 0.90–0.96), and spends 4 % of its budget on root/restore validation (others 2 %).

Segments for Gate B (seg38_pilot): 11,714 rows (train 8,885 / val 2,829; per arm A 2,437 / B 2,385 / C 2,418 / D 2,230 / E 2,244; face-change rows A 203 / B 229 / C 329 / D 266 / E 325).
