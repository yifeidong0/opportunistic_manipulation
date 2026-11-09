# Phase 3.3 report — one exploration night toward 80 % with physically held tools

Updated 2026-11-09 01:00 CET. **Status: RUNNING — final method fixed (a1, 00:57); benchmark run in progress.** Branch nov_5_contact_graph_2_13. Companion documents: `PLAN_33.md` (request, protocol), `RESULTS_33.md` (all tables, auto-built from the records by `scripts/v33/page33.py`), `RUN_LOG_33.md` (timestamped decisions), `HANDOFF_33.md` (resume commands).

## 1. Question
Phase 3.2 reached 48.9 % manipulation success (389/795 valid trials) with tools held only by pad friction (17 tool categories, 15 objects, 8 constraint types; W32 world model + goal-conditioned MPC). The user asked for one night of free exploration: raise success toward 80 % for seen and held-out grasp families, physical grasp only, with methods general enough for other tasks; smoke-test ideas on a small evaluation set, then run the best on the Phase 3.2 benchmark and compare. Observations from the 3.2 videos: face changes rarely complete (the tool finds the edge but does not push long or hard enough), fixtures are under-used for flips, the world model's predictions look inaccurate.

Where the 3.2 method loses (3.2 records): goals that need a support-face change are 293 of 795 valid trials and succeed 11 % (single 90° tips 14 %, 180° flips 4 %); yaw turns 57 %; reposition 87 %. 119 trials end in a tool drop (64 % preceded by > 5 mm in-hand slip 20 ticks earlier); 222 time out, mostly face goals with no progress.

## 2. Method
**Final method (a1) = the Phase 3.2 method with one bug fixed in the rotation-following contact primitive.** The primitive moves the tool so that its contact point follows the rigid arc of the object's material point about a support pivot (the motion that tips or turns an object about an edge). The waypoint generator rotated the TCP position about the pivot instead of the tool's contact point. The two differ by the tool's offset from the TCP (11-17 cm for the held tools), so the commanded contact point left the intended arc by a median 15 cm (max 22 cm) over the motion (offline check on 18 proposals from two development states). The fix rotates the contact point and keeps the TCP's offset to it (generator flag `arc_tip`; default behaviour unchanged without it). In the 3.2 records this primitive is the most executed one on face goals (2,054 executions) and touches the object for a median of only 2 ticks; 25 % never touch it. Nothing else changes: same W32 checkpoint, proposals, scoring, safety rules, time budget and success criterion.

**Protocol.** Development set DEVSET_33 (198 trials): the Phase 3.2 scene generator with a new salt (scenes disjoint from the benchmark), the same objects, constraint types and task mix, grasps = seen-split bank grasps that are not in the benchmark matrix (held-out families never used in development). Variants compared paired against b32 (= the Phase 3.2 method) on the same trials. The final method was fixed before its first benchmark record (RUN_LOG 00:57) and tested on the full Phase 3.2 benchmark (1,176 trials, physical grasp), paired against the Phase 3.2 records of the same trials. The benchmark was evaluated before, so it is *previously evaluated*, not pristine; nothing was tuned on it.

## 3. Key result
PENDING (benchmark run in progress).

## 4. What else was tried (development set; exploratory, mostly underpowered)
- **Fifteen single mechanisms** against b32 on 6-50 paired development trials each: commit-through and follow-through execution, closed-loop arc servo, deeper contact, slower pushes, longer measured-response retries, fixture affordance proposals (drive / brace / slide / pivot), depth-2 world-model lookahead (preparatory moves such as pushing the object to a fixture), a stable-face subgoal for two-tip flips, optimistic / risk-neutral / Thompson ranking, release-aware terminal scoring, a larger proposal search, and a measured slip guard. None showed a paired gain beyond noise; most changed 0-2 outcomes. Face goals stayed at ≈ 10-15 % in every variant.
- **Two face-focused combinations on top of the arc fix** (fixture affordances + depth-2 lookahead + face subgoal, with and without risk-neutral face ranking) on the 66 development face trials: 1/21 and 3/22 valid trials succeeded, below b32, with more drops (more fixture pushes load the grip).
- **World model.** W32's validation error stops improving after 2,000 of 8,000 steps; a twice-as-wide model on the same data reaches the same error (h10 contact 8.70° / 1.04 cm vs 8.67° / 1.10 cm), and tip-weighted sampling lowers general accuracy. A planner trace on 16 face trials (76 decisions) showed the model is not the main limit there: the predicted end gain of the chosen proposal correlates 0.81 with the measured gain, but the risk-averse ranking picks proposals predicted to gain a median 0.7° while the best proposal by mean prediction is predicted to gain 15.8°. Ranking by the member mean instead (n1, n2) did not change outcomes on 25-28 paired trials.

## 5. Failures and limits
PENDING final numbers. Known: 80 % is not reached; face changes remain unsolved — flat objects (e.g. a peg board that must stand on an edge) only slide under side pushes and need a fixture as a blocker or a lever under the edge, which the one-primitive-horizon planner does not value and the fixture combinations did not achieve; tool drops remain the main failure on easy goals. Development comparisons are small (≤ 198 trials, many variants stopped early) and only screen for large effects.

## 6. Next steps
PENDING.

## 7. Reproduction
See HANDOFF_33.md (all jobs through scripts/guard; resumable from the records on disk).
