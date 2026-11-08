# Phase 3.3 run log (timestamped decisions, CET)

- 22:05 user request (free exploration night, physical grasp only, toward 80 %, 3.2 = baseline; mosaic 2/3 successes first, ~20 min; Chrome open, mind memory).
- 22:15 3.2 failure analysis: face goals 293/795 valid trials at 11 % (90° tilt 14 %, 180° tilt 4 %); drops 119 (preceded by in-hand slip in 64 %); only 14 % of executed primitives on face goals tilt the object > 20°.
- 22:16 dev set built (DEVSET_33.json, 198 trials, sha 921c7094fd38). eval33 / MPC33 written; one-trial smoke of each variant OK (memory ≈ 0.4 GB per unit).
- 22:18 round 1 queued (16 units): b32 on all 198 dev trials; c1 commit-through, f1 fixture affordances, s1 slip guard, w1 release-aware scoring on slot 0 (99 each).
- 22:21 round 2 queued: o1 optimistic aggregation on face goals, d1 depth-2 WM lookahead + fixture affordances, t1 Thompson when stuck, k1 larger search (slot 0).
- 22:23 W32 validation error plateaued from step 2,000 of 8,000 (h10 contact 9.3°): longer training will not help. A capacity test (width 1024, same data) runs on the GPU (results/phase_3_3/wm/w33L).
- 22:27 diagnostic render of a dev face failure (spoon, wood block, wall): the block slides along the wall instead of tipping; tool in contact 92 of 600 ticks.
- 22:28 g1 stable-face subgoal (two-tip flips via an intermediate stable hull face) implemented; offline check: 180° goal → 90° + 90°.
