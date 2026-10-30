# Results — Phase 2: cross-effector world model (in progress)
Status: continual sequence running (positions 1–7 of 15 explored at 01:45); matched-budget arms at positions 3 and 7 running; unseen-effector
cells queued after the sequence. Tables: `RESULTS_TABLES.md` (regenerated every 30 min from `artifacts/cross-effector-wm/data/metrics.json`).
Page: https://claude.ai/artifact/DfV3DDMX9oNYkf6zgDbAf8. Method: `PLAN.md` (+ Phase 1 `../opportunistic_play/METHOD.md` for the shared machinery).

## Interim reading (measured so far)
- Per-effector coverage is reported as the bins the effector itself visited (the inherited shared archive is excluded), flips as counted in
  the run. Early positions: sugar box 16 flips / 31 % own orientation bins, apple 39 / 47 %, tomato can 8 / 33 %.
- Matched-budget arms (same pretrained snapshot, same 4 000 new ticks; own orientation bins / flips / step contact events):
  - position 3, tomato can: independent 31 % / 12 / 172 · model-guided 35 % / 11 / 124 · archive-guided 41 % / 10 / 77 · full 33 % / 8 / 53;
  - position 7, flat screwdriver: independent 51 % / 9 / 439 · model-guided 50 % / 6 / 162 · archive-guided 44 % / 5 / 116 · full 46 % / 4 / 69.
  → **No exploration-efficiency gain from transferred knowledge so far**; the archive-guided arm raises orientation coverage at position 3 but not
  at 7, and knowledge-guided arms consistently produce fewer flips and fewer step contacts than independent play (the transfer term pulls
  candidates toward previously seen outcomes, away from the fixture). Held-out 5-step error of the models updated on each arm's data: 2.4–4.8°.
- Play-proposal MPC with the shared model: 0/15 for every evaluated cell so far (positions 3 and 7, all arms), consistent with Phase 1's
  model-exploitation finding; the Phase 2 model is not yet better under contact.
- Positions 11 and 15 arms, unseen-effector zero-shot cells: not run yet (queued after the sequence).
