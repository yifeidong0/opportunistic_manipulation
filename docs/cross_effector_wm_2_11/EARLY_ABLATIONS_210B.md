# Phase 2.10b early ablations: episode cap and scored proposals

Updated 2026-11-04 18:52 CET. Development panel `MANIFEST_210B_dev.json` (144 trials: in-domain = training objects x 2.10 training tools x none / training-recipe fixture; development OOD = 3 development objects x 3 tools unseen by the 2.10 world model x none / development-OOD fixture; reorientation and repose 14 per cell, reposition 8). All trials valid by the controller-free check. Controller: the Phase 2.10 frozen controller (`ours210`: c5w world model + 2.10 planner, 24 scored proposals) under the 2.10b protocol (random stable goals, 30 deg / 3 cm, stop at the validated success). Counts are successes / trials (95 % Wilson interval).

## Episode cap 300 / 400 / 600 / 800 control ticks

One 800-tick run, read at each cap: the controller's decisions never use the cap and a trial stops at its validated success, so the outcome under cap T is success by tick T. Check: a separate 300-tick run of 24 trials reproduced 24 outcomes and success ticks exactly. Trials finished: 140 of 144 (partial).

| Group | 300 | 400 | 600 | 800 |
|---|---|---|---|---|
| all | 64/140 (45.7 %, 37.7-54.0) | 67/140 (47.9 %, 39.8-56.1) | 76/140 (54.3 %, 46.0-62.3) | 78/140 (55.7 %, 47.4-63.7) |
| ID | 31/72 (43.1 %, 32.3-54.6) | 32/72 (44.4 %, 33.5-55.9) | 37/72 (51.4 %, 40.1-62.6) | 38/72 (52.8 %, 41.4-63.9) |
| OOD | 33/68 (48.5 %, 37.1-60.2) | 35/68 (51.5 %, 39.8-62.9) | 39/68 (57.4 %, 45.5-68.4) | 40/68 (58.8 %, 47.0-69.7) |
| reorientation | 25/56 (44.6 %, 32.4-57.6) | 25/56 (44.6 %, 32.4-57.6) | 27/56 (48.2 %, 35.7-61.0) | 27/56 (48.2 %, 35.7-61.0) |
| reposition | 25/32 (78.1 %, 61.2-89.0) | 26/32 (81.2 %, 64.7-91.1) | 28/32 (87.5 %, 71.9-95.0) | 29/32 (90.6 %, 75.8-96.8) |
| repose | 14/52 (26.9 %, 16.8-40.3) | 16/52 (30.8 %, 19.9-44.3) | 21/52 (40.4 %, 28.2-53.9) | 22/52 (42.3 %, 29.9-55.8) |
| no fixture | 36/72 (50.0 %, 38.7-61.3) | 37/72 (51.4 %, 40.1-62.6) | 45/72 (62.5 %, 51.0-72.8) | 47/72 (65.3 %, 53.8-75.2) |
| fixture | 28/68 (41.2 %, 30.3-53.0) | 30/68 (44.1 %, 32.9-55.9) | 31/68 (45.6 %, 34.3-57.3) | 31/68 (45.6 %, 34.3-57.3) |

Success rate (%) by tick, every 50 ticks from 0 to 800: [0.0, 7.1, 27.9, 39.3, 42.9, 45.0, 45.7, 47.1, 47.9, 49.3, 50.0, 52.1, 54.3, 54.3, 55.7, 55.7, 55.7]; area under the curve (mean) 42.9 %. Successful trials: median 101.5 ticks, 90th percentile 472.79999999999984. Failures that reach 800 ticks: 33.6 % of trials; safety stops: 15. Mean simulated ticks per trial under each cap: {'300': 203.6, '400': 251.9, '600': 333.8, '800': 402.9}; mean wall time per trial at 800: 94.8 s.

## Scored proposals K = 24 / 48 / 96 / 192 (600 ticks)

Same generator, world model, outcome model, horizon and execution; the cheap pool before the inverse-kinematics filter is 1.5 K (K = 24: 36). Paired with K = 24 on the same trials (K = 24 read from the 800-tick run at 600).

| K | trials | success | ID | OOD | reorientation | reposition | repose | paired vs K=24 (points, 95 % CI) | only K / only 24 | planning ms per call | wall s per trial | successes per wall hour |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 140 (partial) | 76/140 (54.3 %, 46.0-62.3) | 37/72 (51.4 %, 40.1-62.6) | 39/68 (57.4 %, 45.5-68.4) | 27/56 (48.2 %, 35.7-61.0) | 28/32 (87.5 %, 71.9-95.0) | 21/52 (40.4 %, 28.2-53.9) | 0.0 [0.0, 0.0] | 0 / 0 | 374.0 | 94.8 | 20.62 |
| 48 | 140 (partial) | 73/140 (52.1 %, 43.9-60.2) | 35/72 (48.6 %, 37.4-59.9) | 38/68 (55.9 %, 44.1-67.1) | 28/56 (50.0 %, 37.3-62.7) | 28/32 (87.5 %, 71.9-95.0) | 17/52 (32.7 %, 21.5-46.2) | -2.1 [-8.6, 4.3] | 9 / 12 | 699.0 | 130.4 | 14.4 |
| 96 | 140 (partial) | 82/140 (58.6 %, 50.3-66.4) | 38/72 (52.8 %, 41.4-63.9) | 44/68 (64.7 %, 52.8-75.0) | 30/56 (53.6 %, 40.7-66.0) | 30/32 (93.8 %, 79.9-98.3) | 22/52 (42.3 %, 29.9-55.8) | 4.3 [-2.1, 11.4] | 16 / 10 | 1187.0 | 222.2 | 9.49 |
| 192 | 140 (partial) | 83/140 (59.3 %, 51.0-67.1) | 42/72 (58.3 %, 46.8-69.0) | 41/68 (60.3 %, 48.4-71.1) | 34/56 (60.7 %, 47.6-72.4) | 30/32 (93.8 %, 79.9-98.3) | 19/52 (36.5 %, 24.8-50.1) | 5.0 [-2.1, 11.4] | 15 / 8 | 1801.0 | 323.5 | 6.6 |

Large-scale default stays 600 ticks unless the user changes it. A K is adopted only if it beats K = 24 on paired trials beyond noise at acceptable compute; otherwise the smaller K is kept with this table as the reason.
