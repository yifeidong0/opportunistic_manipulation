# Phase 3.9 — Report: tuning the Phase 3.8 hybrid under randomized physics and many grasps

Status: results final (2026-11-14 11:58 CET): development results, sweeps and the untouched-test comparison (H4) are final; the ours36 development reference, final videos and the page are being completed. Numbers: RESULTS_39.md (every count with its denominator). Plan and freeze rules (written before the results they govern): PLAN_39.md §5b–§5e. Ledger: RUN_LOG_39.md.

## 0. Answer in two minutes
**Setting.** An xArm7 holds one of 20 everyday tools rigidly and must push, pivot or re-pose a free object on a table with no fixture or one fixture 2–10 mm tall. New in this phase: every trial draws the object's mass (0.01–3.2 kg), size (±15 %) and friction, the table, tool and fixture friction, and one of 233 grasps of its tool.

**What was tried (one change at a time, 180 development trials, paired).** Starting from the Phase 3.8 hybrid "ours38b" (109 / 180 successes):
- choosing each tool's grasp by simulated repertoire capability on training objects: **125 / 180 (+16, p 0.007)**;
- letting the tick model score every route candidate: 116 (+7, p 0.14);
- loosening the route gate: 107 (−2);
- retraining both models on randomized multi-grasp play: 111 (+2).

The best two changes together reach 118, below the grasp change alone. Three planner parameters swept on the grasp change (edge risk, route frequency, route length cap) give 123–125, no gain. The frozen controller **ours39** is therefore ours38b with the capability-optimized grasp (frozen 09:03, before any untouched-test record was read).

**Untouched test (LOCKED39, 341 trials, same starts, goals and randomized physics for all three controllers):**
- **ours39 250 / 341 (73.3 %)**, ours38b 231 (67.7 %), Phase 3.6 controller ours36 230 (67.4 %);
- **+5.6 pp over ours38b (34 / 15 trials won / lost, p 0.009) and +5.9 pp over ours36 (37 / 17, p 0.009)**, exact McNemar;
- the pre-registered bar (≥ +5 pp over both) is **met**. On starts valid under both controllers: +6.3 pp (p 0.004) and +7.0 pp (p 0.002).

**Main finding.** Under randomized physics, the grasp is the lever. A grasp chosen from a rich bank by simulated route-pool progress on training objects beats a randomly drawn grasp on the untouched set. The gain comes from yaw goals and reposition; face-change goals stay level (28 of 93 vs 25), and the gain is mostly on training-split tools (+16 of 169 vs +3 of 172 on test-split tools), partly because the drawn grasps of the test-split tools in LOCKED39 were closer to the chosen ones (RESULTS §6a). An exploratory check supports the mechanism: where the chosen grasp equals the drawn one, outcomes are identical; where the training-object capability gap is ≥ 0.20 (82 trials over both sets), the chosen grasp wins 21 and loses 2; gaps under 0.10 are a wash (23 / 16; RESULTS §6a). Model-side changes again do not convert better held-out prediction into more successes.

**Caveat that came in last.** The Phase 3.6 controller's development reference finished after the freeze. On the 180 development trials it scores 123, above ours38b (109, p 0.007) and level with ours39's configuration (125). So most of the development gain repaired a weakness of ours38b on those trials. On the untouched set ours36 and ours38b are level (230 vs 231) and ours39 is above both. The ours36-vs-ours38b gap moving by ≈ 8 pp between two draws of the same task cells shows how noisy single-seed comparisons of a few hundred trials are; the pre-registered seed-1 replication of the untouched test (PLAN §5h) is running.

## 1. Question, hypotheses and verdicts
Question: can the Phase 3.8 hybrid be made measurably better under randomized object, tool and fixture physics and many grasps, without discarding its modules?

| hypothesis (pre-registered threshold) | test | result (DEV39 = 180 development trials, LOCKED39 = 341 untouched) | verdict |
|---|---|---|---|
| H1 route ranking: face-change success +≥ 8 pp, no yaw / reposition loss > 2 pp | hyb39_top99 (tick model scores all candidates); hyb39_sig10 (gate spread 1.0) | top99 face 10 → 14 / 56 (+7.1 pp), overall +7; sig10 overall −2 | not met (narrowly); top99 kept alone, dropped in the combination |
| H2 grasp optimization: +≥ 5 pp over the drawn grasp | hyb39_gopt | 109 → 125 (+8.9 pp, p 0.007; valid-under-both 94 → 109 / 157, p 0.008) | **met on DEV39** |
| H3 randomized retraining: +≥ 3 pp | hyb39_m39 (l1_39, l2_39all_s0) | 109 → 111 (+1.1 pp, p 0.85) | not met |
| H4 overall: frozen ours39 +≥ 5 pp over ours38b and ours36 on LOCKED39 | LOCKED39 (341), seed 0 | 250 vs 231 (+5.6 pp, p 0.009) and vs 230 (+5.9 pp, p 0.009) | **met** |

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
- **Objects pushed out of reach.** This is the largest failure class besides timeouts: 21 / 180 for ours38b on DEV39, 12 with the optimized grasp, 11 with the retrained models. On LOCKED39 the reduction does not hold: 19 / 341 for ours39 vs 16 for ours38b and 21 for ours36; 16 of ours39's 19 are face-change goals. 13 of the 16 under hyb39_top99 occur in repose goals, mostly while the local planner acts. Losses are not associated with the randomized mass or friction.
- **Development baseline weaker than the old controller on DEV39.** ours36 123 vs ours38b 109 of 180 (p 0.007; RESULTS §5.4), but level on LOCKED39 (230 vs 231 of 341). The DEV39 ranking of variants was made against ours38b only; ours39's configuration is level with ours36 on DEV39 (125 vs 123).
- **Development noise.** Each single change flips 4–8 face-change trials in each direction. Differences under about ±8 of 180 are within that noise; only the grasp change reaches p < 0.01. The final controller is selected from 7 or more configurations on the same 180 trials, so its development gain is optimistic: +8.9 pp on DEV39 became +5.6 pp on LOCKED39, the only unbiased comparison. LOCKED39 is single-seed. In Phase 3.8 a controller's own count moved by at most 7 of 360 between two seeds, but a seed-0 gap of 12 of 360 between two controllers (p 0.021) vanished on seed 1. A second LOCKED39 seed is therefore the cheapest check of the +19 / 341 margin.
- **Combination not additive.** Every-candidate route scoring plus the optimized grasp (118) is below the grasp alone (125). The mechanism is not identified.
- **Model changes do not convert.** Better held-out prediction and fewer lost objects (retrained models) leave success unchanged, as in Phases 3.4–3.8.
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
1. The grasp gain holds on LOCKED39, so make grasp choice part of the method:
   - learn a capability predictor from tool geometry, so new tools need no simulator rollouts;
   - test grasp choice per task family and per fixture, instead of per tool.
2. Face-change goals: route ranking still matters. Ranking the same candidates by simulated outcome (D3, privileged) raises face-change successes from 15 to 22 of 56 (p 0.039), entirely in fixture scenes. So a learned route ranker trained on simulator-labelled candidate sets from randomized play states, which PLAN §4 prepared but did not run, is the next ranking experiment. Even the oracle fails 34 of 56 face trials (24 time out), so proposal coverage for tip-over moves also needs work.
3. Object loss in repose goals: a workspace-aware anchor objective (the edge-risk sweep tests the simplest version).

## 5. Status (14:01)
Results final: DEV39 variants and sweeps (RESULTS §5), D3 (§5.7), LOCKED39 H4 (§6). LOCKED39 is now *previously evaluated*; a new generalization claim needs a new untouched set. ours36 DEV39 reference final (§5.4). Videos assembled: mosaic and overview (ours39, LOCKED39), three-controller comparison (LOCKED39); rendering: failure gallery and learned-vs-oracle ranking. Running: seed-1 replication of LOCKED39 (PLAN §5h → RESULTS §6b; 240 / 341 trials at 14:01, PARTIAL: ours39 164, ours38b 157, ours36 158; complete ≈ 14:45 at the measured rate). Then the closing verdict on seed 1 and the page.
