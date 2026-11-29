# Phase 5.6 method: the C_all controller and what Phase 5.6 changes

Updated: 2026-11-27 00:10 CET. Facts from the code audit of scripts/v55/mpc55x.py (and its copies) and from trial records; line references are to mpc55x.py unless stated. Plan: PLAN_56.md.

## Benchmark (unchanged in Phase 5.6)

- Scene: one wooden block (1.02 kg) on a tabletop with one 10 mm rail fixture; a parallel-jaw gripper holds a screwdriver with a frozen grasp (`g0`). Collision of the block by convex decomposition; ManiSkill / PhysX simulation; Phase 5.5 physical coefficients.
- Tasks (Phase 5.4 goal generators): reorientation (yaw on the same face, or tilt to another face), reposition (centre-of-mass target, orientation loose to 45°), repose (full pose; half of the Dev55 goals need a face change).
- Success (after a 30-tick hold): rotation ≤ 15°, position ≤ 3 cm (reposition rotation ≤ 45°). Loss: the block leaves the table region (dz > 12 cm or |xy| > 0.6 m). Early stop before proposing when rotation ≤ 8° (45° for reposition) and position ≤ 1.5 cm.
- Limits: decisions and a tick cap per goal kind (LIMITS54): yaw 6 / 900, tilt 8 / 1 200, tilt with preparation 10 / 1 500, position 6 / 900, full pose with face change 10 / 1 500, full pose on the same face 8 / 1 200. The 24-decision protocol (`--max-decisions 24`) replaces only the decision count. Ticks charged = executed simulation steps; simulated (counterfactual) time is not charged.

## Controller (the C_all arm)

At each decision the planner:
1. Measures the block pose, support face and support geometry (distance to the rail, overhang beyond the table edge), and picks a route when a face change is needed: fixture, edge or table (mpc52 route rule).
2. Proposes candidate primitives (`make_pool`, full pool): 8 library draws (slide, poke, yaw arc, seat, fixture pivot, table pivot, by geometry-dependent weights), 3 table pivots, 2 route-family candidates, 2 edge flips while a face change is needed; after the face is correct, 2 goal-directed yaw arcs (|yaw error| > 10°) and 2 goal-directed slides (distance > 2 cm). At most 15 candidates; `--k` has no effect.
3. Prepares each candidate (`prepare`: geometric admissibility of the contact plan). Candidates whose preparation fails are invalid.
4. Predicts each valid candidate's settled outcome with the learned model and scores it: expected stage cost over the predicted landing faces, J = Σ_f p_f · stage_cost(face-f pose) + 180 · p_lost. Stage cost: rotation error (yaw / tilt goals); 2 · position (cm) + max(rotation − 45°, 0) (reposition); rotation + w · position with w = 0.5 / cm before the goal face is reached and 2 / cm after (repose); plus a preparation-progress term on prep candidates.
5. Executes the lowest-cost candidate from the restored decision snapshot (canonical execution) and measures the result.

The learned model (C_all; results/phase_5_5b/models/ctl/C_all): planning-consistent inputs, ensemble of 3 MLPs with a landing-face head (6 faces), a per-face settled pose (centre of mass and rotation) and a loss probability; trained on all 90 206 recorded candidates (10 671 face changes, 25 105 refinements, 54 430 other; 3 789 lost, all in "other") with 25 % face-change batches, 6 000 steps. The adapter returns the ensemble-mean face probabilities and per-face poses; member disagreement is not exposed (spread = 0), so the existing spread / CVaR risk switches do nothing.

Privileged references: `--arm sim` simulates every valid candidate from the snapshot and ranks the settled outcomes with the stage cost (or the hinge cost with `--sel-cost hinge`; candidates failing at entry are excluded); `--arm sim2` keeps the 3 best first actions and adds a second simulated step (value = min over one or two steps); oracle mode (`--oracle mode`, scripts/v55b/mpc55o.py) keeps the learned within-face pose but takes the landing face and loss from simulation.

## Phase 5.6 runner and interventions (scripts/v56/mpc56x.py; defaults reproduce C_all exactly)

Reproduction verified 00:05: default flags give identical selections, final pose and ticks to the recorded C_all trials on reposition root 200 and repose root 202 (deterministic simulation).

| Flag | Intervention | Status |
|---|---|---|
| `--kin-check` | Reject candidates whose approach waypoints fail the executor's IK walk (`kin_walk`: inverse kinematics along the waypoints from the measured joints, joint-jump and joint-limit margins; no physics). Motivation: every entry failure of C_all on Dev55 (399) is a kinematic failure at execution; 43 % of decisions in C_all's failed repose trials were wasted this way. | screening |
| `--refine-multi` | T1 multi-scale refinement candidates: 4 yaw arcs (> 5°) and 6 goal-directed slides at 0.35 / 0.6 / 1.0 of the remaining distance. | screening |
| `--wm-sel hinge` | T1 tolerance-aware hinge cost on each predicted face mode: max(rot − 6°, 0) (+ w · max(pos − 1 cm, 0) for full pose; 2 · max(pos − 1, 0) + max(rot − 40°, 0) for reposition) + preparation term + 0.1 · stage cost, expectation over face probabilities, + 180 · p_lost. | screening |
| `--max-decisions 48`, `--tick-scale 2` | Episode decision budget D and tick budget T (separately). | screening |
| `--pool-mult 2` | Every candidate-family count doubled (actual counts logged per decision in `counts`). | screening |
| (records) | `dec.counts` = proposed / valid / simulated per decision; `termination` = success, lost, early_stop_not_held, decision_limit, tick_cap or other. | implemented |

Learned two-step lookahead is not implemented: the face head predicts only a settled block pose, not the robot / tool / contact / history state needed for a second prediction (PLAN_56 §9); it stays blocked unless a valid state interface is built and verified.
