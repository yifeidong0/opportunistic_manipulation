# Phase 3.1 results — physically grasped tools for play, world models and MPC

Updated 2026-11-08 08:33 CET. **Status: FINAL (matrix 03:30, controls 03:45, videos 04:50).** Built by `scripts/v31/page31.py` from the records on disk (commit 521db65; grasp bank sha 5e266ebaf36c; manifest sha f1a807f59546). Plan: `PHASE_3_1_CLAUDE_EXECUTION_12H.md`; method: `METHOD_31.md`; decisions / run log: `RUN_LOG_31.md`; failures: `FAILURES_31.md`; handoff: `HANDOFF_31.md`.

## 0. Key findings so far (verified numbers; see the sections for denominators)
- Main matrix (W31 + MPC, same trials, two attachment conditions): 432 physical and 432 frozen records of 432 requested each; acquisition failures 55 (physical) / 55 (frozen), invalid starts 75 / 82.
- ID (seen grasps): physical 84/125 = 67.2 % [58.6, 74.8] vs frozen 85/125 = 68.0 % [59.4, 75.5] on the same 125 valid pairs; paired Δ = -0.8 pp, discordant 8 / 9, McNemar p = 1.000; physical drops 9.
- OOD (held-out grasp families): physical 81/157 = 51.6 % [43.8, 59.3] vs frozen 85/157 = 54.1 % [46.3, 61.7] on the same 157 valid pairs; paired Δ = -2.5 pp, discordant 9 / 13, McNemar p = 0.523; physical drops 30.
- all: physical 165/282 = 58.5 % [52.7, 64.1] vs frozen 170/282 = 60.3 % [54.5, 65.8] on the same 282 valid pairs; paired Δ = -1.8 pp, discordant 17 / 22, McNemar p = 0.522; physical drops 39.
- Physical condition, retention: 42/302 valid trials dropped the tool; slip > 5 mm or > 10° in 133/302; task-only SR 176/302 vs manipulation SR (task AND retained) 176/302.
- W31 (held-out windows, h10, contact): object 10.6° / 1.02 cm; tool-in-hand 1.70 mm / 1.93° vs constant-relative baseline 1.54 mm / 1.88°; on slip windows (16 % of windows) 6.01 mm / 8.07° vs 6.12 mm / 8.25°: the learned tool-in-hand increment does not beat 'the tool stays put'.
- Control w31_random (random proposals, physical, preregistered quarter): 42/61 valid = 68.9 %; paired vs W31 on 59 common valid trials: Δ(W31 − control) = +11.9 pp.
- Control w31_frozenrel (constant-relative inference ablation, physical, preregistered quarter): 53/64 valid = 82.8 %; paired vs W31 on 62 common valid trials: Δ(W31 − control) = +0.0 pp.

## 1. Physical module and integrity gate
Dynamic tool actor retained by finger contact only (no weld, no attachment drive, no pose following in the physical condition); the scene's only drives are the gripper's two loop closures; open-and-drop, two-finger retention, transport, snapshot-restore (first replay within 0.36 mm, later replays exact) and substep force accounting are in `METHOD_31.md` / `RUN_LOG_31.md`; the integrity video is `results/phase_3_1/smoke/040_large_marker_transverse_0.030_0.00_physical.mp4` (close → lift → tilt / travel → 2 N tip load → push the cube 11 cm → open → fall).

## 2. Grasp bank (category-conditioned synthesis, physically certified)
| tool | proposed | geometry feasible | screened | acquired | hold ok | stable (transport ≤ 5 mm / 10°, ≥ 1 N) | clusters | affordance ok | chosen | train / dev / test | stable by family |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 040_large_marker | 1200 | 584 | 48 | 18 | 18 | 17 | 12 | 12 | 12 | 7 / 1 / 4 | {'transverse': 9, 'axial': 6, 'reversed': 2} |
| 031_spoon | 1200 | 543 | 48 | 22 | 22 | 16 | 16 | 16 | 12 | 6 / 3 / 3 | {'transverse': 7, 'axial': 5, 'reversed': 4} |
| 042_adjustable_wrench | 1200 | 534 | 48 | 18 | 17 | 12 | 12 | 12 | 12 | 6 / 3 / 3 | {'transverse': 3, 'axial': 5, 'reversed': 4} |

| grasp | family | station (m) | roll (°) | depth (m) | split | load ≥ (N) | torque ≥ (N·m) | exposed working | nearest training grasp (station frac / roll °) | separated |
|---|---|---|---|---|---|---|---|---|---|---|
| 040_large_marker:001 | axial | +0.011 | -34 | 0.016 | dev | 5.0 | 0.2 | 1.00 | 0.054 / 0.0 | False |
| 040_large_marker:002 | axial | +0.041 | -166 | 0.019 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 040_large_marker:018 | transverse | +0.002 | +40 | 0.000 | test | 5.0 | 0.2 | 1.00 | 0.123 / 0.0 | False |
| 040_large_marker:022 | transverse | +0.034 | +38 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 040_large_marker:033 | reversed | -0.045 | -49 | 0.000 | test | 5.0 | 0.2 | 0.98 | 0.508 / 0.0 | True |
| 040_large_marker:007 | axial | +0.032 | +133 | 0.021 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 040_large_marker:040 | transverse | -0.014 | -11 | 0.000 | test | 5.0 | 0.2 | 1.00 | 0.256 / 0.0 | True |
| 040_large_marker:044 | transverse | +0.017 | -27 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 040_large_marker:047 | axial | +0.050 | -144 | 0.037 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 040_large_marker:041 | transverse | -0.024 | +16 | 0.000 | test | 5.0 | 0.2 | 0.78 | 0.334 / 0.0 | True |
| 040_large_marker:021 | transverse | +0.045 | -59 | 0.000 | train | 2.0 | 0.2 | 1.00 | — / — | — |
| 040_large_marker:029 | axial | +0.047 | +46 | 0.016 | train | 2.0 | 0.2 | 1.00 | — / — | — |
| 031_spoon:000 | axial | +0.095 | -139 | 0.045 | test | 5.0 | 0.2 | 1.00 | 0.091 / 66.2 | True |
| 031_spoon:006 | reversed | -0.085 | -72 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 031_spoon:007 | reversed | -0.085 | -58 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 031_spoon:014 | transverse | +0.021 | -79 | 0.000 | test | 5.0 | 0.2 | 1.00 | 0.105 / 6.2 | True |
| 031_spoon:015 | transverse | -0.000 | -6 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 031_spoon:016 | transverse | +0.012 | +59 | 0.000 | dev | 5.0 | 0.2 | 1.00 | 0.062 / 39.6 | True |
| 031_spoon:025 | axial | +0.090 | -40 | 0.046 | dev | 5.0 | 0.2 | 1.00 | 0.066 / 17.6 | True |
| 031_spoon:026 | axial | +0.077 | +19 | 0.034 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 031_spoon:028 | axial | +0.088 | +173 | 0.015 | test | 5.0 | 0.2 | 1.00 | 0.058 / 114.4 | True |
| 031_spoon:034 | reversed | -0.024 | +49 | 0.000 | dev | 5.0 | 0.2 | 1.00 | 0.006 / 30.0 | True |
| 031_spoon:042 | transverse | +0.071 | +7 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 031_spoon:011 | reversed | -0.025 | -19 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 042_adjustable_wrench:000 | axial | +0.109 | -139 | 0.045 | dev | 5.0 | 0.2 | 1.00 | 0.026 / 70.6 | True |
| 042_adjustable_wrench:005 | axial | +0.101 | +169 | 0.018 | dev | 5.0 | 0.1 | 1.00 | 0.014 / 123.1 | True |
| 042_adjustable_wrench:006 | reversed | -0.051 | -66 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 042_adjustable_wrench:012 | transverse | +0.023 | +59 | 0.000 | test | 5.0 | 0.2 | 1.00 | 0.022 / 69.8 | True |
| 042_adjustable_wrench:021 | axial | +0.103 | -40 | 0.046 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 042_adjustable_wrench:022 | axial | +0.090 | +19 | 0.034 | test | 5.0 | 0.2 | 1.00 | 0.066 / 30.3 | True |
| 042_adjustable_wrench:026 | reversed | -0.030 | -29 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 042_adjustable_wrench:030 | transverse | +0.027 | -11 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 042_adjustable_wrench:034 | transverse | +0.074 | -52 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |
| 042_adjustable_wrench:045 | reversed | -0.079 | +42 | 0.000 | test | 5.0 | 0.2 | 1.00 | 0.009 / 53.2 | True |
| 042_adjustable_wrench:019 | axial | +0.104 | -152 | 0.044 | dev | 5.0 | 0.2 | 1.00 | 0.001 / 84.4 | True |
| 042_adjustable_wrench:043 | reversed | -0.077 | -68 | 0.000 | train | 5.0 | 0.2 | 1.00 | — / — | — |


### Acquisition of every bank grasp under the corrected servo (no object)
Every bank grasp re-acquired from the nest without an object (`scripts/v31/reacquire31.py`), under the corrected servo: 33/36 held through full-speed transport, 34/36 through the final half-speed transport.

| grasp | split | family | full-speed transport (01:50): acquired / retained / slip lift->ready (mm / °) | half-speed transport (final): acquired / retained / slip (mm / °) | realized vs requested after lift (mm / °) |
|---|---|---|---|---|---|
| 031_spoon:000 | test | axial | yes / yes / 0.2 / 0.1 | yes / yes / 0.2 / 0.1 | 6.5 / 13.4 |
| 031_spoon:006 | train | reversed | yes / yes / 0.2 / 0.2 | yes / yes / 0.3 / 0.2 | 33.0 / 18.1 |
| 031_spoon:007 | train | reversed | yes / yes / 0.5 / 0.3 | yes / yes / 0.6 / 0.3 | 20.2 / 15.6 |
| 031_spoon:011 | train | reversed | yes / yes / 1.1 / 8.4 | yes / yes / 1.1 / 7.7 | 6.7 / 31.9 |
| 031_spoon:014 | test | transverse | yes / yes / 0.1 / 0.2 | yes / yes / 0.1 / 0.2 | 18.8 / 15.9 |
| 031_spoon:015 | train | transverse | yes / yes / 0.0 / 0.0 | yes / yes / 0.0 / 0.0 | 8.8 / 11.5 |
| 031_spoon:016 | dev | transverse | yes / yes / 10.4 / 5.0 | yes / yes / 3.9 / 5.2 | 4.2 / 16.0 |
| 031_spoon:025 | dev | axial | yes / yes / 0.2 / 0.2 | yes / yes / 0.1 / 0.1 | 9.4 / 10.3 |
| 031_spoon:026 | train | axial | yes / yes / 1.6 / 0.1 | yes / yes / 1.6 / 0.1 | 9.1 / 11.8 |
| 031_spoon:028 | test | axial | yes / yes / 0.4 / 0.2 | yes / yes / 0.6 / 0.3 | 10.5 / 11.2 |
| 031_spoon:034 | dev | reversed | yes / yes / 3.4 / 5.9 | yes / yes / 3.2 / 5.4 | 3.0 / 33.5 |
| 031_spoon:042 | train | transverse | yes / yes / 0.0 / 0.1 | yes / yes / 0.1 / 0.1 | 12.9 / 11.8 |
| 040_large_marker:001 | dev | axial | yes / yes / 1.0 / 1.3 | yes / yes / 4.3 / 4.5 | 5.9 / 2.4 |
| 040_large_marker:002 | train | axial | yes / yes / 0.0 / 0.1 | yes / yes / 0.0 / 0.1 | 6.5 / 6.9 |
| 040_large_marker:007 | train | axial | yes / yes / 0.1 / 0.2 | yes / yes / 0.1 / 0.3 | 5.8 / 9.7 |
| 040_large_marker:018 | test | transverse | yes / yes / 21.0 / 10.6 | yes / yes / 18.6 / 5.6 | 5.9 / 6.2 |
| 040_large_marker:021 | train | transverse | yes / yes / 0.0 / 0.0 | yes / yes / 0.0 / 0.0 | 7.8 / 5.3 |
| 040_large_marker:022 | train | transverse | no (approach) | no (approach) | — |
| 040_large_marker:029 | train | axial | yes / yes / 0.2 / 0.1 | yes / yes / 0.3 / 0.4 | 6.4 / 6.9 |
| 040_large_marker:033 | test | reversed | yes / yes / 0.0 / 0.1 | yes / yes / 0.2 / 0.4 | 7.4 / 6.2 |
| 040_large_marker:040 | test | transverse | yes / yes / 0.1 / 0.0 | yes / yes / 0.1 / 0.0 | 6.0 / 1.2 |
| 040_large_marker:041 | test | transverse | yes / yes / 0.0 / 0.2 | yes / yes / 0.0 / 0.2 | 6.3 / 5.3 |
| 040_large_marker:044 | train | transverse | yes / yes / 0.2 / 0.1 | yes / yes / 0.2 / 0.0 | 7.0 / 5.1 |
| 040_large_marker:047 | train | axial | yes / yes / 1.4 / 2.4 | yes / yes / 2.5 / 3.0 | 1.9 / 6.6 |
| 042_adjustable_wrench:000 | dev | axial | yes / yes / 0.7 / 0.5 | yes / yes / 0.6 / 0.5 | 7.2 / 51.1 |
| 042_adjustable_wrench:005 | dev | axial | yes / yes / 0.8 / 4.6 | yes / yes / 1.7 / 3.7 | 12.1 / 94.6 |
| 042_adjustable_wrench:006 | train | reversed | yes / yes / 0.2 / 0.0 | yes / yes / 0.2 / 0.0 | 3.9 / 25.2 |
| 042_adjustable_wrench:012 | test | transverse | yes / NO / 237.2 / 127.3 | yes / yes / 2.6 / 13.0 | 4.7 / 24.1 |
| 042_adjustable_wrench:019 | dev | axial | yes / yes / 5.0 / 6.9 | yes / yes / 4.8 / 8.1 | 14.6 / 16.3 |
| 042_adjustable_wrench:021 | train | axial | yes / yes / 0.0 / 0.1 | yes / yes / 0.1 / 0.4 | 7.3 / 42.3 |
| 042_adjustable_wrench:022 | test | axial | yes / yes / 0.1 / 0.6 | yes / yes / 0.1 / 0.5 | 14.6 / 72.5 |
| 042_adjustable_wrench:026 | train | reversed | yes / yes / 0.5 / 0.7 | yes / yes / 0.5 / 0.7 | 10.8 / 69.6 |
| 042_adjustable_wrench:030 | train | transverse | yes / yes / 0.0 / 0.0 | yes / yes / 0.0 / 0.0 | 8.5 / 7.9 |
| 042_adjustable_wrench:034 | train | transverse | yes / yes / 0.5 / 0.9 | yes / yes / 0.3 / 0.5 | 5.0 / 33.6 |
| 042_adjustable_wrench:043 | train | reversed | yes / yes / 1.6 / 0.8 | yes / yes / 1.8 / 0.9 | 7.8 / 30.7 |
| 042_adjustable_wrench:045 | test | reversed | yes / NO / 297.1 / 117.7 | yes / NO / 354.5 / 133.2 | 21.8 / 46.4 |

## 3. Physical play
| tool | object | status | charged ticks | acquisition ticks | scenes | acquisitions ok / attempts | decisions | labelled branches | drops | scenes with 0 decisions |
|---|---|---|---|---|---|---|---|---|---|---|
| 031_spoon | 036_wood_block | COMPLETE | 17,633 | 590 | 7 | 6 / 8 | 48 | 330 | 25 | 2 |
| 031_spoon | 061_foam_brick | COMPLETE | 19,269 | 703 | 8 | 8 / 8 | 66 | 483 | 2 | 1 |
| 031_spoon | Schleich_African_Black_Rhino | COMPLETE | 20,772 | 611 | 7 | 7 / 7 | 68 | 515 | 3 | 0 |
| 040_large_marker | 036_wood_block | COMPLETE | 17,934 | 783 | 9 | 9 / 9 | 54 | 373 | 19 | 2 |
| 040_large_marker | 061_foam_brick | COMPLETE | 19,401 | 1,046 | 12 | 12 / 12 | 70 | 525 | 7 | 5 |
| 040_large_marker | Schleich_African_Black_Rhino | COMPLETE | 17,266 | 783 | 9 | 9 / 9 | 61 | 470 | 1 | 2 |
| 042_adjustable_wrench | 036_wood_block | COMPLETE | 19,415 | 435 | 5 | 5 / 5 | 43 | 342 | 3 | 0 |
| 042_adjustable_wrench | 061_foam_brick | COMPLETE | 19,272 | 698 | 8 | 8 / 8 | 73 | 507 | 46 | 0 |
| 042_adjustable_wrench | Schleich_African_Black_Rhino | COMPLETE | 17,917 | 611 | 7 | 7 / 7 | 64 | 460 | 11 | 0 |
| **all** | | | 168,879 | 6,260 | 72 | 71 / 73 | 547 | 4005 | 117 | |


## 4. World model W31 (dynamic tool)
Training data: 172,398 ticks, 3645 episodes, tools ['ycb:031_spoon', 'ycb:040_large_marker', 'ycb:042_adjustable_wrench'], objects ['036_wood_block', '061_foam_brick', 'Schleich_African_Black_Rhino']; wall 21 min. Regimes `*_frozen_rel` = the same checkpoint with the tool-relative increment clamped (inference ablation). Slip-conditioned regimes (`scripts/v31/wmslip31.py`): windows whose TRUE tool-in-hand pose changes by > 2 mm or > 3° over 10 ticks (3,377 of 21,371 validation windows = 15.8 %; median true change 0.10 mm, 90th percentile 3.4 mm / 3.6°), `noslip` = the rest.

| regime | horizon | target rotation (°) | target position (cm) | relative tool pose (mm / °) | constant-relative baseline (mm / °) | n |
|---|---|---|---|---|---|---|
| all | h1 | 1.07 | 0.10 | 0.21 / 0.25 | 0.20 / 0.25 | 1024 |
| all | h5 | 3.50 | 0.34 | 0.73 / 0.80 | 0.67 / 0.78 | 1024 |
| all | h10 | 6.35 | 0.61 | 1.22 / 1.46 | 1.11 / 1.42 | 1024 |
| contact | h1 | 2.22 | 0.20 | 0.42 / 0.49 | 0.41 / 0.49 | 1024 |
| contact | h5 | 7.41 | 0.68 | 1.16 / 1.39 | 1.09 / 1.37 | 1024 |
| contact | h10 | 10.56 | 1.02 | 1.70 / 1.93 | 1.54 / 1.88 | 1024 |
| all_frozen_rel | h1 | 1.07 | 0.10 | 0.20 / 0.25 | 0.20 / 0.25 | 1024 |
| all_frozen_rel | h5 | 3.50 | 0.34 | 0.67 / 0.78 | 0.67 / 0.78 | 1024 |
| all_frozen_rel | h10 | 6.35 | 0.61 | 1.11 / 1.42 | 1.11 / 1.42 | 1024 |
| contact_frozen_rel | h1 | 2.22 | 0.20 | 0.41 / 0.49 | 0.41 / 0.49 | 1024 |
| contact_frozen_rel | h5 | 7.41 | 0.68 | 1.09 / 1.37 | 1.09 / 1.37 | 1024 |
| contact_frozen_rel | h10 | 10.58 | 1.03 | 1.54 / 1.88 | 1.54 / 1.88 | 1024 |
| slip | h1 | 1.81 | 0.16 | 0.97 / 1.20 | 0.97 / 1.21 | 1024 |
| slip | h5 | 5.78 | 0.55 | 3.20 / 4.16 | 3.21 / 4.22 | 1024 |
| slip | h10 | 10.39 | 1.06 | 6.01 / 8.07 | 6.12 / 8.25 | 1024 |
| slip_frozen_rel | h1 | 1.81 | 0.16 | 0.97 / 1.21 | 0.97 / 1.21 | 1024 |
| slip_frozen_rel | h5 | 5.79 | 0.55 | 3.21 / 4.22 | 3.21 / 4.22 | 1024 |
| slip_frozen_rel | h10 | 10.39 | 1.06 | 6.12 / 8.25 | 6.12 / 8.25 | 1024 |
| noslip | h1 | 1.02 | 0.10 | 0.12 / 0.12 | 0.10 / 0.12 | 1024 |
| noslip | h5 | 3.08 | 0.29 | 0.27 / 0.25 | 0.19 / 0.21 | 1024 |
| noslip | h10 | 5.18 | 0.50 | 0.38 / 0.36 | 0.23 / 0.26 | 1024 |


## 5. Closed-loop evaluation: physical grasp vs frozen tool × ID / OOD (same W31 checkpoint, same MPC, same seeds)
Manipulation SR requires the task criterion (30° / 3 cm, 3 settled ticks) and, in the physical condition, the tool still retained; task-only SR drops the retention requirement. ID = training grasp families on fresh starts / seeds; OOD = untouched held-out grasp families of the same tools (held-out configurations; see the separation column of the bank table). Acquisition failures are counted in the requested denominator and the end-to-end rate, never excluded silently. The frozen condition's retention is structurally guaranteed.

| condition × split | requested | acquisition failed | invalid start | manipulation SR (valid, retained) [95 % Wilson] | task-only SR (valid) | end-to-end SR over requested [95 %] |
|---|---|---|---|---|---|---|
| physical · ID (seen grasps) | 216 | 47 | 35 | 91/134 = 67.9 % [59.6, 75.2] | 91/134 = 67.9 % | 110/216 = 50.9 % [44.3, 57.5] |
| physical · OOD (held-out grasp families) | 216 | 8 | 40 | 85/168 = 50.6 % [43.1, 58.1] | 85/168 = 50.6 % | 107/216 = 49.5 % [42.9, 56.2] |
| physical · all | 432 | 55 | 75 | 176/302 = 58.3 % [52.6, 63.7] | 176/302 = 58.3 % | 217/432 = 50.2 % [45.5, 54.9] |
| frozen · ID (seen grasps) | 216 | 47 | 38 | 88/131 = 67.2 % [58.7, 74.6] | 88/131 = 67.2 % | 113/216 = 52.3 % [45.7, 58.9] |
| frozen · OOD (held-out grasp families) | 216 | 8 | 44 | 89/164 = 54.3 % [46.6, 61.7] | 89/164 = 54.3 % | 112/216 = 51.9 % [45.2, 58.4] |
| frozen · all | 432 | 55 | 82 | 177/295 = 60.0 % [54.3, 65.4] | 177/295 = 60.0 % | 225/432 = 52.1 % [47.4, 56.8] |

| paired difference physical − frozen | n pairs (both valid) | Δ SR (pp) | discordant (physical only / frozen only) | McNemar p | rates physical / frozen |
|---|---|---|---|---|---|
| ID | 125 | -0.8 | 8 / 9 | 1.000 | 67.2 / 68.0 |
| OOD | 157 | -2.5 | 9 / 13 | 0.523 | 51.6 / 54.1 |
| all | 282 | -1.8 | 17 / 22 | 0.522 | 58.5 / 60.3 |

| stratum | condition | valid | SR | drops | slip events (> 5 mm or > 10°) | mean peak force (N) |
|---|---|---|---|---|---|---|
| family = reorientation | physical | 125 | 69/125 = 55 % | 19 | 56 | 40 |
| family = reorientation | frozen | 118 | 71/118 = 60 % | 0 | 16 | 35 |
| family = repose | physical | 83 | 25/83 = 30 % | 16 | 54 | 66 |
| family = repose | frozen | 87 | 24/87 = 28 % | 0 | 16 | 66 |
| family = reposition | physical | 94 | 82/94 = 87 % | 7 | 23 | 20 |
| family = reposition | frozen | 90 | 82/90 = 91 % | 0 | 7 | 22 |
| tool = 031_spoon | physical | 101 | 60/101 = 59 % | 11 | 51 | 31 |
| tool = 031_spoon | frozen | 99 | 65/99 = 66 % | 0 | 5 | 31 |
| tool = 040_large_marker | physical | 87 | 57/87 = 66 % | 7 | 18 | 44 |
| tool = 040_large_marker | frozen | 84 | 53/84 = 63 % | 0 | 8 | 42 |
| tool = 042_adjustable_wrench | physical | 114 | 59/114 = 52 % | 24 | 64 | 47 |
| tool = 042_adjustable_wrench | frozen | 112 | 59/112 = 53 % | 0 | 26 | 46 |
| object = 036_wood_block | physical | 94 | 51/94 = 54 % | 11 | 41 | 78 |
| object = 036_wood_block | frozen | 91 | 46/91 = 51 % | 0 | 12 | 62 |
| object = 061_foam_brick | physical | 103 | 64/103 = 62 % | 15 | 43 | 24 |
| object = 061_foam_brick | frozen | 102 | 65/102 = 64 % | 0 | 10 | 30 |
| object = Schleich_Afric | physical | 105 | 61/105 = 58 % | 16 | 49 | 24 |
| object = Schleich_Afric | frozen | 102 | 66/102 = 65 % | 0 | 17 | 30 |
| fixture = fixture | physical | 140 | 82/140 = 59 % | 26 | 72 | 47 |
| fixture = fixture | frozen | 139 | 86/139 = 62 % | 0 | 20 | 39 |
| fixture = none | physical | 162 | 94/162 = 58 % | 16 | 61 | 36 |
| fixture = none | frozen | 156 | 91/156 = 58 % | 0 | 19 | 41 |
| grasp = 031_spoon:000 | physical | 28 | 17/28 = 61 % | 3 | 13 | 20 |
| grasp = 031_spoon:000 | frozen | 27 | 17/27 = 63 % | 0 | 1 | 29 |
| grasp = 031_spoon:006 | physical | 22 | 14/22 = 64 % | 2 | 12 | 40 |
| grasp = 031_spoon:006 | frozen | 22 | 14/22 = 64 % | 0 | 3 | 39 |
| grasp = 031_spoon:014 | physical | 23 | 12/23 = 52 % | 3 | 12 | 22 |
| grasp = 031_spoon:014 | frozen | 23 | 13/23 = 57 % | 0 | 1 | 28 |
| grasp = 031_spoon:015 | physical | 28 | 17/28 = 61 % | 3 | 14 | 41 |
| grasp = 031_spoon:015 | frozen | 27 | 21/27 = 78 % | 0 | 0 | 30 |
| grasp = 040_large_marker:040 | physical | 28 | 18/28 = 64 % | 3 | 5 | 53 |
| grasp = 040_large_marker:040 | frozen | 27 | 17/27 = 63 % | 0 | 5 | 61 |
| grasp = 040_large_marker:041 | physical | 31 | 20/31 = 65 % | 2 | 6 | 42 |
| grasp = 040_large_marker:041 | frozen | 31 | 20/31 = 65 % | 0 | 3 | 45 |
| grasp = 040_large_marker:047 | physical | 28 | 19/28 = 68 % | 2 | 7 | 37 |
| grasp = 040_large_marker:047 | frozen | 26 | 16/26 = 62 % | 0 | 0 | 18 |
| grasp = 042_adjustable_wrench:006 | physical | 27 | 20/27 = 74 % | 2 | 16 | 25 |
| grasp = 042_adjustable_wrench:006 | frozen | 25 | 14/25 = 56 % | 0 | 1 | 46 |
| grasp = 042_adjustable_wrench:012 | physical | 31 | 4/31 = 13 % | 17 | 27 | 109 |
| grasp = 042_adjustable_wrench:012 | frozen | 30 | 5/30 = 17 % | 0 | 23 | 73 |
| grasp = 042_adjustable_wrench:021 | physical | 29 | 21/29 = 72 % | 1 | 7 | 11 |
| grasp = 042_adjustable_wrench:021 | frozen | 31 | 23/31 = 74 % | 0 | 2 | 27 |
| grasp = 042_adjustable_wrench:022 | physical | 27 | 14/27 = 52 % | 4 | 14 | 38 |
| grasp = 042_adjustable_wrench:022 | frozen | 26 | 17/26 = 65 % | 0 | 0 | 38 |


### Model controls (preregistered quarter, physical execution)
| controller (physical execution, preregistered quarter) | n valid | SR | task-only SR | drops | paired Δ vs W31 on the same trials (pp, n) |
|---|---|---|---|---|---|
| w31_frozenrel | 64 | 53/64 = 82.8 % | 82.8 % | 8 | +0.0 (62) |
| w31_random | 61 | 42/61 = 68.9 % | 68.9 % | 8 | +11.9 (59) |


### Same tool, six grasps: matched probe and closed-loop MPC
One tool (spoon), one object and start (trial g31_031_spoon-015_061_foam_bri_none_rot_00), six grasps declared in advance. Probe: identical commanded TOOL path for every grasp (stages lift / above / descend / push; 'reached' = servo within 6 mm / 6°; outcome 'pushed' = object displaced > 3 cm while retained). MPC: the same closed-loop controller and goal from the same start.

| mode | direction | grasp | split | family | outcome | object moved (cm) | max slip (mm / °) | drop tick | stages reached (residual mm / °) |
|---|---|---|---|---|---|---|---|---|---|
| probe | base | 031_spoon:000 | held_out | axial | DROP | 0.0 | 129 / 106 | 39 | lift:ok (4 / 0), above:x (282 / 96), descend:x (225 / 65) |
| probe | base | 031_spoon:006 | seen | reversed | DROP | 1.3 | 60 / 12 | 41 | lift:ok (5 / 0), above:ok (0 / 4), descend:x (39 / 2) |
| probe | base | 031_spoon:014 | held_out | transverse | DROP | 0.0 | 163 / 180 | 32 | lift:ok (4 / 0), above:x (298 / 4) |
| probe | base | 031_spoon:015 | seen | transverse | pushed | 7.3 | 1 / 3 | — | lift:ok (4 / 0), above:x (0 / 34), descend:x (24 / 2), push:ok (0 / 0) |
| probe | base | 031_spoon:026 | seen | axial | DROP | 0.0 | 192 / 152 | 99 | lift:ok (5 / 0), above:x (209 / 96), descend:x (326 / 126), push:x (370 / 129) |
| probe | base | 031_spoon:034 | dev | reversed | DROP | 1.7 | 316 / 143 | 64 | lift:x (9 / 2), above:x (104 / 60), descend:x (209 / 108) |
| probe | side | 031_spoon:000 | held_out | axial | no push | 0.0 | 0 / 0 | — | lift:ok (4 / 0), above:x (0 / 16), descend:x (54 / 2), push:x (54 / 3) |
| probe | side | 031_spoon:006 | seen | reversed | DROP | 0.0 | 70 / 8 | 33 | lift:ok (5 / 0), above:ok (0 / 4), descend:x (46 / 1) |
| probe | side | 031_spoon:014 | held_out | transverse | no push | 0.0 | 0 / 0 | — | lift:ok (4 / 0), above:x (4 / 66), descend:x (118 / 64), push:x (148 / 65) |
| probe | side | 031_spoon:015 | seen | transverse | pushed | 3.7 | 1 / 0 | — | lift:ok (4 / 0), above:x (0 / 18), descend:x (0 / 20), push:x (0 / 29) |
| probe | side | 031_spoon:026 | seen | axial | no push | 0.0 | 6 / 5 | — | lift:ok (5 / 0), above:x (329 / 49), descend:x (486 / 2), push:x (542 / 3) |
| probe | side | 031_spoon:034 | dev | reversed | pushed | 3.6 | 3 / 7 | — | lift:x (9 / 2), above:x (14 / 92), descend:x (29 / 88), push:x (35 / 100) |
| MPC (W31) | — | 031_spoon:000 | held_out | axial | SUCCESS | — | 1 / 2 | — | 43 actions, eR 20°, ep 0.0 cm |
| MPC (W31) | — | 031_spoon:006 | seen | reversed | SUCCESS | — | 3 / 2 | — | 25 actions, eR 20°, ep 0.0 cm |
| MPC (W31) | — | 031_spoon:014 | held_out | transverse | SUCCESS | — | 4 / 20 | — | 134 actions, eR 15°, ep 0.0 cm |
| MPC (W31) | — | 031_spoon:015 | seen | transverse | SUCCESS | — | 1 / 0 | — | 35 actions, eR 24°, ep 0.0 cm |
| MPC (W31) | — | 031_spoon:026 | seen | axial | SUCCESS | — | 1 / 0 | — | 25 actions, eR 20°, ep 0.0 cm |
| MPC (W31) | — | 031_spoon:034 | held_out | reversed | DROP | — | 28 / 38 | 259 | 259 actions, eR 51°, ep 0.0 cm |


## 6. Videos
- `results/phase_3_1/videos/mosaic_frozen_grasps_20min.mp4`
- `results/phase_3_1/videos/mosaic_physical_grasps_20min.mp4`
- `results/phase_3_1/videos/physical_grasp_integrity.mp4`
- `results/phase_3_1/videos/sametool_mpc_clean.mp4`
- `results/phase_3_1/videos/sametool_mpc_contacts.mp4`
- `results/phase_3_1/videos/sametool_probe_base_clean.mp4`
- `results/phase_3_1/videos/sametool_probe_base_contacts.mp4`
- `results/phase_3_1/videos/sametool_probe_side_clean.mp4`
- `results/phase_3_1/videos/sametool_probe_side_contacts.mp4`
- `results/phase_3_1/videos/wm_tool_object_prediction.mp4`
- `results/phase_3_1/videos/wmclip_smoke.mp4`

