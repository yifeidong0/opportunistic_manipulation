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

## 6. Next steps
1. Make RecessedDialAndSlide stage 1 more reliable (IK-path failures in 42 options; grasp twisting) or keep it as the hard task.
2. Learned scorer with more tool geometries (procedurally sampled families) so leave-one-tool-out is meaningful; calibration.
3. StageSpec from a language model (needs `ANTHROPIC_API_KEY`), compared with oracle specs (H4) and with the semantic baseline.
4. YCB / scanned everyday meshes as tools (plan Stage 2), with convex decomposition checks.
5. Real capture (walk-around + manipulation) for the video direction; residual policy search / RL for brittle execution steps.
