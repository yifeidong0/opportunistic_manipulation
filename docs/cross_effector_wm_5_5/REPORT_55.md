# Phase 5.5 report: teacher-bootstrapped Diffusion Policy versus teacher-bootstrapped dynamics MPC

Status: FINAL (2026-11-26 07:27 CET). Primary: sealed Test55 common prefix (48 roots × 3 tasks, 144 trials per arm, all seven arms). Secondary: all 96 roots for the five learner arms (288 trials each). Every number is copied from RESULTS_55.md and the analysis files it names. Results page: https://claude.ai/artifact/BFKv7fqcHM6dP25ycryUbL.

## 0. Answers to the four questions (PLAN_55 §13)

**1. How much did T1 improve over T0, on which tasks, and at what cost?** The improved teacher T1 — the Phase 5.4 one-step simulator selector plus calibrated multi-scale refinement candidates, a tolerance-aware selection cost and up to 24 decisions (tick caps unchanged) — solved 124 of 144 sealed Test55 trials against 116 for T0 under the same 24-decision protocol (9 vs 1 discordant, p = 0.021). The gain is concentrated in repose (33 vs 28 of 48). On the development panel the original-protocol T0 solved repose in 8 of 24 against T1's 16 of 24, and the extra decisions alone accounted for little of that (11 of 24). Cost: about 192 s of simulator wall time per sealed trial for T1 (T0ext 212 s); during development T1 took about twice T0's original-protocol time.

**2. Did the Diffusion Policy learn the task and recover autonomously? What did recovery data and policy DAgger add?** It learned part of the task. A state-based, goal-conditioned Diffusion Policy that outputs native end-effector commands (16-step chunks, 2 executed) solved 49 of 144 sealed trials with recovery data (Diffusion Policy SR), level with the Phase 5.4 learned MPC (Full54, 50/144; 27 vs 28 discordant). It needed a fitting repair before it could reproduce even its training trajectories (D15, D19), and it uses its goal. A Gaussian-mixture BC control on the same data solved 4 of 72 development trials, so action diffusion carries this route. Recovery suffixes, at a matched window count, did not change ordinary-start success on Dev55 (26 vs 28 of 72) but changed recovery from disturbed states: 6 of 19 versus 1 of 19 without them (T0 continuing from the same states: 11/19; p = 0.125). One policy-DAgger round (74 teacher-labelled continuations from 90 learner rollouts) did not add success (47/144 sealed) and raised physical losses from 5 to 41 of 144.

**3. Did the improved world model lower critical-mode and refinement error, improve same-root ranking and loss calibration, and close the Full54 control gap?** It improved ranking and flip detection, not refinement accuracy, and closed 39 % of the control gap. Teacher-collected data alone (B-newdata, Full54 recipe) did not improve closed-loop control (Dev55 19 vs 23 of 72 at matched limits). The combined model — mixture decoder over settled outcomes, small-motion precision weight and same-root goal-cost ranking loss, on teacher-collected data — solved 79 of 144 sealed trials against Full54's 50: +20.1 pp (41 vs 12 discordant, p < 0.001; root bootstrap [+10.4, +29.2]). Offline, on 943 held-out development decisions, it chose a candidate within 5 cost units of the best in 60 % of decisions (Full54 55 %; median regret 2.8 vs 3.9) and raised face-change recall from 0.2 % to 30.5 % (precision 42 %). Loss calibration was unchanged (Brier 0.019 for both). On refinement-scale candidates every model, including the new ones, was worse than predicting no motion (B-combined median 8.5° / 1.8 cm vs no-motion 3.4° / 0.8 cm). One dynamics-aggregation round (B-final) did not add success (77 vs 79 of 144). Gap closure relative to T1: (79 − 50) / (124 − 50) = 0.39; the learner reached 64 % of the teacher's success, below the 80 % intermediate target.

**4. Which route gives the strongest verified result, and what single bottleneck should be tested next?** The dynamics route: B-combined MPC beat the Diffusion Policy by 20.8 pp on the sealed prefix (48 vs 18 discordant, p < 0.001) with a quarter of its simulated time per trial (359 vs 828 ticks) and about 35 s versus 90 s of wall time. Both remain far below the teacher (B-combined vs T1 −31.3 pp, 79 vs 124 of 144; the gap is widest in repose, 10 vs 33 of 48). The single unresolved bottleneck is **predicting and executing support-face changes followed by precise placement**: the learned model recalls 30 % of true face changes, and on small refinements it is less accurate than assuming no motion. The next experiment (Section 7) should test whether a face-change-specific outcome model and a residual refinement head, trained on matched teacher candidate groups, raise repose success without increasing physical losses.

## 1. Setup

See METHOD_55.md. An xArm7 holds a screwdriver rigidly; a 1.02 kg wooden block lies on a table with a 10 mm rail and a finite edge. Three tasks with the Phase 5.4 goals and success rule: reorientation (yaw or a 90° face change), reposition (5–15 cm), repose (face change or yaw, plus position). Success: rotation within 15° and position within 3 cm where scored, held for 30 ticks, without physical loss. All learned controllers observe only the current measured state and a short history; the teachers additionally simulate candidate futures (privileged).

Panels (results/phase_5_5/registry/panels55.json): training roots 1000–1999, Smoke55 (8 roots × 3 tasks), Dev55 (24 × 3, development and selection), RecoveryDev55 (19 disturbed states), Test55 (96 × 3, sealed; predeclared 48-root common prefix, DECISIONS D20). Frozen models and code hashes: results/phase_5_5/registry/frozen55.json.

## 2. What was collected

| Source | Trials | Successful | Simulator wall time (worker-hours) |
|---|---|---|---|
| T0 teacher, training roots 1000–1079 (stopped early, D17) | 171 | 139 | 3.5 |
| T1 recovery trials (labeled sub-optimal action, then teacher), roots 1200–1239 | 85 | 70 | 3.0 |
| Policy-DAgger learner rollouts (Diffusion Policy S, roots 1300–1329) | 90 | 27 | 1.4 |
| T1 labels from learner states (DAgger round 1) | 120 | 74 | 3.1 |
| Learned-MPC aggregation rollouts (B-newdata, roots 1400–1411, all candidates simulated) | 36 | 15 | 2.2 |

Counterfactual stores: every candidate simulated at every T0 decision was stored (9 944 branch episodes in the three T0 branch stores), plus the aggregation stores (B-final trained on 15 928 episodes in total).

## 3. Route A: goal-conditioned Diffusion Policy

Interface: Gate 0 showed that logged native commands replay exactly from a restored state. A tiny fit to 12 trajectories reproduced 0 → 2 → 6 of 12 training episodes in closed loop as optimisation improved (training-window error 0.071 → 0.0064 → 0.0017), so early failure was an optimisation problem. Held-out action error stopped improving after about 6 000 steps while closed-loop success kept improving; checkpoints were therefore chosen in closed loop. Swapping the goal changes the sampled commands 26 times more than resampling the noise.

On the sealed prefix the SR policy's dominant failures were the wrong final support face (34 of 95 failures) and precision misses (28). The DAgger policy failed mostly by physical loss (41).

## 4. Route B: teacher-bootstrapped dynamics for MPC

Three findings. (1) Teacher-collected data alone changed offline flip detection but not control. (2) The combined objective — multimodal settled-end prediction, precision weighting and goal-cost ranking on same-root candidate groups — produced the large sealed gain (+20.1 pp over Full54). Single-component ablations were not completed (the mixture-only model was dropped for GPU time, D28), so the gain cannot be attributed to one component. (3) The decision limit interacts with model risk: 24 decisions helped B-newdata and B-combined (B-combined 34 vs 26 of 72 on Dev55; 8 vs 0 discordant) but made Full54 worse; the protocol was therefore chosen per model on Dev55 (D24, D27, D29).

## 5. Sealed Test55 comparison (primary panel)

| Arm | Reorientation | Reposition | Repose | Total | Physical losses |
|---|---|---|---|---|---|
| T1 teacher (privileged) | 43/48 | 48/48 | 33/48 | 124/144 | 1 |
| T0, 24 decisions (privileged) | 42/48 | 46/48 | 28/48 | 116/144 | 2 |
| Full54 MPC, 5.4 limits | 22/48 | 22/48 | 6/48 | 50/144 | 12 |
| B-combined MPC, 24 dec. | 32/48 | 37/48 | 10/48 | 79/144 | 17 |
| B-final MPC, 24 dec. | 32/48 | 35/48 | 10/48 | 77/144 | 18 |
| Diffusion Policy SR | 24/48 | 22/48 | 3/48 | 49/144 | 5 |
| Diffusion Policy DA | 17/48 | 26/48 | 4/48 | 47/144 | 41 |

Paired tests, failure classes and gap closure: RESULTS_55.md, "Sealed comparison".

Secondary panel, all 96 roots, learners only (288 trials each): Full54 93, B-combined 155 (+21.5 pp over Full54; 88 vs 26 discordant), B-final 153, Diffusion Policy SR 102 (+3.1 pp over Full54, p = 0.43), Diffusion Policy DA 93 (79 physical losses). Every primary conclusion holds on the full panel.

## 6. Limitations

- One object, one tool, one grasp and fixed physics: no claim about other objects, tools or perception.
- The sealed result covers the predeclared 48-root prefix (half of Test55); teacher arms were stopped there for time.
- Decision protocols differ by arm, as chosen on Dev55; the B-combined vs Full54 gain is therefore a comparison of each model under its own better protocol, not under one common protocol.
- Policy rollouts run uninterrupted; MPC arms restore the simulator state at each decision (Gate 0: median 2.3 mm / 0.4° difference per primitive, with a contact-sensitive tail). Policy arms use a common workspace reflex (D18).
- The DAgger round used states visited by the success-only policy rather than the recovery policy it extended (D26), and only one round was run for each route; Route B's aggregation states came from B-newdata's MPC (D25).
- T1 reorientation and reposition on Dev55 were completed only partially (7/7 and 11/11); the sealed panel measures T1 on all tasks.
- GPU heat (89 °C, down to 210 MHz) limited training time and forced schedule changes (D16, D21, D28); single-component Route B ablations were not run.

## 7. Next experiment

Hypothesis: the remaining learner–teacher gap is dominated by support-face changes and post-change precision, and a dynamics model can close part of it if it is trained to predict face-change outcomes and small refinement displacements as separate, explicitly calibrated targets. Test: on the existing T0/T1 same-root candidate groups, add (a) a face-change classifier head with landing-face and landing-pose regression conditioned on the predicted face, and (b) a residual refinement head whose target is displacement relative to no motion; keep the B-combined ranking objective and the 24-decision protocol. Primary metric: Dev55 repose success (currently 5–6 of 24 for learners, 16 of 24 for T1), with offline face-change recall and refinement error against the no-motion baseline as gates, and physical losses as a guard. Run the single-component ablations missing tonight (mixture only, precision only, ranking only) on the same data before attributing the gain.
