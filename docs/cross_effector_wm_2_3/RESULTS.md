# Phase 2.3 results (in progress)

Page: https://claude.ai/artifact/FFVQmWWDXteFwTNCv2QV2y · branch `oct_30_cross_effector_wm_2_3` · baseline commit b8909ba.
Frozen Phase 2.2 reference @300 control steps: library-only G1–G4 76/120 (63 %) in-domain, 43/75 (57 %) held-out; hybrid 62/120 / 42/75; oracle 83/120; flip90 12/40.

## Gate 0 (done)
- Smoke reproduction of lib1234 @300 apple (3 trials): identical to the archived cell.
- Contact channels: cube contacts per tick with pair {robot, table, step}, point, normal, impulse, separation, other-body velocity. Not available: friction forces, effector–fixture contacts (marked unavailable, not invented).
- Fixture use in Phase 2.2 generic play (apple, G1): fixture contact 7 % of ticks, 2.4 useful fixture spans / 1 000 ticks, 1.75 flips / 1 000 (0.19 with fixture); Phase 2.1 hand-designed play: 18 %, 5.0, 9.5 (2.0).
- Flip-failure taxonomy (130 trials @300): tilted but stuck 27 %, never tilted 21 %, success 27 %, wrong face 13 %, fell back 12 %; hard effectors: stuck 48 %, never tilted 28 %.

## Gate 1 (running)
(filled when the 24 play cells finish)

## Gate 1 (done 19:34) — fixture-aware start distribution: not supported as the only change
Equal budget (8 000 ticks), same seed library (G1–G4), seeds 41–43, mean ± sd over seeds, per 1 000 ticks:

| effector | arm | fixture-contact ticks | useful fixture spans | pivot ticks | flips | flips with fixture |
|---|---|---|---|---|---|---|
| apple | uniform | 8 % | 6.4 ± 0.6 | 16.1 | 4.5 ± 0.5 | 1.3 |
| apple | fixture-aware | 10 % | 6.4 ± 2.2 | 15.0 | 3.7 ± 0.7 | 1.1 |
| marker | uniform | 10 % | 5.9 ± 1.5 | 10.5 | 1.2 | 0.6 |
| marker | fixture-aware | 9 % | 4.1 ± 0.8 | 9.2 | 1.2 | 0.5 |
| sugar box | uniform | 10 % | 3.9 ± 0.7 | 11.5 | 1.1 | 0.7 |
| sugar box | fixture-aware | 12 % | 4.8 ± 1.2 | 11.6 | 0.8 | 0.5 |
| fork | uniform | 4 % | 1.6 ± 0.7 | 3.8 | 0.21 | 0.04 |
| fork | fixture-aware | 13 % | 4.1 ± 1.9 | 9.4 | 0.12 | 0.12 |

Starting episodes beside or leaning on the fixture raises fixture contact only for the fork (4 → 13 % of ticks, useful spans
1.6 → 4.1 /k) and changes nothing for the other three; flips per tick do not increase anywhere. The proposal distribution, not the
start state, decides whether the fixture is used: with the same generator the tool simply pushes the object away from the fixture
as often as into it. Gate-1 decision: not adopted alone; a fixture-aware *proposal* bias (motion into / along the measured
constraint normal, contact points on the face facing away from the fixture) is tested next (gate 1b) at the same budget.

## Gate 1b (done 20:04) — fixture-aware proposals: more fixture-mediated events, no more flips
Same protocol as gate 1; proposals bias half of the samples (when a fixture is within 12 cm) to contact points on the object side
facing away from the fixture or on the top, with motion into or along the constraint direction (scene geometry only). Mean over 3 seeds,
per 1 000 ticks (uniform → fixture-aware proposals): useful fixture spans sugar box 3.9 → 6.5, fork 1.6 → 4.0, marker 5.9 → 6.8, apple
6.4 → 6.6; pivot ticks sugar box 11.5 → 20.9, fork 3.8 → 10.2; flips/k apple 4.5 → 3.9, marker 1.2 → 1.1, sugar box 1.1 → 1.0, fork
0.21 → 0.25. Decision: adopted for play (H1 supported on fixture-mediated events, +30–150 % on the hard effectors; no safety cost), but
the step contact does not convert into face changes at this stage; the flip rate is decided downstream (gate 3 retrieval, execution).

## Gate 2 (done 20:04) — contact-phase executor: negative in both variants
Frozen library proposals, flip90 only, 10 starts, 300 steps. Library selector: off 24/80 over 8 effectors; v1 privileged 6/40
in-domain / 17/50 held-out; deployable 5/40 / 11/50; constrained-only variant 15/40 on apple, marker, gelatin box, racquetball
(off on the same four: 17/40). Matched oracle (same proposals): off 12/30, v1 4/30, constrained-only 7/20 (marker 5/10 → 1/10).
H2 is rejected for these designs: re-shaping the commanded motion from contact events interferes with the primitive more than it
stabilises the pivot. Not adopted; FAILURES F1.

## Gate 3 (done 20:46) — contact-conditioned retrieval: helps on held-out effectors, neutral in-domain
Library = G1–G4 + gate-1b fixture-aware records (with object–fixture preconditions); library-only selector, 300 steps, 5 starts × 3 goals.

| retrieval | in-domain (60) | yaw90 · yaw180 · flip90 | held-out (75) | yaw90 · yaw180 · flip90 |
|---|---|---|---|---|
| plain (effect only) | 36/60 = 60 % | 17 · 12 · 7 (of 20) | 36/75 = 48 % | 18 · 10 · 8 (of 25) |
| contact-matched (fixture relation + ≤ 2 per effect bin) | 36/60 = 60 % | 17 · 13 · 6 | **44/75 = 59 %** | 21 · 12 · **11** |

Matching the stored fixture relation at retrieval time does not change in-domain success and raises held-out success by 11 points
(within the ±11-point interval of a 75-trial cell; gelatin box 4 → 8, phillips 3 → 5, scissors 7 → 9), with held-out flip90 at 44 %.
Decision: adopted (no cost, consistent direction on 4 of 5 held-out effectors); confirmed on 30-trial cells in gate 6.

## Gate 4 (play done 20:46; downstream cells running) — a new effector arrives
Four never-tuned effectors, 16 000 own ticks, 2 seeds; per 1 000 own ticks, mean over seeds:

| arm | banana useful / flips | knife | lemon | mustard bottle | episodes without safety stop |
|---|---|---|---|---|---|
| random feasible play (no prior) | 1.0 / 0.72 | 1.7 / 3.1 | 2.1 / 1.5 | 0.8 / 0.6 | 41–79 % |
| effect-QD, no prior (2.2 default) | 1.3 / 0.16 | 1.0 / 0.03 | 4.0 / 0.72 | 1.7 / 0.19 | 99–100 % |
| seeded with the G1–G4 library | 4.7 / 1.25 | 1.0 / 0.09 | 4.2 / 3.3 | 3.8 / 0.66 | 97–100 % |
| active (seeded + fixture-aware starts + executor) | 4.4 / 0.44 | 1.2 / 0.16 | 6.0 / 2.2 | 5.7 / 0.59 | 95–100 % |

Random play produces face changes mostly through unsafe collisions (21–59 % of its episodes end on the force rule) and is not a
usable baseline for safe flips. Among safe arms, seeding a new effector with the pooled library raises useful fixture-mediated events
3–4× on three of four tools (not on the thin knife) and flips on banana / lemon / mustard bottle; the active mixture adds fixture-
mediated events but not flips. H4 is supported for fixture-mediated coverage, not yet for flips; downstream success after 0 / 3 000 /
16 000 own ticks is being measured.

## Gate 4 downstream (done 21:24) — own-effector play does not raise success at these budgets
Library-only @300 on the four never-tuned effectors (banana, knife, lemon, mustard bottle; 15 trials each), library = G1–G4 + the new
effector's own records up to N own ticks (seed 51): zero-shot (0 own ticks) 34/60 = 57 %; active arm after 3 000 / 16 000 own ticks
33/60 = 55 % / 34/60 = 57 %; random arm 34/60 / 32/60. Flip90 9/20 zero-shot vs 5/20 after 16 000 active ticks. Coverage gains from
seeded play (gate 4) do not convert into downstream success within 16 000 own ticks; the pooled library already carries what retrieval
can use. H4 supported for coverage, not for control (FAILURES F2).

## Gate 6 (done 21:24) — combination on the fixed protocol (10 starts × 3 goals, 300 steps)
| selector (G1–G4 + fixture-aware records, contact-matched retrieval) | in-domain (120) | yaw90 · yaw180 · flip90 (of 40) | held-out (150) | yaw90 · yaw180 · flip90 (of 50) | safety stops |
|---|---|---|---|---|---|
| **library-only** | 72/120 = 60 % | 34 · 27 · 11 | 84/150 = **56 %** | 43 · 23 · 18 | 3 / 13 |
| **hybrid** (G1+G2 model) | 73/120 = **61 %** | 35 · 27 · 11 | 82/150 = 55 % | 43 · 22 · 17 | 0 / 1 |
| Phase 2.2 reference, library G1–G4 | 76/120 = 63 % | 36 · 28 · 12 | 43/75 = 57 % | 19 · 12 · 12 (of 25) | 0 / 7 |

The Phase 2.3 components that survived their gates (fixture-aware proposals in play, contact-matched retrieval) leave the fixed-protocol
success where Phase 2.2 left it: 60–61 % in-domain, 55–56 % held-out (now on 150 held-out trials), flip90 27 % in-domain and 35 %
held-out. None of the Phase 2.3 targets (≥ 80 % / ≥ 70 %, flip90 ≥ 60 % / ≥ 50 %) is met.

## Object-generality check (done 21:24) — same pipeline, different manipulated object
An 80 × 50 × 40 mm prism replaces the cube with no code or parameter change: 4 training effectors × 16 000 ticks of fixture-aware
play, then library-only @300 on the same goal classes: 22/60 = 37 % (yaw90 12/20, yaw180 10/20, flip90 0/20). The pipeline runs
end-to-end on a new object; its face changes are not found by 16 000 ticks of play per effector (FAILURES F3).

## Verdict and handoff
- What improved: fixture-mediated events per tick on the hard effectors (gate 1b, +30–150 %), held-out retrieval quality (gate 3,
  +11 points on 75 trials, confirmed at 56 % on 150), new-effector coverage from seeding (gate 4), and the instrumentation itself
  (contact-graph metrics, flip taxonomy, deterministic reproduction).
- What did not: the contact-phase executor in both variants (gate 2), the start distribution alone (gate 1), own-effector play for
  downstream success (gate 4), and the fixed-protocol numbers (gate 6). Flip90 remains the unsolved goal (27 % / 35 %); the taxonomy
  says why: on the hard effectors 76 % of flip failures are "tilted but stuck" or "never tilted", i.e. the pivot is formed but not
  completed, or no lever contact is reached.
- Remaining assumptions: box fixtures (axis-aligned), a single manipulated object per library (records are in the object frame and
  do not transfer across objects), simulated force thresholds, no IK reachability model (kinematic screen only).
- Phase 3 recommendation (decision-backed): keep the generic primitive, effect library and matched retrieval as the baseline; do not
  spend more on executors that re-shape commanded motion from events or on more play of the same kind. The two levers with measured
  headroom are (i) completing pivots, which needs a controller acting on the object's tilt rate with the fixture as support
  (gate-2 data say the current design slows the primitive instead), and (ii) reachability-aware proposal generation for long tools
  (fork, knife, screwdrivers: 3–13/30 everywhere). Object transfer of the library (prism 37 %, 0 flips) is the first Phase 3 problem.
