# Phase 3.4 report — can a learned dynamics model choose the tool, the grasp and the fixture?

Updated 2026-11-09 23:53 CET. **Status: RUNNING (partial dev diagnostics only; no test result).** Start 23:07, deadline 2026-11-10 11:07. Plan: PLAN_34.md · method: METHOD_34.md ·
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
Partial dev crossed matrix (6 of 32 task rows complete, 155 of 640 episodes; RESULTS_34.md): reposition and yaw tasks succeed with almost every configuration (8/8, 14/15, 22/24, 23/24), face-change tasks fail with almost all (0/24, 2/24), joint-pose tasks are where configurations differ (3/16, 7/19). Early within-task ranking of the WM outer score is at chance level on the 4 informative complete tasks (AUC 0.49-0.58 depending on the variant) — too few tasks to conclude. Spatula grasp :009 fails acquisition as expected from earlier records.

## 4. Failures and limits
Pending.

## 5. Next
Pending.
