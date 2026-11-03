# Phase 2.10 results (live)

Updated 2026-11-03 17:50 CET. **Status: running, partial.** No official result yet: the official matrix runs only after the controller is frozen (`FROZEN_210.json`, planned by about 05:00). Page: https://claude.ai/artifact/6wGyfn5DYTpQwfpTbB7GXx. Written for a robotics researcher who has not followed the internal phases; everything is simulation (ManiSkill 3, CPU PhysX, xArm7 holding a rigid object as a tool).

## Question

Can one geometry-conditioned world model (WM) plus goal-conditioned MPC, trained only from goal-free play, reorient, move and pose target objects it has never seen, with held tools it has never seen, among 0-2 passive fixtures in layouts it has never seen, without task-, object- or fixture-specific scripts? Targets: ≥ 80 % on the in-domain and on the OOD aggregate of the frozen matrix (`PLAN_210.md`).

## Method at this point (what is implemented and tested)

- **Benchmark** (`SPLITS_210.json`, `MANIFEST_*.json`, `bench210/`): three task families with one masked goal (orientation, planar COM position, or both), success = within 30 deg and/or 5 cm, at rest and supported for 3 ticks after first robot contact, 300 ticks; tools 10/4; targets 21/15; fixture recipes 600 / 100 / 200 (training / in-domain validation / OOD reserved bins); official matrix 36 cells × 40 trials.
- **Baseline `base29`**: the frozen Phase 2.9 controller (Phase 2.8 WM `a` 75 % + outcome model `p` 25 %, 24 kinematically feasible contact primitives with 70 % rotation-following arcs, median force reflex, retry) with the masked goal added to its scores. Exactly equal to Phase 2.9 on rotation-only goals (unit test).
- **Planner options under test** (`planning/mpc210.py`): twist-ranked geometric proposals (tw), goal-geometry proposal mix (twm), fixture-sweep feasibility (fs), CEM refinement (cemx extra budget, cemb equal budget), member aggregation (risk = cvar / mean / opt).
- **Exploration arms** (`play/play210.py`, RQ2): A uniform, B ensemble disagreement, C + effect/transition novelty, D + cross-tool transfer library (`bench210/transfer210.py`), equal simulated-tick budgets with the adaptation tool.
- **World models** (RQ3): continuous `c3` vs event-auxiliary `e3` (slide, pivot, tip within 15 ticks, impact, settle, rest), same warm start (`a`), data and steps.

## Results so far

All numbers below are **partial** development results (training objects at reserve starts + 3 development objects; training tools; training fixture layouts); no test object, test tool or OOD layout has been run.

| Baseline base29, dev panel, 17:47 | Success / valid trials |
|---|---|
| Reorientation (yaw 90 / yaw 180 / flip) | 72/113 (33/41, 23/37, 16/35) |
| Reposition | 99/110 |
| Repose | 2/3 (just started) |
| 0 / 1 / 2 fixtures | 65/78, 60/78, 48/70 |

- Reposition is nearly solved by the baseline's straight pushes; flips (16/35) and turns with fixtures are the weak points so far.
- Failure classes of the 226 base29 trials so far (`scripts/v210/failures210.py`): yaw turn knocked over 10, flip never tipped 9, tipped to the wrong pose 8, close but not held 5, other 13, invalid start 11.
- Paired fixture removal (same trials without boxes, base29, 23 reorientation pairs so far): fixtures helped 0, obstructed 4 (`scripts/v210/fixture_pairs210.py`).
- Shadow decision suite, first 36 flip decisions (base29's own candidate sets, every candidate simulated from the saved state): 53 % of decision sets contain at least one candidate that ends within tolerance; when one exists, base29's top choice is one 58 % of the time against 34 % for a random choice. Both coverage and ranking limit flips.

## Run status

See `RUN_LOG_210.md` (job ledger) and `PHASE_2_10_HANDOFF.md` (resume commands).
