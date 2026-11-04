# Phase 2.10 plan

Updated 2026-11-03 17:15 CET. Instruction: `PHASE_2_10_CLAUDE.md`. Run 16:54 → deadline 2026-11-04 10:54 CET.

## Audit findings that shape the plan

- **Headroom is in ranking, not in proposals, on the legacy task.** Privileged simulator ranking of the same proposals reaches 602/720 (83.6 %) on the test objects against 489/720 for the frozen 2.9 controller; in the marginal tipping band learned ranking picks a working contact 28 % of the time against 69 % for the simulator.
- **Model improvements did not reach the controller in 2.9.** Lower tip error (53 → 45 deg at 30 ticks) lost in closed loop every time. Phase 2.10 therefore judges every model by a *decision* metric (top-1 reach / regret on frozen candidate sets from the planner's own distribution) before any closed-loop run, and keeps the old models when the gate fails.
- **Existing parts reused, not rebuilt:** `GeomWM` (`models/wm28.py`) already takes a fixture *set* (masked, any count, with yaw) and has an `events` auxiliary head (per-pair contact modes); `MPC28/29` has a position-goal hook (`p_goal`, 600 deg/m); `play29.py` labels several proposals per decision from a saved state; `eval28.run_cell` is the trial loop.
- **Missing for 2.10:** masked goals (reposition, repose), a stability gate, tool split 10/4, fixture configurations as frozen recipes with OOD bins, fixture-sweep feasibility of the contact legs (only pre-contact pose and free travel are checked now), WM-ensemble disagreement and effect/transition novelty in play, continuous refinement.
- **Compute:** 20 threads (16 usable by the guard slice), 18 GB job memory, one 8 GB GPU (one training at a time; a full GPU kills simulator start-up). A legacy evaluation trial costs about 36 s of one CPU thread: ~1,500 trials per hour on the machine.

## Benchmark (freeze before any experiment)

- Tools: 10 training = the 8 benchmark tools + 2 tools of the Phase 2.9 round `g`; 4 held-out tools that appear in no play data used by any 2.10 model. `SPLITS_210.json`.
- Targets: Phase 2.8/2.9 split v3 unchanged, 21 training, 15 test; 3 development objects.
- Fixtures: recipes (object-normalised layout parameters) — 600 training (300 single, 300 double), 100 in-domain validation (new seeds, training ranges), 200 OOD (100 single, 100 double) drawn only from the reserved bins of Phase 2.9 (all fixtures turned 35-45 deg; walls above 1.3 H, steps above 0.6 H), which no play round ever produced. Zero-fixture control as its own stratum.
- Goals, one masked spec `(p*, R*, mask_p, mask_R)`: reorientation (yaw 90, yaw 180, flip to another stable pose, in thirds), reposition (COM moved 10-18 cm), repose (both). Success: orientation ≤ 30 deg and/or planar COM ≤ 5 cm, object supported and at rest (|v| < 2 cm/s, |w| < 0.3 rad/s) for 3 consecutive ticks after the first robot contact, within 300 ticks. 3 cm and 15 deg secondary.
- Official matrix: target {train, test} × tool {train, test} × fixture {none, in-domain, OOD} × family {3} = 36 cells × 40 trials. ID aggregate = training target, training tool, fixture none or in-domain; OOD aggregate = every cell with at least one held-out axis; triple OOD reported separately.
- Development panel: training targets at reserve starts and the 3 development objects, training tools, validation fixtures. Never test objects, test tools or OOD recipes before the freeze.
- Legacy Panel A (720 test + 1008 training trials) re-run with the frozen 2.10 controller for the comparison with 2.8/2.9.

## Work order and gates

1. (→ 19:45) Splits, recipes, goals, manifests, `eval210`, tests, smoke runs of the old controller on all three families. Gate: valid starts and goals, no leakage (tests).
2. (19:45 →) Play arms for RQ2 on the adaptation tool (a training tool withheld from the base world model): A uniform, B ensemble disagreement, C + effect/transition novelty, D + contact-effect transfer library; equal tick budgets; then fine-tunes at 0 / small / medium / full budget. Runs on CPU in the background.
3. Planner 2.10: masked goal score in both model paths, goal-agnostic translation + rotation proposals (force/torque alignment with the required twist), fixture-sweep feasibility on the whole tool path, bounded CEM refinement. Gate: paired development-panel gain over the 2.9 controller with the goal interface, ≥ 150 paired trials per comparison.
4. Shadow decision suite: frozen candidate sets from development states labelled by simulation (offline only): coverage vs top-1 reach vs regret for each model. Gate for any new model.
5. World models (GPU, one at a time): continuous vs event-auxiliary (support transition, pivot, slide, impact, settle, no contact) on identical data from the same warm start. Gate: tolerance-normalised combined error (rot / 30 deg + pos / 5 cm, with neither part rising > 10 %) at 30 ticks, overall and on tipped rollouts, then decision regret, then closed loop (DECISIONS 15).
6. (by ~05:00) Freeze `FROZEN_210.json`; official matrix for ours and the 2.9 baseline, legacy Panel A for ours.
7. (09:24 →) Final tables, 2×3 videos, page, reports, handoff.

If compute runs short: (1) locked benchmark + videos, (2) proposal/feasibility, (3) one matched exploration comparison, (4) event-WM comparison.

## Outcome against the plan (2026-11-04 08:00)

| Step | Planned | Done |
|---|---|---|
| 1 Benchmark | splits, recipes, goals, manifests, tests by 19:45 | done 17:15 (one validity-rule fix at 18:12, before any official run) |
| 2 Play arms (RQ2) | A-D, matched budgets, fine-tunes 0-165k | done; no strategy beat uniform play; no closed-loop effect |
| 3 Planner 2.10 | masked goal, twist proposals, sweep, CEM | done; planner change helps repose; CEM, 48 proposals no gain |
| 4 Shadow suite | coverage vs ranking | done; coverage limits; learned ranking within about one trial of simulator ranking |
| 5 World models (RQ3) | continuous vs event heads | done; event heads no gain; more data + 2× tip weight best offline (c5w) |
| 6 Freeze and official | by about 05:00 | frozen 01:54; official 2 × 1,440 and legacy 1,728 done 05:02 |
| 7 Report, videos, page | from 09:24 | report from 05:20; mosaics, 2x3, pairs, planner, WM, play, fixture and ablation reels published by 07:50 |
| Post hoc | not planned | no-fixture pairs (RQ5), second seed, 400 ticks, improvement round, iterative official run of hold |
