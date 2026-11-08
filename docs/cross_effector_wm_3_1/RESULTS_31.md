# Phase 3.1 results — physically grasped tools for play, world models and MPC

Updated 2026-11-08 01:46 CET. **Status: W31 trained; main matrix running (216 jobs); random control complete; frozen-relative control queued.** Built by `scripts/v31/page31.py` from the records on disk (commit 185ceea; grasp bank sha 5e266ebaf36c; manifest sha f1a807f59546). Plan: `PHASE_3_1_CLAUDE_EXECUTION_12H.md`; method: `METHOD_31.md`; decisions / run log: `RUN_LOG_31.md`; failures: `FAILURES_31.md`; handoff: `HANDOFF_31.md`.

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
Training data: 172,398 ticks, 3645 episodes, tools ['ycb:031_spoon', 'ycb:040_large_marker', 'ycb:042_adjustable_wrench'], objects ['036_wood_block', '061_foam_brick', 'Schleich_African_Black_Rhino']; wall 21 min. Regimes `*_frozen_rel` = the same checkpoint with the tool-relative increment clamped (inference ablation).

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


## 5. Closed-loop evaluation: physical grasp vs frozen tool × ID / OOD (same W31 checkpoint, same MPC, same seeds)
Manipulation SR requires the task criterion (30° / 3 cm, 3 settled ticks) and, in the physical condition, the tool still retained; task-only SR drops the retention requirement. ID = training grasp families on fresh starts / seeds; OOD = untouched held-out grasp families of the same tools (held-out configurations; see the separation column of the bank table). Acquisition failures are counted in the requested denominator and the end-to-end rate, never excluded silently. The frozen condition's retention is structurally guaranteed.

| condition × split | requested | acquisition failed | invalid start | manipulation SR (valid, retained) [95 % Wilson] | task-only SR (valid) | end-to-end SR over requested [95 %] |
|---|---|---|---|---|---|---|
| physical · ID (seen grasps) | 28 | 28 | 0 | 0/0 = 0.0 % [0.0, 0.0] | 0/0 = 0.0 % | 0/28 = 0.0 % [0.0, 12.1] |
| physical · all | 28 | 28 | 0 | 0/0 = 0.0 % [0.0, 0.0] | 0/0 = 0.0 % | 0/28 = 0.0 % [0.0, 12.1] |
| frozen · ID (seen grasps) | 28 | 28 | 0 | 0/0 = 0.0 % [0.0, 0.0] | 0/0 = 0.0 % | 0/28 = 0.0 % [0.0, 12.1] |
| frozen · all | 28 | 28 | 0 | 0/0 = 0.0 % [0.0, 0.0] | 0/0 = 0.0 % | 0/28 = 0.0 % [0.0, 12.1] |

| paired difference physical − frozen | n pairs (both valid) | Δ SR (pp) | discordant (physical only / frozen only) | McNemar p | rates physical / frozen |
|---|---|---|---|---|---|

| stratum | condition | valid | SR | drops | slip events (> 5 mm or > 10°) | mean peak force (N) |
|---|---|---|---|---|---|---|


### Model controls (preregistered quarter, physical execution)
| controller (physical execution, preregistered quarter) | n valid | SR | task-only SR | drops | paired Δ vs W31 on the same trials (pp, n) |
|---|---|---|---|---|---|
| w31_random | 58 | 37/58 = 63.8 % | 63.8 % | 9 | +nan (0) |


## 6. Videos
- `results/phase_3_1/videos/physical_grasp_integrity.mp4`
- `results/phase_3_1/videos/sametool_probe_base_clean.mp4`
- `results/phase_3_1/videos/sametool_probe_base_contacts.mp4`
- `results/phase_3_1/videos/sametool_probe_side_clean.mp4`
- `results/phase_3_1/videos/sametool_probe_side_contacts.mp4`
- `results/phase_3_1/videos/wmclip_smoke.mp4`

