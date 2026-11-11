# Phase 3.5 — Failure taxonomy and unsuccessful variants

Updated 2026-11-11 06:30 CET (final; extension variants in §4, hypotheses 4–5 in §5). Counts come from the immutable trial records under `results/phase_3_5/eval/` (one JSON per trial, written atomically); core runs of t35 (1,039) and the post-hoc t35b (424 engaged trials) are complete. Representative clips: §6.

## 1. Where the final controller loses against the legacy baseline (core suite, paired)

Final controller t35 = class-gated tipping skill followed by the legacy MPC (a1f); on tasks where the gate is closed the two controllers are identical. On the 1,039 paired core trials: t35 531 vs a1f 548 successes, 20 wins / 37 losses, exact McNemar p = 0.033. All discordant trials are trials where the skill engaged (424 of 1,039; the controllers are identical elsewhere): there a1f succeeded 77 times and t35 59 times. The stage-time table below was computed at 18:10 on the first 894 trials (229 engaged) and is kept as the diagnosis that led to t35b.

Ticks per episode spent in each skill stage (mean, engaged trials only, 600-tick episodes):

| outcome vs a1f | n | NAVIGATE | SEEK | DRIVE | ROTATE | RECOVER | MPC after the skill |
|---|---|---|---|---|---|---|---|
| t35 wins | 16 | 65 | 18 | 5 | 70 | 18 | 188 |
| t35 loses | 33 | 139 | 24 | 6 | 74 | 11 | 235 |
| both fail | 150 | 118 | 30 | 8 | 76 | 12 | 265 |
| both succeed | 32 | 98 | 32 | 2 | 24 | 9 | 135 |

Reading: the losses are dominated by time spent navigating to a reachable pre-pose. The navigation stage switches hand-orientation candidates when the delta-pose controller's IK stalls and resets its timer at every switch, so a single attempt ran 100–280 ticks; a second attempt then repeated an identical search (same candidates, same pre-pose). Example `o_tetr_none_rot_17` (fork, no fixture): NAVIGATE ticks 0–110 and 112–386, two aborts `navigate_stalled`, 214 ticks left for the MPC, final orientation error 98° (a1f alone reached 23°). 14 of the 33 losses never reached the ROTATE stage. Fix (post hoc): controller **t35b** (navigation budget 110 ticks per attempt across candidates; navigation failures are final). Result on the same 424 engaged trials: t35b 72 vs t35 59 (discordant 15/2, p = 0.002) and vs a1f 77 (discordant 27/32, p = 0.60) — the time loss is removed, the skill is then level with the MPC it replaces; implied full core 544/1,039 = 52.4 % vs 52.7 %. The remaining 32 losses against a1f are contact-phase failures (§2).

## 2. Skill termination reasons (core, t35, first 929 records at 18:16; the full-run distribution is in RESULTS_35.md §1 and the records' `planner.skill.outcome.reason`)

Gate decision: engaged 235, not needed (no face change in the goal) 535, gate closed (needs a lever by geometry, or a 180° flip) 159.

| termination | trials | task success |
|---|---|---|
| recovery failed (contact lost during rotation, re-approach did not re-establish contact within 30 ticks) | 42 | 10 |
| face changed (skill completed a support → rotate → release → settle sequence) | 39 | 14 |
| no face change after release (object settled back on the start face) | 29 | 5 |
| rotate timeout (object did not reach balance within the rotation budget) | 27 | 2 |
| stalled, force target at its 25 N cap, unrecovered | 25 | 2 |
| contact lost, two recoveries exhausted | 22 | 7 |
| navigation stalled (IK could not reach any candidate pre-pose) | 21 | 1 |
| navigation failed (pre-pose not reached within the stage time) | 12 | 2 |
| tipped past 30° and fell back | 7 | 1 |
| no tool contact after seeking (object missed) | 4 | 3 |
| support sliding (object slid > 5 cm before tilting) | 3 | 1 |
| excessive force while driving / rotating | 3 / 1 | 0 / 1 |

Even when the skill reports a completed face change (39), only 14 trials end in task success: the goal also fixes yaw (reorientation) or yaw and position (repose), and the MPC rarely closes the remaining error after a tip (a1f's face-change success is 23 % on the core, 5.7 % for repose-face).

## 3. Face-change failure taxonomy of the legacy baseline (core, a1f, 319 face trials)

Measured from the recorded trajectories (buckets in RESULTS_35.md §1): no tip below 20° 69, object lost 50, partial tilt 20–60° 39, TCP left the workspace 38, tipped to the wrong face or not settled 30, invalid start 28, tipped and fell back 14, no contact 3, unsafe force 2. The physics classification (`scripts/v35/gate35.py`, geometry only, no names) splits the 319 face tasks into push-tippable 98 (a1f 28.6 %), blocker available in the fall direction 45 (30.4 %), needs a lever (object too flat: 0.8 H < d/μ at μ = 0.6) 168 (4.5 %) and 180° flip 8 (0 %). The "needs a lever" class is half of all face tasks and is the largest unaddressed block; no controller in this phase implements a lever or scoop (the convex-hull tool collision shapes cannot scoop, see Phase 2.15b).

## 4. Unsuccessful variants (development set, kept/reverted decisions)

Development data: 44 push-tippable smoke cells (6 tools × 4 grasps × 6 objects, development-exposed), a1f 31/44.

| variant | result | decision |
|---|---|---|
| iteration 1 (hull-vertex contact point, no rise before turning) | 23/44 | tool swept the object while turning; fixed |
| iteration 2 (rise first, face-centred contact point) | 31/44 | level |
| iteration 3 (candidate switching on IK stall, fixture pivot height) | 31/44 | level |
| iteration 4 (workspace-clamped targets, actual tool far-end servo) | 32/44 | **kept (frozen)** |
| iteration 5 (skill tick budget abort mid-attempt, turn-in-place hold) | 28/44 | reverted: mid-rotation aborts left the object tilted and the MPC lost it |
| skill first on every face task (t35d, smoke 224 cells) | 119/224 vs a1f 132/224, p = 0.007 | rejected; led to the class gate |
| class-gated skill (t35c, smoke 288 cells) | 172/288 vs 171/288 | frozen as t35 (dev rule: do not lose) |
| alignment chain: MPC yaw subgoal → drive to the fixture → tip (t35a, 15 flat-object fixture cells) | 2/15 vs 5/15 | rejected: yaw subgoal reached in 8/15, pivot verified in 4/15 |
| mode-parameter variants t35m (8 cells) | 1/8 vs 4/8 | rejected |
| a1f MPC with the pooled Phase 3.5 world model W35 (w35, smoke) | 171/288 vs 171/288, discordant 26/26 | null |
| a1f MPC with W35 trained on graph-guided + boundary play only (w35gb, smoke) | 167/288 vs 171/288, p = 0.70 | null |
| offline tick-0 gate from the outcome model O35 (oracle table) | +0.6 pp at best | not used online |
| learned within-task tool/grasp ranking (V35) | ranking AUC 0.31 / 0.64 across tasks | not learnable from 882 rows; selection arms kept as pre-registered |

**Extension (post-hoc, from 23:00 CET 2026-11-10; development data = the 83 repose cells of the smoke matrix, a1f 21/83; METHOD_35.md §3b):**

| variant | development (83 repose cells) | core | decision |
|---|---|---|---|
| a2r: orientation-first staged joint goal | 32/83 vs a1f 21 (17/6, p = 0.035) | repose subset 75/339 vs a1f 53 (p = 0.012); implied full core 570/1,039 | kept |
| a2p: position-first staging | 20/83 (level) | — | dropped |
| a2k: a2r + position keeping in the orientation stage | 18 vs a2r 19 (55 cells) | — | null, dropped (first run was inert: cost term in the wrong class, archived as a2k_bug) |
| a2w: a1f + workspace guard | 171/288 = a1f exactly | — | inert: exposed the missing `kin` flag (the guard runs inside the filter stage) |
| a1k: a1f + `kin: true` (faithful Phase 3.3 config) | 183/288 vs 171 (30/18, p = 0.11); objects lost 46 vs 34 | one-part core trials (via a2rk) 534/700 vs 495 (p < 0.001); repose subset alone 72 vs a2rk 104 of 339 (p = 0.002) | kept |
| a2rk: a1k + orientation-first staging | 28/83 (vs a2r 32; 7/11, p = 0.48) | **638/1,039 = 61.4 % vs a1f 52.7 % (149/59, p < 0.001)** | kept (best verified controller; post-hoc on the previously evaluated core) |
| a3h: a2rk, stage thresholds 0.5 / 1.2 | 18/83 vs a2rk 28 (1/11, p = 0.006) | — | rejected: the planner leaves the orientation stage too late and the yaw stage times out (0/55 repose/yaw) |
| a3d: a2rk, position weight 500 deg/m in stage B | 32/83 vs 28 (5/1, p = 0.22) | 35 vs a2rk 36 on 126 repose trials (5/6) | null, stopped |
| a3p: a2rk, stage B = position goal + orientation keeping (15°) | 33/83 vs 28 (12/7, p = 0.36) | 111 vs a2rk 104 on 339 repose trials (33/26, p = 0.44); objects lost 65 vs 78 | level; not adopted (a2rk stays the best verified controller) |
| a1k alone on the core repose trials (no staging) | — | 72 vs a2rk 104 on 339 (33/65, p = 0.002); repose/yaw 56 vs 82 | the staging contributes on top of the filter stage (complete) |
| a3e: a2rk + world-model edge cost (`mpc33`, `w_edge_wm` 1.0) | 188/288 vs a1k 183 (12/7, p = 0.36); objects lost 21 vs 46; dev repose 30 vs a2rk 28 (2/0) | not run | level on success, halves object loss; next-phase candidate |

## 5. Owner hypotheses for the next experiments

1. **Navigation budget (t35b, done).** Expected: recover most of the losses that were time-outs, no effect on the contact phase. Observed: dev 38 vs t35c 40 (the dev cells do not stall); core engaged subset 72 vs t35 59, vs a1f 77. Kept as the recommended default for any further work on the skill; it does not change the phase's conclusion.
2. **Contact-phase losses (116 trials: recovery failed, rotate timeout, stall, contact lost).** Hypothesis: the rotation arc assumes a fixed pivot at the bottom edge; on rounded or slipping bottoms the pivot moves and the tool point leaves the face. Next: pivot re-estimation from the measured bottom contact every 10 ticks (one mechanism, test on the 44 dev cells).
3. **Post-tip refinement.** 25 of 39 completed face changes still fail the task (yaw/position). Next: a short yaw-only MPC subgoal after the skill (the align subgoal machinery exists, `cur_sub`), tested on dev repose-face cells.
4. **Objects pushed off the table with the filter stage on (a2rk: 136 of 1,039 terminations vs 110 for a1f; 80 of the first 91 on trials the baseline also fails).** Hypothesis: the IK walk admits long sweeps whose predicted end position lies near the table edge; the MPC33 edge cost (`w_edge_wm`, Phase 2.10b) on the world-model rollout is the matching mechanism and was never tested with the filter stage on (a2e stopped at 15 cells). Tested at the end of the phase (a3e, 06:25–07:35): on the 288 development cells 188 vs a1k 183 successes (12/7, p = 0.36) with objects lost 21 vs 46; on the 83 development repose cells 30 vs a2rk 28 (2/0). The edge cost removes about half of the object losses on the development matrix, but the saved trials mostly end as other failures, so the success gain is not significant there; it was not run on the core. Next: a3e vs a2rk on untouched seeds, paired, as the first experiment of the next phase.
5. **Stage-B losses of the staged controller (repose/yaw: 21 of 84 failures reach the orientation and then fail the position stage, 9 of them by leaving the workspace; 20 oscillate between stages).** Hypothesis: the joint cost again trades the parts in stage B; a3d / a3p tested two bounded alternatives (orientation-favouring weight; position goal with an orientation-keeping cost): null and level (111 vs 104 of 339, p = 0.44). Rebalancing the stage-B cost is exhausted; the remaining losses are in the yaw stage itself (78 of a3p's repose failures end in stage A) and objects pushed off the table (65).
6. **Lever class (168 core face tasks).** Out of scope for this phase; needs a non-convex tool collision model or an edge-contact lever primitive (Phase 2.15 wedge primitive was 64.8 %, level).

## 6. Representative clips

Mode mosaic `results/phase_3_5/videos/modes/mosaic.mp4` (copy: `interesting_results/305/modes/`; 4 slots × 9 panels = 36 counted episodes, QA 150/150): panels 1–3 complete support → rotate → release → settle sequences without a recovery (e.g. `o_tete_id_rot_01`, knife :g0 · wall · reorie face · success), panels 4–6 contact lost → recovered → release (e.g. `o_tete_id_pose_24`, toy airplane as the tool on a step, repose yaw, failure), panels 7–9 skill aborted (e.g. `o_tete_none_rot_07`, scissors as the tool, no fixture, reorientation with a face change; the MPC then succeeded). Paired failure examples against the baseline: compare mosaic `results/phase_3_5/videos/compare/mosaic.mp4` (rows = same task; the first rows are tasks the final controller wins and the baseline loses, then the reverse). Record fields: `planner.skill.events` (stage changes, aborts, recoveries, force steps), `log.skill` (stage per tick), `log.eR` (orientation error per tick).

## 7. Infrastructure failures (fixed)

Attachment v1 angular drift (median 2.4°, > 10° in 19 % of trials) → inertia floor, all runs restarted 13:45 and v1 archived under `eval_v1/`, `play_v1/`; queue starvation with a shared `--global-prefix` → per-queue caps; a mis-read clock in the early RUN_LOG entries → corrected; unguarded test processes taking 7 cores → all tests via `scripts/guard/launch.sh --wait`.
