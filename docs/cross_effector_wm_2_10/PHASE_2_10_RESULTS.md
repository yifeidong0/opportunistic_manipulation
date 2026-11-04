# Phase 2.10 results (live)

Updated 2026-11-04 02:40 CET. **Status: controller frozen at 01:54 (`FROZEN_210.json`: c5wtw); official matrix and legacy Panel A running, expected done about 04:50.** Development results below are final for the variants listed. Page: https://claude.ai/artifact/6wGyfn5DYTpQwfpTbB7GXx. Written for a robotics researcher who has not followed the internal phases; everything is simulation (ManiSkill 3, CPU PhysX, xArm7 holding a rigid object as a tool).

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

| Variant | Paired trials | Variant / base29 successes | Only variant / only base29 | Difference, points [95 % cluster bootstrap] | Only var / only base: reorientation | reposition | repose |
|---|---|---|---|---|---|---|---|
| c5w: world model c4 + 2,000 steps, tip windows 2× | 327 | 215 / 205 | 32 / 22 | +3.1 [-1, +7] | 12/6 | 9/5 | 11/11 |
| c3: world model fine-tuned on 4.6M ticks of 10-tool play | 322 | 211 / 205 | 30 / 24 | +1.9 [-3, +6] | 14/7 | 9/5 | 7/12 |
| c4: c3 + Phase 2.10 play | 326 | 212 / 206 | 33 / 27 | +1.8 [-4, +7] | 13/6 | 7/9 | 13/12 |
| e3: c3 + event auxiliary heads (RQ3) | 307 | 192 / 197 | 25 / 30 | -1.6 [-7, +3] | 12/10 | 4/5 | 9/15 |
| twmf: twist-ranked proposals + goal-geometry mix + fixture sweep | 318 | 211 / 203 | 37 / 29 | +2.5 [-3, +8] | 13/14 | 8/7 | 16/8 |
| mean: risk-neutral member aggregation | 327 | 202 / 206 | 14 / 18 | -1.2 [-4, +2] | 7/8 | 2/5 | 5/5 |
| c3mean: c3 + mean | 289 | 195 / 190 | 31 / 26 | +1.7 [-4, +7] | 11/8 | 6/8 | 14/10 |
| c3tw: c3 + twmf | 325 | 213 / 203 | 41 / 31 | +3.1 [-2, +8] | 15/12 | 10/10 | 16/9 |
| c3twc: c3tw + CEM | 324 | 212 / 202 | 35 / 25 | +3.1 [-1, +7] | 13/10 | 8/8 | 14/7 |
| c5wtwc: c5w + twmf + CEM | 319 | 207 / 199 | 35 / 27 | +2.5 [-3, +8] | 13/11 | 8/3 | 14/13 |
| c3seq: rotation first for repose (stopped) | 74 | 16 / 27 | 4 / 15 | -14.9 [-27, -3] | - | - | 4/15 |
| hold: stop inside 0.8 × tolerance (stopped, not adopted) | 192 | 130 / 129 | 1 / 0 | +0.5 |

- No variant has a clear overall gain yet: c3 gains on reorientation and loses on repose; the planner change twmf gains on repose (+7.9 points, 16/8) and not elsewhere; their combinations c3tw / c3twc are running. Rotation-first for repose (c3seq) is strongly negative (2/13) and was stopped. Legacy guard: c3 85/111 = base29 85/111, c4 83/111.
- c3 was earlier the only variant with a consistent gain, mostly on flips. The offline gain of risk-neutral aggregation on frozen flip decision sets (23 → 28 of 42 within tolerance) has not appeared in closed loop (-0.9 points on 118 trials): the Phase 2.9 pattern of offline gains that do not reach closed loop.
- Next round on top of c3 (queued 19:40, running after the rows above): 48 proposals (c3k48), CEM refinement (c3cem), joint-goal max for repose (c3jmax), and world model c4 = c3 further trained with the Phase 2.10 play of arms A-D (trained 19:48-20:09, 5.2M ticks).
- RQ2: all 12 exploration fine-tunes are training or done (8 of 12 at 20:45); closed-loop wrench panel running (about 40 of 144 trials per model so far, too few to read).
- The 2 × 3 video pipeline (selection rules declared in `scripts/v210/videos210.py` before any official result) was tested end to end on development records.

### Privileged upper bound (simulator ranking of the same proposals; not deployable)

On 30 dev trials (every 12th trial id per family) the simulator-ranked planner `oracle_tw` solves 22/30 (reorientation 7/10, reposition 10/10, repose 5/10). On the same valid trials: oracle 20/28, c5wtwc 19/27, c5w 18/26, c3tw 17/27, base29 16/27. The learned controllers are within one or two trials of simulator ranking, so the remaining gap to 80 % lies mostly in the proposals, their execution and the 300-tick budget rather than in ranking (small sample; being extended to 50 trials).

### World models: offline gate (position and orientation together)

Free-running error after 30 ticks on 3 development objects no model trained on (421 rollouts), rotation deg / COM cm / combined (rot/30° + pos/5 cm): Phase 2.8 `a` 21.5 / 1.99 / 1.113; Phase 2.9 `wf` 20.2 / 1.78 / 1.027; **c3** 19.8 / 1.65 / 0.991; **e3** 19.6 / 1.67 / 0.988; **c4** 19.8 / 1.63 / 0.984; no motion 25.8 / 2.69 / 1.397. On tipped rollouts (71): a 2.41, wf 1.94, c3 2.12, e3 2.08, c4 2.14. c3, e3 and c4 pass the gate. **RQ3:** the event heads (e3) make no material difference against their matched continuous twin (c3), offline (0.988 vs 0.991) or in closed loop (table above).

### RQ2: exploration strategies at equal interaction budgets

World-model error on a uniform wrench validation set (combined, 30 ticks): zero-budget control 0.850; at 27.5k / 82.5k / 165k added ticks, A uniform 0.764 / 0.764 / 0.751, B disagreement 0.781 / 0.779 / 0.748, C + novelty 0.786 / 0.766 / 0.757, D + transfer library 0.782 / 0.768 / 0.754. Closed loop on the wrench panel (144 trials, paired with base29, partial):

| Model | Paired trials | Model / base29 successes | Difference, points [95 % CI] |
|---|---|---|---|
| rq2_r0 | 134 | 79 / 77 | +1.5 [-4, +6] |
| rq2_A150 | 135 | 83 / 79 | +3.0 [-3, +8] |
| rq2_B150 | 133 | 81 / 78 | +2.3 [-4, +8] |
| rq2_C150 | 131 | 82 / 77 | +3.8 [-1, +9] |
| rq2_D150 | 130 | 78 / 77 | +0.8 [-5, +6] |

Adding play with the new tool lowers world-model error by about 10 %, mostly within the first 27.5k ticks; no exploration strategy beats uniform play, and no difference reaches closed loop.

### Fixtures and decisions

- Paired fixture removal (same trials without boxes, base29, 38 reorientation pairs): fixtures helped 1, obstructed 6, -13 points [-26, -2].
- Shadow decision suite (319 decision sets of base29 on 119 development trials, every candidate simulated from the saved state): only 83 sets (26 %) contain a candidate that ends within tolerance after one primitive (repose 18 of 179). Top-1 within tolerance on those / mean regret: base29 45/83 / 23.5, c3 49/83 / 20.5, c4 50/83 / 19.7, c3mean 53/83 / 20.5, mean 50/83 / 22.1, e3 49/83 / 21.4. Coverage limits single-step progress as much as ranking.

## Run status

See `RUN_LOG_210.md` (job ledger) and `PHASE_2_10_HANDOFF.md` (resume commands).
