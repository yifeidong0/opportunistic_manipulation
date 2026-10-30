# Phase 2.2 results — generic contact primitives, effect-indexed experience (2026-10-30)

Page: https://claude.ai/artifact/HjXExa98wYLi2rbb97HUK9 · branch `oct_30_cross_effector_wm_2_2` · tables: `RESULTS_TABLES.md` (generated) ·
run log `RUN_LOG.md` · negative results `FAILURES.md` (F1–F7) · literature `RELATED_WORK_CROSS_EMBODIMENT.md`.
All numbers are measured in the simulator (xArm7 + gripper holding a YCB object, 57 mm cube, 15 mm step); protocol as Phase 2/2.1:
held-out starts × {yaw90, yaw180, flip90}, success = goal error ≤ 30° held 3 ticks. 15-trial cells have Wilson 95 % intervals of
about ±20 points, 120-trial cells about ±8 points. "OURS" = generic contact-screw proposals + effect-library retrieval (+ optional
ensemble world model), planner v3. FINAL-CELL NUMBERS ARE FILLED IN SECTION 1b WHEN THE LAST QUEUE FINISHES.

## 1. Executive summary
**Targets: in-domain ≥ 80 %, unseen effectors ≥ 50 %. Reached: the unseen-effector target from a 300-action budget on (56 % zero-shot
at 300, 65 % at 400, 72 % at 600); not the in-domain target (52 / 62 / 65 % at 300 / 400 / 600; oracle ceiling 69 % at 300). Like-for-like with Phase 2.1
at 200 actions: in-domain 32 → 37 %, zero-shot 27 → 44 %. Full final tables in 1b.**

What worked (measured):
- **One generic primitive instead of hand-designed families.** A parametrised contact screw (surface point, tilted approach, effector
  face, post-contact linear + angular motion, depth, second leg: continue / maintain measured environment contact / release and
  re-contact), all in the object frame, kinematically screened only. Effects are measured and binned, never declared. Flips, large
  rotations and fixture contacts emerge in play without a flip primitive (G1: apple 23 face changes / 271 primitives; 15 effectors in
  3–4 min each for 16 000 ticks).
- **Experience as an effect-indexed library.** Goal-directed retrieval of records whose measured effect, re-instantiated at the current
  pose, reduces the goal error (matched on gravity direction and object–fixture contact state; records that did nothing are excluded
  for the rest of the episode). More records help monotonically: G1 library (3.9 k records) 20–27 %, G1+G2 (12.1 k, de-duplicated)
  45 % in-domain; zero-shot on unseen effectors 40 %.
- **Zero-shot transfer improved**: 27 % → 40–41 % on the five never-seen effectors, with the library pooled over the 15 training
  effectors and the shared model; a 3 000-tick calibration play on the unseen effector did not add anything (33–37 %).
- **GPU training** of the shared ensemble world model (17× faster than CPU): 7 × 512 models on 0.4–0.6 M transitions in 40 min;
  held-out 5-step rotation error 1.6–2.2° (Phase 2.1: 2.8°).
- **Execution safety**: a generic force reflex (back off above 45 N) removed the 80 N safety stops that ended 15–18 % of Phase-2.2-v1
  trials (now 0 of 120).

What did not work (kept, FAILURES.md):
- The world model as selector adds little over the library prior: true model-only 18/60, hybrid 21–22/60, library alone 27/60 with the
  same records (F6 corrected the earlier "model-only" cells, which were hybrids). Flip-event recall of the fine-tuned model on the
  Phase 2.1 test pass: 68 % (2.1: 70–75 %).
- **flip90 is the unsolved third of the protocol**: 2/40 for every selector in the 30-trial cells, oracle included; geometry-derived
  lever-arm proposals (tipping direction, pivot edge, fixture as pivot block) did not help (F7); the only thing that raised flips was
  the larger library (oracle on apple 4/5 flip trials with G1+G2 records).
- Effect-space quality-diversity exploration ≈ random generic sampling (F2); a learned parameters→effect model is not predictive (F4);
  two planner heuristics (stall at any waypoint, no-progress abort) hurt and were withdrawn (F5, v4).
- Long-horizon goals (flip180, flip90+yaw90, 400 actions): hybrid 5/30, oracle 3/30.
- Hard effectors: sugar box and fork stay at 7–27 % for every selector including the oracle (tool-orientation reachability: most side
  contacts of a long box-shaped tool are unreachable; diagnostic in RUN_LOG 10:4x).

Verdict on the research question (H1–H5 in PLAN.md): H1 supported (generic primitive raises the oracle ceiling on the effectors it
can reach and removes task-specific design); H2 not supported (QD ≈ random); H3 partly supported (effect-indexed retrieval is the
best selector; the model adds little); H4 weak (seeding helps coverage on one effector, few-shot calibration does not help control);
H5 not supported (effect model not predictive). Budget matters: 300 actions gives 45 % for the hybrid vs 37 % at 200.

## 1b. Final-protocol cells (measured 13:22; 10 starts × 3 goals = 30 trials per effector, OOD 5 starts × 3 goals per effector)
| selector | budget | sugar box | apple | fork | marker | **in-domain total** | yaw90 · yaw180 · flip90 |
|---|---|---|---|---|---|---|---|
| **OURS hybrid** (G1+G2 model + G1+G2 library) | 600 | 18/30 | 26/30 | 14/30 | 20/30 | **78/120 = 65 %** | 34/40 · 34/40 · 10/40 |
| **OURS hybrid** (G1+G2 model + G1+G2 library) | 400 | 17/30 | 25/30 | 12/30 | 20/30 | **74/120 = 62 %** | 35/40 · 29/40 · 10/40 |
| oracle ceiling (G1+G2 library) | 300 | 20/30 | 23/30 | 18/30 | 22/30 | 83/120 = 69 % | 38/40 · 34/40 · 11/40 |
| **OURS hybrid** (G1+G2 model + G1+G2 library) | 300 | 17/30 | 21/30 | 10/30 | 14/30 | **62/120 = 52 %** | 36/40 · 20/40 · 6/40 |
| **OURS hybrid, G1+G2+G3 library** (24 k records) | 300 | 15/30 | 26/30 | 13/30 | 14/30 | **68/120 = 57 %** | 33/40 · 27/40 · 8/40 |
| OURS library only, G1+G2+G3 library | 300 | 14/30 | 20/30 | 12/30 | 20/30 | 66/120 = 55 % | 31/40 · 27/40 · 8/40 |
| **OURS library only, G1–G4 library** (37 k records) | 300 | 17/30 | 27/30 | 14/30 | 18/30 | **76/120 = 63 %** | 36/40 · 28/40 · 12/40 |
| OURS hybrid, G1–G4 library | 300 | 15/30 | 25/30 | 11/30 | 20/30 | 71/120 = 59 % | 37/40 · 24/40 · 10/40 |
| OURS library only, G1–G5 library (50 k records) | 300 | 19/30 | 25/30 | 11/30 | 21/30 | 76/120 = 63 % | 37/40 · 28/40 · 11/40 |
| OURS library only | 300 | 12/30 | 15/30 | 9/30 | 16/30 | 52/120 = 43 % | 24/40 · 21/40 · 7/40 |
| OURS library only | 200 | 12/30 | 10/30 | 8/30 | 14/30 | 44/120 = 37 % | 25/40 · 14/40 · 5/40 |
| OURS hybrid (G1 model, G1 library) | 200 | 6/30 | 15/30 | 6/30 | 14/30 | 41/120 = 34 % | 29/40 · 10/40 · 2/40 |
| oracle ceiling (G1 library) | 200 | 8/30 | 21/30 | 7/30 | 16/30 | 52/120 = 43 % | 32/40 · 18/40 · 2/40 |
| Phase 2.1 best (hand-designed primitives, hybrid) | 200 | — | — | — | — | 19/60 = 32 % | — |

| selector (never-seen effectors, zero-shot) | budget | tuna can | gelatin box | scissors | phillips | racquetball | **total** |
|---|---|---|---|---|---|---|---|
| **OURS hybrid** | 600 | 12/15 | 13/15 | 9/15 | 8/15 | 12/15 | **54/75 = 72 %** |
| **OURS hybrid** | 400 | 13/15 | 12/15 | 7/15 | 6/15 | 11/15 | **49/75 = 65 %** |
| **OURS hybrid** | 300 | 9/15 | 10/15 | 6/15 | 7/15 | 10/15 | **42/75 = 56 %** |
| OURS library only | 300 | 10/15 | 9/15 | 5/15 | 3/15 | 12/15 | 39/75 = 52 % |
| **OURS library only, G1+G2+G3 library** | 300 | 10/15 | 14/15 | 7/15 | 6/15 | 13/15 | **50/75 = 67 %** (flip90 10/25) |
| OURS library only, G1–G4 library | 300 | 8/15 | 8/15 | 7/15 | 7/15 | 13/15 | 43/75 = 57 % (flip90 12/25; 7 safety stops) |
| OURS hybrid, G1–G4 library | 300 | 12/15 | 9/15 | 6/15 | 4/15 | 11/15 | 42/75 = 56 % |
| OURS library only, G1–G5 library | 300 | 12/15 | 8/15 | 6/15 | 5/15 | 12/15 | 43/75 = 57 % (flip90 12/25) |
| OURS hybrid | 200 | 8/15 | 8/15 | 4/15 | 4/15 | 7/15 | 31/75 = 41 % |
| OURS library only | 200 | 8/15 | 7/15 | 6/15 | 2/15 | 10/15 | 33/75 = 44 % |
| Phase 2.1 best (zero-shot) | 120 | — | — | — | — | — | 20/75 = 27 % |

Reading. (1) **The unseen-effector target (≥ 50 %) is met from the 300-action budget on: 56 % zero-shot at 300 (Wilson 95 % ≈ 44–67 %),
65 % at 400, 72 % at 600 (≈ 61–81 %); 44 % at 200; Phase 2.1 was 27 %.** (2) **The in-domain target (80 %) is not met: 52 / 62 / 65 %
at 300 / 400 / 600 actions** (65 % ≈ 56–73 %), against an oracle ceiling of 69 % at 300; yaw90 is at 85–90 %, yaw180 reaches 85 % at
600 actions, flip90 stays at 25 %: the flip goal alone caps the protocol near 75 %. Success rises with budget (37 → 52 → 62 → 65 %) and
flattens between 400 and 600, so the remaining gap is capability (flips, hard effectors), not attempts. (5) **Library growth is the
strongest single lever measured**: adding a third generic play pass (G3, 15 × 16 000 ticks, 3–10 min each; 24 k records in all) raised
the library-only selector at 300 actions from 43 % to 55 % in-domain and from 52 % to 67 % zero-shot, and the hybrid from 52 % to 57 %;
flip90 doubled (3/40 → 8/40 in-domain, 10/25 zero-shot). A fourth and a fifth pass (37 k, 50 k records) gave 43 → 55 → 63 → 63 % in-domain
(library only, 300 actions; flip90 30 %), and 52 → 67 → 57 → 57 % zero-shot: the library curve flattens at four passes with this
play distribution. Each pass costs under an hour of CPU. The library, not the model, is what scaled today; the next gain needs a
different play distribution (flip-rich, fixture-rich starts) or contact-phase feedback, not more of the same records. (3) With the larger budget the world model earns its
place: hybrid 52 % vs library alone 43 % in-domain, 56 % vs 52 % zero-shot; at 200 actions the two are within noise. (4) The
budget is 300 actions = 30 s of simulated time; Phase 2.1 cells used 120 and 200. The 300-action numbers are therefore not a
like-for-like comparison with 2.1 (2.1 oracle at 200 actions: 52 %); the like-for-like gains are 32 → 37 % in-domain and 27 → 44 %
zero-shot at 200 actions. Budget curve points: 200 / 300 / 400 / 600 actions (= 20–60 s of simulated time per trial).

## 2. What was run
RUN_LOG.md; cells under `results/oplay22/{eval,eval30,eval_ood,eval_long,eval_abl,eval_flip}`; duplicated/mislabelled cells in
`results/oplay22/eval_dup`. Play: G1 (15 × 16 000 ticks, independent), G2 (15 × 16 000, seeded with the pooled G1 library, fixed
generator), few (5 unseen × 3 000, seeded), exploration controls (indep32 / randexp32 / seeded, 8 000 ticks).
Models: bigft (2.1 big fine-tuned 1 500 steps, CPU), g1wide (7 × 512, 6 000 steps, GPU, 0.40 M transitions), g2wide (same, 0.59 M).

## 3. Credibility notes
Single play seed per pass; 15-trial cells are screening cells (±20 points), only the 120-trial cells rank selectors; oracle = ceiling
diagnostic with 8 candidates, never the method; planner versions v1–v5 are all kept and labelled on the page; zero-shot and few-shot
reported separately; no statistical-significance claim is made for differences below ~10 points at n = 120.

## 4. Go / no-go and next experiments
- **Go** on the generic primitive + effect library as the proposal mechanism (replaces hand-designed families; zero-shot 40 %).
- **No-go** on "more world-model capacity" as the path to 80 %: the selector is not the bottleneck on the reachable effectors; the
  proposal set and flip execution are.
- Next (in order): (0) library growth is exhausted with the current play distribution (G4 → G5 flat at 63 %): change the play
  distribution instead — start episodes next to the fixture and from tilted / on-edge poses so that flip and fixture-pivot records
  dominate, then re-measure at 300 actions; (1) contact-phase feedback for face changes: close the loop on the measured contact force / object tilt during
  the press-drag so the pivot edge stays blocked (force-controlled edge press), evaluated on flip90 alone first (metric: oracle flip90
  ≥ 60 % on apple and marker); (2) tool-orientation reachability model from the arm (IK feasibility of the TCP pose set) used in the
  kinematic screen, measured on sugar box / fork instantiation rate (7/30 → > 20/30) and oracle success; (3) library growth: G3/G4
  passes (cheap: 3 min per effector) and retrieval stratified by effect bin, measured on in-domain and zero-shot success at 200 and
  300 actions; (4) only then revisit the model (contact-structured residuals), with the 30-trial cells as the acceptance test.
