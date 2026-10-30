# Phase 2.2 results — generic contact primitives, effect-indexed experience (2026-10-30)

Page: https://claude.ai/artifact/HjXExa98wYLi2rbb97HUK9 · branch `oct_30_cross_effector_wm_2_2` · tables: `RESULTS_TABLES.md` (generated) ·
run log `RUN_LOG.md` · negative results `FAILURES.md` (F1–F7) · literature `RELATED_WORK_CROSS_EMBODIMENT.md`.
All numbers are measured in the simulator (xArm7 + gripper holding a YCB object, 57 mm cube, 15 mm step); protocol as Phase 2/2.1:
held-out starts × {yaw90, yaw180, flip90}, success = goal error ≤ 30° held 3 ticks. 15-trial cells have Wilson 95 % intervals of
about ±20 points, 120-trial cells about ±8 points. "OURS" = generic contact-screw proposals + effect-library retrieval (+ optional
ensemble world model), planner v3. FINAL-CELL NUMBERS ARE FILLED IN SECTION 1b WHEN THE LAST QUEUE FINISHES.

## 1. Executive summary
**Targets: in-domain ≥ 80 %, unseen effectors ≥ 50 %. Reached: neither. Measured best (200 actions): in-domain 45 % (27/60, library
selector with the G1+G2 library; 30-trial cells in 1b), unseen effectors 40–41 % zero-shot (30/75 library, 31/75 hybrid).
Phase 2.1 same protocol: 32 % in-domain (19/60), 27 % zero-shot (20/75).**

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

## 1b. Final-protocol cells (10 starts × 3 goals = 30 trials per effector; OOD 15 per effector)
(filled from RESULTS_TABLES.md at the end of the window; see page "Final cells")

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
- Next (in order): (1) contact-phase feedback for face changes: close the loop on the measured contact force / object tilt during
  the press-drag so the pivot edge stays blocked (force-controlled edge press), evaluated on flip90 alone first (metric: oracle flip90
  ≥ 60 % on apple and marker); (2) tool-orientation reachability model from the arm (IK feasibility of the TCP pose set) used in the
  kinematic screen, measured on sugar box / fork instantiation rate (7/30 → > 20/30) and oracle success; (3) library growth: G3/G4
  passes (cheap: 3 min per effector) and retrieval stratified by effect bin, measured on in-domain and zero-shot success at 200 and
  300 actions; (4) only then revisit the model (contact-structured residuals), with the 30-trial cells as the acceptance test.
