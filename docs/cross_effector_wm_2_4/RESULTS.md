# Phase 2.4 results — pushing skill-level MPC goal reaching (final, 2026-10-31 05:45)

Page: https://claude.ai/artifact/Qg7KU6NX7Bh4Ln4PzJMMjk · branch `oct_30_cross_effector_wm_2_4` · all numbers measured in simulation at 300 control steps unless stated; counts with every rate.
Reference (Phase 2.3 combination @300): library 72/120 in-domain, 84/150 held-out; hybrid 73/120, 82/150; flip90 11/40.
Targets set for this phase: ≥ 85 % in-domain, ≥ 65 % held-out.

## 1. Executive verdict

**Held-out target met, in-domain target not met; the ceiling was located.** The best deployable configuration (hybrid planner, w768 world model, no early abort, library weight 0.3, horizon 45, brace prior) reaches **86/120 (72 %) in-domain** and **52/75 (69 %) held-out**, up from 61 % / 55 % in Phase 2.3. The held-out target (65 %) is met; the in-domain target (85 %) is not. A simulator oracle that ranks the *same 24 proposals* perfectly reaches 100/120 (83 %), so the remaining in-domain gap splits into ~11 points of ranking error and ~17 points that no selector can recover with the present proposal space. Both are concentrated on flip90 (oracle 21/40, ours 14/40); yaw goals are solved (ours 72/80, oracle 79/80).

Biggest novelty threat: none of the mechanisms is new in isolation (library priors, CVaR MPC, geometric brace heuristics); the contribution is the measured decomposition of failure (proposal space vs ranking vs time) with a paired oracle on identical proposals, and the finding that ranking quality is identical on unseen effectors.

Main implementation risk: the flip proposal space. Dense random sampling (96 proposals) does not create flips (2/10 even for the oracle); only retrieval-guided proposals do, so flips are bounded by what play has recorded in similar object–fixture relations.

## 2. Research question of this phase

Falsifiable hypothesis: *with proposals fixed, the skill-level MPC's success is limited by candidate ranking (world model / library prior), and better ranking or more search time raises success to the oracle level.*
Result: **partly falsified.** Ranking explains at most 11 of the 28 missing points; the oracle itself stops at 83 %, so the proposal space (and execution) is the larger limit for flips.

## 3. Evidence (measured)

### 3.1 Oracle ladder (identical proposals, different selectors), 4 in-domain effectors
| arm | trials | success | flip90 | note |
|---|---|---|---|---|
| A · library selector, 2.3 reference | 120 | 72 (60 %) | 11/40 | frozen |
| B8 · oracle, 8 proposals (ran mislabelled as B24) | 120 | 86 (72 %) | 17/40 | 10 starts |
| **B24 · oracle, true 24 proposals** | 120 | **100 (83 %)** | 21/40 | yaw90 40/40, yaw180 39/40 |
| B600 · oracle, 8 proposals, 600 steps | 60 | 45 (75 %) | 6/20 | sugar box, fork |
| C · oracle, richer proposal mix (8 cands) | 60 | 41 (68 %) | 6/20 | 5 starts |
| F96 · oracle, 96 mostly random proposals, flip90 only | 10 | 2 | 2/10 | sugar box, fork |

Bug found on the way: since Phase 2.1 the evaluation forced 8 candidates for the oracle mode regardless of the planner json; every earlier oracle number (2.2 "oracle12", 2.3 oracle) used 8 proposals. Fixed; B24 is the corrected row.

### 3.2 One-knob ablations (R1, R3, R1b; 5 starts × 3 goals × 4 effectors = 60 trials each)
Range 32–43/60. Above the reference band: hybrid without abort 43/60, hybrid library-weight 0.3 43/60, hybrid horizon 45 42/60. Neutral or negative: retrieval fraction, per-bin, done threshold, stall ticks, flip boost, k-NN size, CVaR→mean, w_U, retrieve-and-refine (38/60), stagnation recovery (37–38/60), execution speed 0.6/1.4, depth 0.6/1.5, fixture share, moment-directed proposals (33–38/60). Differences below ~12 points are within noise at 60 trials.

### 3.3 Combinations at 10 starts (120 trials)
| cell | success | flip90 |
|---|---|---|
| hybrid combination (no abort + w_library 0.3 + horizon 45), g2wide | 81 (68 %) | 15/40 |
| same, w768 model | 83 (69 %) | 14/40 |
| **same + brace prior (final)** | **86 (72 %)** | 14/40 |
| library-only, no abort | 72 (60 %) | 11/40 |
| library-only + brace prior | 79 (66 %) | 14/40 |
| grown library (G5 fixture-aware pass, 15 effectors), hybrid / library | 76 (63 %) / 70 (58 %) | 14/40 / 13/40 |
| final + w768 retrained with the flip-rich G5 and fixprop play (w768g5) | 86 (72 %) | 16/40 |

Library growth (R6) is a **negative result**: 26 k records per effector instead of 16 k did not raise success. The brace prior (R8) is the only new mechanism with a consistent sign in both planners (+3 and +6 points), still within noise individually.

### 3.4 World-model capacity sweep (held-out rollout error, 1 / 5 / 15 steps)
g2wide (7×512, unroll 8): 0.37° / 1.91° / 6.13°; w768: 0.53° / 2.08° / 5.78°; u16: 0.58° / 2.18° / 5.70°; w256: 0.60° / 2.20° / 6.50°. w768g5 (same architecture, G5 + fixprop play added): 0.58° / 2.18° / 5.89°. Capacity and data changes move the 15-step error by < 0.5°, and the control effects (w768 vs g2wide 83 vs 81/120; w768g5 vs w768 86 vs 86/120, flips 16 vs 14/40) are within noise.

### 3.5 World-model accuracy measured three ways
1. Open-loop rollout error (above).
2. Flip recall on G3/G4 play never used by g2wide: 69 % of real resting-face changes predicted, 1 % hallucinated on matched non-flip windows (kinematic TCP).
3. **Ranking accuracy against the physics oracle on identical candidates** (model-only planner, 9 effectors, 1100 decisions): top-1 agreement 15 % (chance 4 %), Spearman 0.31, regret 23° mean / 12° median. In-domain vs held-out effectors: 16 % vs 15 %, 23° vs 22° — **no degradation on unseen effectors**. On decisions where the oracle-best candidate changes the resting face, regret is 35° (median 28°): the model mis-ranks flips.

### 3.6 Flip failure taxonomy (flip90 trials)
Oracle B8 failures: sugar box "no tilt" 3/10 (none of ~200 proposals per trial tilts the cube), "success lost" 7/30 overall. Best realised cells: "wrong face" 23 % of flip trials vs 10 % for the oracle → the realised planner's flip errors are ranking errors; the oracle's are proposal errors.

## 4. Decisions
- Adopted: no early abort, library weight 0.3, horizon 45, w768 model, brace prior (`w_brace` 1.0).
- Rejected (kept as negatives): library growth G5, retrieve-and-refine, stagnation recovery, execution-speed/depth scaling, fixture-share and moment-directed proposals, k-NN/retrieval-fraction changes, mean instead of CVaR.
- Corrected: oracle candidate override (all phases), candidate-trace recording for skill planners, planner-knob name error, queue prefix accounting.

## 5. What limits performance now (author inference, ordered)
1. **Flip proposals**: play records flips only in some object–fixture relations; retrieval cannot propose what play never did, and random proposals do not flip (F96). Fix direction: goal-free play that deliberately covers fixture relations × approach directions for horizontal-axis rotations (coverage objective, not task reward), and two-stage proposals (approach-then-tilt) as a generic primitive composition.
2. **Ranking of face-changing candidates**: regret 28° median; the ensemble is accurate in rest and small-motion regimes (0.5° one step) but not at contact-mode switches. Fix direction: contact-event-aware training targets (face-change classification head) or a hybrid where the library's measured flip outcomes override the model near a switch.
3. Time budget is not the limit (B600 ≈ B8).

## 6. Final protocol cells
- In-domain (10 starts × 3 goals): hybrid+w768+combination 83/120, +brace **86/120**.
- Held-out (5 starts × 3 goals × 5 effectors): **with brace 52/75 (69 %)**: tuna can 13, gelatin box 12, racquetball 12, scissors 8, phillips screwdriver 7 (of 15); flip90 14/25. Without brace 48/75 (64 %): 12, 11, 12, 8, 5.
- Other training effectors (11) and new effectors with no play data (mustard bottle, banana, lemon, knife): **with brace 155/225 (69 %)**, flip90 36/75; new effectors 35/60 (banana 11, mustard 9, lemon 9, knife 6). Without brace 142/225 (63 %); new effectors 27/60.
- Showcase video: one measured success per effector for all 24 effectors (22 flips, 2 yaw180), `results/oplay24/showcase/showcase_24_combo768.mp4`, on the page.

## 7. Next experiments (go / no-go)
1. Coverage-driven play for horizontal-axis rotations (fixture relation × approach × tilt direction grid); go if oracle B24 flip90 rises from 21/40 to ≥ 30/40 on the same starts.
2. Face-change head in the world model, trained on the same data; go if ranking regret on switch decisions drops from 28° to ≤ 15° median and realised flip90 rises ≥ 8/40 over 86/120 baseline.
3. Two-stage proposal composition (approach-to-brace then tilt) as a generic primitive; go if oracle "no tilt" failures disappear on sugar box and fork.
Do not build yet: larger world models, more library growth of the same kind, executor variants, longer budgets.

## 8. Addendum (Phase 2.5 flip thread, 2026-10-31 07:29)
Two-stage proposals (sub-goal translation toward the brace while a horizontal-axis rotation is needed and the object is free; `frac_brace` 0.3) raise the hybrid final configuration to **94/120 (78 %) in-domain, flip90 19/40** on the same 10-start protocol (library-only unchanged); on the five held-out effectors 51/75, flip90 11/25 vs 52/75, 14/25 — no zero-shot gain. Measured in `results/oplay25/eval30/hyb_brace2_a300`; see `docs/cross_effector_wm_2_5`.
