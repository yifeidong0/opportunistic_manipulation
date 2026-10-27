> **2026-10-27 08:45 — GCT stage.** New package `src/bdex/gct/` (objects, motion, reference, effectors, env GCT-v0, controller, planner, students) and
> `scripts/gct/`; it does not touch the code audited below. It removes the six box-specific assumptions of the previous planner: contacts as
> (face, s, h) → mesh atlas patches with continuous surface offsets; push directions bound to six face normals → d = R(−n + a t1 + b t2); pivot from
> bounding-box edges → environment contacts recomputed from the mesh per keyframe; no contact change inside a phase → contact fixed on the object
> and segments switch contacts; one primitive per phase with fixed K → Viterbi sequences; robot/wall/corner flags → per-frame mode signature.
> Defects found in the new code and fixed: read-only trimesh arrays passed to SciPy (grasp screen crash), episode budget cutting off lagging
> rollouts, mean-error success hiding skipped excursions (strict criterion), sparse tool collision points (1 cm spacing now), memory overlap of
> parallel queues (systemd-oomd kills).

> **2026-10-25 21:10:** audit of the reused code unchanged. New modules since the audit: `contact_redistribution/{dexcanvas_import, wrench, wvm, contacts,
> feasibility}.py` (DexCanvas import, wrench screen, (W,V,M) extraction, contact atlas, LP relaxation), `planner.py` `wvm_*` arms with a per-rollout
> success log, `sim_pool.py` z-axis goals and atlas threading, `executor.py` world-aware faces / top press / elevation / mesh patches / force stop for
> orientation goals only, `envs/cube_contact_transfer.py` flip goals, compliant gains, ledge, cylinder, `cube_dc2`, demo camera; scripts
> `scripts/dexcanvas/`, `scripts/contact_redistribution/{wvm_check, wvm_p1, wvm_p2_summary, wvm_p3_summary, perturb_check, demo_video, build_wvm_page}.py`.

# Contact redistribution — codebase audit (Gate 0)

Branch `contact-redistribution`, created 2026-10-23 from `borrowed-dexterity` (9086cb8). Plan:
`docs/contact_redistribution/PLAN.md`. Every path below was checked in the live checkout.

## Paths named in the plan vs. the checkout

| Plan name | Live path | Verdict |
|---|---|---|
| `src/bdex/robots/xarm7_gripper.py` | exists (148 lines): xArm7 + UFACTORY gripper agent, mimic jaw PD, loop-closure drives, `pd_joint_pos` / `pd_ee_delta_pose` controllers (100 N m arm force limit everywhere) | **reuse** (subclassed, not edited): URDF, loop closure, jaw calibration (4 N m knuckle ≈ 70 N/finger). `basketball-step` branch (`src/bstep/robot.py`) already holds the variant with URDF effort limits (50/50/30/30/30/20/20 N m), 15 mm pad patch radius and a bounded EE-delta + normalized jaw action; that variant is ported as `xarm7_cr`. |
| `src/bdex/envs/tasks.py` | exists (479 lines): mug/coin/shelf/… object-as-effector tasks on `EffectorEnv` (`envs/base.py`, CPU PhysX, `pd_joint_pos`, table scene, robot base (-0.615, 0, 0)) | **not applicable** as tasks; `base.py` conventions reused (table scene builder, base pose, `build_part` compound boxes, camera look-at). New env `envs/cube_contact_transfer.py` is isolated and batched (GPU or CPU). |
| `src/bdex/affordances/candidates.py` | exists (1084 lines): tool/patch/grasp/contact/corridor generation + geometric screen, rank keys for the `face/slot/under` catalog | **baseline-only / not inherited**. The catalog and its rank keys are the old approach; nothing from it is imported by the new package. |
| `src/bdex/affordances/physics.py` | exists (112 lines): quasi-static grasp-transmission limits (pad slip / twist / tilt), `mu_pair` PhysX average combine, demand heuristics | **reuse**: `grasp_limits`, `transmissible_force`, `mu_pair` for the tool-mode grasp-transmission check (section 6B.4). Demand heuristics (`demand`, `press_feasibility`) are catalog-specific → not used. |
| `src/bdex/stages/` | `schema.py` (StageSpec), `oracle.py` (hand-written per-task StageSpecs) | **baseline-only** (old oracle format). New `ContactPhase` schema is independent. |
| `scripts/guard/` | `launch.sh`, `queue.py` (systemd slice `bdex.slice`, MemoryMax per job) | **reuse** as is, mandatory for every job. |
| `results/` | git-ignored except small summaries | **reuse**: `results/contact_redistribution/`. |
| `src/bdex/geometry.py` | 104 lines: wxyz quaternions, `T`, `T_pq`, `inv`, `Box`, `Compound` | **reuse** (frame transforms, box corners). |
| `src/bdex/execution/controller.py` | 336 lines: CPU IK executor (pinocchio CLIK), straight-line TCP moves, tool changer with `set_pose` on the tool while the jaws close, telemetry log | **reuse for CPU diagnostics only**. Not used for executed plans: (a) it teleports the tool into the jaws (allowed only in a preflight, never in an episode), (b) it is single-env CPU. Plans are executed through the batched env with the bounded EE-delta action interface, so demonstrations are policy-compatible by construction. |
| `src/bdex/execution/rollout.py` | stage rollout for `Candidate` corridors | **not applicable**. |
| `src/bdex/assets/tools.py`, `everyday.py` | procedural box tools | **not applicable** (tool mode uses YCB meshes). |
| `src/bdex/agent/stagespec_agent.py` | LLM StageSpec proposer (local Qwen / API) | **baseline-only**; the new tool-proposal agent is a separate rule-based ranker with an optional LLM hook (no paid API in tests). |
| `tests/` | 4 small pytest files for the old pipeline | kept; new tests in `tests/test_cr_*.py`. |

## Assets and simulator facts
- YCB: ManiSkill copy at `~/.maniskill/data/assets/mani_skill2_ycb/models/<id>/{textured.obj, collision.ply}` + `info_pick_v0.json` (bbox, density), 70+ objects. The `basketball-step` branch holds finer convex proxies for 033_spatula / 029_plate / 027_skillet (`assets/ycb_tools/`), reused for the spatula; other candidates use the ManiSkill `collision.ply` (coarse VHACD hulls; documented per tool).
- Jaw: `GRIPPER_MAX_WIDTH_M = 0.085` nominal; usable opening measured in Gate 1 (`validate_cube_env.py`).
- Contact forces: `scene.get_pairwise_contact_forces(a, b)` returns the force **on a by b** in N for the last physics substep (sign verified on basketball-step gates E4); impulses are never read raw.
- Physics findings carried over from basketball-step: cap `max_depenetration_velocity` (0.5 m/s) on dynamic bodies pinched between a robot link and a static fixture; explosion detector (speed threshold) → physics-violation failure.
- Environments: `opman` (CPU torch) runs `physx_cpu`; `bball` (torch 2.4.1+cu124) runs `physx_cuda` and rendering. 8 GB GPU → one GPU training job at a time; planner batches ≤ 64 envs.

## Task-specific assumptions found in old code (not inherited)
- `candidates.py` ranks by catalog mode keys (`face/slot/under`) and corridor heuristics tied to the old tasks.
- `EffectorEnv` success predicates are per-task (`eval_*`); the new env has one measured-state success predicate (yaw, position region, upright, still, no robot contact, held 0.5 s).
- Old executor's tool changer teleports tools; the new env resets the robot+tool into a preflight-settled grasp (documented), nothing else is ever teleported.

## Human videos
No overhead cuboid videos exist in the checkout (`video/` holds the ccom-dev mug/coffee/headset clips) nor in
`~/Downloads`. Track T1 is therefore delivered as a reproducible importer + annotation schema + overlay renderer,
exercised on a **synthetic stand-in clip rendered from the synthetic teacher** and labelled as such everywhere.
No centimetres are fabricated for a real video; the stand-in's metric scale comes from its own rendering calibration.
