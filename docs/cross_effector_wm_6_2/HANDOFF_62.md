# Phase 6.2 handoff

**Updated 2026-11-30 21:22 CET (laptop).** Plan: EXECUTION_62.md. Decisions: DECISIONS_62.md (E1-E12). Smoke tests: RUN_LOG_62.md.

## Current state
- **Phase 6.2 = evaluation of H1-H3 for the bold rows of paper Tables I-IV.** Plan and code for the first priority, Table III (coverage-driven
  play vs our counterfactual play at equal simulation budget), are written and smoke-tested. **No large collection, training or comparison
  has been started; they wait for the user's go.**
- Coverage-driven play (scripts/v62/cov62.py via collect62.py): last smoke (043g0_T01, 4 roots, 10 skills each) gave 29 transitions in
  129 s, no object lost, 40.3 simulated steps per transition; the budget matching, sharding (--min-ok 1) and coverage figures run end to end
  on smoke data.
- Frozen test set docs/cross_effector_wm_6_2/TEST62.json (5 splits x 96 candidate trials, first 72 valid scored per split).
- Phase 6.1 collection of the nine new objects keeps running (laptop at 21:18: 18 workers, layer 400, smallest cell 364, 264 701
  transitions in total). Its watchdog, hourly git sync and HANDOFF_61.md are unchanged.
- Smoke outputs: results/phase_6_2/cov_smoke, cov_smoke5, cov_smoke6, smoke_orch, subsets/{cov,ours}_smoke.json (not results; may be deleted).
  results/phase_6_2/cov (the real data root) does not exist yet.

## Open decisions (user)
1. Scale of coverage play: A (1 206 cells x 500), **B (266 cells = 14 tools x 19 objects, grasp g0, x 500; recommended)**, C (1 206 x 100).
2. When it may take CPU from the new-object collection (both machines are full).
3. Planning horizon: all numbers so far use H = 1 (one-skill receding horizon with staged cost); the paper states H = 4 as default.
   Either the paper says H = 1 for the initial results or multi-skill chaining is implemented first.
4. Seeds for Table I (1 planned; the caption says 3).

## Launch (on the user's go; option B; details EXECUTION_62.md §2.6)
```bash
python3 -c "import json;C=json.load(open('docs/cross_effector_wm_6_1/CELLS_61.json'))['cells'];print(json.dumps(sorted(k for k,v in C.items() if v['grasp'].endswith(':g61_0'))))" > docs/cross_effector_wm_6_2/CELLS_COV_B.json
mkdir -p results/phase_6_2/cov && echo '{"workers": 18, "roots_per_job": 4, "sources": {"teacher": 1.0}}' > results/phase_6_2/cov/control.json
bash scripts/guard/launch.sh p62c_orch 2G --env opman -- env P62_CELLS=docs/cross_effector_wm_6_2/CELLS_COV_B.json P62_MAX_LAYER=500 P62_ROOT_BASE=70000 python scripts/v62/collect62.py
```
Workstation: the same with `P62_ROOT_BASE=90000`. **Resume after a crash or power loss = run the same launch command**: the orchestrator
recounts transitions from disk (results/phase_6_2/cov/data), and coverage counts are re-summed from the per-root files in
results/phase_6_2/cov/counts; a killed job loses only its unfinished root. Pause: `touch results/phase_6_2/cov/.pause`.

## Next steps
1. On go: launch Table III collection (above); then budget62 match at L = 100, 200, 300, 500; shard62 both sets; train62 (workstation GPU);
   offline metrics and TEST62 planning for the L = 500 pair; cov2d62 figures.
2. Code still to write (no large runs): score62 (TEST62 scoring), rank62 (Table II rank correlation and regret), curate62 (final curated
   training set), fm62 (Grounded-in-Contact-style flow matching), dp62 (Diffusion Policy), sel62 (Table IV selection).
