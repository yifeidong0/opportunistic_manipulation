# Phase 5 results (current verified findings)

Updated: 2026-11-24 17:32. STATUS: PHASE CLOSED. Page (private, final v2): https://claude.ai/artifact/YMXwvgxeSNqZepLK5iFaDA. Offline: 5.28 B supported-scoped, 5.28 H rejected, 5.26 H data helps both / ordering unchanged. Closed loop (box): pre-registered pool — no learned success (5.29 rejected, 5.30 supported as limit, 5.31 inconclusive); goal-aware repair 4 / 16 vs 0 / 16; fresh-root confirmation 4 / 32 vs 1 / 32 (direction confirmed, margin not established; online regret −3.1, p 0.003); self-consistent contract rejected. Videos: results/phase_5/videos, copies interesting_results/5. Plan: PLAN_5.md.

## 5.00 Asset verification — DONE 2026-11-24 10:22 (scripts/v5/assets5.py → ASSETS_5.json, figures/contact_sheet_5_00.png)
- Track B long box `036_wood_block` (YCB): extents [0.093, 0.094, 0.21] m (ratio ≈ 1:1:2.26), convex decomposition 1 pieces, volume 1.77e-03 m³ → mass 1.018 kg at the registered density 575 kg/m³ (archived SPLIT_V3 mass 0.531 kg not used); start = rest pose 2 (largest foot, broad side down; prob 0.22, margin 43 mm).
- Track H hollow container `Ecoforms_Plant_Container_QP_Turquoise` (GSO, CC-BY 4.0): extents [0.088, 0.088, 0.089] m, decomposition 32 pieces modelling the cavity, volume 1.47e-04 m³ → mass 0.084 kg. Opening direction found by the cross-section rule (rim area / base area 2.37); the archived most probable rest pose (index 0) is rim-down, so the registered opening-up start is rest pose 5 (alignment 1.00, prob 0.06, margin 25 mm) — verified on the rendered sheet (an earlier open-boundary heuristic chose the rim-down pose; corrected before any data).
- Tool `ycb:043_phillips_screwdriver` (coacd collision, 38 g, 218 mm): grasp bank of 12 rigid transforms recorded; chosen grasp `043_phillips_screwdriver:g0` (reference T-handle grasp, working end exposed, tip reach 185 mm, width 35.5 mm) for both tracks and both architectures; mount succeeds in the simulator (sheet). Insertion / workspace validity is 5.03's question.
- Fixture: one 8 mm low step (half extents [0.15, 0.03, 0.004] m), 9 cm in −y of the object start; finite Phase 3.11 table with its edge. Fixed physics registered (dr39 range centres): object μ 0.625, table μ 0.60, tool μ 0.650, fixture μ 0.625, scale 1.0.
- Hashes: SPLIT_V3 8cfdf1d0cff2f11b, CATALOG_39 5b69f37c46a41771, 6 + 6 object geometry files and 14 tool files hashed in ASSETS_5.json.
- Verdict: **supported** — identities, collision geometry, grasp transform and fixture are specified and rendered; no substitution.

## 5.01–5.06 first fixed-system data — track B (long box), run r0, 2026-11-24 10:31 (results/phase_5/5.01/B/r0; scripts/v5/play5.py, seed 5001, 2 scenes, 159 executed siblings, 6,155 charged ticks, 122 s)
| family | proposed | entry fail | executed | endpoints | face changes | lost | θ median / p90 (°) | ≥ 30° |
|---|---:|---:|---:|---|---:|---:|---|---:|
| hpivot | 16 | 3 | 13 | released_settled 13 | 0 | 0 | 4.8 / 14.5 | 0 |
| poke | 32 | 2 | 30 | released_settled 30 | 0 | 0 | 8.7 / 13.8 | 0 |
| rand | 16 | 11 | 5 | released_settled 5 | 0 | 0 | 7.9 / 33.0 | 1 |
| slide | 48 | 1 | 47 | released_settled 47 | 0 | 0 | 8.1 / 17.2 | 2 |
| tpivot | 32 | 16 | 16 | released_settled 16 | 2 | 0 | 6.4 / 58.2 | 2 |
| yawarc | 48 | 0 | 48 | released_settled 48 | 0 | 0 | 35.4 / 48.9 | 26 |

Sibling groups (≥ 3 executed): 21, mean size 7.571428571428571, median rotation spread 12.865989686565113°, groups with spread ≥ 10°: 14. Episodes 159, charged ticks 6155, wall 122 s, status COMPLETE.

- First reading (5.04 push: supported — slide / poke execute in 77 / 80 attempts with small rotations, median 8°; 5.05 yaw: supported — yaw arcs rotate the box 35° median, 26 / 48 ≥ 30°, support retained; 5.07 table pivot: feasible but rare — 16 / 32 entries, 2 support-face changes, p90 58°; 5.06 step pivot: NOT yet — 13 hpivot executions without a face change and no `seat` proposals in this run, to be diagnosed on the seat / gap rule before 5.06 is scored). Replay variance (5.01) on these groups is running (scripts/v41/simrank41.py --all-groups).

## 5.01–5.06 first fixed-system data — track H (hollow container, opening up), run r0, 2026-11-24 10:33 (results/phase_5/5.01/H/r0; seed 5001, 2 scenes, 153 executed siblings, 6,860 charged ticks, 432 s)
| family | proposed | entry fail | executed | endpoints | face changes | lost | θ median / p90 (°) | ≥ 30° |
|---|---:|---:|---:|---|---:|---:|---|---:|
| hpivot | 8 | 0 | 8 | released_settled 7, timeout 1 | 5 | 0 | 59.8 / 109.2 | 6 |
| poke | 24 | 5 | 19 | released_settled 19 | 5 | 0 | 17.0 / 86.2 | 8 |
| rand | 32 | 6 | 26 | aborted 1, no_contact 1, released_settled 24 | 7 | 0 | 24.7 / 82.0 | 10 |
| seat | 32 | 4 | 28 | handoff 20, lost 8 | 1 | 8 | 71.5 / 83.0 | 24 |
| slide | 56 | 14 | 42 | aborted 1, released_settled 39, timeout 2 | 8 | 0 | 31.9 / 78.5 | 23 |
| tpivot | 16 | 1 | 15 | no_contact 4, released_settled 10, timeout 1 | 10 | 0 | 59.7 / 73.0 | 9 |
| yawarc | 24 | 9 | 15 | released_settled 14, timeout 1 | 8 | 0 | 60.2 / 94.7 | 8 |

Sibling groups (≥ 3 executed): 22, mean size 6.863636363636363, median rotation spread 53.0591614293165°, groups with spread ≥ 10°: 22. Episodes 153, charged ticks 6860, wall 432 s, status COMPLETE.

- First reading: the 84 g container standing on its narrow base is tipped by almost every tool contact — pushes rotate it 32° median with 8 support-face changes in 42, pokes 17° median, yaw arcs 60°; the seat primitive (translate against the step) lost the object 8 times in 28 (pushed over the step / off the table) and ended in contact (handoff) 20 times; hpivot and tpivot change the support face in 5 / 8 and 10 / 15 executions. For track H, 5.04 (translate without flipping) is NOT supported in this start pose and 5.05 (yaw while retaining support) is doubtful; the pivot routes (5.06 / 5.07) are easy. The groups are highly informative for prediction (median rotation spread 53° inside a sibling group, all 22 groups ≥ 10°) — the opposite regime of track B (12.9°, 14 / 21 groups).

## 5.01 Replay variance — track B: SUPPORTED (2026-11-24 10:33; results/phase_5/5.01/B/replay.json, scripts/v41/simrank41.py --all-groups on the r0 archive)
- 159 siblings of 21 groups replayed from their archived parent states with the recorded tick commands: restore error 0 mm / 0° (all 100 % within 5 mm / 3°); rotation error between replay and record at the 40-tick window end median 0.33°, mean 0.98°, 98.7 % within 10°, 1.9 % diverging > 10° at some tick; simulator-ranked siblings ρ 0.90, top-1 regret 0.13°, top-1 0.81, top-3 1.00; 14 ms per replayed tick (idle CPU).
- Verdict: the reset is sufficient for sibling comparisons on the box system; residual variance is below 1° for 99 % of branches and will be reported as measured noise. (Phase 4.1's mixed-object replay had 15 % > 10°, mostly support-change branches — the box rarely changes face in r0.)

## 5.06 / 5.07 scripted pivot routes — track B, 2026-11-24 10:36 (scripts/v5/play5.py --script step_pivot | table_pivot, matched siblings of the scripted family; results/phase_5/5.06/B/r0, 5.07/B/r0)
Step pivot (seat → hpivot → yawarc; 2 scenes, 128 siblings, 93 s):
| family | proposed | entry fail | executed | endpoints | face changes | lost | θ median / p90 (°) | ≥ 30° |
|---|---:|---:|---:|---|---:|---:|---|---:|
| hpivot | 48 | 16 | 32 | released_settled 32 | 0 | 0 | 10.2 / 30.5 | 4 |
| seat | 48 | 0 | 48 | handoff 48 | 0 | 0 | 3.5 / 7.7 | 0 |
| yawarc | 48 | 0 | 48 | aborted 2, no_contact 1, released_settled 45 | 0 | 0 | 26.4 / 74.8 | 23 |

Sibling groups (≥ 3 executed): 18, mean size 7.111111111111111, median rotation spread 15.58393544589077°, groups with spread ≥ 10°: 9. Episodes 128, charged ticks 4786, wall 93 s, status COMPLETE.

Table pivot (tpivot → yawarc; 2 scenes, 110 siblings, 87 s):
| family | proposed | entry fail | executed | endpoints | face changes | lost | θ median / p90 (°) | ≥ 30° |
|---|---:|---:|---:|---|---:|---:|---|---:|
| tpivot | 64 | 13 | 51 | released_settled 51 | 0 | 0 | 6.0 / 23.6 | 1 |
| yawarc | 64 | 5 | 59 | no_contact 5, released_settled 54 | 0 | 0 | 13.7 / 41.1 | 20 |

Sibling groups (≥ 3 executed): 15, mean size 7.266666666666667, median rotation spread 15.117656890881522°, groups with spread ≥ 10°: 12. Episodes 110, charged ticks 4302, wall 87 s, status COMPLETE.

- Reading: with the registered physics (density 575 → 1.02 kg box) and the reference grasp, the seat establishes step contact every time (48 / 48 hand-offs) and the low-step pivot executes (32 / 48 entries) but never changes the support face (median 10°, p90 31°); the table pivot executes 51 times without a face change (p90 24°). The screwdriver tip does not tip the box with these primitive parameters — **rejected within tested scope** for 5.06 / 5.07 (B). Registered diagnostics launched: density 300 (archived mass 0.53 kg; run r1_density300) and the A-handle grasp h0 (tip along the gripper axis; run r2_grasp_h0), both scripted step pivots. A search failure is not proof of impossibility (PLAN §7 A 5.03).

### 5.06 variants — track B, 2026-11-24 10:39
Density 300 (mass 0.53 kg, registered variant r1_density300): 
| family | proposed | entry fail | executed | endpoints | face changes | lost | θ median / p90 (°) | ≥ 30° |
|---|---:|---:|---:|---|---:|---:|---|---:|
| hpivot | 48 | 13 | 35 | released_settled 32, safety 3 | 0 | 3 | 3.8 / 59.3 | 8 |
| seat | 48 | 7 | 41 | handoff 41 | 0 | 0 | 3.6 / 7.0 | 0 |
| yawarc | 48 | 0 | 48 | released_settled 48 | 0 | 0 | 40.6 / 99.4 | 32 |

Sibling groups (≥ 3 executed): 18, mean size 6.888888888888889, median rotation spread 5.539739618165673°, groups with spread ≥ 10°: 8. Episodes 124, charged ticks 4605, wall 93 s, status COMPLETE.

Grasp h0 (A-handle, tip along the gripper axis; r2_grasp_h0):
| family | proposed | entry fail | executed | endpoints | face changes | lost | θ median / p90 (°) | ≥ 30° |
|---|---:|---:|---:|---|---:|---:|---|---:|
| hpivot | 48 | 5 | 43 | released_settled 43 | 0 | 0 | 13.6 / 48.2 | 9 |
| seat | 48 | 8 | 40 | handoff 40 | 0 | 0 | 5.0 / 8.2 | 0 |
| yawarc | 48 | 6 | 42 | aborted 1, released_settled 40, timeout 1 | 0 | 0 | 63.6 / 84.3 | 36 |

Sibling groups (≥ 3 executed): 18, mean size 6.944444444444445, median rotation spread 14.394347750064904°, groups with spread ≥ 10°: 10. Episodes 125, charged ticks 5304, wall 100 s, status COMPLETE.

- Neither variant completes a low-step pivot of the box (0 face changes in 35 and 43 executions; the lighter box reaches ≥ 30° in 8 branches and trips the safety monitor 3 times, the h0 grasp reaches 48° at p90): the branches tilt but settle back. 5.06 (B) remains **rejected within tested scope** (reference physics, two registered variants, exec311 hpivot parameters). Next candidates (not run): a privileged search over the hpivot parameters (preload, target rotation Phi, contact height) on fixed roots (5.03), or the executor's lead / preload limits as a labelled executor version.

## 5.01 Replay variance — track H: SUPPORTED WITH MEASURED NOISE (2026-11-24 10:41; results/phase_5/5.01/H/replay.json)
- 151 siblings of 22 groups: restores exact (0 mm / 0°, 100 %); replay rotation error at the window end median 1.2° but mean 13.9°, 80 % within 10°, 31 % diverging > 10° at some tick (the container's tipping branches are chaotic under identical commands); simulator-ranked siblings ρ 0.79, regret 14.1°, top-1 0.64, top-3 0.91; 61 ms per tick (loaded CPU).
- Reading: the reset is sufficient; the residual variance is physical, not a restore defect. It is the noise floor for every predictor on H (regret cannot be measured below ≈ 14° single-realisation; expected-regret with repeated realisations is the fair measure, PLAN §6.3). B's floor is ≈ 0.1°.

## 5.18 Tiny-set fit — fresh ensemble, track B: SUPPORTED (2026-11-24 10:56; results/phase_5/5.18/B/ens_overfit64)
- 5 members × (653 → 512 × 3 → 1,620), 8.46 M parameters, trained 1500 steps (batch 64, 96,000 examples, 13 min on 3 CPU threads) on 64 fixed chunks and validated on the same chunks: rotation error at tick 40 7.6° (median 4.6°; no motion 19.9°), tick 10 5.8° (no motion 13.0°), position 1.7 cm, closest member 2.0°, member spread 9.2°; curve (step, rot40): [(250, 19.6), (500, 10.9), (750, 8.7), (1000, 7.9), (1250, 7.7), (1499, 7.6)].
- Reading: the scalar representation, targets and optimisation are wired correctly for the MLP (the fit is far below no motion and still improving at 1,500 steps); residual error at the end comes from the longest, most rotating chunks.

## 5.12 First bounded datasets (2026-11-24 10:56; results/phase_5/5.12/<track>/r0 + r1, scripts/v5/play5.py arm M, all six families + 20 % random, seeds 5012 / 5112)
| track | independent roots (scenes) | executed siblings | sibling groups ≥ 3 | support-face changes | losses | charged ticks |
|---|---:|---:|---:|---:|---:|---:|
| B | 12 | 449 | 64 | 1 | 8 | 18,964 |
| H | 12 | 417 | 59 | 135 | 23 | 19,559 |

Plus the 5.01 r0 (159 / 153) and, for B, the scripted 5.06 / 5.07 runs (128 / 110) as additional training roots; confirmation sets (seed 5013) are collected separately and opened only for the frozen 5.20 comparison. Development split = held-out lineages (20 %) inside these roots (chunks41 rule). The plan's 64 roots × 8 branches are not reached yet (12 roots per track with 4–12 decisions each); r1 adds 10 independent roots per track at 4 decisions each.

## 5.19 Tiny-set fit — prediction-only DiT, track B: NOT FITTED at the first pulse (2026-11-24 10:59; results/phase_5/5.19/B/dit_overfit64)
- 9.79 M parameters, ε-prediction, 1500 steps (batch 64 = 96,000 examples ≈ 1,500 passes over the 64 chunks, 5 min incl. the CPU start), validated on the same 64 chunks with 8 DDIM-10 samples: sample-mean rotation error at tick 40 20.0° (median 15.3°; no motion 20.4°), tick 10 17.8°, position 5.2 cm, closest sample 8.8°, spread 23.3°; curve (step, rot40): [(250, 52.1), (500, 22.5), (750, 21.6), (1000, 21.3), (1250, 20.6), (1499, 20.5)]. Training ε-loss 1.11 → 0.064.
- Signature (PLAN §8): ensemble fits, DiT does not → diffusion implementation / target parameterisation / schedule / stability diagnostics before any data increase or the 5.20 budget comparison. The samples surround the truth (closest 8.8°) but stay diffuse (spread 23°), so the ε-model has not sharpened in 1,500 steps. Running: (a) x0-prediction variant (5.23; same model, loss on the clean future tokens), (b) second pulse of the ε model to 3,000 steps (5.21). Chain 5.20 held until this resolves.

## 5.23 / 5.21 Diffusion target parameterisation — track B: x0 PREDICTION FITS, ε DOES NOT (2026-11-24 11:06; results/phase_5/5.19/B/dit_overfit64_x0, dit_overfit64)
- Same DiT (9.79 M), same 64 chunks, same optimiser: predicting the clean future tokens (x0) reaches 3.2° at tick 40 (median 2.5°, position 0.9 cm, closest sample 1.9°, spread 1.2°) after 1,500 steps — curve [(250, 19.2), (500, 14.0), (750, 9.3), (1000, 5.4), (1250, 3.8), (1499, 3.3)]; the ε-prediction model after a second pulse to 3,000 steps reaches 16.9° (median 10.6°, spread 17.8°) — curve [(250, 52.1), (500, 22.5), (750, 21.6), (1000, 21.3), (1250, 20.6), (1499, 20.5), (1500, 20.5), (1750, 20.0), (2000, 19.4), (2250, 18.7), (2500, 18.0), (2750, 17.8), (2999, 17.4)]. The ensemble reached 7.6° at 1,500 steps.
- Reading: on these low-dimensional physical tokens the ε target makes the DDIM samples sharpen very slowly (the loss falls but the samples stay diffuse); the x0 target removes the problem. Decision (registered): the Phase 5 DiT uses x0 prediction; 5.19 (B) is **supported** with it. This also bears on Phase 3.12 / 4.1, which used ε prediction throughout.

## 5.20 First practical-budget comparison — track B (long box), 2026-11-24 11:16
Identical roots (5.12 r0 + r1, 5.01 r0, 5.06 / 5.07 scripted; 924 training episodes), identical scalar inputs and 20 × 81 future targets, 3,000 steps at batch 128, seed 0, 8 samples / 5 members at evaluation, DDIM 10 steps. DiT = x0 prediction (5.23). Historical ensemble = the Phase 3.8 L1 with its geometry inputs (reproduction anchor, not a same-input control).

Development set (121 held-out val-lineage chunks, 16 same-start groups):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | ρ / regret (°) / top-1 / top-3 (groups) | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| dit5_dit_x0_s0 | 121 | 8.9 / – / 8.9 | 7.3 / 8.6 | 2.4 | 5.5 | 3.1 | 0.33 | – | – | 4.56 | 0.12 / 8.3 / 0.38 / 0.50 (16) | 9789265 | 2 |
| ens5_ens_s0 | 121 | 8.6 / – / 8.6 | 7.4 / 8.8 | 2.7 | 5.7 | 3.7 | 0.32 | – | – | 3.99 | 0.26 / 8.8 / 0.19 / 0.69 (16) | 8456100 | 0 |
| l1_38b | 121 | 9.0 / – / 9.0 | 7.5 / 9.0 | 2.7 | 7.2 | 1.9 | 0.38 | – | – | 4.42 | 0.41 / 4.9 / 0.38 / 0.75 (16) | 5 | 0 |
| nomotion | 121 | 14.7 / – / 14.7 | 11.2 / 14.3 | 5.9 | 14.7 | 0.0 | 0.85 | – | – | 4.56 | -0.02 / 12.5 / 0.12 / 0.31 (16) | 8 | 35 |

No-motion reference: rot40 14.7° (face nan°), pos40 5.9 cm; n = 121.

Confirmation set (sealed collection, seed 5013: 162 chunks, 24 groups; opened once for this table):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | ρ / regret (°) / top-1 / top-3 (groups) | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| dit5_dit_x0_s0 | 162 | 7.1 / – / 7.1 | 5.7 / 6.9 | 2.2 | 3.9 | 3.6 | 0.27 | – | – | 3.54 | 0.27 / 7.1 / 0.29 / 0.67 (24) | 9789265 | 5 |
| ens5_ens_s0 | 162 | 9.3 / – / 9.3 | 7.6 / 9.0 | 2.6 | 6.2 | 4.5 | 0.32 | – | – | 3.89 | 0.23 / 6.5 / 0.25 / 0.58 (24) | 8456100 | 0 |
| l1_38b | 162 | 8.0 / – / 8.0 | 6.5 / 7.7 | 1.9 | 6.4 | 1.8 | 0.28 | – | – | 4.09 | 0.56 / 3.9 / 0.54 / 0.83 (24) | 5 | 1 |
| nomotion | 162 | 13.1 / – / 13.1 | 9.4 / 12.7 | 5.1 | 13.1 | 0.0 | 0.74 | – | – | 4.40 | 0.03 / 8.2 / 0.17 / 0.54 (24) | 8 | 1 |

No-motion reference: rot40 13.1° (face nan°), pos40 5.1 cm; n = 162.

- Reading (PLAN §6.3 margins, pre-registered defaults): **DiT works** on the box — it beats no motion on every horizon (confirm 7.1° vs 13.1° at tick 40; 5.7° vs 9.4° at tick 10) and ranks above a random selector (ρ 0.27, top-3 0.67). **Not a promising replacement by the ranking criterion**: same-root top-1 regret 7.1° vs the fresh ensemble's 6.5° (dev 8.3° vs 8.8°), i.e. level within the noise of 16–24 groups, while the plan asks for ≈ 10 % lower regret. The DiT does predict better than the fresh ensemble on the confirmation set (7.1° vs 9.3° mean, closest sample 3.9° vs 6.2°, energy score 0.27 vs 0.32; dev 8.9° vs 8.6° level), which supports a distribution-modelling claim only. The historical ensemble ranks best on both sets (regret 3.9° / 4.9°, ρ 0.56 / 0.41) despite similar mean error — its 5 members are far more consistent (spread 1.8°), and it was trained on 50 × more data with geometry.
- Verdict 5.20 (B): DiT works; replacement **inconclusive** at this budget (one seed, 24 groups; prediction advantage without ranking advantage). Next per PLAN: 5.21 one additional pulse for both; 5.28 seeds before any architectural conclusion.

## 5.20 First practical-budget comparison — track H (hollow container), 2026-11-24 11:25
Identical roots (5.12 r0 + r1, 5.01 r0), 3,000 steps, batch 128, seed 0; DiT = x0 prediction; 8 samples / 5 members. Noise floor from 5.01: 31 % of branches chaotic, simulator-ranked regret 14°.

Development set (58 held-out chunks, 8 groups):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | ρ / regret (°) / top-1 / top-3 (groups) | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| dit5_dit_x0_s0 | 58 | 39.9 / 62.5 / 29.7 | 33.3 / 39.7 | 3.9 | 27.3 | 18.2 | 0.84 | 0.61 | 0.37 | 7.25 | 0.29 / 18.7 / 0.38 / 0.75 (8) | 9789265 | 1 |
| ens5_ens_s0 | 58 | 41.6 / 66.3 / 30.5 | 35.8 / 40.8 | 3.9 | 33.5 | 10.1 | 0.93 | 0.44 | 0.24 | 15.88 | 0.19 / 13.1 / 0.38 / 0.62 (8) | 8456100 | 0 |
| l1_38b | 58 | 37.3 / 76.1 / 19.9 | 29.1 / 36.8 | 3.9 | 30.3 | 7.7 | 0.91 | 0.28 | 0.22 | 16.54 | 0.36 / 16.2 / 0.25 / 0.75 (8) | 5 | 0 |
| nomotion | 58 | 45.0 / 85.1 / 27.0 | 34.6 / 45.1 | 6.5 | 45.0 | 0.0 | 1.43 | 0.00 | 0.00 | 10.69 | 0.02 / 40.6 / 0.12 / 0.50 (8) | 8 | 0 |

No-motion reference: rot40 45.0° (face 85.1°), pos40 6.5 cm; n = 58.

Confirmation set (sealed, seed 5013: 125 chunks, 19 groups):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | ρ / regret (°) / top-1 / top-3 (groups) | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| dit5_dit_x0_s0 | 125 | 48.8 / 67.0 / 34.1 | 41.9 / 49.0 | 5.6 | 35.4 | 20.4 | 1.13 | 0.50 | 0.27 | 10.45 | 0.20 / 35.0 / 0.16 / 0.58 (19) | 9789265 | 2 |
| ens5_ens_s0 | 125 | 52.1 / 73.5 / 34.8 | 40.7 / 52.1 | 5.3 | 42.9 | 14.4 | 1.19 | 0.38 | 0.12 | 18.19 | 0.35 / 24.2 / 0.32 / 0.53 (19) | 8456100 | 0 |
| l1_38b | 125 | 46.5 / 68.0 / 29.0 | 36.0 / 45.3 | 5.5 | 40.5 | 7.6 | 1.24 | 0.39 | 0.32 | 28.76 | 0.32 / 18.1 / 0.42 / 0.42 (19) | 5 | 0 |
| nomotion | 125 | 55.0 / 84.3 / 31.3 | 39.8 / 53.0 | 7.1 | 55.0 | 0.0 | 1.67 | 0.00 | 0.00 | 12.84 | -0.03 / 29.6 / 0.21 / 0.53 (19) | 8 | 0 |

No-motion reference: rot40 55.0° (face 84.3°), pos40 7.1 cm; n = 125.

- Reading: on this chaotic system every learned model is within 3–8° of no motion overall; the gains are on the support-change chunks (confirm: DiT 67.0°, historical ensemble 68.0°, fresh ensemble 73.5°, no motion 84.3°) and the DiT has the best support-change recall (0.50 / 0.61) and energy score (1.13 vs 1.19 / 1.24). Its same-start ranking is the worst (confirm regret 35.0° vs 24.2° fresh / 18.1° historical, and above no motion's 29.6°; ρ 0.20) with a 20° sample spread. Signature (PLAN §8): "DiT has better distribution scores but worse ranking" → sample aggregation / calibration / cost sensitivity / near-tie analysis before any architectural conclusion. One obvious suspect is the aggregator: the ranking score is the rotation magnitude of the sample-MEAN rotation, which shrinks for diffuse sample sets (the plan warns that averaging incompatible rotations creates a nonexistent intermediate outcome); the prescribed per-sample cost aggregation (expected magnitude) is run next.
- Verdict 5.20 (H): DiT works on support-change prediction (not on ordinary motion, where nothing beats no motion by much); replacement **inconclusive / ranking inferior at this budget**.

## 5.20 rescored with two ranking aggregators (2026-11-24 11:27; supersedes the tables above — the dev sets were rebuilt (B 25 groups, H 10 groups) and the confirmation sets are the sealed collections; results/phase_5/analysis/table5_*.md, gate records analysis/gate/)
Aggregators: "mean-rotation rank" scores each branch by the rotation magnitude of the sample-mean rotation (the Phase 3.12 / 4.1 convention); "per-sample-cost rank" by the expected magnitude over samples (PLAN_5 §4.4: score each sampled trajectory, then aggregate).

B dev:
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 173 | 7.6 / – / 7.6 | 6.4 / 7.4 | 2.1 | 4.6 | 3.3 | 0.28 | – | – | 4.08 | 0.15 / 6.6 / 0.32 / 0.64 (25) | 0.20 / 6.6 / 0.28 | 9789265 | 3 |
| ens5_ens_s0 | 173 | 8.5 / – / 8.5 | 7.0 / 8.7 | 2.5 | 5.6 | 3.6 | 0.31 | – | – | 4.02 | 0.23 / 6.1 / 0.28 / 0.64 (25) | 0.25 / 6.1 / 0.28 | 8456100 | 0 |
| l1_38b | 173 | 8.9 / – / 8.9 | 7.2 / 8.8 | 2.5 | 7.0 | 1.9 | 0.35 | – | – | 4.25 | 0.40 / 4.1 / 0.36 / 0.76 (25) | 0.41 / 4.0 / 0.40 | 5 | 0 |
| nomotion | 173 | 14.6 / – / 14.6 | 11.4 / 14.3 | 5.7 | 14.6 | 0.0 | 0.83 | – | – | 4.56 | 0.03 / 11.2 / 0.12 / 0.44 (25) | -0.04 / 12.0 / 0.12 | 8 | 0 |

No-motion reference: rot40 14.6° (face nan°), pos40 5.7 cm; n = 173.

B confirm:
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 162 | 7.1 / – / 7.1 | 5.7 / 6.9 | 2.2 | 3.9 | 3.6 | 0.27 | – | – | 3.54 | 0.31 / 7.1 / 0.29 / 0.71 (24) | 0.27 / 7.1 / 0.29 | 9789265 | 3 |
| ens5_ens_s0 | 162 | 9.3 / – / 9.3 | 7.6 / 9.0 | 2.6 | 6.2 | 4.5 | 0.32 | – | – | 3.89 | 0.18 / 6.6 / 0.21 / 0.58 (24) | 0.23 / 6.5 / 0.25 | 8456100 | 0 |
| l1_38b | 162 | 8.0 / – / 8.0 | 6.5 / 7.7 | 1.9 | 6.4 | 1.8 | 0.28 | – | – | 4.09 | 0.57 / 3.9 / 0.54 / 0.83 (24) | 0.56 / 3.9 / 0.54 | 5 | 0 |
| nomotion | 162 | 13.1 / – / 13.1 | 9.4 / 12.7 | 5.1 | 13.1 | 0.0 | 0.74 | – | – | 4.40 | 0.00 / 8.4 / 0.12 / 0.50 (24) | 0.03 / 8.2 / 0.17 | 8 | 0 |

No-motion reference: rot40 13.1° (face nan°), pos40 5.1 cm; n = 162.

H dev:
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 66 | 36.1 / 62.5 / 26.2 | 30.0 / 36.1 | 3.6 | 24.9 | 16.7 | 0.77 | 0.61 | 0.37 | 6.77 | 0.37 / 15.1 / 0.40 / 0.70 (10) | 0.33 / 15.1 / 0.40 | 9789265 | 1 |
| ens5_ens_s0 | 66 | 38.1 / 66.3 / 27.5 | 32.8 / 37.6 | 3.6 | 30.6 | 9.9 | 0.84 | 0.44 | 0.24 | 14.54 | 0.22 / 10.6 / 0.40 / 0.70 (10) | 0.21 / 10.6 / 0.40 | 8456100 | 0 |
| l1_38b | 66 | 34.6 / 76.1 / 19.0 | 26.6 / 34.2 | 3.6 | 28.3 | 7.0 | 0.85 | 0.28 | 0.22 | 15.48 | 0.19 / 14.1 / 0.30 / 0.80 (10) | 0.21 / 14.1 / 0.30 | 5 | 0 |
| nomotion | 66 | 41.9 / 85.1 / 25.7 | 31.8 / 42.0 | 6.3 | 41.9 | 0.0 | 1.36 | 0.00 | 0.00 | 10.00 | -0.04 / 44.5 / 0.20 / 0.60 (10) | 0.01 / 37.6 / 0.20 | 8 | 0 |

No-motion reference: rot40 41.9° (face 85.1°), pos40 6.3 cm; n = 66.

H confirm:
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 125 | 48.8 / 67.0 / 34.1 | 41.9 / 49.0 | 5.6 | 35.4 | 20.4 | 1.13 | 0.50 | 0.27 | 10.45 | 0.25 / 31.4 / 0.21 / 0.68 (19) | 0.20 / 35.0 / 0.16 | 9789265 | 2 |
| ens5_ens_s0 | 125 | 52.1 / 73.5 / 34.8 | 40.7 / 52.1 | 5.3 | 42.9 | 14.4 | 1.19 | 0.38 | 0.12 | 18.19 | 0.35 / 23.8 / 0.32 / 0.53 (19) | 0.35 / 24.2 / 0.32 | 8456100 | 0 |
| l1_38b | 125 | 46.5 / 68.0 / 29.0 | 36.0 / 45.3 | 5.5 | 40.5 | 7.6 | 1.24 | 0.39 | 0.32 | 28.76 | 0.27 / 22.0 / 0.42 / 0.42 (19) | 0.32 / 18.1 / 0.42 | 5 | 0 |
| nomotion | 125 | 55.0 / 84.3 / 31.3 | 39.8 / 53.0 | 7.1 | 55.0 | 0.0 | 1.67 | 0.00 | 0.00 | 12.84 | 0.00 / 30.7 / 0.21 / 0.53 (19) | -0.03 / 29.6 / 0.21 | 8 | 0 |

No-motion reference: rot40 55.0° (face 84.3°), pos40 7.1 cm; n = 125.

- Aggregation diagnostic (PLAN §8 "better distribution, worse ranking"): the two aggregators give the same regret within 1° on the box and within 4° on the container (DiT H confirm 31.4° vs 35.0°); the DiT's ranking deficit on H is therefore not an artefact of averaging incompatible rotations. Remaining candidates: calibration / spread (the DiT's 20° spread on H vs 14° ensemble), near-ties, optimisation budget (5.21), seeds (5.28).
- Standing verdict: box — DiT predicts best of the fresh models (confirm 7.1° vs 9.3°), ranks level with the fresh ensemble (7.1° vs 6.5–6.6°), below the historical ensemble (3.9°); container — DiT best on support-change prediction and energy score, worst ranking (31–35° vs 24°). "DiT works" on both; "promising replacement" not met on either at 3k steps / one seed.

## 5.21 Second training pulse — track B (2026-11-24 11:58; 6,000 steps from scratch, same roots / seed; results/phase_5/5.21/B; tables below include the 3k models)
B dev (173 chunks, 25 groups):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 173 | 7.6 / – / 7.6 | 6.4 / 7.4 | 2.1 | 4.6 | 3.3 | 0.28 | – | – | 4.08 | 0.15 / 6.6 / 0.32 / 0.64 (25) | 0.20 / 6.6 / 0.28 | 9789265 | 3 |
| dit5_dit_x0_s0_6k | 173 | 6.9 / – / 6.9 | 5.5 / 6.7 | 1.8 | 4.9 | 1.7 | 0.25 | – | – | 3.89 | 0.29 / 5.2 / 0.40 / 0.76 (25) | 0.27 / 5.3 / 0.32 | 9789265 | 5 |
| ens5_ens_s0 | 173 | 8.5 / – / 8.5 | 7.0 / 8.7 | 2.5 | 5.6 | 3.6 | 0.31 | – | – | 4.02 | 0.23 / 6.1 / 0.28 / 0.64 (25) | 0.25 / 6.1 / 0.28 | 8456100 | 0 |
| ens5_ens_s0_6k | 173 | 8.0 / – / 8.0 | 6.5 / 7.7 | 2.2 | 5.4 | 3.9 | 0.26 | – | – | 3.63 | 0.20 / 5.3 / 0.16 / 0.64 (25) | 0.20 / 5.6 / 0.16 | 8456100 | 0 |
| l1_38b | 173 | 8.9 / – / 8.9 | 7.2 / 8.8 | 2.5 | 7.0 | 1.9 | 0.35 | – | – | 4.25 | 0.40 / 4.1 / 0.36 / 0.76 (25) | 0.41 / 4.0 / 0.40 | 5 | 0 |
| nomotion | 173 | 14.6 / – / 14.6 | 11.4 / 14.3 | 5.7 | 14.6 | 0.0 | 0.83 | – | – | 4.56 | 0.03 / 11.2 / 0.12 / 0.44 (25) | -0.04 / 12.0 / 0.12 | 8 | 0 |

No-motion reference: rot40 14.6° (face nan°), pos40 5.7 cm; n = 173.

B confirm (sealed, 162 chunks, 24 groups):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 162 | 7.1 / – / 7.1 | 5.7 / 6.9 | 2.2 | 3.9 | 3.6 | 0.27 | – | – | 3.54 | 0.31 / 7.1 / 0.29 / 0.71 (24) | 0.27 / 7.1 / 0.29 | 9789265 | 3 |
| dit5_dit_x0_s0_6k | 162 | 7.1 / – / 7.1 | 5.5 / 6.5 | 1.9 | 4.4 | 2.5 | 0.26 | – | – | 3.53 | 0.21 / 5.9 / 0.33 / 0.67 (24) | 0.16 / 5.8 / 0.33 | 9789265 | 5 |
| ens5_ens_s0 | 162 | 9.3 / – / 9.3 | 7.6 / 9.0 | 2.6 | 6.2 | 4.5 | 0.32 | – | – | 3.89 | 0.18 / 6.6 / 0.21 / 0.58 (24) | 0.23 / 6.5 / 0.25 | 8456100 | 0 |
| ens5_ens_s0_6k | 162 | 9.1 / – / 9.1 | 7.4 / 8.8 | 2.3 | 5.9 | 5.3 | 0.28 | – | – | 4.00 | 0.27 / 6.7 / 0.17 / 0.54 (24) | 0.25 / 6.4 / 0.21 | 8456100 | 0 |
| l1_38b | 162 | 8.0 / – / 8.0 | 6.5 / 7.7 | 1.9 | 6.4 | 1.8 | 0.28 | – | – | 4.09 | 0.57 / 3.9 / 0.54 / 0.83 (24) | 0.56 / 3.9 / 0.54 | 5 | 0 |
| nomotion | 162 | 13.1 / – / 13.1 | 9.4 / 12.7 | 5.1 | 13.1 | 0.0 | 0.74 | – | – | 4.40 | 0.00 / 8.4 / 0.12 / 0.50 (24) | 0.03 / 8.2 / 0.17 | 8 | 0 |

No-motion reference: rot40 13.1° (face nan°), pos40 5.1 cm; n = 162.

- Reading: the extra budget helps the DiT more than the ensemble. DiT 6k: dev 6.9° (3k 7.6°), confirm 7.1° (= 3k) with the sample spread halved (1.7° / 2.5°) and the ranking regret down from 6.6° / 7.1° to 5.2° / 5.9°; ensemble 6k: 8.0° / 9.1° (3k 8.5° / 9.3°), regret 5.3° / 6.7°. At 6k the DiT is ahead of the fresh ensemble on prediction (confirm −22 %) and on confirmation-set regret (5.9° vs 6.7°, −12 %, at the plan's ≈ 10 % margin) but level on the dev groups (5.2° vs 5.3°); both remain behind the historical ensemble's ranking (3.9° / 4.1°). Budget-dependent finding; seeds (5.28) decide. Registered: 5.28 runs at 6,000 steps.

## 5.21 Second training pulse — track H (2026-11-24 12:33; 6,000 steps from scratch; results/phase_5/5.21/H)
H dev (58 chunks, 10 groups):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 66 | 36.1 / 62.5 / 26.2 | 30.0 / 36.1 | 3.6 | 24.9 | 16.7 | 0.77 | 0.61 | 0.37 | 6.77 | 0.37 / 15.1 / 0.40 / 0.70 (10) | 0.33 / 15.1 / 0.40 | 9789265 | 1 |
| dit5_dit_x0_s0_6k | 66 | 38.2 / 73.1 / 25.1 | 31.8 / 38.8 | 4.0 | 31.6 | 8.6 | 0.92 | 0.78 | 0.46 | 15.19 | 0.30 / 16.5 / 0.40 / 0.80 (10) | 0.29 / 16.5 / 0.40 | 9789265 | 102 |
| ens5_ens_s0 | 66 | 38.1 / 66.3 / 27.5 | 32.8 / 37.6 | 3.6 | 30.6 | 9.9 | 0.84 | 0.44 | 0.24 | 14.54 | 0.22 / 10.6 / 0.40 / 0.70 (10) | 0.21 / 10.6 / 0.40 | 8456100 | 0 |
| ens5_ens_s0_6k | 66 | 36.4 / 62.4 / 26.7 | 31.6 / 35.6 | 3.9 | 26.7 | 18.8 | 0.75 | 0.72 | 0.32 | 8.46 | 0.31 / 12.4 / 0.50 / 0.70 (10) | 0.26 / 16.7 / 0.50 | 8456100 | 0 |
| l1_38b | 66 | 34.6 / 76.1 / 19.0 | 26.6 / 34.2 | 3.6 | 28.3 | 7.0 | 0.85 | 0.28 | 0.22 | 15.48 | 0.19 / 14.1 / 0.30 / 0.80 (10) | 0.21 / 14.1 / 0.30 | 5 | 0 |
| nomotion | 66 | 41.9 / 85.1 / 25.7 | 31.8 / 42.0 | 6.3 | 41.9 | 0.0 | 1.36 | 0.00 | 0.00 | 10.00 | -0.04 / 44.5 / 0.20 / 0.60 (10) | 0.01 / 37.6 / 0.20 | 8 | 0 |

No-motion reference: rot40 41.9° (face 85.1°), pos40 6.3 cm; n = 66.

H confirm (sealed, 125 chunks, 19 groups):
| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| dit5_dit_x0_s0 | 125 | 48.8 / 67.0 / 34.1 | 41.9 / 49.0 | 5.6 | 35.4 | 20.4 | 1.13 | 0.50 | 0.27 | 10.45 | 0.25 / 31.4 / 0.21 / 0.68 (19) | 0.20 / 35.0 / 0.16 | 9789265 | 2 |
| dit5_dit_x0_s0_6k | 125 | 56.5 / 69.8 / 45.6 | 43.4 / 53.7 | 5.8 | 45.4 | 13.4 | 1.36 | 0.55 | 0.31 | 23.23 | 0.10 / 29.9 / 0.11 / 0.42 (19) | 0.12 / 29.9 / 0.11 | 9789265 | 3 |
| ens5_ens_s0 | 125 | 52.1 / 73.5 / 34.8 | 40.7 / 52.1 | 5.3 | 42.9 | 14.4 | 1.19 | 0.38 | 0.12 | 18.19 | 0.35 / 23.8 / 0.32 / 0.53 (19) | 0.35 / 24.2 / 0.32 | 8456100 | 0 |
| ens5_ens_s0_6k | 125 | 53.3 / 73.7 / 36.7 | 40.9 / 51.9 | 5.5 | 41.3 | 26.4 | 1.10 | 0.61 | 0.16 | 11.45 | 0.28 / 21.5 / 0.32 / 0.58 (19) | 0.25 / 24.6 / 0.26 | 8456100 | 0 |
| l1_38b | 125 | 46.5 / 68.0 / 29.0 | 36.0 / 45.3 | 5.5 | 40.5 | 7.6 | 1.24 | 0.39 | 0.32 | 28.76 | 0.27 / 22.0 / 0.42 / 0.42 (19) | 0.32 / 18.1 / 0.42 | 5 | 0 |
| nomotion | 125 | 55.0 / 84.3 / 31.3 | 39.8 / 53.0 | 7.1 | 55.0 | 0.0 | 1.67 | 0.00 | 0.00 | 12.84 | 0.00 / 30.7 / 0.21 / 0.53 (19) | -0.03 / 29.6 / 0.21 | 8 | 0 |

No-motion reference: rot40 55.0° (face 84.3°), pos40 7.1 cm; n = 125.

- Reading: on the container the longer pulse does not help and hurts the DiT on the sealed set: DiT 6k 56.5° overall (3k 48.8°; no motion 55.0°) and 69.8° on support changes (3k 67.0°), spread 13° (3k 20°) — sharper but less accurate, the signature of overfitting the 12-root set; its ranking stays at the no-motion level (regret 29.9°). The ensemble is stable across pulses (52.1° → 53.3°; regret 23.8° → 21.5°) and the historical ensemble remains best overall (46.5°, regret 18–22°). Verdict 5.21 (H): more optimisation does not rescue the DiT here; within this data regime the fresh ensemble ranks better and the DiT's only advantage is support-change prediction at the shorter budget. Per PLAN §11: "ensemble dominates in the low-data regime" — report the regime, do not select an architecture universally; the next informative test on H is data volume (5.26) and repeated-realisation regret, not more steps.

## 5.28 Repeatability — track B (2026-11-24 13:12; three seeds at 6,000 steps: s0 from 5.21, s1 / s2 from results/phase_5/5.28; scripts/v5/seeds5.py)
# 5.28 seeds — track B, set dev (6,000 steps; s0 from 5.21, s1 / s2 from 5.28; mean ± std over available seeds)

| model | seeds | rot40 all (°) | rot40 support change (°) | rot10 (°) | pos40 (cm) | closest | spread | energy | face recall | ρ / regret (°) [mean rotation] | ρ / regret [per sample] |
|---|---:|---|---|---|---|---|---|---|---|---|---|
| dit | 3 | 6.6 ± 0.2 | – | 5.3 ± 0.1 | 1.7 ± 0.1 | 4.9 ± 0.1 | 1.6 ± 0.1 | 0.25 ± 0.01 | – | 0.20 ± 0.07 / 5.7 ± 0.9 | 0.19 ± 0.07 / 5.7 ± 0.8 |
| ens | 3 | 7.7 ± 0.2 | – | 6.5 ± 0.0 | 2.2 ± 0.0 | 5.2 ± 0.2 | 4.1 ± 0.2 | 0.26 ± 0.00 | – | 0.14 ± 0.04 / 5.5 ± 0.6 | 0.16 ± 0.03 / 5.2 ± 0.6 |
| historical ensemble (reference) | – | 8.9 | – | 7.2 | 2.5 | 7.0 | 1.9 | 0.35 | – | 0.40 / 4.1 | 0.41 / 4.0 |
| no motion (reference) | – | 14.6 | – | 11.4 | 5.7 | 14.6 | 0.0 | 0.83 | – | 0.03 / 11.2 | -0.04 / 12.0 |

Paired seed-wise DiT − ensemble (negative = DiT better): rot40: mean -1.07, range [-1.15, -0.97] over 3 seeds; regret: mean +0.24, range [-0.08, +0.63] over 3 seeds; regret_exp: mean +0.52, range [-0.33, +1.27] over 3 seeds; energy: mean -0.01, range [-0.02, -0.00] over 3 seeds

# 5.28 seeds — track B, set confirm (6,000 steps; s0 from 5.21, s1 / s2 from 5.28; mean ± std over available seeds)

| model | seeds | rot40 all (°) | rot40 support change (°) | rot10 (°) | pos40 (cm) | closest | spread | energy | face recall | ρ / regret (°) [mean rotation] | ρ / regret [per sample] |
|---|---:|---|---|---|---|---|---|---|---|---|---|
| dit | 3 | 7.2 ± 0.3 | – | 5.4 ± 0.1 | 1.7 ± 0.1 | 4.8 ± 0.3 | 2.1 ± 0.3 | 0.25 ± 0.01 | – | 0.28 ± 0.12 / 5.6 ± 0.2 | 0.28 ± 0.12 / 5.6 ± 0.1 |
| ens | 3 | 9.3 ± 0.4 | – | 7.6 ± 0.2 | 2.3 ± 0.0 | 5.8 ± 0.1 | 5.5 ± 0.3 | 0.28 ± 0.01 | – | 0.21 ± 0.05 / 6.7 ± 0.6 | 0.24 ± 0.02 / 6.7 ± 0.8 |
| historical ensemble (reference) | – | 8.0 | – | 6.5 | 1.9 | 6.4 | 1.8 | 0.28 | – | 0.57 / 3.9 | 0.56 / 3.9 |
| no motion (reference) | – | 13.1 | – | 9.4 | 5.1 | 13.1 | 0.0 | 0.74 | – | 0.00 / 8.4 | 0.03 / 8.2 |

Paired seed-wise DiT − ensemble (negative = DiT better): rot40: mean -2.07, range [-2.88, -1.33] over 3 seeds; regret: mean -1.05, range [-1.83, -0.48] over 3 seeds; regret_exp: mean -1.06, range [-2.14, -0.44] over 3 seeds; energy: mean -0.03, range [-0.04, -0.02] over 3 seeds

- Reading: the DiT's prediction advantage over the fresh ensemble is repeatable (dev 6.6 ± 0.2° vs 7.7 ± 0.2°, confirm 7.2 ± 0.3° vs 9.3 ± 0.4°; paired per seed −1.0 to −2.9°, every seed) with a consistently smaller spread (1.6–2.1° vs 4.1–5.5°) and a better energy score. Same-start ranking: on the sealed confirmation set the DiT's regret is lower in every seed (5.6 ± 0.2° vs 6.7 ± 0.6°, paired −0.5 to −1.8°, ≈ −16 %), on the dev groups the two are level (5.7 ± 0.9° vs 5.5 ± 0.6°). The historical geometry-aware ensemble still ranks best on both sets (3.9° / 4.1°) with a similar or worse mean error.
- Verdict 5.28 (B): **supported, scoped** — "DiT is a promising replacement" for the fresh same-input ensemble on the box (prediction clearly, ranking by the confirmation-set margin only; the plan's ≈ 10 % regret margin is met on confirm, not on dev). Architecture-wide claims remain scoped to this fixed system, one grasp and 12 training roots. Eligible for the closed-loop screen (5.29–5.31) once the fixed-system MPC harness exists.

## 5.29–5.31 Closed-loop screen, track B — PRE-REGISTERED (written 2026-11-24 13:30 before the runs; scripts/v5/mpc5.py)
- Question: does the DiT's offline prediction / ranking advantage (5.28) carry into model-dependent MPC on the fixed box system, and is the online input contract (nominal commands) the limiting factor?
- Common pipeline (every arm): fresh starts of the frozen start family (play5 roots, scene seed from `--seed 5290`, root r = 0…31), one planar goal per root frozen by the root seed (COM displacement 6 cm in a random direction ≥ 5 cm from the step footprint and ≥ 10 cm from the table edge, yaw ±U(30°, 75°) about the vertical), the SAME goal-agnostic proposal pool at every decision (K = 8 library draws of the Phase 5 families at the current state, entry-checked), the Phase 3.11 executor (NAV, acquire, core, release, settle, shared safety guards), ≤ 6 decisions, ≤ 900 ticks, stop when the measured error is ≤ 6° and ≤ 1.5 cm, then 30 zero-action hold ticks.
- Frozen cost: J = SO(3) geodesic error to the goal (°) + 2 × COM-xy error (cm) + 180 × lost; learned arms score each predicted sample / member with J and average (expected cost), under the deployable contract: measured object state + contact history at the decision tick, TCP at the candidate's pre-contact pose, action tokens = the executor's nominal commands (dry run with the object frozen; no simulator future). DiT: 8 samples, DDIM 10; ensemble: 5 members. Checkpoints: results/phase_5/5.21/B/{ens_s0_6k, dit_x0_s0_6k} (seed 0 of 5.28).
- Arms: random (uniform among valid candidates), ens5-MPC, dit5-MPC, sim-MPC (privileged: every candidate simulated from the archived state, best window-end cost executed; upper-bound diagnostic). All arms run with `--rank-all`, so every decision state records the simulator cost of all K candidates, the regret of every selector at that state, and the models' rankings under both contracts (nominal = online; recorded sibling commands + recorded pre-contact TCP = offline, privileged).
- Primary measures: 5.29 — fraction of decision states with a useful candidate (best simulated window cost < current cost − 5); 5.30 — mean regret of ens5 / dit5 under nominal vs recorded commands over the same states (paired); 5.31 — sustained success (final error ≤ 10° and ≤ 2.5 cm after the hold, object not lost) on paired roots, plus final error, loss count, decisions, ticks, selector latency.
- Decision margins (PLAN_5 §6.3): "DiT works" if dit5-MPC beats random on the covered subset; "DiT is a promising replacement" if regret ≈ 10 % below ens5 at common states with no success regression; "DiT improves control" needs ≥ 5 pp paired success gain — a 32-root screen will usually be unable to establish that margin and is reported as inconclusive if the interval includes 0. If sim-MPC itself fails, the proposal pool is the bottleneck (5.29) and the learned comparison is reported as conditional on it.
- Budget: 32 roots × 4 arms, 8 guarded CPU units (6 GB cap each, OMP 1). Smoke test (root 0, random arm, K 4, 2 decisions): 19 s wall, DiT 3.1 s per scoring call (K = 4), simulator restore deterministic (executed outcome = sibling outcome to 0.01 cost units).

## 5.28 Repeatability — track H (2026-11-24 14:45; three seeds at 6,000 steps: s0 from 5.21, s1 / s2 from results/phase_5/5.28/H; scripts/v5/seeds5.py; chain bdex-g5_chain28 done 14:44)
# 5.28 seeds — track H, set dev (6,000 steps; s0 from 5.21, s1 / s2 from 5.28; mean ± std over available seeds)

| model | seeds | rot40 all (°) | rot40 support change (°) | rot10 (°) | pos40 (cm) | closest | spread | energy | face recall | ρ / regret (°) [mean rotation] | ρ / regret [per sample] |
|---|---:|---|---|---|---|---|---|---|---|---|---|
| dit | 3 | 37.3 ± 1.6 | 70.7 ± 1.7 | 31.7 ± 0.1 | 3.9 ± 0.4 | 30.3 ± 0.9 | 8.5 ± 1.4 | 0.90 ± 0.03 | 0.80 ± 0.03 | 0.33 ± 0.03 / 21.5 ± 3.9 | 0.32 ± 0.03 / 21.5 ± 3.9 |
| ens | 3 | 37.2 ± 1.2 | 64.1 ± 2.0 | 32.4 ± 1.0 | 3.9 ± 0.0 | 27.4 ± 1.3 | 18.5 ± 0.7 | 0.76 ± 0.02 | 0.72 ± 0.05 | 0.34 ± 0.09 / 11.9 ± 1.9 | 0.35 ± 0.11 / 12.7 ± 3.1 |
| historical ensemble (reference) | – | 34.6 | 76.1 | 26.6 | 3.6 | 28.3 | 7.0 | 0.85 | 0.28 | 0.19 / 14.1 | 0.21 / 14.1 |
| no motion (reference) | – | 41.9 | 85.1 | 31.8 | 6.3 | 41.9 | 0.0 | 1.36 | 0.00 | -0.04 / 44.5 | 0.01 / 37.6 |

Paired seed-wise DiT − ensemble (negative = DiT better): rot40: mean +0.08, range [-3.85, +2.33] over 3 seeds; rot40_face: mean +6.57, range [+2.16, +10.67] over 3 seeds; regret: mean +9.69, range [+4.06, +12.87] over 3 seeds; regret_exp: mean +8.85, range [-0.23, +13.66] over 3 seeds; energy: mean +0.14, range [+0.08, +0.18] over 3 seeds

# 5.28 seeds — track H, set confirm (6,000 steps; s0 from 5.21, s1 / s2 from 5.28; mean ± std over available seeds)

| model | seeds | rot40 all (°) | rot40 support change (°) | rot10 (°) | pos40 (cm) | closest | spread | energy | face recall | ρ / regret (°) [mean rotation] | ρ / regret [per sample] |
|---|---:|---|---|---|---|---|---|---|---|---|---|
| dit | 3 | 54.9 ± 1.8 | 72.6 ± 2.0 | 42.4 ± 1.0 | 6.0 ± 0.3 | 45.1 ± 0.8 | 11.1 ± 1.6 | 1.37 ± 0.05 | 0.59 ± 0.04 | 0.16 ± 0.06 / 29.1 ± 2.7 | 0.16 ± 0.06 / 28.9 ± 3.9 |
| ens | 3 | 52.2 ± 1.6 | 73.0 ± 2.1 | 40.7 ± 0.3 | 5.5 ± 0.1 | 39.3 ± 1.5 | 25.5 ± 0.9 | 1.08 ± 0.01 | 0.65 ± 0.04 | 0.22 ± 0.04 / 22.1 ± 1.6 | 0.27 ± 0.02 / 23.3 ± 1.1 |
| historical ensemble (reference) | – | 46.5 | 68.0 | 36.0 | 5.5 | 40.5 | 7.6 | 1.24 | 0.39 | 0.27 / 22.0 | 0.32 / 18.1 |
| no motion (reference) | – | 55.0 | 84.3 | 39.8 | 7.1 | 55.0 | 0.0 | 1.67 | 0.00 | 0.00 / 30.7 | -0.03 / 29.6 |

Paired seed-wise DiT − ensemble (negative = DiT better): rot40: mean +2.73, range [+2.47, +3.14] over 3 seeds; rot40_face: mean -0.44, range [-3.90, +3.09] over 3 seeds; regret: mean +6.93, range [+4.91, +8.39] over 3 seeds; regret_exp: mean +5.63, range [+0.29, +11.27] over 3 seeds; energy: mean +0.29, range [+0.25, +0.36] over 3 seeds

- Reading: on the container the DiT is NOT better. Sealed confirmation set: DiT 54.9 ± 1.8° vs ensemble 52.2 ± 1.6° (DiT worse in every seed, +2.5 to +3.1°) and indistinguishable from no motion (55.0°); regret 29.1 ± 2.7° vs 22.1 ± 1.6° (worse in every seed; no motion 30.7°); energy score worse (1.37 vs 1.08). Dev set: level on rot40 (37.3 vs 37.2°) but worse on support-change chunks (70.7 vs 64.1°) and in ranking (regret 21.5 ± 3.9 vs 11.9 ± 1.9°, worse in every seed). The historical geometry-aware ensemble remains the best predictor on confirm (46.5°) and ranks level with the fresh ensemble (22.0°). The DiT's sharper samples (spread 11° vs 26°) are not better calibrated here (energy score worse): on this low-data, partly chaotic system (5.01: 31 % chaotic branches) it overfits the 12 training roots.
- Verdict 5.28 (H): **rejected within tested scope** — "DiT does not outperform the ensemble" at 417 training episodes / 12 roots and 3k–6k steps (three seeds). Retain the ensemble as the working reference for the container; the DiT remains a measured research branch. The only evidence-based follow-up is the data-volume question (5.26: nested increment, both architectures retrained), not more steps or a larger DiT.

## 5.29–5.31 Closed-loop screen, track B — PRE-REGISTERED PANEL FINAL (2026-11-24 14:56; 32 roots × 4 arms = 128 trials, all DONE; results/phase_5/5.29/B, table regenerated with `mpc5.py --table`; checkpoints results/phase_5/5.21/B/{ens_s0_6k, dit_x0_s0_6k}; harness scripts/v5/mpc5.py)
| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random | 32 | 0 / 32 (0 %) | 5 | 68.5 | 18.1 | 5.7 | 188 | – |
| ens5 | 32 | 0 / 32 (0 %) | 0 | 29.2 | 14.7 | 6.0 | 212 | 0.02 |
| dit5 | 32 | 0 / 32 (0 %) | 3 | 34.7 | 11.0 | 5.8 | 183 | 11.02 |
| sim | 32 | 7 / 32 (22 %) | 1 | 8.1 | 6.7 | 6.0 | 215 | – |

Paired dit5 − ens5 success over 32 common roots: +0 roots (dit wins 0, ens wins 0, ties 32).

Decision states with simulated candidate pools: 735 (from arms ['dit5', 'ens5', 'random', 'sim']); useful candidate (best simulated window cost < current − 5): 493 / 735.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 15.42 | 6.01 | 0.38 | 635 |
| dit5 | recorded commands (offline, privileged) | 9.09 | 0.35 | 0.53 | 654 |
| ens5 | nominal commands (online) | 15.52 | 4.78 | 0.39 | 660 |
| ens5 | recorded commands (offline, privileged) | 10.98 | 1.30 | 0.49 | 635 |
| random | nominal commands (online) | 27.71 | 15.83 | 0.19 | 648 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 735 |

Paired regret dit5 − ens5: mean +0.58 over 607 states (Wilcoxon p = 0.659).

Paired regret dit5_rec − ens5_rec: mean -2.15 over 605 states (Wilcoxon p = 0.012).

Paired regret dit5 − dit5_rec: mean +5.66 over 599 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +3.17 over 594 states (Wilcoxon p = 0.000).

Per-arm breakdown over the 32 common roots (initial rotation error 49.2° on average, initial COM error 6.0 cm): final rotation ≤ 10° — random 1, ens5 10, dit5 4, sim 24; final COM error ≤ 2.5 cm — random 0, ens5 0, dit5 0, sim 10; median final rotation / COM error — random 65.3° / 15.8 cm, ens5 17.6° / 12.8 cm, dit5 17.8° / 7.6 cm, sim 5.3° / 4.6 cm; object lost — random 5, ens5 0, dit5 3, sim 1. Selected families (all decisions): every arm mixes slide / poke / yaw arc / table pivot; the learned arms choose slide most often (55–60 of ~190).
Verdicts (pre-registered margins):
- **5.29 — proposal coverage: rejected within tested scope.** A candidate that lowers the window cost by > 5 exists in 493 / 735 decision states, yet the privileged simulator selector finishes only 7 / 32 trials: it solves the rotation (24 / 32 within 10°) while the COM drifts (only 10 / 32 within 2.5 cm), because the goal-agnostic pool rarely contains a push toward the goal position and the greedy one-step selection trades position for rotation. Under this pool no deployable selector can reach the success criterion; the learned comparison is conditional on the pool. Repair (labelled variant, running): goal-aware parameters of the same families (`--proposals goal`).
- **5.30 — online input contract: supported (it is a limiting factor).** With the deployable nominal-command contract both models rank far worse than with the recorded sibling commands at the same states: DiT regret 15.4 vs 9.1 (+5.7, p < 0.001, 599 paired states), ensemble 15.5 vs 11.0 (+3.2, p < 0.001, 594). The DiT's offline ranking advantage (−2.15 vs the ensemble with recorded commands, p 0.012, 605 states) disappears online (+0.58, n.s., 607 states). The DiT is more sensitive to the command mismatch than the ensemble. Repair (labelled variant, queued): self-consistent commands (`--contract selfcons`: the executor re-run against the model's own predicted object trajectory).
- **5.31 — DiT-MPC vs ensemble-MPC: inconclusive (not assessable under this pool).** 0 / 32 successes for both learned arms (32 paired ties), so the ≥ 5 pp margin cannot be tested. Both learned arms beat the random selector on final error (median rotation 17.6–17.8° vs 65.3°, COM 7.6–12.8 vs 15.8 cm) — "DiT works" in the ranking sense — but the DiT lost the object 3 times (ensemble 0) and costs 11.0 s per decision on the CPU (ensemble 0.02 s; K = 8, 8 samples × 10 DDIM steps).

## 5.29 repair — goal-aware proposals, track B (2026-11-24 15:04; labelled variant, NOT pre-registered; 16 roots × 4 arms = 64 trials, all DONE; results/phase_5/5.29/B_goal; same roots 0–15, goals, cost, executor, checkpoints and frozen-object nominal contract as the pre-registered panel; only the candidate parameters changed: push direction toward the goal COM (±20° jitter, used with probability 0.8 by the library proposer), yaw-arc sign = sign of the remaining yaw error and target arc = its magnitude clipped to 20–110°; pivots / seat unchanged; `mpc5.py --proposals goal`)
| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random | 16 | 0 / 16 (0 %) | 2 | 42.1 | 11.6 | 5.6 | 183 | – |
| ens5 | 16 | 0 / 16 (0 %) | 1 | 28.8 | 10.4 | 5.9 | 193 | 0.02 |
| dit5 | 16 | 4 / 16 (25 %) | 1 | 19.8 | 7.4 | 5.6 | 175 | 9.98 |
| sim | 16 | 7 / 16 (44 %) | 0 | 6.7 | 3.2 | 5.5 | 183 | – |

Paired dit5 − ens5 success over 16 common roots: +4 roots (dit wins 4, ens wins 0, ties 12).

Decision states with simulated candidate pools: 337 (from arms ['dit5', 'ens5', 'random', 'sim']); useful candidate (best simulated window cost < current − 5): 217 / 337.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 12.14 | 2.80 | 0.44 | 295 |
| dit5 | recorded commands (offline, privileged) | 9.50 | 0.00 | 0.62 | 310 |
| ens5 | nominal commands (online) | 15.35 | 4.61 | 0.38 | 307 |
| ens5 | recorded commands (offline, privileged) | 8.25 | 0.46 | 0.54 | 309 |
| random | nominal commands (online) | 22.58 | 14.50 | 0.19 | 295 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 337 |

Paired regret dit5 − ens5: mean -2.61 over 284 states (Wilcoxon p = 0.006).

Paired regret dit5_rec − ens5_rec: mean +0.49 over 295 states (Wilcoxon p = 0.351).

Paired regret dit5 − dit5_rec: mean +2.31 over 283 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +6.09 over 291 states (Wilcoxon p = 0.000).

Breakdown over the 16 roots: final rotation ≤ 10° — random 4, ens5 3, dit5 4, sim 13; COM ≤ 2.5 cm — random 1, ens5 2, dit5 5, sim 7; median final rotation / COM — random 45.0° / 7.9 cm, ens5 17.8° / 6.3 cm, dit5 16.8° / 4.8 cm, sim 5.9° / 3.0 cm; successes on roots dit5 {0, 6, 7, 15}, sim {1, 2, 3, 7, 9, 10, 12}; early stops dit5 3, sim 4.
- Reading: goal-aware parameters double the privileged selector's success (7 / 16 = 44 % vs 7 / 32 = 22 % on the same 16-root subset family — 5 / 16 on roots 0–15 of the pre-registered pool) and give the DiT arm its first closed-loop successes (4 / 16; ensemble 0 / 16; paired +4 roots, DiT wins 4, ensemble 0, 12 ties). The DiT also ranks better than the ensemble online in this pool (regret 12.1 vs 15.4, paired −2.6, p 0.006, 284 states) while the two are level with recorded commands (+0.5, n.s.); the online-contract penalty is now smaller for the DiT (+2.3) than for the ensemble (+6.1). The proposal bottleneck is only partly removed: 217 / 337 states have a useful candidate and the privileged selector still fails 9 / 16, mostly by position (7 / 16 within 2.5 cm).
- Status of the pre-registered margins under this repaired pool (post-hoc, 16 roots): "DiT works" supported (beats random: 4 / 16 vs 0 / 16, lower final error); "promising replacement" supported on ranking (−17 % regret vs the ensemble, no loss regression: 1 vs 1 lost); "DiT improves control" +25 pp paired on 16 roots — direction consistent with the margin but a 16-root screen cannot establish it (Wilson 95 % interval of 4 / 16 is 10–49 %; ensemble 0 / 16 is 0–19 %). A confirmation on 32 fresh roots with the frozen repaired pool is the next decisive test; the self-consistent-contract variant (B_goal_sc) is running on the same 16 roots.

## 5.30 repair — self-consistent command contract, track B (2026-11-24 15:52; labelled variant, NOT pre-registered; 16 roots 0–15 × learned arms, all DONE; results/phase_5/5.29/B_goal_sc; goal-aware pool as B_goal; `--contract selfcons`: the executor is dry-run a second time against the model's own predicted object trajectory and the candidate is re-scored on those commands)
| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ens5 | 16 | 0 / 16 (0 %) | 2 | 25.4 | 11.8 | 5.6 | 174 | 0.02 |
| dit5 | 16 | 0 / 16 (0 %) | 2 | 36.5 | 10.3 | 5.7 | 194 | 9.44 |

Paired dit5 − ens5 success over 16 common roots: +0 roots (dit wins 0, ens wins 0, ties 16).

Decision states with simulated candidate pools: 172 (from arms ['dit5', 'ens5']); useful candidate (best simulated window cost < current − 5): 112 / 172.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 12.84 | 2.51 | 0.45 | 149 |
| dit5 | recorded commands (offline, privileged) | 7.79 | 0.00 | 0.67 | 156 |
| dit5 | self-consistent commands (online) | 17.10 | 6.59 | 0.34 | 150 |
| ens5 | nominal commands (online) | 15.82 | 2.98 | 0.38 | 155 |
| ens5 | recorded commands (offline, privileged) | 6.51 | 0.00 | 0.59 | 157 |
| ens5 | self-consistent commands (online) | 17.42 | 5.43 | 0.35 | 152 |
| random | nominal commands (online) | 20.29 | 12.85 | 0.23 | 144 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 172 |

Paired regret dit5 − ens5: mean -1.85 over 141 states (Wilcoxon p = 0.130).

Paired regret dit5_rec − ens5_rec: mean -0.80 over 146 states (Wilcoxon p = 0.099).

Paired regret dit5 − dit5_rec: mean +7.05 over 143 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +8.32 over 147 states (Wilcoxon p = 0.000).

Paired regret dit5_sc − ens5_sc: mean -0.01 over 141 states (Wilcoxon p = 0.944).

Paired regret dit5_sc − dit5: mean +4.29 over 146 states (Wilcoxon p = 0.000).

Paired regret ens5_sc − ens5: mean +0.29 over 148 states (Wilcoxon p = 0.096).

Paired regret dit5_sc − dit5_rec: mean +9.26 over 143 states (Wilcoxon p = 0.000).

- Reading: the self-consistent contract is WORSE than the plain frozen-object nominal commands at the same decision states — DiT regret 17.1 vs 12.8 (+4.3 over 150 paired states, p < 0.001), ensemble 17.4 vs 15.8 — and removes the DiT arm's closed-loop successes on these roots (0 / 16 vs 4 / 16 with the frozen contract in B_goal; ensemble 0 / 16 both). Feeding the model's predicted motion back into the executor moves the commands further from the recorded ones (the executor's contact-closed branches react to a predicted motion that is itself inaccurate), so the error compounds instead of closing the online / offline gap (offline recorded-command regret here: DiT 7.8, ensemble 6.5).
- Verdict 5.30 repair: **rejected within tested scope**. The frozen-object nominal contract stays the deployable contract of record; closing the remaining online gap needs either executor-conditioned training targets (PLAN_5 §4.3 contract b, trained on nominal commands) or a tick-level model rolled with the controller (contract a), not a two-pass re-scoring.

## 5.31 confirmation — goal-aware pool on 32 FRESH roots (2026-11-24 17:00 FINAL; pre-declared at 15:05 as the decisive test; roots 32–63, frozen-object contract, same cost / executor / checkpoints; results/phase_5/5.29/B_goal_conf; 128 trials all DONE)
| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random | 32 | 0 / 32 (0 %) | 1 | 42.2 | 14.5 | 6.0 | 192 | – |
| ens5 | 32 | 1 / 32 (3 %) | 2 | 37.0 | 9.7 | 5.8 | 195 | 0.02 |
| dit5 | 32 | 4 / 32 (12 %) | 4 | 33.4 | 8.7 | 5.8 | 192 | 10.21 |
| sim | 32 | 11 / 32 (34 %) | 1 | 5.6 | 4.9 | 5.7 | 214 | – |

Paired dit5 − ens5 success over 32 common roots: +3 roots (dit wins 3, ens wins 0, ties 29).

Decision states with simulated candidate pools: 713 (from arms ['dit5', 'ens5', 'random', 'sim']); useful candidate (best simulated window cost < current − 5): 447 / 713.

| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |
|---|---|---:|---:|---:|---:|
| dit5 | nominal commands (online) | 14.98 | 2.09 | 0.44 | 645 |
| dit5 | recorded commands (offline, privileged) | 9.84 | 0.00 | 0.56 | 653 |
| ens5 | nominal commands (online) | 17.78 | 4.29 | 0.37 | 651 |
| ens5 | recorded commands (offline, privileged) | 9.44 | 0.40 | 0.53 | 668 |
| random | nominal commands (online) | 23.44 | 14.85 | 0.19 | 656 |
| sim | simulator | 0.00 | 0.00 | 1.00 | 713 |

Paired regret dit5 − ens5: mean -3.14 over 614 states (Wilcoxon p = 0.003).

Paired regret dit5_rec − ens5_rec: mean +0.34 over 637 states (Wilcoxon p = 0.735).

Paired regret dit5 − dit5_rec: mean +4.92 over 623 states (Wilcoxon p = 0.000).

Paired regret ens5 − ens5_rec: mean +8.68 over 627 states (Wilcoxon p = 0.000).

Learned arms over the 32 common roots: DiT-MPC 4 / 32 successes (roots 35, 36, 45, 61), ensemble-MPC 1 / 32 (root 36); paired +3 (DiT wins 3, ensemble 0, ties 29; exact sign test p 0.25); object lost DiT 4, ensemble 2; final rotation ≤ 10°: DiT 14, ensemble 9; COM ≤ 2.5 cm: 5 and 5; median final error DiT 12.2° / 6.3 cm, ensemble 21.8° / 6.1 cm. Random 0 / 32; privileged simulator selector 11 / 32 (34 %), i.e. the pool permits success on a third of the fresh roots. Online ranking at the same states: DiT regret 15.0 vs ensemble 17.8 (paired −3.1 over 614 states, p 0.003) — the 16-root panel's online advantage is reproduced on fresh roots; with recorded commands the two are level (9.8 vs 9.4); the online-contract penalty is +5.1 for the DiT and +8.3 for the ensemble.
- Verdict 5.31 (goal-aware pool, pre-declared confirmation): **direction confirmed, control margin not established.** "DiT works" — supported (beats random 0 / 32 and the ensemble on success, final rotation and ranking). "DiT is a promising replacement" — supported on ranking (−16 % regret vs the ensemble, p 0.003) with no success regression, but with more object losses (4 vs 2). "DiT improves control" — +9 pp paired on 32 fresh roots is consistent with the ≥ 5 pp margin but a 3-win / 0-loss split has p 0.25; the screen cannot establish the margin. Exploratory pooling of the two goal-aware panels (different roots): DiT 8 / 48 vs ensemble 1 / 48 (Fisher exact p 0.031); pooling is post hoc because the 16-root panel informed the confirmation design.
- What limits both arms: proposal coverage (useful candidate in 447 / 713 states; privileged selector 11 / 32) and the online command contract (both models lose 5–8 regret units against recorded commands).

## 5.26 Data volume — track H (2026-11-24 16:40; one nested increment of the unchanged collection distribution: two more play5 collections (results/phase_5/5.26/H/r2, r3: 10 scenes each, 12,441 + 12,942 ticks, 535 records) → training episodes 448 → 774 (1.7×); both architectures retrained from scratch, 6,000 steps, seed 0 (results/phase_5/5.26/H/{ens_s0_26, dit_x0_s0_26}); scored on the SAME frozen dev / confirm chunks; records H_<set>__{ens5_ens_s0_26, dit5_dit_x0_s0_26}.json; single seed → indicative)
| set | model | training episodes | rot40 all (°) | rot40 support change (°) | pos40 (cm) | spread | energy | ρ / regret (°) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| confirm (125) | ensemble | 448 | 53.3 | 73.7 | 5.5 | 26.4 | 1.10 | 0.28 / 21.5 |
| confirm (125) | ensemble | 774 | 49.5 | 71.9 | 5.3 | 19.6 | 1.07 | 0.20 / 26.6 |
| confirm (125) | DiT | 448 | 56.5 | 69.8 | 5.8 | 13.4 | 1.36 | 0.10 / 29.9 |
| confirm (125) | DiT | 774 | 55.1 | 75.1 | 5.7 | 16.3 | 1.28 | 0.25 / 24.9 |
| confirm (125) | historical ensemble | – | 46.5 | 68.0 | 5.5 | 7.6 | 1.24 | 0.27 / 22.0 |
| confirm (125) | no motion | – | 55.0 | 84.3 | 7.1 | 0.0 | 1.67 | 0.00 / 30.7 |
| dev (66) | ensemble | 448 | 36.4 | 62.4 | 3.9 | 18.8 | 0.75 | 0.31 / 12.4 |
| dev (66) | ensemble | 774 | 32.8 | 56.1 | 3.8 | 14.7 | 0.72 | 0.39 / 9.6 |
| dev (66) | DiT | 448 | 38.2 | 73.1 | 4.0 | 8.6 | 0.92 | 0.30 / 16.5 |
| dev (66) | DiT | 774 | 33.8 | 67.2 | 4.2 | 12.7 | 0.83 | 0.49 / 14.2 |
- Reading: 1.7× data improves both models on both sets (confirm rot40: ensemble −3.8°, DiT −1.4°; dev: −3.6° and −4.4°) without changing the ordering: the ensemble stays the better predictor on the sealed set (49.5 vs 55.1°) and the DiT stays at the no-motion level there (55.1 vs 55.0°); energy scores improve for both, the ensemble's remains better. Sealed-set ranking moves in opposite directions (ensemble 21.5 → 26.6°, DiT 29.9 → 24.9°) over only 19 groups — within the replay noise floor of this chaotic system (≈ 14°, 5.01).
- Verdict 5.26 (H): **data volume helps prediction but does not explain the architecture result** at this scale (single seed, indicative): another increment is not justified for the DiT question; the container remains an ensemble system in this phase.
- Note on the frozen sets (documented 2026-11-24 16:40): the set manifests key chunks by (context name, scene, trajectory) and two roots share the context name `r0` (results/phase_5/5.12/<T>/r0 and 5.01/<T>/r0), so the loader matches more chunks than the manifest lists (H dev 66 vs 58, B dev 173 vs 121). Every model record of a set was scored on the same matched chunks, so all paired comparisons are on identical data; the sets are simply larger than their manifests state.
