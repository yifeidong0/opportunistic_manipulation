# Phase 2.10b failures

Updated 2026-11-05 08:18 CET. Classes (first match, `scripts/v210b/failures210b.py`): object lost (left the table area) | safety stop (tool out of workspace) | no contact | support lost on a goal that keeps the face | support-face change not achieved | close, not held (within 1.5 tolerances, never 3 settled ticks) | partial progress (best error <= half the initial) | no progress.

## Official matrix, frozen 2.10b controller: 439 failed valid trials

| class | all | reorientation | reposition | repose | with a fixture |
|---|---|---|---|---|---|
| face change missed | 237 | 104 | 0 | 133 | 167 |
| object lost | 64 | 24 | 15 | 25 | 39 |
| support lost (tipped over) | 43 | 12 | 5 | 26 | 29 |
| safety stop (tcp_out_of_workspace) | 34 | 5 | 13 | 16 | 26 |
| close, not held | 26 | 4 | 10 | 12 | 18 |
| partial progress | 24 | 2 | 0 | 22 | 12 |
| no progress | 11 | 1 | 3 | 7 | 7 |

## Official matrix, Phase 2.10 controller (baseline): 429 failed valid trials

| class | all | reorientation | reposition | repose | with a fixture |
|---|---|---|---|---|---|
| face change missed | 241 | 102 | 0 | 139 | 166 |
| object lost | 55 | 24 | 11 | 20 | 33 |
| safety stop (tcp_out_of_workspace) | 34 | 6 | 14 | 14 | 25 |
| partial progress | 32 | 1 | 0 | 31 | 18 |
| support lost (tipped over) | 30 | 7 | 1 | 22 | 21 |
| close, not held | 24 | 0 | 9 | 15 | 18 |
| no progress | 13 | 2 | 4 | 7 | 8 |

## Official matrix, post-hoc variant M3 + hold (seen test set; all 580 records incl. 43 outside the declared 540-trial subset): 194 failed valid trials

| class | all | reorientation | reposition | repose | with a fixture |
|---|---|---|---|---|---|
| face change missed | 119 | 48 | 0 | 71 | 71 |
| support lost (tipped over) | 27 | 8 | 4 | 15 | 18 |
| object lost | 20 | 13 | 2 | 5 | 12 |
| partial progress | 12 | 0 | 1 | 11 | 6 |
| safety stop (tcp_out_of_workspace) | 10 | 2 | 3 | 5 | 8 |
| no progress | 4 | 0 | 1 | 3 | 3 |
| close, not held | 2 | 0 | 1 | 1 | 2 |

## Mechanisms and owner hypotheses

1. **Support-face changes are the bottleneck** (the largest class by far). On development trials every controller solves 13-20 % of face-change goals against about 80 % of turns about the vertical and about 90 % of moves. Of the frozen controller's official face-change failures, most never leave the start face and most of those never change support at all; the rest end on a third face. Frame inspection (cracker box flat -> on its long side, tennis-ball tool, no fixture): the tool presses on the top face (hundreds of newtons, repeated reflex back-offs) and pushes the box sideways; nothing lifts an edge. Failed face trials have a median of 33 reflex events against 2 for solved ones. Hypothesis: the push / rotation-following-arc primitive family cannot lift an edge of a low, wide object without a fixture to pivot on; this needs a new primitive (edge lift, wedge, pivot against the fixture with the object, not the tool) and goals screened for dynamic reachability by an independent pilot, not by geometry alone.
2. **Objects lost off the table area and tool out of workspace.** Long episodes drift the object toward the table edge. A workspace guard (tool waypoints 3 cm inside the box, edge penalty on predicted ends) did not help on development (-3.5 points): the drift is not caused by single out-of-range proposals.
3. **Close but not held.** Holding still once inside 0.8 tolerance never lost a paired development trial and won a few (+1.9 points).
4. **Ranking vs coverage.** In the offline coverage suite a tipping proposal that already reduces the rotation error by >= 45 deg is in the labelled pool in 17 of 56 face decisions, yet the planner rarely picks it; making the ensemble less pessimistic for face goals made things worse (-6.4 points). The world model's tip predictions are the weak link (Phase 2.10: 66 % of tip onsets detected).
5. **Fixtures obstruct more than they help** (development paired: hindered 7, helped 2), as in Phase 2.10.
