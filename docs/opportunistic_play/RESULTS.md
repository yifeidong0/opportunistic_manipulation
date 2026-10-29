# Results — Opportunistic Manipulation feasibility study (simulation)

Status: **runs in progress** (this file is rewritten when the queues finish; the tables below are regenerated from
`artifacts/opportunistic-play/data/metrics.json` by `python -m opportunistic_play.reporting.results_md`).

## 1. Executive summary
(filled from the measured cells; see §3–§5)

## 2. Reproducibility
- Branch `play_wm`, code `src/opportunistic_play/` (commit recorded in `metrics.json: git_commit` and in every dataset's `index.json: manifest`).
- Environment: conda `opman`, Python 3.11, SAPIEN 3.0.3, ManiSkill 3.0.1, PhysX CPU, torch 2.14.1 (CPU). Workstation: 20 threads, 31 GB RAM,
  all jobs under `scripts/guard` (systemd `bdex.slice`, per-job 3–6 GB caps).
- Simulation: 500 Hz physics, 10 Hz control, solver 15/1 iterations; cube edge 0.057 m, mass 0.100 kg, μ 0.6 (table 0.6); step 160 × 60 × 15 mm.
  Action bounds 0.03 m / 0.15 rad per tick; arm realizes ≈ 60 % per tick (measured).
- Seeds: play seed 0 per condition (episode seeds drawn from it); WM training seed 0 with an episode-id hash split (20 % validation);
  evaluation: 10 declared starts × 3 goal classes (`planning/evaluation.py: EVAL_STARTS`, `goal_set(seed=1234)`), simulator reset seeds 1000 + trial.
- Budgets: Stage 1/2 10 000 play ticks per condition, Stage 3 6 000; WM 3 000 Adam steps, batch 512 × 5 members, 5-step unroll;
  CEM 128 candidates × 4 iterations × horizon 15, execute 2, 150 actions per trial.
- Commands: `docs/opportunistic_play/RUN_LOG.md`; job files `jobs/oplay_{collect,wm,eval,tr}.txt`.
- Paths: datasets `results/oplay/<stage>/ds_<effector>_<fixture>[_teacher]/` (NPZ per episode, `index.json`, `archive.json`, `video/`);
  models `results/oplay/<stage>/wm_*/ensemble.pt` (+ `metrics.json` with held-out errors); evaluations `results/oplay/<stage>/eval_*/eval.json`
  (+ `video/`, `candidate_traces.json`); transfer `results/oplay/tr/<arm>_n<budget>_s<seed>/{ds,wm,eval}`; site media `artifacts/opportunistic-play/assets`.

## 3. Matrix of measured results
@include RESULTS_TABLES.md

## 4. Transfer learning curve (jaw → apple)
(see table "Transfer" above and `assets/figures/transfer.png`)

## 5. Teacher recommendation
(filled after A2)

## 6. Failure analysis and credibility threats
(filled; see also FAILURES.md)

## 7. Go / no-go
(filled)
