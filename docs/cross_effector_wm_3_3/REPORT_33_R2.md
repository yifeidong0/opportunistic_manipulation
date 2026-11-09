# Phase 3.3 round 2 — one fixture at most, no thin-box-upright goals, world model retrained on cleaned data

Updated 2026-11-09 09:25 CET. **Status: FINAL (BENCH01 710/710 at 09:17).** Round-1 report: `REPORT_33.md`; log: `RUN_LOG_33.md` (round 2 section); tables: `RESULTS_33.md` §0.

## 1. Request and changes
User request (2026-11-09 06:35, 3 h): re-run with 0 or 1 fixture in the environment; remove goals that stand a thin lying box upright (both rules now in CLAUDE.md); debug and improve success; clean the world-model data, retrain and re-run; a new 3×3 video.
- **Benchmark BENCH01** = the Phase 3.2 benchmark trials with at most one fixture (438 two-fixture trials removed: corner, channel, gap) and without thin-box-upright goals (28 removed, geometric rule: thinnest / longest hull extent < 0.4 and goal rest pose ≥ 1.8× as tall as the start — in practice the cracker and pudding boxes stood on their sides): **710 trials** (seen 369, held-out 341), same scenes, so every comparison is paired with the Phase 3.2 and round-1 records.
- **Cleaned world-model data**: the play data without two-fixture scenes, cut at tool drops (902 episodes; after a drop the tool lies on the table), without physically implausible episodes (508: jumps > 3 cm or 45° per tick, object speed > 2 m/s, object off the table) and too-short remainders (584): 7,942 of 12,598 episodes, 386k of 607k ticks (`scripts/v33/clean33.py`). **W33c** = the W32 architecture trained from scratch on it (8,000 steps).
- **Debug candidate tested and rejected**: workspace keeping (predicted end position near the table edge costs; tool waypoints kept inside the arm workspace), aimed at the 41 lost objects and 15 workspace violations of a1 on BENCH01 — on the development set −2.8 pp on 109 pairs (removed workspace violations, did not reduce lost objects, more time-outs).
- **Round-2 method a1c** = round-1 method a1 (Phase 3.2 method + arc geometry fix) with W33c instead of W32; nothing else changed.

## 2. World model check
On held-out on-policy states (the practice set, never trained on by either model), W33c is not more accurate than W32: 22 practice trials with ≤ 1 fixture, object rotation / position error 1 s ahead in contact 7.66° / 0.70 cm vs 7.15° / 0.75 cm (all 29 trials 6.71° / 0.81 vs 6.44° / 0.83). Removing 36 % of the data did not buy accuracy on the states the planner visits.

## 3. Result
**Retraining the world model on cleaned data does not raise success: on BENCH01 the round-2 method a1c reaches 53.1 % against 54.0 % for the round-1 method a1 (paired −0.7 pp [−4.2, +3.1] on 454 trials, 35 / 38 discordant, p = 0.82) and 50.1 % for the Phase 3.2 method. The arc fix remains the only measured gain; 80 % is not reached.**

| split | Phase 3.2 method | a1 (round 1) | a1c (round 2) | a1c − a1, paired |
|---|---|---|---|---|
| seen grasps (ID) | 131/264 = 49.6 % | 139/261 = 53.3 % | 127/254 = 50.0 % | −2.9 pp [−8.0, +1.7], 238 pairs |
| held-out grasp families (OOD) | 117/231 = 50.6 % | 128/233 = 54.9 % | 135/239 = 56.5 % | +1.9 pp [−3.7, +6.9], 216 pairs |
| all | 248/495 = 50.1 % | 267/494 = 54.0 % | 262/493 = 53.1 % | −0.7 pp [−4.2, +3.1], 454 pairs |

Success over valid trials (30° / 3 cm, 3 settled ticks, tool held). By goal: reorientation with a face change 11.6 / 23.4 / 18.3 % (3.2 / a1 / a1c), yaw reorientation 69.4 / 76.5 / 76.2 %, repose with a face change 9.5 / 2.8 / 6.9 %, yaw repose 40.5 / 46.9 / 43.6 %, reposition 87.2 / 87.2 / 86.6 %. Failures on the 438 trials valid for all three: drops 57 / 52 / 50, time-outs 119 / 102 / 109, objects lost 27 / 37 / 34, TCP out of workspace 11 / 14 / 17. Removing the two-fixture scenes and the thin-box-upright goals moves the Phase 3.2 baseline from 48.9 % to 50.1 % and a1 from 52.0 % to 54.0 %: the excluded trials were not the main source of failures.

The mosaic below shows 198 distinct a1c episodes (no blanks): six seen-grasp panels and three held-out panels, task types mixed, first two thirds of every panel successes.

## 4. Limits and next steps
- The data cleaning removed 36 % of the ticks (mostly two-fixture scenes) and the model became neither more accurate on the planner's states nor more useful in closed loop; the world model's error is not reduced by cleaner or more targeted subsets of the same play data. A different data source (on-policy MPC experience at scale, or a tactile / contact-state input) is the next world-model step.
- The remaining failures are the same as in round 1: face changes (time-outs) and tool drops; the arc execution still loses contact after the first touch (round-1 report §5–6: contact-closed arc execution, blocker-assisted tipping, grip re-seating).
- One debug candidate (workspace keeping) was tested on the development set and rejected; no other mechanism was added in round 2. The round-2 mosaic was built from the first 570 of the 710 records (shuffled run order; all episodes are final counted trials).
