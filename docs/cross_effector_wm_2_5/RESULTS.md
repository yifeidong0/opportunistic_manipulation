# Phase 2.5 results — 40 training / 10 test YCB effectors (2026-10-31)

**Correction 2026-10-31 19:55 (read first).** Two test tools leaked into the library. L40 contains records of potted meat can and peach (153 000 raw records, in 73 of the 84 files) because seeded play libraries save their seed records; the claim below and on the page that their earlier play was excluded holds for the world model W40, not for the library. On the 8 clean test tools the numbers are: hybrid 98/120 (82 %, flip 26/40), library-only 81/120 (68 %, flip 19/40), sim-MPC 103/120 (86 %, flip 30/40). The headline barely moves (83 % -> 82 %), but 125/150 must not be quoted as zero-shot. Also: the "12 of the oracle's 19 flip failures" in the 2.5 run log and page is 10 of 19 by the printed table.

Page: https://claude.ai/artifact/3CSbNfbv5j2AenJAcbDrts · branch `oct_31_scale_effectors_2_5` · 300 control steps · 5 starts × 3 goals per effector (15 trials) · counts with every rate.
Planner: Phase 2.4 final + two-stage proposals (`contact_match, per_bin 2, abort_deg 90, w_library 0.3, horizon 45, w_brace 1.0, frac_brace 0.3`), library L40 (G1–G6 play of the 40 training effectors, 84 files), model W40 (7 × 768 ensemble, cond_mode both, 139 datasets, 6704 episodes, 35 min GPU; held-out rollout 0.59° / 2.32° / 6.36° at 1 / 5 / 15 steps).

## 1. Executive verdict
**Scaling the tool set did not break the pipeline; it helped zero-shot.** Hybrid success is 460/600 (77 %) on the 40 training tools and 125/150 (83 %) on the 10 unseen tools, with flip90 124/200 and 34/50. Phase 2.4 with 15/5 tools measured 72 % / 69 % (flips 14/40). Library-only stays at 64–67 %, so the model + two-stage planner carries the gain. The boundary is geometric, not about the number of tools: long tools (protrusion > 140 mm) reach 58 %, everything shorter 80–88 %; elongated and box families are the weak ones (63–72 %), round tools the strong ones (89–93 %). Novelty threat: none of the 2.5 mechanisms is new; the measured result is that geometry-conditioned retrieval + model transfer across 50 held tools with no per-tool tuning. Main risk: the test set's family mix (3 round, 1 cylinder) flatters the headline; the per-family table is the honest comparison.

## 2. Hypothesis
*With more training tools the cross-effector library and model generalise better to unseen tools, and failures concentrate on geometric outliers.* Supported: zero-shot 83 % vs 69 % in 2.4 (different test sets, 150 vs 75 trials), and the failures sit on long/elongated tools.

## 3. Measured results
| family | train hybrid | train flip90 | test hybrid | test flip90 | test library |
|---|---|---|---|---|---|
| box | 87/120 (72 %) | 24/40 | 24/30 (80 %) | 7/10 | 16/30 |
| cylinder | 25/30 (83 %) | 6/10 | 14/15 (93 %) | 4/5 | 14/15 |
| elongated | 82/120 (68 %) | 18/40 | 19/30 (63 %) | 3/10 | 16/30 |
| irregular | 132/180 (73 %) | 36/60 | 26/30 (87 %) | 7/10 | 20/30 |
| round | 134/150 (89 %) | 40/50 | 42/45 (93 %) | 13/15 | 35/45 |
| **all** | **460/600 (77 %)** | 124/200 | **125/150 (83 %)** | 34/50 | 101/150 |

Test effectors (hybrid k/15, flip90 k/5): tuna_fish_can 13/15 (4/5); gelatin_box 11/15 (3/5); potted_meat_can 13/15 (4/5); lemon 14/15 (5/5); peach 14/15 (4/5); scissors 12/15 (2/5); padlock 13/15 (3/5); phillips_screwdriver 7/15 (1/5); racquetball 14/15 (4/5); toy_airplane 14/15 (4/5)

Weakest training tools (hybrid k/15): cracker_box 2; power_drill 6; extra_large_clamp 6; knife 7; spoon 9; large_clamp 10; adjustable_wrench 10; sugar_box 10
Strongest training tools: plum 15; apple 15; cups 14; cups 14; cups 14; baseball 14; lego_duplo 14; large_marker 13

By protrusion (hybrid, all 50): 100–140 mm 37/45 (82 %); 60–100 mm 120/150 (80 %); >140 mm 113/195 (58 %); ≤60 mm 315/360 (88 %)

Reference rows: 2.4 final (15/5 tools): in-domain 86/120 (72 %), held-out 52/75 (69 %); with two-stage proposals 94/120 in-domain, 51/75 held-out.

### Simulator-dynamics MPC baseline (added 2026-10-31 15:25)
Same 24 proposals, same cost terms (library prior, brace prior, two-stage proposals); the learned ensemble replaced by open-loop SAPIEN rollouts from the privileged simulator state (`skill_sim`). Same tools and starts as the other rows.

| tools | hybrid (ours) | library-only | sim-MPC |
|---|---|---|---|
| 10 test tools | 125/150 (83 %), flip 34/50 | 101/150 (67 %), flip 24/50 | 130/150 (87 %), flip 38/50 |
| 10 training tools | 119/150 (79 %), flip 31/50 | 96/150 (64 %), flip 25/50 | 123/150 (82 %), flip 34/50 |
| mean planner time per control step (CPU) | 60–63 ms | 42 ms | 259–340 ms |

Reading: with exact physics the same planner gains only 3–4 points (5 trials of 150; within noise at this sample size), so the learned cross-effector model is close to a physics oracle *for scoring these proposals*, on unseen tools as well as training tools, while being 4–5× cheaper per step on CPU. The remaining gap to 100 % is therefore in the proposal set and execution, not in the dynamics model — consistent with the Phase 2.4 oracle ladder. Caveat: sim-MPC needs the simulator state of the scene and exact tool / object physics; it is a ceiling, not a deployable alternative.

## 4. Where it breaks (author inference from the tables and clips)
- **Protrusion > 140 mm** (cracker box 2/15, power drill 6/15, clamps 6–10/15, knife 7/15, spoon 9/15, phillips screwdriver 7/15 zero-shot): the lever arm is long, the TCP far from the contact, and the reachable cone small; retrieved records from shorter tools do not realise the predicted effect. Elongated tools also lose flips (18/40 train, 3/10 test).
- **Box tools** are the second weak family (72 % / 80 %): wide faces make the contact patch ambiguous for retrieval keyed on local geometry.
- Library-only is flat at ~65 % across scale: the library prior alone does not improve with more tools, the model does.

## 5. Decisions
- Keep the 2.5 configuration as the baseline for 2.6 and 2.7.
- Boundary to attack next (not in this phase): long tools — candidate fixes are protrusion-aware retrieval (match the stored record's protrusion to the current tool) and a longer approach horizon for long levers; both generic.

## 6. Next experiments (go / no-go)
1. Protrusion-matched retrieval on the 12 tools with protrusion > 140 mm: go if ≥ +10 points on those tools without loss elsewhere.
2. Two-stage proposals on the test set at 10 starts (150 → 300 trials) to decide whether the 2.4 neutral held-out result was noise.
Do not build: more tools, bigger models, library growth.
