# Phase 3.8 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-14 01:34 CET. Status legend: FINAL (all planned records present), PARTIAL (n of N), PENDING, FAILED.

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

## 3c. Second coupled collection round with the model-error bucket live (E2; FINAL; results/phase_3_8/analysis/gr38_fullE2.json)
E2 = arm E re-run on the same 32 contexts with seed 39 and the full-round macro model (full_all_s0) scoring every executed branch; the model-error bucket (25 %) restores the archived states whose branches the model predicted worst (per-branch L2 error stored in the records). Charged ticks E 389,386 vs E2 393,504; restore validity 0.85 vs 0.90; objects lost 193 vs 212.

| E → E2 (per 1,000 ticks, 32 contexts) | fine nodes | macro edges | face changes | pivots | rare |
|---|---|---|---|---|---|
| Δ (E2>E / E>E2, p) | -0.06 (13/19, p 0.38) | -0.27 (12/19, p 0.26) | -0.25 (14/17, p 0.32) | -0.11 (17/14, p 0.67) | +0.01 (13/15, p 0.96) |

Macro models (Huber, balanced; val = 9,481 rows / 1,049 face changes of the A–E+E2 split, results/phase_3_8/analysis/gateB_fullE2.json): no-motion 78.8° face / regret 24.8°; E-only 57.8° / 19.6°; E2-only 64.5° / 19.1°; pooled A–E (30.8k rows) 55.8° / 16.1°; pooled A–E+E2 (37.2k rows) 52.2° / 15.5° (face recall 0.59, ρ 0.25).

Reading: the model-error bucket changed neither coverage (all contrasts n.s.) nor, when used alone, the macro model's held-out error (E2-only is worse than E-only: 64.5° vs 57.8°, a seed-level difference of the same collector or a sign that model-error-selected states are harder to learn from); pooling the extra 9k rows improves the pooled model by 3.6° on face rows and 0.6° of regret. The acquisition → model → acquisition loop closed once without a measurable second-round gain; a third round is not justified by this evidence.

### 3d Fixture-leaning collection F (user amendment H8; FINAL; results/phase_3_8/analysis/gr38_F.json; 32 pilot contexts × 12,000 charged ticks, seed as E)
Arm F = arm E (coupled two-graph guidance) with two new root families (fix_edge: an object edge aligned with the fixture at 0–3 cm, varied up-face; fix_lean: the object resting against the fixture) at 30 % of the root draws and the push proposals biased toward the fixture-facing side at varied contact heights. Per 1,000 charged ticks, paired over the 32 contexts (Wilcoxon; b_gt_a = contexts where F > E):

| metric / 1,000 ticks | E | F | F − E | F > E / E > F | p |
|---|---|---|---|---|---|
| nodes | 2.59 | 2.33 | -0.26 | 16 / 16 | 0.246 |
| n_macro | 4.62 | 4.86 | +0.24 | 18 / 13 | 0.347 |
| face | 3.53 | 3.99 | +0.46 | 21 / 10 | 0.126 |
| handoffs | 0.51 | 0.74 | +0.23 | 16 / 8 | 0.009 |
| pivots | 1.33 | 2.07 | +0.74 | 21 / 10 | 0.019 |
| rare | 0.81 | 1.00 | +0.20 | 17 / 13 | 0.289 |

Totals: F 1,605 settled face changes, 844 completed pivots (1,468 hpivot attempts vs 561 under E), 303 seat handoffs; roots drawn fix_edge 276 (valid 270), fix_lean 192 (191); restore validity 0.851 (E 0.852); wall 3.1 h vs 4.2 h. Reading: the fixture-leaning strategy raises completed pivots (+0.74 / 1,000 ticks, p 0.019) and seat handoffs (+0.23, p 0.009) and leans face changes upward (+0.46, p 0.13) at the same budget, with no coverage loss (nodes −0.26, p 0.25); the 272 development-triple contexts (Fd, 12,000 ticks each) were collected with the same arm for the wm38b models (§4.8).

## 4. Gate B — macro model L2-38 on the pilot segments (round v0; results/phase_3_8/analysis/gateB_pilot_v0.json; models results/phase_3_8/models/l2_pilot_*; train = 8,885 rows)
Per-arm models (pilot_<arm>_s<seed>) are trained on that arm's rows only (≈ 1,650–1,850 train rows each; matched budget); pilot_all on all arms; pilot_all_id = the named legacy control with learned object/tool embeddings. Metrics as in Phase 3.7 (same-start ranking groups ≥ 3 rows).

| predictor (pilot segments; val = 2,829 root-disjoint rows, 220 face changes) | settled rot. error (°) | face rows (°) | non-face (°) | settled pos. error (cm) | endpoint-type acc. | face recall | ranking ρ | top-1 regret (°) | error–spread Spearman |
|---|---|---|---|---|---|---|---|---|---|
| no-motion | 23.5 | 64.2 | 20.0 | 6.1 | — | — | — | 23.6 | — |
| pilot_A_s0 | 23.5 | 64.3 | 20.1 | 4.7 | 0.92 | 0.14 | 0.06 | 21.8 | 0.11 |
| pilot_B_s0 | 23.8 | 64.5 | 20.4 | 4.9 | 0.92 | 0.19 | 0.04 | 22.6 | 0.23 |
| pilot_C_s0 | 23.8 | 64.2 | 20.4 | 4.8 | 0.92 | 0.17 | 0.12 | 21.0 | 0.09 |
| pilot_D_s0 | 23.6 | 64.1 | 20.2 | 4.7 | 0.92 | 0.07 | 0.08 | 22.9 | 0.10 |
| pilot_E_s0 | 23.7 | 64.1 | 20.3 | 4.9 | 0.91 | 0.15 | -0.01 | 24.5 | 0.10 |
| pilot_A_s1 | 23.6 | 64.1 | 20.1 | 4.8 | 0.91 | 0.13 | 0.05 | 21.6 | 0.17 |
| pilot_B_s1 | 23.8 | 64.2 | 20.4 | 4.8 | 0.92 | 0.15 | 0.03 | 22.6 | 0.12 |
| pilot_C_s1 | 23.7 | 64.1 | 20.3 | 4.8 | 0.92 | 0.05 | 0.08 | 22.0 | 0.10 |
| pilot_D_s1 | 23.6 | 64.2 | 20.2 | 4.8 | 0.92 | 0.06 | 0.07 | 21.2 | 0.11 |
| pilot_E_s1 | 23.7 | 63.9 | 20.3 | 4.9 | 0.91 | 0.23 | 0.00 | 23.2 | 0.14 |
| pilot_all_s0 | 23.4 | 63.9 | 20.0 | 4.2 | 0.90 | 0.24 | 0.08 | 19.8 | 0.24 |
| pilot_all_s1 | 23.4 | 63.9 | 19.9 | 4.2 | 0.90 | 0.24 | 0.05 | 22.0 | 0.20 |
| pilot_all_id_s0 | 23.4 | 63.8 | 20.0 | 4.1 | 0.90 | 0.23 | 0.08 | 21.2 | 0.21 |

Reading (round v0 FAILED the Gate B bar; diagnosis launched): every L2-38 variant reproduces the no-motion settled-rotation error (23.4–23.8° vs 23.5°; face rows 63.8–64.5° vs 64.2°) while improving the settled position (4.1–4.9 cm vs 6.1) and predicting the endpoint type at 0.90–0.92 (majority class released_settled = 85 % of rows). **The training-set error is as high as the validation error (pilot_all_s0 train 27.5°, face rows 73.4°)**: the model under-fits the rotation targets rather than over-fitting, which points at the loss, not at the data — the Gaussian NLL can inflate the learned variance of the hard rotation dimensions instead of fitting their mean (Phase 3.7's macro models used the same NLL). Diagnostics running (scripts/v38/gateB_diag.sh, 22:47): 256-row overfit test with NLL vs a Huber mean loss (variance head on the detached residual), full pooled training with the Huber loss, and face-row up-weighting ×4. Collection-arm differences on this metric are within ±0.4° and uninformative until the model fits its training set.

### 4.1 Gate B diagnostics, round v1 (results/phase_3_8/analysis/gateB_pilot_diag.json, gateB_pilot_diag2.json)
Smallest-training-set test (256 rows, half of them face changes; trained and evaluated on the same rows): NLL 300 epochs → settled rotation 44.7° (face 68.0°); Huber mean loss 300 epochs → 29.8° (39.3°); Huber 3,000 epochs → 19.9° (25.4°, face recall 0.97, ranking ρ 0.38, regret 1.2°). The NLL objective cannot memorise 256 rows; the Huber objective can (the residual is the member bootstrap: each member sees ≈ 63 % of the rows and the reported mean averages all members). Action-sensitivity test: the primitive block u permuted across validation rows.

| L2-38 variant (pooled arms) | train rot. / face (°) | val rot. (°) | val face (°) | val pos. (cm) | face recall | ranking ρ | regret (°) | u shuffled: rot. / face (°) | u-sensitivity (°) |
|---|---|---|---|---|---|---|---|---|---|
| no-motion | — | 23.5 | 64.2 | 6.1 | — | — | 23.6 | — | — |
| NLL, 80 ep (round v0) | 27.5 / 73.4 | 23.4 | 63.9 | 4.2 | 0.24 | 0.08 | 19.8 | 23.5 / 64.2 | 1.3 |
| Huber + face ×4, 80 ep | 21.9 / 36.9 | 23.4 | 54.7 | 4.3 | 0.33 | 0.12 | 20.6 | 27.5 / 64.9 | 15.6 |
| Huber + face ×4, 400 ep, seed 0 | 12.9 / 23.4 | 25.4 | 57.0 | 4.8 | 0.25 | 0.12 | 19.8 | 31.1 / 65.8 | 24.0 |
| Huber + face ×4, 400 ep, seed 1 | 13.5 / 26.9 | 24.7 | 57.6 | 4.7 | 0.25 | 0.14 | 18.1 | 31.0 / 67.5 | 24.2 |

Reading: (1) with the Gaussian NLL the model ignored the primitive entirely (u-sensitivity 1.3°, metrics unchanged when u is shuffled) and sat at the no-motion level — the Phase 3.7 macro models used the same objective, so part of that negative result was an optimisation artefact, not a property of the data. (2) With a Huber mean loss and face balancing the model uses u (24° prediction change under shuffling, +6–8° error) and fits its training set (12.9° / 23.4°), but generalises to held-out roots at 24.7–25.4° overall and 57–58° on face changes (no-motion 23.5° / 64.2°): a 10–11 % face-row improvement and 17–23 % lower top-1 regret than no-motion, with an over-fitting gap of 12°. (3) Whether this clears the Gate B bar depends on the online-feasible comparator (L1-38 closed-loop imagination, running) and on more data: the full 32-context round triples the segments; a data-size curve (25 / 50 / 100 % of the pilot roots) and per-arm Huber models are training (gateB_curve.sh).

### 4.2 Online-feasible comparator: L1-38 closed-loop imagination on held-out segments (results/phase_3_8/analysis/l1imag_pilot.json)
L1-38 (GeomWM31 architecture retrained from scratch on the 621,013 pilot ticks / 14,840 episodes of all five arms, 3,000 steps, 30 min GPU; held-out open-loop contact-window error 1.9° / 6.5° / 9.6° at 1 / 5 / 10 ticks) drives the v38 executor on its own predicted observations (imagine38, no realised action), one executor per member. Rows: every validation face-change row plus a hash-selected subset of the others (n = 400 requested; 351 imagined, 49 entry-check failures on the reconstructed start state).

| predictor (same 351 rows, 190 face changes) | settled rot. error (°) | face rows (°) | non-face (°) | settled pos. (cm) | endpoint-type acc. | ranking ρ (31 groups) | top-1 regret (°) |
|---|---|---|---|---|---|---|---|
| no-motion | 44.4 | 64.0 | 21.3 | 7.8 | — | — | 18.8 |
| L1-38 closed-loop imagination | 34.3 | 49.7 | 16.1 | 5.6 | 0.71 | 0.19 | 15.8 |

Imagined duration 45.1 ticks vs measured 39.2 (MAE 12.9 ticks). **Gate B verdict, round v1: FAILED for L2-38.** On face-change rows the L1 imagination reaches 49.7° (−22 % vs no-motion on the same rows) where the best L2-38 reaches 57.0–57.6° on all 220 validation face rows (−11 %); top-1 regret 15.8° vs 18.1–19.8°. The macro model does not improve on the online-feasible tick-model comparator by ≥ 15 % on either criterion — it is worse on both. Consequence for the controller comparison (PLAN §4 stage 5): the hierarchy arm keeps its L2 depth-2 search (ours38, L2 = pilot_all_huber_bal_long_s0, for the predeclared contrast), and the contact-sequence search is also run with L1-38 imagination as the predictor (ours38_l1seq = the longflat38 mode: same route quotas, executor and staging; two-primitive imagined composition), which is the online-feasible version of the hierarchy. Both are compared with the matched flat L1 planner and the frozen ours36 on the 72-trial stratified development prefix (PREFIX72_dev_ids.txt) before any expansion.

### 4.3 Data-size curve and matched per-arm models (Huber + face balance, 400 epochs; results/phase_3_8/analysis/gateB_pilot_curve.json)
| training set | n train | train rot. (°) | val rot. (°) | val face (°) | face recall | ranking ρ | regret (°) |
|---|---|---|---|---|---|---|---|
| no-motion | — | — | 23.5 | 64.2 | — | — | 23.6 |
| 25 % of training roots | 2222 | 15.2 | 27.0 | 61.5 | 0.23 | 0.08 | 20.9 |
| 50 % | 4443 | 13.2 | 26.5 | 59.7 | 0.31 | 0.09 | 20.8 |
| 100 % (8,885 rows) | 8885 | 12.9 | 25.4 | 57.0 | 0.25 | 0.12 | 19.8 |
| arm C rows only (1,838) | 1838 | 15.3 | 27.9 | 62.2 | 0.26 | 0.09 | 21.2 |
| arm E rows only (1,649) | 1649 | 15.9 | 27.9 | 61.8 | 0.32 | 0.09 | 20.4 |

Reading: the face-row error falls with data (61.5 → 59.7 → 57.0° for 25 / 50 / 100 % of the pilot roots) while the training error stays at 13–15°: the L2 is data-limited, not capacity-limited; the full round (≈ 3× the segments) is the next measurement. Matched single-arm models (C vs E, ≈ 1.7k rows each) are indistinguishable (62.2 vs 61.8°), so the collector differences of §3 have not yet turned into prediction differences at this budget (H2/H3 primary metric: null so far).

## 3b. Collection comparison, full round (FINAL; results/phase_3_8/analysis/gr38_full.json; 32 contexts × ≈ 12,000 charged ticks per arm = 1.94 M ticks; the 4 Phase 3.7 held-out contexts are collected but excluded from every training set)
Same definitions as §3 (rare = macro edges seen ≤ 2 times in the pooled data of all arms; pivots = tpivot/hpivot releases past the critical angle or at the target).

| arm (32 contexts, ≈ 12,000 charged ticks each) | charged ticks | reset overhead ticks | distinct fine nodes | distinct macro edges (pooled) | settled face changes | handoffs | completed pivots | rare transitions | objects lost | restore validity |
|---|---|---|---|---|---|---|---|---|---|---|
| A ordinary roots + uniform | 388,233 | 7,785 | 656 | 486 | 791 | 231 | 351 | 125 | 299 | 0.95 |
| B diverse roots + uniform (OmniReset-style) | 384,284 | 7,359 | 746 | 572 | 961 | 222 | 358 | 144 | 281 | 0.93 |
| C diverse + local best-child (G0c) | 390,974 | 6,884 | 767 | 617 | 1189 | 215 | 480 | 152 | 215 | 0.96 |
| D diverse + fine-graph global reset (GR) | 389,067 | 7,445 | 810 | 573 | 1025 | 208 | 410 | 143 | 197 | 0.90 |
| E diverse + coupled macro/fine (ours) | 389,386 | 13,485 | 930 | 673 | 1359 | 210 | 520 | 230 | 193 | 0.85 |

| contrast (per 1,000 charged ticks, paired over 32 contexts: Δ (b>a / a>b, Wilcoxon p)) | fine nodes | macro edges | face changes | completed pivots | rare transitions |
|---|---|---|---|---|---|
| A → B | +0.44 (28/4, p 0.0000) | +0.40 (25/6, p 0.0022) | +0.46 (21/10, p 0.0187) | +0.03 (16/15, p 0.3674) | +0.05 (15/12, p 0.4140) |
| A → C | +0.48 (26/6, p 0.0000) | +0.51 (23/8, p 0.0065) | +0.96 (24/7, p 0.0002) | +0.31 (23/8, p 0.0040) | +0.07 (22/8, p 0.0719) |
| A → D | +0.66 (27/5, p 0.0000) | +0.39 (23/8, p 0.0135) | +0.64 (23/8, p 0.0077) | +0.13 (19/12, p 0.1038) | +0.06 (19/10, p 0.0504) |
| A → E | +0.70 (32/0, p 0.0000) | +1.07 (26/5, p 0.0000) | +1.37 (30/1, p 0.0000) | +0.44 (24/7, p 0.0005) | +0.26 (23/5, p 0.0002) |
| B → E | +0.26 (27/5, p 0.0001) | +0.67 (26/5, p 0.0005) | +0.91 (26/5, p 0.0001) | +0.41 (26/5, p 0.0001) | +0.22 (21/9, p 0.0009) |
| C → E | +0.22 (26/6, p 0.0008) | +0.56 (25/6, p 0.0014) | +0.42 (22/9, p 0.0219) | +0.13 (20/11, p 0.1959) | +0.20 (21/9, p 0.0064) |
| D → E | +0.04 (26/6, p 0.0007) | +0.68 (26/5, p 0.0001) | +0.73 (25/6, p 0.0003) | +0.31 (23/8, p 0.0048) | +0.20 (21/9, p 0.0060) |
| B → C | +0.05 (13/18, p 0.7838) | +0.11 (16/15, p 0.6664) | +0.50 (22/9, p 0.0103) | +0.28 (20/11, p 0.0068) | +0.02 (17/14, p 0.7243) |
| B → D | +0.22 (20/11, p 0.0415) | -0.01 (14/17, p 0.6104) | +0.18 (18/13, p 0.2811) | +0.11 (21/10, p 0.0958) | +0.02 (16/13, p 0.5666) |
| C → D | +0.17 (18/13, p 0.0811) | -0.12 (12/19, p 0.3779) | -0.32 (10/21, p 0.0958) | -0.17 (12/19, p 0.0268) | -0.00 (15/16, p 0.9531) |

Reading (coverage, FINAL): at 32 contexts every pilot direction holds and sharpens. The coupled collector E visits more fine nodes than ordinary-root uniform play in 32 / 32 contexts, produces +1.07 distinct macro edges, +1.37 settled face changes, +0.44 completed pivots and +0.26 rare transitions per 1,000 ticks (all p ≤ 0.0005). Root diversity alone (A → B) adds fine nodes (28 / 4), macro edges and face changes (p ≤ 0.02) but no pivots or rare transitions. Against fine-graph-only global resets (D → E) the coupling adds macro edges (+0.68, p 0.0001), face changes (+0.73, p 0.0003), pivots (+0.31, p 0.005) and rare transitions (+0.20, p 0.006); against local continuation (C → E) +0.56 macro edges (p 0.001), +0.42 face changes (p 0.02), +0.20 rare (p 0.006). Costs of E: restore validity 0.85 (476 invalid restores of transient/handoff states fall back to the root) and 3.5 % of the budget in root/restore validation (others 1.8–2.0 %). Objects lost per arm: A 299 … E 193 (diverse roots and contact-preserving continuation lose fewer objects). H2 (root diversity) and H3 (coupled > fine-only) are supported on the coverage metrics; the primary prediction metric follows in §4.4.

Segments (seg38_full): 44,568 rows (train 30,813 / val 8,032 root-disjoint / unseen-combination contexts 5,723); per arm A 8,893 / B 8,765 / C 9,128 / D 9,027 / E 8,755; face-change rows A 748 / B 873 / C 1,159 / D 992 / E 1,332.

### 4.6 Architecture: ensemble MLP vs conditional diffusion with identical inputs, encoders, data and risk heads (FINAL; results/phase_3_8/analysis/gateB_fullE2_diff.json; A–E+E2 segments, val 9,481 rows / 1,049 face changes)
Diffusion = the same MacroNet trunk (geometry encoders + scalars + u + tokens + joints) giving a context vector, an ε-MLP over the 27 normalised targets (T = 100, cosine ᾱ with floor 1e-3, DDIM 10 steps, 4 samples per member, x0 clipped ±4), endpoint and flag heads on the context; 150 epochs each; 5 members for both.

| predictor | val rot. (°) | val face (°) | val pos. (cm) | face recall | ranking ρ | regret (°) | error–spread Spearman | 90 % interval coverage | u-sensitivity (°) |
|---|---|---|---|---|---|---|---|---|---|
| no-motion | 26.7 | 78.8 | 6.4 | — | — | 24.8 | — | — | — |
| ensemble MLP (Huber), seed 0 | 22.4 | 52.2 | 4.0 | 0.59 | 0.25 | 15.5 | 0.50 | 0.92 | 24.4 |
| ensemble MLP (Huber), seed 1 | 22.3 | 52.3 | 4.1 | 0.56 | 0.25 | 15.1 | 0.50 | 0.92 | 23.8 |
| conditional diffusion, seed 0 | 23.6 | 60.4 | 4.2 | 0.58 | 0.14 | 18.1 | 0.44 | 0.88 | 16.9 |

Reading: with identical information the diffusion comparator is worse on every metric (face rows 60.4° vs 52.2°, regret 18.1° vs 15.1–15.5°, ranking ρ 0.14 vs 0.25) and uses the primitive less (u-sensitivity 16.9° vs 24°); its sample spread is predictive diversity, not epistemic uncertainty, and the ensemble's member spread is better calibrated. **Uncertainty is now informative** for the ensemble: error–spread Spearman 0.50 and 90 % interval coverage 0.92 (Phase 3.7: 0.25 / 0.70) — the variance head trained on the detached residual calibrates where the NLL-trained one did not. Diffusion is not pursued further.

### 4.7 L1 contact-local features (H4 for the tick model; FINAL; results/phase_3_8/models/l1_fullEp2{,_local}/metrics.json, analysis/l1imag_fullEp2{,_local}.json)
Same data (A–E+E2+Ep+Ep2, 4.52 M ticks), same architecture (5 × 512 × 3, PointEnc 64), same schedule, one seed; the ablation adds the tool-frame contact-local point sets and relations (wm31 `local=True`) to the tick model. Open-loop contact-row rotation error (deg) at 1 / 5 / 10 ticks and closed-loop imagination on the 2,845 held-out face-change segments (imagine38; 213 rollouts failed in both):

| tick model | h1 | h5 | h10 | imagination face err (deg) | rank ρ | regret (deg) |
|---|---|---|---|---|---|---|
| no-motion (same rows) | — | — | — | 79.8 | — | 15.7 |
| l1_fullEp2 (global features, used by every v38 planner) | 1.80 | 7.11 | 9.53 | 48.6 | 0.10 | 13.3 |
| l1_fullEp2_local (+ contact-local features) | 1.77 | 7.18 | 9.68 | 50.4 | 0.08 | 12.6 |

Reading: contact-local features change nothing at this scale — open-loop and imagination errors differ by < 2° in opposite directions and both rank the same-start candidates equally poorly (ρ ≈ 0.1). As for L2 (§4.4), explicit geometry neither helps nor hurts; the H4 question is closed negative for both levels. No planner round uses the local variant.

### 4.8 wm38b (user amendment H8): macro models trained with the fixture-leaning play (FINAL; results/phase_3_8/analysis/gateB_38b.json, segments seg38_allF = all arms incl. F / Fd, same root-level split rule as every Gate B table)
Validation = held-out roots of every arm (33,273 rows, 4,366 face changes); held-out contexts = the 4 unseen tool–object combinations (8,025 rows, 511 face changes). One seed (s0) per model; Huber mean loss, face rows ×3, identical architecture.

| model (validation roots) | face err (deg) | non-face err (deg) | pos err (cm) | rank ρ | regret (deg) | face recall / precision | error–spread ρ / cov90 | u-sensitivity (deg) |
|---|---|---|---|---|---|---|---|---|
| No-motion baseline | 79.2 | 19.0 | 6.11 | None | 24.9 | — | — | — |
| Previous L2 (round 5, A–E+E2+Ep+Ep2, no F) | 55.5 | 18.7 | 4.01 | 0.21 | 16.6 | 0.52 / 0.66 | 0.53 / 0.88 | 21.0 |
| wm38b L2 — fixture-leaning play F only (F + Fd) | 58.4 | 19.9 | 4.24 | 0.18 | 17.3 | 0.52 / 0.67 | 0.52 / 0.89 | 19.4 |
| wm38b-all L2 — all previous play + F | 51.8 | 18.3 | 3.91 | 0.23 | 16.0 | 0.56 / 0.69 | 0.52 / 0.86 | 20.4 |

| model (4 held-out contexts) | face err | non-face err | pos err | rank ρ | regret | face recall / precision | error–spread ρ / cov90 | u-sens. |
|---|---|---|---|---|---|---|---|---|
| No-motion baseline | 81.6 | 23.2 | 5.57 | None | 29.1 | — | — | — |
| Previous L2 (round 5, A–E+E2+Ep+Ep2, no F) | 73.3 | 22.5 | 3.70 | 0.16 | 22.6 | 0.24 / 0.43 | 0.42 / 0.83 | 21.0 |
| wm38b L2 — fixture-leaning play F only (F + Fd) | 76.5 | 23.5 | 3.88 | 0.15 | 23.0 | 0.24 / 0.46 | 0.39 / 0.85 | 19.4 |
| wm38b-all L2 — all previous play + F | 73.0 | 22.1 | 3.64 | 0.19 | 21.7 | 0.29 / 0.52 | 0.40 / 0.80 | 20.4 |

Tick models: l1_38b (F + Fd, 2.66 M ticks) and l1_38b_all (all + F, 7.18 M ticks) trained with the same recipe as l1_fullEp2 (4,000 steps, 5 × 512); their open-loop numbers are on their own validation shards and are not comparable across data sets (h10 contact rows 11.3° / 10.4°). Reading: adding the fixture-leaning data to all previous play gives the best macro model of the phase on held-out roots (face 51.8° vs 55.5°, regret 16.0 vs 16.6°; one seed each, no interval), while F data alone is worse than the previous pool (58.4°) — the gain is a data-volume and diversity effect, not a property of fixture-leaning play alone. No model transfers to the held-out contexts (all at the no-motion level).

### 4.9 Audit of the L1-vs-L2 comparison (found 2026-11-13 17:50; FINAL 19:56; results/phase_3_8/analysis/l1l2_rows_old.json, l1l2_rows_ho.json)
The tick models (l1_*) split validation per shard file (train28, 20 % of files), whereas segments and macro models split per root (sha256(ctx|root) % 5) with 4 contexts held out entirely. The imagination comparator (§4.2, §4.4, §4.7) evaluated L1 on the segment validation rows, so about 80 % of those rows — and all held-out-context rows — came from shards the tick model had trained on. The L1 numbers in §4.2–4.7 are therefore optimistic relative to the L2 numbers, and the Gate B verdict "L2 is not ≥ 15 % better than L1 imagination" may be biased toward L1. Correction: l1_fullEp2_ho = l1_fullEp2's exact recipe with every segment-validation root and held-out context removed from training (train38_l1 --holdout-seg; 27,712 of 108,425 recorded trajectories dropped; tested to drop exactly those roots), then the same imagination test (p38_l1ho, scripts/v38/l1_ho.sh). Corrected tick model: l1_fullEp2_ho (3.37 M training ticks after the hold-out; open-loop contact rows 1.90 / 6.87 / 9.67° at 1 / 5 / 10 ticks vs 1.80 / 7.11 / 9.53° for l1_fullEp2).

First matched-row check (FINAL; results/phase_3_8/analysis/l1l2_rows_old.json, scripts/v38/l1l2_rows.py): the round-5 macro model fullEp2_all_s0 scored on exactly the 2,845 face-change rows the tick models imagined (held-out roots and held-out contexts pooled; the earlier imagination runs kept no per-row predictions, so they cannot be split):

| predictor on the same 2,845 face rows | settled rotation error (deg) | same-start ranking regret (deg) |
|---|---|---|
| no motion | 79.8 | 15.7 |
| tick model l1_fullEp2, imagination (trained on most of these rows' shards) | 48.6 | 13.3 |
| tick model l1_fullEp2_local, imagination (same leak) | 50.4 | 12.6 |
| macro model fullEp2_all_s0 (rows held out by root / context) | 56.0 | 12.7 |

Even with the leak in the tick model's favour, the macro model ranks as well as the tick model's imagination (12.7 vs 12.6–13.3° regret) at 0.02 ms instead of 0.5 s per candidate; the tick model's advantage is on endpoint error only. Corrected comparison (FINAL): l1_fullEp2_ho imagination and the macro model fullEp2_all_s0 on exactly the same 2,845 face-change rows, now held out for both models by root and context:

| rows | n | no-motion face err (deg) | tick model (imagination) | macro model | no-motion regret (deg) | tick-model regret | macro-model regret | endpoint-type accuracy tick / macro |
|---|---|---|---|---|---|---|---|---|
| held-out roots | 2,471 | 79.3 | 47.1 | 53.1 | 15.2 | 11.4 | 11.9 | 0.57 / 0.84 |
| 4 held-out contexts (unseen tool–object combinations) | 374 | 83.2 | 72.7 | 74.9 | 19.0 | 17.1 | 18.4 | 0.62 / 0.70 |
| all | 2,845 | 79.8 | 50.5 | 56.0 | 15.7 | 12.1 | 12.7 | 0.58 / 0.82 |

**Verdict.** The leak did not drive the earlier result: with a matched hold-out the tick model's imagination is still about 11 % better than the macro model on face-change endpoint error over held-out roots (47.1 vs 53.1°) and equal on same-start ranking (regret 11.4 vs 11.9°); the macro model classifies the endpoint type far better (0.84 vs 0.57) and costs 0.02 ms instead of 0.5 s per candidate. On the four unseen tool–object combinations both are only slightly better than no motion (72.7 / 74.9 vs 83.2°). The Gate B decision (L2 not ≥ 15 % better than L1 imagination) stands. One seed per model; no interval. The planners' controllers and every Gate C result are unaffected (they do not use the segment split).

## 5. Gate C — development prefix (72 stratified SMOKE38_DEV trials, PREFIX72_dev_ids.txt; PARTIAL: flat38 round 1 complete, ours38 25 / 72 running, ours36 235 / 360 on the whole dev set)
Round 0 of flat38 (push directions without the yaw term) scored 27 / 72 against ours36 44 / 72 (−23.6 pp, p < 0.001; records results/phase_3_8/eval/dev_v0, RUN_LOG 00:35) and was replaced. Round 1 (yaw-torque pushes; L1 = l1_pilot, executor v38):

| stratum | n | ours36 | flat38 r1 | Δ pp | ours36-only / flat38-only | p | lost ours36 / flat38 |
|---|---|---|---|---|---|---|---|
| ALL | 72 | 44 | 35 | -12.5 | 11 / 2 | 0.022 | 9 / 13 |
| reorientation/face | 15 | 5 | 2 | -20.0 | 3 / 0 | 0.250 | 4 / 4 |
| repose/face | 14 | 4 | 0 | -28.6 | 4 / 0 | 0.125 | 2 / 7 |
| face strata | 29 | 9 | 2 | -24.1 | 7 / 0 | 0.016 | 6 / 11 |
| reorientation/yaw | 15 | 13 | 13 | +0.0 | 1 / 1 | 1.000 | 1 / 0 |
| repose/yaw | 14 | 8 | 7 | -7.1 | 2 / 1 | 1.000 | 2 / 2 |
| reposition/None | 14 | 14 | 13 | -7.1 | 1 / 0 | 1.000 | 0 / 0 |
| fixture none | 17 | 7 | 7 | +0.0 | 1 / 1 | 1.000 | 3 / 3 |
| fixture low_step | 14 | 9 | 8 | -7.1 | 1 / 0 | 1.000 | 1 / 2 |
| fixture low_wall | 24 | 16 | 10 | -25.0 | 6 / 0 | 0.031 | 2 / 4 |
| fixture low_block | 13 | 10 | 9 | -7.7 | 2 / 1 | 1.000 | 2 / 1 |
| fixture low_rail | 4 | 2 | 1 | -25.0 | 1 / 0 | 1.000 | 1 / 3 |
| target test | 34 | 23 | 20 | -8.8 | 5 / 2 | 0.453 | 3 / 3 |
| tool test | 32 | 20 | 17 | -9.4 | 4 / 1 | 0.375 | 2 / 6 |

Reading (PARTIAL): the matched flat v38 planner is level with the frozen controller on yaw (13 vs 13) and reposition tasks and loses on the face strata (2 vs 9 of 29) and by object loss (13 vs 9); overall −12.5 pp (p 0.022). Mean planning time 5.4 s per decision, ≈ 10 primitives per trial. ours38 (L2 depth-2 + L1) is level with flat38 on the first 25 common trials (11 vs 12). The face deficit is the development target of the next round (RUN_LOG 01:35 diagnosis).

### 5.0 Reference: frozen ours36 on the whole development third (FINAL; results/phase_3_8/eval/dev/ours36, 360 / 360 records, seed 0)
243 / 360 = 67.5 % stable success (46 records flagged invalid-start by the eval36 drift/angle rule are kept in the denominator as in Phase 3.6; 36 objects lost). Face strata 34 / 121 = 28 %; yaw 93 / 119 = 78 %; reposition 116 / 120 = 97 %.

| stratum | successes / n | rate |
|---|---|---|
| fix low_block | 32 / 47 | 0.68 |
| fix low_rail | 21 / 30 | 0.70 |
| fix low_step | 47 / 69 | 0.68 |
| fix low_wall | 63 / 94 | 0.67 |
| fix none | 80 / 120 | 0.67 |
| h 0 | 80 / 120 | 0.67 |
| h 10 | 24 / 45 | 0.53 |
| h 2 | 55 / 65 | 0.85 |
| h 5 | 40 / 78 | 0.51 |
| h 8 | 44 / 52 | 0.85 |
| reorientation/face | 18 / 63 | 0.29 |
| reorientation/yaw | 50 / 57 | 0.88 |
| repose/face | 16 / 58 | 0.28 |
| repose/yaw | 43 / 62 | 0.69 |
| reposition/None | 116 / 120 | 0.97 |
| target test | 123 / 180 | 0.68 |
| target train | 120 / 180 | 0.67 |
| tool test | 123 / 180 | 0.68 |
| tool train | 120 / 180 | 0.67 |

Reading: SMOKE38_DEV is broader and easier than the Phase 3.6 smoke set (46 % there); the face strata are where the headroom is (28 %), with 5 mm and 10 mm fixtures the hardest heights (51 / 53 %) and 2 / 8 mm the easiest (85 %).

### 5.1 Round 1 complete: ours38 (L2 depth-2 + L1) vs flat38 vs ours36 on the 72-trial prefix (FINAL for round 1; results/phase_3_8/analysis/cmp_*_prefix72_r1.json)
| stratum | n | ours36 | flat38 r1 | ours38 r1 | ours38 − flat38 (pp; discordant, p) | ours38 − ours36 (pp; discordant, p) | lost ours36 / flat38 / ours38 |
|---|---|---|---|---|---|---|---|
| ALL | 72 | 44 | 35 | 33 | -2.8 (8/6, p 0.79) | -15.3 (13/2, p 0.007) | 9 / 13 / 14 |
| reorientation/face | 15 | 5 | 2 | 1 | -6.7 (1/0, p 1.00) | -26.7 (4/0, p 0.125) | 4 / 4 / 6 |
| repose/face | 14 | 4 | 0 | 2 | +14.3 (0/2, p 0.50) | -14.3 (2/0, p 0.500) | 2 / 7 / 5 |
| face strata | 29 | 9 | 2 | 3 | +3.4 (1/2, p 1.00) | -20.7 (6/0, p 0.031) | 6 / 11 / 11 |
| reorientation/yaw | 15 | 13 | 13 | 11 | -13.3 (3/1, p 0.62) | -13.3 (3/1, p 0.625) | 1 / 0 / 1 |
| repose/yaw | 14 | 8 | 7 | 5 | -14.3 (4/2, p 0.69) | -21.4 (4/1, p 0.375) | 2 / 2 / 2 |
| reposition/None | 14 | 14 | 13 | 14 | +7.1 (0/1, p 1.00) | +0.0 (0/0, p 1.000) | 0 / 0 / 0 |

ours38 r1 planner statistics (72 trials): 993 decisions, a preparation primitive (sequence cost below its single-step cost) chosen in 597 (60 %), IK reconstruction of predicted TCP poses failed in 2,207 of 16,265 checks (13.6 %), 8.5 s per decision (flat38 5.4 s). Reading: the hierarchy with the pilot L2 is level with the matched flat planner (33 vs 35, 8 / 6 discordant, p 0.79) and below the frozen controller (−15 pp, p 0.007); the face strata remain the deficit for every v38 arm (3 and 2 vs 9 of 29). Round 2 (full-round L1, workspace-edge risk) and the privileged oracle ranking of the same proposal pool on the 29 face trials (orc38, launched 02:10) decide whether the deficit is proposal coverage or ranking.

### 5.2 Privileged oracle ranking of the same v38 proposal pool on the 29 face trials of the prefix (FINAL; results/phase_3_8/eval/dev/orc38; cmp_*_orc38_face29.json)
orc38 executes every proposal of the v38 pool in the simulator from the saved state (same executor, staging, workspace-edge risk) and re-executes the one with the lowest measured goal cost — an upper bound on ranking with this pool, not a deployable controller (9.0 s per decision).

| face trials (n = 29) | successes | vs orc38: discordant (ctrl-only / orc-only), p | objects lost |
|---|---|---|---|
| orc38 (privileged ranking, v38 pool) | 12 | — | 2 |
| ours36 (frozen Phase 3.6) | 9 | 1 / 4, p 0.375 | 6 |
| flat38 r1 (L1 imagination ranking) | 2 | 0 / 10, p 0.002 | 11 |
| flat38 r2 (full-round L1 + edge risk) | 3 | 0 / 9, p 0.004 | 7 |

Reading: **the v38 proposal pool contains working actions for 12 of the 29 face trials (the Phase 3.7 pool did for 4 of 32), and the learned ranking is now the bottleneck** — the same pool ranked by L1 closed-loop imagination solves 2–3. The oracle's successful trials use sequences of seats, pivots, pokes and slides (its 117 pivots exceed 40° only 10 times: most face changes come from several moderate pushes rather than one clean tip). Round 2 of the flat planner (RESULTS §5.3) changes nothing on the face strata (3 / 29). Decision: (i) orc38_log — the oracle re-run with the L1 cost of every candidate logged, to measure the per-candidate ranking agreement and the families the L1 mis-ranks; (ii) the macro model trained on the full round (full_all_s0) now drives the model-error bucket of a second coupled collection round (E2, 32 contexts, seed 39), closing the acquisition → model loop demanded by the plan; (iii) the hierarchy's L2 is retrained on E ∪ E2 before the next control round.

### 5.3 Round 2 (full-round L1-38 + workspace-edge risk), flat38_r2 complete (PARTIAL for l1seq38_r2 / ours38_r2)
flat38_r2 37 / 72 vs ours36 44 (−9.7 pp, 9 / 2, p 0.065); objects lost 10 (r1: 13); face strata 3 / 29; yaw 20 / 29 (ours36 21); reposition 14 / 14. The edge-risk term removed three of the losses; the full-round L1 did not change the face outcome. l1seq38_r2 (contact-sequence search with L1 imagination, two primitives) 34 / 72: vs flat38_r2 −4.2 pp (5 / 2, p 0.45), face strata 4 / 29, objects lost 6 — the two-step imagined composition neither helps nor hurts at this ranking quality (cmp_flat38_r2_l1seq38_r2_prefix72.json). ours38_r2 running.

### 4.4 Gate B on the full round (results/phase_3_8/analysis/gateB_full_v0.json, l1imag_full.json; val = 8,032 root-disjoint rows with 801 face changes; unseen-combination contexts = 5,723 rows)
All L2-38 models: Huber mean loss, face balance ×4; pooled 300 / 150 epochs, per-arm 120 epochs (per-arm training sets ≈ 6,100–6,400 rows, matched).

| predictor | val rot. (°) | val face (°) | val pos. (cm) | face recall | ranking ρ | regret (°) | u-sensitivity (°) | unseen-combination contexts: rot. / face (°) |
|---|---|---|---|---|---|---|---|---|
| no-motion | 26.0 | 78.3 | 6.3 | — | — | 24.1 | — | 26.8 / 86.4 |
| L2-38 pooled A–E, seed 0 (30,813 train rows) | 22.8 | 55.6 | 4.2 | 0.52 | 0.22 | 15.7 | 24.6 | 27.6 / 78.6 |
| L2-38 pooled, seed 1 (150 ep) | 22.3 | 53.8 | 4.1 | 0.54 | 0.23 | 14.7 | 23.6 | 27.0 / 77.6 |
| legacy control: + object/tool id embeddings | 22.0 | 53.4 | 4.0 | 0.57 | 0.23 | 15.1 | 23.7 | 26.9 / 77.0 |
| arm A only (ordinary + uniform), 120 ep | 25.8 | 68.1 | 4.5 | 0.46 | 0.11 | 19.4 | 15.4 | 28.2 / 79.3 |
| arm B only (diverse + uniform) | 26.0 | 66.9 | 4.5 | 0.51 | 0.10 | 19.0 | 16.3 | 28.4 / 82.5 |
| arm C only (diverse + local G) | 26.3 | 66.7 | 4.5 | 0.54 | 0.11 | 20.0 | 15.9 | 28.4 / 85.7 |
| arm D only (diverse + fine GR) | 25.8 | 66.5 | 4.5 | 0.49 | 0.07 | 20.2 | 14.3 | 28.7 / 85.3 |
| arm E only (diverse + coupled) | 25.5 | 57.7 | 4.4 | 0.53 | 0.07 | 19.4 | 16.3 | 28.7 / 84.3 |
| pilot-data model (8,885 rows) on the full val set | 28.7 | 73.3 | 5.1 | 0.50 | 0.10 | 20.1 | 25.0 | 31.5 / 84.3 |

Online-feasible comparator on the full round: L1-38 (l1_full) closed-loop imagination on 1002 held-out face-change rows (89 entry failures on the reconstructed start): settled rotation error 49.3° vs no-motion 80.7° on the same rows (−39 %), ranking ρ 0.10, top-1 regret 13.0° vs 14.4°.

Reading. (1) **Data helps L2 a lot:** pooled L2-38 on 30.8k rows reaches 53.8–55.6° on face rows (−30 % vs no-motion, 73° for the pilot model on the same rows), face recall 0.52–0.54, ranking ρ 0.22–0.23 and regret 14.7–15.7° (−37 %). (2) **The collector matters for the model (H3 primary metric):** at matched training size the arm-E model reaches 57.7° on face rows where A / B / C / D give 66.5–68.1° (seed 0; seed-1 replicates training), i.e. the coupled collector's data is worth ≈ 10° of face-change endpoint error. (3) **Gate B bar still not met:** L1 imagination remains the better endpoint predictor on face rows (49.3° vs 53.8°) and reaches a lower top-1 regret (13.0° on its row set); L2 is within 10 % of it at ≈ 1/1000 of the latency (0.02 ms vs 0.5 s per candidate). (4) **No transfer to unseen tool–object combinations:** every model, geometry- or id-conditioned, sits at the no-motion level on the 4 held-out contexts (77–86° face rows vs 78.3°); the identity control is as good as the geometry model on seen combinations (53.4° vs 53.8–55.6°), so explicit geometry does not yet buy combination transfer (H4 null at this scale).

#### 4.4.1 Matched per-arm macro models, two seeds (results/phase_3_8/analysis/gateB_full_arms.json; same validation rows)
| training arm (≈ 6.1–6.4k rows each) | val face rows (°) s0 / s1 | val rot. (°) s0 / s1 | top-1 regret (°) s0 / s1 | ranking ρ s0 / s1 |
|---|---|---|---|---|
| arm A | 68.1 / 68.3 | 25.8 / 25.8 | 19.4 / 20.0 | 0.11 / 0.13 |
| arm B | 66.9 / 67.2 | 26.0 / 25.9 | 19.0 / 20.2 | 0.10 / 0.09 |
| arm C | 66.7 / 65.9 | 26.3 / 26.0 | 20.0 / 19.5 | 0.11 / 0.10 |
| arm D | 66.5 / 67.4 | 25.8 / 25.9 | 20.2 / 19.6 | 0.07 / 0.09 |
| arm E | 57.7 / 59.8 | 25.5 / 25.8 | 19.4 / 18.7 | 0.07 / 0.10 |

Reading: the arm-E advantage on face-change endpoint error replicates across seeds (57.7 / 59.8° vs 65.9–68.3° for the other four arms; no-motion 78.3°); on same-start ranking regret the five arms are indistinguishable (18.7–20.2°). H3's primary metric (held-out face-transition endpoint error of a matched L2) is therefore supported for endpoint prediction and null for ranking; H2 (root diversity alone) is null on both.

### 5.4 Paired ranking diagnostic: oracle cost vs L1-imagination cost of the same candidates (FINAL; results/phase_3_8/eval/dev/orc38_log, 29 face trials, 302 decisions with ≥ 3 scored candidates)
Per decision the oracle executed every candidate (3,135 candidate executions) and the planner's L1 imagination scored the same candidates. Top-1 agreement 0.30; median within-decision Spearman ρ 0.50; mean regret of the L1 pick 0.32 goal-cost units (≈ 10° of rotation tolerance). Per family (candidate count, mean oracle cost / mean L1 cost, correlation): tpivot 1,147, 4.80 / 4.88, r 0.83; seat 209, 4.97 / 4.93, r 0.97; poke 552, 4.66 / 4.75, r 0.90; slide 993, 4.55 / 4.61, r 0.93; hpivot 234, 4.14 / 4.35, r 0.81. Picks: oracle slide 100 / tpivot 93 / poke 61 / seat 33 / hpivot 15; L1 slide 116 / poke 74 / tpivot 70 / seat 30 / hpivot 12.

Reading: the L1 cost tracks the oracle cost closely on average (r 0.8–0.97, offsets ≤ 0.2) but the decision is made on the few candidates that produce a large rotation, and there the imagination under-predicts (hpivot: L1 0.21 cost units too pessimistic; top-1 agreement 0.30). The ranking error is a tail problem, not a bias problem. Round 3 (flat38_r3, launched 03:35): the member-spread term switched from a penalty (+0.3 σ) to an optimism bonus (−0.3 σ), so that candidates whose members disagree about a large rotation are tried; same proposals, executor and edge risk.

### 5.5 Round 2 complete: ours38_r2 (full-round L2 depth-2 + full-round L1 + edge risk) vs flat38_r2 vs ours36 (FINAL for round 2)
| stratum | n | ours36 | flat38 r2 | ours38 r2 | ours38 − flat38 (pp; discordant, p) | ours38 − ours36 (pp; discordant, p) | lost ours36 / flat38 / ours38 |
|---|---|---|---|---|---|---|---|
| ALL | 72 | 44 | 37 | 33 | -5.6 (7/3, p 0.34) | -15.3 (13/2, p 0.007) | 9 / 10 / 6 |
| reorientation/face | 15 | 5 | 2 | 2 | +0.0 (0/0, p 1.00) | -20.0 (3/0, p 0.250) | 4 / 4 / 2 |
| repose/face | 14 | 4 | 1 | 2 | +7.1 (0/1, p 1.00) | -14.3 (2/0, p 0.500) | 2 / 3 / 2 |
| face strata | 29 | 9 | 3 | 4 | +3.4 (0/1, p 1.00) | -17.2 (5/0, p 0.062) | 6 / 7 / 4 |
| reorientation/yaw | 15 | 13 | 13 | 11 | -13.3 (2/0, p 0.50) | -13.3 (3/1, p 0.625) | 1 / 0 / 0 |
| repose/yaw | 14 | 8 | 7 | 5 | -14.3 (4/2, p 0.69) | -21.4 (4/1, p 0.375) | 2 / 3 / 2 |
| reposition/None | 14 | 14 | 14 | 13 | -7.1 (1/0, p 1.00) | -7.1 (1/0, p 1.000) | 0 / 0 / 0 |

ours38_r2: 1,297 decisions, a preparation primitive chosen in 606 (47 %), 8.5 s per decision, 6 objects lost. Reading: the better macro model (RESULTS §4.4) does not change the control outcome — the hierarchy stays level with the matched flat planner (33 vs 37, p 0.34) and below ours36 (p 0.007); the face strata remain at 4 / 29 against 12 / 29 for the privileged ranking of the same pool. Across rounds 1–2 the v38 arms are consistent (flat 35–37, hierarchy 33, sequence search 34), so the gap is not noise; Gate C's +15 pp face / +5 pp overall targets are not approached by any v38 arm so far.

### 5.6 Round 3 (optimistic member spread) — no change (FINAL; cmp_flat38_r2_flat38_r3_prefix72.json)
flat38_r3 35 / 72 (face 3 / 29, lost 11) vs flat38_r2 37 (2 / 0 discordant, p 0.50); vs ours36 44 (p 0.012). The optimism bonus did not surface the decisive tips: across three rounds the matched flat planner sits at 35–37 / 72 with 2–3 / 29 face successes while the privileged ranking of the same pool reaches 12 / 29.

Decision (ledger 04:05): the remaining hypothesis for the ranking gap is **instance coverage of play** — the play contexts cover 18 training objects and 24 tools, whereas the development trials draw on all 36 objects and 20 tools (test instances included), and ours36's advantage holds on train-instance trials too, so the models' errors on the *specific* dev instances are the suspect. Prediction: goal-free coupled play on the prefix's own tool–object–fixture triples (Ep: 70 contexts = the distinct tool–grasp–object–fixture-category triples of the 72 prefix trials, 28 objects and 19 tools, × 6,000 ticks, seed 40, ordinary and diverse roots, no trial starts or goals used) followed by retraining L1 and L2 raises the flat planner's face-strata successes on the prefix toward the oracle's. The prefix then counts as previously-evaluated instance-seen; the locked two thirds stay untouched.

### 5.7 Round 4: models retrained with the instance-coverage round Ep (FINAL on the prefix; results/phase_3_8/analysis/cmp_*_r4_prefix72.json)
flat38_r4 = flat38_r2 with L1 = l1_fullEp; ours38_r4 = ours38_r2 with L1 = l1_fullEp and L2 = fullEp_all_s0; proposals, executor, staging and edge risk unchanged. The prefix trials' tool–object–fixture triples were played goal-free in Ep (RESULTS §5.6), so the prefix is now *instance-seen, previously evaluated*.

| stratum | n | ours36 | flat38 r2 | flat38 r4 | ours38 r4 | flat r4 − r2 (pp; disc., p) | ours38 r4 − flat r4 | ours38 r4 − ours36 | lost ours36 / flat r4 / ours38 r4 |
|---|---|---|---|---|---|---|---|---|---|
| ALL | 72 | 44 | 37 | 37 | 40 | +0.0 (4/4, p 1.00) | +4.2 (4/7, p 0.55) | -5.6 (9/5, p 0.424) | 9 / 5 / 3 |
| reorientation/face | 15 | 5 | 2 | 4 | 2 | +13.3 (0/2, p 0.50) | -13.3 (2/0, p 0.50) | -20.0 (3/0, p 0.250) | 4 / 3 / 1 |
| repose/face | 14 | 4 | 1 | 2 | 3 | +7.1 (0/1, p 1.00) | +7.1 (0/1, p 1.00) | -7.1 (2/1, p 1.000) | 2 / 1 / 2 |
| face strata | 29 | 9 | 3 | 6 | 5 | +10.3 (0/3, p 0.25) | -3.4 (2/1, p 1.00) | -13.8 (5/1, p 0.219) | 6 / 4 / 3 |
| reorientation/yaw | 15 | 13 | 13 | 13 | 12 | +0.0 (1/1, p 1.00) | -6.7 (2/1, p 1.00) | -6.7 (2/1, p 1.000) | 1 / 0 / 0 |
| repose/yaw | 14 | 8 | 7 | 5 | 9 | -14.3 (2/0, p 0.50) | +28.6 (0/4, p 0.12) | +7.1 (2/3, p 1.000) | 2 / 1 / 0 |
| reposition/None | 14 | 14 | 14 | 13 | 14 | -7.1 (1/0, p 1.00) | +7.1 (0/1, p 1.00) | +0.0 (0/0, p 1.000) | 0 / 0 / 0 |
| target train | 38 | 21 | 17 | 16 | 18 | -2.6 (3/2, p 1.00) | +5.3 (2/4, p 0.69) | -7.9 (4/1, p 0.375) | 6 / 4 / 2 |
| target test | 34 | 23 | 20 | 21 | 22 | +2.9 (1/2, p 1.00) | +2.9 (2/3, p 1.00) | -2.9 (5/4, p 1.000) | 3 / 1 / 1 |
| tool test | 32 | 20 | 18 | 17 | 19 | -3.1 (3/2, p 1.00) | +6.2 (2/4, p 0.69) | -3.1 (3/2, p 1.000) | 2 / 1 / 2 |

Reading: instance coverage of play moves the needle on the face strata for the first time (flat 3 → 6 / 29, hierarchy 4 → 5; objects lost 10 → 5 and 6 → 3) and the hierarchy reaches 40 / 72 — within noise of the frozen controller overall (−5.6 pp, 9 / 5 discordant, p 0.42) with one third of its object losses — but the Gate C targets (+15 pp face over flat, +10 pp face over ours36, +5 pp overall over flat) are still not met: face strata 5–6 vs 9 (ours36) vs 12 (oracle). Expansion of flat38_r4 and ours38_r4 to the remaining 288 development trials launched 05:40 (q38_dev_r4full) for the complete development-third table; the 288 contain triples that were not played in Ep (reported separately).

### 5.8 Round 4 on the whole development third (FINAL; 360 / 360 records per arm; results/phase_3_8/analysis/cmp_*_dev360.json; family P0 = {ours38 vs flat38 all, ours38 vs flat38 face, ours38 vs ours36 face})
| stratum | n | ours36 | flat38 r4 | ours38 r4 | flat − ours36 (pp; disc., p) | ours38 − ours36 | ours38 − flat38 | lost ours36 / flat / ours38 |
|---|---|---|---|---|---|---|---|---|
| ALL | 360 | 243 | 203 | 211 | -11.1 (51/11, p 0.000) | -8.9 (46/14, p 0.000) | +2.2 (20/28, p 0.312) | 36 / 27 / 33 |
| reorientation/face | 63 | 18 | 8 | 8 | -15.9 (12/2, p 0.013) | -15.9 (11/1, p 0.006) | +0.0 (4/4, p 1.000) | 18 / 13 / 13 |
| repose/face | 58 | 16 | 11 | 8 | -8.6 (8/3, p 0.227) | -13.8 (10/2, p 0.039) | -5.2 (4/1, p 0.375) | 9 / 9 / 16 |
| face strata | 121 | 34 | 19 | 16 | -12.4 (20/5, p 0.004) | -14.9 (21/3, p 0.000) | -2.5 (8/5, p 0.581) | 27 / 22 / 29 |
| reorientation/yaw | 57 | 50 | 43 | 46 | -12.3 (9/2, p 0.065) | -7.0 (7/3, p 0.344) | +5.3 (4/7, p 0.549) | 3 / 0 / 2 |
| repose/yaw | 62 | 43 | 29 | 34 | -22.6 (17/3, p 0.003) | -14.5 (16/7, p 0.093) | +8.1 (7/12, p 0.359) | 4 / 5 / 2 |
| reposition/None | 120 | 116 | 112 | 115 | -3.3 (5/1, p 0.219) | -0.8 (2/1, p 1.000) | +2.5 (1/4, p 0.375) | 2 / 0 / 0 |
| fixture none | 120 | 80 | 65 | 70 | -12.5 (17/2, p 0.001) | -8.3 (14/4, p 0.031) | +4.2 (4/9, p 0.267) | 15 / 9 / 13 |
| fixture low_step | 69 | 47 | 44 | 40 | -4.3 (5/2, p 0.453) | -10.1 (7/0, p 0.016) | -5.8 (7/3, p 0.344) | 5 / 5 / 5 |
| fixture low_wall | 94 | 63 | 49 | 56 | -14.9 (17/3, p 0.003) | -7.4 (14/7, p 0.189) | +7.4 (5/12, p 0.143) | 8 / 6 / 4 |
| fixture low_block | 47 | 32 | 28 | 28 | -8.5 (8/4, p 0.388) | -8.5 (7/3, p 0.344) | +0.0 (4/4, p 1.000) | 5 / 4 / 5 |
| fixture low_rail | 30 | 21 | 17 | 17 | -13.3 (4/0, p 0.125) | -13.3 (4/0, p 0.125) | +0.0 (0/0, p 1.000) | 3 / 3 / 6 |
| height 2 mm | 65 | 55 | 46 | 52 | -13.8 (11/2, p 0.022) | -4.6 (7/4, p 0.549) | +9.2 (4/10, p 0.180) | 3 / 3 / 1 |
| height 5 mm | 78 | 40 | 30 | 29 | -12.8 (10/0, p 0.002) | -14.1 (11/0, p 0.001) | -1.3 (4/3, p 1.000) | 10 / 10 / 12 |
| height 8 mm | 52 | 44 | 39 | 39 | -9.6 (7/2, p 0.180) | -9.6 (8/3, p 0.227) | +0.0 (3/3, p 1.000) | 2 / 2 / 1 |
| height 10 mm | 45 | 24 | 23 | 21 | -2.2 (6/5, p 1.000) | -6.7 (6/3, p 0.508) | -4.4 (5/3, p 0.727) | 6 / 3 / 6 |
| target train | 180 | 120 | 102 | 102 | -10.0 (24/6, p 0.001) | -10.0 (22/4, p 0.001) | +0.0 (10/10, p 1.000) | 22 / 9 / 13 |
| target test | 180 | 123 | 101 | 109 | -12.2 (27/5, p 0.000) | -7.8 (24/10, p 0.024) | +4.4 (10/18, p 0.185) | 14 / 18 / 20 |
| tool train | 180 | 120 | 101 | 101 | -10.6 (23/4, p 0.000) | -10.6 (26/7, p 0.001) | +0.0 (10/10, p 1.000) | 18 / 13 / 15 |
| tool test | 180 | 123 | 102 | 110 | -11.7 (28/7, p 0.001) | -7.2 (20/7, p 0.019) | +4.4 (10/18, p 0.185) | 18 / 14 / 18 |

Instance-played prefix (72, triples played in Ep) vs the other 288 (triples not played): ours36 44 / 72 and 199 / 288; flat38_r4 37 and 166; ours38_r4 40 and 171. Planning time per decision: ours36 0.6 s, flat38 4.7 s, ours38 7.9 s; v38 arms ≈ 8 primitives per trial.

Reading (Gate C, FINAL for round 4): on the complete development third the hierarchy reaches 211 / 360 = 58.6 % and the matched flat planner 203 / 360 = 56.4 % against 243 / 360 = 67.5 % for the frozen Phase 3.6 controller. Hierarchy − flat +2.2 pp (28 / 20 discordant, p 0.31; face strata −2.5 pp); hierarchy − ours36 −8.9 pp (p < 0.001; face strata 16 vs 34 / 121, p < 0.001). Holm over the P0 family: no positive contrast; the two negative contrasts against ours36 survive. The v38 stack is level with ours36 on reposition (115 vs 116 / 120) and loses on yaw (80 vs 93 / 119) and face changes (16 vs 34 / 121); the prefix advantage of round 4 (40 vs 44) did not transfer to the 288 trials whose tool–object–fixture triples were never played (171 vs 199). **Gate C is not met**; whether full instance coverage of the development third closes the gap is the round-5 question (Ep2 → retrain → flat38_r5 / ours38_r5 on all 360, running).

### 5.9 Round 5 — every development triple played (Ep2), models retrained: FINAL development-third comparison (360 / 360 per arm; cmp_*_r5_dev360.json)
Ep2 = coupled play on the 272 remaining tool–grasp–object–fixture triples of the development third (seed 41, 6,000 ticks each); L1 = l1_fullEp2 (4.52 M ticks, contact h10 9.5°), L2 = fullEp2_all_s0 (face rows 53.5° vs 79.3° no-motion on the 20,820-row validation split; regret 16.2°). The whole development third is now *instance-seen, previously evaluated*; LOCKED38 is untouched.

| stratum | n | ours36 | flat38 r5 | ours38 r5 | flat − ours36 (pp; disc., p) | ours38 − ours36 | ours38 − flat38 | lost ours36 / flat / ours38 |
|---|---|---|---|---|---|---|---|---|
| ALL | 360 | 243 | 210 | 214 | -9.2 (48/15, p 0.000) | -8.1 (40/11, p 0.000) | +1.1 (24/28, p 0.678) | 36 / 19 / 26 |
| reorientation/face | 63 | 18 | 10 | 9 | -12.7 (13/5, p 0.096) | -14.3 (11/2, p 0.022) | -1.6 (5/4, p 1.000) | 18 / 8 / 10 |
| repose/face | 58 | 16 | 9 | 5 | -12.1 (9/2, p 0.065) | -19.0 (11/0, p 0.001) | -6.9 (5/1, p 0.219) | 9 / 5 / 9 |
| face strata | 121 | 34 | 19 | 14 | -12.4 (22/7, p 0.008) | -16.5 (22/2, p 0.000) | -4.1 (10/5, p 0.302) | 27 / 13 / 19 |
| reorientation/yaw | 57 | 50 | 46 | 53 | -7.0 (7/3, p 0.344) | +5.3 (1/4, p 0.375) | +12.3 (2/9, p 0.065) | 3 / 2 / 1 |
| repose/yaw | 62 | 43 | 34 | 33 | -14.5 (13/4, p 0.049) | -16.1 (14/4, p 0.031) | -1.6 (10/9, p 1.000) | 4 / 4 / 6 |
| reposition/None | 120 | 116 | 111 | 114 | -4.2 (6/1, p 0.125) | -1.7 (3/1, p 0.625) | +2.5 (2/5, p 0.453) | 2 / 0 / 0 |
| fixture none | 120 | 80 | 68 | 71 | -10.0 (16/4, p 0.012) | -7.5 (12/3, p 0.035) | +2.5 (7/10, p 0.629) | 15 / 8 / 12 |
| fixture low_step | 69 | 47 | 44 | 39 | -4.3 (6/3, p 0.508) | -11.6 (8/0, p 0.008) | -7.2 (7/2, p 0.180) | 5 / 3 / 4 |
| fixture low_wall | 94 | 63 | 50 | 54 | -13.8 (16/3, p 0.004) | -9.6 (11/2, p 0.022) | +4.3 (5/9, p 0.424) | 8 / 4 / 4 |
| fixture low_block | 47 | 32 | 30 | 32 | -4.3 (5/3, p 0.727) | +0.0 (6/6, p 1.000) | +4.3 (3/5, p 0.727) | 5 / 2 / 4 |
| fixture low_rail | 30 | 21 | 18 | 18 | -10.0 (5/2, p 0.453) | -10.0 (3/0, p 0.250) | +0.0 (2/2, p 1.000) | 3 / 2 / 2 |
| height 2 mm | 65 | 55 | 52 | 52 | -4.6 (6/3, p 0.508) | -4.6 (7/4, p 0.549) | +0.0 (6/6, p 1.000) | 3 / 2 / 2 |
| height 5 mm | 78 | 40 | 29 | 30 | -14.1 (13/2, p 0.007) | -12.8 (10/0, p 0.002) | +1.3 (3/4, p 1.000) | 10 / 6 / 7 |
| height 8 mm | 52 | 44 | 39 | 43 | -9.6 (7/2, p 0.180) | -1.9 (4/3, p 1.000) | +7.7 (2/6, p 0.289) | 2 / 3 / 2 |
| height 10 mm | 45 | 24 | 22 | 18 | -4.4 (6/4, p 0.754) | -13.3 (7/1, p 0.070) | -8.9 (6/2, p 0.289) | 6 / 0 / 3 |
| target train | 180 | 120 | 106 | 106 | -7.8 (21/7, p 0.013) | -7.8 (17/3, p 0.003) | +0.0 (14/14, p 1.000) | 22 / 5 / 7 |
| target test | 180 | 123 | 104 | 108 | -10.6 (27/8, p 0.002) | -8.3 (23/8, p 0.011) | +2.2 (10/14, p 0.541) | 14 / 14 / 19 |
| tool train | 180 | 120 | 108 | 108 | -6.7 (23/11, p 0.058) | -6.7 (19/7, p 0.029) | +0.0 (14/14, p 1.000) | 18 / 10 / 11 |
| tool test | 180 | 123 | 102 | 106 | -11.7 (25/4, p 0.000) | -9.4 (21/4, p 0.001) | +2.2 (10/14, p 0.541) | 18 / 9 / 15 |

Round 4 → 5 (hierarchy): 211 → 214 (25 / 22 discordant, p 0.77); flat 203 → 210. Planning time per decision: ours36 0.6 s, flat38 4.4 s, ours38 7.3 s.

**Gate C verdict (FINAL): not met.** Hierarchy 214 / 360 = 59.4 %, matched flat 210 / 360 = 58.3 %, frozen Phase 3.6 controller 243 / 360 = 67.5 %. P0 family, Holm: hierarchy − flat +1.1 pp (p 0.68) and face strata −4.1 pp (p 0.30) are null; hierarchy − ours36 on face strata −16.5 pp (22 / 2 discordant, p < 0.001) is negative. The v38 stack matches ours36 on reposition (114 vs 116 / 120) and is within noise on yaw (86 vs 93, p 0.21) with fewer object losses (26 vs 36), but completes fewer stable face changes (14 vs 34 of 121) although the same proposal pool, ranked by the simulator, solved 12 of the 29 prefix face trials where ours36 solved 9: the loss is in learned ranking of the rare decisive tips, and neither more data, instance coverage, the macro model, two-step imagination, an optimism bonus nor workspace-edge risk recovered it. Gate D (locked two thirds) is not run.

### 5.10 Hybrid controller (user design, H7) on the 72-trial prefix (FINAL for the prefix; cmp_ours36_hyb38*_prefix72.json)
hyb38 = MPC36 anchor with the Phase 3.8 tick model (l1_fullEp2) + uncertainty-gated L2 routes (margin 10°-equivalent, σ ≤ 0.6); hyb38_w36 = the exact ours36 anchor (W36-G) + the same routes; hyb38_w36_g0 = permissive gate (margin 0, σ ≤ 1.5). Routes executed: 154 / 700 plans (hyb38), 159 / 692 (hyb38_w36), 499 / 735 (g0); 1.2–2.4 s mean planning time per MPC36 decision including route plans; 2.1 / 2.2 / 6.9 closed-loop primitives per trial.

| stratum | n | ours36 | hyb38 | hyb38_w36 | hyb38_w36_g0 | hyb38 − ours36 (pp; disc., p) | lost ours36 / hyb38 / w36 / g0 |
|---|---|---|---|---|---|---|---|
| ALL | 72 | 44 | 41 | 40 | 35 | -4.2 (6/3, p 0.51) | 9 / 11 / 8 / 7 |
| reorientation/face | 15 | 5 | 6 | 4 | 3 | +6.7 (1/2, p 1.00) | 4 / 2 / 4 / 4 |
| repose/face | 14 | 4 | 2 | 3 | 1 | -14.3 (2/0, p 0.50) | 2 / 6 / 0 / 2 |
| face strata | 29 | 9 | 8 | 7 | 4 | -3.4 (3/2, p 1.00) | 6 / 8 / 4 / 6 |
| reorientation/yaw | 15 | 13 | 11 | 12 | 12 | -13.3 (2/0, p 0.50) | 1 / 2 / 2 / 0 |
| repose/yaw | 14 | 8 | 8 | 7 | 5 | +0.0 (1/1, p 1.00) | 2 / 1 / 2 / 1 |
| reposition/None | 14 | 14 | 14 | 14 | 14 | +0.0 (0/0, p 1.00) | 0 / 0 / 0 / 0 |

Against the old hierarchy on the same prefix: ours38_r5 39 / 72 (face 5 / 29) vs hyb38_w36 40 (face 7; p 1.0), hyb38 41 (face 8). Reading: anchoring on MPC36 recovers the yaw/reposition competence (19–21 / 29 yaw, 14 / 14 reposition) that the pure v38 planners lost and keeps the face-change rate at the level of ours36 (8 vs 9 of 29) — the first v38 arm to do so; the gate matters (the permissive variant executes 68 % of its routes and falls to 35 / 72). hyb38 is expanded to the remaining 288 development trials (q38_dev_hybfull, 3 workers) for the promotion decision against ours38_r5 on all 360.

### 5.10b Hybrid controller on the whole development third (FINAL, 360 / 360; cmp_ours36_hyb38_dev360.json, cmp_ours38_r5_hyb38_dev360.json, cmp_flat38_r5_hyb38_dev360.json; seed 0, paired)
Success counts and paired exact McNemar differences (B − A in pp; discordant A-only / B-only). "lost" = object left the table or workspace.

| stratum | n | ours36 | ours38_r5 | flat38_r5 | hyb38 | hyb38 − ours36 | hyb38 − ours38_r5 | hyb38 − flat38_r5 | lost ours36 / ours38_r5 / hyb38 |
|---|---|---|---|---|---|---|---|---|---|
| ALL | 360 | 243 | 214 | 210 | **231** | -3.3 (28/16, p 0.096) | +4.7 (16/33, p 0.021) | +5.8 (p 0.014) | 36 / 26 / 38 |
| reorientation/face | 63 | 18 | 9 | 10 | **20** | +3.2 (4/6, p 0.754) | +17.5 (1/12, p 0.003) | +15.9 (p 0.021) | 18 / 10 / 13 |
| repose/face | 58 | 16 | 5 | 9 | **10** | -10.3 (9/3, p 0.146) | +8.6 (2/7, p 0.180) | +1.7 (p 1.000) | 9 / 9 / 16 |
| face strata | 121 | 34 | 14 | 19 | **30** | -3.3 (13/9, p 0.523) | +13.2 (3/19, p 0.001) | +9.1 (p 0.052) | 27 / 19 / 29 |
| reorientation/yaw | 57 | 50 | 53 | 46 | **46** | -7.0 (7/3, p 0.344) | -12.3 (8/1, p 0.039) | +0.0 (p 1.000) | 3 / 1 / 3 |
| repose/yaw | 62 | 43 | 33 | 34 | **39** | -6.5 (7/3, p 0.344) | +9.7 (4/10, p 0.180) | +8.1 (p 0.359) | 4 / 6 / 5 |
| reposition/None | 120 | 116 | 114 | 111 | **116** | +0.0 (1/1, p 1.000) | +1.7 (1/3, p 0.625) | +4.2 (p 0.125) | 2 / 0 / 1 |
| fixture none | 120 | 80 | 71 | 68 | **81** | +0.8 (6/7, p 1.000) | +8.3 (3/13, p 0.021) | +10.8 (p 0.004) | 15 / 12 / 12 |
| target train | 180 | 120 | 106 | 106 | **121** | +0.6 (11/12, p 1.000) | +8.3 (5/20, p 0.004) | +8.3 (p 0.017) | 22 / 7 / 18 |
| target test | 180 | 123 | 108 | 104 | **110** | -7.2 (17/4, p 0.007) | +1.1 (11/13, p 0.839) | +3.3 (p 0.377) | 14 / 19 / 20 |

Planning cost per MPC decision 1.17 s (ours36 0.63 s; ours38_r5 7.3 s); wall time per trial 105 s; 2.1 closed-loop primitives per trial; routes executed in 22 % of route plans.

**Decision (user rule of 2026-11-13: "if this is better than old ours38, then this new becomes ours38").** hyb38 beats the old hierarchy on the whole development third (231 vs 214 / 360, +4.7 pp, p 0.021; face strata 30 vs 14 / 121, p 0.001) and the matched flat planner (210, +5.8 pp, p 0.014), with no stratum significantly worse except reorientation/yaw vs ours38_r5 (46 vs 53, p 0.039). **hyb38 is therefore promoted to `ours38`** (CONTROLLERS_38.json `_meta.promoted_ours38`; the old hierarchical entries keep their names ours38, ours38_r2/_r4/_r5 as "hierarchy (L2 depth-2)"). Against the frozen Phase 3.6 controller it remains below: 231 vs 243 (−3.3 pp, p 0.096), face strata 30 vs 34 (p 0.52), yaw strata 85 vs 93 (p 0.115), reposition 116 vs 116; the only stratum-level significant deficits are 5 mm fixtures (32 vs 40, 8 / 0 discordant, p 0.008) and test-split targets (110 vs 123, p 0.007). Gate C's bars (+15 pp face vs flat: +9.1 pp observed; +10 pp face vs ours36: −3.3 pp; +5 pp overall vs ours36: −3.3 pp) are not met by the promoted controller either; Gate D is not run. Interpretation: anchoring on the Phase 3.6 local planner gives the v38 repertoire the yaw / reposition competence the pure v38 planners lacked (+17 face successes over the old hierarchy come almost entirely from reorientation/face, 20 vs 9), but the gated routes add nothing over ours36's own face-change rate; the route gate fires rarely (22 %) and its executed routes replace ours36 decisions that would have succeeded about as often as they fail (face discordants 13 / 9).

### 5.10c Anchor control: hyb38_w36 (exact ours36 world model as anchor + the same gated routes) on all 360 (FINAL; cmp_ours36_hyb38_w36_dev360.json, cmp_hyb38_hyb38_w36_dev360.json)
hyb38_w36 229 / 360 vs hyb38 231 (−0.6 pp, 22 / 20 discordant, p 0.88; face strata 31 vs 30, yaw 83 vs 85, lost 38 / 38) and vs ours36 243 (−3.9 pp, 25 / 11, p 0.029; face 31 vs 34, p 0.51; yaw 83 vs 93, p 0.064). Reading: which tick model anchors the hybrid does not matter; the gated routes replace about one in ten ours36 decisions and these replacements lose slightly more often than they win (25 vs 11 discordant with the exact anchor), so the hybrid's deficit to ours36 is the cost of the executed routes, not of the Phase 3.8 tick model.

### 5.11 ours38b / ours38b-all on the 72-trial prefix — permissive route gate (FINAL for the prefix; cmp_*_ours38b*_prefix72.json)
Both controllers were configured at 11:30, before the gate result of §5.10 was known, with the permissive route gate (margin 0, σ ≤ 1.5, 7 primitives per trial) instead of the strict gate of the promoted hybrid (margin 10, σ ≤ 0.6, 2.1 primitives per trial). Model and gate are therefore confounded against hyb38; the gate-matched comparator with the previous models is hyb38_w36_g0.

| controller (prefix, n = 72) | success | face strata / 29 | yaw strata / 29 | lost | vs hyb38_w36_g0 (same gate, previous models) | vs hyb38 (strict gate, previous models) |
|---|---|---|---|---|---|---|
| ours36 | 44 | 9 | 21 | 9 | — | — |
| hyb38 (= ours38) | 41 | 8 | 19 | 11 | — | — |
| hyb38_w36_g0 (permissive gate) | 35 | 4 | 17 | 7 | — | — |
| ours38b (wm38b, F only; permissive gate) | 38 | 5 | 20 | 14 | +4.2 pp (4 / 7, p 0.55) | −4.2 pp (10 / 7, p 0.63) |
| ours38b_all (wm38b-all; permissive gate) | 37 | 4 | 19 | 7 | +2.8 pp (3 / 5, p 0.73) | −5.6 pp (9 / 5, p 0.42) |

Reading: under the same permissive gate the new models are +2 to +3 successes over the previous models (not significant); the gate costs more than the models gain. The question the user asked — the promoted hybrid with wm38b — is run with the matched strict gate as ours38b_s / ours38b_all_s on all 360 development trials (q38_dev_38bs, prefix first; PENDING).

### 5.11b ours38b with the matched (strict) route gate — 72-trial prefix (FINAL for the prefix; cmp_{ours36,hyb38,ours38_r5}_ours38b{,_all}_s_prefix72.json; the full 360 is running)
Same planner and gate as the promoted hybrid (margin 10, σ ≤ 0.6); only the tick and macro models change. Reference on the same 72 trials: ours36 44 (face 9, yaw 21, lost 9), hyb38 41 (8, 19, 11), ours38_r5 39 (5, 20, 7).

| controller | success / 72 | face / 29 | yaw / 29 | lost | − ours36 (pp; disc., p) | − hyb38 | − ours38_r5 |
|---|---|---|---|---|---|---|---|
| ours38b_s — hybrid + wm38b (F only) | 45 | 8 | 23 | 7 | +1.4 (4 / 5, p 1.00) | +5.6 (4 / 8, p 0.39) | +8.3 (4 / 10, p 0.18) |
| ours38b_all_s — hybrid + wm38b-all (all + F) | 43 | 9 | 20 | 7 | -1.4 (6 / 5, p 1.00) | +2.8 (6 / 8, p 0.79) | +5.6 (3 / 7, p 0.34) |

Reading (prefix only, low power): with the matched gate the wm38b models put the hybrid level with ours36 on the prefix (45 and 43 vs 44) and above the previous-model hybrid (+4 and +2 trials, p 0.39 / 0.79); the gain is on yaw tasks (23 vs 19 of 29), not face changes (8–9 of 29, as ours36). These are the first Phase 3.8 controllers at the ours36 level on the prefix; the paired 360-trial comparison decides (§5.11c).

### 5.11c ours38b on the whole development third (FINAL, 360 / 360 per arm; cmp_{ours36,hyb38,ours38_r5}_ours38b{,_all}_s_dev360.json; seed 0, paired)
ours38b_s = the promoted hybrid (same planner, same strict gate) with wm38b, i.e. tick and macro models trained only on the fixture-leaning play F (32 pilot contexts + 272 development triples, Fd). This is the controller the user named ours38b. ours38b_all_s = the same with models trained on all play plus F.

ours38b_s:

| stratum | n | ours36 | hyb38 (= ours38) | ours38_r5 | ours38b_s | − ours36 (pp; disc., p) | − hyb38 | − ours38_r5 |
|---|---|---|---|---|---|---|---|---|
| ALL | 360 | 243 | 231 | 214 | **243** | +0.0 (21 / 21, p 1.000) | +3.3 (17 / 29, p 0.104) | +8.1 (13 / 42, p < 0.001) |
| reorientation/face | 63 | 18 | 20 | 9 | **19** | +1.6 (6 / 7, p 1.000) | -1.6 (5 / 4, p 1.000) | +15.9 (3 / 13, p 0.021) |
| repose/face | 58 | 16 | 10 | 5 | **13** | -5.2 (7 / 4, p 0.549) | +5.2 (3 / 6, p 0.508) | +13.8 (0 / 8, p 0.008) |
| face strata | 121 | 34 | 30 | 14 | **32** | -1.7 (13 / 11, p 0.839) | +1.7 (8 / 10, p 0.815) | +14.9 (3 / 21, p < 0.001) |
| reorientation/yaw | 57 | 50 | 46 | 53 | **53** | +5.3 (0 / 3, p 0.250) | +12.3 (1 / 8, p 0.039) | +0.0 (2 / 2, p 1.000) |
| repose/yaw | 62 | 43 | 39 | 33 | **40** | -4.8 (8 / 5, p 0.581) | +1.6 (8 / 9, p 1.000) | +11.3 (8 / 15, p 0.210) |
| yaw strata | 119 | 93 | 85 | 86 | **93** | +0.0 (8 / 8, p 1.000) | +6.7 (9 / 17, p 0.169) | +5.9 (10 / 17, p 0.248) |
| reposition/None | 120 | 116 | 116 | 114 | **118** | +1.7 (0 / 2, p 0.500) | +1.7 (0 / 2, p 0.500) | +3.3 (0 / 4, p 0.125) |
| target train | 180 | 120 | 121 | 106 | **120** | +0.0 (10 / 10, p 1.000) | -0.6 (10 / 9, p 1.000) | +7.8 (6 / 20, p 0.009) |
| target test | 180 | 123 | 110 | 108 | **123** | +0.0 (11 / 11, p 1.000) | +7.2 (7 / 20, p 0.019) | +8.3 (7 / 22, p 0.008) |

ours38b_all_s:

| stratum | n | ours36 | hyb38 (= ours38) | ours38_r5 | ours38b_all_s | − ours36 (pp; disc., p) | − hyb38 | − ours38_r5 |
|---|---|---|---|---|---|---|---|---|
| ALL | 360 | 243 | 231 | 214 | **239** | -1.1 (19 / 15, p 0.608) | +2.2 (19 / 27, p 0.302) | +6.9 (12 / 37, p < 0.001) |
| reorientation/face | 63 | 18 | 20 | 9 | **19** | +1.6 (4 / 5, p 1.000) | -1.6 (4 / 3, p 1.000) | +15.9 (1 / 11, p 0.006) |
| repose/face | 58 | 16 | 10 | 5 | **14** | -3.4 (5 / 3, p 0.727) | +6.9 (2 / 6, p 0.289) | +15.5 (0 / 9, p 0.004) |
| face strata | 121 | 34 | 30 | 14 | **33** | -0.8 (9 / 8, p 1.000) | +2.5 (6 / 9, p 0.607) | +15.7 (1 / 20, p < 0.001) |
| reorientation/yaw | 57 | 50 | 46 | 53 | **51** | +1.8 (2 / 3, p 1.000) | +8.8 (3 / 8, p 0.227) | -3.5 (4 / 2, p 0.688) |
| repose/yaw | 62 | 43 | 39 | 33 | **40** | -4.8 (7 / 4, p 0.549) | +1.6 (8 / 9, p 1.000) | +11.3 (5 / 12, p 0.143) |
| yaw strata | 119 | 93 | 85 | 86 | **91** | -1.7 (9 / 7, p 0.804) | +5.0 (11 / 17, p 0.345) | +4.2 (9 / 14, p 0.405) |
| reposition/None | 120 | 116 | 116 | 114 | **115** | -0.8 (1 / 0, p 1.000) | -0.8 (2 / 1, p 1.000) | +0.8 (2 / 3, p 1.000) |
| target train | 180 | 120 | 121 | 106 | **121** | +0.6 (8 / 9, p 1.000) | +0.0 (11 / 11, p 1.000) | +8.3 (4 / 19, p 0.003) |
| target test | 180 | 123 | 110 | 108 | **118** | -2.8 (11 / 6, p 0.332) | +4.4 (8 / 16, p 0.152) | +5.6 (8 / 18, p 0.076) |

ours38b_s vs ours38b_all_s: 243 vs 239 (18 / 14 discordant, p 0.597); face strata 32 vs 33. Objects lost: ours36 36, hyb38 38, ours38b_s 36, ours38b_all_s 31. Planning 1.16–1.37 s per decision, 2.1–2.4 closed-loop primitives per trial (hyb38 2.1).

**Answer to the user's question (H8).** With the fixture-leaning play and its models, the hybrid reaches the frozen Phase 3.6 controller exactly (243 / 360 = 67.5 % each, 21 / 21 discordant) — the first Phase 3.8 controller to do so — and is +3.3 pp over the same hybrid with the previous models (p 0.104; the gain sits on yaw tasks, 93 vs 85, and test-split targets, 123 vs 110, p 0.019) and +8.1 pp over the pre-registered hierarchy (p < 0.001; face strata 32 vs 14). It does not exceed ours36 anywhere: face strata 32 vs 34, yaw 93 vs 93, reposition 118 vs 116. Training on F alone is as good as F plus every earlier round (243 vs 239). Caveats: one evaluation seed; the development triples were played goal-free in F (Fd) as in the previous round (Ep2), so the comparison with hyb38 is matched in instance coverage but neither is an unseen-instance test; LOCKED38 remains untouched. Gate C (+10 pp face vs ours36, +5 pp overall) is not met.

### 5.12 Second evaluation seed on all 360 development trials (FINAL: ours36, ours38b_s and hyb38, 360 / 360 per seed; results/phase_3_8/eval/dev_s1; cmp_*_dev360_s1.json, seeds_*.json)
Protocol: the same 360 trials, controllers, checkpoints and configs as §5.0 / §5.11c; only the evaluation seed changes (eval38.py --seed 1: simulator reset seed 1000 + entry_k + 31 and the planner random streams). Two-seed analysis (scripts/v38/seeds38.py): per trial the success count summed over seeds 0 and 1; pooled difference with a 95 % bootstrap interval over trials (10,000 resamples) and an exact sign test over trials whose summed score differs. The trial is the unit; seeds are not treated as independent samples.

Seed 1, ours36 vs ours38b_s (paired, exact McNemar):

| stratum | n | ours36 | ours38b_s | Δ pp (discordant ours36-only / ours38b_s-only, p) | objects lost ours36 / ours38b_s |
|---|---|---|---|---|---|
| ALL | 360 | 236 | **243** | +1.9 (21 / 28, p 0.392) | 42 / 23 |
| reorientation/face | 63 | 19 | **22** | +4.8 (4 / 7, p 0.549) | 18 / 10 |
| repose/face | 58 | 13 | **12** | -1.7 (4 / 3, p 1.000) | 12 / 5 |
| face strata | 121 | 32 | **34** | +1.7 (8 / 10, p 0.815) | 30 / 15 |
| reorientation/yaw | 57 | 50 | **52** | +3.5 (3 / 5, p 0.727) | 4 / 3 |
| repose/yaw | 62 | 36 | **39** | +4.8 (10 / 13, p 0.678) | 7 / 5 |
| yaw strata | 119 | 86 | **91** | +4.2 (13 / 18, p 0.473) | 11 / 8 |
| reposition | 120 | 118 | **118** | +0.0 (0 / 0, p 1.000) | 1 / 0 |
| target train | 180 | 120 | **116** | -2.2 (16 / 12, p 0.572) | 20 / 13 |
| target test | 180 | 116 | **127** | +6.1 (5 / 16, p 0.027) | 22 / 10 |
| tool train | 180 | 115 | **121** | +3.3 (10 / 16, p 0.327) | 23 / 9 |
| tool test | 180 | 121 | **122** | +0.6 (11 / 12, p 1.000) | 19 / 14 |

Both seeds pooled (360 trials × 2 seeds):

| stratum | n | ours36 seed 0 / seed 1 | ours38b_s seed 0 / seed 1 | pooled Δ pp [95 % bootstrap CI] | trials better ours38b_s / ours36 (sign p) |
|---|---|---|---|---|---|
| all | 360 | 243 / 236 | 243 / 243 | +1.0 [-1.7, +3.8] | 38 / 31 (p 0.470) |
| face | 121 | 34 / 32 | 32 / 34 | +0.0 [-5.4, +5.4] | 16 / 15 (p 1.000) |
| yaw | 119 | 93 / 86 | 93 / 91 | +2.1 [-3.8, +8.0] | 20 / 16 (p 0.618) |
| reposition | 120 | 116 / 118 | 118 / 118 | +0.8 [+0.0, +2.1] | 2 / 0 (p 0.500) |

Seed-to-seed variability (same controller, same trial): ours36 changes outcome on 51 / 360 trials between seeds (214 succeed under both), ours38b_s on 38 / 360 (224 under both). A 7-trial swing in one controller's total (ours36 243 → 236) is therefore within evaluation noise; single-seed differences below ≈ 10 trials on the 360 should not be read as effects.

Exploratory (not pre-registered, no multiplicity correction): objects lost summed over both seeds ours36 78 vs ours38b_s 59; trials where ours36 loses the object on more seeds than ours38b_s 43 vs 25 the other way (sign p 0.038). The seed-1 target-test stratum (+6.1 pp, p 0.027) is one of 22 strata and was +0.0 on seed 0; it is not evidence of a split-specific gain.

hyb38 (promoted ours38) on seed 1, paired (exact McNemar; FINAL 23:51):

| stratum | n | ours36 | hyb38 | ours38b_s | hyb38 − ours36 (pp; disc., p) | ours38b_s − hyb38 (pp; disc., p) |
|---|---|---|---|---|---|---|
| ALL | 360 | 236 | **237** | 243 | +0.3 (25 / 26, p 1.000) | +1.7 (23 / 29, p 0.488) |
| reorientation/face | 63 | 19 | **17** | 22 | -3.2 (6 / 4, p 0.754) | +7.9 (4 / 9, p 0.267) |
| repose/face | 58 | 13 | **14** | 12 | +1.7 (4 / 5, p 1.000) | -3.4 (7 / 5, p 0.774) |
| face strata | 121 | 32 | **31** | 34 | -0.8 (10 / 9, p 1.000) | +2.5 (11 / 14, p 0.690) |
| yaw strata | 119 | 86 | **88** | 91 | +1.7 (14 / 16, p 0.856) | +2.5 (11 / 14, p 0.690) |
| reposition | 120 | 118 | **118** | 118 | +0.0 (1 / 1, p 1.000) | +0.0 (1 / 1, p 1.000) |
| target test | 180 | 116 | **118** | 127 | +1.1 (12 / 14, p 0.845) | +5.0 (10 / 19, p 0.136) |

Objects lost on seed 1: ours36 42, hyb38 29, ours38b_s 23. hyb38 changes outcome on 56 / 360 trials between seeds.

Both seeds pooled (trial-level; bootstrap CI and sign test as above):

| comparison | stratum | per seed (A / B) | pooled Δ pp B − A [95 % CI] | trials B better / A better (sign p) |
|---|---|---|---|---|
| hyb38 → ours38b_s | all | 231 / 243, 237 / 243 | +2.5 [-0.3, +5.3] | 45 / 29 (p 0.081) |
| hyb38 → ours38b_s | face | 30 / 32, 31 / 34 | +2.1 [-3.7, +7.9] | 18 / 15 (p 0.728) |
| hyb38 → ours38b_s | yaw | 85 / 93, 88 / 91 | +4.6 [-1.3, +10.5] | 25 / 14 (p 0.108) |
| ours36 → hyb38 | all | 243 / 231, 236 / 237 | -1.5 [-3.9, +0.8] | 27 / 37 (p 0.260) |
| ours36 → hyb38 | face | 34 / 30, 32 / 31 | -2.1 [-7.0, +3.3] | 14 / 18 (p 0.597) |
| ours36 → hyb38 | yaw | 93 / 85, 86 / 88 | -2.5 [-7.1, +2.1] | 11 / 17 (p 0.345) |

Objects lost over both seeds: ours36 78, hyb38 67, ours38b_s 59 (exploratory).

Reading: over two seeds the three controllers are statistically indistinguishable on the development third. ours38b (hybrid + fixture-leaning models) is level with the frozen Phase 3.6 controller (+1.0 pp [-1.7, +3.8]; face changes 66 vs 66 trial-seeds) and at most marginally above the hybrid with the previous models (+2.5 pp [-0.3, +5.3], p 0.081, mostly yaw tasks). The seed-0 gap between ours36 and hyb38 (243 vs 231) shrinks to 236 vs 237 on seed 1 (pooled -1.5 pp [-3.9, +0.8]). The promotion of hyb38 over the pre-registered hierarchy (seed 0, p 0.021) was not re-tested on seed 1 (the hierarchy was run once). Gate C remains not met; the only consistent signal is fewer lost objects for the hybrids with Phase 3.8 models (exploratory).

### 5.13 Which hybrid component produces the face changes? Route attribution (exploratory, not pre-registered; FINAL for the runs listed; scripts/v38/routes38.py → results/phase_3_8/analysis/routes38.json)
Question: the fixture-leaning play was meant to help face changes through more and better pivots. Do the hybrid's face-change successes come from the gated macro-model routes, and from pivot routes in particular? A route is one closed-loop primitive chosen by the macro model and executed only when the gate opens (imagined goal error beats the local plan by the margin and the ensemble spread σ ≤ 0.6); everything else is the Phase 3.6 local planner (anchor). Route use is chosen by the gate on harder states, so success conditional on route use is descriptive, not causal.

Route use over all 360 trials:

| run | route plans | routes executed | trials with ≥ 1 route | executed families (slide / tpivot / poke / seat + hpivot) |
|---|---|---|---|---|
| hyb38, seed 0 | 2,918 | 759 | 247 / 360 | 573 / 97 / 84 / 5 |
| hyb38_w36, seed 0 | 2,867 | 740 | 245 / 360 | 557 / 95 / 81 / 7 |
| ours38b_s, seed 0 | 2,826 | 761 | 248 / 360 | 593 / 88 / 76 / 4 |
| ours38b_s, seed 1 | 2,803 | 744 | 245 / 360 | 585 / 82 / 74 / 3 |
| ours38b_all_s, seed 0 | 2,814 | 862 | 259 / 360 | 638 / 108 / 109 / 7 |

Face-change trials (121 per run) by the routes that ran:

| run | face successes: pivot or seat route ran / slide or poke only / no route | of which a pivot tipped the object ≥ 30° | face failures: pivot or seat / slide or poke only / no route |
|---|---|---|---|
| hyb38, seed 0 | 5 / 17 / 8 (30) | 2 | 26 / 10 / 55 |
| hyb38_w36, seed 0 | 9 / 16 / 6 (31) | 4 | 24 / 14 / 52 |
| ours38b_s, seed 0 | 6 / 20 / 6 (32) | 2 | 29 / 13 / 47 |
| ours38b_s, seed 1 | 6 / 15 / 13 (34) | 1 | 23 / 19 / 45 |
| ours38b_all_s, seed 0 | 12 / 15 / 6 (33) | 4 | 27 / 8 / 53 |

Reading:
- 74–79 % of executed routes are slides. The models trained on fixture-leaning play alone (ours38b_s) do not make the hybrid choose more pivots at control time (tpivot 82–88 per 360 trials vs 97 with the previous models; all play plus F: 108), although the fixture-leaning play itself completed more pivots (§3d).
- A pivot route that tipped the object by ≥ 30° appears in at most 4 of 30–34 face-change successes per run. When a pivot or seat route ran on a face trial, the trial succeeded in 5–12 of 29–39 cases (ours38b_s: 6 / 35 and 6 / 29). The face changes the hybrids do achieve come mostly from slides, pokes and the anchor's pushes against fixtures, as in ours36.
- In 53–63 of 121 face trials per run no route ran at all (gate closed); 45–55 of those failed.
- The trials ours38b_s wins against ours36 mostly involved a route (15 of 21 on seed 0, 23 of 28 on seed 1), but so did the trials it loses (17 of 21; 20 of 21). The data do not attribute the net effect to the routes.

Implication for the next phase: opening the gate does not help — the permissive gate (margin 0, σ ≤ 1.5) executed 68 % of route plans and lowered face successes on the prefix (4–5 vs 8–9 of 29; §5.10, §5.11). The face-change ceiling is the quality of the pivot routes at control time (rarely chosen, rarely decisive when run), not how often routes are allowed and not pivot coverage in play. The next decisive experiment is a privileged diagnostic inside the hybrid: rank the same route candidates by simulator rollout (oracle) on the development face trials. A large gain over the learned ranking locates the limit in ranking; no gain locates it in the pivot proposals or their execution.

### 5.14 D1 — privileged route ranking inside the hybrid, 121 development face trials (FINAL, 121 / 121; pre-registered in PLAN_38.md D1 before any run; results/phase_3_8/eval/dev/hyb38b_orc; cmp_ours38b_s_hyb38b_orc_face121.json, cmp_ours36_hyb38b_orc_face121.json, routes38_face121.json; seed 0)
hyb38b_orc = ours38b_s with one change: at each route plan, every proposal in the same route pool is executed in the simulator from the saved state with the same executor, and the candidate with the lowest measured terminal goal error (+ 30 × failure endpoint) is chosen. The gate is unchanged (margin 10 against MPC36's predicted error; the spread term is 0). **PRIVILEGED** — it uses exact simulator outcomes and is not deployable. It is an upper bound on what better route ranking alone could add with the same proposals, executor, anchor and gate.

| face-change trials (n = 121) | ours36 | ours38b_s | hyb38b_orc (oracle routes) | oracle − ours38b_s (pp; disc. ours38b_s-only / oracle-only, p) | oracle − ours36 (pp; disc., p) |
|---|---|---|---|---|---|
| all face trials, seed 0 (paired) | 34 | 32 | **48** | +13.2 (4 / 20, p 0.002) | +11.6 (8 / 22, p 0.016) |
| reorientation/face (63) | 18 | 19 | **23** | +6.3 (4 / 8, p 0.388) | +7.9 (4 / 9, p 0.267) |
| repose/face (58) | 16 | 13 | **25** | +20.7 (0 / 12, p < 0.001) | +15.5 (4 / 13, p 0.049) |
| valid under both records (seed 0) | 27 / 99 | 28 / 99 | **40 / 99; 39 / 99 vs ours36** | +12 (4 / 16, p 0.012) | +12 (6 / 18, p 0.023) |
| seed 1 references (not paired by seed) | 32 | 34 | — | — | — |

Validity: invalid starts (pre-registered rule: unsettled, drift before first contact, or a start within 1.5 tolerances of the goal) are 16 / 121 for the oracle, 19 for ours38b_s and 18 for ours36, mostly starts within 7.5 cm of the goal position. Drift before first contact 7 vs 10 (ours38b_s): no sign that the oracle's state restore disturbs the object. Objects lost 21 vs 27 (ours38b_s).

What changed in route use (same 121 trials, seed 0):

| | ours38b_s | hyb38b_orc |
|---|---|---|
| route plans / executed | 1,543 / 165 (11 %) | 1,475 / 382 (26 %) |
| executed tpivot / seat / hpivot / slide / poke | 47 / 2 / 1 / 103 / 12 | 112 / 17 / 11 / 183 / 59 |
| face successes with a pivot or seat route | 6 of 32 | 36 of 48 |
| face successes with a pivot that tipped the object ≥ 30° | 2 of 32 | 18 of 48 |
| trials with no route at all (successes) | 53 (6) | 25 (1) |

Cost: 5.2 s median per oracle route plan (8–16 simulated candidates); 167 s median wall time per trial.

**Decision (pre-registered rule: ≥ +10 face successes over ours38b_s → the learned route ranking is a material bottleneck):** met, +16 (p 0.002). The route pool already contains decisive pivots and seats; with exact outcomes the hybrid chooses them about three times as often and solves 48 of 121 face trials, against 32–34 for every learned controller on either seed. The learned ranking (L2 depth-2 shortlist, L1 imagination, uncertainty gate) is what loses them. This agrees with §5.2, where privileged ranking of the pure v38 pool reached 12 / 29 prefix face trials against 9 for ours36. Limits: privileged and deterministic re-execution (the oracle knows the outcome of the exact route it then runs); one seed; development trials whose triples were played; face trials only (yaw and reposition were not run, because the routes rarely matter there, §5.13). Next: a route ranker trained on simulator-labelled candidate sets from play states (listwise, same pool, no development-trial labels), evaluated on these 121 face trials against ours38b_s and this oracle bound.

### 5.15 D2 — where the learned ranking loses the decisive routes (FINAL, 121 / 121; pre-registered in PLAN_38.md D2; results/phase_3_8/eval/dev/hyb38b_orc_log; analysis/d2_38.json, d2_sweep.json; seed 0)
hyb38b_orc_log = the D1 oracle controller that also logs, at every route plan, the learned scores of every candidate at the same state (L2 depth-2 mean and member spread, L1 imagination error and failure rate for all candidates). Success (replicate of D1 with a different random stream): 47 / 121 vs D1 48 (7 / 6 discordant, p 1.000).

Decisive plans = route plans where the oracle-best candidate's measured terminal error beats MPC36's predicted error by the gate margin (10): 364 of 1,235 plans with both scores.

| stage of the plan_routes rule | decisive plans (all) | best is pivot / seat | best is slide / poke |
|---|---|---|---|
| n | 364 | 146 | 218 |
| oracle-best in the L2 top 2 | 122 | 44 | 78 |
| a good candidate (≤ 5 of the best) in the L2 top 2 | 188 | 71 | 117 |
| L1 choice inside the top 2 good | 150 | 53 | 97 |
| L1 choice over all candidates good | 190 | 67 | 123 |
| learned gate would pass the oracle-best (fails: error test / spread test) | 108 (118 / 176) | 32 (70 / 67) | 76 (48 / 109) |
| **loss stage: shortlist miss / L1 misrank in shortlist / gate closed on a good choice / recovered** | **176 / 38 / 98 / 52** | 75 / 18 / 40 / 13 | 101 / 20 / 58 / 39 |
| recovered with L1 over all candidates + the same gate | 84 | 25 | 59 |

Gate detail: the oracle-best passes the predicted-error test but fails the spread threshold (σ ≤ 0.6) in 138 decisive plans, the reverse in 80, both in 38.

Exploratory follow-ups (tuning data; not claims): (i) offline replay of shortlist size × spread threshold × margin over all 1,235 plans (d2_sweep.json) favours larger shortlists and looser gates per plan, but compares against MPC36's *predicted* error and ignores episode time and closed-loop recovery; the closed-loop permissive gate was worse (§5.10–5.11), so gate settings are decided closed-loop. (ii) A small network trained on the logged learned scores and primitive family to predict the simulated outcome (5-fold by trial) does not beat the raw L1 error (MAE 11.2 vs 11.3; net beneficial gate openings 127 vs 117 at margin 10): the missing information is not in the learned scores, so a recalibration layer alone cannot close the D1 gap.

**Decision (pre-registered rule: the stage that loses the most decisive plans is targeted next):** the L2 shortlist (176 of 364). The deployable test is L1 over all candidates; the spread threshold (second) is tested separately. Both run in Phase 3.9 on the fresh randomized benchmark (docs/cross_effector_wm_3_9, controllers hyb39_top99 and hyb39_sig10).

## 6. Extrinsic dexterity: bare closed gripper × fixture on paired starts (FACTORIAL38, FINAL; results/phase_3_8/eval/factorial; inner controller = frozen ours36 as in FACTORIAL36)
The 55 fixture trials of the 72-trial dev prefix, each under four conditions on identical starts and goals: tool + fixture (the ours36 dev record), tool + no fixture, bare gripper + fixture, bare gripper + no fixture (55 complete quartets).

| condition | successes / 55 |
|---|---|
| held tool + fixture | 37 |
| held tool, fixture removed | 36 |
| bare closed gripper + fixture | 36 |
| bare closed gripper, fixture removed | 36 |

Fixture effect with the tool +1.9 pp (95 % bootstrap CI [-9.1, 12.7]; 5 fixture-assisted wins, 4 fixture-induced losses); with the bare gripper -0.1 pp ([-7.3, 7.3]; 2 / 2); difference of fixture effects (tool − bare) +2.0 pp ([-9.1, 12.7]). Mean object–fixture contact ticks per trial: 24 (tool) / 19 (bare).

Reading: as in Phase 3.6, a ≤ 10 mm fixture confers no measurable capability under this controller — fixture contact occurs but wins and losses cancel — and the bare closed gripper is at least as successful as the held tool on these paired starts. The v38 primitives were not run in this factorial (their face-strata rate is lower than ours36's, so a fixture effect would be harder to detect); the question stays open for a controller that completes more pivots.
