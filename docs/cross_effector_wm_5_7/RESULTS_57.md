# Phase 5.7 results (generated)

Generated 2026-11-27 13:38 CET by scripts/v57/res57.py from trial records. Success = final rotation error ≤ 15° (reposition ≤ 45°) and COM error ≤ 3 cm when scored, after a 30-tick hold, object not lost. Partial = not all trials finished.

## 1. Dev55 minimal recipe (development set, 72 trials)

Dev55 (72 trials; development data). Every D_* arm runs the final Ours 5.6 controller at the original budget (24 decisions, reachability check, refinement candidates, hinge cost, 2x pool, stop) with a different model; every P_* arm uses C_all with one component removed.

| Arm | Success | Reorient | Reposition | Repose | Lost | vs reference (arm-only / ref-only) | Training candidates | Params | Natural AP | Top-1 |
|---|---|---|---|---|---|---|---|---|---|---|
| Ours 5.6, 24 decisions + stop (reference, C_all) | 58/72 | 22/24 | 23/24 | 13/24 | 3 | 0 / 0 | – | – | – | – |
| C_all, Phase 5.5b controller | 37/72 | 17/24 | 17/24 | 3/24 | 7 | 2 / 23 | – | – | – | – |
| D_DIT_a | 62/72 | 22/24 | 24/24 | 16/24 | 2 | 9 / 5 | 90206 | 2886090 | 0.33 | 0.60 |
| D_F05 | 36/72 | 14/24 | 16/24 | 6/24 | 11 | 4 / 26 | 4938 | 2761926 | 0.19 | 0.52 |
| D_F10 | 42/72 | 15/24 | 19/24 | 8/24 | 9 | 2 / 18 | 9080 | 2761926 | 0.22 | 0.53 |
| D_F25 | 52/72 | 19/24 | 21/24 | 12/24 | 6 | 7 / 13 | 22451 | 2761926 | 0.26 | 0.59 |
| D_F50 | 54/72 | 22/24 | 22/24 | 10/24 | 4 | 3 / 7 | 45108 | 2761926 | 0.36 | 0.60 |
| D_Hl | 59/72 | 22/24 | 23/24 | 14/24 | 5 | 5 / 4 | 90206 | 11818182 | 0.38 | 0.62 |
| D_Hs | 58/72 | 22/24 | 24/24 | 12/24 | 3 | 8 / 8 | 90206 | 346182 | 0.39 | 0.58 |
| D_M1 | 56/72 | 22/24 | 22/24 | 12/24 | 4 | 4 / 6 | 90206 | 920642 | 0.38 | 0.57 |
| D_S_old | 52/72 | 17/24 | 23/24 | 12/24 | 6 | 3 / 9 | 19949 | 2761926 | 0.24 | 0.56 |
| D_S_seek | 40/72 | 14/24 | 21/24 | 5/24 | 15 | 3 / 21 | 52907 | 2761926 | 0.21 | 0.56 |
| D_S_teacher | 55/72 | 20/24 | 22/24 | 13/24 | 5 | 5 / 8 | 37299 | 2761926 | 0.28 | 0.62 |
| P_nohinge | 57/72 | 22/24 | 23/24 | 12/24 | 3 | 1 / 2 | – | – | – | – |
| P_nohinge_nokin | 52/72 | 20/24 | 21/24 | 11/24 | 4 | 2 / 8 | – | – | – | – |
| P_nohinge_norm | 51/72 | 20/24 | 23/24 | 8/24 | 4 | 1 / 8 | – | – | – | – |
| P_nokin | 53/72 | 20/24 | 21/24 | 12/24 | 4 | 2 / 7 | – | – | – | – |
| P_nop2 | 48/72 | 19/24 | 20/24 | 9/24 | 6 | 4 / 14 | – | – | – | – |
| P_norm | 54/72 | 21/24 | 22/24 | 11/24 | 2 | 3 / 7 | – | – | – | – |
| P_stoponly | 45/72 | 17/24 | 23/24 | 5/24 | 5 | 2 / 15 | – | – | – | – |

## 2. Conf57 fresh confirmation (roots 648–671, frozen 07:14 before use; each arm once)

| Arm | Success | Reorient | Reposition | Repose | Lost |
|---|---|---|---|---|---|
| Ours56_D24 | 55/72 | 22/24 | 22/24 | 11/24 | 3 |
| P_nohinge | 54/72 | 21/24 | 23/24 | 10/24 | 4 |
| D_DIT_a | 59/72 | 21/24 | 24/24 | 14/24 | 3 |
| D_S_teacher | 55/72 | 20/24 | 22/24 | 13/24 | 5 |
| D_Hs | 57/72 | 20/24 | 24/24 | 13/24 | 4 |

P_nohinge vs Ours56_D24 on Conf57 (fresh roots 648–671, run once): 54/72 vs 55/72 (-1.4 pp; root-bootstrap 95 % [-6.9, +4.2] pp; discordant 2 / 3, exact sign test p = 1.0000).

D_DIT_a vs Ours56_D24 on Conf57 (fresh roots 648–671, run once): 59/72 vs 55/72 (+5.6 pp; root-bootstrap 95 % [-2.8, +13.9] pp; discordant 10 / 6, exact sign test p = 0.4545).

D_S_teacher vs Ours56_D24 on Conf57 (fresh roots 648–671, run once): 55/72 vs 55/72 (+0.0 pp; root-bootstrap 95 % [-7.0, +8.3] pp; discordant 7 / 7, exact sign test p = 1.0000).

D_Hs vs Ours56_D24 on Conf57 (fresh roots 648–671, run once): 57/72 vs 55/72 (+2.8 pp; root-bootstrap 95 % [-6.9, +12.5] pp; discordant 9 / 7, exact sign test p = 0.8036).

## 3. Phase 5.5 / 5.5b / 5.6 / privileged on the fresh suites Conf56 + Conf56b (144 trials)

| Method | Conf56 | Conf56b | Pooled | Lost (pooled) |
|---|---|---|---|---|
| Phase 5.5 learned world-model ensemble + MPC (B55_comb) | 44/72 | 36/72 | 80/144 | 20 |
| Phase 5.5b C_all + Phase 5.5 controller | 36/72 | 33/72 | 69/144 | 11 |
| Ours 5.6 (C_all + controller fixes, 48 decisions) | 51/72 | 60/72 | 111/144 | 10 |
| Privileged planner, Ours 5.6 settings (O_Lall_stop) | 64/72 | 69/72 | 133/144 | 2 |

Figure: results/phase_5_7/figures/compare57.png.

## 4. Other tool–object combinations (rail fixture fixed; roots 200–207 × 3 tasks per combination)

### 4a. Privileged planner (simulated outcomes, Ours 5.6 settings)

| Combination | Task | Success / n | Lost | Face-change goals: success / n (face reached) | Median wall per trial (s) | Mean decisions | Terminations |
|---|---|---|---|---|---|---|---|
| **Wood block + flat screwdriver (g0)** | **all** | **21 / 24** | 0 | 5 / 8 (8) | | | |
| **Wood block + knife (g0)** | **all** | **21 / 24** | 0 | 6 / 8 (8) | | | |
| **Foam brick + Phillips screwdriver (g0)** | **all** | **21 / 24** | 0 | 5 / 8 (5) | | | |
| **Ink-cartridge box (Office Depot HP 74XL/75) + large marker (g0)** | **all** | **22 / 24** | 0 | 6 / 8 (8) | | | |
| **Cosmetics box (Perricone Cold Plasma) + adjustable wrench (g0)** | **all** | **18 / 24** | 1 | 2 / 8 (4) | | | |
| **Wood block + Phillips screwdriver (g0), matched block reference** | **all** | **24 / 24** | 0 | 8 / 8 (8) | | | |
|---|---|---|---|---|

### 4b. Learned closed loop (Ours 5.6 controller, 24 decisions + stop)

| Model | a_B2_flat | b_B2_knife | c_FB_phillips | d_OD_marker | e_CP_wrench | f_B2_phillips | All |
|---|---|---|---|---|---|---|---|
| DIT_J5 | 18/24 | 17/24 | 19/24 | 21/24 | 17/24 | 19/24 | 111/144 |
| J5 | 15/24 | 19/24 | 15/24 | 22/24 | 12/24 | 19/24 | 102/144 |
| J5g | 17/24 | 15/24 | 17/24 | 21/24 | 13/24 | 18/24 | 101/144 |
| P_a_B2_flat | 17/24 | – | – | – | – | – | 17/24 (partial) |
| P_b_B2_knife | – | 19/24 | – | – | – | – | 19/24 (partial) |
| P_c_FB_phillips | – | – | 16/24 | – | – | – | 16/24 (partial) |
| P_d_OD_marker | – | – | – | 17/24 | – | – | 17/24 (partial) |
| P_e_CP_wrench | – | – | – | – | 15/24 | – | 15/24 (partial) |
| Z_Call | 15/24 | 15/24 | 14/24 | 19/24 | 11/24 | 19/24 | 93/144 |

P_<combination> is trained and evaluated on its own combination only. f_B2_phillips (wood block + Phillips screwdriver) is the configuration on which C_all (Z_Call) was trained and is absent from the cross-category data.

### 4c. Cross-category outcome models on the same trials (combinations a–e, 5 × 24 = 120 trials; Ours 5.6 controller for every learned model)

| Model | Success (a–e) | Face-change goals | Lost | a | b | c | d | e | f (24) |
|---|---|---|---|---|---|---|---|---|---|
| Privileged planner (simulated outcomes; upper reference) | 103/120 | 24/40 | 1 | 21/24 | 21/24 | 21/24 | 22/24 | 18/24 | 24/24 |
| C_all, block-trained, no new data (Z_Call) | 74/120 | 10/40 | 13 | 15/24 | 15/24 | 14/24 | 19/24 | 11/24 | 19/24 |
| One MLP ensemble per combination (P_<combination>) | 84/120 | 8/40 | 6 | 17/24 | 19/24 | 16/24 | 17/24 | 15/24 | – |
| Joint MLP ensemble (J5) | 83/120 | 13/40 | 6 | 15/24 | 19/24 | 15/24 | 22/24 | 12/24 | 19/24 |
| Joint MLP ensemble + geometry vector (J5g) | 83/120 | 12/40 | 5 | 17/24 | 15/24 | 17/24 | 21/24 | 13/24 | 18/24 |
| Joint diffusion transformer (DIT_J5) | 92/120 | 16/40 | 11 | 18/24 | 17/24 | 19/24 | 21/24 | 17/24 | 19/24 |

Paired on matched trials (exact two-sided sign test on discordant trials):

- J5 vs P_<combination>: 83 vs 84 of 120; discordant 13 / 14, p = 1.000.
- J5g vs J5: 83 vs 83 of 120; discordant 8 / 8, p = 1.000.
- DIT_J5 vs J5: 92 vs 83 of 120; discordant 15 / 6, p = 0.078.
- DIT_J5 vs P_<combination>: 92 vs 84 of 120; discordant 14 / 6, p = 0.115.
- P_<combination> vs Z_Call: 84 vs 74 of 120; discordant 19 / 9, p = 0.087.
- J5 vs Z_Call: 83 vs 74 of 120; discordant 17 / 8, p = 0.108.

## 5. Cross-category outcome models: offline held-out accuracy (roots ≡ 7 mod 8)

| Model | Training combos | Candidates | Combo | Face-change AP | Refine rot. median (°) | Other rot. median (°) | Face-change rot. median (°) |
|---|---|---|---|---|---|---|---|
| DIT_J5 | 5 | 64970 | a_B2_flat | 0.23 | 4.43 | 8.75 | 82.79 |
| DIT_J5 | 5 | 64970 | b_B2_knife | 0.35 | 4.82 | 7.59 | 79.90 |
| DIT_J5 | 5 | 64970 | c_FB_phillips | 0.27 | 9.85 | 11.25 | 86.67 |
| DIT_J5 | 5 | 64970 | d_OD_marker | 0.14 | 4.82 | 12.10 | 84.96 |
| DIT_J5 | 5 | 64970 | e_CP_wrench | 0.27 | 11.29 | 15.14 | 92.81 |
| J5 | 5 | 64970 | a_B2_flat | 0.33 | 6.21 | 7.85 | 86.29 |
| J5 | 5 | 64970 | b_B2_knife | 0.37 | 5.61 | 7.54 | 87.01 |
| J5 | 5 | 64970 | c_FB_phillips | 0.19 | 8.37 | 10.97 | 90.90 |
| J5 | 5 | 64970 | d_OD_marker | 0.20 | 6.53 | 11.35 | 90.79 |
| J5 | 5 | 64970 | e_CP_wrench | 0.23 | 11.02 | 14.76 | 93.98 |
| J5_5k | 5 | 25000 | a_B2_flat | 0.33 | 6.25 | 8.65 | 86.53 |
| J5_5k | 5 | 25000 | b_B2_knife | 0.29 | 6.67 | 8.32 | 87.41 |
| J5_5k | 5 | 25000 | c_FB_phillips | 0.14 | 10.30 | 12.16 | 93.15 |
| J5_5k | 5 | 25000 | d_OD_marker | 0.13 | 7.22 | 12.08 | 95.45 |
| J5_5k | 5 | 25000 | e_CP_wrench | 0.24 | 12.44 | 16.68 | 94.33 |
| J5g (geom) | 5 | 64970 | a_B2_flat | 0.34 | 5.51 | 7.97 | 81.82 |
| J5g (geom) | 5 | 64970 | b_B2_knife | 0.40 | 5.80 | 7.49 | 83.87 |
| J5g (geom) | 5 | 64970 | c_FB_phillips | 0.19 | 7.79 | 10.89 | 91.26 |
| J5g (geom) | 5 | 64970 | d_OD_marker | 0.23 | 6.80 | 11.20 | 90.89 |
| J5g (geom) | 5 | 64970 | e_CP_wrench | 0.22 | 10.67 | 14.53 | 93.47 |
| P5k_a_B2_flat | 1 | 5000 | a_B2_flat | 0.33 | 7.38 | 10.77 | 89.79 |
| P5k_a_B2_flat | 1 | 5000 | b_B2_knife (unseen) | 0.29 | 11.42 | 13.78 | 90.95 |
| P5k_a_B2_flat | 1 | 5000 | c_FB_phillips (unseen) | 0.04 | 91.26 | 91.58 | 123.79 |
| P5k_a_B2_flat | 1 | 5000 | d_OD_marker (unseen) | 0.09 | 10.80 | 19.91 | 93.86 |
| P5k_a_B2_flat | 1 | 5000 | e_CP_wrench (unseen) | 0.15 | 19.62 | 29.30 | 96.01 |
| P5k_b_B2_knife | 1 | 5000 | a_B2_flat (unseen) | 0.22 | 7.62 | 10.58 | 88.73 |
| P5k_b_B2_knife | 1 | 5000 | b_B2_knife | 0.18 | 8.00 | 9.96 | 90.31 |
| P5k_b_B2_knife | 1 | 5000 | c_FB_phillips (unseen) | 0.04 | 90.59 | 91.60 | 106.90 |
| P5k_b_B2_knife | 1 | 5000 | d_OD_marker (unseen) | 0.08 | 8.24 | 15.42 | 95.59 |
| P5k_b_B2_knife | 1 | 5000 | e_CP_wrench (unseen) | 0.12 | 11.28 | 22.91 | 94.30 |
| P5k_c_FB_phillips | 1 | 5000 | a_B2_flat (unseen) | 0.06 | 91.33 | 91.39 | 139.56 |
| P5k_c_FB_phillips | 1 | 5000 | b_B2_knife (unseen) | 0.06 | 88.32 | 91.26 | 141.23 |
| P5k_c_FB_phillips | 1 | 5000 | c_FB_phillips | 0.14 | 12.69 | 14.05 | 91.39 |
| P5k_c_FB_phillips | 1 | 5000 | d_OD_marker (unseen) | 0.07 | 89.26 | 91.23 | 104.54 |
| P5k_c_FB_phillips | 1 | 5000 | e_CP_wrench (unseen) | 0.06 | 98.45 | 99.94 | 129.18 |
| P5k_d_OD_marker | 1 | 5000 | a_B2_flat (unseen) | 0.13 | 12.25 | 21.86 | 91.69 |
| P5k_d_OD_marker | 1 | 5000 | b_B2_knife (unseen) | 0.23 | 13.54 | 16.60 | 88.89 |
| P5k_d_OD_marker | 1 | 5000 | c_FB_phillips (unseen) | 0.04 | 90.31 | 91.74 | 111.53 |
| P5k_d_OD_marker | 1 | 5000 | d_OD_marker | 0.23 | 8.37 | 12.58 | 90.14 |
| P5k_d_OD_marker | 1 | 5000 | e_CP_wrench (unseen) | 0.08 | 22.47 | 32.28 | 97.33 |
| P5k_e_CP_wrench | 1 | 5000 | a_B2_flat (unseen) | 0.15 | 12.51 | 18.34 | 103.01 |
| P5k_e_CP_wrench | 1 | 5000 | b_B2_knife (unseen) | 0.12 | 12.79 | 15.41 | 99.89 |
| P5k_e_CP_wrench | 1 | 5000 | c_FB_phillips (unseen) | 0.04 | 94.40 | 95.32 | 128.20 |
| P5k_e_CP_wrench | 1 | 5000 | d_OD_marker (unseen) | 0.06 | 12.41 | 21.89 | 99.49 |
| P5k_e_CP_wrench | 1 | 5000 | e_CP_wrench | 0.23 | 14.51 | 16.79 | 98.00 |
| P_a_B2_flat | 1 | 12994 | a_B2_flat | 0.26 | 7.10 | 9.00 | 90.38 |
| P_a_B2_flat | 1 | 12994 | b_B2_knife (unseen) | 0.32 | 8.41 | 12.10 | 83.36 |
| P_a_B2_flat | 1 | 12994 | c_FB_phillips (unseen) | 0.04 | 90.45 | 90.93 | 115.54 |
| P_a_B2_flat | 1 | 12994 | d_OD_marker (unseen) | 0.11 | 7.87 | 17.04 | 91.89 |
| P_a_B2_flat | 1 | 12994 | e_CP_wrench (unseen) | 0.13 | 11.38 | 20.97 | 94.64 |
| P_b_B2_knife | 1 | 12994 | a_B2_flat (unseen) | 0.23 | 7.14 | 9.52 | 82.72 |
| P_b_B2_knife | 1 | 12994 | b_B2_knife | 0.30 | 6.33 | 8.01 | 86.67 |
| P_b_B2_knife | 1 | 12994 | c_FB_phillips (unseen) | 0.04 | 90.19 | 90.67 | 117.35 |
| P_b_B2_knife | 1 | 12994 | d_OD_marker (unseen) | 0.10 | 7.10 | 14.38 | 91.03 |
| P_b_B2_knife | 1 | 12994 | e_CP_wrench (unseen) | 0.14 | 11.99 | 21.03 | 94.86 |
| P_c_FB_phillips | 1 | 12994 | a_B2_flat (unseen) | 0.05 | 90.42 | 91.39 | 114.70 |
| P_c_FB_phillips | 1 | 12994 | b_B2_knife (unseen) | 0.06 | 55.14 | 92.69 | 166.84 |
| P_c_FB_phillips | 1 | 12994 | c_FB_phillips | 0.17 | 11.11 | 10.44 | 90.94 |
| P_c_FB_phillips | 1 | 12994 | d_OD_marker (unseen) | 0.05 | 87.43 | 91.72 | 103.13 |
| P_c_FB_phillips | 1 | 12994 | e_CP_wrench (unseen) | 0.05 | 97.97 | 98.93 | 111.74 |
| P_d_OD_marker | 1 | 12994 | a_B2_flat (unseen) | 0.17 | 11.91 | 21.11 | 92.79 |
| P_d_OD_marker | 1 | 12994 | b_B2_knife (unseen) | 0.34 | 10.02 | 13.63 | 89.92 |
| P_d_OD_marker | 1 | 12994 | c_FB_phillips (unseen) | 0.03 | 90.42 | 91.42 | 113.13 |
| P_d_OD_marker | 1 | 12994 | d_OD_marker | 0.16 | 7.87 | 10.69 | 91.28 |
| P_d_OD_marker | 1 | 12994 | e_CP_wrench (unseen) | 0.10 | 20.15 | 26.92 | 97.07 |
| P_e_CP_wrench | 1 | 12994 | a_B2_flat (unseen) | 0.11 | 11.15 | 18.10 | 102.80 |
| P_e_CP_wrench | 1 | 12994 | b_B2_knife (unseen) | 0.19 | 10.66 | 12.79 | 101.70 |
| P_e_CP_wrench | 1 | 12994 | c_FB_phillips (unseen) | 0.03 | 97.21 | 94.76 | 137.83 |
| P_e_CP_wrench | 1 | 12994 | d_OD_marker (unseen) | 0.09 | 11.47 | 18.77 | 93.74 |
| P_e_CP_wrench | 1 | 12994 | e_CP_wrench | 0.29 | 13.03 | 14.36 | 96.11 |

