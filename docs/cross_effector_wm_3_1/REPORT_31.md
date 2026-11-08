# Phase 3.1 report — physically grasped tools for play, world models and MPC

Updated 2026-11-08 02:00 CET. **Status: DRAFT (matrix running; numbers marked PENDING are filled from RESULTS_31.md when the runs are final).** Branch nov_5_contact_graph_2_13. Companion documents: `METHOD_31.md` (exact method), `RESULTS_31.md` (every table, auto-built from records), `FAILURES_31.md`, `RUN_LOG_31.md`, `HANDOFF_31.md` (resume commands), artifact page https://claude.ai/artifact/ScKGKjdpwQXsPhFKti1iXs.

## 1. Question and hypothesis
Earlier phases welded the held tool to the gripper. Phase 3.1 asks whether the existing play → world-model → goal-conditioned MPC pipeline still works when the tool is a free rigid body held only by the gripper's pad friction (it can slip, turn in the fingers and drop), and how much the grasp itself (pose and family, seen or held-out) changes closed-loop success. Pre-registered comparison: the same controller on the same trials from one saved post-transport state, with the physical grasp and with the tool frozen to the gripper (ablation), on seen grasps (ID) and untouched held-out grasp families (OOD), 432 trials per condition, with acquisition failures reported separately.

## 2. Method in plain language
A nest holds the tool; the arm acquires it with a requested grasp (IK pregrasp, approach, drive-closed fingers, lift), transports it to the work area and the trial starts from that measured state. Grasps come from a category-conditioned synthesizer (handle prior from the tool's principal axis, three families: transverse, axial, reversed) screened geometrically and physically (hold, transport, loads, torques); whole families are held out per tool. Goal-free play with physically held tools (9 runs, 172k ticks) trains W31, a world model that predicts the object pose and the tool-in-hand pose. Evaluation: W31 + MPC (candidate generation from the measured tool geometry at the realized grasp, ranking by the WM's predicted goal error plus a retention-risk term), success = task criterion AND tool retained. Controls: random proposals; W31 with the tool-in-hand increment clamped. Details and frozen parameters: METHOD_31.md.

## 3. Key results (verified; see RESULTS_31.md §0 and §5 for denominators)
PENDING: physical vs frozen × ID / OOD table, paired differences, acquisition-adjusted rates, controls.

Established already (01:45-02:00):
- The physical module passes its integrity gate (acquisition, transport, 2 N load, pushing, release, drop; restore reproducible to 0.36 mm).
- Grasp bank: 36 grasps (12 per tool); under the corrected servo 35/36 acquire; marker :022 (fingertip pinch) cannot be acquired / held through transport; wrench :012 needs half-speed transport (adopted uniformly).
- W31 predicts the object as well as earlier phases' models (contact windows, h10: 10.6° / 1.0 cm) but its tool-in-hand pose head does not beat the constant-relative baseline, even on slip windows (16 % of windows): 6.0 mm / 8.1° vs 6.1 mm / 8.3° at h10.

## 4. Answers to the plan's seven questions
1. Which categories and grasp families can this gripper physically retain, and under what tested loads / material assumptions? — PENDING (bank funnel + re-acquisition tables; pad friction 2.0, tool density-derived masses 11-27 g, loads 1/2/5 N, torques 0.05-0.2 N m; simulated contacts only).
2. How many distinct useful grasps exist, what working parts remain available, what was rejected? — PENDING (funnel: proposals → geometric screens → physical screens → clusters → bank; exposed working fraction per grasp).
3. How do grasp pose and affordance change the same tool's interaction with the same object? — PENDING (same-tool probe + MPC table and videos).
4. How much do target-task performance and retention change on held-out grasp families? — PENDING.
5. Physical and frozen SR in ID and OOD, paired differences, acquisition-adjusted results, WM contribution vs controls? — PENDING.
6. Are the comparison video and both 20-minute mosaics complete and verified, with matched slots? — PENDING (qa31.py output, mosaic_manifest.json).
7. Single most informative next step? — PENDING.

## 5. What failed and limits
See FAILURES_31.md (F1-F9). Limits that stand regardless of the final numbers: simulated contacts (coacd / hull collision geometry, pad friction 2.0, no compliance); one gripper; three tools; grasp synthesis is category-conditioned and labelled as such; no unseen-category claim; the held-out condition is held-out grasp FAMILIES of seen tools, not unseen tools.

## 6. Reproduction
HANDOFF_31.md lists the resume commands (play, W31, matrix, controls, same-tool runs, mosaics, report). Commit hashes per milestone in RUN_LOG_31.md.
