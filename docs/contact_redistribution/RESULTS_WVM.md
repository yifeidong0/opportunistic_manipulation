# (W, V, M) stage — results log (started 2026-10-25 11:30 CET)

Plan: `~/.claude/plans/pasted-content-id-5ea5-what-is-piped-pie.md` (third version). Page: results/wvm_site/index.html → https://claude.ai/artifact/9fa8YZJc8KcD8X68VL6i6e (new artifact; the old page is untouched).
Hypotheses: H1 physical-feasibility guidance (constraint screening reduces simulated search); H2 demonstration transfer (teacher constraints
carry information the goal + physics cannot derive). Arms: goal_only; wvm_task_{V,VM,WVM}; wvm_teacher_{V,VM,WVM}; wvm_shuffled_WVM.

## P0 — is the WVM extraction physically right? (11:55, `scripts/contact_redistribution/wvm_check.py`, `results/wvm/p0_wvm_check.*`)
Definitions (`src/bdex/contact_redistribution/wvm.py`): pivot = the box's lowest edge (ties broken toward the tipping direction) or the
maintain_pivot contact; τ_pivot(t) = Σ_i (p_i − e) × f_i · axis over the known hand contacts; W_demo = quantiles per segment
(onset = loading before |ω| > 0.5 rad/s, drive, release) + net-force direction cone in object and world frames; W_required: τ_onset = −τ_g at the
phase start (≥ 0) and the drive interval of I α − τ_g (q10/50/90, may be negative = gravity drives and contacts brake); V: fixed DoFs from the twist
with per-unit normalisation, rotation-rate and drift inequalities; M: required support modes / min active / allowed transitions / invariants.

| teacher, phase | V | τ_onset (N m) | required drive q10/50/90 | demonstrated drive τ q25/50/90 | onset force (world) | reading |
|---|---|---|---|---|---|---|
| synthetic cuboid_01, 90° | yaw, fixed vx vy wx wy | 0.048 (student's table friction) | −0.001 / 0 / +0.001 | −0.001 / 0 / +0.001 | +z (carried) | airborne teacher: its contacts carry the object; the moment the student needs is a task quantity, not a demo quantity |
| synthetic cuboid_01_180, 180° | yaw | 0.048 | ±0.002 | ±0.002 | +z | same |
| DexCanvas 9610 phase 5, 18° pre-tilt | axis ≈ +y, fixed vy wx wz | 0.0095 | 0.0001 / 0.0093 / 0.0106 | 0.005 / 0.016 / 0.024 | **down** (0, 0, −1) | a clean lever press: demo covers the requirement with the right sign |
| DexCanvas 9610 phase 6, 70° | axis ≈ +y | 0.0119 | −0.022 / −0.010 / +0.011 | −0.075 / −0.025 / 0 | down + back | past the balance point gravity drives; the index finger brakes (negative moment) — the demo agrees |
| DexCanvas 9611 phases 2–3, 8°+8° | axis ≈ +y | 0 (already tilted) | ≈ −0.018 | 0.18 / 0.23 / 0.27 | **down** (0, 0, −1) | the loading press of the flick: large moment, object barely moves |
| DexCanvas 9611 phase 5, 95° | axis ≈ +x, fixed vx wy wz | 0.018 | −0.014 / 0.012 / 0.018 | −0.028 / −0.010 / 0 | down (−0.96 z) | the 0.3 s flick: the thumb's moment during the drive is braking; the drive energy came from the pre-load |

Verdict: the extraction is consistent with the kinematics and the measured forces (signs, onset directions, braking regime). What transfers is
τ_onset + the V subspace + the pivot requirement; the demonstrated force directions are embodiment-specific and stay diagnostic.

## P1 — is the LP relaxation reliable? (12:40, `scripts/contact_redistribution/wvm_p1.py`, `src/bdex/contact_redistribution/feasibility.py`)
LP per candidate (box atlas 6 faces × 5 × 9 = 270): active force at the candidate inside a wide cone (71°, the pad can orient; the executor
realises the direction), passive table / pivot-edge / wall points unilateral with friction cones, force balance with gravity, moment about
the pivot along the axis = τ_min, **passive contacts may only resist the demanded rotation** (their moment ≤ 0; without this rule the table's
friction "drove" the yaw at 0 N), yaw: table tangential forces excluded from the moment row (folded into τ_min as the friction moment).
Three fixes were needed before the known-plan test passed (passive-resist rule, full feasible list instead of a truncated one, wide cone).

| case | feasible / 270 | LP time | known successful plans rejected | cheapest family |
|---|---|---|---|---|
| cube tumble, task spec, plain table | 20 | 0.3 s | 0 / 4 | far-edge top press, 3.8 N |
| cube tumble, teacher (9610) V+M on the student cube | 20 | 0.3 s | 0 / 4 | far-edge top press, 3.8 N |
| cube tumble with ledge | 148 | 0.5 s | 0 / 4 | side push at the top toward the ledge, 0.8 N (press 1.1 N) |
| cuboid_01 yaw +90° with wall, task spec | 224 | 0.7 s | 0 / 4 | pushes on all four side faces, 0.2–0.3 N |
| cuboid_01 yaw, teacher spec (synthetic) | 224 | 0.7 s | 0 / 4 | same |

Reading: for the tumble the relaxation is selective (20 of 270, all far-edge presses: exactly the family that works in physics); for the yaw
task it is permissive (224 of 270) — a yaw turn is easy to start, so the LP cannot narrow the search much and any H1 effect on yaw must
come from V/M, not from W. The ledge case shows the relaxation's limit: a horizontal push at the top is LP-feasible at 0.8 N but physics
showed it pinned by pad friction (32 N into the table); the physics verifier, not the LP, decides.
