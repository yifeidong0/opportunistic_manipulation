# Results — Phase 2: cross-effector world model (in progress)
Status: continual sequence running (positions 1–7 of 15 explored at 01:45); matched-budget arms at positions 3 and 7 running; unseen-effector
cells queued after the sequence. Tables: `RESULTS_TABLES.md` (regenerated every 30 min from `artifacts/cross-effector-wm/data/metrics.json`).
Page: https://claude.ai/artifact/DfV3DDMX9oNYkf6zgDbAf8. Method: `PLAN.md` (+ Phase 1 `../opportunistic_play/METHOD.md` for the shared machinery).

## Interim reading (measured so far)
- Per-effector coverage is reported as the bins the effector itself visited (the inherited shared archive is excluded), flips as counted in
  the run. Early positions: sugar box 16 flips / 31 % own orientation bins, apple 39 / 47 %, tomato can 8 / 33 %.
- Position 3 (tomato can) matched-budget arms, same pretrained snapshot: full (archive + model) 33 % / 8 flips, model-guided 35 % / 11,
  independent 31 % / 12 → **no exploration gain from transferred knowledge at this position**; archive-guided pending.
- Everything else: not run yet.
