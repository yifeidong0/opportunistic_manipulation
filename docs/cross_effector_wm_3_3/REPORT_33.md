# Phase 3.3 report — one exploration night toward 80 % with physically held tools

Updated 2026-11-09 04:30 CET. **Status: FINAL for the experiments (benchmark 1,176/1,176 at 04:17); videos and page in progress.** Final method a1 fixed at 00:57, before its first benchmark record. Branch nov_5_contact_graph_2_13. Companion documents: `PLAN_33.md` (request, protocol), `RESULTS_33.md` (all tables, auto-built from the records by `scripts/v33/page33.py`), `RUN_LOG_33.md` (timestamped decisions), `HANDOFF_33.md` (resume commands).

## 1. Question
Phase 3.2 reached 48.9 % manipulation success (389/795 valid trials) with tools held only by pad friction (17 tool categories, 15 objects, 8 constraint types; W32 world model + goal-conditioned MPC). The user asked for one night of free exploration: raise success toward 80 % for seen and held-out grasp families, physical grasp only, with methods general enough for other tasks; smoke-test ideas on a small evaluation set, then run the best on the Phase 3.2 benchmark and compare. Observations from the 3.2 videos: face changes rarely complete (the tool finds the edge but does not push long or hard enough), fixtures are under-used for flips, the world model's predictions look inaccurate.

Where the 3.2 method loses (3.2 records): goals that need a support-face change are 293 of 795 valid trials and succeed 11 % (single 90° tips 14 %, 180° flips 4 %); yaw turns 57 %; reposition 87 %. 119 trials end in a tool drop (64 % preceded by > 5 mm in-hand slip 20 ticks earlier); 222 time out, mostly face goals with no progress.

## 2. Method
**Final method (a1) = the Phase 3.2 method with one bug fixed in the rotation-following contact primitive.** The primitive moves the tool so that its contact point follows the rigid arc of the object's material point about a support pivot (the motion that tips or turns an object about an edge). The waypoint generator rotated the TCP position about the pivot instead of the tool's contact point. The two differ by the tool's offset from the TCP (11-17 cm for the held tools), so the commanded contact point left the intended arc by a median 15 cm (max 22 cm) over the motion (offline check on 18 proposals from two development states). The fix rotates the contact point and keeps the TCP's offset to it (generator flag `arc_tip`; default behaviour unchanged without it). In the 3.2 records this primitive is the most executed one on face goals (2,054 executions) and touches the object for a median of only 2 ticks; 25 % never touch it. Nothing else changes: same W32 checkpoint, proposals, scoring, safety rules, time budget and success criterion.

**Protocol.** Development set DEVSET_33 (198 trials): the Phase 3.2 scene generator with a new salt (scenes disjoint from the benchmark), the same objects, constraint types and task mix, grasps = seen-split bank grasps that are not in the benchmark matrix (held-out families never used in development). Variants compared paired against b32 (= the Phase 3.2 method) on the same trials. The final method was fixed before its first benchmark record (RUN_LOG 00:57) and tested on the full Phase 3.2 benchmark (1,176 trials, physical grasp), paired against the Phase 3.2 records of the same trials. The benchmark was evaluated before, so it is *previously evaluated*, not pristine; nothing was tuned on it.

## 3. Key result
**On the full Phase 3.2 benchmark the arc fix raises success from 48.9 % to 52.0 % (+2.8 pp on 762 paired trials, 95 % interval [+0.0, +5.5], McNemar p = 0.055): a small gain that does not meet the pre-declared bar (interval excluding 0), concentrated in reorientation goals that need a face change. 80 % is not reached.**

| split | Phase 3.2 method | Phase 3.3 method (a1) | paired Δ (pp) [95 %], pairs | discordant (3.3 only / 3.2 only) | McNemar p |
|---|---|---|---|---|---|
| seen grasps (ID) | 209/423 = 49.4 % | 218/418 = 52.2 % | +2.5 [−1.0, +6.2], 404 | 32 / 22 | 0.22 |
| held-out grasp families (OOD) | 180/372 = 48.4 % | 194/374 = 51.9 % | +3.1 [−0.8, +7.3], 358 | 33 / 22 | 0.18 |
| all | 389/795 = 48.9 % | 412/792 = 52.0 % | **+2.8 [+0.0, +5.5], 762** | 65 / 44 | 0.055 |

Success = 30° / 3 cm with 3 settled ticks AND the tool still held, over valid trials (pre-registered invalid-start rule); same trials, same acquisition / transport / settle procedure. The comparison isolates the fix: re-running the unchanged 3.2 method through the Phase 3.3 evaluator reproduced 12/12 checked 3.2 records exactly (same outcome, action count and final error).

- **Where it helps (secondary, per stratum, not corrected for multiple comparisons).** Reorientation with a face change 12.8 → 20.9 % (+8.1 pp [+2.0, +14.9], 148 pairs, p = 0.029); yaw reorientation 70.9 → 78.0 % (+7.1, n.s., drops 21 → 11); yaw repose +2.7 (n.s.); repose with a face change 6.1 → 3.1 % (−3.1, n.s.); reposition identical on all 229 trials (no orientation target → no arcs → same actions, an internal check).
- **By object shape** (face-change goals): flat objects (thinnest / longest extent < 0.35: cracker box, nine-hole peg board, rhino, wooden train) 9/81 → 5/81; intermediate 10/117 → 19/117; compact 8/81 → 11/81. The fixed arc helps where tipping about an edge is physically possible.
- **Failures (pairs valid for both):** time-outs 214 → 188, drops 112 → 100, object lost 47 → 57, TCP out of workspace 15 → 24 (larger correct arcs travel farther).
- **Mechanism:** arcs that tilt the object > 20° on face goals rise from 8 % to 11 % of executions, but arcs still touch the object for a median 2 ticks (RESULTS_33 §1, mechanism table): the execution remains the limit (below).
- **Development set** (126 pairs, a1 − b32): −0.8 pp (5 / 6 discordant): the dev set was too small to see a 3 pp effect.

## 4. What else was tried (development set; exploratory, mostly underpowered)
- **Fifteen single mechanisms** against b32 on 6-50 paired development trials each: commit-through and follow-through execution, closed-loop arc servo, deeper contact, slower pushes, longer measured-response retries, fixture affordance proposals (drive / brace / slide / pivot), depth-2 world-model lookahead (preparatory moves such as pushing the object to a fixture), a stable-face subgoal for two-tip flips, optimistic / risk-neutral / Thompson ranking, release-aware terminal scoring, a larger proposal search, and a measured slip guard. None showed a paired gain beyond noise; most changed 0-2 outcomes. Face goals stayed at ≈ 10-15 % in every variant.
- **Two face-focused combinations on top of the arc fix** (fixture affordances + depth-2 lookahead + face subgoal, with and without risk-neutral face ranking) on the 66 development face trials: 1/21 and 3/22 valid trials succeeded, below b32, with more drops (more fixture pushes load the grip).
- **World model.** W32's validation error stops improving after 2,000 of 8,000 steps; a twice-as-wide model on the same data reaches the same error (h10 contact 8.70° / 1.04 cm vs 8.67° / 1.10 cm), and tip-weighted sampling lowers general accuracy. A planner trace on 16 face trials (76 decisions) showed the model is not the main limit there: the predicted end gain of the chosen proposal correlates 0.81 with the measured gain, but the risk-averse ranking picks proposals predicted to gain a median 0.7° while the best proposal by mean prediction is predicted to gain 15.8°. Ranking by the member mean instead (n1, n2) did not change outcomes on 25-28 paired trials.

## 5. Failures and limits
- **80 % is far away (52 %).** Face changes remain the gap: 21.9 % (reorientation) and 3.0 % (repose) of valid trials. A tick-level trace of a fixed arc on a flat board shows why: the tool reaches the contact, touches for ~3 ticks, the board *slides* instead of pivoting, and the open-loop arc waypoints carry the tool away. A flat object's support edge slides under a side push; tipping it needs a blocker at the pivot (fixture) or a lever under the edge. The fixture combinations tried here did not achieve the drive-then-tip sequence and added drops.
- **Drops** remain frequent (100 of 762 paired trials) and are preceded by in-hand slip; a measured slip guard (back off on fast slip) did not help on the small dev sample.
- **The gain is borderline** (interval lower bound +0.0, p = 0.055) and the benchmark is previously evaluated. Per-stratum results are secondary and uncorrected.
- **Development screening was underpowered**: ≈ 6 trials/min (face trials run the full 60 s), 15 single mechanisms with 6-50 pairs each; only effects ≥ 15 pp would have been visible. Several mechanisms (servo, fixture affordances, lookahead, subgoal, ranking) were tested only with the broken arc or in combination; their effect with the fixed arc is unknown.
- Simulation only (ManiSkill 3 / PhysX CPU, xArm7 + UFACTORY gripper, pad friction 2.0); objects are the 3.2 training objects; no new world model (W32 unchanged).

## 6. Next steps (by expected information value)
1. **Contact-closed execution of rotation-following contacts.** Advance the arc by the object's measured rotation, keep a commanded normal force at the contact (do not move on when the object lags), stop when the support edge slides. This is the remaining execution limit after the geometry fix, and it applies to every pivoting primitive.
2. **Blocker-assisted tipping for flat objects as one primitive**: push the object until the measured object–fixture contact appears, then pivot about that contact with the closed-loop arc; train the world model on targeted practice of this sequence (tips are rare in goal-free play; tip-weighted sampling alone lowered general accuracy).
3. **Re-test the screened mechanisms on top of the fixed arc with a larger, face-weighted development set** (≥ 300 face trials) before combining; the ranking trace (best proposal predicted to gain 15.8° vs 0.7° for the chosen one) still suggests a ranking change, which showed nothing on 25-28 pairs.
4. **Grip retention**: drops follow measured slip; re-seat or re-grasp the tool when slip exceeds a threshold instead of continuing to push.

## 7. Reproduction
See HANDOFF_33.md (all jobs through scripts/guard; resumable from the records on disk).
