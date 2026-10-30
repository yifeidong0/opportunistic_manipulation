# Results — Phase 2: cross-effector world model with knowledge-guided play
Status (2026-10-30 04:10): **Phase 2 complete** — sequence of 15 effectors, matched-budget arms at positions 3/7/11/15, five unseen-effector
zero-shot cells and two in-domain reference cells. Tables: `RESULTS_TABLES.md` (regenerated every 30 min). Page: https://claude.ai/artifact/DfV3DDMX9oNYkf6zgDbAf8.
Method: `PLAN.md`; shared machinery in `../opportunistic_play/METHOD.md`. All numbers are measured; nothing is estimated.

## 1. Executive summary
- **Primary claim not supported.** Knowledge-guided play (transfer-coverage term from the shared archive + shared-model uncertainty) does
  **not** explore a new effector more efficiently than independent play from the *same* pretrained model at matched 4 000-tick budgets. At all
  four controlled positions the independent arm reaches equal or higher own orientation-bin coverage, more flips and far more fixture
  (step) contacts: can 31 % / 12 flips / 172 step events (independent) vs 33 % / 8 / 53 (full); screwdriver 51 / 9 / 439 vs 46 / 4 / 69;
  marker 58 / 57 / 295 vs 58 / 63 / 114; fork 43 / 14 / 240 vs 32 / 3 / 49. The archive-guided arm raised orientation coverage once (can,
  41 %) and lowered it elsewhere. Mechanism (measured): the transfer term rewards outcomes other effectors already produced, which pulls
  candidates toward table-top flips and away from the step, and persistence of intentions on borrowed targets wastes ticks when the new
  geometry cannot reproduce them.
- **One shared contact-conditioned model across 15 effectors trains and stays stable** (59 171 transitions; held-out 1/5/10/15-step rotation
  error 0.7 / 3.2 / 6.0 / 8.6° on the last effector's data vs persistence 3.1 / 7.2° at 5 / 15): it beats the no-motion baseline at longer
  horizons but only marginally at 5 steps. Per-arm models updated on each arm's own data: 2.4–6.8° at 5 steps.
- **Downstream MPC remains the bottleneck**, as in Phase 1: play-proposal MPC with the shared model succeeds in 1/60 full-arm trials and
  0/15 in every other evaluated arm (model exploitation under contact; the Phase 1 oracle showed the proposals suffice).
- **Effector geometry dominates what play discovers**: round objects flip the cube most (apple 39, orange 36, tennis ball 32, marker 63 flips
  per 4 000 ticks), elongated tools least (spoon 2, wrench 3, fork 3) although they touch the cube in ~50 % of ticks; the knowledge terms
  do not close that gap.
- **Zero-shot generalization of the shared model to unseen effectors: positive for prediction, not for control.** On test-only play data of
  effectors never seen in training, the model's 5- / 15-step rotation error vs the no-motion baseline: gelatin box (unseen instance of a
  familiar family) 4.0 / 12.8° vs 6.0 / 18.3°; racquetball (familiar) 3.3 / 11.7° vs 6.0 / 18.0°; tuna can (novel shape) 3.8 / 10.9° vs
  5.9 / 15.8° — clear gains, comparable to the in-domain reference on held-out play of training effectors (sugar box 3.9 / 12.5° vs 4.3 /
  11.7°, apple 5.7 / 15.7° vs 7.4 / 18.3°). For the two elongated unseen tools the model is worse than persistence (phillips screwdriver
  3.7 / 12.0° vs 3.3 / 9.4°; scissors 2.4 / 6.4° vs 1.6 / 3.7°): with those tools the cube barely moves, so predicting motion where
  there is none costs accuracy. Zero-shot play-proposal MPC: tuna can 1/15, racquetball 1/15, others 0/15 (same ceiling as in-domain).

## 2. What was run
Sequence (fixed before the run, `configs/oplay/effector_split.json`): sugar box, apple, tomato can, spoon, foam brick, orange, flat
screwdriver, cups, pudding box, tennis ball, marker, wrench, potted-meat can, peach, fork; 4 000 goal-free ticks each on the fixed-step
scene; shared archive merged after each; shared model (cond_mode = local + global contact geometry, 5 members) updated incrementally with
balanced replay (1 500 steps). Arms at positions 3/7/11/15 from the snapshot before that effector: independent (fresh archive, snapshot
model as init only for training), model-guided (snapshot model in play), archive-guided (snapshot archive in play), full (sequence run).
Evaluation: play-proposal MPC, 5 starts × 3 goal classes, 120 actions. OOD: five unseen effectors (3 familiar families, 2 novel shapes):
independent test-only play (1 000 ticks), zero-shot held-out prediction, zero-shot MPC.

## 3. Credibility notes
One play seed, one training seed; 15 trials per MPC cell; own-coverage metrics exclude inherited archive bins (the first page version
showed inflated numbers for ~1 h, corrected); the validation split of each incremental update is drawn from the newest effector's
episodes only, so the "shared model" held-out error is reported on that effector (not pooled over all); the per-arm held-out errors are
on each arm's own data. Hull-based mounts and convex collision for all effectors.

## 4. Go / no-go for this direction
No-go for "transfer coverage as an exploration reward" in its present form; go for the shared contact-conditioned model as infrastructure
(it trains across 15 geometries without collapse). The single highest-value next experiment is on the model, not on exploration: a
model that is reliable under contact (longer unroll training, more data per effector, or a learned contact-mode-aware residual) evaluated
with the oracle upper bound as the yardstick; only then can exploration efficiency be read from downstream success.
