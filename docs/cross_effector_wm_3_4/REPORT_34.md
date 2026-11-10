# Phase 3.4 report — can a learned dynamics model choose the tool, the grasp and the fixture?

Updated 2026-11-10 02:12 CET. **Status: RUNNING — dev complete and frozen (02:07); test running; no test result read yet.** Start 23:07, deadline 2026-11-10 11:07. Plan: PLAN_34.md · method: METHOD_34.md ·
tables: RESULTS_34.md (generated) · log: RUN_LOG_34.md · resume: HANDOFF_34.md.

## 1. Question
A robot holds a tool with a physical (friction) grasp and must reorient, reposition or re-pose an object on a table, optionally helped by one
fixture. Phase 3.3's controller is fixed. Here the only decision is *which resources to use*: one of 4 tools, one of 2 grasps on that tool, and none
or one wall placed beside the object. Does choosing them per task with the learned world model W32 beat one configuration chosen in advance, and
which of the three choices matters?

## 2. Method in brief
See METHOD_34.md. The selector imagines, with W32, the controller's first decision for each candidate configuration from the state the robot would be
in after picking the tool (screening grasp transform, ready pose, object at rest, wall installed) and scores the predicted end state after release in
tolerance units; an acquisition reliability prior per grasp (earlier-phase records) discounts unreliable grasps. The configuration with the lowest
score is then physically acquired and executed by the unchanged controller.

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
