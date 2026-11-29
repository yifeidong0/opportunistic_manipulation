# Phase 5.1 results (verified numbers only)

Updated: 2026-11-24 20:15. FINAL. Page https://claude.ai/artifact/X2VQRma5pXkYMzahxCr33G.

## A. Frozen definitions (freeze51.json sha 2422bced14e9fe6d, 2026-11-24 18:52)
- Descriptor desc51_v1 (sha 29b34467d20be47a): COM position, rotation vector (raw and symmetry-reduced under the 8-element box group), speed / angular-speed bins (0.01, 0.05, 0.2) m/s / (0.05, 0.3, 1.0) rad/s, stable flag (|v| < 0.02, |ω| < 0.15), support cell (gravity cube-map cell of graph213), table / fixture / tool contact flags, fixture patch, object contact patch (face, uv, interior / edge band 8 mm / corner), tool contact mode (stick / slide / pivot / separating / impact), step gap and side, table-edge margin and overhang fraction.
- Cells: partition (stable, support, contact flags) × translation bins (5.0, 10.0, 20.0) mm × rotation-vector bins (5.0, 15.0, 30.0)° (registered approximation of SO(3) geodesic balls); node merge for the executed graph at 10 mm / 15° with compatible partition and velocity bins; sensitivity at 5 mm / 5° and 20 mm / 30°.
- Action signature: (source cell @10 mm/15°, family, object patch face + uv @20 mm, tool patch, approach cone 45° / 30°, push-direction azimuth 45°, preload bins (0.006, 0.012) m, speed classes (0.5, 0.8), length bins (0.04, 0.08) m / arc bins (60.0, 95.0)°, executor version); continuous novelty vector scales {'s_b': 0.02, 'a': 0.5, 'd': 0.5, 'delta': 0.005, 'ms': 0.3, 'L': 0.03, 'Phi': 0.5}, threshold 1.0.
- Charged ticks: root validation ticks + restore validation ticks + every executed branch's charged ticks (navigation, acquire, core, recovery, release, settle; aborted branches included) + verification repeats (charged, reported separately; they do not add unique coverage or edges).
- Budgets: smoke 400, development 4000 (seed 0), confirmation 8000 × seeds (0, 1, 2), Ours51-noDedup 4000 × seed (0,). Mixtures: {'Ours51': {'coverage': 0.35, 'connectivity': 0.35, 'boundary': 0.2, 'fresh': 0.1}, 'Cov51': {'coverage': 0.9, 'fresh': 0.1}, 'Conn51': {'connectivity': 0.9, 'fresh': 0.1}}. Collector constants: K = 4 (matched siblings K = 8), constructed-reset share of the coverage bucket 0.35, verification ≤ 2 repeats and ≤ 15% of the budget, archive reset cap 6, continuation root probability 0.1.
- Decision bars (unchanged from the spec): near-duplicate reduction ≥ 50% vs M51; AUC gain ≥ 20% vs U51 and the best graph baseline; route-replay drop ≤ 10 pp; object loss increase ≤ 5 pp.

## B. 5.1.0–5.1.3 audit, tests and smoke (2026-11-24 18:57)
- Repetition audit of the existing Phase 5 box play (results/phase_5_1/registry/audit51_phase5.json; roots 5.12/B/r0, r1, 5.01/B/r0; every sibling group with ≥ 3 executed siblings: 85 groups, 608 siblings; frozen signature at the recorded start state): exact signature collisions 13.0 % of siblings; 72.7 % of siblings have a sibling within the novelty threshold (continuous distance < 1.0); mean nearest-sibling distance 1.73; 69 / 85 groups (81 %) contain ≥ 4 near-duplicate siblings ("repeated visual families").
- Unit and integrity tests (scripts/v51/test51.py, pytest): 8 / 8 passed — SO(3) / symmetry group, deterministic cells at three resolutions, exact vs near-duplicate signatures, stationary-tick cap in the density index, snapshot hash deduplication and flatten round trip, graph edges only from executed transitions (no edge from restored / constructed states, no implied reverse, lost transitions excluded), registry resume with a truncated last line, free-disk stop present. Simulator checks: faithful restore is the inherited play38 validation (position < 5 mm, rotation < 3°, velocity, contact consistency) logged per reset; kill test: a run killed at 1,005 charged ticks (15 transitions, no shard flushed yet) resumed from the registry (16 restorable states, 15 transitions, charged 1,005) and finished at 3,028 ticks with 55 unique transition ids and 4 shards (results/phase_5_1/runs/smoke/kill3_s0).
- Primitive smoke validation (5.1.2; scripts/v51/prims51.py, 4 attempts per family from the stated source states; results/phase_5_1/registry/prims51.json):
| family | source state | executed | endpoints | lost | face change | mean charged ticks |
|---|---|---|---|---:|---:|---:|
| slide | ordinary | 4 / 4 (0 entry fail, 0 no proposal / state) | released_settled:settled | 0 | 0 | 39 |
| poke | ordinary | 2 / 4 (2 entry fail, 0 no proposal / state) | released_settled:settled | 0 | 0 | 38 |
| yawarc | ordinary | 4 / 4 (0 entry fail, 0 no proposal / state) | released_settled:settled | 0 | 0 | 48 |
| seat | near_step | 4 / 4 (0 entry fail, 0 no proposal / state) | handoff:seat_no_support, handoff:seated | 0 | 0 | 32 |
| hpivot | seated | 1 / 4 (1 entry fail, 2 no proposal / state) | released_settled:settled | 0 | 0 | 25 |
| tpivot | ordinary | 3 / 4 (1 entry fail, 0 no proposal / state) | released_settled:settled | 0 | 0 | 38 |
| recontact | ordinary | 2 / 4 (1 entry fail, 1 no proposal / state) | released_settled:settled | 0 | 0 | 62 |
| to_edge | edge_near | 2 / 4 (1 entry fail, 1 no proposal / state) | released_settled:settled, safety:cube_lost | 1 | 0 | 36 |
| eflip5 | edge_near | 4 / 4 (0 entry fail, 0 no proposal / state) | aborted:after_align:com_near_edge, aborted:align_no_contact, released_settled:settled | 0 | 1 | 192 |
| rand | ordinary | 3 / 4 (1 entry fail, 0 no proposal / state) | released_settled:settled | 0 | 0 | 43 |
  Decision: all nine library families plus the bounded random interaction are enabled for the comparison; `to_edge` (1 of 4 attempts lost the object, 1 entry failure) and `eflip5` (2 of 4 aborted at alignment, 2 settled) are enabled with these recorded rates; entry failures are charged 0 ticks and logged as infeasible proposals.
- Tiny collector smoke (5.1.3; 400 charged ticks, seed 0, every arm, no tracebacks; results/phase_5_1/runs/smoke/tiny_*): U51: 445 ticks, 11 transitions, 12 states, buckets {'root': 1, 'rand': 3}; G0c51: 401 ticks, 10 transitions, 11 states, buckets {'root': 1, 'continue_new': 2}; GR51: 434 ticks, 10 transitions, 12 states, buckets {'root': 2, 'dual': 1}; M51: 400 ticks, 10 transitions, 12 states, buckets {'root': 2}; Cov51: 407 ticks, 5 transitions, 6 states, buckets {'fresh': 1, 'coverage': 1}; Conn51: 414 ticks, 11 transitions, 12 states, buckets {'fresh': 1, 'conn_reverse': 1, 'conn_frontier': 1}; Ours51: 420 ticks, 9 transitions, 10 states, buckets {'fresh': 1, 'conn_frontier': 1}; Ours51-noDedup: 420 ticks, 9 transitions, 10 states, buckets {'fresh': 1, 'conn_frontier': 1}. A 4,000-tick Ours51 run (seed 1, kill2_s0) selected every registered bucket (fresh 3, coverage 4, coverage-construct 3, connectivity frontier 1 / reverse 2, boundary 8 — all falling back to archive sampling early in the run) and served verification repeats; the novelty cache persisted across the kill / resume.

## C. 5.1.4 development comparison — first pass, before any repair (2026-11-24 19:04; seed 0, 4,000 charged ticks per collector, analysis truncated at 4,000; results/phase_5_1/runs/dev, results/phase_5_1/analysis/dev/{metrics.json, table.md})
| arm | seed | charged | cells 5 mm / 10 mm / 20 mm (reduced) | AUC 10 mm | reached cells 10 mm (frac of union 386) | reached AUC | WCC / SCC max | bridges | macro transitions | landmark pairs reachable | exec. near-dup rate | skipped dup | unique sig / 1k | loss | wall s |
|---|---:|---:|---|---:|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| Conn51 | 0 | 4000 | 48 / 45 / 41 (44) | 23.0 | 42 (0.11) | 21.3 | 42 / 1 | 9 | 13 | 4 / 20 | 0.00 | 4 | 12.8 | 0.06 | 48 |
| Cov51 | 0 | 4000 | 65 / 64 / 59 (64) | 27.6 | 25 (0.06) | 15.6 | 21 / 1 | 14 | 22 | 4 / 20 | 0.00 | 2 | 14.5 | 0.05 | 46 |
| G0c51 | 0 | 4000 | 59 / 56 / 54 (56) | 37.2 | 55 (0.14) | 37.7 | 34 / 1 | 6 | 11 | 2 / 6 | 0.00 | 0 | 14.0 | 0.02 | 44 |
| GR51 | 0 | 4000 | 63 / 60 / 55 (60) | 32.1 | 59 (0.15) | 32.4 | 43 / 1 | 9 | 12 | 2 / 6 | 0.07 | 0 | 13.8 | 0.02 | 46 |
| M51 | 0 | 4000 | 57 / 50 / 42 (50) | 26.5 | 41 (0.11) | 22.4 | 16 / 1 | 5 | 11 | 1 / 6 | 0.51 | 0 | 13.2 | 0.14 | 46 |
| Ours51-noDedup | 0 | 4000 | 48 / 47 / 42 (47) | 23.5 | 44 (0.11) | 24.1 | 39 / 1 | 7 | 10 | 4 / 30 | 0.23 | 0 | 9.5 | 0.00 | 49 |
| Ours51 | 0 | 4000 | 49 / 47 / 42 (47) | 26.1 | 37 (0.10) | 22.7 | 30 / 1 | 7 | 13 | 4 / 20 | 0.00 | 2 | 11.5 | 0.04 | 52 |
| U51 | 0 | 4000 | 80 / 78 / 69 (77) | 39.7 | 76 (0.20) | 40.2 | 58 / 1 | 5 | 8 | 2 / 6 | 0.00 | 0 | 19.0 | 0.03 | 51 |

Tolerance sensitivity (reached cells from canonical roots): Conn51 s0: 5 mm/5° 45, 10 mm/15° 42, 20 mm/30° 38; Cov51 s0: 5 mm/5° 25, 10 mm/15° 25, 20 mm/30° 22; G0c51 s0: 5 mm/5° 58, 10 mm/15° 55, 20 mm/30° 53; GR51 s0: 5 mm/5° 62, 10 mm/15° 59, 20 mm/30° 54; M51 s0: 5 mm/5° 48, 10 mm/15° 41, 20 mm/30° 33; Ours51-noDedup s0: 5 mm/5° 45, 10 mm/15° 44, 20 mm/30° 39; Ours51 s0: 5 mm/5° 39, 10 mm/15° 37, 20 mm/30° 32; U51 s0: 5 mm/5° 78, 10 mm/15° 76, 20 mm/30° 67

Reached-only vs constructed-only coverage (10 mm cells): Conn51 s0: reached 45, constructed 0, overlap 0; Cov51 s0: reached 57, constructed 8, overlap 1; G0c51 s0: reached 56, constructed 0, overlap 0; GR51 s0: reached 60, constructed 0, overlap 0; M51 s0: reached 50, constructed 0, overlap 0; Ours51-noDedup s0: reached 46, constructed 1, overlap 0; Ours51 s0: reached 44, constructed 3, overlap 0; U51 s0: reached 78, constructed 0, overlap 0

Budget fractions: Conn51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.00; Cov51 s0: discovery 0.98, restore_validation 0.00, root_validation 0.01; G0c51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.00; GR51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; M51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; Ours51-noDedup s0: discovery 0.90, restore_validation 0.01, root_validation 0.00, verification 0.09; Ours51 s0: discovery 0.77, restore_validation 0.01, root_validation 0.01, verification 0.22; U51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.01

Reading (development only, one seed): uniform play (U51) covers the most cells (78 at 10 mm / 15°) and reaches the most from the canonical roots (76), followed by the global graph reset (60 / 59) and local continuation (56 / 55); the new arms cover 45–64 cells. At this budget the state space is far from saturated (union 386 cells), almost every executed transition lands in a new cell for every collector (≈ 1.0 new cell per discovery transition for U51 and Ours51 alike), so coverage per tick is governed by the number of transitions a collector affords: U51 executes 76 discovery transitions (≈ 53 ticks each; many short pokes / slides and 20 % random interactions) while Ours51 executes 46 (≈ 77 ticks each: its under-sampled strata and connectivity targets favour longer yaw arcs and pivots) and spends 888 of 4,448 charged ticks (20 %) on verification repeats, which by design add no coverage. Cov51's constructed resets add 8 cells that no executed chain reaches (reached-from-root 25 of 64 cells): the coverage / connectivity tension the spec anticipates. The matched-sibling collector (M51) executes 51 % near-duplicate transitions (10 exact + 22 near of 63), confirming the repetition audit; every cache-equipped arm executes 0 % (Ours51-noDedup 23 %). Object loss: M51 14 %, others 0–6 %.

### C.1 Pre-registered repairs after the first pass (2026-11-24 19:06; results/phase_5_1/registry/repairs51.json; one repair per mechanism, then the complete matrix is rerun as dev2)
- R1 (verification queue): budget share 0.15 → 0.05 and at most 1 repeat (was 2). Evidence: Ours51 spent 888 / 4,448 charged ticks (20 %) on repeats that by design add neither unique coverage nor edges.
- R2 (proposal selection, new arms only): family weights are divided by the running mean charged duration of the family (prior 50 ticks) so that the selection maximises expected novelty per charged tick, which is the registered H1 objective; the inherited baselines are untouched. Evidence: per-family mean charged ticks in the first pass — edge flip 190–330, pushes / pokes / arcs / pivots 20–50; Ours51 averaged 75 ticks per discovery transition vs 56 for U51 while nearly every transition produced a new 10 mm cell.

### C.2 Development pass 2 after R1 / R2 (2026-11-24 19:15; results/phase_5_1/runs/dev2, analysis/dev2)
| arm | seed | charged | cells 5 mm / 10 mm / 20 mm (reduced) | AUC 10 mm | reached cells 10 mm (frac of union 390) | reached AUC | WCC / SCC max | bridges | macro transitions | landmark pairs reachable | exec. near-dup rate | skipped dup | unique sig / 1k | loss | wall s |
|---|---:|---:|---|---:|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| Conn51 | 0 | 4000 | 67 / 63 / 57 (62) | 35.0 | 62 (0.16) | 35.2 | 48 / 1 | 7 | 10 | 4 / 30 | 0.00 | 4 | 17.0 | 0.03 | 44 |
| Cov51 | 0 | 4000 | 75 / 74 / 67 (74) | 35.2 | 38 (0.10) | 22.5 | 34 / 1 | 13 | 25 | 6 / 30 | 0.00 | 3 | 17.0 | 0.10 | 45 |
| G0c51 | 0 | 4000 | 59 / 56 / 54 (56) | 37.2 | 55 (0.14) | 37.7 | 34 / 1 | 6 | 11 | 1 / 2 | 0.00 | 0 | 14.0 | 0.02 | 46 |
| GR51 | 0 | 4000 | 63 / 60 / 55 (60) | 32.1 | 59 (0.15) | 32.4 | 43 / 1 | 9 | 12 | 2 / 6 | 0.07 | 0 | 13.8 | 0.02 | 47 |
| M51 | 0 | 4000 | 57 / 50 / 42 (50) | 26.5 | 41 (0.11) | 22.4 | 16 / 1 | 5 | 11 | 1 / 6 | 0.51 | 0 | 13.2 | 0.14 | 46 |
| Ours51-noDedup | 0 | 4000 | 50 / 47 / 43 (48) | 29.5 | 24 (0.06) | 17.8 | 24 / 1 | 9 | 15 | 4 / 20 | 0.20 | 0 | 10.5 | 0.04 | 52 |
| Ours51 | 0 | 4000 | 57 / 54 / 50 (55) | 29.7 | 30 (0.08) | 18.0 | 30 / 1 | 11 | 18 | 4 / 20 | 0.17 | 46 | 12.5 | 0.05 | 48 |
| U51 | 0 | 4000 | 80 / 78 / 69 (77) | 39.7 | 76 (0.19) | 40.2 | 58 / 1 | 5 | 8 | 1 / 6 | 0.00 | 0 | 19.0 | 0.03 | 51 |

Tolerance sensitivity (reached cells from canonical roots): Conn51 s0: 5 mm/5° 66, 10 mm/15° 62, 20 mm/30° 56; Cov51 s0: 5 mm/5° 38, 10 mm/15° 38, 20 mm/30° 34; G0c51 s0: 5 mm/5° 58, 10 mm/15° 55, 20 mm/30° 53; GR51 s0: 5 mm/5° 62, 10 mm/15° 59, 20 mm/30° 54; M51 s0: 5 mm/5° 48, 10 mm/15° 41, 20 mm/30° 33; Ours51-noDedup s0: 5 mm/5° 26, 10 mm/15° 24, 20 mm/30° 21; Ours51 s0: 5 mm/5° 32, 10 mm/15° 30, 20 mm/30° 27; U51 s0: 5 mm/5° 78, 10 mm/15° 76, 20 mm/30° 67

Reached-only vs constructed-only coverage (10 mm cells): Conn51 s0: reached 63, constructed 0, overlap 0; Cov51 s0: reached 68, constructed 6, overlap 0; G0c51 s0: reached 56, constructed 0, overlap 0; GR51 s0: reached 60, constructed 0, overlap 0; M51 s0: reached 50, constructed 0, overlap 0; Ours51-noDedup s0: reached 45, constructed 3, overlap 1; Ours51 s0: reached 52, constructed 3, overlap 1; U51 s0: reached 78, constructed 0, overlap 0

Budget fractions: Conn51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; Cov51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; G0c51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.00; GR51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; M51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; Ours51-noDedup s0: discovery 0.84, restore_validation 0.00, root_validation 0.00, verification 0.15; Ours51 s0: discovery 0.85, restore_validation 0.00, root_validation 0.00, verification 0.14; U51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.01

Reading: cost-aware weighting raised Cov51 to 74 cells (U51 78) and Conn51 to 63 cells / 62 root-reachable (U51 76), both at ≈ 57 charged ticks per transition (U51 56). Ours51 improved to 54 cells but only 30 are root-reachable: its coverage bucket (35 % constructed resets plus low-density archive states that are mostly descendants of constructed states) builds islands that the connectivity bucket rarely bridges, and one 450-tick edge-flip verification repeat slipped past the 5 % cap (checked only before each repeat). Executed near-duplicate rate: M51 0.51, Ours51 0.17 — the latter entirely registered boundary probes (one- or two-factor perturbations), reported separately from now on.
Registered responses (repairs51.json): R1-cap (the expected cost of a repeat must fit the remaining verification budget) and R3 (coverage-source mechanism: constructed-reset share 0.35 → 0.10, +0.5 bonus for root-reachable low-density states — the response the spec prescribes for "more pose cells, unchanged reached cells"). The complete matrix is rerun once more as dev3; no further development repairs will be made.

### C.3 Development pass 3 after R1-cap / R3 — final development state (2026-11-24 19:22; results/phase_5_1/runs/dev3, analysis/dev3)
| arm | seed | charged | cells 5 mm / 10 mm / 20 mm (reduced) | AUC 10 mm | reached cells 10 mm (frac of union 437) | reached AUC | WCC / SCC max | bridges | macro transitions | landmark pairs reachable | exec. near-dup rate | skipped dup | unique sig / 1k | loss | wall s |
|---|---:|---:|---|---:|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| Conn51 | 0 | 4000 | 67 / 63 / 57 (62) | 35.0 | 62 (0.14) | 35.2 | 48 / 1 | 7 | 10 | 4 / 20 | 0.00 | 4 | 17.0 | 0.03 | 45 |
| Cov51 | 0 | 4000 | 79 / 75 / 67 (75) | 32.7 | 69 (0.16) | 32.7 | 61 / 1 | 11 | 15 | 5 / 42 | 0.00 | 1 | 18.8 | 0.01 | 48 |
| G0c51 | 0 | 4000 | 59 / 56 / 54 (56) | 37.2 | 55 (0.13) | 37.7 | 34 / 1 | 6 | 11 | 2 / 6 | 0.00 | 0 | 14.0 | 0.02 | 45 |
| GR51 | 0 | 4000 | 63 / 60 / 55 (60) | 32.1 | 59 (0.14) | 32.4 | 43 / 1 | 9 | 12 | 2 / 6 | 0.07 | 0 | 13.8 | 0.02 | 48 |
| M51 | 0 | 4000 | 57 / 50 / 42 (50) | 26.5 | 41 (0.09) | 22.4 | 16 / 1 | 5 | 11 | 1 / 6 | 0.51 | 0 | 13.2 | 0.14 | 46 |
| Ours51-noDedup | 0 | 4000 | 87 / 81 / 72 (80) | 38.7 | 70 (0.16) | 35.2 | 59 / 1 | 6 | 12 | 4 / 20 | 0.18 | 0 | 20.0 | 0.06 | 53 |
| Ours51 | 0 | 4000 | 80 / 69 / 62 (69) | 34.5 | 57 (0.13) | 29.8 | 48 / 2 | 6 | 14 | 4 / 20 | 0.19 | 5 | 18.0 | 0.09 | 48 |
| U51 | 0 | 4000 | 80 / 78 / 69 (77) | 39.7 | 76 (0.17) | 40.2 | 58 / 1 | 5 | 8 | 2 / 6 | 0.00 | 0 | 19.0 | 0.03 | 52 |

Tolerance sensitivity (reached cells from canonical roots): Conn51 s0: 5 mm/5° 66, 10 mm/15° 62, 20 mm/30° 56; Cov51 s0: 5 mm/5° 73, 10 mm/15° 69, 20 mm/30° 61; G0c51 s0: 5 mm/5° 58, 10 mm/15° 55, 20 mm/30° 53; GR51 s0: 5 mm/5° 62, 10 mm/15° 59, 20 mm/30° 54; M51 s0: 5 mm/5° 48, 10 mm/15° 41, 20 mm/30° 33; Ours51-noDedup s0: 5 mm/5° 76, 10 mm/15° 70, 20 mm/30° 61; Ours51 s0: 5 mm/5° 66, 10 mm/15° 57, 20 mm/30° 51; U51 s0: 5 mm/5° 78, 10 mm/15° 76, 20 mm/30° 67

Reached-only vs constructed-only coverage (10 mm cells): Conn51 s0: reached 63, constructed 0, overlap 0; Cov51 s0: reached 73, constructed 2, overlap 0; G0c51 s0: reached 56, constructed 0, overlap 0; GR51 s0: reached 60, constructed 0, overlap 0; M51 s0: reached 50, constructed 0, overlap 0; Ours51-noDedup s0: reached 81, constructed 1, overlap 1; Ours51 s0: reached 69, constructed 1, overlap 1; U51 s0: reached 78, constructed 0, overlap 0

Budget fractions: Conn51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; Cov51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; G0c51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.00; GR51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; M51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; Ours51-noDedup s0: discovery 0.94, restore_validation 0.01, root_validation 0.01, verification 0.05; Ours51 s0: discovery 0.94, restore_validation 0.01, root_validation 0.01, verification 0.05; U51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.01

Reading (one seed): with constructed resets reduced and reachable low-density sources preferred, Cov51 reaches 75 cells / 69 root-reachable (U51 78 / 76), Ours51 69 / 57 and its no-dedup control 81 / 70; Conn51 63 / 62. Verification is now capped (198 ticks = 5 %). Executed near-duplicates excluding the registered boundary probes: Ours51 0.00 (20 probes of 75 discovery transitions), noDedup 0.03 (its probes are exempt as well; the cache would have skipped 5 of its 84 proposals), M51 0.51, GR51 0.07. Uniform play remains the strongest single-seed collector for both coverage and connected coverage at this budget; the development stage ends here. Code frozen for confirmation: scripts/v51/play51.py sha256 d2461d4ea75abccc, CFG as in play51.py (verification 5 % / 1 repeat / expected-cost cap, cost-aware family weights, constructed share 0.10, reach bonus 0.5).

## D. 5.1.5 Frozen confirmation — 7 principal collectors × 3 paired seeds × 8,000 charged ticks (+ Ours51-noDedup, seed 0, 4,000) (2026-11-24 19:38; code sha d2461d4ea75abccc; results/phase_5_1/runs/confirm; metrics results/phase_5_1/analysis/confirm/{metrics.json, table.md, stats.json, stats.md}; every quantity truncated at 8,000 charged ticks; node merge 10 mm / 15° with compatible partition and velocity bins; constructed resets included where stated)
### D.1 Per-collector means over seeds and paired contrasts (stats.md)
| collector | seeds | cells 10 mm / 15° (reduced) | cell AUC | root-reachable cells (frac of union) | reached AUC | macro transitions | mode combos | landmark pairs reachable | exec. near-dup rate (excl. boundary probes) | skipped dup | unique sig / 1k | loss rate | verification ticks |
|---|---:|---|---:|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| Uniform play (U51) | 3 | 117.0 ± 12.7 (116.7 ± 11.6) | 60.8 ± 10.0 | 114.7 ± 13.0 (0.05) | 62.3 ± 10.4 | 15.0 ± 2.8 | 11.7 ± 1.7 | 0.0 / 1 | 0.03 (0.03) | 0 ± 0 | 14.5 ± 1.5 | 0.02 ± 0.01 | 0 ± 0 |
| Local graph continuation (G0c51) | 3 | 128.3 ± 8.2 (128.0 ± 8.6) | 62.9 ± 6.1 | 120.3 ± 2.5 (0.05) | 61.4 ± 4.0 | 25.7 ± 12.4 | 15.0 ± 7.1 | 0.0 / 1 | 0.03 (0.03) | 0 ± 0 | 15.8 ± 1.3 | 0.06 ± 0.04 | 0 ± 0 |
| Global graph reset (GR51) | 3 | 115.0 ± 12.2 (115.3 ± 11.7) | 57.0 ± 7.4 | 111.0 ± 14.2 (0.05) | 56.9 ± 7.6 | 25.3 ± 1.7 | 13.0 ± 0.8 | 0.0 / 1 | 0.05 (0.05) | 0 ± 0 | 14.2 ± 1.4 | 0.05 ± 0.03 | 0 ± 0 |
| Matched-sibling play (Phase 5) (M51) | 3 | 85.3 ± 13.9 (85.0 ± 12.0) | 51.6 ± 11.8 | 79.0 ± 17.7 (0.04) | 50.1 ± 13.8 | 14.0 ± 3.7 | 10.7 ± 3.1 | 0.0 / 0 | 0.58 (0.58) | 0 ± 0 | 9.7 ± 2.9 | 0.08 ± 0.07 | 0 ± 0 |
| Coverage only (Cov51) | 3 | 158.0 ± 7.9 (159.0 ± 7.9) | 77.1 ± 4.9 | 126.7 ± 5.6 (0.06) | 62.7 ± 4.4 | 33.0 ± 7.3 | 22.3 ± 5.8 | 0.0 / 0 | 0.00 (0.00) | 5 ± 2 | 20.2 ± 1.0 | 0.06 ± 0.03 | 0 ± 0 |
| Connectivity only (Conn51) | 3 | 125.3 ± 10.5 (125.3 ± 9.7) | 63.2 ± 5.8 | 123.3 ± 10.0 (0.06) | 63.8 ± 5.9 | 21.0 ± 8.5 | 10.3 ± 2.6 | 0.3 / 1 | 0.00 (0.00) | 3 ± 2 | 16.8 ± 1.3 | 0.02 ± 0.01 | 0 ± 0 |
| Coverage + connectivity (ours) (Ours51) | 3 | 146.7 ± 4.7 (146.7 ± 4.5) | 71.9 ± 2.1 | 132.7 ± 7.1 (0.06) | 68.0 ± 4.2 | 33.0 ± 2.4 | 17.0 ± 2.2 | 0.0 / 0 | 0.14 (0.00) | 7 ± 2 | 19.5 ± 0.4 | 0.05 ± 0.03 | 415 ± 25 |
| Ours without dedup (Ours51-noDedup) | 1 | 82.0 ± 0.0 (81.0 ± 0.0) | 60.3 ± 0.0 | 71.0 ± 0.0 (0.03) | 53.0 ± 0.0 | 13.0 ± 0.0 | 9.0 ± 0.0 | 0.0 / 0 | 0.18 (0.03) | 0 ± 0 | 18.2 ± 0.0 | 0.06 ± 0.00 | 198 ± 0 |

Paired seed-wise differences (mean [bootstrap 95 % CI over seeds]; 'consistent' = same sign in every seed); strongest reproduced graph baseline by cell AUC: G0c51.

| contrast | cells 10 mm | cell AUC | root-reachable | reached AUC | macro transitions | near-dup (excl. probes) | loss |
|---|---|---|---|---|---|---|---|
| Ours51 - U51 | +29.7 [+15.0, +42.0] ✓ | +11.0 [+0.9, +20.6] ✓ | +18.0 [-10.0, +35.0] | +5.7 [-13.1, +21.1] | +18.0 [+17.0, +20.0] ✓ | -0.03 | +0.03 |
| Cov51 - U51 | +41.0 [+12.0, +57.0] ✓ | +16.3 [-2.6, +32.3] | +12.0 [-1.0, +24.0] | +0.4 [-12.1, +18.3] | +18.0 [+13.0, +24.0] ✓ | -0.03 | +0.04 |
| Conn51 - U51 | +8.3 [+1.0, +21.0] ✓ | +2.4 [-5.5, +15.9] | +8.7 [+1.0, +21.0] ✓ | +1.5 [-6.3, +15.8] | +6.0 [+1.0, +14.0] ✓ | -0.03 | +0.00 |
| Ours51 - G0c51 | +18.3 [+11.0, +23.0] ✓ | +8.9 [+3.8, +14.4] ✓ | +12.3 [+2.0, +23.0] ✓ | +6.6 [-2.7, +15.0] | +7.3 [-10.0, +21.0] | -0.03 | -0.01 |
| Cov51 - G0c51 | +29.7 [+20.0, +43.0] ✓ | +14.2 [+5.1, +26.1] ✓ | +6.3 [-4.0, +12.0] | +1.3 [-6.6, +12.2] | +7.3 [-13.0, +28.0] | -0.03 | -0.00 |
| Conn51 - G0c51 | -3.0 [-28.0, +10.0] | +0.3 [-13.4, +9.8] | +3.0 [-13.0, +13.0] | +2.3 [-8.0, +9.7] | -4.7 [-29.0, +18.0] | -0.03 | -0.04 |
| Ours51 - M51 | +61.3 [+35.0, +75.0] ✓ | +20.2 [+0.8, +31.4] ✓ | +53.7 [+37.0, +62.0] ✓ | +17.9 [+1.5, +28.1] ✓ | +19.0 [+12.0, +27.0] ✓ | -0.58 | -0.03 |
| Cov51 - M51 | +72.7 [+57.0, +90.0] ✓ | +25.5 [+12.5, +39.0] ✓ | +47.7 [+26.0, +71.0] ✓ | +12.7 [-1.3, +25.2] | +19.0 [+8.0, +34.0] ✓ | -0.58 | -0.02 |
| Conn51 - M51 | +40.0 [+24.0, +60.0] ✓ | +11.6 [-3.9, +24.5] | +44.3 [+23.0, +73.0] ✓ | +13.7 [-3.8, +32.2] | +7.0 [-2.0, +24.0] | -0.58 | -0.05 |
| Ours51 - Cov51 | -11.3 [-22.0, +3.0] | -5.3 [-11.7, +3.5] | +6.0 [-9.0, +16.0] | +5.3 [-1.0, +14.0] | +0.0 [-7.0, +4.0] | +0.00 | -0.01 |
| Conn51 - Cov51 | -32.7 [-54.0, -11.0] ✓ | -13.9 [-24.8, -0.6] ✓ | -3.3 [-9.0, +2.0] | +1.0 [-2.4, +7.0] | -12.0 [-16.0, -10.0] ✓ | +0.00 | -0.03 |
| Ours51 - Conn51 | +21.3 [+11.0, +39.0] ✓ | +8.6 [+4.1, +17.2] ✓ | +9.3 [-11.0, +25.0] | +4.2 [-8.0, +15.4] | +12.0 [+3.0, +19.0] ✓ | +0.00 | +0.02 |
| Cov51 - Conn51 | +32.7 [+11.0, +54.0] ✓ | +13.9 [+0.6, +24.8] ✓ | +3.3 [-2.0, +9.0] | -1.0 [-7.0, +2.4] | +12.0 [+10.0, +16.0] ✓ | +0.00 | +0.03 |
| Ours51 - Ours51-noDedup | +68.0 [+68.0, +68.0] ✓ | +13.4 [+13.4, +13.4] ✓ | +52.0 [+52.0, +52.0] ✓ | +9.0 [+9.0, +9.0] ✓ | +17.0 [+17.0, +17.0] ✓ | -0.03 | +0.03 |
| Cov51 - Ours51-noDedup | +65.0 [+65.0, +65.0] ✓ | +9.9 [+9.9, +9.9] ✓ | +61.0 [+61.0, +61.0] ✓ | +10.0 [+10.0, +10.0] ✓ | +13.0 [+13.0, +13.0] ✓ | -0.03 | -0.04 |
| Conn51 - Ours51-noDedup | +54.0 [+54.0, +54.0] ✓ | +9.3 [+9.3, +9.3] ✓ | +63.0 [+63.0, +63.0] ✓ | +17.0 [+17.0, +17.0] ✓ | +3.0 [+3.0, +3.0] ✓ | -0.03 | -0.03 |

Checkpoint differences along the growth curves (cells / root-reachable, mean over seeds):
- Ours51 - U51: 1000: -2.7 / -5.7; 2000: +3.0 / +1.7; 3000: +7.3 / +5.7; 4000: +13.0 / +8.7; 5000: +14.0 / +7.3; 6000: +15.3 / +9.3; 7000: +26.3 / +14.7; 8000: +29.7 / +18.0
- Cov51 - U51: 1000: +0.3 / -5.0; 2000: +4.7 / -1.0; 3000: +13.3 / +3.0; 4000: +17.7 / +1.0; 5000: +21.0 / -0.7; 6000: +24.0 / +0.3; 7000: +33.3 / +6.7; 8000: +41.0 / +12.0
- Conn51 - U51: 1000: +1.3 / -2.0; 2000: -0.7 / -1.0; 3000: -1.0 / -2.7; 4000: -0.7 / -1.7; 5000: +5.7 / +5.0; 6000: +5.3 / +6.7; 7000: +8.3 / +9.3; 8000: +8.3 / +8.7
- Ours51 - G0c51: 1000: -2.3 / -3.3; 2000: +0.0 / -1.0; 3000: +10.0 / +9.3; 4000: +19.0 / +16.3; 5000: +14.0 / +12.7; 6000: +13.3 / +11.3; 7000: +12.7 / +7.0; 8000: +18.3 / +12.3
- Cov51 - G0c51: 1000: +0.7 / -2.7; 2000: +1.7 / -3.7; 3000: +16.0 / +6.7; 4000: +23.7 / +8.7; 5000: +21.0 / +4.7; 6000: +22.0 / +2.3; 7000: +19.7 / -1.0; 8000: +29.7 / +6.3
- Conn51 - G0c51: 1000: +1.7 / +0.3; 2000: -3.7 / -3.7; 3000: +1.7 / +1.0; 4000: +5.3 / +6.0; 5000: +5.7 / +10.3; 6000: +3.3 / +8.7; 7000: -5.3 / +1.7; 8000: -3.0 / +3.0
- Ours51 - Cov51: 1000: -3.0 / -0.7; 2000: -1.7 / +2.7; 3000: -6.0 / +2.7; 4000: -4.7 / +7.7; 5000: -7.0 / +8.0; 6000: -8.7 / +9.0; 7000: -7.0 / +8.0; 8000: -11.3 / +6.0
- Conn51 - Cov51: 1000: +1.0 / +3.0; 2000: -5.3 / +0.0; 3000: -14.3 / -5.7; 4000: -18.3 / -2.7; 5000: -15.3 / +5.7; 6000: -18.7 / +6.3; 7000: -25.0 / +2.7; 8000: -32.7 / -3.3

Registered decision bars:
- near_duplicate_reduction_vs_M51: value 1.000, bar 0.500, passed True, value_including_boundary_probes 0.757
- auc_gain_vs_U51: cells_auc_rel 0.182, reached_auc_rel 0.091, bar 0.200, passed False
- auc_gain_vs_G0c51: cells_auc_rel 0.142, reached_auc_rel 0.107, bar 0.200, passed False
- object_loss_increase_pp_vs_graph_best: value -1.189, bar 5, passed True

### D.2 Per-run table (table.md)
| arm | seed | charged | cells 5 mm / 10 mm / 20 mm (reduced) | AUC 10 mm | reached cells 10 mm (frac of union 2200) | reached AUC | WCC / SCC max | bridges | macro transitions | landmark pairs reachable | exec. near-dup rate | skipped dup | unique sig / 1k | loss | wall s |
|---|---:|---:|---|---:|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| Conn51 | 0 | 8000 | 144 / 136 / 116 (135) | 69.6 | 134 (0.06) | 70.0 | 90 / 1 | 12 | 16 | 0 / 0 | 0.00 | 6 | 18.0 | 0.02 | 108 |
| Conn51 | 1 | 8000 | 120 / 111 / 95 (112) | 55.7 | 110 (0.05) | 55.8 | 88 / 1 | 9 | 14 | 0 / 2 | 0.00 | 2 | 15.0 | 0.01 | 111 |
| Conn51 | 2 | 8000 | 139 / 129 / 115 (129) | 64.3 | 126 (0.06) | 65.5 | 114 / 1 | 26 | 33 | 1 / 2 | 0.00 | 2 | 17.5 | 0.04 | 111 |
| Cov51 | 0 | 8000 | 155 / 147 / 131 (148) | 70.2 | 132 (0.06) | 63.0 | 121 / 1 | 20 | 26 | 0 / 0 | 0.00 | 4 | 19.0 | 0.01 | 108 |
| Cov51 | 1 | 8000 | 172 / 165 / 143 (166) | 80.4 | 119 (0.05) | 57.2 | 93 / 1 | 17 | 30 | 0 / 0 | 0.00 | 7 | 20.4 | 0.06 | 109 |
| Cov51 | 2 | 8000 | 177 / 162 / 149 (163) | 80.7 | 129 (0.06) | 68.0 | 77 / 2 | 24 | 43 | 0 / 0 | 0.00 | 3 | 21.4 | 0.09 | 107 |
| G0c51 | 0 | 8000 | 130 / 127 / 115 (127) | 65.2 | 121 (0.06) | 64.7 | 42 / 1 | 10 | 19 | 0 / 2 | 0.02 | 0 | 15.6 | 0.05 | 104 |
| G0c51 | 1 | 8000 | 143 / 139 / 133 (139) | 69.1 | 123 (0.06) | 63.8 | 66 / 2 | 25 | 43 | 0 / 2 | 0.02 | 0 | 17.5 | 0.11 | 105 |
| G0c51 | 2 | 8000 | 123 / 119 / 111 (118) | 54.6 | 117 (0.05) | 55.8 | 57 / 1 | 9 | 15 | 0 / 0 | 0.07 | 0 | 14.2 | 0.02 | 107 |
| GR51 | 0 | 8000 | 131 / 126 / 113 (126) | 63.0 | 123 (0.06) | 63.2 | 88 / 1 | 17 | 23 | 0 / 2 | 0.06 | 0 | 15.0 | 0.02 | 110 |
| GR51 | 1 | 8000 | 127 / 121 / 104 (121) | 61.6 | 119 (0.05) | 61.4 | 69 / 1 | 20 | 26 | 0 / 2 | 0.02 | 0 | 15.2 | 0.02 | 110 |
| GR51 | 2 | 8000 | 105 / 98 / 90 (99) | 46.5 | 91 (0.04) | 46.2 | 56 / 1 | 15 | 27 | 0 / 0 | 0.07 | 0 | 12.2 | 0.09 | 105 |
| M51 | 0 | 8000 | 85 / 76 / 62 (76) | 45.1 | 61 (0.03) | 37.8 | 22 / 1 | 9 | 18 | 0 / 0 | 0.59 | 0 | 8.4 | 0.18 | 104 |
| M51 | 1 | 8000 | 84 / 75 / 70 (77) | 41.5 | 73 (0.03) | 43.1 | 46 / 1 | 10 | 15 | 0 / 0 | 0.56 | 0 | 7.0 | 0.02 | 103 |
| M51 | 2 | 8000 | 130 / 105 / 74 (102) | 68.2 | 103 (0.05) | 69.3 | 69 / 1 | 7 | 9 | 0 / 0 | 0.59 | 0 | 13.8 | 0.04 | 105 |
| Ours51-noDedup | 0 | 4442 | 88 / 82 / 73 (81) | 60.3 | 71 (0.03) | 53.0 | 60 / 1 | 7 | 13 | 0 / 0 | 0.18 | 0 | 18.2 | 0.06 | 56 |
| Ours51 | 0 | 8000 | 164 / 150 / 129 (152) | 73.7 | 123 (0.06) | 62.0 | 103 / 1 | 18 | 30 | 0 / 0 | 0.20 | 7 | 19.6 | 0.09 | 110 |
| Ours51 | 1 | 8000 | 157 / 150 / 139 (147) | 72.8 | 135 (0.06) | 71.2 | 117 / 1 | 23 | 33 | 0 / 0 | 0.08 | 9 | 19.0 | 0.04 | 107 |
| Ours51 | 2 | 8000 | 154 / 140 / 121 (141) | 69.0 | 140 (0.06) | 70.8 | 121 / 1 | 30 | 36 | 0 / 0 | 0.14 | 5 | 20.0 | 0.01 | 111 |
| U51 | 0 | 8000 | 144 / 135 / 114 (133) | 72.8 | 133 (0.06) | 75.1 | 93 / 1 | 9 | 13 | 0 / 2 | 0.02 | 0 | 16.6 | 0.01 | 108 |
| U51 | 1 | 8000 | 115 / 108 / 87 (109) | 61.2 | 106 (0.05) | 62.1 | 63 / 1 | 8 | 13 | 0 / 2 | 0.04 | 0 | 13.5 | 0.02 | 109 |
| U51 | 2 | 8000 | 113 / 108 / 100 (108) | 48.4 | 105 (0.05) | 49.7 | 86 / 1 | 13 | 19 | 0 / 0 | 0.04 | 0 | 13.5 | 0.03 | 104 |

Tolerance sensitivity (reached cells from canonical roots): Conn51 s0: 5 mm/5° 142, 10 mm/15° 134, 20 mm/30° 114; Conn51 s1: 5 mm/5° 119, 10 mm/15° 110, 20 mm/30° 94; Conn51 s2: 5 mm/5° 134, 10 mm/15° 126, 20 mm/30° 113; Cov51 s0: 5 mm/5° 140, 10 mm/15° 132, 20 mm/30° 116; Cov51 s1: 5 mm/5° 125, 10 mm/15° 119, 20 mm/30° 98; Cov51 s2: 5 mm/5° 141, 10 mm/15° 129, 20 mm/30° 117; G0c51 s0: 5 mm/5° 124, 10 mm/15° 121, 20 mm/30° 109; G0c51 s1: 5 mm/5° 127, 10 mm/15° 123, 20 mm/30° 118; G0c51 s2: 5 mm/5° 121, 10 mm/15° 117, 20 mm/30° 109; GR51 s0: 5 mm/5° 128, 10 mm/15° 123, 20 mm/30° 110; GR51 s1: 5 mm/5° 124, 10 mm/15° 119, 20 mm/30° 102; GR51 s2: 5 mm/5° 96, 10 mm/15° 91, 20 mm/30° 83; M51 s0: 5 mm/5° 69, 10 mm/15° 61, 20 mm/30° 49; M51 s1: 5 mm/5° 82, 10 mm/15° 73, 20 mm/30° 68; M51 s2: 5 mm/5° 126, 10 mm/15° 103, 20 mm/30° 72; Ours51-noDedup s0: 5 mm/5° 77, 10 mm/15° 71, 20 mm/30° 62; Ours51 s0: 5 mm/5° 136, 10 mm/15° 123, 20 mm/30° 104; Ours51 s1: 5 mm/5° 142, 10 mm/15° 135, 20 mm/30° 124; Ours51 s2: 5 mm/5° 154, 10 mm/15° 140, 20 mm/30° 123; U51 s0: 5 mm/5° 142, 10 mm/15° 133, 20 mm/30° 112; U51 s1: 5 mm/5° 113, 10 mm/15° 106, 20 mm/30° 85; U51 s2: 5 mm/5° 110, 10 mm/15° 105, 20 mm/30° 97

Reached-only vs constructed-only coverage (10 mm cells): Conn51 s0: reached 136, constructed 0, overlap 0; Conn51 s1: reached 111, constructed 0, overlap 0; Conn51 s2: reached 129, constructed 0, overlap 0; Cov51 s0: reached 144, constructed 3, overlap 0; Cov51 s1: reached 159, constructed 6, overlap 0; Cov51 s2: reached 162, constructed 4, overlap 4; G0c51 s0: reached 127, constructed 0, overlap 0; G0c51 s1: reached 139, constructed 0, overlap 0; G0c51 s2: reached 119, constructed 0, overlap 0; GR51 s0: reached 126, constructed 0, overlap 0; GR51 s1: reached 121, constructed 0, overlap 0; GR51 s2: reached 98, constructed 0, overlap 0; M51 s0: reached 76, constructed 0, overlap 0; M51 s1: reached 75, constructed 0, overlap 0; M51 s2: reached 105, constructed 0, overlap 0; Ours51-noDedup s0: reached 82, constructed 1, overlap 1; Ours51 s0: reached 149, constructed 2, overlap 1; Ours51 s1: reached 148, constructed 2, overlap 0; Ours51 s2: reached 140, constructed 0, overlap 0; U51 s0: reached 135, constructed 0, overlap 0; U51 s1: reached 108, constructed 0, overlap 0; U51 s2: reached 108, constructed 0, overlap 0

Budget fractions: Conn51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; Conn51 s1: discovery 0.99, restore_validation 0.01, root_validation 0.00; Conn51 s2: discovery 0.99, restore_validation 0.01, root_validation 0.00; Cov51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.00; Cov51 s1: discovery 0.99, restore_validation 0.01, root_validation 0.01; Cov51 s2: discovery 0.98, restore_validation 0.01, root_validation 0.02; G0c51 s0: discovery 0.99, restore_validation 0.01, root_validation 0.00; G0c51 s1: discovery 0.99, restore_validation 0.01, root_validation 0.00; G0c51 s2: discovery 0.99, restore_validation 0.00, root_validation 0.00; GR51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; GR51 s1: discovery 0.99, restore_validation 0.01, root_validation 0.01; GR51 s2: discovery 0.99, restore_validation 0.00, root_validation 0.00; M51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; M51 s1: discovery 1.00, restore_validation 0.00, root_validation 0.00; M51 s2: discovery 0.99, restore_validation 0.00, root_validation 0.01; Ours51-noDedup s0: discovery 0.94, restore_validation 0.01, root_validation 0.01, verification 0.04; Ours51 s0: discovery 0.94, restore_validation 0.01, root_validation 0.00, verification 0.05; Ours51 s1: discovery 0.94, restore_validation 0.01, root_validation 0.01, verification 0.05; Ours51 s2: discovery 0.93, restore_validation 0.01, root_validation 0.00, verification 0.06; U51 s0: discovery 0.99, restore_validation 0.00, root_validation 0.01; U51 s1: discovery 0.99, restore_validation 0.00, root_validation 0.01; U51 s2: discovery 0.99, restore_validation 0.00, root_validation 0.00


## E. 5.1.6 Route replay and undiscovered partitions (2026-11-24 19:40)
| collector | chains attempted | completed | failures by mode | by category (completed / attempted) |
|---|---:|---:|---|---|
| Ours51 (seed 0) | 6 | 5 | diverged_pose 1 | step_contact 3 / 3, face_change 2 / 3 |
| U51 (seed 0) | 9 | 4 | diverged_pose 4, diverged_support 1 | step_contact 1 / 3, face_change 1 / 3, edge 2 / 3 |
| Cov51 (seed 0) | 10 | 6 | lost 1, safety 1, diverged_pose 1, diverged_support 1 | planar 2 / 3, step_contact 3 / 3, face_change 0 / 1, edge 1 / 3 |
| G0c51 (seed 0) | 10 | 6 | diverged_pose 2, entry_fail 2 | planar 1 / 2, step_contact 1 / 3, face_change 2 / 3, edge 2 / 2 |

Undiscovered / disconnected summary: union 69 partitions, 43 root-reachable; never-reachable 26 (24 transient, 17 contact-free); per-family face changes / losses: | family | executed (all runs) | face changes | object lost |
|---|---:|---:|---:|
| slide | 829 | 12 | 26 |
| yawarc | 432 | 17 | 13 |
| tpivot | 357 | 21 | 27 |
| poke | 318 | 7 | 8 |
| eflip5 | 301 | 57 | 26 |
| rand | 247 | 6 | 7 |
| hpivot | 146 | 6 | 1 |
| seat | 118 | 4 | 20 |
| recontact | 21 | 2 | 1 |

## F. Videos and page (2026-11-24 20:15)
Page (private, version 4 = final): https://claude.ai/artifact/X2VQRma5pXkYMzahxCr33G — 20 video files (≤ 14 MB parts) + 6 figures, 201 MB. Originals in results/phase_5_1/videos, copies with provenance in interesting_results/51 (README.md).
| file | size | length | playback |
|---|---:|---:|---|
| all_Conn51.mp4 | 24 MB | 7.1 min | 8× |
| all_Cov51.mp4 | 27 MB | 7.5 min | 8× |
| all_G0c51.mp4 | 23 MB | 6.9 min | 8× |
| all_GR51.mp4 | 22 MB | 6.8 min | 8× |
| all_M51.mp4 | 22 MB | 6.7 min | 8× |
| all_Ours51.mp4 | 28 MB | 7.6 min | 8× |
| all_U51.mp4 | 22 MB | 6.9 min | 8× |
| dupreel.mp4 | 1 MB | 0.6 min | 1.0× |
| growth_Ours51_s0.mp4 | 17 MB | 15.5 min | 1.0× |
| growth_U51_s0.mp4 | 16 MB | 15.0 min | 1.0× |
Every all-rollouts video contains every executed transition of the three confirmation seeds of one collector (registry order), with a white flash at each reset / restore; the growth videos run at 1.0× simulation speed with the common UMAP map; the duplicate reel shows three Phase 5 sibling groups flagged by the audit and six proposals skipped by the cache in Ours51 seed 0.
