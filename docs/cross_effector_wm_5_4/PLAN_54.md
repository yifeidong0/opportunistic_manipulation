# Phase 5.4 plan — closing the on-policy world-model gap (registered before data collection)

Registered: 2026-11-25 13:05 CET. Specification: `docs/cross_effector_wm_5_4/CLAUDE_INSTRUCTIONS_54.md` (user, 2026-11-25). Code: `scripts/v54/`, `src/opportunistic_play/phase54/`. Results: `results/phase_5_4/`. Curated copies: `interesting_results/54/`. Phase 5–5.3 records are read-only. Nothing is committed unless the user asks.

## 1. Question and hypotheses

Question: can a learned world model (WM) close the gap to the privileged simulator selector when it ranks the same candidate primitives on the fixed screwdriver–box system, and which data or representation change does it?

Anchors under the Phase 5.2/5.3 fixed pool on the 8 mm step (96 confirmation roots): the best learned selector (ensemble trained on V12c data) reached 22/96 task successes, 62/96 stable face changes and 15 losses; the privileged simulator selector reached 53/96, 85/96 and 1. They are reproduction anchors only; Phase 5.4 changes the fixture, so every number is re-measured.

| id | hypothesis (falsifiable) | primary measurement | decision |
|---|---|---|---|
| H1 | Matched on-policy aggregation (DAgger with counterfactual branches) lowers prediction error and ranking regret on MPC-visited states more than the same number of extra play transitions. | on-policy terminal rotation error on face-change transitions; online regret; paired closed-loop success (development panel) | §11.3 bars below |
| H2 | Predicting the settled primitive end state (terminal head) and scoring it in MPC removes the 40-tick-window / settled-end mismatch between learned and simulator selectors. | same | same |
| H3 | Executor-matched primitive tokens let the WM score the feedback-driven edge flip, which the nominal-command contract cannot represent, and improve conditioning for all primitives. | same + Oracle-full vs Oracle-fixed | same |
| H4 | Explicit local contact geometry (patches, pivot edge, moment arm, gap, overhang) lowers error on pivots. | same | same |
| H5 | Mode-specific (mixture) outcome distributions beat a shared decoder and direct regression in ranking. | same | same |
| H6 | Calibrated risk (loss probability, epistemic penalty) removes large-motion losses without removing the useful pivots. | losses, success, fraction of filtered simulator-best candidates | same |

Promotion bar (spec §11.3): a component is kept only if it meets at least two of (i) ≥ 10 % lower on-policy terminal rotation error on face-change transitions, (ii) ≥ 20 % lower online regret, (iii) ≥ +5 pp paired closed-loop task success, without materially degrading the third and without raising the object-loss rate by more than 2 pp. Single-seed results may only eliminate a clearly failed implementation. The fixed-pool gap counts as closed when task success and face-change success are each within 5 pp of the simulator selector on the same roots and pool with paired intervals that include parity.

## 2. Fixed system (Gate 0)

- Tool YCB `043_phillips_screwdriver`, rigid frozen grasp `g0`; object `036_wood_block` (1.018 kg, extents 0.093 × 0.094 × 0.210 m, convex decomposition); start = the Phase 5 broad-side rest pose with ±2 cm / ±10° jitter.
- Fixture: slender rail 10 mm × 10 mm × 0.30 m, centre (0.09, 0.02, 0.005) m, yaw 90°, μ 0.625 (`results/phase_5_4/registry/layout54.json`, sha `c451c7de90719a46`; renders `layout54_top.png`, `layout54_oblique.png`). Table edge y = −0.22 m.
- Physics frozen in `results/phase_5_4/registry/physics54.json` (PhysX CPU 500 Hz / 10 Hz control, 15/1 solver iterations, static μ object 0.625 / table 0.6 / tool 0.65 / rail 0.625, dynamic 0.9 μ, restitution 0, no damping). No randomisation in training or evaluation.

## 3. Root sets and splits (frozen)

Root r → start state through `scene5(r)` (seeded jitter). The same root id gives the same start in every task; the goal is drawn per (task, root).

| use | roots per task | ids |
|---|---|---|
| smoke | 12 | 50–61 |
| development (all decisions; every candidate simulated → online regret, on-policy labels) | 24 | 100–123 |
| DAgger / on-policy training (never evaluated) | up to 96 | 1000–1095 |
| sealed confirmation (opened once, after the configuration is frozen) | 96 | 200–295 |

World-model data split: lineage / sibling-group split of chunks41 (validation lineages h16(root) % 5 == 0; siblings never cross splits). Sealed offline evaluation set `set54_eval`: Balanced54 seed 9 + Uniform54 seed 9 (10,000 charged ticks each), never trained on. The on-policy evaluation set is the development-panel decision states of the Base54 controller (every candidate simulated from the same snapshot), frozen after Gate 2.

## 4. Play data (Gate 1)

Equal budgets: 3 seeds × 40,000 charged ticks per collector (seeds 0–2).
- `Uniform54` — play52 U52 (uniform archive / root reset, uniform library draws) on the rail.
- `Graph54` — play53 V12c (lying-source Thompson bandit over (face, pivot family) with yield priors + Go-Explore cell archive), the 5.3 collector whose data gave the best closed-loop model; its yield priors are 8 mm-step estimates and are used unchanged (a fixed prior, not tuned on the rail).
- `Balanced54` — new: every decision is a *group* from one restored source. Group type alternates by charged-tick deficit so that flip-route groups and planar groups each receive 50 % of the charged ticks. Flip groups pick table pivot / fixture pivot / edge flip by tick deficit (each route's share of the flip half bounded to [0.2, 0.47]); a group runs the route's preparation stage when the pre-pivot condition is unmet (seat to the rail; transport to the table edge) and then the pivot stage from the reached child, with K = 3 pivot siblings: the base proposal plus two matched perturbations of contact point / direction / preload / duration (Phase 4.1 perturbation ranges). Planar groups pick yaw (cw / ccw) or translation (short 2–5 cm / long 6–12 cm) by deficit, with two matched siblings, at sources both near and away from rail / edge. Duplicate state–action signatures (play52 signature + route / stage / axis / gap / overhang) are skipped; budgeted repeats are labelled and excluded from coverage.
- `OnPolicy54` — DAgger branches (§5), separate query budget.

Gate-1 checks: each flip route yields stable face changes with measured tool contact at > 0 rate on a 5,000-tick smoke; yaw both signs and translations both lengths observed; group accounting adds to the charged total; duplicates skipped; a kill / resume test of a running collector loses no finished shard.

## 5. Models and ablations (Gates 2–5)

- `Base54`: Phase 5.2 recipe (Ens52, 5 members × 512 × 3, pose weight 2, 6,000 steps, route descriptor) trained on Balanced54; selector = 5.2 stage cost on the 40-tick window end.
- A1 DAgger: Base54 + MPC on DAgger roots → archived decision snapshots ranked by S = novelty + uncertainty + measured regret + mode-boundary proximity; from each admitted snapshot execute the WM choice, WM top-3, the simulator-best, the highest-spread candidate, one candidate per other family, one random candidate and two perturbations. Variants: selected-only, selected + random, full matched, matched subsampled to the original transition count, full count. Three rounds (D0 → WM0 → MPC0 → D1 → WM1 → MPC1 → D2 → WM2).
- A2 terminal head: settled end pose, final support face (6 classes), terminal contact mode, duration, residual speed, loss probability, conditioned on the primitive (no task labels). Variants tick40 / multi-horizon / terminal / terminal-scored-in-MPC / two-macro lookahead.
- A3 executor tokens: family, stage, contact patch, approach direction, preload, pivot axis and sign, arc angle, planned moment arm, release / termination parameters, gap, overhang. Variants nominal / primitive / hybrid / hybrid + terminal. The edge flip enters the pool only through the primitive token (it has no nominal command sequence).
- A4 local geometry: tool / object patch coordinates, support patch and pivot edge, contact normal / tangents, moment arm, rail gap, edge margin / overhang, fixed friction values. Variants global / patches / support / full.
- A5 decoders: ensemble direct regression, mode classifier + shared decoder, mode-specific mixture, x0-DiT, DiT with mode tokens.
- A6 risk: mean / mean + spread penalty / mean + calibrated loss probability / CVaR over members / displacement guard; calibration fitted on development data only.

Evaluation per variant: sealed offline set (rot10/20/40, terminal error, face-change / no-face splits, support macro-F1, loss Brier, spread–error ρ), the frozen on-policy set (terminal rotation error on face-change transitions, ranking ρ / regret / top-1 / top-3 over the same frozen candidate sets), and the development panel (3 tasks × 24 roots, online regret, success, losses).

## 6. Tasks (frozen before any evaluation)

Success thresholds: geodesic rotation error ≤ 15°; planar COM error ≤ 3 cm; both measured after 30 hold ticks with no object loss.

| task | goals | scored | success | limits (decisions / ticks) |
|---|---|---|---|---|
| Reorientation | even roots: yaw-only, ±U(30°, 90°) about z; odd roots: 90° stable support-face change (5.2 tilt rule, top away from the robot) | rotation only (position: workspace / loss safety) | rot ≤ 15° | yaw 6 / 900; face change 8 / 1,200, raised to 10 / 1,500 when a rail / edge route needs preparation |
| Reposition | planar COM displacement U(5, 15) cm in a random direction inside the workspace (≥ 4 cm margins), ≥ 10 cm from the table edge, not on the rail | position; orientation loose | pos ≤ 3 cm and rot ≤ 45° (no unintended flip) | 6 / 900 |
| Repose | odd roots: face change + yaw ±U(20°, 60°) + planar target (5.2 full-pose rule); even roots: yaw ±U(30°, 90°) + displacement U(5, 12) cm | position and orientation; orientation-first staging (position weight 0.25 until the goal support face is reached; full cost after; back to orientation mode if the face regresses) | rot ≤ 15° and pos ≤ 3 cm | face change 10 / 1,500; yaw + position 8 / 1,200 |

Cost for every selector: rotation error (deg) + 2 × position error (cm, when scored) + 180 × p(loss) + route preparation progress (5.2 rule). Pools: *fixed* = the Phase 5.3 pool (8 library draws + 3 table-pivot proposals + 2 route-stage proposals; edge flip excluded for lack of a nominal contract); *full* = fixed + edge-flip proposals at the edge pre-pivot condition + 3 post-flip refinement proposals (goal-directed yaw arc and slide) once the goal support face is reached. A learned selector is compared only with the simulator selector on the same pool.

## 7. Confirmation (Gate 7)

96 roots × 3 tasks for Base54, Full54, the strongest architecture control, random selection and the simulator selector (fixed pool), plus Full54 and the simulator selector on the full pool. Report per task and aggregate: success with exact denominators, face-change success, orientation-only / position-only success, final errors, losses, decisions / ticks, latency, route usage, paired bootstrap intervals and exact sign tests.

## 8. Schedule and stop rules (estimate, 2026-11-25 13:05)

| gate | content | estimated finish |
|---|---|---|
| 0 | cleanup (done 13:02), rail + physics registries (done), restore / resume tests | Wed 14:30 |
| 1 | collectors + smoke + 9 × 40k runs + sealed eval set | Wed 19:00 |
| 2 | Base54 + three-task MPC + development / on-policy sets + simulator ceilings | Thu 01:00 |
| 3 | DAgger, three rounds + variants | Thu 09:00 |
| 4 | A2–A6 screens | Thu 18:00 |
| 5 | Full54, leave-one-out, architecture control | Thu 23:00 |
| 6 | data-size curves | Fri 03:00 |
| 7 | sealed confirmation | Fri 10:00 |
| 8 | videos, figures, report, page | Fri 12:00 |

A direction stops when controlled evidence repeatedly shows no gain; negative results are recorded with their diagnostics. If a gate runs over, later gates are shortened in this order: data-size curve points (keep 0.25×, 1×), leave-one-out variants (keep the promoted components only), then fewer DAgger variants (keep selected-only, matched-count, full-count) — never the confirmation panel or its baselines.
