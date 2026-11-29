# Phase 5.2 results (verified numbers only)

Updated: 2026-11-25 00:22. All panels complete: collection (§A–E), world models (§F), MPC oracle / development / confirmation (§G). Videos and page pending.

## A. Layout and freeze (Gate 5.2.0, 2026-11-24 20:57)
- Registered fixture pose (results/phase_5_2/registry/layout52.json, sha bca6ec69c1920df7): step centre [0.09, 0.02] m, half extents [0.15, 0.03, 0.004] m, yaw 90° (long axis along y), 8 mm high, μ 0.625; canonical start [-0.05, -0.05] ± 2 cm / ± 10°; table edge y = -0.22 m; TCP workspace x ≤ 0.18 m. Measured on the validation render (sampled start [-0.0318, -0.0642]): box +x face → fixture 4.5 cm (nominal 6.3 cm, ≥ 4.3 cm under the jitter), box −y end → table edge 5.1 cm, fixture −y end → edge 9 cm, fixture far side → workspace limit 6 cm. Renders: layout52_top.png, layout52_oblique.png (axes and distances drawn).
- Start-pose validity: accepted (settled, table contact only). Entry / IK check of library proposals from the canonical start (8 draws each): fixture transport (seat) 8 / 8 entry-valid, edge transport (to_edge) 8 / 8, table pivot (tpivot) 4 / 8 (4 draws found no arc contact; entry-valid draws prepare).
- Freeze: results/phase_5_2/registry/freeze52.json (budgets 10,000 dev / 40,000 × 3 confirmation; Ours52 stages, mixture, adaptation; route programs; signature; effective-action thresholds 1 cm / 5° / 0.05 N·s; decision bars; WM / MPC protocol).

## B. Gate 5.2.1 — route and primitive smoke on the registered layout (2026-11-24 21:02; scripts/v52/prims52.py, 5 attempts per kind; registry results/phase_5_2/registry/prims52.json; executor exec311 f4dd78eede4b9df5; layout bca6ec69c1920df7)
| route | attempt kind | attempts | entry-valid (first stage) | contact (stages) | pivot detected | face changes | complete chains (face change + stable) | lost | endpoints |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| table | valid_chain | 5 | 4 | 4 / 5 | 3 | 1 | 1 | 0 | aborted:nav_timeout 1, entry_fail 1, released_settled:settled 3 |
| table | valid_prepivot | 5 | 5 | 5 / 5 | 5 | 2 | 2 | 0 | released_settled:settled 5 |
| table | hard | 5 | 5 | 5 / 5 | 2 | 0 | 0 | 0 | released_settled:settled 5 |
| fixture | valid_chain | 5 | 5 | 10 / 10 | 2 | 1 | 1 | 0 | handoff:seated 4, released_settled:settled 5, handoff:seat_no_support 1 |
| fixture | valid_prepivot | 5 | 2 | 2 / 5 | 0 | 0 | 0 | 0 | entry_fail 3, released_settled:settled 2 |
| fixture | hard | 5 | 5 | 5 / 10 | 0 | 0 | 0 | 0 | handoff:seat_no_support 5, entry_fail 5 |
| edge | valid_chain | 5 | 5 | 10 / 10 | 4 | 3 | 3 | 0 | released_settled:settled 8, aborted:push_aborted 1, aborted:edge_risk 1 |
| edge | valid_prepivot | 5 | 5 | 5 / 5 | 5 | 2 | 2 | 1 | aborted:edge_risk 1, released_settled:settled 2, safety:cube_lost 1, aborted:align_no_contact 1 |
| edge | hard | 5 | 4 | 8 / 9 | 4 | 2 | 2 | 0 | released_settled:settled 6, aborted:lift_ik:opts=9,ws=6,ik=3 1, entry_fail 1, aborted:nav_timeout 1 |
Reading: every route completes at least one full chain on the new layout (table pivot 1 / 5 chains + 2 / 5 from constructed tilted sources; fixture pivot 1 / 5 complete chains, the transport stage seats the box in 4 / 5; edge pivot 3 / 5 chains + 2 / 5 from constructed overhangs, one object loss). Hard attempts behave as intended (low moment arm / short transport: contact but no face change, one lift-IK abort). Mechanical entry failures: the step pivot from a constructed seated source failed entry in 3 / 5 (see RUN_LOG for the reasons) — these sources are kept at their measured yield; no executor change is made. All collectors keep the full family library.

## C. Gate 5.2.2 — collector development (seed 0, 10,000 charged ticks each; metrics52.py at budget 10,000; 2026-11-24 21:10–21:17)

Development runs (results/phase_5_2/runs/dev/<arm>_s0, unit bdex-p52_dev, launched 21:02, ≈ 110 s wall each; analysis results/phase_5_2/analysis/dev). Orientation cells = distinct 15° cells of the symmetry-reduced rotation vector over all accepted states; stable face changes = executed transitions whose destination rests on a different support face than the source; signatures = distinct state–action signature cells of accepted transitions.

| collector (arm) | SE(3) cells | orientation cells | orient AUC | stable support faces | distinct support transitions | stable face changes (per 1k) | contact-mode cells | reached cells | complete route chains | signature cells | unique effective signatures / 1k | near-dup (excl. probes) | loss rate |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Uniform play (U52) | 176 | 32 | 19.8 | 3 | 2 | 16 (1.60) | 16 | 164 | 0 | 183 | 18.3 | 0.02 | 0.07 |
| Phase 3 graph continuation (G3R52) | 197 | 35 | 21.7 | 5 | 5 | 15 (1.50) | 20 | 181 | 0 | 205 | 20.4 | 0.01 | 0.08 |
| Phase 5.1 coverage-only (Cov51R52) | 201 | 42 | 23.4 | 6 | 10 | 29 (2.90) | 26 | 159 | 0 | 207 | 20.6 | 0.00 | 0.08 |
| Ours52, pre-repair | 174 | 39 | 21.1 | 7 | 11 | 22 (2.20) | 23 | 140 | 3 | 171 | 17.1 | 0.01 | 0.03 |
| **Ours52 after repair r1** (runs/dev_r1) | 182 | 39 | 21.2 | 7 | 13 | 26 (2.60) | 22 | 134 | 4 | 175 | 17.5 | 0.01 | 0.05 |

Route yield of Ours52 (attempted / contact / pivot ≥ 5° / stable face change / lost; ticks per stable face change; face changes from reached vs constructed sources):
- pre-repair: table 37 / 33 / 26 / 12 / 1 (132 ticks; reached 4 of 25 attempts, constructed 8 of 12); fixture 27 / 27 / 6 / 1 / 1 (1,262 ticks; stage 1 seat 6, stage 2 pivot 21); edge 11 / 11 / 5 / 2 / 0 (642 ticks; to-edge 6, flip 5).
- after repair r1: table 28 / 28 / 22 / 6 / 1 (219 ticks; reached 1 of 19, constructed 5 of 9); fixture 38 / 38 / 13 / 5 / 3 (321 ticks; reached 1 of 26, constructed 4 of 12); edge 13 / 13 / 5 / 3 / 1 (388 ticks; reached 3 of 11).
- Uniform play reaches only two support transitions (+c2→+c1, +c2→+c0: tipping the broad-side start onto a side); Ours52 reaches 11–13 distinct transitions over 7 stable faces, including the thin-end faces (±c0, ±c1 after a second pivot).

Pre-registered bars evaluated on this single development seed (not the decision; the decision uses the three confirmation seeds): pre-repair vs U52: orientation + support-transition AUC +22 % (bar +25 %), stable face changes / 1k +38 % (bar +50 %), unique effective signatures / 1k −7 % (bar +20 %); vs G3R52: +4 % / +47 % / −16 %; loss −3.7 pp vs the safest baseline (passes). The signature bar fails because Ours52 executes fewer transitions per charged tick (179 vs 207–208: 5 % verification budget and longer route transports), while ≈ 96 % of its transitions have distinct signatures in every collector.

Registered repair r1 (results/phase_5_2/registry/repairs52.json; code before: registry/play52_prerepair.py): the adaptive deficit score credited new orientation cells of transient (in-contact, tilted) destination states as much as stable ones, so the fixture route — 27 attempts, 1 stable face change — was raised to the 0.50 cap at tick 6,341 while the table route (12 face changes) was cut. Change: novelty credit only for stable destination cells and weight 4 (was 2) on complete stable face changes; bounds, window and mixture unchanged (spec). Effect on the same development seed (different random stream after the first update, so not paired): stable face changes 22 → 26, distinct transitions 11 → 13, complete route chains 3 → 4, loss 0.03 → 0.05, orientation cells unchanged (39). Collector frozen 21:17 (results/phase_5_2/registry/freeze52_collector.json: play52.py sha cf1aa08a93547c65, layout bca6ec69c1920df7, executor exec311 f4dd78eede4b9df5).

Route replay test on the pre-repair development run (replay52.py, 3 chains per category, continuous replay from the root snapshot): table pivot 3 / 3 completed, fixture pivot 0 / 1 (no face change on replay), edge pivot 0 / 2 (1 safety abort, 1 diverged support), planar 2 / 3 → 1 of 3 routes replayable on this run; the confirmation runs are replayed with 4 chains per category.

Disk: 5.8–6.2 MB per 10,000-tick run → ≈ 25 MB per 40,000-tick run, ≈ 320 MB for the 12 confirmation runs + 2 extra runs (2.3 GB free at launch; reserve 1.2 GB).

## D0. Gate 5.2.3 launch note (21:17)
Running: units bdex-p52_conf0 / conf1 / conf2 (each chain: Ours52 → U52 → G3R52 → Cov51R52 at 40,000 ticks, seed = chain index → results/phase_5_2/runs/confirm/<arm>_s<seed>) and bdex-p52_extra (Ours52 seed 9 at 10,000 ticks → runs/eval/Ours52_s9, the sealed world-model evaluation collection; Ours52-noNovelty seed 0 at 10,000 ticks → runs/extra). Resume after a power loss: re-run the same chain52.sh command (completed runs are skipped, the in-progress run resumes from its registry). Results: §D.

## D. Gate 5.2.3 — confirmation collection: three paired seeds × 40,000 charged ticks per collector (runs 21:17–21:58; analysis 22:00; results/phase_5_2/analysis/confirm; metrics52 / stats52 at budget 40,000)

All 12 runs complete (status COMPLETE in index.json; 274 MB on disk). Numbers are mean ± sd over seeds 0, 1, 2; paired contrasts are seed-wise. Reached cells = root-connected cells of the executed-edge graph (Ours52 spends 5 % of its budget on verification re-executions and up to 40 % of route ticks on constructed sources, which never count as reached).

| collector | seeds | SE(3) cells | orientation cells 15° (5° / 30°) | orient AUC | stable support faces | support transitions | stable face changes (per 1k) | contact modes | mode cells | reached cells | orient cells reached / constructed-only | complete route chains | signature cells | unique eff. sig / 1k | effective rate | near-dup (excl. probes) | loss |
|---|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---|---:|
| Uniform play (U52) | 3 | 567.3 ± 26.1 | 61.0 ± 2.4 (129 / 36) | 38.4 ± 2.4 | 5.7 ± 0.5 | 8.0 ± 0.8 | 55.3 ± 4.9 (1.38 ± 0.12) | 5.0 ± 0.0 | 28.3 ± 4.2 | 541.7 ± 24.9 | 50 / 0 | 0.0 ± 0.0 | 631 ± 44 | 15.7 ± 1.1 | 1.00 | 0.06 (0.06) | 0.05 ± 0.00 |
| Phase 3 graph continuation (reproduced) (G3R52) | 3 | 640.3 ± 25.9 | 82.0 ± 5.0 (177 / 48) | 51.4 ± 4.9 | 6.3 ± 0.9 | 11.7 ± 1.9 | 58.0 ± 14.4 (1.45 ± 0.36) | 5.0 ± 0.0 | 44.7 ± 2.1 | 588.3 ± 26.0 | 60 / 0 | 0.0 ± 0.0 | 678 ± 28 | 16.9 ± 0.7 | 1.00 | 0.03 (0.03) | 0.08 ± 0.00 |
| Phase 5.1 coverage-only (reproduced) (Cov51R52) | 3 | 812.7 ± 37.3 | 98.3 ± 12.7 (216 / 56) | 64.6 ± 4.1 | 6.0 ± 0.0 | 15.0 ± 4.5 | 54.3 ± 15.2 (1.36 ± 0.38) | 5.0 ± 0.0 | 53.7 ± 6.1 | 605.3 ± 36.6 | 53 / 10 | 0.0 ± 0.0 | 854 ± 32 | 21.2 ± 0.8 | 0.99 | 0.00 (0.00) | 0.07 ± 0.01 |
| Staged rare-transition coverage (ours) (Ours52) | 3 | 702.7 ± 11.0 | 87.0 ± 2.4 (211 / 53) | 51.1 ± 2.7 | 6.0 ± 0.0 | 16.3 ± 1.7 | 85.3 ± 10.2 (2.13 ± 0.26) | 5.0 ± 0.0 | 53.7 ± 3.9 | 452.7 ± 20.2 | 46 / 17 | 13.7 ± 3.3 | 711 ± 8 | 17.7 ± 0.2 | 1.00 | 0.01 (0.01) | 0.06 ± 0.01 |

Paired seed-wise differences (mean [bootstrap 95 % CI]; ✓ = same sign in every seed):

| contrast | orientation cells | orient AUC | orient + support-transition AUC | stable faces | support transitions | face changes / 1k | contact modes | reached cells | complete chains | unique eff. sig / 1k | near-dup excl. | loss |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ours52 - U52 | +26.0 [+23.0, +29.0] ✓ | +12.6 [+6.8, +17.2] ✓ | +17.3 [+13.5, +22.9] ✓ | +0.3 [+0.0, +1.0] | +8.3 [+5.0, +11.0] ✓ | +0.75 [+0.43, +1.23] ✓ | +0.0 [+0.0, +0.0] | -89.0 [-96.0, -79.0] ✓ | +13.7 [+10.0, +18.0] ✓ | +2.0 [+0.3, +3.5] ✓ | -0.04 | +0.01 |
| Cov51R52 - U52 | +37.3 [+17.0, +50.0] ✓ | +26.1 [+23.0, +31.5] ✓ | +31.5 [+22.0, +40.6] ✓ | +0.3 [+0.0, +1.0] | +7.0 [+0.0, +12.0] | -0.02 [-0.57, +0.45] | +0.0 [+0.0, +0.0] | +63.7 [+21.0, +113.0] ✓ | +0.0 [+0.0, +0.0] | +5.5 [+4.5, +6.2] ✓ | -0.06 | +0.03 |
| Ours52 - G3R52 | +5.0 [-5.0, +11.0] | -0.3 [-6.0, +10.3] | +1.5 [-7.1, +14.1] | -0.3 [-1.0, +1.0] | +4.7 [+1.0, +8.0] ✓ | +0.68 [+0.45, +1.07] ✓ | +0.0 [+0.0, +0.0] | -135.7 [-145.0, -121.0] ✓ | +13.7 [+10.0, +18.0] ✓ | +0.8 [-0.4, +1.6] | -0.01 | -0.02 |
| Cov51R52 - G3R52 | +16.3 [+2.0, +25.0] ✓ | +13.2 [+3.2, +24.5] ✓ | +15.7 [-0.7, +31.9] | -0.3 [-1.0, +1.0] | +3.3 [-4.0, +11.0] | -0.09 [-0.55, +0.52] | +0.0 [+0.0, +0.0] | +17.0 [-32.0, +88.0] | +0.0 [+0.0, +0.0] | +4.4 [+3.6, +5.7] ✓ | -0.03 | -0.00 |
| Ours52 - Cov51R52 | -11.3 [-27.0, +9.0] | -13.5 [-17.1, -9.2] ✓ | -14.2 [-18.4, -6.4] ✓ | +0.0 [+0.0, +0.0] | +1.3 [-3.0, +5.0] | +0.78 [+0.55, +1.00] ✓ | +0.0 [+0.0, +0.0] | -152.7 [-209.0, -113.0] ✓ | +13.7 [+10.0, +18.0] ✓ | -3.5 [-4.2, -2.2] ✓ | +0.01 | -0.02 |

Checkpoint differences of orientation cells (Ours52 − reference, mean over seeds): Ours52 - U52: 4000: -2.0, 8000: +0.0, 12000: +6.7, 16000: +12.7, 20000: +16.0, 24000: +14.7, 28000: +21.0, 32000: +22.0, 36000: +25.0, 40000: +26.0; Ours52 - G3R52: 4000: -4.3, 8000: -6.0, 12000: -5.0, 16000: +2.3, 20000: +0.7, 24000: -1.3, 28000: +1.0, 32000: +5.7, 36000: +5.7, 40000: +5.0; Ours52 - Cov51R52: 4000: -15.3, 8000: -18.0, 12000: -14.0, 16000: -13.0, 20000: -12.7, 24000: -14.3, 28000: -14.0, 32000: -13.3, 36000: -11.7, 40000: -11.3

Registered decision bars (Ours52): {"vs_U52": {"orient_support_auc_rel": 0.4001872338557022, "fc_per_1k_rel": 0.542168674698795, "eff_sig_per_1k_rel": 0.12672322375397638, "pass_auc_25": true, "pass_fc_50": true, "pass_sig_20": false}, "vs_G3R52": {"orient_support_auc_rel": 0.025511025212838767, "fc_per_1k_rel": 0.47126436781609193, "eff_sig_per_1k_rel": 0.04938271604938271, "pass_auc_25": false, "pass_fc_50": false, "pass_sig_20": false}, "loss_vs_safest": {"safest": "U52", "increase_pp": 1.147202573276912, "passed": true}, "replayable_routes": {"by_category": {"table_pivot": {"attempted": 4, "completed": 3}, "fixture_pivot": {"attempted": 4, "completed": 2}, "edge_pivot": {"attempted": 3, "completed": 3}, "planar": {"attempted": 4, "completed": 3}}, "n_routes_with_completed_chain": 3, "passed": true}, "all_passed": false}

Stable vs transient orientation cells, reached vs constructed-only, and proposals rejected before simulation:

| collector | stable orientation cells | transient orientation cells | orientation cells reached | constructed-only | stable states | transient states | proposals skipped as duplicates |
|---|---:|---:|---:|---:|---:|---:|---:|
| U52 | 45.3 ± 2.6 | 33.3 ± 1.2 | 50.0 ± 3.6 | 0.0 ± 0.0 | 620.3 ± 41.4 | 68.3 ± 4.5 | 0.0 ± 0.0 |
| G3R52 | 54.0 ± 5.0 | 50.3 ± 2.9 | 59.7 ± 7.3 | 0.0 ± 0.0 | 612.7 ± 29.5 | 96.0 ± 3.3 | 0.0 ± 0.0 |
| Cov51R52 | 61.3 ± 2.5 | 67.3 ± 8.7 | 52.7 ± 6.6 | 10.3 ± 3.3 | 777.7 ± 30.1 | 133.0 ± 5.0 | 20.0 ± 5.4 |
| Ours52 | 63.0 ± 2.2 | 47.3 ± 0.5 | 46.0 ± 1.6 | 17.3 ± 0.9 | 727.0 ± 14.9 | 89.0 ± 2.8 | 1153.3 ± 77.4 |

Route yield of Ours52 per seed (attempted / stable face changes by source class / lost / ticks):
- seed 0: table: 168 attempts, 37 stable face changes (15 from reached sources of 104, 22 from constructed of 64), 7 lost, 6921 ticks; fixture: 106 attempts, 5 stable face changes (5 from reached sources of 70, 0 from constructed of 36), 10 lost, 4263 ticks; edge: 67 attempts, 10 stable face changes (6 from reached sources of 54, 4 from constructed of 13), 4 lost, 6244 ticks
- seed 1: table: 146 attempts, 30 stable face changes (18 from reached sources of 91, 12 from constructed of 55), 2 lost, 6037 ticks; fixture: 187 attempts, 17 stable face changes (14 from reached sources of 109, 3 from constructed of 78), 9 lost, 8085 ticks; edge: 47 attempts, 6 stable face changes (5 from reached sources of 38, 1 from constructed of 9), 3 lost, 4862 ticks
- seed 2: table: 97 attempts, 15 stable face changes (10 from reached sources of 58, 5 from constructed of 39), 11 lost, 3966 ticks; fixture: 148 attempts, 19 stable face changes (12 from reached sources of 84, 7 from constructed of 64), 1 lost, 6893 ticks; edge: 42 attempts, 4 stable face changes (1 from reached sources of 29, 3 from constructed of 13), 4 lost, 3485 ticks

Ablation (one seed, 10,000 ticks; results/phase_5_2/runs/extra): Ours52 without the novelty cache: 8 stable face changes, 39 orientation cells, 179 signature cells, loss 0.04 — against 26 / 39 / 175 / 0.05 for the frozen Ours52 at the same budget and seed (development rerun). One seed only; not a paired comparison across seeds.

**Registered decision (spec §8.4, three paired seeds):**
1. orientation + support-transition AUC ≥ +25 % vs U52 **and** G3R52: +40 % vs U52 (met), +2.6 % vs G3R52 (**not met**);
2. stable face changes per 1,000 ticks ≥ +50 % vs both: +54 % vs U52 (met), +47 % vs G3R52 (**not met**, bar 50 %; the paired difference +0.68 / 1k [+0.45, +1.07] is positive in every seed);
3. unique effective signatures per 1,000 ticks ≥ +20 %: +13 % vs U52, +5 % vs G3R52 (**not met**);
4. loss ≤ +5 pp vs the safest baseline (U52): +1.1 pp (met);
5. ≥ 2 pivot routes replayable: 3 / 3 (met; §E).
**Ours52 is therefore not the promoted collector under the registered rule** (2 of 5 bars fail against the graph-continuation baseline, the signature bar fails against both; and §D.1 shows that the face-change bar against uniform play is met only when no-contact face changes of toppling constructed sources are counted). What it does deliver, consistently across seeds: the most stable face changes per tick (+54 % vs uniform, +47 % vs graph continuation, +57 % vs coverage-only; positive in every seed), the most distinct support transitions (16.3 vs 8.0 / 11.7 / 15.0) and the only complete route chains (13.7 per run vs 0). The coverage-only collector keeps the widest orientation coverage (98 cells, AUC 64.6; −13.5 cells AUC for ours in every seed) and the widest action-signature coverage (21.2 per 1k); its lead is in *transient* orientation cells (67 vs 47 for ours: tilted / seated in-contact states that its low-density draws target), whereas ours has the most *stable* orientation cells (63.0 vs 61.3 coverage-only, 54.0 graph continuation, 45.3 uniform) and 17 constructed-only cells that never enter the reachable set. Ours52 reaches fewer root-connected cells (453 vs 542–605) because verification repeats and constructed sources consume budget that the baselines spend on new reached states.

### D.1 Post-hoc audit: face changes without tool contact (2026-11-24 22:19; results/phase_5_2/analysis/confirm/contact_fc.json)
The route reel exposed stable 'face changes' whose transition never established tool contact (endpoint no_contact:acq_timeout): constructed pre-pivot sources that are not statically stable topple under gravity before the tool arrives. They are real physical transitions (and valid world-model data: a box falling from a tilted rest), but they are produced by the reset, not by the collector's action. The registered count (table above) includes them; the contact-conditioned count is reported alongside and is the one the conclusions use:

| collector | stable face changes (registered count) | with tool contact | without contact (constructed source toppling) | contact face changes / 1k | distinct contact transitions | contact face changes from reached sources |
|---|---:|---:|---:|---:|---:|---:|
| Uniform play (U52) | 55.3 ± 4.9 | 54.7 ± 4.5 | 0.7 ± 0.5 | 1.37 ± 0.11 | 8.0 ± 0.8 | 54.7 ± 4.5 |
| Phase 3 graph continuation (G3R52) | 58.0 ± 14.4 | 57.7 ± 14.0 | 0.3 ± 0.5 | 1.44 ± 0.35 | 11.7 ± 1.9 | 57.7 ± 14.0 |
| Phase 5.1 coverage-only (Cov51R52) | 54.3 ± 15.2 | 46.0 ± 12.7 | 8.3 ± 2.9 | 1.15 ± 0.32 | 14.0 ± 4.9 | 36.7 ± 8.3 |
| Staged rare-transition coverage (Ours52) | 85.3 ± 10.2 | 74.0 ± 7.3 | 11.3 ± 9.3 | 1.85 ± 0.18 | 13.7 ± 1.7 | 63.0 ± 5.7 |

Contact-conditioned face changes per 1,000 ticks, Ours52 vs baselines: +35 % vs U52 (paired seed-wise differences +0.62, +0.25, +0.58), +28 % vs G3R52 (-0.05, +0.25, +1.03), +61 % vs Cov51R52 (+0.48, +0.93, +0.70). **Under the contact condition the +50 % face-change bar is not met against any baseline** (it was met against U52 on the registered count only); the lead over every baseline remains positive in every seed except one (seed 0 vs G3R52: 74 vs 77). Of the staged collector's contact face changes, 63 ± 6 per run start from reached (root-connected) sources. The coverage-only collector's constructed 'face' / 'near_step' / 'edge_near' sources show the same artefact (5–12 no-contact face changes per run). Consequence for the method: constructed pre-pivot sources must be settled and verified stable before they count as sources (a registered follow-up repair; not applied to the frozen collector).

## E. Route replay (replay52.py, confirmation Ours52 seeds 0–2, 4 chains per category in sha256 order, continuous replay from the root snapshot; results/phase_5_2/analysis/replay)
- seed 0: table_pivot 4 / 4; fixture_pivot 0 / 2; edge_pivot 1 / 4; planar 3 / 4; failures {'diverged_support': 3, 'no_face_change': 1, 'diverged_pose': 2}; routes replayable 2 / 3
- seed 1: table_pivot 3 / 4; fixture_pivot 3 / 4; edge_pivot 1 / 4; planar 3 / 4; failures {'no_face_change': 2, 'diverged_pose': 1, 'diverged_support': 3}; routes replayable 3 / 3
- seed 2: table_pivot 3 / 4; fixture_pivot 2 / 4; edge_pivot 3 / 3; planar 3 / 4; failures {'no_face_change': 2, 'diverged_support': 2}; routes replayable 3 / 3
Pooled: table pivot 10 / 12 chains completed, fixture pivot 5 / 10, edge pivot 5 / 11, planar 9 / 12. Failure modes: diverged support (8), no face change on replay (5), diverged pose (3). All three routes are replayable in seeds 1 and 2; seed 0's fixture chains (2) both diverged. Replay completion requires the same stable support face at the end and a face change relative to the root; the executor is deterministic given the restored snapshot, so divergence reflects sensitivity of pivots to the restored contact state, not non-determinism of the collector.

### E.1 Contact-conditioned replay (2026-11-24 22:30; replay52 --require-contact; results/phase_5_2/analysis/replay_contact)
With the final pivot required to have established tool contact (§D.1), the chain pools change and the completion rates drop for the table route — most of the 'table chains' replayed above were constructed sources toppling without contact, which replay trivially:
- seed 0: table_pivot 1 / 4; fixture_pivot 0 / 2; edge_pivot 1 / 4; planar 3 / 4; failures {'no_face_change': 3, 'entry_fail': 1, 'diverged_support': 3, 'diverged_pose': 2}; routes replayable 2 / 3
- seed 1: table_pivot 1 / 4; fixture_pivot 3 / 4; edge_pivot 1 / 4; planar 3 / 4; failures {'no_face_change': 2, 'entry_fail': 1, 'diverged_support': 4, 'diverged_pose': 1}; routes replayable 3 / 3
- seed 2: table_pivot 2 / 4; fixture_pivot 2 / 4; edge_pivot 3 / 3; planar 3 / 4; failures {'no_face_change': 2, 'entry_fail': 2, 'diverged_support': 1}; routes replayable 3 / 3
Pooled: table_pivot 4 / 12; fixture_pivot 5 / 10; edge_pivot 5 / 11; planar 9 / 12. Bar 5 (≥ 2 routes replayable) is still met in every seed (2, 3, 3). The route reel (videos/routes_Ours52_s0.mp4) uses the contact-conditioned plan of seed 0.

## F. World models — Gate 5.2.4 (2026-11-24 22:08, partial; results/phase_5_2/wm; registry/wm52.json registered before training)

Data per collector (three confirmation seeds, 40,000 ticks each; chunks52 = Phase 5 scalar chunk + 20-dim route / action descriptor; lineage split): Ours52 2,154 admitted episodes / 118,283 ticks (train 1,529 episodes / 83,503 ticks, validation 382 chunks in 140 same-start groups; route episodes table 530, fixture 440, edge 153; 478 from constructed sources); U52 1,879 episodes / 118,726 ticks (train 1,359 / 84,562, validation 299 chunks in 93 groups). Training-class mix (Ours52 train): support change 191, slide-or-pivot 96, contact without rotation 985, handoff 129, lost 15; (U52 train): support change 124, slide-or-pivot 100, contact without rotation 867, handoff 127, lost 22.

### F.1 Capacity screen on the Ours52 data (five members each; AdamW 2e-4, batch 128, ≤ 6,000 steps, validation every 250 steps, early stop after 6 validations without composite improvement; composite = rot40 on face-change validation chunks (23 chunks) + same-start top-1 regret, lower is better)

| width (depth 3) | params (total) | best step | composite | rot40 face-change (°) | rot40 all (°) | pos40 (cm) | same-start ρ / regret (°) / top-1 / top-3 (81 groups) | spread–error ρ | train / val loss at best | wall | diagnosis |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---|
| w128 | 1.64 M | 2,250 | 89.4 | 82.9 | 17.8 | 4.2 | 0.38 / 6.5 / 0.53 / 0.95 | 0.47 | 0.151 / 0.153 | 125 s | converged (early stop at 3,750) |
| w256 | 3.60 M | 5,999 | 85.2 | 76.7 | 17.6 | 3.8 | 0.34 / 8.5 / 0.48 / 0.96 | 0.53 | 0.106 / 0.137 | 199 s | losses flat at the step cap, plateau not confirmed |
| w512 (Phase 5 reference) | 8.51 M | 5,500 | 81.6 | 74.6 | 16.3 | 3.5 | 0.38 / 7.0 / 0.59 / 0.96 | 0.55 | 0.080 / 0.137 | 210 s | converged (plateau at validation 22 of 24) |

No-motion reference on the same validation chunks: rot40 16.4° (all), 87.1° (face-change subset). Registered rule (wm52.json): smallest width whose composite is within 5 % of the best and whose train–validation gap is ≤ 1.5× the smallest gap, else the best composite. w128 fails the composite clause (+9.7 %), w256 passes it (+4.4 %) but fails the gap clause (0.031 vs 0.0016 for w128, whose gap is tiny because it barely fits), so the fallback picks **w512** (best composite), which is frozen for every collector. Caveat recorded: the gap clause is dominated by the near-non-learning w128 model; the picked width has the largest train–validation gap (0.057). All widths leave the average 40-tick rotation error at the no-motion level (16.3–17.8° vs 16.4°) and improve the face-change subset only by 4–13° over no-motion (87°): the fresh ensembles are weak predictors of the rare transitions on this dataset size (≈ 83k training ticks); the offline gates on the sealed collection (§F.2) decide whether the MPC stage is informative.

### F.2 Matched collector models at width 512 and offline gates on the sealed evaluation collection (2026-11-24 22:27; results/phase_5_2/wm/gate, manifest results/phase_5_2/manifests/set52_eval.json: 191 chunks from Ours52 seed 9, 24 face-change chunks, 0 lost, 43 same-start groups)

Training (train52, w512 × 5 members, ≤ 6,000 steps, early stop on the composite): WM-U52: best step 2750, stopped 4250, converged, 1359 train episodes; WM-G3R52: best step 4750, stopped 5999, converged, 1311 train episodes; WM-Cov51R52: best step 4500, stopped 5999, converged, 1739 train episodes; WM-Ours52: best step 5500, stopped 5999, converged, 1529 train episodes; WM-Ours52_matchedN: best step 4750, stopped 5999, overfit, 1311 train episodes. The matched-count control subsamples Ours52 to 1311 train episodes (the smallest admitted set, U52's) and is the only model diagnosed as overfitting. Curves: results/phase_5_2/wm/curves_collectors.png, curves_capacity.png.

| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Cov51R52_best | 191 | 13.7 / 18.7 / 20.3 | 66.6 / 13.6 | 3.1 / 4.0 | 27.2 / 27.4 / 14.2 / 16.3 | 18.9 / 27.7 | 0.92 / 0.77 | 0.33 / 0.01 / 0.078 | 0.77 / 0.97 / 0.69 | 0.30 / 8.9 / 0.53 / 0.93 (43) | 7.7 | 0.55 | 9.33 | 8507300 | best.pt |
| G3R52_best | 191 | 15.1 / 20.9 / 22.8 | 67.4 / 16.4 | 2.8 / 3.8 | 32.1 / 33.7 / 15.0 / 16.9 | 19.0 / 42.6 | 0.86 / 0.56 | 0.50 / 0.11 / 0.122 | 0.78 / 0.97 / 0.74 | 0.25 / 12.1 / 0.40 / 0.98 (43) | 8.3 | 0.69 | 8.85 | 8507300 | best.pt |
| Ours52_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |
| Ours52_last | 191 | 13.7 / 18.1 / 19.2 | 62.3 / 13.0 | 2.7 / 3.7 | 27.9 / 22.5 / 13.3 / 16.0 | 17.3 / 29.2 | 0.90 / 0.60 | 0.33 / 0.02 / 0.086 | 0.80 / 0.97 / 0.76 | 0.26 / 10.0 / 0.40 / 0.95 (43) | 7.0 | 0.54 | 8.04 | 8507300 | last.pt |
| Ours52_matchedN_best | 191 | 13.7 / 18.5 / 19.9 | 59.7 / 14.1 | 2.8 / 3.7 | 27.2 / 21.4 / 15.0 / 17.6 | 18.1 / 29.0 | 0.91 / 0.65 | 0.46 / 0.03 / 0.086 | 0.79 / 0.96 / 0.78 | 0.32 / 7.8 / 0.44 / 0.95 (43) | 9.0 | 0.53 | 8.24 | 8507300 | best.pt |
| U52_best | 191 | 14.8 / 21.0 / 22.5 | 70.7 / 15.6 | 3.2 / 4.3 | 32.1 / 31.3 / 16.7 / 17.0 | 20.1 / 35.1 | 0.88 / 0.65 | 0.12 / 0.04 / 0.124 | 0.75 / 0.95 / 0.74 | 0.25 / 12.9 / 0.42 / 0.95 (43) | 7.9 | 0.62 | 11.58 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |
| screen_w128_best | 191 | 14.2 / 20.4 / 21.7 | 75.2 / 14.0 | 3.1 / 4.3 | 32.1 / 28.6 / 16.1 / 16.6 | 20.0 / 30.6 | 0.88 / 0.62 | 0.00 / 0.00 / 0.126 | 0.64 / 0.97 / 0.61 | 0.25 / 11.9 / 0.37 / 0.98 (43) | 3.7 | 0.46 | 17.39 | 1641380 | best.pt |
| screen_w512_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |

No-motion reference: rot40 21.3° (face-change subset 80.6°), pos40 6.3 cm; n = 191.

Reading: every Phase 5.2 model beats no-motion on the face-change subset (59.7–70.7° vs 80.6°) and on same-start ranking (regret 7.8–12.9° vs 17.0°; ρ 0.25–0.32 vs 0.02), and the models trained on the staged data are the best of the four collectors on the all-chunk rotation error (19.4° / 19.9° vs 20.3 coverage-only, 22.5 uniform, 22.8 graph continuation), on the face-change subset (62.2° / 59.7° vs 66.6 / 70.7 / 67.4) and on the fixture-route subset (23.1 / 21.4° vs 27.4 / 31.3 / 33.7). The matched-count control (same data source, 1311 episodes) is as good as or better than the full Ours52 model on the face-change subset and on ranking (regret 7.8° vs 10.1°), so the advantage comes from what the staged data contains, not from its size. **None of the fresh models beats the historical Phase 3.8 ensemble** (rot40 14.9° all / 55.9° face-change; regret 6.5°; it was trained on a far larger multi-object corpus with geometry inputs and is the reproduction anchor, not a same-input control). The registered proceed rule (beat no-motion **and** l1_38b on the face-change subset or on ranking) is therefore **not met** → one bounded repair (w1, registered in registry/wm52.json): pose-weighted objective (×6), 10,000 steps at lr 1e-4, weight decay 0.03; everything else unchanged; results in §F.3. The MPC development panel runs in parallel with the pre-repair models (reported as such); the confirmation panel uses whichever model set the gate selects.

### F.3 Repair w1 outcome (2026-11-24 23:25; results/phase_5_2/wm/models_r1, gates tagged *_r1)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Cov51R52_r1_best | 191 | 13.7 / 18.3 / 20.1 | 65.0 / 13.7 | 3.4 / 4.2 | 25.3 / 27.1 / 15.1 / 16.6 | 18.9 / 26.6 | 0.92 / 0.78 | 0.42 / 0.02 / 0.081 | 0.76 / 0.97 / 0.71 | 0.18 / 11.8 / 0.44 / 0.93 (43) | 7.2 | 0.53 | 9.94 | 8507300 | best.pt |
| G3R52_r1_best | 191 | 14.0 / 19.9 / 21.6 | 68.9 / 14.8 | 3.0 / 3.9 | 32.0 / 30.1 / 14.2 / 16.1 | 17.9 / 40.4 | 0.87 / 0.61 | 0.46 / 0.06 / 0.099 | 0.78 / 0.97 / 0.73 | 0.27 / 12.3 / 0.35 / 0.95 (43) | 7.6 | 0.69 | 8.99 | 8507300 | best.pt |
| Ours52_matchedN_r1_best | 191 | 13.7 / 18.0 / 19.2 | 56.3 / 13.8 | 2.7 / 3.7 | 25.1 / 21.1 / 14.6 / 17.2 | 17.5 / 27.6 | 0.91 / 0.66 | 0.46 / 0.02 / 0.079 | 0.80 / 0.96 / 0.77 | 0.32 / 7.6 / 0.49 / 0.95 (43) | 8.2 | 0.51 | 8.00 | 8507300 | best.pt |
| Ours52_r1_best | 191 | 13.4 / 17.5 / 18.9 | 58.9 / 13.2 | 2.8 / 3.7 | 26.4 / 21.8 / 12.9 / 16.3 | 17.2 / 27.7 | 0.93 / 0.73 | 0.38 / 0.02 / 0.086 | 0.78 / 0.97 / 0.75 | 0.26 / 7.5 / 0.40 / 0.93 (43) | 6.6 | 0.50 | 8.96 | 8507300 | best.pt |
| U52_r1_best | 191 | 15.3 / 21.9 / 23.6 | 72.2 / 16.7 | 3.1 / 4.4 | 33.0 / 34.7 / 17.0 / 17.5 | 20.0 / 42.5 | 0.86 / 0.57 | 0.33 / 0.06 / 0.125 | 0.75 / 0.95 / 0.74 | 0.21 / 15.5 / 0.37 / 0.95 (43) | 9.1 | 0.67 | 8.47 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: the pose-weighted, longer schedule improves every collector's model slightly on the all-chunk rotation error (Ours52 19.4 → 18.9°, matched-count 19.9 → 19.2°) and the face-change subset (62.2 → 58.9°; matched-count 59.7 → 56.3°) and the ranking regret (10.1 → 7.5°), and the ordering of the data sources is unchanged (Ours52 ≈ Ours52-matchedN < Cov51R52 < G3R52 < U52). **The proceed rule is still not met**: no fresh model beats the historical ensemble on the face-change subset (best 56.3° vs 55.9°) or on same-start ranking (best regret 7.5° vs 6.5°, ρ 0.32 vs 0.50). Per the registered rule the MPC stage is reported as run with models that do not pass the offline gate; the development and confirmation panels use the pre-repair models (the panels had started before the repair finished; the repaired models are 0.3–3° better offline and are kept under models_r1 for Phase 5.3).

## G. MPC — Gate 5.2.5 (2026-11-24 21:57; scripts/v52/mpc52.py sha 0f1b60c69b6946e8, registry/mpc52_freeze.json)

### G.1 Development of the task definition (smoke, roots 0–3; quarantined under analysis/scratch)
- v0: random tilt sense → half of the goals were unreachable by any candidate (the tool can only tip the box away from the robot base: all realised flips landed on the same face); the simulator selector ranked by the 40-tick window could not distinguish pivots that complete after the window. Fixed: tilt sense = top moves away from the robot (+x), simulator oracle ranks by the settled end state of each candidate (privileged), learned selectors keep the 40-tick contract.
- v1: full-pose planar target = COM after an ideal pivot about the bottom edge (≈ 7 cm) → the realised COM travel of a stable face change is 12 cm (median over the development collections; 13.5 cm for table pivots) → registered pivot_shift_m = 0.12; the Phase 5 'goal ≥ 5 cm from the step' rule removed (the tilted box legitimately rests against the 8 mm step) and the step footprint made yaw-aware (root 1 had no admissible goal before).
- Edge-flip proposals have no pre-contact pose for the nominal-command contract → excluded from every selector's pool (shared limitation).

### G.2 Oracle gate (roots 0–19, privileged simulator selector, --rank-all; results/phase_5_2/mpc/oracle20)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| sim | 20 | 13 / 20 (65 %) | 19 / 20 | 20 / 20 (100 %) | 20 | 0 | 10 / 10 of 10 | 3 / 10 of 10 | 7.3 | 9.7 | 7.6 (6.3) | 289 | None 99, fixture 18, table 35 | – |

Decision states with simulated candidate pools: 141; useful candidate (best simulated stage cost < current − 5): 73 / 141.

| selector | mean online regret (stage-cost units ≈ deg) | median | regret < 1 | states |
|---|---:|---:|---:|---:|
| random | 27.16 | 9.47 | 0.27 | 124 |
| sim | 0.00 | 0.00 | 1.00 | 141 |

Gate passed (face-change success 20 / 20 ≥ 60 %). Orientation-only goals: 10 / 10 successes in 2–8 decisions. Full-pose goals: the face change is always reached but the planar target (12 cm along the tilt ± 3 cm) is met in 3 / 10 trials; after the pivot the box rests against the step, the route decision switches to 'fixture', and the remaining decisions rarely move the COM toward the target (final COM error 2.0–19.3 cm). Full-pose goals are kept as registered (they are hard for the privileged selector too; success and rotation-only success are reported separately). The candidate pool is frozen; development roots 100–123, confirmation roots 200–295.

### G.3 Development panel — 24 paired roots 100–123, six controllers, pre-repair world models (2026-11-24 23:11; results/phase_5_2/mpc/dev24; every decision state simulated for online regret, --rank-all)
Goals alternate orientation-only (even roots) and full-pose (odd roots). Success = rotation ≤ 15° (and COM ≤ 3 cm for full-pose) after the 30-tick hold; face-change success = final stable face differs from the start face.

| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 24 | 5 / 24 (21 %) | 5 / 24 | 10 / 24 (42 %) | 9 | 7 | 5 / 5 of 12 | 0 / 5 of 12 | 61.1 | 7.2 | 7.1 (3.6) | 328 | None 94, fixture 31, table 46 | 0.02 |
| WM-G3R52 | 24 | 4 / 24 (17 %) | 5 / 24 | 10 / 24 (42 %) | 10 | 7 | 3 / 3 of 12 | 1 / 7 of 12 | 49.9 | 8.8 | 6.6 (4.8) | 284 | None 79, fixture 21, table 58 | 0.02 |
| WM-Ours52 | 24 | 6 / 24 (25 %) | 7 / 24 | 12 / 24 (50 %) | 12 | 4 | 5 / 7 of 12 | 1 / 5 of 12 | 45.7 | 11.1 | 7.9 (5.8) | 278 | None 120, fixture 25, table 45 | 0.02 |
| WM-U52 | 24 | 3 / 24 (12 %) | 6 / 24 | 9 / 24 (38 %) | 9 | 6 | 3 / 3 of 12 | 0 / 6 of 12 | 55.0 | 9.1 | 7.3 (8.0) | 273 | None 122, fixture 23, table 31 | 0.02 |
| random | 24 | 2 / 24 (8 %) | 2 / 24 | 3 / 24 (12 %) | 3 | 8 | 2 / 2 of 12 | 0 / 1 of 12 | 88.4 | 27.0 | 7.4 (6.0) | 270 | None 114, fixture 13, table 51 | – |
| sim | 24 | 15 / 24 (62 %) | 23 / 24 | 23 / 24 (96 %) | 23 | 1 | 11 / 11 of 12 | 4 / 12 of 12 | 4.2 | 5.5 | 7.1 (5.3) | 297 | None 109, fixture 16, table 45 | – |


Selected paired contrasts (exact sign test; bootstrap 95 % CI of the paired difference):
- success WM-Ours52 − sim over 24 common roots: -37.5 pp [95 % bootstrap -58.3, -16.7] (0 wins / 9 losses / 15 ties; exact sign test p = 0.004).
- face_change WM-Ours52 − sim over 24 common roots: -45.8 pp [95 % bootstrap -66.7, -25.0] (0 wins / 11 losses / 13 ties; exact sign test p = 0.001).
- success WM-Cov51R52 − WM-U52 over 24 common roots: +8.3 pp [95 % bootstrap -12.5, +29.2] (4 wins / 2 losses / 18 ties; exact sign test p = 0.688).
- face_change WM-Cov51R52 − WM-U52 over 24 common roots: +4.2 pp [95 % bootstrap -20.8, +29.2] (5 wins / 4 losses / 15 ties; exact sign test p = 1.000).
- success WM-G3R52 − WM-U52 over 24 common roots: +4.2 pp [95 % bootstrap -12.5, +20.8] (3 wins / 2 losses / 19 ties; exact sign test p = 1.000).
- face_change WM-G3R52 − WM-U52 over 24 common roots: +4.2 pp [95 % bootstrap -16.7, +25.0] (4 wins / 3 losses / 17 ties; exact sign test p = 1.000).
- success WM-Ours52 − WM-U52 over 24 common roots: +12.5 pp [95 % bootstrap -4.2, +29.2] (4 wins / 1 losses / 19 ties; exact sign test p = 0.375).
- face_change WM-Ours52 − WM-U52 over 24 common roots: +12.5 pp [95 % bootstrap -12.5, +37.5] (7 wins / 4 losses / 13 ties; exact sign test p = 0.549).
- success random − WM-U52 over 24 common roots: -4.2 pp [95 % bootstrap -20.8, +8.3] (1 wins / 2 losses / 21 ties; exact sign test p = 1.000).
- face_change random − WM-U52 over 24 common roots: -25.0 pp [95 % bootstrap -50.0, +0.0] (2 wins / 8 losses / 14 ties; exact sign test p = 0.109).
- success sim − WM-U52 over 24 common roots: +50.0 pp [95 % bootstrap +29.2, +70.8] (12 wins / 0 losses / 12 ties; exact sign test p = 0.000).
- face_change sim − WM-U52 over 24 common roots: +58.3 pp [95 % bootstrap +37.5, +79.2] (14 wins / 0 losses / 10 ties; exact sign test p = 0.000).
- success WM-Cov51R52 − random over 24 common roots: +12.5 pp [95 % bootstrap -8.3, +33.3] (5 wins / 2 losses / 17 ties; exact sign test p = 0.453).
- face_change WM-Cov51R52 − random over 24 common roots: +29.2 pp [95 % bootstrap +4.2, +54.2] (10 wins / 3 losses / 11 ties; exact sign test p = 0.092).
- success WM-G3R52 − random over 24 common roots: +8.3 pp [95 % bootstrap -12.5, +29.2] (4 wins / 2 losses / 18 ties; exact sign test p = 0.688).
- face_change WM-G3R52 − random over 24 common roots: +29.2 pp [95 % bootstrap +4.2, +54.2] (9 wins / 2 losses / 13 ties; exact sign test p = 0.065).
- success WM-Ours52 − random over 24 common roots: +16.7 pp [95 % bootstrap +0.0, +37.5] (5 wins / 1 losses / 18 ties; exact sign test p = 0.219).
- face_change WM-Ours52 − random over 24 common roots: +37.5 pp [95 % bootstrap +12.5, +62.5] (11 wins / 2 losses / 11 ties; exact sign test p = 0.022).
- success WM-U52 − random over 24 common roots: +4.2 pp [95 % bootstrap -8.3, +20.8] (2 wins / 1 losses / 21 ties; exact sign test p = 1.000).
- face_change WM-U52 − random over 24 common roots: +25.0 pp [95 % bootstrap +0.0, +50.0] (8 wins / 2 losses / 14 ties; exact sign test p = 0.109).
- success sim − random over 24 common roots: +54.2 pp [95 % bootstrap +33.3, +75.0] (13 wins / 0 losses / 11 ties; exact sign test p = 0.000).
- face_change sim − random over 24 common roots: +83.3 pp [95 % bootstrap +66.7, +95.8] (20 wins / 0 losses / 4 ties; exact sign test p = 0.000).

Decision states with simulated candidate pools: 1022; useful candidate (best simulated stage cost < current − 5): 597 / 1022.

| selector | mean online regret (stage-cost units ≈ deg) | median | regret < 1 | states |
|---|---:|---:|---:|---:|
| random | 31.77 | 13.54 | 0.27 | 919 |
| sim | 0.00 | 0.00 | 1.00 | 1022 |
| wm | 29.64 | 2.92 | 0.42 | 621 |

WM-Cov51R52: online regret of its own selector 34.09 (median 3.94, n = 159 decision states).

WM-G3R52: online regret of its own selector 31.34 (median 1.79, n = 139 decision states).

WM-Ours52: online regret of its own selector 26.41 (median 1.02, n = 159 decision states).

WM-U52: online regret of its own selector 27.03 (median 3.48, n = 164 decision states).

Reading: with the pre-repair models every learned selector beats random on face-change success (WM-Ours52 +37.5 pp, p = 0.022; the others +25–29 pp, p = 0.07–0.11) but none approaches the privileged simulator selector (96 % face change, 62 % success); the ranking of the four data sources is Ours52 (12 / 24 face changes, 6 / 24 successes, 4 losses) > Cov51R52 = G3R52 (10 / 24) > U52 (9 / 24), with pairwise differences between learned selectors inside the paired intervals (WM-Ours52 − WM-U52: +12.5 pp success, p = 0.375). Online regret per decision (stage-cost units ≈ degrees, against the simulated best candidate): WM-Ours52 median 1.0 (mean 26.4), WM-G3R52 1.8 (31.3), WM-U52 3.5 (27.0), WM-Cov51R52 3.9 (34.1), random 13.5 (31.8); the means are dominated by occasional large mistakes (selecting a candidate that loses the box or flips to the wrong face). Full-pose goals are failed by every learned selector (0–1 of 12) and by the simulator selector in 8 of 12.

### G.4 Confirmation panel — 96 untouched paired roots 200–295, six controllers, pre-repair world models (2026-11-25 00:22; results/phase_5_2/mpc/confirm96; no candidate simulation except for the privileged selector; --log on for videos)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 96 | 17 / 96 (18 %) | 21 / 96 | 41 / 96 (43 %) | 40 | 16 | 14 / 19 of 48 | 3 / 22 of 48 | 61.7 | 11.1 | 7.8 (5.5) | 329 | None 402, fixture 130, table 217 | 0.02 |
| WM-G3R52 | 96 | 21 / 96 (22 %) | 27 / 96 | 53 / 96 (55 %) | 53 | 17 | 19 / 20 of 48 | 2 / 33 of 48 | 46.4 | 9.0 | 7.5 (5.1) | 301 | None 415, fixture 93, table 209 | 0.02 |
| WM-Ours52 | 96 | 13 / 96 (14 %) | 18 / 96 | 41 / 96 (43 %) | 40 | 24 | 11 / 19 of 48 | 2 / 22 of 48 | 60.2 | 8.4 | 7.4 (6.1) | 273 | None 486, fixture 81, table 148 | 0.02 |
| WM-U52 | 96 | 6 / 96 (6 %) | 8 / 96 | 32 / 96 (33 %) | 32 | 19 | 6 / 10 of 48 | 0 / 22 of 48 | 70.5 | 7.6 | 8.1 (5.0) | 304 | None 514, fixture 120, table 143 | 0.02 |
| random | 96 | 5 / 96 (5 %) | 5 / 96 | 17 / 96 (18 %) | 15 | 36 | 5 / 10 of 48 | 0 / 7 of 48 | 82.9 | 19.2 | 7.5 (4.6) | 266 | None 467, edge 1, fixture 51, table 198 | – |
| sim | 96 | 53 / 96 (55 %) | 82 / 96 | 85 / 96 (89 %) | 84 | 1 | 37 / 38 of 48 | 16 / 47 of 48 | 15.9 | 7.6 | 6.7 (4.9) | 262 | None 379, fixture 84, table 177 | – |


Selected paired contrasts (exact sign test; bootstrap 95 % CI):
- success WM-Ours52 − sim over 96 common roots: -41.7 pp [95 % bootstrap -53.1, -30.2] (4 wins / 44 losses / 48 ties; exact sign test p = 0.000).
- face_change WM-Ours52 − sim over 96 common roots: -45.8 pp [95 % bootstrap -56.2, -35.4] (2 wins / 46 losses / 48 ties; exact sign test p = 0.000).
- success WM-Cov51R52 − WM-U52 over 96 common roots: +11.5 pp [95 % bootstrap +3.1, +19.8] (15 wins / 4 losses / 77 ties; exact sign test p = 0.019).
- face_change WM-Cov51R52 − WM-U52 over 96 common roots: +9.4 pp [95 % bootstrap -4.2, +24.0] (28 wins / 19 losses / 49 ties; exact sign test p = 0.243).
- success WM-G3R52 − WM-U52 over 96 common roots: +15.6 pp [95 % bootstrap +6.2, +25.0] (20 wins / 5 losses / 71 ties; exact sign test p = 0.004).
- face_change WM-G3R52 − WM-U52 over 96 common roots: +21.9 pp [95 % bootstrap +8.3, +35.4] (34 wins / 13 losses / 49 ties; exact sign test p = 0.003).
- success WM-Ours52 − WM-U52 over 96 common roots: +7.3 pp [95 % bootstrap -2.1, +15.6] (13 wins / 6 losses / 77 ties; exact sign test p = 0.167).
- face_change WM-Ours52 − WM-U52 over 96 common roots: +9.4 pp [95 % bootstrap -4.2, +22.9] (27 wins / 18 losses / 51 ties; exact sign test p = 0.233).
- success random − WM-U52 over 96 common roots: -1.0 pp [95 % bootstrap -7.3, +5.2] (5 wins / 6 losses / 85 ties; exact sign test p = 1.000).
- face_change random − WM-U52 over 96 common roots: -15.6 pp [95 % bootstrap -28.1, -2.1] (14 wins / 29 losses / 53 ties; exact sign test p = 0.032).
- success sim − WM-U52 over 96 common roots: +49.0 pp [95 % bootstrap +38.5, +59.4] (49 wins / 2 losses / 45 ties; exact sign test p = 0.000).
- face_change sim − WM-U52 over 96 common roots: +55.2 pp [95 % bootstrap +43.8, +65.6] (55 wins / 2 losses / 39 ties; exact sign test p = 0.000).
- success WM-Cov51R52 − random over 96 common roots: +12.5 pp [95 % bootstrap +4.2, +20.8] (16 wins / 4 losses / 76 ties; exact sign test p = 0.012).
- face_change WM-Cov51R52 − random over 96 common roots: +25.0 pp [95 % bootstrap +14.6, +36.5] (29 wins / 5 losses / 62 ties; exact sign test p = 0.000).
- success WM-G3R52 − random over 96 common roots: +16.7 pp [95 % bootstrap +8.3, +25.0] (18 wins / 2 losses / 76 ties; exact sign test p = 0.000).
- face_change WM-G3R52 − random over 96 common roots: +37.5 pp [95 % bootstrap +25.0, +49.0] (42 wins / 6 losses / 48 ties; exact sign test p = 0.000).
- success WM-Ours52 − random over 96 common roots: +8.3 pp [95 % bootstrap +1.0, +15.6] (11 wins / 3 losses / 82 ties; exact sign test p = 0.057).
- face_change WM-Ours52 − random over 96 common roots: +25.0 pp [95 % bootstrap +13.5, +36.5] (31 wins / 7 losses / 58 ties; exact sign test p = 0.000).
- success WM-U52 − random over 96 common roots: +1.0 pp [95 % bootstrap -5.2, +7.3] (6 wins / 5 losses / 85 ties; exact sign test p = 1.000).
- face_change WM-U52 − random over 96 common roots: +15.6 pp [95 % bootstrap +2.1, +28.1] (29 wins / 14 losses / 53 ties; exact sign test p = 0.032).
- success sim − random over 96 common roots: +50.0 pp [95 % bootstrap +39.6, +60.4] (49 wins / 1 losses / 46 ties; exact sign test p = 0.000).
- face_change sim − random over 96 common roots: +70.8 pp [95 % bootstrap +60.4, +80.2] (69 wins / 1 losses / 26 ties; exact sign test p = 0.000).

Reading: on the untouched roots the ordering of the learned selectors changes: the model trained on **graph-continuation** data is best (53 / 96 face changes, 21 / 96 successes, 17 losses), the coverage-only and staged-data models tie on face changes (41 / 96) with the staged-data model losing the box most often (24 / 96) and succeeding least among the three (13 / 96), and uniform-play data is worst (32 / 96, 6 / 96). Every learned selector beats random on face-change success (+16 to +38 pp, p ≤ 0.03); the staged-data model's advantage over uniform data (+9 pp face change, +7 pp success) is inside the paired interval; the privileged simulator selector reaches 85 / 96 face changes and 53 / 96 successes. The development-panel ordering (ours first) did not replicate: with 24 roots the differences were within noise. Full-pose goals remain hard for every selector (learned 0–3 / 48, simulator 16 / 48).
