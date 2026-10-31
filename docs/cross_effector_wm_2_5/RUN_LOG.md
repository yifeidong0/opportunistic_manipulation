# Phase 2.5 run log
| time | event |
|---|---|
| 06:50 | Branch `oct_31_scale_effectors_2_5`; split 50 effectors (40/10) by hull statistics (`configs/oplay/split_2_5.json`); G6 play pass launched for the 29 training effectors without a fixture-aware pass (parallel 5, seeded with the 11 training effectors that have G5 data). |
| 07:05 | Flip analysis of the Phase 2.4 oracle (same 24 proposals): of 19 flip90 failures, 12 never tilted and never reached the step (cube barely moved in 8–26 decisions); the oracle's proposal set lacks "move the object to the brace" candidates. Implemented two-stage proposals: `EffectLibrary.retrieve_for_translation` (records whose measured translation moves the object toward a world direction with little rotation) + `frac_brace` share in `propose_goal` + planner passes the fixture direction while a horizontal-axis rotation is needed and the object is free. R9 cells (hyb_brace2 / lib_brace2, 10 starts, 4 effectors) launched, parallel 2. |
