# Handoff — contact redistribution (branch `contact-redistribution`), 2026-10-24 21:30 CEST

This note replaces the 2026-10-24 13:30 handoff. All queued runs are finished; nothing is running. Chinese summary of every
result: `RESULTS_ZH.md`. Method: `METHOD.md`. Results page: `scripts/contact_redistribution/build_page.py` →
`results/contact_redistribution/page/index.html` → https://claude.ai/artifact/RudUPfmNgajjzfmUYr7F18 (version 20).
Republish from that file path; new clips go in the `files` map as `media/<name>` → `results/contact_redistribution/page/media/<name>`.

## What happened on the PC (2026-10-24 afternoon/evening)
- The cluster is not reachable non-interactively (key needs a passphrase), so the whole cluster queue was rerun on the
  RTX 3080 with `--backend cuda` through `scripts/guard/queue.py` (`jobs/cr_plans_v2.txt`, 13 runs, 7–30 min each),
  then three spatula variants (`jobs/cr_tools_v2.txt`). Results are force-added under `results/contact_redistribution/plans/`.
  v1 replay clips were moved into `plans_gpu_workstation/<run>/videos/` (they had been left behind by the archive move).
- New planner option `--dist-max` (upper bound of the per-phase push distance, default 0.16 m, recorded in `budget`).
- Page reorganised (version 4 onwards): method as a five-step table with formulas folded away, secondary tables and
  charts in `<details>`, shorter run headings; the section 5 assessment text is rewritten for the budget-matched results.

## Results (held-out success, 32 starts; full table in RESULTS_ZH.md §3–6 and on the page)
- 90° jaw: c01 functional 0.81 / goal-only 0.88 (v1: 0.78 / 0.88, so the tool fix did not change the jaw path);
  c02 functional 0.31 (wall graph, fail 0.50) / goal-only 0.06 (v1: 0.62 / 0.22 → the wall plan is seed-sensitive).
- Budget-matched goal-only (12 iterations): c01 0.16, c02 0.41 (finds the wall on its own, beats functional).
  On c01 the extra iterations found a lower single-start cost (0.092 vs 0.173) that generalises worse: **CEM scores every
  plan on one start**, so a longer search overfits. This is the first thing to fix (below).
- No wall: c01 0.94 / 0.81, c02 0.31 / 0.59. The wall is not necessary for c02; it adds a graph the planner likes and fails more with.
- Tools (c01): spoon functional 0.31 (wall graph) / goal-only 0.00; knife 0.00 / 0.47 (table only, wall prior misleads);
  spatula 0.00 on both cuboids. Spatula variants K=3 (0.06/0.03, fail > 0.4), push ≤ 8 cm (0.00, stops rotating),
  both (0.00): the spatula failure is the push *direction* in the wall phase (slides ~8 cm along the wall while reaching 0° yaw).
- 180° (K=3, 180° synthetic teachers): 0.00 for both methods on both cuboids; functional table graph reaches 62–65 % of the
  rotation, goal-only 53–56 %, wall graph worst. The complexity axis cannot separate the methods at this budget.
- Real-video teachers: c01 functional 0.47 (only the wall graph was a candidate because the video implied `maintain_pivot`),
  trajectory-only 0.84; c02 0.00 / 0.19. Without forces the function sets are weak or misleading; the yaw profile is what transfers.
- Current honest verdict: on this task family the demonstration's contribution is compute, not information; the reportable
  contribution is the planner + physics verification. Written as such on the page (§5) and in RESULTS_ZH §8.

## Next steps (priority order)
1. **Multi-start scoring in CEM** (`planner.py: CEMPlanner.optimize`): roll out each candidate (or at least the 8 elites and the
   incumbent) on 3–4 starts and use the mean cost; keep the budget comparable by reducing pop or iterations. Re-run c01/c02 jaw
   goal-only 6 vs 12 iterations first: the 0.88 → 0.16 drop on c01 must disappear before any other comparison means anything.
2. **Spatula drift**: add a penalty on displacement tangential to the wall during a wall-contact phase (or bind the push direction
   of a phase whose graph assigns `resist_translation` to the wall to the wall normal). Check with `trace_plan.py` on
   `plans/cuboid_01_tool-033_spatula_wall` before and after.
3. Only after 1 and 2: re-run the 180° tasks with K=3 and the no-wall/goal2x controls. If functional still does not beat
   goal-only at matched budget on 180°, drop the research claim about demonstrations and report the planner.
4. Harder tasks that would motivate the pipeline (not implemented): stand a flat object on its side, retrieve from a corner,
   tall object that tips unless the resisting contact is low (details in the page §5 and the 13:30 handoff).
5. PPO stays off until the planner has a margin (PLAN §9.5).

## Running jobs
Always through `scripts/guard/launch.sh` or `scripts/guard/queue.py` (CLAUDE.md). GPU env is `bball`; aggregation/page use
`opman`. `bash scripts/contact_redistribution/refresh_page.sh` traces new runs (CPU, ~1 min each), aggregates and rebuilds.
The resume logic reuses any existing `<method>_<graph>.json`; delete it to recompute.
