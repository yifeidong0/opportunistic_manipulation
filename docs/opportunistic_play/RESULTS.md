# Results — Opportunistic Manipulation feasibility study (simulation)

Status: **runs in progress** — v2 play collections done (2026-10-29 20:40), world models training, evaluations and transfer queued.
Tables are regenerated from `artifacts/opportunistic-play/data/metrics.json` by `python -m opportunistic_play.reporting.results_md`
(`RESULTS_TABLES.md`). Page: https://claude.ai/artifact/RuLBMdA5pAvrGJ2vEiGUCg.

## 1. Executive summary (interim)
- **Play (v2 objective: object-pose + configuration coverage, press-and-drag, persistent intentions)**: with 10 000 ticks the jaw flipped
  the cube 93 times, visited 82 % of the 144 flat orientation bins and all 24 resting states, with robot contact in 27 % of ticks; apple 56
  flips / 72 %; box 14 flips / 58 % (its wide end face overhangs the cube and mostly slides). The v1 objective (contact bins only) produced 0
  flips in 10 000 ticks per condition; the TCP random walk 0 flips, 0 % contact.
- **Step scenes (6 000 ticks)**: cube–step contact in 5–7 % of ticks, in 12–13 of ~32 episodes per effector, 182–204 contact events;
  87 (jaw) / 83 (apple) / 37 (box) tilted or raised pose bins vs 19 or fewer rotation bins in flat scenes; 4–5 flips per condition occurred
  within 1 s of step contact (the rest on the table). Clips: `results/oplay/progress/step_interactions_play.mp4`, flips: `flips_play.mp4`.
- **World models (held-out, open-loop)**: jaw 3.3° at 5 ticks / 12.9° at 15 vs persistence 5.1° / 15.4°; shared 3-effector model 2.6° / 8.8°
  vs 3.7° / 11.2°; apple 3.5° / 12.7° vs 4.6° / 13.2°; box 1.1° vs 0.9° (not better: the box rarely moves the cube). The first (v1) models were
  not better than persistence; the motion gate and the richer v2 data changed that.
- **MPC (first cells, in progress)**: no-model controls (random candidates, static, persistence-model CEM) 0/30 each. Learned-model CEM reaches
  and touches the cube but rarely reorients it (first 11 jaw trials: best errors mostly at the start value, two at 71–81°; zero-shot jaw-model
  on the apple 1/12 so far). **Oracle-simulator MPC diagnostic** (real physics as the model, 16 candidates × 2 iterations, 3 trials × 40
  actions): yaw-90 90→ 90°, yaw-180 180 → 33°, flip-90 90 → 13° (success) — the proposal families and the search CAN reach the goals when
  prediction is exact, so the failure is in the learned model (failure class 3/5 of the spec: inaccurate / exploited model), not in
  reachability or search. Full oracle cell (15 trials × 100 actions) queued.
- **Transfer, teacher decision**: queued / running.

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
