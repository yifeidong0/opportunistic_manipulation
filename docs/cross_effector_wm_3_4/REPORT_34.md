# Phase 3.4 report — can a learned dynamics model choose the tool, the grasp and the fixture?

Updated 2026-11-10 02:52 CET. **Status: RUNNING — dev complete and frozen (02:07); test running (253 / ≈ 960 episodes); no test result read yet.** Start 23:07, deadline 2026-11-10 11:07. Plan: PLAN_34.md · method: METHOD_34.md ·
tables: RESULTS_34.md (generated) · log: RUN_LOG_34.md · resume: HANDOFF_34.md.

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
wins. *Example:* for a joint-pose task on the wood block, the hammer mid-grasp with no wall might be predicted to end 2.1 tolerance units from the
goal with 4 % drop risk, the mug with a wall 1.6 units with 25 % drop risk; the expected-error mixture then prefers the hammer.

**Baselines (same executor).** One universal configuration chosen on development outcomes; one per object; one per task type; the same chosen by
the world model's average score instead of outcomes; random; a geometry/screening selector (reach of the controller's proposals, grasp
stability, pick-up reliability, wall on the side the object must tip to); sequential tool → grasp → fixture search; and the eight nested arms
(fixed, tool only, grasp only, fixture only, and their combinations) that isolate which choice matters.

## 3. Results
**Development crossed matrix (complete: 32 tasks × every admissible configuration = 640 episodes; RESULTS_34.md).**
* **Opportunity vs ceiling.** Hindsight oracle (some configuration succeeds, same single-seed runs; optimistic) 87.5 %; best single configuration in hindsight (screwdriver mid grasp :014 + wall −y) 59.4 % (in-sample); average configuration 51.8 %; 4 tasks where no configuration succeeds. Reposition (85 % average configuration) and yaw (74 %) are mostly solved by any configuration; face changes (18 %) and joint-pose goals (30 %) are where configurations differ and where the ceiling lies.
* **Walls.** Paired on the same task, tool and grasp: wall +x -9.5 pp (200 pairs, p 0.01), wall −y -6.5 pp (184 pairs, p 0.08); walls mostly add tool drops.
* **World-model ranking is weak.** W32 predicts the first primitive's progress moderately (within-task Spearman 0.27 vs realized; optimistic 0.99 vs 0.55 tolerance units), but first-step progress does not predict end-to-end success (ρ 0.17); imagining 2–4 controller decisions ahead ranks *worse* (compounding error). Its predicted tool slip does flag drops (AUC 0.66–0.72). Best declared outer score J2+ar: pair-weighted within-task AUC 0.58 (27 informative tasks); frozen for test.

**Test (192 tasks):** running.

## 4. Failures and limits
Pending.

## 5. Next
Pending.

## 6. Related work (closest)
* Fang et al., *Learning Task-Oriented Grasping for Tool Manipulation from Simulated Self-Supervision*, RSS 2018 — https://arxiv.org/abs/1806.09266. Learns which grasp on a tool succeeds for a task (sweeping, hammering) with a learned task-success model; grasp only, outcome model, no fixture choice. Here the selector uses a stepwise dynamics model and chooses tool, grasp and fixture jointly.
* Xie et al., *Improvisation through Physical Understanding: Using Novel Objects as Tools with Visual Foresight*, RSS 2019 — https://arxiv.org/abs/1904.05538. A visual dynamics model plus sampling-based planning decides whether and how to use an object as a tool; tool use is chosen inside the action plan from pixels. Here the resource choice is an explicit outer decision with physical acquisition and a fixed inner controller.
* Qin et al., *KETO: Learning Keypoint Representations for Tool Manipulation*, ICRA 2020 — https://arxiv.org/abs/1910.11977. Grasp / function / effect keypoints predicted from point clouds; self-supervised in simulation.
* Liu et al., *Learning to Design and Use Tools for Robotic Manipulation*, CoRL 2023 — https://arxiv.org/abs/2311.00754. Task-conditioned tool *design* with a design-conditioned controller; here tools are fixed objects and the choice is among them, their grasps and a support.
* Chavan-Dafle et al., *Extrinsic Dexterity: In-Hand Manipulation with External Forces*, ICRA 2014 (doi 10.1109/ICRA.2014.6907062); Zhou & Held, *Learning to Grasp the Ungraspable with Emergent Extrinsic Dexterity*, CoRL 2022 — https://arxiv.org/abs/2211.01500. Use of environment contacts (a wall) for manipulation; here a wall is a selectable resource placed before the episode.

## 7. Reproduction
Records: `results/phase_3_4/eval/<set>/physical/<task>__<tool>-<grasp>-<fixture>.json`; scores `results/phase_3_4/scores/r<rep>/`; selections
`results/phase_3_4/selections_main.json` (freeze snapshot `docs/cross_effector_wm_3_4/SELECTIONS_FREEZE_34.json`); tables
`python3 scripts/v34/analyze34.py`; resume commands in HANDOFF_34.md; commits from 81f9d6b (setup) to the final one in RUN_LOG_34.md.
