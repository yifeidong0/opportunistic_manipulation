# Phase 3.9 — Report: tuning the Phase 3.8 hybrid under randomized physics and many grasps

Status: closed (2026-11-14 14:49 CET). All results final: development variants and sweeps, the untouched-test comparison (H4, seed 0) and its pre-registered seed-1 replication. Numbers: RESULTS_39.md (every count with its denominator). Plan and freeze rules (written before the results they govern): PLAN_39.md §5b–§5h. Ledger: RUN_LOG_39.md.

## 0. Answer in two minutes
**Setting.** An xArm7 holds one of 20 everyday tools rigidly and must push, pivot or re-pose a free object on a table with no fixture or one fixture 2–10 mm tall. New in this phase: every trial draws the object's mass (0.01–3.2 kg), size (±15 %) and friction, the table, tool and fixture friction, and one of 233 grasps of its tool.

**What was tried (one change at a time, 180 development trials, paired).** Starting from the Phase 3.8 hybrid "ours38b" (109 / 180 successes):
- choosing each tool's grasp by simulated repertoire capability on training objects: **125 / 180 (+16, p 0.007)**;
- letting the tick model score every route candidate: 116 (+7, p 0.14);
- loosening the route gate: 107 (−2);
- retraining both models on randomized multi-grasp play: 111 (+2).

The best two changes together reach 118, below the grasp change alone. Three planner parameters swept on the grasp change (edge risk, route frequency, route length cap) give 123–125, no gain. The frozen controller **ours39** is therefore ours38b with the capability-optimized grasp (frozen 09:03, before any untouched-test record was read).

**Untouched test (LOCKED39, 341 trials, same starts, goals and randomized physics for all three controllers), seed 0:**
- **ours39 250 / 341 (73.3 %)**, ours38b 231 (67.7 %), Phase 3.6 controller ours36 230 (67.4 %);
- **+5.6 pp over ours38b (34 / 15 trials won / lost, p 0.009) and +5.9 pp over ours36 (37 / 17, p 0.009)**, exact McNemar;
- the pre-registered bar (≥ +5 pp over both) is **met on seed 0**. On starts valid under both controllers: +6.3 pp (p 0.004) and +7.0 pp (p 0.002).
- **The pre-registered replication with a second seed (same trials, new controller and simulator random streams) shrinks the margin:** seed 1 gives ours39 237, ours38b 231, ours36 232 (+1.8 and +1.5 pp, n.s.). Over both seeds ours39 gains **+3.7 pp over each baseline** (487 vs 462 and 462 of 682 trial–seed pairs; p 0.013 and 0.020; trial-clustered p 0.031 and 0.034). The replication bar (two-seed gain ≥ +5 pp) is **not met**, so the seed-0 margin did not replicate; a smaller gain of about +4 pp is supported.

**Main finding.** Under randomized physics, the grasp is the only lever that helped. A grasp chosen from a rich bank by simulated route-pool progress on training objects beats a randomly drawn grasp on the untouched set by about 4 pp over two seeds. On both seeds the gain is in reposition goals (two seeds: 234 vs 221 and 218 of 240) and on training-split tools (258 vs 235 and 238 of 338); face-change goals stay level (50 vs 49 and 46 of 186), the seed-0 yaw-goal gain did not recur, and test-split tools show no gain on either seed (229 vs 227 and 224 of 344), partly because their drawn grasps in LOCKED39 were closer to the chosen ones (RESULTS §6a). An exploratory check supports the mechanism: where the chosen grasp equals the drawn one, outcomes are identical; where the training-object capability gap is ≥ 0.20 (82 trials over DEV39 and LOCKED39 seed 0), the chosen grasp wins 21 and loses 2; gaps under 0.10 are a wash (23 / 16; RESULTS §6a). On seed 1 the gap still correlates with the outcome change (ρ +0.16, p 0.004), with a weaker top bin (11 / 4; RESULTS §6b). Model-side changes again do not convert better held-out prediction into more successes.

**Caveats that came in last.** (1) The Phase 3.6 controller's development reference finished after the freeze. On the 180 development trials it scores 123, above ours38b (109, p 0.007) and level with ours39's configuration (125). So most of the development gain repaired a weakness of ours38b on those trials. On the untouched set ours36 and ours38b are level on both seeds (230 / 232 vs 231 / 231) and ours39 is above both on both seeds (significantly only on seed 0 and over the two seeds together). (2) Single-seed comparisons of a few hundred trials are noisy: between the two seeds 40–46 of 341 trials change outcome per controller, and ours39's own count moved from 250 to 237 while the baselines did not move. Claims from this phase should use the two-seed numbers.

## 1. Question, hypotheses and verdicts
Question: can the Phase 3.8 hybrid be made measurably better under randomized object, tool and fixture physics and many grasps, without discarding its modules?

| hypothesis (pre-registered threshold) | test | result (DEV39 = 180 development trials, LOCKED39 = 341 untouched) | verdict |
|---|---|---|---|
| H1 route ranking: face-change success +≥ 8 pp, no yaw / reposition loss > 2 pp | hyb39_top99 (tick model scores all candidates); hyb39_sig10 (gate spread 1.0) | top99 face 10 → 14 / 56 (+7.1 pp), overall +7; sig10 overall −2 | not met (narrowly); top99 kept alone, dropped in the combination |
| H2 grasp optimization: +≥ 5 pp over the drawn grasp | hyb39_gopt | 109 → 125 (+8.9 pp, p 0.007; valid-under-both 94 → 109 / 157, p 0.008) | **met on DEV39** |
| H3 randomized retraining: +≥ 3 pp | hyb39_m39 (l1_39, l2_39all_s0) | 109 → 111 (+1.1 pp, p 0.85) | not met |
| H4 overall: frozen ours39 +≥ 5 pp over ours38b and ours36 on LOCKED39 | LOCKED39 (341), seed 0; replication seed 1 (PLAN §5h: two-seed gain ≥ +5 pp and seed-1 gain > 0) | seed 0: 250 vs 231 (+5.6 pp, p 0.009) and vs 230 (+5.9 pp, p 0.009); seed 1: 237 vs 231 / 232; two seeds: +3.7 pp over each (p 0.013 / 0.020) | **met on seed 0; replication not met** (gain positive on both seeds, ≈ +4 pp) |

## 2. What Phase 3.9 did, in plain language
1. **Physics randomization in training and testing.** Each play scene and each benchmark trial draws its own physics from declared ranges (PLAN §2): object density 150–1,000 kg/m³, object scale 0.85–1.15, object friction 0.35–0.90, table 0.40–0.80, tool 0.40–0.90, fixture 0.35–0.90. The controller is never told these values; it plans with the nominal object of the same shape. An audit at the start of the phase found that every earlier phase had used 300 kg/m³ for every object and tool, and no friction variation at all.
2. **A rich grasp bank.** For each of the 20 tools, the grasp generator proposed up to 8 new grasps beyond the 4 earlier ones. They are stratified over five affordance families (tool across the gripper at handle, mid-shaft or head; tool pointing down at handle or head), station along the tool and roll. All pass the same geometric and mount checks. Total: 233 grasps. The tool cannot slip; the grasp is a fixed transform.
3. **Grasp choice by repertoire capability.** For each tool, every bank grasp is placed in the same 12 training-object states (random physics, with and without fixtures). Every contact route the planner could propose is executed in the simulator from each state, and the grasp's capability is the mean best achievable goal progress. The chosen grasp is the most capable one.
   - Running example: the knife. The chosen grasp is the transverse handle grasp g0 (capability 0.43). An axial (pointing-down) grasp scores 0.15–0.16, and the transverse mid-shaft grasp h4 drawn in one development trial scores 0.33. In that trial, a repose with a face change next to a 5 mm step, ours38b with h4 fails and the same controller with g0 succeeds (video cmp39_gopt, first row).
   - Over all tools, transverse grasps score 0.32–0.34 on average and axial ones 0.23.
   - This uses the simulator at design time, before any test episode and on training objects only. It is an offline design step, not online privileged information.
4. **Randomized multi-grasp play and retraining.** The Phase 3.8 fixture-leaning collector played 93 contexts (32 tool–object–fixture contexts × 3 grasps) for 879k ticks under randomized physics. Collection rates matched nominal physics. The tick model (with the fixture-yaw input fixed) and the macro model were retrained on all play. The macro model predicts held-out contexts better than the deployed Phase 3.8 model (face-change rotation error 68.9 vs 72.9°), but no better than the Phase 3.8 model trained on all earlier play.
5. **One change at a time, then a frozen combination.** Each change was compared with ours38b on the same 180 development trials: same starts, goals, physics and drawn grasps. A change was kept by a rule written before its result (≥ +4 / 180, no task type losing > 5 pp). The combination of kept changes was run once and kept only if not worse than the best single change. The frozen controller is then run once on the 341 untouched trials together with ours38b and the Phase 3.6 controller.

## 3. Failures and limits
- **Face-change goals stay hard.** Under the best variants, 10–15 of 56 development trials succeed; on LOCKED39 ours39 solves 28 of 93 (ours38b 25, ours36 25). With hyb39_top99, 21 of 37 failed face trials never adopt a contact route, and 26 time out. The local planner alone rarely tips the object, and the route gate rarely opens.
- **Objects pushed out of reach.** This is the largest failure class besides timeouts: 21 / 180 for ours38b on DEV39, 12 with the optimized grasp, 11 with the retrained models. On LOCKED39 the reduction does not hold: over both seeds ours39 loses 45 objects of 682, ours38b 33 and ours36 43 (seed 0: 19 / 16 / 21; seed 1: 26 / 17 / 22), mostly in face-change goals; ours39 trades timeouts (146 vs 184) for lost objects. 13 of the 16 under hyb39_top99 occur in repose goals, mostly while the local planner acts. Losses are not associated with the randomized mass or friction.
- **Development baseline weaker than the old controller on DEV39.** ours36 123 vs ours38b 109 of 180 (p 0.007; RESULTS §5.4), but level on LOCKED39 (230 vs 231 of 341). The DEV39 ranking of variants was made against ours38b only; ours39's configuration is level with ours36 on DEV39 (125 vs 123).
- **Development noise.** Each single change flips 4–8 face-change trials in each direction. Differences under about ±8 of 180 are within that noise; only the grasp change reaches p < 0.01. The final controller is selected from 7 or more configurations on the same 180 trials, so its development gain is optimistic: +8.9 pp on DEV39 became +5.6 pp on LOCKED39, the only unbiased comparison. In Phase 3.8 a seed-0 gap of 12 of 360 between two controllers (p 0.021) vanished on seed 1. Here the seed-1 replication of LOCKED39 kept the direction but shrank the margin from +19 / +20 to +6 / +5 of 341 (two seeds: +3.7 pp). DEV39 is single-seed.
- **Combination not additive.** Every-candidate route scoring plus the optimized grasp (118) is below the grasp alone (125). The mechanism is not identified.
- **Model changes do not convert.** Better held-out prediction and fewer lost objects (retrained models) leave success unchanged, as in Phases 3.4–3.8.
- **Object geometry (erratum, found after closing; RESULTS §7).** Every target object collided as one convex hull (all phases since 2026-10-29), and the Phase 3.9 videos draw that hull in flat orange instead of the textured object. 12 of the 36 objects are strongly concave (their convex pieces fill < 75 % of the hull; 181 of 521 trials). All numbers in this report are for hull objects. Fixed for future runs (convex decomposition, textured renders). A 180-trial development (DEV39) re-run with the corrected geometry gives the same totals (ours39's configuration 123 vs 125 under the hull; ours38b 111 vs 109) and keeps the grasp gain (123 vs 111, 19 / 7 wins / losses, p 0.029; under the hull 125 vs 109, p 0.007). The geometry changes 12–16 % of single outcomes, as often as re-running with another seed, with no net direction. LOCKED39 was not re-run with the corrected geometry, and models and planner were built under hull physics (RESULTS §7).
- **Scope.**
  - Rigid grasp: no slip, no regrasp.
  - Planners see the nominal physics.
  - Full object, tool and fixture state, no vision.
  - Single seed on DEV39.
  - 0 or 1 fixture; the thin-upright rule removed 19 of 540 drawn goals.
  - Object and tool assets were used in earlier phases (no unseen-category claim). Starts, goals, physics and most grasps are new.
- **Ranking gap (D3, privileged).** With oracle route ranking, face-change successes are 22 vs 15 of 56. The learned ranking rejects fixture-assisted face changes that would work.
- **Physics probe.** 8 trials under light, nominal and heavy physics give 5 / 5 / 4 successes. This is a qualitative check, not a sensitivity estimate.

## 4. Next steps
1. The grasp gain is positive on both LOCKED39 seeds (≈ +4 pp, carried by reposition goals and training-split tools), so keep grasp choice in the method and make it general:
   - learn a capability predictor from tool geometry, so new tools need no simulator rollouts;
   - test grasp choice per task family and per fixture, instead of per tool.
2. Face-change goals: route ranking still matters. Ranking the same candidates by simulated outcome (D3, privileged) raises face-change successes from 15 to 22 of 56 (p 0.039), entirely in fixture scenes. So a learned route ranker trained on simulator-labelled candidate sets from randomized play states, which PLAN §4 prepared but did not run, is the next ranking experiment. Even the oracle fails 34 of 56 face trials (24 time out), so proposal coverage for tip-over moves also needs work.
3. Object loss in repose goals: a workspace-aware anchor objective (the edge-risk sweep tests the simplest version).

## 5. Status — closed (14:49)
All results are final: DEV39 variants and sweeps (RESULTS §5), D3 (§5.7), LOCKED39 H4 on seed 0 (§6), the exploratory capability-gap analysis (§6a) and the pre-registered seed-1 replication (§6b). LOCKED39 is now *previously evaluated* (two seeds); a new generalization claim needs a new untouched set. Videos: mosaic and overview (ours39, LOCKED39), three-controller comparison (LOCKED39), failure gallery, learned-vs-oracle ranking (D3), and the development comparisons. Page and video copies: HANDOFF_39.md, interesting_results/309.
