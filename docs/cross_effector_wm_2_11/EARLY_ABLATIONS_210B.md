# Phase 2.10b early ablations: episode cap and scored proposals

Updated 2026-11-04 14:34 CET. Development panel `MANIFEST_210B_dev.json` (144 trials: in-domain = training objects x 2.10 training tools x none / training-recipe fixture; development OOD = 3 development objects x 3 tools unseen by the 2.10 world model x none / development-OOD fixture; reorientation and repose 14 per cell, reposition 8). All trials valid by the controller-free check. Controller: the Phase 2.10 frozen controller (`ours210`: c5w world model + 2.10 planner, 24 scored proposals) under the 2.10b protocol (random stable goals, 30 deg / 3 cm, stop at the validated success). Counts are successes / trials (95 % Wilson interval).

## Episode cap 300 / 400 / 600 / 800 control ticks

One 800-tick run, read at each cap: the controller's decisions never use the cap and a trial stops at its validated success, so the outcome under cap T is success by tick T. Check: a separate 300-tick run of 16 trials reproduced 16 outcomes and success ticks exactly. Trials finished: 125 of 144 (partial).

| Group | 300 | 400 | 600 | 800 |
|---|---|---|---|---|
| all | 62/125 (49.6 %, 41.0-58.2) | 64/125 (51.2 %, 42.5-59.8) | 73/125 (58.4 %, 49.6-66.7) | 75/125 (60.0 %, 51.2-68.2) |
| ID | 31/72 (43.1 %, 32.3-54.6) | 32/72 (44.4 %, 33.5-55.9) | 37/72 (51.4 %, 40.1-62.6) | 38/72 (52.8 %, 41.4-63.9) |
| OOD | 31/53 (58.5 %, 45.1-70.7) | 32/53 (60.4 %, 46.9-72.4) | 36/53 (67.9 %, 54.5-78.9) | 37/53 (69.8 %, 56.5-80.5) |
| reorientation | 24/50 (48.0 %, 34.8-61.5) | 24/50 (48.0 %, 34.8-61.5) | 26/50 (52.0 %, 38.5-65.2) | 26/50 (52.0 %, 38.5-65.2) |
| reposition | 25/31 (80.6 %, 63.7-90.8) | 25/31 (80.6 %, 63.7-90.8) | 27/31 (87.1 %, 71.1-94.9) | 28/31 (90.3 %, 75.1-96.7) |
| repose | 13/44 (29.5 %, 18.2-44.2) | 15/44 (34.1 %, 21.9-48.9) | 20/44 (45.5 %, 31.7-59.9) | 21/44 (47.7 %, 33.8-62.1) |
| no fixture | 36/72 (50.0 %, 38.7-61.3) | 37/72 (51.4 %, 40.1-62.6) | 45/72 (62.5 %, 51.0-72.8) | 47/72 (65.3 %, 53.8-75.2) |
| fixture | 26/53 (49.1 %, 36.1-62.1) | 27/53 (50.9 %, 37.9-63.9) | 28/53 (52.8 %, 39.7-65.6) | 28/53 (52.8 %, 39.7-65.6) |

Success rate (%) by tick, every 50 ticks from 0 to 800: [0.0, 8.0, 30.4, 43.2, 46.4, 48.8, 49.6, 50.4, 51.2, 52.8, 53.6, 56.0, 58.4, 58.4, 60.0, 60.0, 60.0]; area under the curve (mean) 46.3 %. Successful trials: median 100.0 ticks, 90th percentile 489.6000000000005. Failures that reach 800 ticks: 28.0 % of trials; safety stops: 15. Mean simulated ticks per trial under each cap: {'300': 195.2, '400': 239.6, '600': 312.1, '800': 370.3}; mean wall time per trial at 800: 80.6 s.

## Scored proposals K = 24 / 48 / 96 / 192 (600 ticks)

Same generator, world model, outcome model, horizon and execution; the cheap pool before the inverse-kinematics filter is 1.5 K (K = 24: 36). Paired with K = 24 on the same trials (K = 24 read from the 800-tick run at 600).

| K | trials | success | ID | OOD | reorientation | reposition | repose | paired vs K=24 (points, 95 % CI) | only K / only 24 | planning ms per call | wall s per trial | successes per wall hour |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 125 (partial) | 73/125 (58.4 %, 49.6-66.7) | 37/72 (51.4 %, 40.1-62.6) | 36/53 (67.9 %, 54.5-78.9) | 26/50 (52.0 %, 38.5-65.2) | 27/31 (87.1 %, 71.1-94.9) | 20/44 (45.5 %, 31.7-59.9) | 0.0 [0.0, 0.0] | 0 / 0 | 351.0 | 80.6 | 26.07 |

Large-scale default stays 600 ticks unless the user changes it. A K is adopted only if it beats K = 24 on paired trials beyond noise at acceptable compute; otherwise the smaller K is kept with this table as the reason.
