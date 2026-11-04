# Phase 2.10b early ablations: episode cap and scored proposals

Updated 2026-11-04 14:51 CET. Development panel `MANIFEST_210B_dev.json` (144 trials: in-domain = training objects x 2.10 training tools x none / training-recipe fixture; development OOD = 3 development objects x 3 tools unseen by the 2.10 world model x none / development-OOD fixture; reorientation and repose 14 per cell, reposition 8). All trials valid by the controller-free check. Controller: the Phase 2.10 frozen controller (`ours210`: c5w world model + 2.10 planner, 24 scored proposals) under the 2.10b protocol (random stable goals, 30 deg / 3 cm, stop at the validated success). Counts are successes / trials (95 % Wilson interval).

## Episode cap 300 / 400 / 600 / 800 control ticks

One 800-tick run, read at each cap: the controller's decisions never use the cap and a trial stops at its validated success, so the outcome under cap T is success by tick T. Check: a separate 300-tick run of 24 trials reproduced 24 outcomes and success ticks exactly. Trials finished: 139 of 144 (partial).

| Group | 300 | 400 | 600 | 800 |
|---|---|---|---|---|
| all | 64/139 (46.0 %, 38.0-54.3) | 67/139 (48.2 %, 40.1-56.4) | 76/139 (54.7 %, 46.4-62.7) | 78/139 (56.1 %, 47.8-64.1) |
| ID | 31/72 (43.1 %, 32.3-54.6) | 32/72 (44.4 %, 33.5-55.9) | 37/72 (51.4 %, 40.1-62.6) | 38/72 (52.8 %, 41.4-63.9) |
| OOD | 33/67 (49.3 %, 37.7-60.9) | 35/67 (52.2 %, 40.5-63.7) | 39/67 (58.2 %, 46.3-69.3) | 40/67 (59.7 %, 47.7-70.6) |
| reorientation | 25/55 (45.5 %, 33.0-58.5) | 25/55 (45.5 %, 33.0-58.5) | 27/55 (49.1 %, 36.4-61.9) | 27/55 (49.1 %, 36.4-61.9) |
| reposition | 25/32 (78.1 %, 61.2-89.0) | 26/32 (81.2 %, 64.7-91.1) | 28/32 (87.5 %, 71.9-95.0) | 29/32 (90.6 %, 75.8-96.8) |
| repose | 14/52 (26.9 %, 16.8-40.3) | 16/52 (30.8 %, 19.9-44.3) | 21/52 (40.4 %, 28.2-53.9) | 22/52 (42.3 %, 29.9-55.8) |
| no fixture | 36/72 (50.0 %, 38.7-61.3) | 37/72 (51.4 %, 40.1-62.6) | 45/72 (62.5 %, 51.0-72.8) | 47/72 (65.3 %, 53.8-75.2) |
| fixture | 28/67 (41.8 %, 30.7-53.7) | 30/67 (44.8 %, 33.5-56.6) | 31/67 (46.3 %, 34.9-58.1) | 31/67 (46.3 %, 34.9-58.1) |

Success rate (%) by tick, every 50 ticks from 0 to 800: [0.0, 7.2, 28.1, 39.6, 43.2, 45.3, 46.0, 47.5, 48.2, 49.6, 50.4, 52.5, 54.7, 54.7, 56.1, 56.1, 56.1]; area under the curve (mean) 43.3 %. Successful trials: median 101.5 ticks, 90th percentile 472.79999999999984. Failures that reach 800 ticks: 33.1 % of trials; safety stops: 15. Mean simulated ticks per trial under each cap: {'300': 202.9, '400': 250.8, '600': 331.9, '800': 400.1}; mean wall time per trial at 800: 92.6 s.

## Scored proposals K = 24 / 48 / 96 / 192 (600 ticks)

Same generator, world model, outcome model, horizon and execution; the cheap pool before the inverse-kinematics filter is 1.5 K (K = 24: 36). Paired with K = 24 on the same trials (K = 24 read from the 800-tick run at 600).

| K | trials | success | ID | OOD | reorientation | reposition | repose | paired vs K=24 (points, 95 % CI) | only K / only 24 | planning ms per call | wall s per trial | successes per wall hour |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 139 (partial) | 76/139 (54.7 %, 46.4-62.7) | 37/72 (51.4 %, 40.1-62.6) | 39/67 (58.2 %, 46.3-69.3) | 27/55 (49.1 %, 36.4-61.9) | 28/32 (87.5 %, 71.9-95.0) | 21/52 (40.4 %, 28.2-53.9) | 0.0 [0.0, 0.0] | 0 / 0 | 370.0 | 92.6 | 21.26 |
| 48 | 14 (partial) | 6/14 (42.9 %, 21.4-67.4) | 6/14 (42.9 %, 21.4-67.4) | - | 6/14 (42.9 %, 21.4-67.4) | - | - | -7.1 [-28.6, 14.3] | 1 / 2 | 562.0 | 109.5 | 14.1 |
| 96 | 12 (partial) | 6/12 (50.0 %, 25.4-74.6) | 6/12 (50.0 %, 25.4-74.6) | - | 6/12 (50.0 %, 25.4-74.6) | - | - | -8.3 [-33.3, 16.7] | 1 / 2 | 849.0 | 132.3 | 13.61 |
| 192 | 10 (partial) | 7/10 (70.0 %, 39.7-89.2) | 7/10 (70.0 %, 39.7-89.2) | - | 7/10 (70.0 %, 39.7-89.2) | - | - | 10.0 [-20.0, 50.0] | 2 / 1 | 1450.0 | 135.6 | 18.58 |

Large-scale default stays 600 ticks unless the user changes it. A K is adopted only if it beats K = 24 on paired trials beyond noise at acceptable compute; otherwise the smaller K is kept with this table as the reason.
