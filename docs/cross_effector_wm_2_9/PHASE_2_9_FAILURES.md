# Phase 2.9 failure taxonomy

Final counts of the locked evaluation are in `PHASE_2_9_RESULTS.md` (Failures) and `FAILURES.json`. Summary: on the step benchmark's test objects the frozen controller fails 231 of 720 trials: yaw goal knocked over 83, reorient never tipped 69, tipped into the wrong pose or not held 52, invalid start 21, no progress 14, lost 5, safety stop 4, close but not held 4. Against Phase 2.8 it has 9 fewer never-tipped reorients, 10 more wrong-pose tips and 9 more knocked-over yaw trials. In fixture scenes "no progress" grows with the fixture count (blocked or pinned object). Owner hypotheses: ranking in the marginal tipping band (next experiment 1), fixture collisions (next experiment 2), averaged tip prediction (next experiment 3).

## Earlier diagnostics (development data)

Evidence so far comes from development trials only (`results/oplay29/dev`, `results/oplay28c/dev`). Test objects are not inspected before the freeze.

Phase 2.8 planner, development suite: failed reorient trials run 9 primitives and 285 ticks, best error 79 deg. Their primitives end as rotation-following `done` 62 and `stalled` 49, sampled `done` 27 and `stalled` 24, rising pushes 3. Successful reorient trials take 2.3 primitives and 67 ticks. So a tip either happens early or the planner cycles through contacts that stall. Rising pushes are rarely chosen.

## Why reorient fails: tipping geometry (development trials, Phase 2.8 hybrid)

Tipping ratio = 0.6 H / margin: friction 0.6 times object height, over the distance from the centre of mass to the support edge. A side push at the top can tip the object before it slides only when this exceeds 1.

| Ratio | Trials (run R0) | Learned ranking | Simulator ranking (run R3) |
|---|---|---|---|
| below 1.2 | 12 | 8 % | 7 % |
| 1.2-2 | 50 | 28 % | 69 % |
| above 2 | 106 | 82 % | 92 % |

So the ranking gap sits in the marginal band, where only a precise contact tips the object. Below 1.2 neither ranks it; these need a blocker. In failures most objects never tip: 15 of 21 failed trials never exceed 30 deg. The simulator picks rotation-following contacts in that band and needs 3.6 primitives, so the proposals exist.
