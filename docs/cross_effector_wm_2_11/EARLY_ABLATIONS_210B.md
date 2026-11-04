# Phase 2.10b early ablations: episode cap and scored proposals

Updated 2026-11-04 20:01 CET. Development panel `MANIFEST_210B_dev.json` (144 trials: in-domain = training objects x 2.10 training tools x none / training-recipe fixture; development OOD = 3 development objects x 3 tools unseen by the 2.10 world model x none / development-OOD fixture; reorientation and repose 14 per cell, reposition 8). All trials valid by the controller-free check. Controller: the Phase 2.10 frozen controller (`ours210`: c5w world model + 2.10 planner, 24 scored proposals) under the 2.10b protocol (random stable goals, 30 deg / 3 cm, stop at the validated success). Counts are successes / trials (95 % Wilson interval).

## Episode cap 300 / 400 / 600 / 800 control ticks

One 800-tick run, read at each cap: the controller's decisions never use the cap and a trial stops at its validated success, so the outcome under cap T is success by tick T. Check: a separate 300-tick run of 28 trials reproduced 28 outcomes and success ticks exactly. Trials finished: 144 of 144.

| Group | 300 | 400 | 600 | 800 |
|---|---|---|---|---|
| all | 65/144 (45.1 %, 37.2-53.3) | 68/144 (47.2 %, 39.2-55.3) | 79/144 (54.9 %, 46.7-62.8) | 82/144 (56.9 %, 48.8-64.7) |
| ID | 31/72 (43.1 %, 32.3-54.6) | 32/72 (44.4 %, 33.5-55.9) | 37/72 (51.4 %, 40.1-62.6) | 38/72 (52.8 %, 41.4-63.9) |
| OOD | 34/72 (47.2 %, 36.1-58.6) | 36/72 (50.0 %, 38.7-61.3) | 42/72 (58.3 %, 46.8-69.0) | 44/72 (61.1 %, 49.6-71.5) |
| reorientation | 25/56 (44.6 %, 32.4-57.6) | 25/56 (44.6 %, 32.4-57.6) | 27/56 (48.2 %, 35.7-61.0) | 27/56 (48.2 %, 35.7-61.0) |
| reposition | 25/32 (78.1 %, 61.2-89.0) | 26/32 (81.2 %, 64.7-91.1) | 28/32 (87.5 %, 71.9-95.0) | 29/32 (90.6 %, 75.8-96.8) |
| repose | 15/56 (26.8 %, 17.0-39.6) | 17/56 (30.4 %, 19.9-43.3) | 24/56 (42.9 %, 30.8-55.9) | 26/56 (46.4 %, 34.0-59.3) |
| no fixture | 36/72 (50.0 %, 38.7-61.3) | 37/72 (51.4 %, 40.1-62.6) | 45/72 (62.5 %, 51.0-72.8) | 47/72 (65.3 %, 53.8-75.2) |
| fixture | 29/72 (40.3 %, 29.7-51.8) | 31/72 (43.1 %, 32.3-54.6) | 34/72 (47.2 %, 36.1-58.6) | 35/72 (48.6 %, 37.4-59.9) |

Success rate (%) by tick, every 50 ticks from 0 to 800: [0.0, 6.9, 27.8, 38.9, 42.4, 44.4, 45.1, 46.5, 47.2, 48.6, 50.0, 52.1, 54.9, 54.9, 56.2, 56.9, 56.9]; area under the curve (mean) 42.9 %. Successful trials: median 104.0 ticks, 90th percentile 540.8000000000002. Failures that reach 800 ticks: 32.6 % of trials; safety stops: 15. Mean simulated ticks per trial under each cap: {'300': 204.7, '400': 253.8, '600': 336.6, '800': 404.6}; mean wall time per trial at 800: 95.2 s.

## Scored proposals K = 24 / 48 / 96 / 192 (600 ticks)

Same generator, world model, outcome model, horizon and execution; the cheap pool before the inverse-kinematics filter is 1.5 K (K = 24: 36). Paired with K = 24 on the same trials (K = 24 read from the 800-tick run at 600).

| K | trials | success | ID | OOD | reorientation | reposition | repose | paired vs K=24 (points, 95 % CI) | only K / only 24 | planning ms per call | wall s per trial | successes per wall hour |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 144 | 79/144 (54.9 %, 46.7-62.8) | 37/72 (51.4 %, 40.1-62.6) | 42/72 (58.3 %, 46.8-69.0) | 27/56 (48.2 %, 35.7-61.0) | 28/32 (87.5 %, 71.9-95.0) | 24/56 (42.9 %, 30.8-55.9) | 0.0 [0.0, 0.0] | 0 / 0 | 376.0 | 95.2 | 20.74 |
| 48 | 144 | 77/144 (53.5 %, 45.3-61.4) | 35/72 (48.6 %, 37.4-59.9) | 42/72 (58.3 %, 46.8-69.0) | 28/56 (50.0 %, 37.3-62.7) | 28/32 (87.5 %, 71.9-95.0) | 21/56 (37.5 %, 26.0-50.6) | -1.4 [-7.6, 4.9] | 10 / 12 | 714.0 | 128.3 | 15.0 |
| 96 | 144 | 85/144 (59.0 %, 50.9-66.7) | 38/72 (52.8 %, 41.4-63.9) | 47/72 (65.3 %, 53.8-75.2) | 30/56 (53.6 %, 40.7-66.0) | 30/32 (93.8 %, 79.9-98.3) | 25/56 (44.6 %, 32.4-57.6) | 4.2 [-3.5, 11.1] | 17 / 11 | 1199.0 | 226.2 | 9.4 |
| 192 | 144 | 86/144 (59.7 %, 51.6-67.4) | 42/72 (58.3 %, 46.8-69.0) | 44/72 (61.1 %, 49.6-71.5) | 34/56 (60.7 %, 47.6-72.4) | 30/32 (93.8 %, 79.9-98.3) | 22/56 (39.3 %, 27.6-52.4) | 4.9 [-2.1, 11.1] | 16 / 9 | 1847.0 | 327.7 | 6.56 |

Large-scale default stays 600 ticks unless the user changes it. A K is adopted only if it beats K = 24 on paired trials beyond noise at acceptable compute; otherwise the smaller K is kept with this table as the reason.
