# Phase 2.10 failures

Updated 2026-11-04 05:15 CET. Official matrix, both controllers, final. Classes are the first matching rule of `scripts/v210/failures210.py` (invalid start; success; object lost; safety stop; no contact; close but not held = every masked part within tolerance at some tick but never 3 ticks at rest; flip never tipped = a flip goal whose gravity direction never turned more than 30°; tipped to the wrong pose = the support changed but the final orientation is more than 30° off; turn knocked over = the support had to stay but the gravity direction turned more than 30°; position not reached = orientation within tolerance at the end, position not; no progress = best masked error above 80 % of the initial; other). Tables: `FAILURES_210.json` (`scripts/v210/failures_report.py`).

## Summary

Of 1,440 official trials ours fails 543 valid trials and the baseline 567. The largest class for both is a turn about the vertical that knocks the object over (146 each): tall or narrow objects tip when the planner pushes high on them to turn them. Next are flips: 98 (ours) and 115 (baseline) never tip, and 75 / 82 tip into the wrong pose. Ours has fewer stuck trials (no progress 4 against 20, from the fixture sweep) and more near misses (close but not held 50 against 29) and losses (34 against 22, from faster, more translational pushes). Failures concentrate in repose (300 of ours' 543), where both parts must hold at once, and nearly every failed trial ends at the 300-tick limit with partial progress.

## Diagnosis with evidence

1. **Turns that tip the object (146 + 146).** Reorientation turns of 180° succeed 57 % (ours) and repose turns of 180° 22 %; the class is as frequent for both controllers, so neither the world model nor the proposals changed it. Owner hypothesis: lever pushes high on the object are chosen because the models under-predict the tip on tall objects; test: a support-keeping proposal set (low pushes, two-point turns) on the shadow suite's turn decisions, judged by coverage before ranking.
2. **Flips that never tip or tip wrong (173 ours).** The shadow suite shows that only about 30 % of flip decision sets contain any proposal that flips the object within tolerance, and the privileged simulator ranking solves flips only slightly more often than the learned ranking: coverage of the proposal set, not ranking, limits flips.
3. **Repose (300 failures of 543).** The position part is usually reached and the orientation part not (development analysis: final orientation error about 90°, position about 7 cm); twist-ranked proposals raised repose with a flip from 23 to 34 of about 150, the only significant official gain.
4. **Fixtures.** No progress drops from 20 to 4 with the fixture sweep; failures in OOD fixture layouts are not more frequent than in in-domain ones (ours 275/459 succeed in OOD layouts against 265/459 in in-domain ones).
5. **Unseen tools and objects.** Failure mix on test objects and test tools matches the in-domain mix; success drops by about 4–8 points with the held-out axes (63.6 % in-domain, 55.8 % with all three held out), with no new failure class.

## Tables

#### ours

| Group | success | flip never tipped | tipped to the wrong pose | turn knocked over | position not reached | close but not held | no progress | object lost | safety stop | no contact | other | invalid start |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 835 | 98 | 75 | 146 | 35 | 50 | 4 | 34 | 21 | 1 | 79 | 62 |
| family=reorientation | 277 | 47 | 33 | 50 | 0 | 11 | 0 | 12 | 6 | 1 | 19 | 24 |
| family=repose | 152 | 51 | 42 | 96 | 35 | 27 | 0 | 15 | 10 | 0 | 35 | 17 |
| family=reposition | 406 | 0 | 0 | 0 | 0 | 12 | 4 | 7 | 5 | 0 | 25 | 21 |
| fixtures=id | 265 | 25 | 31 | 47 | 14 | 23 | 4 | 6 | 3 | 1 | 40 | 21 |
| fixtures=none | 295 | 34 | 21 | 40 | 9 | 17 | 0 | 14 | 13 | 0 | 17 | 20 |
| fixtures=ood | 275 | 39 | 23 | 59 | 12 | 10 | 0 | 14 | 5 | 0 | 22 | 21 |
| reorientation|fixtures=id | 93 | 11 | 11 | 17 | 0 | 6 | 0 | 2 | 1 | 1 | 10 | 8 |
| reorientation|fixtures=none | 96 | 18 | 12 | 13 | 0 | 2 | 0 | 3 | 3 | 0 | 4 | 9 |
| reorientation|fixtures=ood | 88 | 18 | 10 | 20 | 0 | 3 | 0 | 7 | 2 | 0 | 5 | 7 |
| reorientation|flip | 55 | 47 | 33 | 0 | 0 | 2 | 0 | 5 | 3 | 1 | 0 | 10 |
| reorientation|yaw180 | 85 | 0 | 0 | 37 | 0 | 4 | 0 | 4 | 3 | 0 | 16 | 7 |
| reorientation|yaw90 | 137 | 0 | 0 | 13 | 0 | 5 | 0 | 3 | 0 | 0 | 3 | 7 |
| repose|fixtures=id | 47 | 14 | 20 | 30 | 14 | 11 | 0 | 1 | 2 | 0 | 15 | 6 |
| repose|fixtures=none | 61 | 16 | 9 | 27 | 9 | 10 | 0 | 9 | 8 | 0 | 7 | 4 |
| repose|fixtures=ood | 44 | 21 | 13 | 39 | 12 | 6 | 0 | 5 | 0 | 0 | 13 | 7 |
| repose|flip | 34 | 51 | 42 | 0 | 11 | 6 | 0 | 3 | 3 | 0 | 0 | 6 |
| repose|yaw180 | 33 | 0 | 0 | 54 | 14 | 11 | 0 | 6 | 6 | 0 | 29 | 3 |
| repose|yaw90 | 85 | 0 | 0 | 42 | 10 | 10 | 0 | 6 | 1 | 0 | 6 | 8 |
| reposition|fixtures=id | 125 | 0 | 0 | 0 | 0 | 6 | 4 | 3 | 0 | 0 | 15 | 7 |
| reposition|fixtures=none | 138 | 0 | 0 | 0 | 0 | 5 | 0 | 2 | 2 | 0 | 6 | 7 |
| reposition|fixtures=ood | 143 | 0 | 0 | 0 | 0 | 1 | 0 | 2 | 3 | 0 | 4 | 7 |
| target=test | 402 | 50 | 41 | 79 | 17 | 26 | 3 | 20 | 13 | 0 | 44 | 25 |
| target=train | 433 | 48 | 34 | 67 | 18 | 24 | 1 | 14 | 8 | 1 | 35 | 37 |
| tool=test | 403 | 53 | 35 | 61 | 21 | 29 | 2 | 19 | 12 | 1 | 45 | 39 |
| tool=train | 432 | 45 | 40 | 85 | 14 | 21 | 2 | 15 | 9 | 0 | 34 | 23 |

#### base29

| Group | success | flip never tipped | tipped to the wrong pose | turn knocked over | position not reached | close but not held | no progress | object lost | safety stop | no contact | other | invalid start |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 822 | 115 | 82 | 146 | 38 | 29 | 20 | 22 | 24 | 3 | 88 | 51 |
| family=reorientation | 283 | 53 | 32 | 54 | 0 | 9 | 3 | 4 | 7 | 2 | 17 | 16 |
| family=repose | 136 | 62 | 50 | 92 | 38 | 9 | 3 | 15 | 13 | 1 | 42 | 19 |
| family=reposition | 403 | 0 | 0 | 0 | 0 | 11 | 14 | 3 | 4 | 0 | 29 | 16 |
| fixtures=id | 252 | 36 | 27 | 50 | 13 | 11 | 14 | 2 | 11 | 2 | 41 | 21 |
| fixtures=none | 295 | 36 | 31 | 48 | 9 | 9 | 0 | 9 | 9 | 1 | 18 | 15 |
| fixtures=ood | 275 | 43 | 24 | 48 | 16 | 9 | 6 | 11 | 4 | 0 | 29 | 15 |
| reorientation|fixtures=id | 89 | 15 | 10 | 17 | 0 | 5 | 2 | 0 | 2 | 1 | 11 | 8 |
| reorientation|fixtures=none | 96 | 19 | 12 | 18 | 0 | 3 | 0 | 1 | 4 | 1 | 2 | 4 |
| reorientation|fixtures=ood | 98 | 19 | 10 | 19 | 0 | 1 | 1 | 3 | 1 | 0 | 4 | 4 |
| reorientation|flip | 56 | 53 | 32 | 0 | 0 | 2 | 0 | 2 | 4 | 2 | 0 | 5 |
| reorientation|yaw180 | 88 | 0 | 0 | 33 | 0 | 6 | 3 | 2 | 3 | 0 | 14 | 7 |
| reorientation|yaw90 | 139 | 0 | 0 | 21 | 0 | 1 | 0 | 0 | 0 | 0 | 3 | 4 |
| repose|fixtures=id | 44 | 21 | 17 | 33 | 13 | 1 | 1 | 1 | 7 | 1 | 14 | 7 |
| repose|fixtures=none | 49 | 17 | 19 | 30 | 9 | 5 | 0 | 8 | 4 | 0 | 12 | 7 |
| repose|fixtures=ood | 43 | 24 | 14 | 29 | 16 | 3 | 2 | 6 | 2 | 0 | 16 | 5 |
| repose|flip | 23 | 62 | 50 | 0 | 8 | 1 | 0 | 3 | 1 | 0 | 0 | 8 |
| repose|yaw180 | 35 | 0 | 0 | 54 | 16 | 2 | 1 | 5 | 6 | 0 | 31 | 6 |
| repose|yaw90 | 78 | 0 | 0 | 38 | 14 | 6 | 2 | 7 | 6 | 1 | 11 | 5 |
| reposition|fixtures=id | 119 | 0 | 0 | 0 | 0 | 5 | 11 | 1 | 2 | 0 | 16 | 6 |
| reposition|fixtures=none | 150 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 4 | 4 |
| reposition|fixtures=ood | 134 | 0 | 0 | 0 | 0 | 5 | 3 | 2 | 1 | 0 | 9 | 6 |
| target=test | 399 | 54 | 48 | 70 | 23 | 20 | 13 | 12 | 12 | 0 | 45 | 24 |
| target=train | 423 | 61 | 34 | 76 | 15 | 9 | 7 | 10 | 12 | 3 | 43 | 27 |
| tool=test | 403 | 60 | 36 | 69 | 18 | 18 | 14 | 12 | 13 | 2 | 49 | 26 |
| tool=train | 419 | 55 | 46 | 77 | 20 | 11 | 6 | 10 | 11 | 1 | 39 | 25 |
