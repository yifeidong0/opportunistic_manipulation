# Phase 3.4 report — can a learned dynamics model choose the tool, the grasp and the fixture?

Updated 2026-11-10 00:50 CET. **Status: RUNNING (partial dev diagnostics only; no test result).** Start 23:07, deadline 2026-11-10 11:07. Plan: PLAN_34.md · method: METHOD_34.md ·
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
Partial dev crossed matrix (15 of 32 task rows complete, 336 of 640 episodes; RESULTS_34.md):
* **Selection opportunity exists but is partly noise.** Hindsight oracle (any configuration succeeds, same single-seed runs) 13/15 tasks; best single configuration in hindsight (hammer, handle grasp :123, no wall) 9/15; average configuration 46 %. Reposition and yaw tasks succeed with most configurations, face changes with almost none (ceiling), joint-pose tasks carry most of the differences.
* **Walls hurt on dev so far:** paired on the same task, tool and grasp, a wall lowers success by 5–7 pp (n.s.) and raises tool drops (14 vs 2 and 17 vs 3 drops); the object touches the wall in ~60 % of wall episodes.
* **The world model ranks first steps, not outcomes.** Within a task, W32's predicted progress of the controller's first primitive correlates with the realized first-step progress (mean Spearman 0.30, 14 tasks; predicted 0.80 vs realized 0.35 tolerance units — optimistic), but realized first-step progress does not predict end-to-end success (mean ρ 0.03). Outer-score variants therefore rank configurations only slightly above chance (pair-weighted within-task AUC 0.49–0.56; best: retention-only R+a 0.56 and J2+ar 0.55). The WM's predicted tool slip does predict drops (AUC 0.72; mug and wall configurations), which is the part of its imagination that carries selection signal.

## 4. Failures and limits
Pending.

## 5. Next
Pending.
