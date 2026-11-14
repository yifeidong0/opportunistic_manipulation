# Phase 3.9 — Method as implemented (updated in place; 09:03 CET)

## 1. Task and embodiment (unchanged from Phase 3.8)
An xArm7 (ManiSkill3 / SAPIEN, 10 Hz control, 500 Hz simulation) holds one of 20 YCB tools rigidly at a gripper–tool transform T_GT (a stiff six-DOF drive from reset; no acquisition, no slip). It pushes, pivots or re-poses a free object on a table with no fixture or one fixture box 2–10 mm tall. Goals: reorientation (yaw or face change, 30° tolerance), reposition (3 cm), repose (both). Success = goal held at rest for three consecutive ticks after first contact, within 600 ticks.

## 2. Controller under optimization: ours38b (frozen Phase 3.8 hybrid; CONTROLLERS_38.json ours38b_s)
- **Anchor — Phase 3.6 local MPC (MPC36):** dense proposals, geometry pre-ranking, strict filters, closed-loop imagination with the tick model (L1, l1_38b), CVaR scoring, 2-tick chunks, workspace-edge risk, orientation-first staged goals.
- **Routes — macro model (L2, 38b_all_s0):** every 10 ticks when MPC36 starts a new intention, the v38 route planner proposes contact-mode primitives (tpivot, hpivot, seat, poke, slide; closed-loop executor), scores them with L2 depth-2 sequences, keeps the top 2, re-scores those with L1 closed-loop imagination, and runs the best only if its imagined terminal error beats MPC36's predicted error by 10 and the L2 member spread is ≤ 0.6 (uncertainty gate). A route runs up to 80 ticks.
- **Perception:** full object, tool and fixture state from the simulator (no vision). Planners see the nominal object (Phase 3.9: same scaled geometry, nominal mass, default friction); randomized mass and frictions are never given to the controller.

## 3. What Phase 3.9 changes (one mechanism at a time; each is a named controller in CONTROLLERS_39.json)
| change | controller | why |
|---|---|---|
| L1 scores all route candidates (no L2 top-2 shortlist) | hyb39_top99 | D2 (RESULTS_38 §5.15): the shortlist drops the good candidates in 176 of 364 decisive plans |
| gate spread threshold 1.0 instead of 0.6 | hyb39_sig10 | D2: the spread test blocks the oracle-best in 176 decisive plans (138 of them pass the error test) |
| grasp chosen per tool by repertoire capability | hyb39_gopt | H2: rich grasp bank G39 + optimized grasp (user request) |
| L1 / L2 retrained on all play + randomized multi-grasp play P39, L1 with fixture yaw | hyb39_m39 | H3: randomized training data; fixes the training/inference fixture-yaw mismatch |
| combination: every-candidate scoring + optimized grasp | hyb39_t99g | §5b combination of the two kept changes |
| sweep on hyb39_gopt: workspace-edge risk weight 3.0 (anchor and routes) | hyb39_go_edge3 | object pushed out of reach is the largest failure class |
| sweep on hyb39_gopt: routes considered every 5 ticks | hyb39_go_re5 | 21 of 37 failed face-change trials (hyb39_top99) never adopt a route |
| sweep on hyb39_gopt: route chunk cap 120 ticks | hyb39_go_ch120 | motivated by a misread count (RESULTS §5.1 correction): only 17 of 333 routes reached the cap |

Status of the changes (RESULTS_39 §5): hyb39_gopt kept (125 vs 109 / 180, p 0.007); hyb39_top99 116 (kept alone, but the combination hyb39_t99g 118 is below hyb39_gopt); hyb39_sig10 107, hyb39_m39 111 and the three sweeps on hyb39_gopt (123, 124, 125) not kept. **Frozen: ours39 = hyb39_gopt**, compared once on LOCKED39 with ours38b_s and ours36. Privileged diagnostic D3 (hyb39_gopt_orc, oracle route ranking on DEV39 face trials) is never eligible. Implementation notes: eval38 takes `n_top` (shortlist size, 99 = all), `sigma_max`, `margin`, `route_every`, `chunk` from the controller's `hybrid` block, `w_edge` from `planner` (routes) and `planner36` overrides for the anchor's MPC36 configuration (Phase 3.9 addition, default empty).

## 4. Domain randomization (src/opportunistic_play/phase39/dr39.py; identical ranges in play and test)
Per trial or play scene, from an independent hash stream: object density log-uniform 150–1,000 kg/m³ (mass = density × scaled hull volume), object friction U[0.35, 0.90], isotropic object scale U[0.85, 1.15] (per trial in FULL39; per context in P39), table friction U[0.40, 0.80], tool friction U[0.40, 0.90], fixture friction U[0.35, 0.90]; fixture footprint, offset, turn and height from the Phase 3.6 pools; grasp drawn from the tool's G39 bank. PhysX averages two materials' friction per contact pair.

## 5. Grasp bank and grasp optimization
- G39 (CATALOG_39.json): per core tool the four CATALOG_35 grasps plus up to eight geometric proposals (five affordance families: transverse / axial × handle / head, transverse mid), stratified over family × station × roll, with the mount check. 233 grasps.
- Capability (scripts/v39/graspcap39.py): for 12 training-object states per tool (randomized physics, no fixture / in-domain fixture), every grasp is placed on the same state; every candidate of the route pool is executed in the simulator from the saved state; capability = mean over states of clip((e0 − best measured error) / e0, 0, 1), infeasible start = 0. Chosen grasp = argmax (GRASP_OPT_39.json). Simulation is used here only to design the grasp choice, never inside an evaluated episode.

## 6. Data and models (P39 play, scripts/v39/play39.py; retraining scripts/v39/after_P39.sh)
- P39: Phase 3.8 arm F collector (coupled two-graph, fixture-leaning roots) on the 32 Phase 3.6 play contexts × 3 grasps each (93 contexts, 9,000 ticks each), per-context scale and per-scene randomized physics stored in index.json.
- l1_39: tick model (GeomWM31, 5 × 512, 5,000 steps) on all Phase 3.8 play + P39 with fixture yaw (--nfix 1). l2_39all_s0: macro model on all segments + P39 (Phase 3.8 recipe). Held-out contexts and their grasp variants stay held out.
