# Phase 2.9 failure taxonomy

Evidence so far comes from development trials only (`results/oplay29/dev`, `results/oplay28c/dev`). Test objects are not inspected before the freeze.

Phase 2.8 planner, development suite: failed reorient trials run 9 primitives and 285 ticks, best error 79 deg. Their primitives end as rotation-following `done` 62 and `stalled` 49, sampled `done` 27 and `stalled` 24, rising pushes 3. Successful reorient trials take 2.3 primitives and 67 ticks. So a tip either happens early or the planner cycles through contacts that stall. Rising pushes are rarely chosen.
