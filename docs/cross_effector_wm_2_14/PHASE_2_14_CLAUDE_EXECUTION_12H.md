# Claude Execution Brief — Phase 2.14 (12 hours, autonomous)

## Mission

Run Phase 2.14 autonomously for at most 12 wall-clock hours. Build on the final Phase 2.13 evidence and answer three questions with matched experiments:

1. Does **Gg, the global-frontier graph archive**, improve play exploration beyond local continuation G0c, and does its graph/data improve MPC?
2. Is graph transfer truly useless, or does a redesigned **cold-start-only transfer** policy provide a reproducible early advantage without harming later exploration?
3. With more tools, objects, episodes, MPC trials, and training compute, do matched play–world-model–graph-planner pipelines improve closed-loop MPC?

Finish with honest results, raw records, reproducible commands, figures, videos, and a clear verdict. Negative results count. Never claim success from trends whose paired confidence intervals include zero.

## Starting evidence from Phase 2.13

- G0c, which uses uniform proposals and chooses the best of the current eight executed branch ends, improved exploration on untouched seeds: about +14% distinct nodes and +64% tool-induced settled face changes versus U at equal charged ticks.
- The useful mechanism was continuation-state selection. Graph-ranked labelled actions and own-edge retries added no reliable gain.
- G1 did not improve final coverage or rare events and was indistinguishable from shuffled transfer. It showed a small post-hoc cold-start signal: roughly +0.33 node at 10% budget, which disappeared later.
- G1 weaknesses included only 1–2 transferred candidates per decision, guaranteed slots that displaced local actions, coarse canonical alignment, a descriptor distance unrelated to success (Spearman 0.05, p=0.65), instantiation/IK loss, and a source library poor in flat-to-standing transitions.
- Phase 2.13 MPC used G1 graphs, not G0c graphs. It had only about 114 paired valid trials and no conclusive gain. G0c data and a G0c-trained world model were never tested in the matched MPC pipeline.
- The prior environment was CPU-only for PyTorch. Recheck hardware and measured throughput before freezing budgets.

Read the complete Phase 2.13 `RESULTS_213.md`, `ITERATION_213.md`, `METHOD_213.md`, `FAILURES_213.md`, `DESIGN_213.json`, and `HANDOFF_213.md` before implementation.

## Definitions

Use these names consistently:

| Name | Play policy |
|---|---|
| U | Uniform feasible proposals; choose K=8 feasible branches uniformly; continue from a random settled branch end. |
| G0 | Phase 2.13 full local graph policy: own-edge retries, graph-ranked labelled set, and local frontier continuation. |
| G0c | Phase 2.13 kept method: uniform proposal/labelled selection; choose among the current K branch ends using the local frontier value with 0.2 random exploration. |
| Ua | Random archive control: maintain the same full-state archive as Gg, but restore a uniformly sampled eligible archived snapshot. |
| Gn | Novelty-only archive control: select archived snapshots by state novelty/under-expansion without tipping or fixture terms. Run only if capacity permits after Ua. |
| Gg | **Global frontier graph**: maintain an archive of full simulator snapshots grouped by graph node; select and restore a prioritized historical snapshot, then expand K=8 uniform feasible branches. |
| Gt | Redesigned cold-start graph transfer: transfer competes with local/uniform candidates only during a frozen early budget and switches off automatically. |
| Gts | Gt with source-state assignments shuffled; matched negative control. |

`Gg` always means global frontier graph. It is not G1 and not merely the maximum-scoring node in the current eight branches.

## Experiment 1 — global frontier archive

### Gg archive representation

Store full restorable simulator snapshots, not only coarse node IDs. Every archive entry must include object pose/velocity, robot q/qd, tool/contact state, fixture state, RNG/provenance, source trajectory, charged acquisition cost, and replay pointer. Group entries by the existing graph node but retain several diverse representatives per node.

An entry is eligible only if it restores deterministically, is settled or explicitly marked transient, has a feasible action pool, and belongs to the current context. Do not teleport across different tools, objects, fixtures, or scene geometry.

Use a bounded reservoir, initially 3–5 representative snapshots per node, selected for pose diversity, feasibility, and stability. Never retain all frames in RAM.

### Global priority

Do not use a pure global argmax. Freeze a UCB/softmax priority before the primary run. A suitable initial form is:

```text
priority(x) =
    w_n / sqrt(1 + node_visits)
  + w_t * clipped_tipping_ease
  + w_f * fixture_usefulness
  + w_i * expected_successor_information_gain
  + w_u * uncertainty_bonus
  - w_e * log(1 + archive_expansions)
  - w_d * dead_end_rate
  - w_r * reset_cost
  - w_q * restore_or_quality_penalty
```

Select a node by softmax or UCB, then select a representative snapshot within it. Preserve at least 20% random archive selection or local sequential continuation. Record every term and selection probability.

The archive must penalize repeated expansion and dead ends. A rare but unproductive edge-standing state must not be selected forever.

### Fair accounting and controls

- Compare U, G0c, Ua, and Gg on identical contexts, seeds, start scenes, K, action generator, charged simulation ticks, and wall limits.
- Ua receives exactly the same snapshot storage and restore capability as Gg. This isolates intelligent archive prioritization from the power of arbitrary restoration.
- Report two costs: simulator charged ticks and archive reset count. Also provide a sensitivity analysis in which each restore is charged a declared equivalent tick cost.
- Report sequential reachability separately. Gg results support simulator archive exploration, not direct real-robot sequential execution.
- Test restoration determinism on at least 20 randomly selected entries before scaling.

### Primary exploration metrics

Pre-register these curves at 5%, 10%, 20%, 50%, and 100% budget:

- distinct graph nodes and transitions;
- discovery-curve AUC;
- tool-induced settled support-face changes;
- fixture-assisted face changes;
- flat-to-standing/edge transitions;
- standing/edge-to-face-change conversion;
- first rare event, with censoring;
- archive selection entropy, repeated expansion, dead-end rate, restore failures;
- successor diversity and new-node yield per archive expansion;
- high-force rate and RSS.

The primary Gg contrasts are Gg−G0c and Gg−Ua. Gg must beat both to claim that global frontier prioritization helps.

## Experiment 2 — cold-start graph transfer

Do not reuse G1 unchanged. Build Gt around the narrow signal Phase 2.13 actually observed.

### Cold-start window

Freeze the activation rule before results. Evaluate at least two declared windows, preferably by context budget rather than wall time:

- early: first 10% or until the destination graph contains a fixed minimum number of verified edges/nodes;
- medium: first 20%;
- transfer off after the threshold, followed by G0c or Gg local exploration.

The primary transfer claim concerns early AUC and ticks-to-coverage, not final coverage unless the benefit persists.

### Candidate competition

- Transferred actions receive no guaranteed labelled slot.
- Generate a matched candidate pool and rank each transferred candidate by predicted advantage over the best local/uniform alternative.
- Preserve a uniform floor of at least 30% of executed branches.
- Sweep transferred-candidate capacity only in a small development pilot; freeze one setting for untouched confirmation.
- Log whether a transferred candidate displaced a random/local candidate and compare their predicted and observed outcomes.

### Richer matching

Replace descriptor distance alone with a success predictor using only source and pre-action destination information:

- exact gravity/support cell and stability margin;
- continuous relative fixture geometry and clearance;
- target size, mass, inertia, friction, support polygon and COM lever arm;
- tool reachable contact patches, approach direction, lever arm, collision/IK margin and approximate realizable wrench;
- source edge outcome uncertainty and reproduction count;
- destination instantiation and IK confidence.

Train/tune this predictor only on development contexts. Freeze it before confirmation. Include a simple descriptor baseline so added complexity earns its place.

### Transfer comparisons

At minimum compare Gt against G0c and Gts with paired contexts and seeds. If Gg is kept after its pilot, also test Gg+Gt versus Gg. Report the full funnel:

```text
retrieved → matched → instantiated → IK feasible → selected → executed
→ same mode → new node → flat-to-standing → settled face change
```

Primary cold-start metrics are node/transition AUC at 5/10/20%, ticks to a fixed reachable-reference coverage, and first useful transition. Final metrics remain mandatory to expose negative transfer.

## Experiment 3 — matched play, world model, graph cache, and MPC

The main factorial comparison is:

| Pipeline | Play data | WM training data | MPC graph/history cache |
|---|---|---|---|
| U + M-U | U | U only | U graph/cache, or no graph in a declared ablation |
| G0 + M-G0 | G0 | G0 only | matching G0 graph/cache |
| G0c + M-G0c | G0c | G0c only | matching G0c graph/cache |
| Gg + M-Gg | Gg | Gg only | matching Gg archive/graph cache |

Use identical initial WM checkpoint, architecture, optimizer, update count, batch size, trajectory count or charged-tick sampling budget, and early-stopping rule. Never give a method more model updates because it collected more rare events. Save the no-fine-tune WM baseline.

For causal isolation, run these ablations on the primary held-out MPC panel:

- same frozen WM with different caches: M-none, M-G0c, M-Gg;
- same cache with different matched WMs where affordable;
- shuffled source-state cache;
- graph candidates removed but matched WM retained;
- flat-start versus already-tippable start strata;
- one-step graph candidates versus 2–4-edge graph paths.

All planners must use the same number of WM-scored candidates, rollout horizon, replanning frequency, simulator horizon, safety limits, and valid trials. Graph candidates must replace candidates, not increase scoring compute. Report candidate generation, IK, WM scoring and control time separately.

MPC success must be measured in the simulator. A predicted terminal score is not success.

## Scale and statistical requirements

Phase 2.14 must use more tool and target categories and substantially more MPC episodes than Phase 2.13.

1. Audit actual valid assets first. Target at least 6 held tools, 6 target objects and 3 fixture conditions/families, including the Phase 2.13 factors plus genuinely different geometries. Use a balanced sparse tuple design; do not attempt every Cartesian combination.
2. Separate development and untouched confirmation categories/seeds. Hold out at least one tool and one object category from every tuning decision for OOD evaluation if valid assets permit.
3. Target at least 300 valid paired MPC trials for the primary pipeline comparison, with at least 100 valid support-face/repose trials and balanced flat/tippable starts. Prefer 400–600 valid pairs if measured throughput allows.
4. Do not silently replace invalid trials. Report requested, valid, invalid and failure reasons. Generate extra frozen trials before execution to reach the valid target without choosing them by outcome.
5. Use paired bootstrap confidence intervals clustered by context and seed. For binary MPC success, also report paired discordant counts and a paired test. Report exact denominators.
6. Freeze primary outcomes and contrasts in `DESIGN_214.json` before primary runs. Any later iteration is clearly labelled development/post-hoc and requires untouched confirmation.

If 300 valid paired trials are infeasible after the measured preflight, maximize paired trials after completing the exploration and training gates, report the achieved power/interval width, and do not call an inconclusive result proof of no effect.

## Twelve-hour schedule and gates

Use `t0` when execution begins and record absolute cutoff times. Reserve the final 75 minutes for analysis, rendering, QA and reports.

| Time | Work | Gate |
|---|---|---|
| 00:00–00:40 | Read prior records; inspect hardware, disk, process limits and assets; benchmark play, archive restore, WM updates and MPC trials; write `DESIGN_214.json`. | No primary result before design freeze. |
| 00:40–02:00 | Implement/archive smoke: Gg, Ua, restoration checks, bounded storage, resume, accounting; small development contexts. | Require deterministic restore, equal tick accounting and no memory growth. |
| 02:00–04:15 | Matched play on U/G0c/Ua/Gg; run Gt/Gts cold-start panel; analyze partial curves only for health. | Freeze kept global/archive method and transfer setting using declared development rule. |
| 04:15–06:30 | Complete larger play panel; construct equal datasets; train matched WMs concurrently only if resource-safe. | Equal training updates/data budgets; save checkpoints and learning curves. |
| 06:30–10:35 | Large paired MPC evaluation, highest priority: U, G0c, Gg pipelines and causal cache/WM ablations; G0 if capacity remains. | Stop adding variants; maximize valid paired trials. |
| 10:35–12:00 | Statistics, figures, selected replays, QA, final results and handoff. | Render stop at 11:35; no unsupported claims. |

Priority under time pressure:

1. U vs G0c vs Ua vs Gg exploration with full accounting.
2. Gt vs G0c vs Gts cold-start confirmation.
3. U+M-U vs G0c+M-G0c vs Gg+M-Gg on a large paired panel.
4. G0+M-G0 and secondary ablations.
5. Extra videos and optional variants.

## Autonomous operation and resource safety

- Run autonomously after the design freeze. Do not wait for user input unless execution is impossible.
- Reuse Phase 2.13 code through isolated `v214` additions and snapshots; do not modify frozen Phase 2.13 records.
- Use atomic status files and context/seed-level checkpoints. Restart must skip verified completed work and resume without double-counting.
- Recheck cgroup memory, CUDA availability and disk. The previous slice had MemoryMax 18 GB and CPU-only PyTorch; measured current limits override this note.
- Stream snapshots and trajectories to disk; use bounded reservoirs and lazy loading. Do not keep the archive or replay frames in RAM.
- Do not run heavy simulation, WM training and rendering together unless the preflight proves safe.
- Stop gracefully before OOM. Preserve partial data and document every omitted cell.
- Use a scene wall limit that does not truncate sequential/archive chains under measured load. Count and report all wall-limit cuts.

## Required files and final deliverables

Create an isolated Phase 2.14 package and records, adapting paths to repository conventions:

```text
docs/cross_effector_wm_2_14/
  DESIGN_214.json
  METHOD_214.md
  PLAN_214.md
  RESULTS_214.md
  DECISIONS_214.md
  FAILURES_214.md
  RUN_LOG_214.md
  HANDOFF_214.md
results/phase_2_14/
  play/ archive/ transfer/ wm/ mpc/ figures/ videos/ snapshots/
scripts/v214/
src/opportunistic_play/graph214/
```

Final `RESULTS_214.md` must answer separately:

- Did global restoration help compared with local G0c?
- Did intelligent frontier priority help compared with random archive restoration Ua?
- Did redesigned transfer help during cold start, and did the gain persist?
- Did matched play data improve the WM?
- Did the matching graph cache improve MPC under the same WM?
- Did the full matched pipeline improve simulator task success?
- Which results hold on untouched tools/objects/seeds?
- What remains limited by action reachability from flat states?

Produce at least: exploration curves, archive-selection diagnostics, cold-start curves, transfer funnel, WM mode-balanced errors, MPC success with paired intervals, flat/tippable breakdown, and a small set of simulator-grounded comparison videos. Every video and figure must trace to raw records.

## Claim discipline

- `Gg > G0c` shows value from access to prioritized historical states.
- `Gg > Ua` shows value from intelligent global frontier selection beyond the restore privilege.
- `Gt > G0c` and `Gt > Gts` during the frozen cold-start window supports structured transfer.
- Cache-only MPC gains and WM-only gains are separate claims.
- A full pipeline gain requires the matched play data, trained WM, cache and simulator evaluation.
- No benefit with a narrow interval supports a negative result; a wide interval is inconclusive.
- Simulation archive restoration is not directly real-robot executable. State that limitation prominently.
