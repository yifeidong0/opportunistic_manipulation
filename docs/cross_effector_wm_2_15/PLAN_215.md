# Phase 2.15 plan — environment-constraint tipping primitive, from-scratch pipeline on the Phase 2.10b official benchmark

Written 2026-11-07 06:42 CET (t0 ≈ 06:15 CET, budget 12 h → wrap-up ≈ 18:15 CET). User request (2026-11-07 06:15): a primitive that pushes the object's side into a step or wall so that the constraint turns it, push depth controlling the angle, and a sampling / planning bias toward tool + environment reorientation; smoke test first; then the planning-side improvements that worked (V pre-rank, hold, graph cache) integrated with play data collected and a world model trained **from scratch** (no fine-tune, no frozen controller), evaluated on the largest benchmark (Phase 2.10b official matrix: 1,080 trials, 20 tools, 36 objects, fixture / no-fixture); videos.

## Hypotheses
- **H1 (primitive):** with the wedge family in the proposal mixture, goal-free play produces more tool-induced settled face changes, in particular from flat rest states, than the same play without it (paired, same scenes).
- **H2 (benchmark):** the from-scratch pipeline (wedge-biased Gv play → world model trained from scratch → V reachability model → planner with V pre-rank, hold, graph cache and a wedge quota for support-face goals) raises success on the face strata of the official matrix over the best previous controller (r1_m3h, 64.9 % overall; face reorientation 30.7 %, face repose 9.2 %), and overall success with it. Target stated by the user: 80 %; expectation stated now: the face strata are where any gain must come from.
- **Reachability check:** a from-scratch world model trained on ≈ 2 M ticks must match the previous models on held-out error (c5w-family ≈ 1.0 combined error at 30 ticks); if it does not, the planner comparison is confounded and is reported as such.

## Schedule (CET)
| window | work |
|---|---|
| 06:15–07:30 | wedge family (done: `play/wedge215.py`, opt-in in generator / planner / play); smoke U vs Uw on step, turned wall, straight wall; GPU trainer timing (0.24 s / step from scratch) |
| 07:30–08:00 | DESIGN_215.json freeze: play design on the 2.10b training factors; controller spec |
| 08:00–10:30 | play wave 1 (G0c + wedge, seed 1) and wave 2 (Gv + wedge, seed 2, sources = wave 1) — 15 training tools × 4 objects each, fixtures none / wall / step / turned wall cycled, 16k ticks |
| 10:30–11:45 | world model from scratch (GPU, 6,000 steps), V data + V model, graph cache; held-out WM check on the 2.14 OOD rollouts |
| 11:45–15:30 | official matrix (1,080 trials) with the new controller; face-strata ablation without the wedge quota if time |
| 15:30–18:15 | statistics vs c10b_m0 / ours210 / r1_m3h on the same trials, videos (wedge tips in play, MPC pairs vs r1_m3h, WM vs simulator), page, handoff |

## Not in scope
Retraining the primitive outcome model (pom/p, Phase 2.8c) — reused as is and declared; real-robot execution; new primitives beyond the wedge family.
