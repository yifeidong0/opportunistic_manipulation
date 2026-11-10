# Phase 3.4 report — can a learned dynamics model choose the tool, the grasp and the fixture?

Updated 2026-11-10 08:37 CET. **Status: FINAL.** 2627 executed episodes: dev crossed matrix 640, test 1376 (192 tasks for the declared comparisons + post-hoc block-B arms + independent crossed subset), seed-1 replicate 192, transfer 74 + 79, confirmatory block C 266.
tables: RESULTS_34.md (generated) · **page: https://claude.ai/artifact/3MrrP7EXA7PizTfjxiG9Ta (v8, private until shared)** · videos: interesting_results/304 · log: RUN_LOG_34.md · resume: HANDOFF_34.md.

## 1. Question
A robot holds a tool with a physical (friction) grasp and must reorient, reposition or re-pose an object on a table, optionally helped by one
fixture. Phase 3.3's controller is fixed. Here the only decision is *which resources to use*: one of 4 tools, one of 2 grasps on that tool, and none
or one wall placed beside the object. Does choosing them per task with the learned world model W32 beat one configuration chosen in advance, and
which of the three choices matters?

## 2. Method in brief
**Setting.** Simulated xArm7 (ManiSkill3 / SAPIEN) holding one of four YCB tools by friction; the tool can slip and drop. Tasks on 8 objects
seen in the world model's training play: reposition (6–18 cm), yaw reorientation (≥ 60°), support-face change, and joint pose; success = within
30° / 3 cm (masked by goal type), held for 3 settled ticks, tool still held. Each episode = physical pick-up of the chosen grasp from a nest
(≤ 2 attempts) → carry to a ready pose → Phase 3.3 controller a1 for ≤ 600 actions.

**Configurations.** 4 tools (screwdriver, hammer, spatula, mug) × 2 grasps each (a = handle family, b = another family chosen by a screening rule
that uses no outcomes) × 3 fixture options (none; a wall 1 cm from the object on its +x side; on its −y side) = 24, minus walls that geometry
says would block the goal (decided before anything runs).

**World-model selector (ours).** For each candidate the selector builds the state the robot would be in after picking the tool: ready pose,
tool in the hand at the transform measured when the grasp was screened in Phase 3.2 (it matches the realized grasp within 2 mm / 2°, while the
*requested* transform is 3–33 mm off), object at rest, wall installed. It then runs the controller's own first decision on that imagined state,
rolls the chosen primitive (plus a release tail, plus a second imagined decision) forward with the learned model W32, and scores the predicted
goal error in tolerance units (30° or 3 cm = 1), its ensemble spread, the predicted tool slip, and the probability of keeping the tool through
pick-up (earlier-phase records) and through the primitive (predicted slip → drop probability, fitted on development episodes). The lowest score
wins. *Example (test task v34t_106_face, foam brick, turn onto another face; start error 4.78 tolerance units):* after two imagined controller decisions W32 predicts the spatula handle grasp :087 without a wall to end 0.60 units from the goal (score 1.46 after spread, slip and pick-up terms), the mug :037 without a wall 1.20 units (score 1.92), the mug with the −y wall 4.98 units (score 5.16, worst); the selector picks the spatula, while the universal configuration would have used the screwdriver mid grasp with the −y wall (both executed episodes succeeded).

**Baselines (same executor).** One universal configuration chosen on development outcomes; one per object; one per task type; the same chosen by
the world model's average score instead of outcomes; random; a geometry/screening selector (reach of the controller's proposals, grasp
stability, pick-up reliability, wall on the side the object must tip to); sequential tool → grasp → fixture search; and the eight nested arms
(fixed, tool only, grasp only, fixture only, and their combinations) that isolate which choice matters.

## 3. Results

**Bottom line.** Choosing the tool, grasp and wall per task with the world model did **not** beat one configuration chosen on development data: on 192 test tasks the world-model selector succeeded in **107/192 = 55.7 %**, the dev-chosen universal configuration in **109/192 = 56.8 %** (paired −1.0 pp [−7.8, +5.7], McNemar p 0.88), the geometry/screening selector in 106/192 = 55.2 % (WM − geometry +0.5 pp [−6.2, +7.3], p 1.0) and a random feasible configuration in 102/192 = 53.1 %. H1 and H2 are not supported (Holm-adjusted p 1.0 for both). The reason is measured, not guessed: on these tasks the configuration matters little and unpredictably — the task explains 57 % of the outcome variance, the configuration 3 %, and the per-task differences that look like "selection opportunity" in hindsight mostly do not repeat on a new seed. A post-hoc lead — the single configuration with the best *average* imagined score over the dev tasks (mug :037, no wall) beat the dev-outcome universal configuration on both test blocks (+10.4 pp on block B, p 0.052) — **did not confirm** on 96 new tasks (+4.2 pp [−5.2, +13.5], p 0.52), and its advantage came mostly from not installing the wall: the dev-outcome screwdriver configuration without its wall did as well (65.6 %).

**Test, primary comparison (blocks A + B, 192 tasks; end-to-end success over requested tasks, all 192 eligible).**

| selector | success | vs universal fixed |
|---|---|---|
| Universal fixed (dev-chosen: screwdriver mid grasp :014 + wall −y) | 109/192 = 56.8 % [49.7, 63.6] | — |
| WM selects tool + grasp + fixture (ours, frozen score J2+ar) | 107/192 = 55.7 % [48.7, 62.6] | −1.0 pp [−7.8, +5.7], 20 / 22 discordant, p 0.88 |
| Geometry / screening selector | 106/192 = 55.2 % [48.1, 62.1] | −1.6 pp [−6.8, +3.6], p 0.71 |
| Random feasible configuration | 102/192 = 53.1 % [46.1, 60.1] | −3.6 pp [−10.4, +3.1], p 0.37 |

**Which choice matters (block A, 96 tasks, every selector; exploratory).** World-model selection inside nested sets around the universal configuration: tool only −9.4 pp (p 0.09), grasp only −8.3 pp (p 0.02), fixture only **+4.2 pp** (p 0.34), tool + grasp −9.4 pp (p 0.04), tool + fixture +1.0, grasp + fixture −2.1, all three −1.0. Interactions (I_TG +8.3 pp [0.0, +16.7], I_TF +6.3, I_GF +2.1) only say that adding a second choice undoes part of the loss of a single one. Per-task tool and grasp choices by the model *hurt*; letting it remove the wall helped slightly. On the development matrix, walls lower success on the same task / tool / grasp by 9.5 pp (+x, 200 pairs, p 0.005) and 6.5 pp (−y, 184 pairs, p 0.08), mainly through tool drops (37 vs 6 and 30 vs 6; in the inspected clips the held tool strikes the wall and is knocked out of the grasp), while the object touches the wall in 50–70 % of wall episodes; only a few hard tasks show a wall-assisted success (fixtures mosaic).

**Specialisation (block A).** Object-specific fixed 50.0 % (−8.3 pp, p 0.08) and task-type-specific fixed 46.9 % (−11.5 pp, p 0.03) are *worse* than the universal configuration: 4 and 8 development tasks per choice select noise (the task-type choice for face changes is the unreliable spatula grasp :009, which then fails pick-up in 13 test episodes). The world-model-chosen universal configuration (mug handle grasp :037, no wall; chosen from the mean predicted score over dev tasks, no outcomes) reached 63/96 = 65.6 % (+7.3 pp [−1.0, +15.6], p 0.14) — a block-A observation re-tested on block B below.

**A lead that did not confirm: one configuration for all tasks.** The configuration with the best *average* imagined score over the 32 dev tasks (mug handle grasp :037, no wall — fixed at the freeze, no outcomes used) beat the configuration with the most dev successes (screwdriver :014 + wall −y) on block A (65.6 vs 58.3 %, +7.3 pp, p 0.14) and, declared as a follow-up before running it, on block B (63/96 = 65.6 % vs 53/96 = 55.2 %, +10.4 pp [+1.0, +19.8], 16/6 discordant, p 0.052). A confirmatory test on **96 new tasks (block C, declared before running)** did not confirm it: 61/96 = 63.5 % vs 57/96 = 59.4 %, **+4.2 pp [−5.2, +13.5], exact McNemar p 0.52**. The secondary arm explains the earlier gap: the dev-outcome screwdriver configuration *without* its wall reached 63/96 = 65.6 % (+6.2 pp vs with the wall, p 0.21), and mug vs screwdriver without a wall differ by −2.1 pp. The dev-outcome choice was hurt mainly by carrying a wall (a winner's-curse pick among 24 configurations on 32 single-seed tasks); the model's average prediction avoided the wall, but did not find a better tool.

**Development diagnostics (32 tasks × every admissible configuration = 640 episodes; seed-1 replicate of 192).**
* Hindsight oracle 87.5 %, best single configuration in hindsight 59.4 % (in-sample), average configuration 51.8 %; 4 tasks where nothing works. Reposition and yaw tasks succeed with nearly any configuration (85 % / 74 % average), face changes rarely (18 %), joint-pose goals 30 %.
* Outcome variance: task 57 %, configuration 3 %, both 60 %; the rest is interaction + randomness. Replicate: 86 % of (task, configuration) outcomes repeat (κ 0.71), but successes on tasks where only 1–2 of 8 configurations succeed repeat in 1 of 4 cases; an honest oracle (pick a configuration that worked on seed 0, run seed 1) reaches 41.7 % vs 45.8 % for the best fixed configuration — there is no exploitable per-task opportunity in this catalog.
* World-model ranking: within a task W32 predicts the controller's first-step progress moderately (Spearman 0.27 vs realized, 31 tasks; optimistic, 0.99 vs 0.55 tolerance units), but realized first-step progress barely relates to final success (ρ 0.17); the best declared score reached pair-weighted within-task AUC 0.58 on dev and **0.57 on test** (50 informative block-A tasks). Imagining 2–4 controller decisions ahead did not help (AUC 0.45–0.48, 7 informative dev tasks). W32's predicted tool slip does flag drops (AUC 0.66; mug and wall configurations) — the useful part of its imagination for selection.
* The imagined start state is accurate (screening grasp within 0–2 mm / 0–2° of the realized one; requested grasp 3–33 mm / 10–27° off), so the weak ranking is not a state mismatch.

**Independent crossed matrix on 24 test tasks (exploratory diagnostic; every admissible configuration, 472 cells).** Hindsight oracle 79.2 %, average configuration 32.5 %, 5 tasks unsolvable by any configuration; the universal fixed configuration, the per-task WM choice and the WM-average universal configuration all reach 45.8 % there, geometry and random 41.7 %. Over *all* configurations the frozen score ranks with within-task AUC 0.65 (pair-weighted 0.62, 19 informative tasks) — some signal, but not enough for its first choice to beat a good fixed configuration. Outcome variance on these harder tasks: task 40 %, configuration 5 %.

**Transfer (exploratory; objects outside W32 training).** First set, 22 tasks on Crayola crayons (an unseen family, previously evaluated in Phase 2.8) and three untouched second-held-out objects: universal fixed 17/22 = 77.3 %, WM 17/22 = 77.3 %, geometry 72.7 %, random 54.5 %. Extension declared at 08:15, 24 tasks on four previously evaluated first-test-set objects: fixed 16/24 = 66.7 %, WM 18/24 = 75.0 %, geometry 66.7 %, random 75.0 %. Pooled, 46 tasks on 8 objects: fixed 33/46 = 71.7 %, WM 35/46 = 76.1 % (+4.3 pp [−6.5, +15.2], p 0.69), geometry 69.6 %, random 65.2 %. The selector keeps working on unseen objects, and nothing here shows a benefit of selection there either.

**Compute.** World-model selection ≈ 21 s per configuration on a contended core (two imagined controller decisions with W32 rollouts of ≈ 24 proposals × 5 members), ≈ 7 min per task for ≈ 20 configurations; executing one episode ≈ 2.2 min. Fixed, lookup and random selectors cost nothing.

## 4. Failures and limits
* **Simulation only.** ManiSkill3 / SAPIEN with known object and tool geometry and simulator state measurements; no perception, no real robot. Walls are placed by the experimenter (external setup); the robot never fetches or moves them.
* **Task generalisation, not category transfer, for the main test.** All 8 main objects are in W32's training play; the 192 test tasks are new scenes. The transfer check uses 8 objects outside W32 training (one "unseen family", seven unseen instances of familiar Phase 2.8 categories; three of them untouched before), 46 tasks, primary selectors only — exploratory and small.
* **Small catalog.** 4 tools × 2 grasps × 3 fixture options; one wall recipe at two fixed sides. Many admissible alternatives (other grasps, wall heights, blocks, rails, placements chosen by the model) were not offered.
* **Single seed per (task, configuration).** Outcomes are partly random; the seed-1 replicate quantifies how much (repeatability section). The dev hindsight oracle (87.5 %) is optimistic for that reason.
* **Weak outer score by design limit, not by bug (checked).** The imagined start state is accurate (grasp within 2 mm / 2°, TCP within 2 mm), the imagined first decision has the same proposal type as the executed one (≈ 97 %), and W32 ranks first-step progress moderately (ρ ≈ 0.3), but first-step progress does not predict end-to-end success, and imagining 2–4 controller decisions ahead did not rank better (compounding model error). The frozen variant was the best of 13 on 27 informative dev tasks (pair-weighted AUC 0.58).
* **Fixed configurations chosen in-sample on 32 dev tasks** (the universal choice had 59 % dev success in-sample); object- and task-type-specific choices rest on only 4 and 8 dev tasks each.
* **Block B ran the primary selectors only** (declared before the test); the decomposition and specialisation tables use block A (96 tasks) and are exploratory.
* **Bug during the run (fixed, no effect on test):** the transfer scoring jobs first failed on a manifest lookup and were relaunched; nothing else was re-run.
* **Post-hoc chain, reported as such:** block-A observations (WM-average universal configuration, WM fixture-only arm) were re-tested on block B after the declared comparisons, then the stronger one once more on 96 new tasks (block C), where it did not confirm. The independent crossed subset (24 test tasks × every configuration) and the offline outcome-model AUCs are exploratory diagnostics run after the test outcomes were known.

## 5. Next (justified by the evidence)
1. **Make configuration matter before selecting it.** With this controller the configuration explains 3 % of the outcome; selection cannot add much until the controller can exploit tool and support geometry (face changes 18–21 %, joint face goals ≈ 12–38 %). The highest-value next step is controller-side: contact-closed tipping against a support, so that a wall becomes a pivot instead of a drop hazard.
2. **Predict episode outcomes, not first steps.** W32 ranks first-step progress (ρ ≈ 0.3) but that does not predict success, and longer imagined rollouts compound error; on the independent crossed test subset every ranker tried (frozen WM score, small logistic success models on dev outcomes with or without WM features) sits at within-task AUC 0.60–0.65. Train a success/failure (or time-to-goal) model on the 2,627 executed episodes of this phase, conditioned on the same imagined features, and evaluate it on held-out tasks with the same frozen protocol — the assignment's "empirical outcome-based selector", now with data.
3. **Retention-aware selection only.** The one robust world-model signal is predicted tool slip → drop (AUC 0.66–0.72): use it to veto risky (tool, grasp, wall) combinations rather than to rank all of them.
4. **Choose fixed configurations from more development tasks (or several seeds), and drop walls unless a task needs a pivot.** The confirmatory block C showed that the gap between the two universal choices was mostly the wall (no-wall screwdriver 65.6 % vs 59.4 % with the wall); a dev winner picked from 24 configurations on 32 single-seed tasks is a noisy choice.

## 6. Related work (closest)
* Fang et al., *Learning Task-Oriented Grasping for Tool Manipulation from Simulated Self-Supervision*, RSS 2018 — https://arxiv.org/abs/1806.09266. Learns which grasp on a tool succeeds for a task (sweeping, hammering) with a learned task-success model; grasp only, outcome model, no fixture choice. Here the selector uses a stepwise dynamics model and chooses tool, grasp and fixture jointly.
* Xie et al., *Improvisation through Physical Understanding: Using Novel Objects as Tools with Visual Foresight*, RSS 2019 — https://arxiv.org/abs/1904.05538. A visual dynamics model plus sampling-based planning decides whether and how to use an object as a tool; tool use is chosen inside the action plan from pixels. Here the resource choice is an explicit outer decision with physical acquisition and a fixed inner controller.
* Qin et al., *KETO: Learning Keypoint Representations for Tool Manipulation*, ICRA 2020 — https://arxiv.org/abs/1910.11977. Grasp / function / effect keypoints predicted from point clouds; self-supervised in simulation.
* Liu et al., *Learning to Design and Use Tools for Robotic Manipulation*, CoRL 2023 — https://arxiv.org/abs/2311.00754. Task-conditioned tool *design* with a design-conditioned controller; here tools are fixed objects and the choice is among them, their grasps and a support.
* Chavan-Dafle et al., *Extrinsic Dexterity: In-Hand Manipulation with External Forces*, ICRA 2014 (doi 10.1109/ICRA.2014.6907062); Zhou & Held, *Learning to Grasp the Ungraspable with Emergent Extrinsic Dexterity*, CoRL 2022 — https://arxiv.org/abs/2211.01500. Use of environment contacts (a wall) for manipulation; here a wall is a selectable resource placed before the episode.

## 7. Reproduction
Records: `results/phase_3_4/eval/<set>/physical/<task>__<tool>-<grasp>-<fixture>.json`; scores `results/phase_3_4/scores/r<rep>/`; selections
`results/phase_3_4/selections_main.json` (freeze snapshot `docs/cross_effector_wm_3_4/SELECTIONS_FREEZE_34.json`); tables
`python3 scripts/v34/analyze34.py --xfer xfer`; resume commands in HANDOFF_34.md; commits from 81f9d6b (setup) to the final one in RUN_LOG_34.md.
