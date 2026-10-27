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

## P2 — information ablation at equal budget (launched 13:05)
Arms (one process per task and seed, same seeds for every arm): goal_only; wvm_task_{V, VM, WVM}; wvm_teacher_{V, VM, WVM}; wvm_shuffled_WVM
(mirrored teacher). Prior: only the WVM level seeds the first phase from the LP-feasible candidates (top 8); V adds the translation bound to the
cost; M adds the drive-contact requirement and the transition limit; W adds a soft force bound. Budget 32 × 6 = 192 rollouts per arm; three planner
seeds; rollouts-to-first-success is read from the per-rollout success log. Tasks: cuboid_01 yaw +90° with wall (K=2, GPU batch), cuboid_01 yaw +180°
(K=3, GPU, 180° synthetic teacher), cube_dc1 tumble on the plain table (K=1, **CPU PhysX pool**, DexCanvas 9611 teacher), bar_dc2 on its side (CPU).
Smoke test (pop 8 × 1, CPU) ran all arms end to end. Results are appended as the queues finish.

### P2, first pass (13:05–14:30) — two bugs found by the first finished runs, clean pass (P2c) requeued
Tumble (cube_dc1, plain table, CPU pool, DexCanvas 9611 teacher), first pass, pop 32 × 6, held-out 32 CPU starts:

| seed | goal_only | task_V | task_VM | task_WVM | teacher_V | teacher_VM | teacher_WVM | shuffled_WVM |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 1 | 0.00 | 0.00 | 0.00 | **0.28** (rollouts to first success 29) | 0.00 | 0.00 | 0.00 | 0.00 |
| 2 | 0.00 | 0.00 | 0.00 | 0.06 | 0.00 | 0.00 | – | – |

Seed 1 is the first tumble planned *and* verified on CPU PhysX (all earlier tumble successes were GPU-planned and did not transfer to CPU).
Only the arm that is seeded from the LP candidates (WVM level) finds the far-edge press; V and VM levels add cost terms but start from the
same uninformed distribution as goal_only, so at 192 rollouts they do not find it either — H1 at this budget is carried by the prior, not by the cost.
Why the teacher arms scored 0: `wvm_teacher_WVM`'s W_required was copied from the teacher's phase (τ_min = 0, the 9611 flick starts from a
pre-tilted cube) and its drift bound was in the teacher's 5.2 cm scale, so the LP ranked side pushes (0.4 N) above presses and the prior
pointed at the wrong family; the shuffled arm inherited the same numbers mirrored. Second bug (both task and teacher): the LP's moment target
was `tau_min − tau_g` although `tau_min` already *is* the contact moment that balances gravity (the LP's rows contain contacts only), so the
screen demanded about twice the moment; the seed-1 success came from the prior's location (face 4, far edge), not from a right threshold.
Fixes (14:05, `feasibility.py`, `plan_and_rollout.py`): LP target = τ_min; a pad friction coupling for side pushes during a tumble
(the pushed edge rises → the pad drags the object down with μ ≈ 1.25, measured earlier as a horizontal top push pinned at 32 N) so the
relaxation no longer prefers side pushes that physics rejects; teacher specs are *adapted to the student object*: τ_min from the student's
gravity moment about its pivot, τ_max from the teacher's dynamic headroom ratio (clipped 1–4), drift bound scaled by object size, V/M kept.
P1 rerun after the fixes: 30 / 270 feasible for the cube tumble (task and adapted teacher identical: far-edge top presses, 0.5 N), 85 with
the ledge, 224 for the yaw; false rejection still 0 / 4 everywhere. The clean pass (`jobs/p2c_*.txt`, tag `_p2c`) is chained after the
first-pass queues; the summary script reads `_p2c` only. First-pass numbers above stay as the record of the bug.

Yaw (cuboid_01, wall, GPU batch, K=2), first pass seed 0: every arm 0.00 with 61–67° median yaw. Earlier (pre-v3 executor) goal_only reached
0.88 on this task at pop 64. A/B on CPU with the old 0.88 plan: 0.62 with the 40 N force stop, 0.50 without — the force stop is not the cause
and the old plan still works; the planner at this budget does not find it (14:35, `jobs/yaw_diag.sh`: goal_only at the old budget on CPU with
and without the stop, running).
Yaw diagnosis result (14:50, `jobs/yaw_diag.sh`, goal_only pop 64 × 6 seed 0, CPU pool, cuboid_01 + wall): **with the 40 N force stop the planner
finds a plan that passes its own rollout but scores 0.12 on 32 held-out starts (median 50°); without the stop it finds 0.91 (median 7°)**. The stop
truncates the push against the wall at the moment the wall reaction rises, so the plans the CEM converges to are brittle. Decision: the force stop
(like the compliant gains) applies to orientation goals only; yaw pushes are not force-limited (executor, config comment). The P2c yaw queue (not
started yet) uses pop 64 × 6, the budget at which goal_only is known to solve the task, so the arms are compared on a solvable task.

### Perturbation robustness of the first CPU-verified tumble plan (14:55, `scripts/contact_redistribution/perturb_check.py`, 16 CPU held-out starts)
| condition | success | median error | max force |
|---|---|---|---|
| nominal | 0.25 | 29° | 99 N |
| contact point +2 mm / −2 mm | 0.00 / 0.00 | 90° / 90° | 111 / 94 N |
| friction −0.1 / +0.1 | 0.25 / 0.25 | 30° / 29° | 99 / 99 N |
| solver position iterations ×2 | 0.00 | 90° | 91 N |

The plan keeps its success under friction changes but not under a 2 mm shift of the press point or a different solver iteration count:
the far-edge press works in a narrow geometric window (the pad must load the far edge without slipping over it), and that window is set by
the contact solver. This is the same fragility the earlier GPU-planned presses showed when re-checked on CPU; it is a property of the
edge-press strategy with a flat pad, not of the prior. Reported as is; a robust tumble would need a press that tolerates ±2 mm
(a wider pad, a ledge, or a slower loading), which is the student's execution problem, not the transfer's.

### Queue change (14:00)
The CPU pool is the faster solver for this problem size (a tumble job with 8 arms × 192 rollouts takes 7 min on 12 workers; the GPU batch takes
32 min for the same job because the CEM is sequential in iterations and the batch is only 32 wide) and it is the primary verifier of the protocol,
so the clean pass **P2c runs on the CPU pool** (`jobs/p2c_cpu.txt`: tumble, bar, yaw 90 at pop 64, yaw 180 at pop 64, seeds 0–2; one job at a
time, 14 GB cap, started when the first-pass CPU queue is done). The GPU clean pass keeps running as a second-solver replicate with tag `_p2cg`
after the first-pass GPU queue. Summary script groups by family, so both appear as separate rows.

### Planning notes, WVM stage (thinking only; continues RESULTS_DEXCANVAS.md §5)
- **What a distilled policy should be conditioned on.** Not on the teacher trajectory and not on the tool name, but on the (W_required, V, M)
  spec of the phase: the required pivot-moment interval, the motion subspace (axis, angle, drift bound) and the contact requirements. These are
  embodiment-free, low-dimensional (≈ 12 numbers per phase) and already computed by `wvm.py` from either a demonstration or a task description, so
  one policy can serve both sources. The planner's rollouts give the (spec, object pose, proprioception) → action pairs; the LP candidate set
  gives a dense auxiliary target (which contact family the policy should be heading for) that is cheaper than labelling contact graphs.
- **Only robust plans are worth distilling.** The perturbation check above shows the seed-1 press dies under a 2 mm shift. A data generator
  should emit a plan only if it keeps ≥ 50 % of its success under the five perturbations; otherwise the policy learns a solver artefact.
  That filter is the real cost of "planner as data generator", not the rollouts.
- **Where the agent decides.** (1) The number of phases = the number of rotating segments in V with distinct required-support modes (9611: 1,
  9610: 2, the 180° turn: 2–3 because the wall must be released and re-found); (2) the priority of passive sources from the LP margin per
  candidate (a wall that makes the yaw LP-feasible at 0.2 N outranks a plain-table push at 2 N); (3) the push family from the sign of the
  required pivot moment and the fixture (press when τ_min > 0 and no fixture resists the rise; side push toward a ledge otherwise). All three
  are readable from the spec and the atlas, so they can be rules first and a learned prior later, with the same interface.
Bar (bar_dc2 on its side, stand up 90°, CPU, first pass, seeds 0–2): every arm 0.00 except single held-out successes (1/32) for task W+V+M (seeds 1, 2)
and teacher W+V+M (seed 2). The 15 × 5 × 2.7 cm bar needs a press on a 2.7 cm wide top strip 15 cm from the pivot; at this budget no arm finds a
repeatable press. Kept as a negative result; the clean pass repeats it.

## P2c — clean pass, tumble (cube_dc1, plain table, CPU PhysX planning + 32 CPU held-out starts, 32 × 6 = 192 rollouts per arm, 14:02–14:26)
`results/wvm/p2_ablation.{json,html,png}` (summary script), run dirs `plans/cube_dc1_jaw_none_flipx-90_p2c_s{0,1,2}`.

| arm | seeds with a success during planning | rollouts to first success (per seed) | held-out mean [Wilson 95 %] | per seed |
|---|---|---|---|---|
| goal_only | 0 / 3 | – | 0.00 [0.00, 0.11] | 0 / 0 / 0 |
| task V | 0 / 3 | – | 0.00 | 0 / 0 / 0 |
| task V+M | 0 / 3 | – | 0.00 | 0 / 0 / 0 |
| task W+V+M | 1 / 3 | – / 29 / – | 0.07 [0.02, 0.20] | 0.00 / 0.19 / 0.03 |
| teacher V | 0 / 3 | – | 0.00 | 0 / 0 / 0 |
| teacher V+M | 0 / 3 | – | 0.00 | 0 / 0 / 0 |
| **teacher W+V+M** | **3 / 3** | 171 / 29 / 31 | **0.12** [0.05, 0.28] | 0.28 / 0.03 / 0.06 |
| shuffled (mirrored) teacher W+V+M | 0 / 3 | – | 0.00 | 0 / 0 / 0 |

Planner wall-clock ≈ 0.8 min per arm (CPU pool, 12 workers), LP screen 0.3 s.
Reading. **H1**: the only arms that ever find the tumble are the two that seed the push from the LP-feasible candidate set (W+V+M); the six arms
that start from the uninformed distribution and only add cost terms (goal-only, V, V+M for both sources) are 0 in all 18 seed-arms, and the
mirrored teacher (whose LP candidates sit at the near edge) is 0 in 3 / 3. At this budget the gain is the candidate set, i.e. where to push, not
the cost shaping. **H2**: the teacher-derived spec finds a success in 3 / 3 seeds vs 1 / 3 for the task-derived spec with the same LP and the same
candidate family (both put the press at the far edge of the top face); the difference is the teacher's M (pivot-sticks requirement from the
demonstrated contact schedule) and its drift bound, which reject plans that slide the cube. Held-out rates overlap (0.12 vs 0.07, n = 3 seeds);
the planning-time difference is suggestive, not significant — five seeds are needed to claim it. Held-out rates are low for every successful
arm because the flat-pad edge press has a ~2 mm window (perturbation table above); the clean pass reproduces that, not a planner weakness.
Perturbation check of the two clean-pass plans (16 CPU starts): teacher W+V+M seed 0 — nominal 0.31, contact +2 mm 0.06, −2 mm 0.25,
friction ±0.1 0.31 / 0.31, solver ×2 0.19 (keeps 4 / 5 conditions); task W+V+M seed 1 — nominal 0.12, +2 mm 0.06, −2 mm 0.00,
friction 0.12 / 0.12, solver ×2 0.00 (keeps 3 / 5). The teacher-seeded press sits a little further from the edge (LP top candidate at s −0.9,
h 0.95 for both, but the CEM moved it) and survives the solver change; the task-seeded one does not.

### P2c bar (bar_dc2 on its side, stand up 90°, CPU, 14:26–14:51)
| arm | seeds with a planning success | held-out per seed |
|---|---|---|
| goal_only, task V, task V+M, teacher V, teacher V+M, shuffled | 0 / 3 each | 0 / 0 / 0 |
| task W+V+M | 1 / 3 | 0.00 / 0.00 / 0.12 |
| teacher W+V+M | 2 / 3 | 0.06 / 0.00 / 0.06 |

Same pattern as the cube at a much lower level: only the LP-seeded arms ever stand the bar up, and the press on a 2.7 cm wide strip 15 cm from
the pivot is even less repeatable than the cube's. Negative result for the bar at this budget, kept.

### Yaw: why every constrained arm scores 0 while goal-only reaches 0.53 (GPU first pass seed 0; 15:00)
The V cost penalises centroid drift beyond `V.translation_m + 2 cm`; both the task spec and the in-hand teacher give `translation_m = 0`,
so the bound is 2 cm. Goal-only's working plan turns the cuboid with 3.7 cm of drift (and, on this seed, without touching the wall); the
constrained arms converge to plans with 1.3 cm drift and 60° left. A pushed box drifts while it turns; the teacher's zero drift is a property
of holding the object in the air and does not transfer. Decision: for yaw goals the drift bound is the larger of the V bound and 6 cm (the
task's success region is 8 cm); V keeps the rotation axis and the fixed DoFs. This affects only the yaw arms (the tumble bound, 6 cm, is
unchanged). The P2c yaw / 180° CPU jobs already queued run with the tight bound (kept as the record of the finding); the corrected runs are
queued after them as **P2d** (`jobs/p2d_yaw.txt`, pop 64 × 6, seeds 0–2). First-pass GPU yaw (pop 32): seed 0 goal-only 0.53, seed 1 0.00,
all constrained arms 0 on all seeds.
P2c yaw seed 0 (CPU, pop 64 × 6, tight 2 cm bound, 15:06): goal_only **0.91** (median 7°); every constrained arm 0.00 (medians 38–86°).
This is the cleanest statement of the drift-bound problem: the same budget, same solver, and the constraint itself removes the solution.
Seeds 1, 2 of the same queue run with the corrected bound (planner patched at 15:00, loaded at process start).
P2c yaw seed 1 (corrected bound, 15:22): goal_only **0.97** (first success at rollout 285 of 384); task V = teacher V **0.53** (identical specs at
the V level: same axis and fixed DoFs, same seed → same plan); V+M 0.00 / 0.00; W+V+M 0.00 / 0.00 (task W+V+M had its first planning success at
rollout 142, earlier than goal-only, but its final plan does not generalise); shuffled 0.00. On the yaw task the constraints do not help and
M hurts: the task's M (keep the driving contact through the drive, ≤ 4 transitions) penalises the two-push plans that turn the cuboid, and the
airborne teacher has nothing to add. This is the expected H1-negative / H2-negative case for the yaw task (plan §5), now measured.
P2c yaw seed 2 (corrected, 15:38): goal_only 0.22 (median 5.4° — the plan reaches the goal angle but drifts/tilts out of the region on most starts),
task V = teacher V 0.25, V+M 0 / 0, W+V+M 0 / 0, shuffled 0. Corrected-bound yaw after two seeds: goal_only 0.97 / 0.22, V 0.53 / 0.25, the rest 0.
The tight-bound seed-0 run is kept as `cuboid_01_jaw_wall_p2ctight_s0` (its own row); P2d adds corrected seeds 0, 3, 4 to the clean family.

## Interim reading after the tumble, bar and yaw clean passes (15:45)
| task | best arm | goal-only | reading |
|---|---|---|---|
| tumble (cube, plain table) | teacher W+V+M, success in 3/3 seeds during planning, held-out 0.12 | 0.00 (0/3) | H1 yes (the LP candidate set finds the far-edge press, nothing else does); H2 suggestive (teacher 3/3 vs task 1/3 seeds), not significant |
| bar stand-up | teacher W+V+M 2/3 seeds, held-out 0.04 | 0.00 | same direction, weaker, plans not repeatable |
| yaw 90° with wall | goal_only | 0.97 / 0.22 | H1 no, H2 no: an easy-to-start rotation needs no wrench screening, and M/W terms from a task description or an airborne teacher only remove working plans |

Interpretation for the research question: the transfer helps exactly where physics has a narrow feasible set (a tumble needs a far-edge press
with the pivot sticking) and is neutral-to-harmful where the feasible set is wide (a yaw push). The object-centric spec is the right carrier:
the teacher's spec, adapted to the student's geometry, outperformed the task-derived spec on the tumble because its M/drift terms rule out
sliding plans; the same terms, written for a yaw, rule out the two-push turn.

### 180° turn (cuboid_01 with wall, K = 3, CPU, pop 64 × 6, corrected bound; 16:02)
Seed 0: every arm 0.00, goal-only included (median error 119°, i.e. the best plan turns about 60°); the first-pass GPU seeds (pop 32, tight
bound) were 0.00 as well. Three pushes at this budget do not compose into a half turn against one wall; the task needs either more phases
and budget or a decomposition into two 90° turns with a re-approach. One larger attempt is queued after the P2d seeds (`p2e_yaw180_big`:
K = 4, pop 64 × 12, goal-only / task V / teacher W+V+M) so that a 180° demo can be rendered if anything succeeds; otherwise the 180° task is
reported as unsolved at this budget.
180° seeds 1, 2 (16:26, 16:51): all arms 0.00; goal-only's best plans end 36° and 33° short on the median start, the V arms 43° short on
seed 1. Three seeds, eight arms, no success: the half turn is unsolved at K = 3, 64 × 6. P2d (extra yaw / tumble / 180 seeds, bigger 180° attempt)
started 16:51 on the CPU pool.
P2d yaw seed 0 (corrected bound, 17:08): goal_only 0.91, task V = teacher V 0.62, V+M 0 / 0, W+V+M 0 / 0, shuffled 0 — same ordering on a third seed.
P2d yaw seed 3 (17:25): goal_only 0.34, task V = teacher V 0.38, V+M 0 / 0, W+V+M 0 / 0 (teacher W+V+M ends 15° short), shuffled 0.

## Yaw 90° with wall, five corrected-bound seeds (P2c s1, s2 + P2d s0, s3, s4; CPU, 64 × 6; 17:42)
| arm | seeds with a planning success | rollouts to first success (per seed) | held-out mean [Wilson 95 %] |
|---|---|---|---|
| goal_only | 5 / 5 | 285 / 249 / 47 / 148 / 286 | **0.53** [0.36, 0.69] |
| task V = teacher V | 4 / 5 | – / 209 / 47 / 262 / 286 | 0.47 [0.31, 0.64] |
| task V+M = teacher V+M | 1 / 5 | 47 | 0.00 |
| task W+V+M | 4 / 5 | 142 / – / 180 / 23 / 270 | 0.00 |
| teacher W+V+M | 2 / 5 | 137 / 38 | 0.00 |
| shuffled teacher W+V+M | 0 / 5 | – | 0.00 |

Reading. The V level is statistically indistinguishable from goal-only (its only information for a yaw is the axis and the fixed DoFs, which
the goal carries too). The LP-seeded arms find a first success *earlier* in 3 of 4 seeds where both succeed (23 / 142 / 180 vs 148 / 285 / 47 —
mixed), but their final plans never generalise: the M term (keep the driving contact, ≤ 4 transitions) and the W term pull the elite set
toward one-contact plans that turn the cuboid on the planning start only. Per-seed held-out of the W+V+M arms is 0 on all five seeds, so this
is not variance. H1 for the yaw: no; H2: no (teacher and task specs give the same V and the teacher W+V+M is not better than the task one).
The prior (where to push) is not the bottleneck on a yaw; the cost terms written for a tumble are harmful here, and an honest method must
either derive M from the task class (a yaw push may break contact between pushes) or drop M/W where the LP is permissive (224 / 270 feasible
candidates was the P1 warning sign).
180° seed 3 (18:08): all 0.00 (goal-only 43° short). Four seeds without a success; seed 4 and the K = 4, 64 × 12 attempt remain.

## P3 — lying cylinder (cyl_dc1 7.15 × 15.1 cm, mesh atlas 24 patches, turn 90° about z, GPU batch, 32 × 6; 18:19)
Pipeline runs end to end on a non-box object without cylinder-specific rules: the atlas gives 24 k-means patches (face ids 6–29), the LP keeps
18 (near-zero force, like the box yaw), the planner addresses patches as faces and the executor pushes at patch centres along patch normals.
Seed 0: goal_only 0.00 (median error 106°, the plan turns the wrong way), task W+V+M 0.00 (82°), teacher W+V+M (DexCanvas 82402 cylinder
demo) 0.00 (84°): the constrained arms turn the cylinder ~8° in the right direction and no more. A lying cylinder rolls when pushed on its
side, so the useful pushes are on the end faces (patches with normals along the axis) — the LP cannot rank them because the moment about z is
free for every patch. Seeds 1, 2 on the GPU follow; a CPU-pool replicate is chained after P2d.
180° seed 4 (18:36): all 0.00 (goal-only 53° short). **Five seeds, eight arms, zero successes at K = 3, 64 × 6**: the half turn against one wall
is unsolved at this budget for every arm; only the K = 4, 64 × 12 attempt remains (queued after the tumble seeds 3, 4).
Tumble seed 3 (P2d, 18:45): teacher W+V+M **0.34** (best single plan so far), task W+V+M 0.03, every other arm 0.00.
Cylinder seed 1 (GPU, 18:48): all 0.00; goal-only ends 43° short, the constrained arms 119–127° short (they turned it the wrong way on this seed).

## Tumble, five seeds (P2c s0–2 + P2d s3–4; CPU, 32 × 6 = 192 rollouts per arm; 18:55) — the main H1 / H2 result
| arm | seeds with a success during planning | rollouts to first success (per seed) | held-out mean [Wilson 95 %] | per seed |
|---|---|---|---|---|
| goal_only | 0 / 5 | – | 0.00 [0.00, 0.11] | 0 / 0 / 0 / 0 / 0 |
| task V, task V+M, teacher V, teacher V+M | 0 / 5 each | – | 0.00 | all 0 |
| task W+V+M | 2 / 5 | – / 29 / – / – / 69 | 0.06 [0.02, 0.20] | 0.00 / 0.19 / 0.03 / 0.03 / 0.03 |
| **teacher W+V+M** | **5 / 5** | 171 / 29 / 31 / 141 / 157 | **0.17** [0.09, 0.35] | 0.28 / 0.03 / 0.06 / 0.34 / 0.16 |
| shuffled (mirrored) teacher W+V+M | 0 / 5 | – | 0.00 | all 0 |

Fisher exact on "seeds with a planning success" (one-sided): teacher W+V+M vs goal-only 5/5 vs 0/5, p = 0.004; teacher vs task W+V+M 5/5 vs
2/5, p = 0.083; task vs goal-only 2/5 vs 0/5, p = 0.22. Held-out: teacher W+V+M is the only arm whose interval excludes 0.10.
**H1 (physical-feasibility guidance) holds on the tumble**: the LP-screened candidate set is what finds the far-edge press; the same
cost terms without the candidate prior (V, V+M) never do, and neither does the budget-matched goal-only search. **H2 (demonstration transfer)
is supported at the planning level (5/5 vs 2/5, p = 0.08) and in held-out rate (0.17 vs 0.06, overlapping intervals)**: the teacher's spec,
adapted to the student's geometry, adds the pivot-sticks requirement and a drift bound that reject sliding plans, which the task-derived spec
(written without a demonstration) does not carry; the mirrored teacher (same numbers, wrong side) is 0/5, so the gain is the information,
not the extra cost terms. Honest limits: held-out rates are low for every arm because the flat-pad edge press has a 2 mm window (perturbation
table), and five seeds give p = 0.08 for H2, not 0.05.
GPU replicate (`_p2cg`, 32-env batch, pop 64 × 6), yaw seed 0 (19:02): goal_only 0.78, task V = teacher V 0.47, V+M / W+V+M / shuffled 0 — the
same ordering as the CPU solver (0.91 / 0.62 / 0), so the yaw conclusion does not depend on the solver.
Cylinder seed 2 (GPU, 19:15): all 0.00 (78–96° short). **P3 GPU result: 0 / 3 seeds for every arm.** The non-box pipeline runs (mesh atlas → LP →
patch-addressed executor) but the lying cylinder is not turned 90° about z by any arm at 32 × 6: the LP is uninformative (moment about z is
free for every patch of a round body), and side pushes roll the cylinder instead of turning it. CPU replicate (`_p3c`) follows the P2d queue.
Generalisation to a non-polyhedral object is therefore shown for the representation (no cylinder-specific rules were written) and not for the
task outcome.

### 180° at a larger budget (K = 4, 64 × 12 = 768 rollouts, CPU; 19:18)
goal_only **0.44** held-out (median error 10°; its planning start itself was not solved — the CEM's best plan generalises to 14 of 32 held-out
starts), task V 0.00 (45° short), teacher W+V+M 0.00 (160° short: the LP-seeded single-contact family cannot compose four pushes into a half
turn). So the half turn is solvable by the budget-matched goal-only search with four phases, and the constraints again only remove plans.
This is the 180° demo clip's plan (goal-only, labelled as such on the page): the method is not stronger than the baseline on this task and
the page says so.
Cylinder CPU replicate (`_p3c`, 19:24–19:27, seeds 0–1): all 0.00; goal-only and the teacher arm do not move the cylinder at all on seed 0
(median error 90°), the task arm turns it the wrong way. Same verdict as the GPU: the lying cylinder is not solved by any arm at this budget.
Cylinder CPU seed 2 (19:31): all 0.00. **P3 final: 0 / 3 seeds on both solvers for all three arms.**

### Demo clips, final set (20:20; page §6)
Six side-by-side clips: tumble with the teacher-derived plan (best seed, 0.34) and with the task-derived plan; turn 90° on the open table,
in a corner and against a wall; turn 180° against a wall (goal-only baseline, labelled). Three renderer bugs were found and fixed while
making them: multi-push plans were cut after the first push (the executor's `finished` flag flips when the last phase is queued, not when it
ends); the student env must receive the run's goal yaw (the 180° plan was being replayed against a 90° goal); single-env replays must reset
with an integer seed to reproduce the pool's held-out starts. Every clip now shows the plan's recorded held-out behaviour.
GPU replicate yaw seed 1 (20:25): goal_only 0.56, task V 0.09, teacher V 0.12 (identical specs, the GPU batch is not bit-reproducible), the rest 0 —
same ordering as the CPU (0.97 / 0.53 / 0). Tumble seeds 5–9 queued on the idle CPU pool (`jobs/p2f_tumble.txt`, tag `_p2c`) to bring the H2
test to ten seeds.
GPU replicate yaw seed 2 (20:14): wvm_task_V 0.75, wvm_task_VM 0.00, wvm_task_WVM 0.00, wvm_teacher_V 0.53, wvm_teacher_VM 0.00, wvm_teacher_WVM 0.00, wvm_shuffled_WVM 0.00, goal_only 0.25, . Over three GPU seeds: goal-only 0.53, task V 0.44, teacher V 0.37, V+M and W+V+M 0 — V ≈ goal-only and the M/W terms kill the plans, as on the CPU.

## Tumble, ten seeds (P2c s0–2, P2d s3–4, P2f s5–9; CPU, 192 rollouts per arm; 20:40) — final H1 / H2 numbers
| arm | seeds with a success during planning | rollouts to first success (median) | held-out mean [Wilson 95 %] | per seed |
|---|---|---|---|---|
| goal_only, task V, task V+M, teacher V, teacher V+M, shuffled teacher | 0 / 10 each | – | 0.00 [0.00, 0.11] | all 0 |
| task W+V+M | 7 / 10 | 63 | 0.075 [0.02, 0.20] | 0.00 / 0.19 / 0.03 / 0.03 / 0.03 / 0.03 / 0.16 / 0.12 / 0.00 / 0.16 |
| **teacher W+V+M** | **10 / 10** | 97 | **0.178** [0.09, 0.35] | 0.28 / 0.03 / 0.06 / 0.34 / 0.16 / 0.16 / 0.22 / 0.12 / 0.38 / 0.03 |

Fisher exact, one-sided, on seeds with a planning success: teacher W+V+M vs goal-only 10/10 vs 0/10, **p = 5 × 10⁻⁶**; task W+V+M vs goal-only
7/10 vs 0/10, p = 0.0015; teacher vs task 10/10 vs 7/10, **p = 0.11**. Paired per-seed held-out: teacher > task on 7 seeds, < on 2, tie 1
(sign test p ≈ 0.09); mean difference +0.10.
**H1 holds** (both LP-seeded arms beat every budget-matched arm without the candidate prior; 60 / 60 seed-arms of those are 0).
**H2 is not established**: the teacher-derived spec is better on every summary (10/10 vs 7/10 seeds, 0.18 vs 0.08 held-out, earlier first
success is *not* the case — median 97 vs 63 rollouts) but p = 0.11 / 0.09; the mirrored teacher at 0 / 10 shows the gain is not from the extra
cost terms. Reported as "consistent with H2, under-powered at ten seeds"; a 0.05 claim would need ~20 seeds at this effect size.

## Direction from the user (21:00) and what changes
1. **No in-hand lifting teachers.** The yaw clips used DexCanvas 9596, an in-hand turn with the object lifted; that is the wrong kind of
   demonstration for a parallel jaw and is being replaced. The local shards hold no table-top turning demonstration of a box (only the two
   tumbles 9610 / 9611), so the remaining cube / cuboid shards (275, 300, 425, 600, 625, 850) are being downloaded and scanned for
   pushing / pivoting demonstrations (object stays on the table, |yaw| > 45° or a tumble). The yaw teacher arms and the turn clips will
   be redone with such a teacher; until then the yaw H2 result rests on the synthetic airborne teacher and is labelled as such.
2. **Why the student object differs from the teacher's.** Not a designed out-of-distribution test: the student objects were the task set's
   (12 cm cuboid_01 for the turn, 8.7 cm DexCanvas cube1 for the tumble) and the teacher is the cube DexCanvas has locally (5.2 cm cube2).
   The spec is adapted to the student's geometry, so the size change is part of the claim, but a same-object control was missing. Added:
   `cube_dc2` (5.2 × 5.2 × 5.1 cm, 0.08 kg, the 9611 teacher's own object) as a student object; tumble arms teacher / task W+V+M, mirrored,
   goal-only on it for 5 seeds (`jobs/p2h_dc2.txt`, after the seeds 10–19 queue). The table will then read: same object (in-distribution) vs
   8.7 cm cube (size shift).

### Teacher search for non-prehensile turning demonstrations (21:20)
Six more cube / cuboid shards downloaded (275, 300, 425, 600, 625, 850; 20 shards, 2130 trajectories scanned). DexCanvas is almost entirely
grasp-and-lift: of the 72 trajectories that rotate the object by more than 45°, 69 lift it above 12 cm and **3 keep it within 7 cm of the
table — all three are cube2 demonstrations from shard 75**: 9611 (the flick tumble, teacher so far), 9610 (two-phase tumble), and 9625
(48° rotation with −43° of yaw and 2.3 cm of lift: a pivot-turn). Three bowl demonstrations turn 30° with 2 cm of lift (label
"Parallel-Extension", i.e. a push). There is no table-top 90° turning demonstration of a box in the dataset's cube shards, so the yaw
task's teacher becomes 9625 (the closest non-prehensile demonstration), with the limitation stated; the in-hand turn 9596 is removed from
the page.
Turn clips re-rendered (21:25) with DexCanvas 9625, phase 4 of the general segmentation (the index–thumb pivot-turn, 23° about z, cube on the
table, 0.5 s before and 0.4 s after shown; 32° of turn in the window). The in-hand turn 9596 is gone from the page. `demo_video.py --phase`
selects the teacher phase; the yaw-segmentation phase of 9625 (0–2 s, Euler yaw accumulated across a tilt) was not a turn and is not used.

## Tumble, twenty seeds (P2c/P2d/P2f/P2g; CPU, 192 rollouts per arm; 21:35) — final H2 test
Seeds 10–19 ran only the four arms that matter for H2 (task W+V+M, teacher W+V+M, mirrored teacher, goal-only).

| arm | seeds with a planning success | rollouts to first success (median) | held-out mean [Wilson 95 %] | paired per-seed |
|---|---|---|---|---|
| goal_only | 0 / 20 | – | 0.00 | – |
| mirrored teacher W+V+M | 0 / 20 | – | 0.00 | – |
| task W+V+M | 15 / 20 | 63 | 0.055 [0.02, 0.20] | – |
| **teacher W+V+M** | **18 / 20** | 65 | **0.138** [0.05, 0.28] | teacher > task on 15 seeds, < on 4, tie 1 |

Fisher (seeds with a planning success): teacher vs goal-only p = 2 × 10⁻⁹, task vs goal-only p = 4 × 10⁻⁷ (**H1**); teacher vs task
18/20 vs 15/20, p = 0.20 (not significant on this metric). Paired held-out success per seed (same seeds, same budget, same LP, same object):
teacher W+V+M beats task W+V+M on 15 of 19 untied seeds, **exact sign test p = 0.010**, mean difference +0.083 (0.138 vs 0.055).
Reading: with the candidate set fixed, the teacher-derived spec changes *which* press the CEM keeps (the pivot-sticks requirement and the
drift bound reject sliding plans), and that shows up as higher held-out success rather than as earlier first successes. The mirrored
teacher (same numbers, wrong side) is 0 / 20, so the gain is information, not the extra cost terms. **H2 is supported on the held-out
metric at twenty seeds (p = 0.01) and not on the planning-time metric (p = 0.20)**; both statements go on the page. The same-object control
(5.2 cm student cube) is running next.

## Same-object control: the teacher's own 5.2 cm, 0.08 kg cube as the student object (cube_dc2, 5 seeds, CPU, 21:52)
| arm | seeds with a planning success | held-out mean | per seed |
|---|---|---|---|
| goal_only | 0 / 5 (one plan generalises anyway) | 0.14 | 0 / 0 / 0 / 0 / 0.69 |
| mirrored teacher W+V+M | 1 / 5 | 0.02 | 0 / 0 / 0 / 0 / 0.09 |
| task W+V+M | 5 / 5 | 0.06 | 0.03 / 0.09 / 0.00 / 0.00 / 0.16 |
| teacher W+V+M | 4 / 5 | 0.03 | 0.00 / 0.03 / 0.00 / 0.06 / 0.03 |

On the teacher's own object the picture changes: the LP keeps 32 of 270 candidates (vs 30 for the big cube) and the arms seeded from them
still find the press in 4–5 of 5 seeds, but the held-out rates are low for all arms and the teacher-derived spec is **not** better than the
task-derived one (0.03 vs 0.06, overlapping). The light 5.2 cm cube can also be tipped by a side push with the pad's friction, which is why
goal-only lands a 0.69 plan on one seed and the mirrored teacher is no longer at zero: the feasible set is wider for a light object, and
the advantage of demonstration-derived constraints shrinks with it. So the cross-size result (8.7 cm, 0.30 kg: teacher > task, p = 0.01
paired) is a case where the student's object makes the problem *harder* than the teacher's, and the constraints matter there; it is not an
in-distribution advantage. Both tables go on the page.

## Yaw 90° with wall, teacher arms re-derived from the table-top pivot-turn 9625 (P2i, CPU, 64 × 6; started 21:52)
Seed 0 (22:01): teacher V **0.91**, teacher V+M 0.16, teacher **W+V+M 0.94** (median error 8°), mirrored 0.03 — against goal-only 0.91 and the
airborne-synthetic-teacher arms 0.62 / 0 / 0 on the same seed. With a demonstration that actually pushes the object on the table, the
teacher's M and drift bound no longer remove the working plans: the pivot-turn's contact schedule (index drives, thumb pivots, table supports)
is compatible with a two-push turn. Four seeds to go before any claim.
Seeds 1–3 (22:09–22:26): teacher V 0.97 / 0.22 / 0.34, V+M 0.00 / 0.69 / 0.00, W+V+M 0.00 / 0.50 / 0.00, mirrored 0 / 0 / 0. The two W+V+M "zeros"
end 7° and 3° from the goal with the cuboid inside the region and no tilt: they fail only the **still** test — the 200-step horizon ends
before the gentle plan has retreated and the object settled (`still` 0.09 and 0.59). **Re-evaluated at 320 steps the same plans succeed on
32 / 32 held-out starts (1.00 / 1.00; `cpu_heldout.py --steps 320`).** The force-bounded W arm plans slower pushes, and the evaluation
horizon truncates them: an artefact of the protocol that penalises exactly the constrained arms. All yaw arms (goal-only, task W+V+M, the
9625 teacher arms, mirrored) are re-evaluated at 320 steps on the same held-out starts (`jobs/horizon_yaw.txt`), reported next to the
200-step numbers; the 200-step table stays as the protocol result.

Five seeds with the table-top teacher 9625 (200-step protocol, 22:36), next to the same seeds' task / goal-only arms:

| arm | source | seeds with a planning success | held-out mean [Wilson 95 %] | per seed |
|---|---|---|---|---|
| goal_only | – | 5 / 5 | 0.53 [0.36, 0.69] | 0.91 / 0.97 / 0.22 / 0.34 / 0.22 |
| V | 9625 | 5 / 5 | 0.53 [0.36, 0.69] | 0.91 / 0.97 / 0.22 / 0.34 / 0.22 |
| V+M | 9625 | 3 / 5 | 0.17 [0.07, 0.32] | 0.16 / 0.00 / 0.69 / 0.00 / 0.00 |
| W+V+M | 9625 | 4 / 5 | **0.29** [0.16, 0.45] | 0.94 / 0.00 / 0.50 / 0.00 / 0.00 |
| W+V+M | synthetic airborne teacher | 2 / 5 | 0.00 | 0 / 0 / 0 / 0 / 0 |
| W+V+M | task description | 4 / 5 | 0.00 | 0 / 0 / 0 / 0 / 0 |
| mirrored 9625 W+V+M | – | 2 / 5 | 0.01 | 0 / 0 / 0 / 0 / 0.03 |

With a pushing demonstration the W+V+M arm goes from 0.00 to 0.29 at the 200-step protocol (two of its zeros are horizon-truncated gentle
plans that succeed 32 / 32 at 320 steps, see above), V+M from 0.00 to 0.17; the mirrored spec stays at 0.01. The table-top teacher's M
(index drives, thumb pivots, table supports, two short turns) is compatible with the student's two-push turn; the airborne and the
task-written M were not. Teacher V equals goal-only: V alone is the goal's own axis. The 320-step re-evaluation of all arms follows.

## Yaw 90° with wall at a 320-step horizon (same plans, same 32 held-out starts per seed; 23:05) — the fair yaw table
| arm | source | 320-step held-out mean [Wilson 95 %] | per seed | 200-step mean |
|---|---|---|---|---|
| goal_only | – | 0.85 [0.68, 0.93] | 1.00 / 1.00 / 1.00 / 0.94 / 0.31 | 0.53 |
| V | 9625 (= goal-only's plans) | 0.85 | same | 0.53 |
| V | task | 0.62 [0.45, 0.77] | 0.91 / 0.53 / 0.69 / 0.38 / 0.59 | 0.47 |
| V+M | 9625 | 0.39 [0.23, 0.55] | 1.00 / 0.00 / 0.94 / 0.00 / 0.00 | 0.17 |
| **W+V+M** | **9625 (table-top pivot-turn)** | **0.96 [0.84, 0.99]** | 0.97 / 1.00 / 0.81 / 1.00 / 1.00 | 0.29 |
| W+V+M | task description | 0.00 | 0 / 0 / 0 / 0 / 0 | 0.00 |
| W+V+M | mirrored 9625 | 0.38 [0.23, 0.55] | 0.44 / 1.00 / 0.41 / 0.03 / 0.00 | 0.01 |

Reading. The horizon mattered for every arm (goal-only 0.53 → 0.85), most for the force-bounded W+V+M plans (0.29 → 0.96), which push more
gently and need the extra 6 s to settle. With the table-top teacher and the fair horizon, **the teacher-derived W+V+M arm is the best yaw
arm: 0.96 vs 0.85 for goal-only (per seed ≥ goal-only on 4 of 5, overlapping intervals) and vs 0.00 for the task-derived W+V+M — the same
LP, the same candidate family, only the demonstration-derived M and drift bound differ**. The mirrored spec at 0.38 shows part of the gain
is the LP prior itself; the rest (0.38 → 0.96) is the demonstration's side and schedule. So on the yaw task H2 holds in the sense that
matters: a non-prehensile demonstration carries information the task description does not (task W+V+M 0.00), and the earlier yaw-negative
result was the airborne teacher plus the short horizon. Both horizons are reported; the 200-step table is the registered protocol.
GPU replicate, 180° (K = 3, 64 × 6, seeds 0–2; 22:55): all arms 0.00 on all three seeds, as on the CPU. All queues are now empty (23:00).

# Night session 2026-10-25 23:30 → 2026-10-26 (autonomous, 12 h): one demonstration → many student strategies; process-story page
Directions: teachers are non-prehensile table-top demonstrations only; show the whole method as figures and clips (how contacts are generated
for the simple gripper, how the mapping and the optimisation work); the most important visual is **one teacher demonstration transferred to
different student strategies with different effectors and fixtures**; RSS-level quality; longer-horizon multi-phase skills welcome.

Done so far (00:15):
- `DATASET_ALTERNATIVES.md`: survey of teacher sources beyond DexCanvas (HOT3D, OakInk2, TACO, DexNoMa/GD2P, DexMove, EgoDex (no object poses),
  force-glove datasets); what the pipeline needs is hand pose + object pose + mesh, forces optional.
- Page rebuilt as a process story (v21–22): §1 one demonstration → many strategies (grid video + pairs), §2 how a strategy is generated
  (constraints → candidate atlas with the LP verdict → search → execution), §3 compact findings with all tables collapsed, §4 data and next.
- New figures: `process_figures.py` (candidate atlas with LP feasibility, chosen contact, pivot edge, fixture; CEM cost / successes /
  first-success curve); contact-redistribution timeline per clip (`demo_video.py`); `compose_grid.py` (teacher left, student grid right).
- Sweep running on the CPU pool (`jobs/sweep_tumble.txt`, `jobs/sweep_yaw.txt`): tumble teacher 9611 × {jaw+ledge, jaw+wall, jaw+corner,
  spatula, knife, spoon, spatula+ledge} × 3 seeds, then turn teacher 9625 × {jaw open table, jaw corner, spatula+wall, knife+wall, spoon+wall}
  × 3 seeds at a 320-step horizon; arms teacher W+V+M and goal-only. Then `jobs/fam_tumble.txt`: a family-balanced LP prior (best two
  candidates per (kind, face) family, `--wvm-prior families`) on the tumble with ledge / wall / corner / none, to test whether the fixture
  changes the chosen strategy (with the top-8 prior the far-edge press wins everywhere because it is the cheapest LP family).
- Finding on the way: the earlier GPU-planned ledge successes (cube 0.44, bar 0.72) were 0.00 on the CPU and were top presses as well, so no
  ledge-specific strategy has been verified yet; first sweep seeds with the ledge / wall / corner / spatula are 0.00 for both arms.
00:20 — Clips: bar flipped onto its side (task W+V+M seed 2 plan, a verified start), tumble against a 1.5 cm ledge (teacher W+V+M, sweep seed 1,
held-out 0.06, verified start). Grid videos: `grid_tumble.mp4` (9611 → plain press / ledge / bar / task-derived) and `grid_turn.mp4` (9625 →
open table / wall / corner / 180° baseline). Sweep so far: jaw + ledge 0.00 / 0.06, jaw + wall 0.00 / 0.00, jaw + corner 0.00, spatula /
knife / spoon tumble 0.00 (the knife plan tumbles the planning start but no held-out start; the spatula press times out before reaching the
edge) — tool-mediated tumbles are not delivered by the current tool executor.
00:35 — Grasped-tool turn clips rendered from the earlier tool-mode plans (knife + wall goal-only 0.47 GPU, spoon + wall functional 0.31 GPU):
both replay successfully on CPU-verified held-out starts (the demo renderer now reads tool–object contacts from the solver and uses a
top-down camera for tool runs). `grid_turn.mp4` is now 1 teacher → 6 student strategies (open table, wall, corner, knife, spoon, 180° baseline).

### Effector / fixture sweep, tumble teacher 9611 (CPU, 32 × 6, 3 seeds; arms teacher W+V+M / goal-only; 00:45)
| student | seed 0 | seed 1 | seed 2 | note |
|---|---|---|---|---|
| jaw, plain table (reference, 20 seeds) | – | – | – | teacher W+V+M 18/20 seeds, 0.14; goal-only 0/20 |
| jaw + ledge | 0.00 / 0.00 | 0.06 / 0.00 | 0.00 / 0.00 | press loads the edge resting on the ledge (clip) |
| jaw + wall | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | the wall is 12 cm away: not reached by a press |
| jaw + corner | 0.00 / 0.00 | 0.12 / 0.00 | 0.03 / 0.00 | press, corner walls as stops (clip) |
| grasped spatula / knife / spoon, plain | 0 / 0 (all) | 0 / 0 | 0 / 0 | tool presses time out or tumble the planning start only |
| grasped spatula + ledge | 0 / 0 | 0 / 0 | 0 / 0 | – |
Goal-only is 0 on every fixture and effector; the LP-seeded arm finds a verified press with the ledge and the corner but not with a grasped
tool on the tumble. The tool executor's press (tip-first, lead offset) does not realise the far-edge loading reliably; tool-mediated strategies
are shown on the turn task instead, where the earlier tool-mode plans replay on CPU.
01:45 — Per the new CLAUDE.md standard, `REPORT.md` is now the authoritative research report (verdict → question → evidence → related work
→ alternatives → recommendation → decisive experiments → action plan) and the page (v29) is generated from it by `build_report_page.py`
(left TOC, executive verdict first, grid videos and figures as evidence, expandable blocks, cited links). The process-story builder is superseded.
Turn sweep (320-step horizon, teacher 9625 W+V+M / goal-only): open table seed 0 0.97; corner seed 0 1.00; tools against the wall running.

### E1 implemented and queued (01:30): robust LP ranking
`--wvm-prior robust`: each LP-feasible candidate is re-screened under 16 sampled perturbations (object pose ±3 mm, friction ±0.1, mass ±10 %,
required moment ±10 %, contact point ±3 mm on the surface) and must keep the effector's footprint inside the face (pad tip 3.2 × 1 cm for a
press, pad strip 3.2 × 6.4 cm for a side push, 2 × 1 cm for a tool tip); candidates are ranked by the fraction of samples that stay feasible,
then by force. On the cube the ranking moves from the h = 0.95 far-edge row (p_feasible 0.44: the pad overhangs the edge under a 3 mm shift)
to the h = 0.84 / 0.72 rows with |s| ≤ 0.45 (p = 1.00). Ten tumble seeds (0–9, teacher W+V+M, same seeds as the 20-seed table) run after the
sweeps (`jobs/e1_robust.txt`); the comparison is held-out success and the perturbation pass rate of the best plan vs the nominal prior.

### Effector / fixture sweep, turn teacher 9625 (CPU, 64 × 6, 320-step horizon, 3 seeds; 02:12)
jaw open table: teacher W+V+M 0.97 / 1.00 / 1.00 vs goal-only 1.00 / 1.00 / 1.00; jaw corner: 1.00 / 1.00 / 1.00 vs 0.66 / 0.84 / 0.88;
spatula + wall: 0 / 0 / 0 vs 0.50 / 0.00 / 0.41; knife + wall: 0 / 0 / 0 vs 0 / 0 / 0.28; spoon + wall: 0 / 0 / 0 vs 0.31 / 0 / 0.72.
Reading: with the pad the demonstration-derived arm is at least as good as goal-only on every fixture; with a grasped tool it is 0 on nine of
nine seeds while goal-only finds plans on five — the LP candidates / push families / M are pad-specific. Negative result, kept; tool clips on
the page use goal-only plans (spoon seed 2, spatula seed 0, CPU-verified).

### Family-balanced prior, seed 0 (02:20): ledge 0.41, corner 0.16, wall 0.00 (teacher W+V+M)
Higher than the top-8 prior on the same fixtures (ledge 0.00 / 0.06 / 0.00, corner 0.00 / 0.12 / 0.03 over three seeds), **but every chosen
plan is still a top-face press (face 4, h 0.88–0.95) and the wall-contact flags are 0 in all three**: the fixture did not change the strategy,
the broader initial population changed where the CEM converged (ledge: s −0.65, h 0.88, a press slightly inside the edge). So "the fixture
changes the strategy" is not supported by this test; what it shows is that the top-8 prior over-concentrates the first population on the
h = 0.95 row. Seeds 1–2 follow; this feeds E1 (robust ranking), which demotes that row for the same reason.
Family-balanced prior, all seeds (02:24; teacher W+V+M, 32 × 6): ledge 0.41 / 0.22 / 0.03 (top-8 prior: 0.00 / 0.06 / 0.00), corner 0.16 / 0 / 0
(0.00 / 0.12 / 0.03), wall 0 / 0 / 0 (0 / 0 / 0), plain table 0.06 / 0.12 / 0.03 (0.28 / 0.03 / 0.06 on the same seeds). Every plan is a top
press; the broader population helps with the ledge (the press that lands slightly inside the edge is the one the ledge rewards) and does
nothing elsewhere. Not a strategy change; kept as a prior-design observation feeding E1.

### Multi-phase student skill: two consecutive tumbles (flip 180° about x, K = 2, 32 × 8, 320 steps; 02:33)
seed 0: wvm_teacher_WVM 0.00 (median error 165.8°), goal_only 0.00 (median error 142.9°), 
seed 1: wvm_teacher_WVM 0.00 (median error 119.0°), goal_only 0.00 (median error 180.0°), 
seed 2: wvm_teacher_WVM 0.00 (median error 156.8°), goal_only 0.00 (median error 180.0°), 
No arm chains two tumbles: the LP seeds only the first push and the fixed two-phase CEM does not find the second far-edge press after the
cube has turned (the second phase's contact must be chosen on the rotated object). Negative; this is exactly the mode-sequence problem (E2).

## E1 result (02:42): robust LP ranking is WORSE than the nominal top-8 prior — no-go
Ten tumble seeds, teacher W+V+M, same seeds and budget: robust prior held-out **0.09** [0.03, 0.24] vs nominal **0.18** [0.09, 0.35]; seeds with a
planning success 4 / 10 vs 10 / 10; robust better on 2 seeds, worse on 8 (seed 0: 0.38 vs 0.28; seed 9: 0.09 vs 0.03; all others worse).
Chosen presses moved from h ≈ 0.90 (nominal) to h ≈ 0.82 (robust): the footprint-inside-face proxy pushed the contact 1 cm inward, where the
lever arm is shorter and the physics needs a press the pad cannot deliver cleanly. The proxy was wrong about what makes the press fragile —
the far-edge press needs the edge; what fails under ±2 mm is the pad sliding over it during loading, not the pad overhanging at rest. E1's own
go / no-go criterion (held-out ≥ 0.25 and ≥ 4 / 5 perturbations on ≥ 10 seeds) is not met → **no-go for B as implemented**; the robustness of
the edge press has to come from execution (compliant loading, a wider pad) or from a proxy that models the loading phase, not from the LP.
Perturbation of the two best robust-prior plans (e1 s0, s8; 16 starts): nominal 0.12 / 0.12, and both *improve* when the contact is shifted
2 mm toward the edge (0.56 / 0.31) — the robust proxy had moved the press away from where it works.

### Compliance diagnostic (03:05): softer arm gains do not make the press robust — they remove it
Best nominal plans (p2c seeds 3 and 8; 16 starts): nominal 0.50 / 0.62; ±2 mm 0.12–0.31; friction ±0.1 0.44–0.62; solver ×2 0.19 / 0.19;
**arm stiffness ×0.5 or ×0.25 (with or without the ±2 mm shift): 0.00 in all twelve conditions** — the pad no longer loads the edge
(contact force stays below the required moment or the press deflects). So "D: compliant execution" cannot be a gain reduction; it has to be
force-controlled loading (track a commanded contact force at the edge while the object rotates), which the current executor does not have.

### E3 in progress (03:20): planning at the 320-step horizon changes the task-derived arm
Seeds 5–7 (planned *and* evaluated at 320 steps): task W+V+M 0.88 / 0.94 / 0.00, teacher W+V+M 1.00 / 1.00 / 1.00, goal-only 1.00 / 0.44 / 0.88,
mirrored 0.00 / 0.62 / 0.03. The earlier five seeds were planned at 200 steps and only re-evaluated at 320, which left the task-derived arm at
0.00; when the planner itself scores 320-step rollouts, slow task-constrained plans get credit during the search. So the "0.96 vs 0.00"
contrast of the five-seed table overstates the demonstration's advantage on the turn; the fair comparison is this E3 set (same horizon for
planning and evaluation). Full ten seeds and the paired tests follow.

## E3 result (04:15): turn with the table-top teacher, ten seeds, planning and evaluation at 320 steps — the fair turn table
| arm | held-out mean [Wilson 95 %] | seeds with a planning success | per seed |
|---|---|---|---|
| goal_only | **0.88** [0.72, 0.95] | 10 / 10 | 1.0 / 0.44 / 0.88 / 0.91 / 1.0 / 1.0 / 0.59 / 1.0 / 1.0 / 0.94 |
| teacher W+V+M (9625) | **0.83** [0.68, 0.93] | 10 / 10 | 1.0 / 1.0 / 1.0 / 1.0 / 0.38 / 0.91 / 1.0 / 1.0 / 1.0 / 0.06 |
| task W+V+M | 0.38 [0.23, 0.55] | 8 / 10 | 0.88 / 0.94 / 0 / 0 / 0 / 0.94 / 0 / 0 / 0 / 1.0 |
| mirrored teacher W+V+M | 0.29 [0.16, 0.45] | 6 / 10 | 0 / 0.62 / 0.03 / 0.72 / 0.94 / 0 / 0 / 0.62 / 0 / 0 |

Paired sign tests: teacher vs task better on 8, worse on 2 (p = 0.055); teacher vs goal-only better on 4, worse on 3 (p = 0.50).
Reading, replacing the five-seed mixed-horizon statement: on the turn, **the demonstration-derived constraints match goal-only (no gain,
no loss) and beat the task-derived constraints** (0.83 vs 0.38, 8/10 seeds); the mirrored demonstration sits with the task spec. So on an
easy-to-start rotation the demonstration adds information beyond the task description but nothing beyond the goal itself; the earlier
"0.96 vs 0.85" came from plans searched at 200 steps and re-scored at 320, which favoured the slower constrained plans. Both tables stay in
the record; the E3 table is the one to cite.
Tool diagnosis (04:30, planning rollouts of the turn sweep): demonstration-arm tool plans start on face 0 (the LP's 0.2 N family), never touch
the wall (wall flags 0 in 9/9), peak tool force 2–12 N; the goal-only plans that generalise push face 3 into the wall at 18–68 N. Same lesson as
E1: ranking by minimal LP force selects marginal contacts. E4 (second tumble teacher 9610, ten seeds) queued.

## E4 (04:45): a second on-table tumble teacher (DexCanvas 9610, two-phase tumble), ten seeds, same seeds as the 20-seed table
teacher 9610 W+V+M: held-out mean 0.15 [0.07, 0.32], planning success 9 / 10, per seed 0 / 0.12 / 0 / 0.06 / 0.12 / 0 / 0.44 / 0.59 / 0.06 / 0.09;
mirrored 9610: 0 / 10. On the same seeds: teacher 9611 0.18, task-derived 0.075. Paired: 9610 vs task better on 5, worse on 4 (p = 0.5);
9610 vs 9611 better on 4, worse on 6. Reading: the second demonstration reproduces the direction (0.15 vs 0.075, 9/10 seeds find the press,
the mirrored spec never does) but not the paired significance the 9611 result had at twenty seeds; seeds 10–19 for 9610 queued to make the
comparison 20 vs 20.
E4 at twenty seeds (05:05): teacher 9610 W+V+M mean **0.145** [0.07, 0.32], planning success 18 / 20, mirrored 0 / 20; paired vs the
task-derived spec on the same seeds: **better on 12, worse on 4, sign test p = 0.038**; vs teacher 9611: better on 10, worse on 9 (p = 0.5).
The demonstration advantage over the task description reproduces with a second, different on-table demonstration; the two demonstrations are
indistinguishable from each other. All queues empty.

## E5 (05:30): margin-ranked LP prior (`--wvm-rank margin`) — negative on both tasks
Tumble, ten seeds, teacher W+V+M: margin ranking 0.047 (1/10 seeds find the press) vs force ranking 0.178 on the same seeds (worse on 9 of 10).
The largest-slack candidates are mid-face presses (h 0.61–0.73), where the lever is short; the far-edge press is the one that works.
Grasped tools on the turn (spatula / knife / spoon × 3 seeds, 320 steps): 0 / 9 again. Neither minimal force nor maximal margin picks the
contact that physics rewards: the tumble needs the far edge (minimal force), the tools need the wall-side face with a large force (neither).
The ranking is not the lever; next test separates the prior's concentration from the cost terms for tools.

## Tools: the failure was a measurement artefact in M (09:20)
Tool ablation seed 0 (spatula, teacher 9625): family-balanced prior W+V+M 0.00 and the V+M arm *without any prior* 0.00, where goal-only had
0.50 — so the cost terms, not the prior, reject the working plans. The working goal-only spatula plan registers 10–42 raw contact make/break
events per rollout (a grasped tool chatters on and off the surface) against the demonstration's limit of 6; debounced (a change counts only
when the new state lasts ≥ 0.25 s) the same rollouts have 2–8, and the jaw plans 4–6 (raw 6–12). M's transition limit is a mode-change
count, so the debounced count is the right measurement. Added `n_transitions_db` (env, pool metrics) and `--m-transitions debounced`
(default `raw` keeps all earlier results reproducible). Tool runs re-queued with the debounced count (`jobs/tool_db.txt`).

## D: force-regulated loading for the edge press (09:00–09:40)
`BDEX_PRESS_FORCE=<N>` (executor, opt-in): during a top press's push waypoint the follower keeps the horizontal motion and the vertical
command becomes an integrator on commanded penetration that tracks a target contact force, engaged only after first contact; the force stop
moves to the 80 N safety limit. Iterations: (1) integrator 2e-4 m/N/step, engaged before contact → slams, 300 N peaks, 0 % (all conditions);
(2) 2e-5 m/N, 4 mm cap, still engaged before contact → 82 N peaks, 0 %; (3) contact-gated but the 40 N stop still active → a transient spike
ended every push after ~16 steps, 0 %; (4) contact-gated, stop at 80 N: on a held-out start where the position-controlled press fails (91°
left), regulation at 15 N holds 10–13 N, follows the edge down while sweeping forward and tumbles the cube (4.6° left); at 8 N the cube
reaches 60° and falls back. The clean perturbation evaluation (12 / 15 / 20 N × the two best plans × the six conditions) is running.
Runs (1)–(3) are recorded in `results/logs/press-force{,2,3}.log`; their `perturb_*_pf*.json` files were overwritten by later settings.
D, clean evaluation (09:45; contact-gated regulator, integrator 2e-5 m/N/step, 4 mm cap, stop at 80 N; the two best tumble plans, p2c seeds 3
and 8, 16 held-out starts per cell; plans unchanged, only execution differs):

| condition (plan s3 / plan s8) | position control | 12 N | **15 N** | 20 N |
|---|---|---|---|---|
| nominal | 0.50 / 0.62 | 0.19 / 0.12 | 0.56 / 0.50 | 0.31 / 0.50 |
| contact +2 mm | 0.12 / 0.19 | 0.31 / 0.38 | **0.50 / 0.50** | 0.56 / 0.50 |
| contact −2 mm | 0.19 / 0.31 | 0.00 / 0.00 | 0.38 / 0.25 | 0.81 / 0.56 |
| friction −0.1 | 0.44 / 0.62 | 0.19 / 0.12 | 0.62 / 0.50 | 0.38 / 0.50 |
| friction +0.1 | 0.44 / 0.50 | 0.19 / 0.12 | 0.62 / 0.50 | 0.31 / 0.50 |
| solver iterations ×2 | 0.19 / 0.19 | 0.06 / 0.00 | **0.50 / 0.25** | 0.31 / 0.44 |
| mean of 12 cells / perturbed cells only | 0.36 / 0.32 | 0.14 / 0.14 | **0.47 / 0.46** | 0.47 / 0.49 |
| max contact force | 136 N | 159 N | 104 N | 279 N |

15 N is the operating point: the ±2 mm and solver sensitivity of the edge press drops substantially at unchanged nominal success and lower
peak force; 12 N is too weak, 20 N matches the mean but with 279 N peaks. This is the first measured robustness gain for the press, and it
comes from execution, as E1 / E5 / the stiffness diagnostic suggested. Small samples (16 starts per cell, two plans) — next: plan under
regulated execution (10 tumble seeds) and the two-tumble task with regulated presses (queued).
First debounced tool result (09:35): grasped spatula + wall, seed 0, teacher 9625 W+V+M with debounced transitions: **0.59** held-out
(raw count: 0.00; goal-only on this seed 0.50); the V+M arm without prior 0.00 (19.9° left). Remaining 8 tool runs queued.
Press comparison clip: same plan (+2 mm shift), same start: position-controlled 91° left, force-regulated 4° left (`grid_pressforce.mp4`).
Two-tumble with the repeat prior, seed 3: all arms 0 (two-tumble runs with the V-axis term queued as `mp3`).
Two-tumble with the repeat phase prior (P2-lite `mp2`, 5 seeds, K = 2, 32 × 8, 400 steps; 09:47): held-out 0.00 for every arm on every seed.
The demonstration arm executes two rotations on 2 of 5 seeds but the second one about the wrong axis (face 2 instead of the seeded face 3);
the task arm completes both tumbles on its planning start on seed 1 (7° left, first success at rollout 81) without generalising. The cost
rewarded wrong-axis rotations slightly; `mp3` adds V's axis term and runs with position-controlled and force-regulated presses.

## 2026-10-26 morning (10:00–11:10): measured fixture use, extrinsic stop tumble

**Fixture forces in the clips.** `demo_video.py` now draws object–fixture contacts (wall, corner wall, ledge, stop) from the CPU contact list
(green arrows, |impulse| × sim_freq) and writes `<clip>.json` (peak fixture force, frames in contact). A colour scan of every clip: the wall is
touched in the goal-only wall-pivot turn (`demo_yaw_cuboid_wallpivot`, 37/200 frames, ≤ 13 N; wall survey: 7/8 CPU starts at 320 steps, wall
> 1 N on 5 of the 7 successes, median peak 27 N), the spatula turn (demonstration-derived, debounced M) and the spoon turn (goal-only, ≤ 35 N).
It is **never touched** in the demonstration-derived wall turn (p2i_s0), the corner turn, the 180° turn, the knife turn, the ledge tumble and
the corner tumble — earlier captions claimed otherwise and were corrected. The functional-graph wall turn failed on its CPU start (dropped).
`grid_turn.mp4` recomposed (6 cells, labels state wall use); `compose_grid.py` now decodes clips one at a time with ffmpeg (parallel imageio
readers timed out while the CPU was saturated).

**Stop scene.** `configs/contact_redistribution/cube_stop.yaml`: 5 × 5 mm stop 4.5 mm beyond the cube_dc1 +y face, start noise [0.02, 0.003];
`--config`, `--require-fixture` (M), per-axis start noise, `ledge_thickness`. Smoke and families-prior runs: 0 for every arm (plans press the
top or push the cube into the stop without tipping). Direct sweep of a face-3 push (`stop_sweep2`, 27 settings × 3 starts): h 0.55–0.75,
dist 0.13–0.15, elevation 0.15–0.40 tip the cube on 3/3 starts (stop 6–14 N); flat (elev 0) or short pushes fail.
Two planner causes: (1) LP drag coupling f_z ≤ −1.25 N for side pushes makes every face-3 push infeasible — wrong for a rising pad →
`--lp-rising-push` (face-3 family: 0 → 45 feasible candidates); (2) the families prior shared one Gaussian, sampling pushes with a press's
h ≈ 0.95 and delta clipped at 1 rad → `--wvm-prior mixture` (per-family Gaussians updated from per-family elites).
Mixture prior without rising push (stopmx_rf s0, s1): teacher 0.00 / 0.03 (still top presses).

**E6 stop tumble, rising-push LP + mixture prior, seeds 0–4, 32 × 6 per arm, 32 held-out (CPU):**
| arm | fixture required | per seed | mean [Wilson, pooled] | face-3 plans |
|---|---|---|---|---|
| teacher 9611 W+V+M | yes | 0.219 / 0.750 / 0.438 / 0.969 / 0.812 | 0.638 [0.56, 0.71] | 5/5 |
| task W+V+M | yes | 0.000 / 0.375 / 0.000 / 0.031 / 0.250 | 0.131 [0.09, 0.19] | 4/5 |
| teacher 9611 W+V+M | no | 0.906 / 0.750 / 0.875 / 1.000 / 0.000 | 0.706 [0.63, 0.77] | 4/5 |
| task W+V+M | no | 0.906 / 0.000 / 0.969 / 0.000 / 0.000 | 0.375 [0.30, 0.45] | 2/5 |
| goal-only | – | 0.000 / 0.000 / 0.625 / 0.875 / 0.875 | 0.475 [0.40, 0.55] | 4/5 |
Paired teacher vs task: required 5/0 (p = 0.0625), not required 2/1/2 ties (p = 1.0), pooled 7/1 (p = 0.070). Stop used on 100 % of held-out
starts by every face-3 teacher plan; peak stop forces 23–81 N (held-out max). Best plan rendered: `demo_tumble_stop.mp4` (rf s3, stop in
contact 122/163 frames, ≤ 19 N); `grid_tumble.mp4` recomposed (press, stop push, bar, task press; ledge / corner cells removed).
Seeds 5–14 of both variants queued first in `jobs/master.txt`.

**Other queues (partial; oomd killed knife s1, spoon s1, spatula s2, knife s2 and mp3_pos_s1b at 10:13–10:23 with 5 pools running;
consolidated into one master queue, ≤ 2 jobs).** Two tumbles mp3 (repeat prior + V axis, position control): s0 task 0.156 (first success on
this task), teacher 0, goal-only 0; s3 all 0; s2 teacher 0 (task / goal-only pending). Regulated planning pf15, seeds 0–6: teacher
0.031 / 0 / 0.219 / 0.188 / 0.156 / 0.125 / 0.125 (mean 0.12), task 0.188 / 0.062 / 0.25 / 0.031 / 0.062 / 0.031 / 0.094 (0.10).
Debounced tools: spatula s1 0.00. A 10:00 edit dropped `import os` from the env module for ~3 min and crashed mp3 s1 / s2 and two renders;
all re-queued.
**E6 extended to 15 seeds per variant (12:15).** With the fixture requirement: teacher 0.7125 [0.67, 0.75], 15/15 face-3 plans; task 0.2125
[0.18, 0.25], 12/15; goal-only 0.585 [0.54, 0.63], 13/15; teacher vs task 13/1/1 (p = 0.0018); teacher vs goal-only 10/5 (p = 0.30).
Without: teacher 0.719 [0.68, 0.76], 14/15; task 0.206 [0.17, 0.24], 6/15; teacher vs task 12/1/2 (p = 0.0034); vs goal-only 10/5 (p = 0.30).
Pooled teacher vs task 25/2/3, p = 5.6e-6. Per-seed values in `results/wvm/stop_summary.json`. Figure: `results/wvm/fig/tumble_jaw_stop/`.

## 2026-10-27: DexCanvas hand replay joint-order bug (affects every teacher replay rendered before today)
SAPIEN orders the MANO URDF's active joints breadth-first (all abductions, then all flexions); the dataset's `urdf_dof` follows the URDF file
order (`assets/manifest.json` joint_names, as in the official `replay/urdf_kinematics.py`). `demo_video.py` and `render_gallery.py` passed the
dataset order straight to `set_qpos`, so every finger joint received another joint's angle (wrist pose was correct). Measured on 22
trajectories: dataset contact points lie 0.1–4 mm from the posed object surface (object poses were right); distance from contact points to the
rendered hand surface, median: 4–45 mm with the bug, 0.3–4.5 mm with name-mapped joints; hand penetration into the object, median of the
per-frame maximum: up to 9 mm with the bug, ≤ 0.5 mm with the fix except traj_00000171 (5 mm, present in the data). Fixed in both renderers;
all eight hand shapes and the official replay code are now on disk. The research page's teacher halves (demo_*.mp4, grids) and the
DexCanvas gallery before 18:40 show scrambled fingers; contact points, forces and object motion in them were correct, and no planner input
used the URDF hand (constraints come from object poses and dataset contacts).

## 2026-10-26 20:40 – 2026-10-27 08:45: geometry-general contact transfer (GCT) stage

New stage with its own report, log and page (`docs/gct/REPORT.md`, `docs/gct/RESULTS_GCT.md`, https://claude.ai/artifact/3UtTTLpcHbiRZeUN94XTPv);
method in `METHOD.md` §11. Teachers: DexCanvas 9611 (cube tumble), 82452 (cylinder pick-swing-place), 94789 (bowl drag and rim tilt) and a human video
(ball 360° turn, `video/inhand-reorient.mp4`). 11 student embodiments per teacher (jaw with and without grasping, mounted spatula / hook / rod, wall,
corner, 6 mm stop), up to five execution variants, 12 held-out starts per plan, scored against the teacher's object trajectory (DTW pose error; strict =
largest error ≤ 5 cm and 30°).

- Students with ≥ 6/12 strict successes: cube 6 (jaw grasp 12/12, rod in a corner 10/12, pushes with a wall 9/12, hook 8/12, spatula with a wall 7/12,
  hook with a wall 6/12); bowl 2 (both by grasping; pushing and tool students pass the mean-error criterion — up to 12/12 — but never tilt the bowl,
  largest error 35–58° against the 55° tilt); cylinder 2 (jaw grasp 11/12, jaw with a wall 9/12); ball 0 (jaw grasp-and-twist 4/12 under the
  mean-error criterion: follows the full turn, ends 18–21° off against a 15° tolerance).
- Information ablation (force-regulated, long budget; seed 0 complete, seed 1 running): on the teachers whose path the goal does not imply (ball,
  cylinder, bowl) the goal-only planner never reproduces the motion (0/108 strict rollouts, 0/9 plans), the teacher's trajectory does (V 23/108, 2/9
  plans); M adds nothing measurable, W lowers it (13/108). On the cube the goal pose nearly fixes the path and goal-only is as good. Video teacher: jaw
  student 4/12 with the planner-found wrench, 0/12 with the video's Newton–Euler wrench as a target.
- Bugs found and fixed during the stage: read-only trimesh arrays in SciPy (grasp runs crashed), episode budget cut off lagging rollouts (ball 14/15,
  cylinder 12/14, bowl 6/13 nominal rollouts — long budget from 00:30), mean-error success hid skipped excursions (strict criterion added),
  systemd-oomd killed jobs when parallel queues overlapped (parallel ≤ 3 × 4 workers from 07:45).
- User feedback 07:00–08:30 and response: wrong MediaPipe fingertips on the ball overlay (replaced by rim-skin fingertip contacts); students whose tool
  never touches the object shown as strategies (demo now shows only working plans); bowl hidden by the arm (three-camera view selection); wish for
  non-prehensile cylinder and bowl strategies with walls / tools. Non-prehensile cylinder: 0/12 in every variant so far (fitted walls, reference projected
  onto wall or table, merged segments, in-place swing) — without a grasp the cylinder cannot be carried, and once tipped it rolls away. Non-prehensile
  bowl with the whole-motion cost and a fitted wall: running.
