# Phase 3.1 failures and blockers (append-only)

## F1 (01:13) Play crash when the object touched the nest
`contact_key` (Phase 2.9 play) parses fixture link names as `fx_<i>`; the nest pedestal link "nest" raised `ValueError: invalid literal for int()`. 3 units crashed, 2 more at 01:15 (started before the fix). Fix: nest contacts of the object are reported as pair/link "table" (the nest is support geometry). Runs resumed from their index.json; no completed scene was lost.

## F2 (01:03) `settle()` before acquisition broke the approach servo
Bank grasps that acquired during screening failed to re-acquire in play when `settle()` ran before `acquire()`. Order changed to acquire -> go_ready -> settle. Cause not fully diagnosed (controller target state after settle); recorded as a usage rule, covered by the play run's acq_ok statistics.

## F3 (01:09) Fingertip transverse marker grasp :022 exposes no working part
With the tool across the pads 12 mm deep, the tool points at TCP z in [-0.031, -0.004] (protrusion 3 mm): the generic candidate generator produced 0 reachable candidates in play (scene stat decisions 0). Kept as a finding about grasp quality, not patched by a tool-specific rule; the grasp stays in the bank (seen group) and the evaluation will report its acquisition / success separately.

## F4 (01:21) GPU training environment lacks the simulator
`opman_gpu` has no sapien / mani_skill / coacd; the tool-table builder imported them. Fixed with a deterministic cache (results/phase_3_1/tool_tables/). Cost: W31 training started 01:33 instead of ~01:32 (the play finished 01:31), i.e. no delay in practice, but the 01:21 run of after_play aborted.

## F5 (01:36) Servo rotation sign inverted (`action_toward`)
See RUN_LOG 01:36. Consequence: every rotation the servo commanded during acquisition / transport pushed the TCP away from the target instead of toward it (small angles; acquisition still succeeded because the pregrasp was placed by IK and the approach is a translation). The random control's first 49 records (old servo) were archived and rerun; the grasp bank's realized poses were measured under the old servo; realized-vs-requested errors with the fix are similar or smaller (RUN_LOG). The frozen / physical comparison is unaffected (both branches start from the same post-transport state).

## F6 (01:45) Matched working-part probe: unreachable tool poses for some grasps
A common commanded tool pose (horizontal tool, working patch at the object's near side, handle toward the base) is unreachable for axial grasps (TCP would sit 20+ cm closer to the base at wrist height) and the reversed grasp drops the tool during the descent. This is a result of the probe (grasp affects reachability and retention), not a defect; both push directions are recorded.
