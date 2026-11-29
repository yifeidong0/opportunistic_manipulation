# Phase 5.6 results (generated)

Updated: 2026-11-27 04:32 CET by scripts/v56/res56.py from results/phase_5_6/analysis. Rows marked by n < 24 (screen) or n < 72 (Dev55) are partial. Screen56 and Dev55 are development data (tuned on); only Conf56 is fresh.

## 1. Screen56 closed loop (24 frozen Dev55 episodes; C_all frozen in every learned arm)

| Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost | Entry failures / decisions | Termination | vs C_all (arm-only / C_all-only, p) |
|---|---|---|---|---|---|---|---|---|---|
| C_all (O0) | 11/24 | 5/8 | 6/8 | 0/8 | 2/8 | 4 | 90 / 346 | decision_limit 9, lost 4, success 11 |  |
| T0 (default limits) | 16/24 | 6/8 | 7/8 | 3/8 | 3/8 | 0 | 14 / 135 | decision_limit 8, success 16 | 16 vs 11 of 24 (7 / 2, p 0.180) |
| T1a (partial) | 8/11 | 1/1 | 2/2 | 5/8 | 2/5 | 0 | 22 / 144 | decision_limit 3, success 8 | 8 vs 1 of 11 (7 / 0, p 0.016) |
| OM_face (PC_face poses) | 13/24 | 5/8 | 6/8 | 2/8 | 3/8 | 1 | 58 / 317 | decision_limit 9, lost 1, success 13, tick_cap 1 | 13 vs 11 of 24 (4 / 2, p 0.688) |
| L_all | 18/24 | 7/8 | 7/8 | 4/8 | 4/8 | 2 | 0 / 281 | decision_limit 4, lost 2, success 18 | 18 vs 11 of 24 (8 / 1, p 0.039) |
| L_allD24 | 18/24 | 7/8 | 7/8 | 4/8 | 4/8 | 2 | 0 / 185 | decision_limit 4, lost 2, success 18 | 18 vs 11 of 24 (8 / 1, p 0.039) |
| L_all_D5on | 19/24 | 7/8 | 7/8 | 5/8 | 5/8 | 1 | 0 / 300 | decision_limit 4, lost 1, success 19 | 19 vs 11 of 24 (10 / 2, p 0.039) |
| L_all_D5te | 17/24 | 6/8 | 7/8 | 4/8 | 3/8 | 3 | 0 / 273 | decision_limit 4, lost 3, success 17 | 17 vs 11 of 24 (8 / 2, p 0.109) |
| L_all_stop | 19/24 | 7/8 | 7/8 | 5/8 | 5/8 | 2 | 0 / 218 | decision_limit 3, lost 2, success 19 | 19 vs 11 of 24 (9 / 1, p 0.021) |
| L_all_stop_fs | 19/24 | 7/8 | 7/8 | 5/8 | 5/8 | 3 | 0 / 218 | decision_limit 2, lost 3, success 19 | 19 vs 11 of 24 (9 / 1, p 0.021) |
| L_all_stop_p4 | 18/24 | 6/8 | 8/8 | 4/8 | 3/8 | 3 | 0 / 270 | decision_limit 3, lost 3, success 18 | 18 vs 11 of 24 (9 / 2, p 0.065) |
| L_d48 | 12/24 | 5/8 | 7/8 | 0/8 | 2/8 | 5 | 186 / 507 | decision_limit 6, lost 5, success 12, tick_cap 1 | 12 vs 11 of 24 (1 / 0, p 1.000) |
| L_d48t2 | 12/24 | 5/8 | 7/8 | 0/8 | 2/8 | 5 | 200 / 530 | decision_limit 7, lost 5, success 12 | 12 vs 11 of 24 (1 / 0, p 1.000) |
| L_hinge | 13/24 | 5/8 | 7/8 | 1/8 | 2/8 | 4 | 78 / 341 | decision_limit 7, lost 4, success 13 | 13 vs 11 of 24 (3 / 1, p 0.625) |
| L_kin | 11/24 | 5/8 | 6/8 | 0/8 | 1/8 | 3 | 0 / 345 | decision_limit 9, lost 3, success 11, tick_cap 1 | 11 vs 11 of 24 (3 / 3, p 1.000) |
| L_kin_d48t2 | 12/24 | 5/8 | 6/8 | 1/8 | 1/8 | 4 | 0 / 566 | decision_limit 8, lost 4, success 12 | 12 vs 11 of 24 (4 / 3, p 1.000) |
| L_kin_rm_hinge | 14/24 | 5/8 | 7/8 | 2/8 | 1/8 | 3 | 0 / 289 | decision_limit 7, lost 3, success 14 | 14 vs 11 of 24 (5 / 2, p 0.453) |
| L_kin_stop | 15/24 | 5/8 | 7/8 | 3/8 | 2/8 | 3 | 0 / 264 | decision_limit 6, lost 3, success 15 | 15 vs 11 of 24 (6 / 2, p 0.289) |
| L_kin_stop_d48t2 | 16/24 | 5/8 | 7/8 | 4/8 | 2/8 | 3 | 0 / 386 | decision_limit 5, lost 3, success 16 | 16 vs 11 of 24 (7 / 2, p 0.180) |
| L_kin_stop_rm_hinge | 16/24 | 5/8 | 7/8 | 4/8 | 2/8 | 2 | 0 / 241 | decision_limit 6, lost 2, success 16 | 16 vs 11 of 24 (7 / 2, p 0.180) |
| L_p2 | 14/24 | 6/8 | 6/8 | 2/8 | 3/8 | 3 | 72 / 264 | decision_limit 6, lost 3, success 14, tick_cap 1 | 14 vs 11 of 24 (5 / 2, p 0.453) |
| L_p4 | 17/24 | 5/8 | 8/8 | 4/8 | 3/8 | 2 | 92 / 264 | decision_limit 5, lost 2, success 17 | 17 vs 11 of 24 (7 / 1, p 0.070) |
| L_rm | 14/24 | 6/8 | 7/8 | 1/8 | 2/8 | 1 | 83 / 336 | decision_limit 9, lost 1, success 14 | 14 vs 11 of 24 (4 / 1, p 0.375) |
| L_stop | 14/24 | 5/8 | 8/8 | 1/8 | 2/8 | 4 | 72 / 275 | decision_limit 6, lost 4, success 14 | 14 vs 11 of 24 (3 / 0, p 0.250) |
| O1 | 14/24 | 5/8 | 6/8 | 3/8 | 3/8 | 1 | 10 / 351 | decision_limit 8, lost 1, success 14, tick_cap 1 | 14 vs 11 of 24 (5 / 2, p 0.453) |
| O2 | 17/24 | 7/8 | 7/8 | 3/8 | 4/8 | 0 | 51 / 249 | decision_limit 7, success 17 | 17 vs 11 of 24 (7 / 1, p 0.070) |
| O3 | 19/24 | 7/8 | 8/8 | 4/8 | 4/8 | 0 | 56 / 233 | decision_limit 5, success 19 | 19 vs 11 of 24 (8 / 0, p 0.008) |
| O4 | 21/24 | 8/8 | 8/8 | 5/8 | 5/8 | 0 | 22 / 199 | decision_limit 3, success 21 | 21 vs 11 of 24 (10 / 0, p 0.002) |
| O4_stop | 21/24 | 8/8 | 8/8 | 5/8 | 5/8 | 0 | 22 / 161 | decision_limit 3, success 21 | 21 vs 11 of 24 (10 / 0, p 0.002) |
| O5 | 21/24 | 8/8 | 8/8 | 5/8 | 5/8 | 1 | 59 / 273 | decision_limit 2, lost 1, success 21 | 21 vs 11 of 24 (10 / 0, p 0.002) |
| O6 | 22/24 | 8/8 | 8/8 | 6/8 | 6/8 | 0 | 19 / 181 | decision_limit 2, success 22 | 22 vs 11 of 24 (11 / 0, p 0.001) |
| O_Lall_fs | 23/24 | 8/8 | 8/8 | 7/8 | 7/8 | 0 | 0 / 127 | decision_limit 1, success 23 | 23 vs 11 of 24 (12 / 0, p 0.000) |

## 2. Model ablations offline (D1 second seed, D2 batch face-change share)

Natural held-out set (Dev55 / ValPred55 groups, 4.4 % face changes); AP / AUROC = face-change detection; errors = median settled rotation error; top-1 / regret = same-root ranking.

| Model | Candidates | AP | AUROC | Flip recall | Landing face right | Refinement (med / p90) | Other (med / p90) | Top-1 | Mean regret | Edge-state AP |
|---|---|---|---|---|---|---|---|---|---|---|
| C_all (batch 25 %, seed 0; Phase 5.5b) | 90206 | 0.392 | 0.915 | 0.35 | 0.30 | 4.56° / 13.2° | 7.52° / 27.9° | 0.607 | 13.09 | 0.325 |
| D1_s1 | 90206 | 0.383 | 0.914 | 0.36 | 0.30 | 4.76° / 13.5° | 7.48° / 28.0° | 0.607 | 13.40 | 0.319 |
| D1_s2 | 90206 | 0.380 | 0.916 | 0.35 | 0.29 | 4.78° / 13.3° | 7.61° / 27.7° | 0.600 | 12.87 | 0.314 |
| D2_f10 | 90206 | 0.385 | 0.917 | 0.04 | 0.04 | 4.42° / 12.3° | 7.26° / 26.1° | 0.603 | 13.24 | 0.329 |
| D2_f40 | 90206 | 0.393 | 0.913 | 0.46 | 0.37 | 4.77° / 14.2° | 7.71° / 29.8° | 0.606 | 14.62 | 0.332 |
| D2_nat | 90206 | 0.388 | 0.919 | 0.05 | 0.05 | 4.58° / 12.9° | 7.31° / 26.1° | 0.618 | 13.78 | 0.330 |
| D5_onpol | 97557 | 0.387 | 0.919 | 0.38 | 0.33 | 4.78° / 12.9° | 7.48° / 28.0° | 0.612 | 13.70 | 0.336 |
| D5_teach | 95964 | 0.388 | 0.920 | 0.35 | 0.30 | 4.65° / 12.8° | 7.42° / 27.6° | 0.607 | 13.52 | 0.316 |

## 3. Dev55 closed loop (72 trials; promoted variants)

| Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost | Entry failures / decisions | Termination | vs C_all (arm-only / C_all-only, p) |
|---|---|---|---|---|---|---|---|---|---|
| C_all (O0) | 37/72 | 17/24 | 17/24 | 3/24 | 7/24 | 7 | 399 / 1030 | decision_limit 28, lost 7, success 37 |  |
| T0 (default limits) | 48/72 | 18/24 | 22/24 | 8/24 | 9/24 | 0 | 29 / 393 | decision_limit 24, success 48 | 48 vs 37 of 72 (19 / 8, p 0.052) |
| T1a (partial) | 34/42 | 7/7 | 11/11 | 16/24 | 7/15 | 0 | 52 / 396 | decision_limit 8, success 34 | 34 vs 16 of 42 (18 / 0, p 0.000) |
| OM_face (PC_face poses) | 43/72 | 16/24 | 22/24 | 5/24 | 7/24 | 3 | 148 / 924 | decision_limit 23, lost 3, success 43, tick_cap 3 | 43 vs 37 of 72 (12 / 6, p 0.238) |
| A_nohinge | 49/72 | 21/24 | 20/24 | 8/24 | 11/24 | 7 | 0 / 1145 | decision_limit 16, lost 7, success 49 | 49 vs 37 of 72 (19 / 7, p 0.029) |
| A_nokin | 52/72 | 19/24 | 21/24 | 12/24 | 12/24 | 4 | 495 / 1157 | decision_limit 16, lost 4, success 52 | 52 vs 37 of 72 (20 / 5, p 0.004) |
| A_nop2 | 46/72 | 20/24 | 19/24 | 7/24 | 8/24 | 8 | 0 / 1357 | decision_limit 17, lost 8, success 46, tick_cap 1 | 46 vs 37 of 72 (15 / 6, p 0.078) |
| A_norm | 47/72 | 19/24 | 20/24 | 8/24 | 10/24 | 6 | 0 / 1400 | decision_limit 19, lost 6, success 47 | 47 vs 37 of 72 (17 / 7, p 0.064) |
| L_all | 55/72 | 21/24 | 22/24 | 12/24 | 12/24 | 3 | 0 / 980 | decision_limit 14, lost 3, success 55 | 55 vs 37 of 72 (22 / 4, p 0.001) |
| L_allD24 | 56/72 | 21/24 | 23/24 | 12/24 | 12/24 | 3 | 0 / 643 | decision_limit 13, lost 3, success 56 | 56 vs 37 of 72 (22 / 3, p 0.000) |
| L_allD24_stop | 58/72 | 22/24 | 23/24 | 13/24 | 14/24 | 3 | 0 / 505 | decision_limit 11, lost 3, success 58 | 58 vs 37 of 72 (23 / 2, p 0.000) |
| L_all_s1 | 55/72 | 20/24 | 21/24 | 14/24 | 12/24 | 4 | 0 / 1110 | decision_limit 13, lost 4, success 55 | 55 vs 37 of 72 (24 / 6, p 0.001) |
| L_all_stop | 58/72 | 22/24 | 23/24 | 13/24 | 14/24 | 3 | 0 / 769 | decision_limit 11, lost 3, success 58 | 58 vs 37 of 72 (23 / 2, p 0.000) |
| L_all_stop_s1 | 59/72 | 21/24 | 22/24 | 16/24 | 14/24 | 3 | 0 / 797 | decision_limit 10, lost 3, success 59 | 59 vs 37 of 72 (26 / 4, p 0.000) |
| O_Lall | 71/72 | 24/24 | 24/24 | 23/24 | 23/24 | 0 | 0 / 441 | decision_limit 1, success 71 | 71 vs 37 of 72 (34 / 0, p 0.000) |
| R_stop | 60/72 | 23/24 | 23/24 | 14/24 | 15/24 | 3 | 0 / 705 | decision_limit 9, lost 3, success 60 | 60 vs 37 of 72 (24 / 1, p 0.000) |
| X_Bcomb_stop | 55/72 | 18/24 | 24/24 | 13/24 | 9/24 | 6 | 0 / 910 | decision_limit 11, lost 6, success 55 | 55 vs 37 of 72 (23 / 5, p 0.001) |
| X_pcflip_stop | 56/72 | 20/24 | 22/24 | 14/24 | 14/24 | 6 | 0 / 813 | decision_limit 10, lost 6, success 56 | 56 vs 37 of 72 (22 / 3, p 0.000) |

## 4. Targeted data

Target: 6000 labelled candidates per source (matched budget). On-policy = improved controller (L_all settings) with every candidate simulated; teacher = T1 simulator teacher (hinge cost, refinement candidates, 24 decisions) on disjoint free training roots.

| Source | Trials (roots) | Episode successes | Decision groups | Labelled candidates | Face changes | Refinement | Other | of which lost |
|---|---|---|---|---|---|---|---|---|
| onpol | 50 (50) | 45 | 313 | 7370 | 284 | 3904 | 3182 | 140 |
| teach | 103 (103) | 89 | 562 | 6528 | 317 | 2904 | 3307 | 234 |

## 5. Fresh confirmation suites (Conf56, roots 600–623; Conf56b, roots 624–647)

Each arm run once per suite; suites frozen before use (splits56.json, splits56b.json). Seeds 1 / 2 = the C_all recipe retrained with other seeds; R_stop and O_Lall_stop were added after the main comparison (DECISIONS G17, G18).

| Suite | Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost |
|---|---|---|---|---|---|---|---|
| Conf56 | C_all | 36/72 | 16/24 | 15/24 | 5/24 | 6/24 | 7 |
| Conf56 | L_all_stop | 51/72 | 19/24 | 22/24 | 10/24 | 11/24 | 8 |
| Conf56 | L_all_stop_s1 | 54/72 | 23/24 | 22/24 | 9/24 | 13/24 | 5 |
| Conf56 | L_all_stop_s2 | 56/72 | 23/24 | 23/24 | 10/24 | 11/24 | 2 |
| Conf56 | R_stop | 52/72 | 21/24 | 21/24 | 10/24 | 12/24 | 7 |
| Conf56 | O_Lall_stop | 64/72 | 20/24 | 24/24 | 20/24 | 17/24 | 2 |
| Conf56b | C_all | 33/72 | 14/24 | 15/24 | 4/24 | 9/24 | 4 |
| Conf56b | L_all_stop | 60/72 | 21/24 | 24/24 | 15/24 | 14/24 | 2 |
| Conf56b | L_all_stop_s1 | 59/72 | 22/24 | 24/24 | 13/24 | 13/24 | 1 |
| Conf56b | L_all_stop_s2 | 56/72 | 21/24 | 23/24 | 12/24 | 12/24 | 3 |
| Conf56b | R_stop | 60/72 | 20/24 | 24/24 | 16/24 | 14/24 | 2 |
| Conf56b | O_Lall_stop | 69/72 | 23/24 | 24/24 | 22/24 | 21/24 | 0 |

L_all_stop vs C_all on Conf56 (fresh roots 600–623, run once): 51/72 vs 36/72 (+20.8 pp; root-bootstrap 95 % [+4.2, +37.5] pp; discordant 21 / 6, exact sign test p = 0.0059).

| Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost | Termination |
|---|---|---|---|---|---|---|---|
| L_all_stop | 51/72 | 19/24 | 22/24 | 10/24 | 11/24 | 8 | decision_limit 13, lost 8, success 51 |
| C_all | 36/72 | 16/24 | 15/24 | 5/24 | 6/24 | 7 | decision_limit 29, lost 7, success 36 |


L_all_stop vs C_all on Conf56b (second fresh suite, roots 624–647, run once): 60/72 vs 33/72 (+37.5 pp; root-bootstrap 95 % [+25.0, +51.4] pp; discordant 28 / 1, exact sign test p = 0.0000).

| Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost | Termination |
|---|---|---|---|---|---|---|---|
| L_all_stop | 60/72 | 21/24 | 24/24 | 15/24 | 14/24 | 2 | decision_limit 10, lost 2, success 60 |
| C_all | 33/72 | 14/24 | 15/24 | 4/24 | 9/24 | 4 | decision_limit 35, lost 4, success 33 |


Pooled fresh (Ours 5.6 seed 0 vs C_all, 144 trials, 48 roots): 111 vs 69, discordant 49 / 7, exact sign test p = 7.5e-09, root-bootstrap 95 % [+18.8, +40.3] pp.

## 6. Failure attribution of L_all on Dev55

Failure attribution of L_all on Dev55 (re-run with every candidate simulated; regret threshold 10 cost units). 5/17 re-runs reproduce the original trajectory.

High-regret decisions by cause: pose 102, face 13, loss 4. First high-regret cause per failed trial: pose 10, face 5, none 2.

| Task | Root | Outcome | Decisions | High-regret decisions (loss / face / pose) | First cause | Decisions with an improving simulated candidate |
|---|---|---|---|---|---|---|
| reorient | 203 | failure | 7 | 3 (0 / 1 / 2) | face | 7 |
| reorient | 205 | lost | 3 | 2 (1 / 1 / 0) | face | 3 |
| reorient | 223 | failure | 4 | 0 (0 / 0 / 0) | None | 4 |
| repose | 200 | failure | 48 | 3 (0 / 0 / 3) | pose | 6 |
| repose | 201 | failure | 48 | 10 (0 / 2 / 8) | pose | 14 |
| repose | 205 | failure | 48 | 4 (0 / 1 / 3) | pose | 8 |
| repose | 208 | failure | 47 | 9 (0 / 0 / 9) | pose | 20 |
| repose | 209 | failure | 48 | 5 (0 / 0 / 5) | pose | 20 |
| repose | 211 | lost | 36 | 22 (1 / 3 / 18) | face | 36 |
| repose | 213 | failure | 48 | 8 (0 / 3 / 5) | face | 35 |
| repose | 215 | failure | 48 | 5 (0 / 0 / 5) | pose | 46 |
| repose | 216 | failure | 48 | 16 (0 / 0 / 16) | pose | 35 |
| repose | 217 | failure | 48 | 5 (0 / 1 / 4) | face | 44 |
| repose | 219 | failure | 48 | 22 (0 / 1 / 21) | pose | 43 |
| repose | 223 | lost | 9 | 3 (1 / 0 / 2) | pose | 8 |
| reposition | 213 | lost | 2 | 2 (1 / 0 / 1) | pose | 2 |
| reposition | 223 | failure | 48 | 0 (0 / 0 / 0) | None | 10 |

