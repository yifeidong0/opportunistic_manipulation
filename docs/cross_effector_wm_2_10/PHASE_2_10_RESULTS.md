# Phase 2.10 results (live)

Updated 2026-11-03 20:45 CET. **Status: running, partial.** No official result yet: the official matrix runs only after the controller is frozen (`FROZEN_210.json`, planned by about 05:00). Page: https://claude.ai/artifact/6wGyfn5DYTpQwfpTbB7GXx. Written for a robotics researcher who has not followed the internal phases; everything is simulation (ManiSkill 3, CPU PhysX, xArm7 holding a rigid object as a tool).

## Question

Can one geometry-conditioned world model (WM) plus goal-conditioned MPC, trained only from goal-free play, reorient, move and pose target objects it has never seen, with held tools it has never seen, among 0-2 passive fixtures in layouts it has never seen, without task-, object- or fixture-specific scripts? Targets: ≥ 80 % on the in-domain and on the OOD aggregate of the frozen matrix (`PLAN_210.md`).

## Method at this point (what is implemented and tested)

- **Benchmark** (`SPLITS_210.json`, `MANIFEST_*.json`, `bench210/`): three task families with one masked goal (orientation, planar COM position, or both), success = within 30 deg and/or 5 cm, at rest and supported for 3 ticks after first robot contact, 300 ticks; tools 10/4; targets 21/15; fixture recipes 600 / 100 / 200 (training / in-domain validation / OOD reserved bins); official matrix 36 cells × 40 trials.
- **Baseline `base29`**: the frozen Phase 2.9 controller (Phase 2.8 WM `a` 75 % + outcome model `p` 25 %, 24 kinematically feasible contact primitives with 70 % rotation-following arcs, median force reflex, retry) with the masked goal added to its scores. Exactly equal to Phase 2.9 on rotation-only goals (unit test).
- **Planner options under test** (`planning/mpc210.py`): twist-ranked geometric proposals (tw), goal-geometry proposal mix (twm), fixture-sweep feasibility (fs), CEM refinement (cemx extra budget, cemb equal budget), member aggregation (risk = cvar / mean / opt).
- **Exploration arms** (`play/play210.py`, RQ2): A uniform, B ensemble disagreement, C + effect/transition novelty, D + cross-tool transfer library (`bench210/transfer210.py`), equal simulated-tick budgets with the adaptation tool.
- **World models** (RQ3): continuous `c3` vs event-auxiliary `e3` (slide, pivot, tip within 15 ticks, impact, settle, rest), same warm start (`a`), data and steps.

## Results so far

All numbers below are **partial** development results (training objects at reserve starts + 3 development objects; training tools; training fixture layouts); no test object, test tool or OOD layout has been run. Validity rule corrected at 18:12 (DECISIONS 12); all records re-scored.

### Baseline base29 on the full development panel (360 trials, finished 18:30)

| Family | Success / valid trials |
|---|---|
| Reorientation (yaw 90 / yaw 180 / flip) | 72/113 (33/41, 23/37, 16/35) |
| Reposition | 100/111 |
| Repose (with yaw 90 / yaw 180 / flip) | 36/111 (flip 6/36) |
| All | 208/335 (62 %), 25 invalid starts |
| 0 / 1 / 2 fixtures | 80/113, 71/114, 57/108 |

Failure classes (`failures210.py`): yaw turn knocked over 36, other 24, tipped to the wrong pose 22, flip never tipped 18, close but not held 10, position not reached 8, lost 4, safety stop 2, no progress 2, no contact 1. Almost all failures end at the 300-tick limit while still making partial progress.

### Variants, paired with base29 on the same trials (partial; mostly reorientation and reposition so far, repose cells run last)

| Variant | Paired trials | Variant / base29 successes | Only variant / only base29 | Difference, points [95 % cluster bootstrap] |
|---|---|---|---|---|
| c3: world model fine-tuned on 4.6M ticks of 10-tool play | 229 | 187 / 177 | 25 / 15 | +4.4 [-1, +10] |
| e3: c3 + event auxiliary heads | 210 | 166 / 167 | 17 / 18 | -0.5 [-6, +5] |
| twmf: twist-ranked proposals + goal-geometry mix + fixture sweep | 224 | 170 / 173 | 21 / 24 | -1.3 [-8, +5] |
| mean: risk-neutral member aggregation | 231 | 172 / 176 | 11 / 15 | -1.7 [-5, +2] |
| c3mean: c3 + mean | 199 | 163 / 161 | 20 / 18 | +1.0 [-5, +7] |
| hold: stop inside 0.8 × tolerance (stopped, not adopted) | 192 | 130 / 129 | 1 / 0 | +0.5 |

- c3 is the only variant with a consistent gain so far, mostly on flips. The offline gain of risk-neutral aggregation on frozen flip decision sets (23 → 28 of 42 within tolerance) has not appeared in closed loop (-0.9 points on 118 trials): the Phase 2.9 pattern of offline gains that do not reach closed loop.
- Next round on top of c3 (queued 19:40, running after the rows above): 48 proposals (c3k48), CEM refinement (c3cem), joint-goal max for repose (c3jmax), and world model c4 = c3 further trained with the Phase 2.10 play of arms A-D (trained 19:48-20:09, 5.2M ticks).
- RQ2: all 12 exploration fine-tunes are training or done (8 of 12 at 20:45); closed-loop wrench panel running (about 40 of 144 trials per model so far, too few to read).
- The 2 × 3 video pipeline (selection rules declared in `scripts/v210/videos210.py` before any official result) was tested end to end on development records.

### Fixtures and decisions

- Paired fixture removal (same trials without boxes, base29, 38 reorientation pairs): fixtures helped 1, obstructed 6, -13 points [-26, -2].
- Shadow decision suite, first check (base29's own candidate sets for flips, every candidate simulated from the saved state; 43 decisions): 53 % contain a candidate that ends within tolerance; when one exists base29 picks one 58 % of the time (random 34 %). Rising pushes succeed in 30 % of their proposals against 16 % for rotation-following arcs, but make up 9 % of the pool and are rarely chosen.

## Run status

See `RUN_LOG_210.md` (job ledger) and `PHASE_2_10_HANDOFF.md` (resume commands).
