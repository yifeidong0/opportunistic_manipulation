# Phase 3.11 — results (authoritative report)

Updated 2026-11-18 18:13 CET. Execution started 15:12 on 11-17 (a user-requested pause 18:01–18:54 is excluded from active time). **Status: FINAL311 complete for the four principal arms (12:55; historical anchor complete 14:19). Principal contrasts null: H-G2 vs H-P −0.5 pp, vs H-U +0.5 pp, vs Flat-G2 +0.8 pp (389–398 pairs, Holm p = 1.0; robust to the 14 evaluator crashes); all four Phase 3.11 arms are 3.5–4.8 pp below the historical anchor port (secondary; §7). Development under the user's repair plan (§8, ITERATION_311.md), all final: S1 second flip from real states, S1e table-edge flips (with S1, 6 of 28 second-flip goals reachable), S1c coverage search v3 (0 / 44 multi-tip cells covered), S2a multimodality probe, S3b / S3c ranking of S1's executed candidates by the macro models and by the planner's cost, S1-CL rank check (targeted candidates never chosen in the closed loop), the closed-loop 2 × 2 on DEV311 and the route-pool ablation A1 (17:21; none adopted, §8). Crash-fix reruns complete (14 / 14). Post-hoc counterfactual A1-F on 134 FINAL311 scenes final (18:09): the attribution of the deficit to the direction-diverse pivots is not supported against a seed-change placebo (§7). All queues idle.** Every number below is labelled final, partial or pending. Raw records: `results/phase_3_11/`. Registered rules: `GATES_311.md`.

## 0. Question and registered decisions
Phase 3.11 asks whether a geometry-conditioned hierarchical controller can turn executable second-tip and table-edge routes into more successful, safe support-face changes and repose than the Phase 3.9/3.10 anchor, and whether the play data that trains its models matters (uniform vs primitive-guided vs state-graph vs dual-graph collection at a matched simulator budget). The registered order is coverage first: the new primitive repertoire must first raise physically attainable coverage under a privileged simulator search (gate G1) before collection and learning are scaled.

## 1. Setup audit (final)
- **Library** (`INVENTORY_311.json`): 54 catalogued tool identities, **47 loadable with ≥ 1 geometric grasp** (excluded: 6 with no feasible grasp — master chef can, pitcher base, mini soccer ball, dice, coloured wood blocks, toy airplane 072-a — and 1 asset error, Rubik's cube); 328 grasps in the Phase 3.9 bank (39 tools with ≥ 4, 19 with ≥ 8); 39 target instances (21 / 15 / 3 in the historical train / test / exposed-development split), 14 fine categories.
- **Ontology and split** (`ONTOLOGY_311.json`, frozen 15:16 before any measurement): tools in 8 super-categories; held-out tool super-categories bottle and toy (6 tools), 8 instance-held-out tools, 33 in-domain tools; held-out target super-categories vehicle, furniture and soft accessory (7 targets), 11 instance-held-out targets, 21 in-domain targets. Historical checkpoints were trained on play that included bottle/toy tools and vehicle/furniture targets, so these strata are unseen only for Phase 3.11-trained models.
- **Common scene**: finite table (edge y = −0.22 m), decomposed object and tool collision (tool decomposition is new in 3.11).
- **Throughput and replay** (`results/phase_3_11/audit/bench311.json`, 4 trials): raw simulation 6–19 ms per 0.1 s control tick; scene build 0.8–1.2 s. Re-executing a primitive from a restored snapshot reproduced the first execution within 1 mm / 1° in most cases but differed by up to 31 mm or 12° in some contact-rich cases; open-loop action replay from a fresh scene differed from a restored-snapshot execution by 0.02–20 mm. Consequence: every oracle claim is verified by fresh-scene closed-loop re-execution (G1).
- **Controller cost** (one dev trial each, under full machine load): the anchor port needs ≈ 0.67 s wall time per control tick; Planner311 route plans take ≈ 1.9 s each.

## 2. G1 coverage gate — v1 pool: NOT passed (stopped early, partial evidence)
Smoke set `SMOKE311_manifest.json`: 8 rule-selected pairs (pudding box / fork, cracker box / racquetball, ink-cartridge pack / extra-large clamp, foam brick / spoon, triceratops toy / orange, plant container / padlock, Lego figure / hammer, handheld console / plum), 4 grasps each, 480 cells after removing 32 thin-upright cells (128 yaw-only, 224 single-tip, 128 multi-tip; 180 interior, 148 edge-proximal, 152 fixture-proximal). Old pool = the anchor's route proposals; v1 new pool = old + direction-diverse pivots + eccentric yaw pushes + yaw arcs + edge flip v4.

At 15:57 (GATES A3) the queue stopped launching new searches; the decision was taken on the 44 cells that had both pools completed at that time (new pool: single-tip face transitions 4 / 10, multi-tip 0 / 19). The jobs already running added cells until 16:28, when the last three were stopped (A3 addendum). Final partial set, 62 paired cells (non-representative: the queue order covers the first start faces of each pair first):

| subset | paired cells | anchor pool covered (verified) | v1 new pool covered | new-only / anchor-only | exact McNemar p |
|---|---:|---:|---:|---:|---:|
| all | 62 | 19 | 21 | 6 / 4 | 0.75 |
| yaw-only | 20 | 15 | 14 | 1 / 2 | 1.0 |
| single-tip | 19 | 4 | 6 | 4 / 2 | 0.69 |
| multi-tip | 23 | 0 | 1 | 1 / 0 | 1.0 |
| edge-proximal | 21 | 7 | 10 | 3 / 0 | 0.25 |
| multi-tip or edge-proximal (item 3) | 37 | 7 | 11 | 4 / 0 | 0.13 |

Gate items on this partial set: item 2 (verified face transition on single-tip cells, computed from full-goal verifications only for v1) 6 / 19 = 32 % (Wilson 95 % 15–54 %; target ≥ 80 %) → **not passed**; item 3 +10.8 percentage points (4 / 0, p = 0.13), at the registered margin but on a non-representative subset and not significant. The first verified multi-transition route (ink-cartridge pack, three direction-diverse pivots; video) came from the new pool. Search cost: the new pool executes ≈ 2.1× more candidates per cell (median 88 vs 41); claimed routes that failed fresh-scene verification: new 10, anchor pool 3.

**Diagnosis (from the search logs):**
1. *Broad flat objects on a large face* (pudding box, cracker box, handheld console, ink-cartridge pack): no single primitive of either pool changed the support face (all depth-1 children kept the start face). Tipping a 4–7 cm-tall box onto a side needs a ~65° critical rotation that horizontal pushes at 45–85 % height do not produce; the objects slide instead.
2. *Edge flip unreachable from interior starts*: v4's own pushes cover at most 15 cm; interior starts lie 20–27 cm from the edge, so it aborted with "no overhang"; next to the edge it refused narrow placements ("too small for overhang", extent across the edge < 9.6 cm) or over-hanging ones ("COM near edge").
3. *Residual yaw after a flip*: when a flip reached the goal face, 46–167° of rotation about the vertical often remained at the depth limit.
4. *Unreachable contacts*: for some grasps (e.g. fork grasp h1 on the 4.1 cm-tall pudding box) every proposal of both pools was rejected ("no tool pose"); these cells stay in the denominators as infeasible.

**Repairs (development, on SMOKE311 cells only):** pool `new2` (`prims311b.py`) adds a transport-to-edge push and replaces edge flip v4 by **v5** (`edge311.py`: contact-closed yaw alignment of a chosen side face toward the table, longer transport, v4 lift; v5.1 never pushes toward the edge while turning near it); search v2 (`coverage311b.py`) caps candidates per node and keeps a near-edge state in the beam. First direct diagnostic of v5 (`results/phase_3_11/edge/edgetest311_t1.json`): on the cracker box (interior) all four alignments executed (turns of −165°, −91°, +89°, transport to 3.7–5.1 cm overhang) but the lift stalled with the held racquetball; on the pudding box next to the edge, v5.0's alignment pushed the box off the edge (fixed in v5.1). The decisive test is the registered confirmation on the fresh sample SMOKE311B (A3).

**G1 confirmation on the fresh sample SMOKE311B (registered A3) — NOT passed (stopped 23:18 when item 2 could no longer reach 80 %; final counts on the 120 / 152 cells completed in both pools).** 152 cells (new salt, new pairs), anchor pool `old` vs repaired pool `new2`, both with search v2 and fresh-scene verification (`results/phase_3_11/coverage/SMOKE311B/{old_s2,new2_s2}`; `python scripts/v311/covanal311.py --set SMOKE311B --manifest docs/cross_effector_wm_3_11/SMOKE311B_manifest.json --pools old_s2 new2_s2` → `analysis/cover311_SMOKE311B_new2_s2.json`, recomputed 14:07 on 11-18; the queue order put the first start faces of each pair first, so the 32 missing cells are not a random subset). Covered = full goal reached and reproduced in a fresh scene:

| subset | paired cells | anchor pool covered (verified) | new2 covered | new2-only / anchor-only | exact McNemar p |
|---|---:|---:|---:|---:|---:|
| all | 120 | 16 | 23 | 11 / 4 | 0.118 |
| single-tip | 82 | 16 | 23 | 11 / 4 | 0.118 |
| multi-tip | 38 | 0 | 0 | 0 / 0 | 1.000 |
| edge-proximal | 32 | 3 | 8 | 5 / 0 | 0.062 |
| multi-tip or edge-proximal (item 3) | 59 | 3 | 8 | 5 / 0 | 0.062 |

Item 2 (verified support-face transition on single-tip cells): 28 / 82 = 34 % for new2 (Wilson 95 % 25–45 %; anchor pool 22 / 82 = 27 %), far below the registered ≥ 80 % → **not passed**; item 3 +8.5 percentage points (5 / 0, p = 0.062) → not passed. No multi-tip cell is covered by either pool (0 / 38). Claimed routes that failed fresh-scene verification: new2 18, anchor pool 12. Search cost: new2 executes a median of 74 candidates per cell (anchor pool 42). (Interim at 21:20 on 65 cells: item 2 19 / 43; at the 23:18 stop on 105 cells: 25 / 73.)

**Edge-flip development diagnostics (SMOKE311 starts, direct executions, not gate evidence):**
| executor / setting | executions | support-face changes | objects lost | dominant failure |
|---|---:|---:|---:|---|
| v5.0 (`edgetest311_t1`) | 14 | 0 | 4 (during alignment) | alignment pushed boxes toward / off the edge; lift stalls |
| v5.1 + yaw arc v1b, lift contact at 35 / 55 / 75 % of the overhang (`edgetest311_yf`, cracker box with a held racquetball; pudding box with a held fork) | 21 | 1 (pudding box, 55 %: 98° lift, post-critical release, face f1 → f0) | 0 | cracker box: every lift stalls (≤ 10° rotation); some transports do not move the box |
| v5.1 with the tool collided as its convex hull (`edgetest311_hull`; physics sensitivity only; lift at 60 %) | 10 | 1 (pudding box again: 99°, f1 → f0) | 0 | the same cracker-box stalls → the stalls are not caused by the tool decomposition |

A search branch in which an edge flip turned the cracker box by 180° (eR 14–19° after a second primitive) failed fresh-scene verification three times (the same flip parameters left the box on its face), i.e. this flip is not reproducible; the verification step rejected it as designed.

## 3. Benchmarks frozen for control
- **DEV311** (`MANIFEST_311_dev.json`, development; may be tuned on): 108 in-domain trials (in-domain tools × in-domain targets; 36 reorientation / 36 reposition / 36 repose; 72 without and 36 with a low fixture; 17 edge-proximal starts), caps by task class.
- **FINAL311** (`MANIFEST_311_final.json`, frozen 16:16, GATES A4): 480 distinct scenes, ID 160 / instance-OOD 160 / category-OOD 160; all 47 tools and 38 targets; 69 edge-proximal starts; total cap 331,050 ticks per arm. Shortfalls (recorded, not redrawn): 15 in-domain tools have < 8 scenes; edge-proximal starts are 14 % instead of a third of fixture-free trials.
- **Measured controller cost** (anchor port, first 9 DEV311 trials, under full machine load): 0.19–1.05 s wall time per 0.1 s control tick (median ≈ 0.33 s); 18–210 s per episode. At ≈ 110 s per episode, one arm on FINAL311 costs ≈ 15 worker-hours (≈ 1.5 h on 10 workers); the eight-arm full matrix (≈ 12 h plus Simulator-H's extra search) does not fit alongside collection, training and development in the 20-hour window, so the principal contrasts are prioritised (see HANDOFF).

## 4. Matched play collection — seed 0 complete (20:08; one seed, preliminary)
40 contexts (in-domain tools × in-domain targets; fixture none 15 / step 11 / wall 7 / rail 5 / block 2; PLAY311_CONTEXTS_s0.json), four collectors with the same 7,500-tick charged budget per context, the same root generator, executors, mixture (20 % random interactions), 10 decisions per scene and 6 branches per decision. `results/phase_3_11/analysis/play311_s0.json` (701 MB of play data).

| Collector | charged ticks | executed branches | distinct support cells | distinct macro transitions | support-cell changes | second tips | edge-flip changes | objects lost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| U — uniform | 320,956 | 5,728 | 369 | 2,001 | 953 | 81 | 110 | 346 (6 %) |
| P — primitive-guided | 331,562 | 6,158 | 358 | 1,675 | 1,062 | 75 | 45 | 275 (4 %) |
| G1 — state graph | 322,604 | 5,589 | 327 | 1,939 | 1,033 | 146 | 136 | 268 (5 %) |
| G2 — dual graph | 320,414 | 5,561 | 327 | 2,000 | 921 | 192 | 101 | 277 (5 %) |

Definitions: a support-cell change is a change of the binned gravity direction in the object frame with the object settled; a second tip is such a change that starts from a state reached by one; macro transitions are distinct (context, source cell, family, destination cell, endpoint) tuples. Reading (descriptive, one seed, no test): dual-graph play produced the most second-tip continuations (192, 2.4× uniform), consistent with its continuation bonus; it matched uniform play in distinct macro transitions (2,000 vs 2,001); primitive-guided play produced the most support-cell changes but the fewest distinct transitions and edge-flip changes. Whether these differences make the trained models or controllers better is tested by G2 and the closed-loop contrasts, not by these counts. Proposals rejected at entry (mostly 'no tool pose' on small or low targets) are charged 0 ticks and are frequent in some contexts.

## 5. Learned dynamics — offline gate G2 (final for seed 0)
Each collector's data (seg311: 5,561–6,158 segments; ≈ 3,300 training rows per collector after the lineage split; 37 % of segments are random interactions) trained two L2 macro models (GATES A7): from scratch with the historical recipe and with historical initialisation from the Phase 3.8 model. Pooled held-out evaluation (`results/phase_3_11/analysis/l2eval_s0.json`): 4,419 held-out-lineage segments (val) and 4,537 segments of unseen in-domain tool–target–grasp combinations (ctx_holdout); the historical L2 (trained on ≈ 50,000 Phase 3.8 segments, hull physics) can encode only the 2,308 val segments of Phase 3.8 families.

| Model | settled rotation error at support changes, val (°) | elsewhere, val (°) | Phase 3.8-family rows: at support changes / elsewhere / ranking regret | unseen combinations: at support changes (°) |
|---|---:|---:|---|---:|
| no-motion | 82.5 | 30.4 | 80.4 / 26.8 / 29.9 | 89.2 |
| historical L2 (38b) | – | – | **67.6 / 28.3 / 22.4** | – |
| from scratch: U / P / G1 / G2 | 79.7 / 78.6 / 79.7 / 81.1 | 33.2 / 32.9 / 33.5 / 32.9 | 76.5–78.4 / 29.5–30.3 / 26.7–29.7 | 88.9–90.1 |
| historical init: U / P / G1 / G2 | 73.8 / 73.9 / 74.5 / 73.7 | 32.5–33.0 | 71.2–72.2 / 29.0–29.7 / 23.7–24.6 | 80.3–81.7 |

**G2 verdict (registered rule): no Phase 3.11 L2 passes** — every model is worse than the historical L2 on the rows both can be scored on (support-change error 71–78° vs 67.6°, ranking regret 23.7–29.7 vs 22.4). Historical initialisation clearly beats no-motion at support changes (73.7–74.5° vs 82.5°), from-scratch training only marginally (78.6–81.1°); both are 2–3° worse than no-motion where the support does not change. Collector differences in the offline metrics are small (≤ 2.5°) and untested. Interpretation: ≈ 3,300 training segments per collector are an order of magnitude fewer than the historical model's, and the mean of the ensemble members cannot represent the two-way outcome of a tip (multimodal endpoints) — the plan's remedy (contact-mode mixtures) is not implemented. Consequence (A7): closed-loop arms use the historical-initialisation L2 of their collector, run as **diagnostic arms that did not pass G2**, not as a promoted method.

**L1 (tick world model) — offline evaluation final for seed 0; ranking part running.** 300 held-out play segments (held-out lineages of all four collectors, fixed selection; 74 with a support-cell change), each replayed open loop and free-running from its first tick with the recorded actions (`scripts/v311/wmeval311.py`, `wmnm311.py`; `results/phase_3_11/analysis/wmeval311_s0.json`). Error of the predicted object pose at the segment end (geodesic rotation, °; centre-of-mass position, cm), mean over ensemble members:

| Model | support changes: median / mean (°), n = 74 | elsewhere: mean (°), n = 226 | all: position (cm) |
|---|---:|---:|---:|
| no-motion | 90.1 / 89.3 | 32.0 | 6.65 |
| historical L1 (`l1_38b`) | 41.9 / 47.7 | 25.7 | 3.88 |
| fine-tuned on U play | 29.4 / 42.1 | 25.7 | 3.51 |
| fine-tuned on P play | 31.3 / 44.6 | 25.2 | 3.62 |
| fine-tuned on G1 play | 35.4 / 43.6 | 25.7 | 3.53 |
| fine-tuned on G2 play | **22.2 / 39.0** | 26.5 | 3.55 |

Every fine-tuned L1 improves on the historical L1 and on no-motion at support changes (median and mean) without regressing elsewhere by more than 10 % (largest: G2, +3 %), i.e. G2 item (a) is met by all four; the dual-graph data gives the lowest support-change error (median 22° vs 29–35° for the other collectors; one seed, one fine-tune each, no test). The one-step error is ≈ 0.5° for every model, so the differences arise in free-running multi-step prediction. Item (b), ranking (`wmrank311.py`, same definition as for L2): 117 held-out groups of sibling branches executed from the same restored state (516 executions, ≥ 3 per group), Spearman ρ between predicted and measured rotation magnitude and the top-1 regret (°):

| Model | ρ | top-1 regret (°) | G2 verdict |
|---|---:|---:|---|
| historical L1 | 0.408 | 17.4 | reference |
| U | 0.410 | 16.6 | passes (ranking gain within noise) |
| P | 0.355 | 19.8 | does not pass (ranking) |
| G1 | 0.368 | 18.6 | does not pass (ranking) |
| G2 | 0.358 | 18.0 | does not pass (ranking) |

**L1 G2 verdict (registered rule, `gate2_s0.json`): only the U fine-tune passes; the G2, P and G1 fine-tunes predict support changes better but rank sibling branches worse than the historical L1.** The arms ours311, flat311 and h311_P therefore use an L1 and an L2 that did not pass G2, and h311_U an L1 that passed with an L2 that did not; all closed-loop arms remain diagnostic (A7, A8). A reading, not a tested explanation: fine-tuning on ≈ 3,300 segments per collector sharpened the outcome of support changes (the rows these collectors over-sample) at the expense of the relative ordering of ordinary pushes.

## 6. Development control on DEV311 (partial; development data, may inform tuning)
Same 108 in-domain trials, seed 0, the same caps and validity rules for every arm (`results/phase_3_11/eval/dev/<arm>`). The development queues of the four new arms were stopped at 21:06 to give the frozen final panel the CPU; their DEV311 numbers stay partial. Arms: **anchor311** — the Phase 3.9/3.10 anchor ported to the Phase 3.11 scene (historical L1/L2, anchor proposal pool); **ours311** — hierarchical MPC (Planner311) with the v2 repertoire and the historical-initialisation L2 / fine-tuned L1 of the dual-graph collector (diagnostic, G2 not passed); **flat311** — the same models and repertoire without the route level; **h311_P / h311_U** — the hierarchical controller with the primitive-guided / uniform collector's models.

| arm | records / valid | success | lost | wall time (h) |
|---|---:|---:|---:|---:|
| anchor311 (complete, 21:56) | 108 / 93 | 53 (57.0 %) | 19 | 6.7 |
| ours311 | 18 / 17 | 12 | 2 | 0.4 |
| flat311 | 15 / 15 | 10 | 2 | 0.5 |
| h311_P | 3 / 3 | 2 | 1 | 0.0 |
| h311_U | 3 / 3 | 3 | 0 | 0.0 |

Paired against the anchor on trials valid for both (exact McNemar, Wilson-type 95 % interval of the difference): ours311 12 vs 12 of 17 (discordant 1 / 1), 0.0 pp; flat311 10 vs 9 of 14 (2 / 1), +7.1 pp, p = 1.0. Too few pairs for any reading; these rows only show that the new arms run without crashes on the development panel. The complete anchor run gives the development baseline in the common scene: 53 / 93 valid trials succeed (57.0 %, Wilson 95 % 46.8–66.6 %); of the 40 failures, 21 reached the cap without success and 19 lost the object (20 % of valid trials; registered criterion `cube_lost`: the object centre dropped below 3 cm under the table surface, i.e. fell off, or moved more than 0.42 m from the workspace centre). Cost: 6.7 worker-hours, mean 222 s wall time per episode. Invalid records follow the historical pre-registered rule (`invalid_start` in eval210: the start did not settle, drifted before the first contact, or lay within 1.5 tolerances of the goal; or the robot collided at initialisation); the anchor's 13 invalid records are 12 settle/drift/near-goal starts and 1 initial collision. Invalid trials are excluded from both arms of a pair.

## 7. Frozen final panel FINAL311 (21:06 on 11-17 → 12:55 on 11-18 for the principal arms, 14:19 for the anchor; final)
Five principal arms (anchor311, ours311, flat311, h311_P, h311_U), seed 0, 480 scenes in chunks of 3 trials, interleaved by arm so that partial results stay paired (`jobs/q311_final_principal.txt`, 800 jobs). Registered analysis: `scripts/v311/final311.py` (GATES G3, A8, A9: principal contrasts with Holm correction, strata ID / instance-OOD / category-OOD, target-cluster bootstrap).

Final records (12:55): h311_P 480, h311_U 480, ours311 477, flat311 469 of 480 (the missing 3 / 11 are the evaluator crashes below), anchor311 480 (complete at 14:19; secondary contrasts only).

**Result (FINAL for the principal arms; `python3 scripts/v311/final311.py` at 12:55 → `analysis/final311.json`, `final311.md`; seed 0; settled full-task success on valid trials; completed paired intersection, GATES A8).**

| arm | records / valid | success | % (Wilson 95 %) | lost | median ticks to success |
|---|---:|---:|---:|---:|---:|
| Ours: H-G2 — hierarchical MPC; macro model (L2) and tick world model (L1) trained on dual-graph (G2) play (ours311) | 477 / 404 | 246 | 60.9 (56.1–65.5) | 63 | 123 |
| H-P — same planner, models trained on primitive-guided play (h311_P) | 480 / 407 | 250 | 61.4 (56.6–66.0) | 55 | 111 |
| H-U — same planner, models trained on uniform play (h311_U) | 480 / 403 | 242 | 60.0 (55.2–64.7) | 60 | 109 |
| Flat-G2 — G2 models, no route level (world-model imagination over single primitives only) (flat311) | 469 / 401 | 247 | 61.6 (56.7–66.2) | 62 | 114 |
| Historical anchor port — Phase 3.9 / 3.10 controller with its original checkpoints (no new primitive families) (anchor311) | 480 / 406 | 261 | 64.3 (59.5–68.8) | 53 | 120 |

Principal contrasts (one Holm family; paired on scenes valid for both arms; exact McNemar):

| contrast | pairs | H-G2 / other | discordant (H-G2 only / other only) | difference, pp (paired 95 %; target-cluster 95 %) | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|
| H-G2 vs H-P | 398 | 242 / 244 | 31 / 33 | −0.5 (−4.5, 3.5; −3.0, 2.0) | 0.90 | 1.0 |
| H-G2 vs H-U | 397 | 240 / 238 | 40 / 38 | +0.5 (−3.9, 4.9; −3.8, 5.4) | 0.91 | 1.0 |
| H-G2 vs Flat-G2 | 389 | 239 / 236 | 40 / 37 | +0.8 (−3.7, 5.2; −4.1, 5.6) | 0.82 | 1.0 |

By stratum (ID / instance-OOD / category-OOD) every principal difference lies between −1.6 and +1.6 pp (all p ≥ 0.83). Post-hoc crash sensitivity (`scripts/v311/final311_sens.py` → `analysis/final311_sens.json`): counting each crash as a failure of the crashing arm gives H-G2 vs H-P / H-U / Flat-G2 = −0.8 / +0.3 / +0.3 pp; replacing the crash trials by their reruns with the fix (14 of 14 done, final; H-G2 247 / 406, Flat-G2 248 / 410 after replacement) gives −0.5 / +0.5 / +0.3 pp; Holm p = 1.0 throughout.

Secondary contrasts against the historical anchor port (not in the Holm family; anchor complete, 480 / 480 records):

| contrast | pairs | arm / anchor | discordant | difference, pp (paired 95 %) | p | lost arm / anchor |
|---|---:|---:|---:|---:|---:|---:|
| H-G2 vs anchor | 396 | 239 / 254 | 27 / 42 | −3.8 (−7.9, 0.3) | 0.091 | 63 / 51 |
| H-P vs anchor | 398 | 243 / 257 | 27 / 41 | −3.5 (−7.6, 0.5) | 0.114 | 54 / 51 |
| H-U vs anchor | 396 | 237 / 256 | 18 / 37 | −4.8 (−8.5, −1.1) | 0.015 | 60 / 51 |
| Flat-G2 vs anchor | 391 | 239 / 255 | 24 / 40 | −4.1 (−8.1, −0.1) | 0.060 | 61 / 48 |

The deficit against the anchor is broad rather than concentrated in support-change tasks: H-G2 vs anchor on reposition 108 / 113 of 125, yaw-only 66 / 68 of 84, ID 73 / 80 of 126, instance-OOD 82 / 90 of 137, category-OOD 84 / 84 of 133. Support-change tasks remain the weakest class for every arm (multi-transition 7 / 10 of 30 paired trials for H-G2 / anchor).

**Where the deficit arises (POST-HOC, observational; `scripts/v311/deficit311.py` → `analysis/deficit311.json`).** The simulation is deterministic: on the trials where neither the Phase 3.11 arm nor the anchor executed a route primitive, outcomes are identical (H-G2 87 / 87 trials, H-P 85, H-U 79, Flat-G2 49; 0 discordant pairs). The deficit therefore comes from route-level decisions; the local MPC (unchanged in all arms) is not involved. It lies in the trials where the arm executed a primitive from the new part of the route pool (discordant arm-only / anchor-only successes: H-G2 20 / 30 of 223 trials, H-P 18 / 37 of 224, H-U 15 / 33 of 229, Flat-G2 22 / 38 of 288). Trials that used only the anchor's primitive families show no deficit (6 / 8, 8 / 1, 2 / 0, 2 / 1). By the first new-pool primitive executed, most of it follows the direction-diverse pivots (pivots with a random pivot direction, added for coverage; the most executed route primitive of every 3.11 arm): H-G2 10 / 21 of 134 trials, H-P 12 / 24, H-U 10 / 21, Flat-G2 9 / 23. Yaw arcs are neutral (7 / 4, 1 / 3, 1 / 2, 8 / 8). The longer route execution of the 3.11 arms (up to 450 ticks before replanning, against 80 for the anchor) is not the main cause: only 18 H-G2 trials contain a route execution longer than 80 ticks (2 / 3 discordant). These splits condition on each arm's own choices, so they locate the deficit but do not prove a cause. Two follow-up tests (ITERATION_311.md A1 / A1-F). **A1** (development, final): without the direction-diverse pivots, 58 vs 54 of 95 paired DEV311 trials against H-G2 (8 / 4 discordant, p = 0.39; lost 15 vs 18); below the registered ≥ 5 net threshold, and DEV311 has no anchor deficit (53 vs 53 of 93), so it cannot confirm the attribution. **A1-F** (POST-HOC counterfactual on the 134 FINAL311 scenes where H-G2's first new-pool route was such a pivot; registered 88 / 134 for H-G2, 99 / 134 for the anchor): the ablation is compared with a placebo that only changes the seed of the new-pool proposals, because scenes selected for H-G2's bad outcomes regress toward their typical outcome under any perturbation. Final (18:09; 132 paired valid scenes): ablation 91 vs placebo 95 (14 / 18 discordant, p = 0.60; lost 11 vs 10) → **not supported**. Against the registered H-G2 records the ablation gains +4 net scenes and the placebo +8 (of the 11 H-G2 lost to the anchor on these scenes). The deficit on the selected scenes therefore behaves like sensitivity of the outcome to the route search, not like a systematic cost of the pivots; the split above locates where outcomes diverge but does not identify a cause. Whether the panel-wide deficit survives a re-draw would need H-G2 with the placebo seed on all 480 scenes (not run).
Failures among valid trials (H-G2 / H-P / H-U / Flat-G2 / anchor): object lost 63 / 55 / 60 / 62 / 53; cap reached without success 84 / 91 / 93 / 84 / 81; unsafe force 8 / 4 / 5 / 4 / 5; TCP out of workspace 3 / 7 / 3 / 3 / 4. Route level: episodes with ≥ 1 route primitive 288 / 285 / 298 / 347 / 249; edge-flip episodes 7 / 10 / 4 / 11 (successful 4 / 2 / 2 / 4). Worker time per arm 32–48 h.


**Evaluator crash (found 10:37; implementation fact).** 14 FINAL311 trials crashed the frozen evaluator: flat311 11 (one of them among the requeued trials), ours311 3, h311_P / h311_U 0 (the anchor uses no edge flip). Cause: the world-model imagination of an edge-flip candidate whose lift was already prepared reads the primitive's contact direction `a_w`, which the edge-flip class does not define (`plan311.imagine311` supplies placeholders only when the contact point is also missing). The process died, so the remaining trials of the same 3-trial chunk were never started (flat311 9, ours311 4); these 13 were requeued unchanged at 10:35 ahead of the anchor. The 14 crash trials have no record and are excluded from the completed paired intersection, as GATES A8 prescribes; a crash is a failure of the method, so the final report adds two POST-HOC sensitivity analyses: (i) crash counted as failure, (ii) the crash trials rerun with a minimal fix (`phase311/fix311.py`: the flip's own lift direction, or the frozen placeholder, as `a_w`; identical behaviour on every path that did not crash; records in `eval/final_fix/`, never merged).

**Reading:** the registered predictions are not supported. Dual-graph play does not improve the hierarchical planner over primitive-guided or uniform play, and the route level does not improve over the flat planner: the four Phase 3.11 arms lie within 1.6 pp of each other, every principal contrast is within ±0.8 pp with Holm p = 1.0, and this holds under both crash treatments. All four arms are 3.5–4.8 pp below the historical anchor port (secondary, uncorrected p 0.01–0.11), so the shared Phase 3.11 components (extended route pool with direction-diverse pivots, yaw arcs and edge flips; models retrained on Phase 3.11 play) do not add success on this panel. Which shared component costs the 4 pp is not identified by this design (hypotheses: route primitives replacing local MPC actions that would have succeeded; the retrained world model; longer planning per decision). The development results in §8 locate the coverage limits behind the weak support-change classes.

## 8. Development after the user's repair plan (23:16; development data only, never FINAL311)
The plan's order is reliable execution → oracle coverage → targeted data → L2 / ranking → closed loop. Registered tests, mechanisms and results are kept in `ITERATION_311.md` (I1 boundary guard: smoke only, not adopted; S1 second flip from real states; S2 multimodality probe and mode-conditioned L2; S3 ranking loss). Results are copied here when final. Interim (00:30): (i) the commanded push direction predicts the tip direction of a pivot only about half of the time, and given the TRUE tip direction a mode-conditioned macro model predicts the settled rotation at support changes to ≈ 38° instead of ≈ 70°, so the macro model's error is mainly which way the object tips; (ii) broad flat boxes lying on a large face cannot be tipped by any horizontal push (every far-side point moves vertically about the pivot) — they need a lifting primitive; (iii) a state judged 'at rest' with the tool still in contact can be propped by the tool, so states are now judged after lifting the tool 8 cm and a 3 s dwell.

**S1 — second flip from real post-first-flip states (final, 02:27; development data, one seed).** From the real state reached by replaying each verified single-tip route of SMOKE311B in a fresh scene (27 routes, 28 second-flip goals; replay deviation 0.0 mm), every candidate is executed from a fresh scene and judged after lifting the tool 8 cm and a 3 s dwell. A targeted tipping generator (pivot edge chosen from the goal face's normal; contact points stratified over height and lateral position; four tool rolls; two approach elevations) is compared with the frozen primitive repertoire at equal budgets per goal:

| generator | goals with ≥ 1 successful second flip | successful executions | objects lost | repeats: first flip reproduced / second flip ok |
|---|---:|---:|---:|---:|
| frozen repertoire | 3 / 28 | 13 / 239 (5.4 %) | 22 | 7 / 9 · 3 / 9 |
| targeted tipping | 4 / 28 | 31 / 144 (21.5 %) | 2 | 9 / 12 · 9 / 12 |

Repeatable two-tip paths exist only where the intermediate state stands on a narrow face (nine-hole board, padlock, fish toothbrush holder). For 13 goals the intermediate state lies flat on a broad face and no horizontal push can tip it; there a lifting primitive is required. 12 of the 31 targeted successes toppled the object during the tool's approach, before the designed pivot began (the primitive then reports 'no contact'); they are simulated physics and repeatable, but mislabelled for learning. Not a significance claim (one seed, 28 goals).

**S2a — multimodality probe (final, 03:30; PRIVILEGED simulator probe, development data).** 56 primitive executions from the coverage searches, each re-executed 6× from fresh scenes (nominal start + 5 starts perturbed by 2 mm / 1.5°). The contact mode differs across the 6 executions in 14 of 56 pairs and the landing face in 8. Multimodality is concentrated in the edge flip (4 of 8 pairs change mode and face; a perturbed execution reproduces the nominal mode in 68 % of cases); for the tipping push it is 95 % (face 98 %). The macro model's tip-direction error for pushes is therefore mainly a model / data limitation, not irreducible randomness; mode-conditioned prediction matters for the edge flip. Details: ITERATION_311.md S2a.

**S3b — do the macro models rank S1's executed candidates correctly? (final, 04:16; PRIVILEGED replay, development data).** The real post-first-flip state of each S1 case was rebuilt (0.00 mm from S1) and the 282 executed candidates that all six L2 variants can encode (41 successes) were scored by each model's predicted probability of ending on the goal face, without executing anything. Every L2 ranks them well above chance when pooled over goals (AUC 0.75–0.86; best: the two models trained on the four collectors' pooled play) and gives the targeted candidates 5–15× the predicted probability it gives the frozen repertoire (measured: 27 % vs 6 %). The tip-direction model is the best calibrated (predicted 20 % vs 4 %). Within a single state the evidence is too thin to judge (4 goals with both outcomes). The macro models therefore recognise the targeted contacts; whether the planner's cost then chooses them is measured by the closed-loop 2 × 2 run after FINAL311 (ITERATION_311.md S1-CL / S2-CL / S3b).

**S1e — table-edge flips from flat-lying intermediate states (final, 07:40; development data, one seed).** For each S1 goal, the edge flip (turn the object so the goal face's side points inward, transport it to an overhang, lift the overhanging side from below) was executed from the real state in three variants (from the S1 state; after up to 3 transport slides toward the edge; after yaw alignment in the table interior and transport), 3 lift settings each. 9 of 159 executions reach the goal face (5.7 %) and 14 lose the object; only 6 are completed lifts, all on one object (fish toothbrush holder: one goal 5 / 6 with 3 / 3 perturbed repeats, another 1 / 9), the other 3 are topples during the flip's own alignment or push. 61 executions end in the flip's yaw alignment and 32 lift or push the object without changing its face. Together with S1, a second flip from the real intermediate state exists for 6 of 28 goals (S1 alone 4), none of them a broad flat box. Reading: the edge flip's reliability is limited before the lift (alignment, transport), so for flat broad objects the coverage gap remains open.

**S1-CL rank check — does the closed-loop planner consider the targeted candidates? (final, 06:31; development data, 3 failed single-transition DEV311 trials).** On two of three trials no targeted candidate passed the planner's entry and kinematic-walk filter (0 of 12 and 0 of 4 generated), so they never entered the pool. On the third, 16–19 entered over 5 route decisions; the best ranked 2nd–15th by the planner's sequence cost under the G2 macro model (shortlisted once, then rejected by the world-model imagination) and 3rd–12th under the tip-direction model (never shortlisted), although S3b found that model gives targeted candidates the highest predicted goal-face probability. The targeted candidates therefore fail in the closed loop mainly for a reason S3b could not see: feasibility at the real states. When they do enter the pool, the planner's cost under the full goal (including yaw) ranks them below other candidates. Over both arms, 81 route decisions, 10 with targeted candidates in the pool, 1 shortlisted, 0 chosen. Details: ITERATION_311.md S1-CL.

**S3c — does the planner's own route cost rank S1's executed candidates? (final, 06:30; PRIVILEGED replay, development data).** Same rebuilt states and 282 matched rows as S3b; goal = the rotation that tips the state straight onto the goal face. Within-goal AUC of success vs failure, for the goal-face probability → the planner's one-primitive cost → its two-primitive sequence cost (the one used for the shortlist): historical L2 0.65 → 0.61 → 0.58; G2 0.69 → 0.64 → 0.61; pooled averaging 0.76 → 0.69 → 0.69; pooled tip-direction 0.80 → 0.85 → 0.81. On S1's states the cost therefore keeps most of the ranking information, best with the tip-direction model; the two-primitive composition loses a little for every model. The cost's terms favour the targeted rows on average (goal error 8–13° lower; failure-risk term within 0.04). Only 4 goals have both outcomes, so this is thin evidence. Details: ITERATION_311.md S3c.

**S1c — coverage search v3, reproducible by construction (final, 11:16; PRIVILEGED search, development data).** Every node is evaluated in a freshly built scene with its route replayed closed loop (no snapshot restore), after lifting the tool 8 cm and a 3 s dwell; depth 1 = frozen repertoire + targeted tipping toward each near-horizontal face, depth 2 from up to 2 stable intermediate faces, depth 3 yaw correction. On the 44 multi-tip cells of SMOKE311B: 0 covered (the earlier snapshot-based search: 0 of 32 claims verified), goal face reached in 2 cells (a broad box by an edge flip, left 119–143° off in yaw; a Duplo brick by a slide, corrected to 33° against the 30° tolerance), a first support change in 13 cells; 948 evaluations, 29 objects lost. Multi-tip goals therefore remain uncovered even by a privileged search over the current primitives; the missing piece is a second support change from broad flat states and a reliable yaw correction afterwards.

**Closed-loop 2 × 2 and route-pool ablation on DEV311 (final, last record 17:21; development data; `analysis/eval311_dev.json`, `analysis/tgtrank311.json`).** All 108 trials, seed 0, paired against H-G2 (ours311) on trials valid for both; registered adoption rule for every arm: ≥ 5 net discordant successes without more lost objects. Support-change trials: 32 valid of 33.

| arm (one change against H-G2) | success / paired valid | discordant (arm / H-G2) | p | lost (arm vs H-G2) | support-change trials |
|---|---:|---:|---:|---:|---:|
| macro model averaging over tip directions, pooled play (`ours311_pavg`) | 52 vs 53 / 93 | 6 / 7 | 1.0 | 17 vs 18 | 11 vs 13 |
| macro model conditioned on tip direction (`ours311_pmode`) | 55 vs 55 / 96 | 7 / 7 | 1.0 | 15 vs 18 | 11 vs 13 |
| + targeted tipping candidates (`ours311_tgt`) | 53 vs 55 / 95 | 1 / 3 | 0.63 | 20 vs 18 | 10 vs 13 |
| tip-direction model + targeted candidates (`ours311_pmode_tgt`) | 53 vs 55 / 96 | 6 / 8 | 0.79 | 15 vs 18 | 9 vs 13 |
| without direction-diverse pivots (A1, `ours311_nodp`) | 58 vs 54 / 95 | 8 / 4 | 0.39 | 15 vs 18 | 10 vs 13 |
| historical anchor (`anchor311`) | 53 vs 53 / 93 | 5 / 5 | 1.0 | 19 vs 17 | 12 vs 13 |

No arm meets the adoption rule. The targeted tipping candidates almost never execute: over all route decisions they were in the pool in 145 of 758 (G2 model) and 146 of 811 (tip-direction model), chosen by the planner 23 and 26 times, and accepted by the hybrid gate 2 and 3 times. The gate uses a route only when the world model's imagined final error is ≥ 10° below the local MPC's and the macro-model spread is small; the world model does not imagine the targeted tip, so the last filter before execution removes them. The ablation without direction-diverse pivots gains on reposition and yaw-plus-position goals (8 / 1 discordant) and loses on support-change goals (0 / 3); it is the only arm with a positive sign but stays below the threshold. Details: ITERATION_311.md (S1-CL, S2-CL, A1).

## 9. Pending
Nothing running (A1-F final 18:09; 3 × 3 mosaic stacked 17:54). The page is published once its build is checked. Not feasible in this phase: the edge-eligible panel, the selection panel, Simulator-H, H-G1 and no-edge arms on FINAL311, collection seeds 1–2 (compute; see HANDOFF).
