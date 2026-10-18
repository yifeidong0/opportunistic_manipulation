# Results — borrowed-dexterity branch (sequential object-as-effector manipulation)

Page: https://claude.ai/artifact/Bj8jd4XodchZfDo2GyhAWY (built by `scripts/build_page.py` from `results/`).
Plan: `docs/RESEARCH_PLAN_SEQUENTIAL_EFFECTORS.md`. Decisions: `docs/decisions.md`. Status: `docs/milestone_status.md`.
All results are simulation only (ManiSkill 3.0.1 / SAPIEN 3.0.3, PhysX CPU 500 Hz), robot xArm7 + UFACTORY xArm Gripper.

## 1. Goal of this first phase
Plan Stage 0–1 (+ first passes of 3–6): a reproducible three-task benchmark where stages need complementary contact
capabilities, physically valid oracle executions, and evidence that the choice of tool, functional surface and grasp —
made from geometry, not names — determines success.

## 2. Benchmark (Stage 1)
Tasks (`src/bdex/envs/tasks.py`), each with seed-randomised geometry/physics and measured-state predicates:
- **SlotExtractAlign-v0**: B (9–11 × 4.5–5.5 × 1.8–2.4 cm) in a roofed trench (gap above B 3.2–4 cm, behind B 2.6–3.4 cm);
  stage 1 pull it clear of the mouth; stage 2 push it through a funnel under a shelf into a pocket (clearance 2.5–5 mm, yaw ≤ 5°).
- **RecessedDialAndSlide-v0**: slotted puck (11 × 8.5 cm, groove 9–12 mm × 4.5–6 cm) misaligned 35–80° in a 7–9 cm deep
  recess (1.5 mm clearance); stage 1 align within 3°; stage 2 slide along the guide to its end.
- **EdgeLiftAndSeat-v0**: flush plate, near edge over a 1.6–3 cm channel; stage 1 tilt ≥ 20° (measured mid-motion, the
  state is unstable); stage 2 seated on a support leaning 15–25° away (tilt 95–(90+lean+8)°).

Sweeps: every option that passes the geometric screen (one representative contact per tool × grasp × flip × mode) is
executed from the same start; stage 2 starts from a successful stage 1 of the same seed (`scripts/benchmark_sweep.py`,
`scripts/analyze_bench.py`). Data: `results/bench_v1/<task>/rows.jsonl`, videos for seeds 0–2.

### v1 (12 seeds per task; 576 / 390 / 108 executed options)
Seeds where some grasp of the tool completed the stage, and share of that tool's executed options that did:

| Task | Stage | Tools that work (seeds, option success) |
|---|---|---|
| SlotExtractAlign | 1 extract | thin long hook 12/12 (96 %), short hook 4/12 (100 %); every other tool and the bare gripper are screened out |
| SlotExtractAlign | 2 dock | wide spatula 12/12 (86 %), thick paddle 12/12 (57 %), narrow blade 11/12 (49 %), offset pick 11/12 (32 %), short hook 10/12 (35 %), thin hook 9/12 (19 %), rod 9/12 (28 %) |
| RecessedDialAndSlide | 1 rotate | narrow blade in groove 6/12 (28 %), wedge 2/12 (17 %), rod 1/12 (2 %) |
| RecessedDialAndSlide | 2 slide | rod 7/12 (100 %), narrow blade 7/12 (48 %), offset pick 7/12 (48 %), others where stage 1 succeeded |
| EdgeLiftAndSeat | 1+2 | offset pick 12/12 (88 %), narrow spatula 6/12 (83 %, only where the channel is wide enough) |

Quality gates (plan §2.1):
- Physical validity: B moves only by contact; predicates read measured state. All three tasks have successful oracle executions.
- Affordance diversity: different tool geometries are useful in different stages (hook for extraction, broad faces for docking,
  a blade seated in a groove for turning, a thin cranked pick for lifting); the narrow spatula's usefulness in EdgeLift
  depends on the seed's channel width.
- Switching evidence: SlotExtractAlign 3/12 seeds need two different tools (no single tool completes both stages with any
  grasp); in 9/12 a single tool can, but with very different reliability (dock: wide spatula 86 % of options vs thin hook 19 %).
  RecessedDialAndSlide: the narrow blade does both stages where solvable (no switch needed); EdgeLift forces one continuous contact.
- Failure modes (v1, failed executed options): SlotExtractAlign B rotated/jammed 160, tool turned in the grasp 115;
  RecessedDial tool turned in the grasp 111, B moved wrong 81, arm could not follow the path 42.

Notable physical findings (videos on the page):
- A wide flat face docks B square; 1–2 cm contacts let B spin 80–89° (yaw) at the same contact point.
- A blade seated in the groove turns B (64° → 1–2°) without translating it; an 8 mm rod in the same groove stalls at 20–30°;
  single-point pushes (socket or face) translate B and jam a corner in the exit opening (initial design, D-09).
- Grasp-dependence (H2): the same blade grasped at the front of the handle twists 57° in the fingers and fails; a thick
  paddle grasped at the front jams on the shelf at ≈ 300 N while grasped at the rear it docks B.

## 3. Selecting the option to execute (Stages 4–5, first pass, offline)
`scripts/eval_policies.py` scores each method's ranked choice by lookup on the executed options (success over seeds,
1 attempt per stage; "@3" = up to three ranked options). `results/bench_v1/policies.json`.

| Method | SlotExtract full@1 | RecessedDial full@1 | EdgeLift full@1 | SlotExtract full@3 | RecessedDial full@3 |
|---|---|---|---|---|---|
| random feasible option | 0.45 | 0.05 | 0.77 | 0.83 | 0.18 |
| semantic: tool by name, generic grasp | 0.00 | 0.00 | (rerun) | 1.00 | 0.33 |
| geometry only, generic grasp | 1.00 | 0.17 | 0.92 | 1.00 | 0.42 |
| physical rule (joint tool + face + grasp) | 1.00 | 0.17 | 0.92 | 1.00 | 0.17 |
| learned scorer, unseen scenes | 1.00 | 0.25 | 0.92 | 1.00 | 0.42 |
| learned scorer, unseen tool | 0.50 | 0.00 | 0.75 | 0.92 | 0.08 |
| single best tool for both stages | 0.00 | 0.33 | 0.92 | 0.17 | 0.42 |
| bare gripper | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| oracle (any executed option) | 1.00 | 0.58 | 1.00 | 1.00 | 0.58 |

Reading: on SlotExtractAlign every geometry-aware selector reaches the oracle with one try per stage, while name-based
choice fails at stage 1 (it ranks the thick "coat hanger hook", which cannot enter the trench, as high as the thin one) and
"one tool for everything" fails (the dock tool cannot extract). RecessedDialAndSlide is the hard task: only 7/12 seeds are
solvable by any option and rule rankings miss half of those; the learned scorer helps on unseen scenes but not on an
unseen tool (with 8 training tools, leave-one-tool-out removes the only blade-like groove tool).
Caveats: the semantic keyword table was written by me with knowledge of the tool names (it is a stand-in for an LLM and
is optimistic); offline lookup assumes stage 2 starts from the reference stage-1 state (checked online, §3b).

### 3b. Online closed-loop check (new seeds 100–105)
`scripts/run_policies_online.py`, `results/online_v1/`. (filled when finished)

## 4. Unseen tool shapes
Held-out inventory (`assets/tools.heldout_inventory`): mid hook (17 cm, 5 mm, 16 mm wide), cranked hook, extra-wide spatula
(9 cm), long skewer (26 cm × 6 mm), thin comb-like paddle, wide offset pick. Sweep `results/bench_heldout` (6 seeds).
- SlotExtractAlign: cranked hook extracts in 6/6 seeds (97 %), mid hook 3/6; dock: extra-wide spatula 6/6 (83 %).
- EdgeLiftAndSeat: wide offset pick 6/6 (100 %).
- RecessedDialAndSlide: no held-out tool fits the groove well (1/6 seeds solvable).
Selection on unseen tools (`scripts/eval_heldout.py`, scorer trained on all default-inventory rows), full task @1:
SlotExtractAlign learned 1.00, semantic 0.83, physical 0.33, geometry 0.33, random 0.37; EdgeLift all 1.00 (one tool fits);
RecessedDial ≤ 0.17 for every method (oracle 0.17).

## 5. Exploration toward video-reconstructed scenes (Stage 6)
Design: `docs/VIDEO_TO_SIM_DIRECTION.md`. Toolchain check: synthetic 96-view capture of a SlotExtractAlign scene
(`scripts/gs_capture_synthetic.py`, RGB + depth + poses), Gaussian splat fit in an isolated CUDA env
(`scripts/gs_train.py`, env `bdex-gs`). (filled when finished)

## 6. Sprint 2 (2026-10-18): discrimination, physics-aware grounding, generalisation, online evaluation
Prompted by the novelty review (iTUP, ToolManip, FORGE already cover LLM staging + tool choice + task-aware grasps):
the target contribution is *stage-conditioned contact-effect feasibility across unfamiliar geometries, jointly over the
functional surface, grasp-dependent wrench transmission and sequential B states*. Decisions D-13 … D-19.

### 6.1 Machine safety (D-13)
Three desktop crashes were kernel OOM kills triggered by a gsplat CUDA JIT build (~20 parallel `cicc` × 3 GB) and by 18
parallel sweeps; the kernel killed VS Code/Chrome first. All jobs now run as systemd user units in a memory-capped slice
(`scripts/guard/`), OOM-score 1000, ≤ 5 parallel, start only above 8 GB free. No global OOM since.

### 6.2 Physics-aware grounding (`affordances/physics.py`, `candidates.push_stability`)
Per candidate: (a) grasp side — the largest contact force (or groove torque) the jaws pass before the tool slips, twists
or tilts between the pads (soft-finger limits, pad/tool friction, 70 N per finger), from the grasp→contact moment arm,
and its margin to the quasi-static need; (b) B side — push stability, the overlapped contact width on B's face vs a
5 mm push-line misalignment. One try per stage, paired over start states, 95 % bootstrap CIs (`scripts/eval_physics.py`):

| Data (groups) | geometry | hand rule | physics (both) | grasp-side only | push-side only | oracle |
|---|---|---|---|---|---|---|
| SlotExtract v1 (24) | 0.88 | 1.00 | 1.00 | 0.54 | 1.00 | 1.00 |
| SlotExtract crossover (48) | 0.77 | 0.92 | 0.92 | 0.73 | 0.92 | 1.00 |
| SlotExtract unseen tools (12) | 0.50 | 0.67 | 0.83 | 0.67 | 0.92 | 1.00 |
| EdgeLift v1 (24) | 0.83 | 0.96 | 1.00 | 1.00 | 0.96 | 1.00 |
| RecessedDial v1 (19) | 0.47 | 0.42 | 0.05 | 0.16 | 0.26 | 0.74 |

Physics − geometry (paired): SlotExtract +0.12 [0.00, 0.25] (v1), +0.15 [0.04, 0.27] (crossover), +0.33 [0.00, 0.67]
(unseen tools); EdgeLift +0.17 [0.04, 0.33]; RecessedDial −0.42 [−0.63, −0.21].
Reading: for translations the decisive physics is on B's side (contact width vs misalignment); the grasp-side model
predicts grasp failures only for lifting (AUC 0.81 EdgeLift) and not for docking (0.50) or groove turning (0.32, inverted).
Turning a groove with a pencil-held blade fails mostly by the tool twisting between the pads (51 % of options in the
crossover) and by the couple through the groove — neither is in the model yet. The push-side term was added after the
online failure below (D-19), so the v1 rows are not an independent test of it; the unseen-tool rows and fresh online
seeds are. Learned + physics features vs learned: +0.12 [0.00, 0.27] (crossover), +0.17 (dial crossover), −0.04 / −0.17
elsewhere: mixed.

### 6.3 Crossover sweep (`results/crossover`, `scripts/analyze_crossover.py`)
SlotExtract dock, B mass 0.1–1.0 kg × μ 0.3 / 0.7 (3 seeds each, 150 options per variant): overall option success
barely changes with mass (0.43–0.59), so there is no strong tool crossover; but at μ 0.7 grasp failures rise with load
(23 % → 37 %), and at 1 kg front-of-handle grasps (shorter lever to the contact) hold up better (56 % vs rear 30 %),
equal at 0.1 kg — a grasp-position crossover in the predicted direction. RecessedDial turn: ~half of all options fail by
the tool twisting in the grasp at every mass.

### 6.4 Online closed loop, new seeds 100–105 (one execution per stage)
SlotExtract full task: physical rule 6/6, learned 1/6, risk-aware learned 1/6, random 2/6, semantic 0/6, physics with
grasp-side only 3/6 (it chose the thin hook to dock: 182 N transmissible along its axis, but a 12 mm contact spins B —
the failure that motivated the push-side term). EdgeLift: rule / learned / physics 6/6, random 5/6, semantic 0/6.
RecessedDial: ≤ 0/6 full for all. Fresh seeds 106–111 with the final physics ranking: see 6.6.

### 6.5 Benchmark v2: everyday objects (D-14 … D-16)
16 kitchen / office / living-room objects with real dimensions; tilted grasps; front-entry corridors; press-and-drag;
leave-tool-as-prop. CouchPhoneRetrieve (single-stage crossover scene): press-and-drag with steel / wood / plastic objects
pressed the phone at 6–15 N and never moved it (friction condition μ(tool,phone) > μ(phone,floor) fails); hook-like ends
rarely fit the low clearance with the wrist. PropAndStand: negative — a released flat wedge cannot prop the board.

### 6.6 Held-out geometry (procedural tool families; `scripts/eval_generalization.py`, `results/bench_proc_*`)
Hooks / pushers / rods sampled per scene; the key shape parameter split into a thin/narrow (low) and thick/wide (high)
region. Learned scorers train on one region and are tested on the other; rule rankings need no training. One try per
(scene, stage), 95 % bootstrap CIs.

| Test | geometry | learned | learned + physics | physics | oracle |
|---|---|---|---|---|---|
| SlotExtract, train low → test high (15) | 0.53 | 0.60 | 0.67 | **0.80** | 0.93 |
| SlotExtract, train high → test low (20) | 0.40 | 0.65 | 0.85 | **0.90** | 1.00 |
| RecessedDial, train high → test low (19) | 0.53 | 0.58 | 0.53 | 0.26 | 0.95 |

Physics − learned (SlotExtract, high → low) +0.25 [0.10, 0.45]; learned + physics − learned +0.20 [0.05, 0.40].
New sample generated after the final code (seeds 20–29, full shape range, `results/bench_proc_any`): SlotExtract physics
0.92 vs geometry 0.58 (+0.33 [0.08, 0.58]) = hand rule 0.92; RecessedDial physics 0.25 vs geometry 0.56 vs hand rule
0.69 (grasp-side only 0.62, push-side only 0.62: each half alone is fine, their lexicographic combination is not —
explained by D-22: the combined key picked the self-colliding front pencil grasps that D-21 now rejects; without them
RecessedDial physics 0.62 vs geometry 0.56 vs hand rule 0.69).

Clean sample generated with the D-21 code (seeds 30–39, `results/bench_proc_final`): SlotExtract physics 0.75 vs geometry
0.62 (+0.12 [−0.19, 0.44]) vs hand rule 0.81 vs oracle 1.00; RecessedDial physics 0.23 vs geometry 0.38 vs rule 0.31
(oracle 0.46). Pooled over both untouched samples (seeds 20–39, self-colliding grasps excluded): SlotExtract (28 groups)
physics 0.82 vs geometry 0.61, +0.21 [0.00, 0.43], hand rule 0.86; RecessedDial (29) physics 0.45 vs geometry 0.48 vs
rule 0.52 — no difference.

### 6.7 Online closed loop on fresh seeds (one execution per stage)
| Seeds | Task | physics | hand rule | learned | random |
|---|---|---|---|---|---|
| 106–111 | SlotExtract | 4/6 | 6/6 | 0/6 | 2/6 |
| 118–123 | SlotExtract | 4/6 | 6/6 | 3/6 | 2/6 |
| 124–129 (after D-21) | SlotExtract | **6/6** | 6/6 | 4/6 | 3/6 |
| 106–111 | RecessedDial | 0/6 | 2/6 | 3/6 | 0/6 |
| 118–123 | RecessedDial | 0/6 | 3/6 | 3/6 | 1/6 |
| 124–129 (after D-21) | RecessedDial | 1/6 | 1/6 | 3/6 | 0/6 |
| 106–111 | EdgeLift | 6/6 | 6/6 | 6/6 | 5/6 |

All four physics failures on SlotExtract before D-21 were the flipped-grasp wrist artefact (the tool swung 105–178° in
the jaws after the tool change); with the wrist reset the physics ranking completes 6/6. The front-of-handle pencil grasps
that "twisted" in 92 % of RecessedDial executions were geometrically self-colliding (handle tail inside the gripper palm);
they are now rejected for every method (D-21).

### 6.8 Honest summary of sprint 2
- Supported (pushing stages): physics-grounded contact feasibility (B-side push stability + grasp transmission) chooses
  better than a geometric fit and than a learned geometric scorer when tool shapes are outside the training region
  (SlotExtract: physics − learned +0.25 [0.10, 0.45] on the shape-region split; physics − geometry +0.21 [0.00, 0.43]
  pooled over two untouched samples; 6/6 online on fresh seeds after D-21), and the ablation shows which physics matters
  per stage type (push stability for docking, grasp transmission for lifting).
- Not yet supported: superiority over a carefully hand-tuned physical rule (equal on SlotExtract, worse on RecessedDial);
  groove turning (RecessedDial) is not captured by the model; the learned scorer is the best online selector there.
- Online tests found two real feasibility/execution bugs (grasp self-collision, wrist configuration), now fixed.

## 7. Next steps
1. Model the two failure mechanisms the physics model misses: tool twist about its axis in pencil grasps and the couple
   through a groove (RecessedDial); then re-test on the procedural dial sweep.
2. Rotational / pivoting pushes (a stick pivoting about the sofa edge) for the couch scene; a turn-on-edge prop.
3. Language-model StageSpecs once credentials exist (`scripts/run_agent_stagespecs.py`); oracle → agent drop (H4).
4. gsplat with a conda CUDA toolkit; real walk-around capture.

## Earlier next steps (v1)
1. Make RecessedDialAndSlide stage 1 more reliable (IK-path failures in 42 options; grasp twisting) or keep it as the hard task.
2. Learned scorer with more tool geometries (procedurally sampled families) so leave-one-tool-out is meaningful; calibration.
3. StageSpec from a language model (needs `ANTHROPIC_API_KEY`), compared with oracle specs (H4) and with the semantic baseline.
4. YCB / scanned everyday meshes as tools (plan Stage 2), with convex decomposition checks.
5. Real capture (walk-around + manipulation) for the video direction; residual policy search / RL for brittle execution steps.
