# Repository audit for the opportunistic-play feasibility study (2026-10-29)

Conclusion: the repository already provides a working CPU-PhysX xArm7 + parallel-jaw simulation, a mechanism for mounting YCB
meshes as rigid fixed links on the TCP, per-contact impulse/normal/point extraction, and real human cube-contact recordings.
A new package `src/opportunistic_play/` is built on these; nothing in the old tool-selection / MANO-retargeting pipeline is reused
as a method component.

## Environment (measured)
| Item | Value |
|---|---|
| Branch | `play_wm` (created by the user for this study; audit commit `f85872d`) |
| Python / conda | 3.11, env `opman`, `PYTHONPATH=src` |
| Simulator | SAPIEN 3.0.3, ManiSkill 3.0.1, PhysX CPU (`sim_backend="physx_cpu"`) |
| torch | 2.14.1 **CPU-only** build in `opman` (`torch.cuda.is_available() == False`) → world models train on CPU |
| GPU / rendering | RTX 3080 8 GB, driver 595.99; Vulkan offscreen rendering works after the reboot (64×64 test render OK). Earlier sessions ran `render_backend="none"` because Vulkan was broken after suspend; keep that fallback. |
| CPU / RAM | 20 threads, 31 GB RAM, 2 GB swap. **All long jobs through `scripts/guard/launch.sh` / `queue.py`** (systemd `bdex.slice`, MemoryMax 18 G total). |
| Physics speed | GCT env, jaw, 20 Hz control, 25 substeps: ~400 control steps/s per process (no render). |
| ffmpeg | `/usr/bin/ffmpeg` available |

## Reusable code
| Component | Path | Reuse |
|---|---|---|
| xArm7 + UFACTORY gripper agent, `pd_ee_delta_pose` controller (3 translation + 3 rotation normalized, 1 jaw) | `src/bdex/robots/xarm7_gripper.py`, `src/bdex/contact_redistribution/robot.py` (`XArm7CR`: URDF effort limits, finger torsional patch) | used as the robot; action bounds 0.02 m / 0.08 rad per control step |
| Scene pattern: table at z = 0, static fixture boxes, object with mass/inertia, `measure()` reading `scene.px.get_contacts()` impulses / normals / points | `src/bdex/gct/env.py` | pattern copied into `opportunistic_play/envs/cube_scene.py` (new env `OPlayCube-v0`) |
| YCB mesh as a fixed URDF link on `tcp`, agent registered per tool, self-collisions disabled | `src/bdex/gct/effectors.py` (`tool_agent_uid`, `ycb_tool_parts`) | pattern reused for the sugar box and the apple (`envs/effectors.py`), with the TCP-to-tool transform declared explicitly |
| Known sign/gain conventions of the EE-delta controller (`ROT_SIGN = -1`, ~40 % of a delta realized per 20 Hz step) | `src/bdex/contact_redistribution/executor.py` | reused for TCP-goal → action conversion |
| Memory-guarded job launch / queue | `scripts/guard/launch.sh`, `scripts/guard/queue.py` | all experiments |
| Markdown → HTML page builder (left TOC) | `scripts/contact_redistribution/build_report_page.py` | NOT used: the new site is a standalone static page (`artifacts/opportunistic-play/`) |

## Box-only assumptions / risks in old code
- `bdex.gct.objects` objects are convex-part meshes with a hull atlas; the GCT planner, LP feasibility and contact atlas are tool-selection
  machinery and are not used here.
- The GCT `Effector` class hardcodes closed-jaw face geometry (`FINGER_LO/HI`) measured from `configs/gct/gripper_points.json`; those pad extents
  (TCP frame: x ±0.016, y ±0.0327, z −0.064…0.0025) are reused only as the jaw's geometry descriptor.
- Teacher planners (`bdex.crt`, `bdex.contact_redistribution.planner`) use task goals and reference trajectories; forbidden here.

## YCB assets (ManiSkill copy of the YCB google_16k scans, `~/.maniskill/data/assets/mani_skill2_ycb/models/`)
| ID | collision.ply | visual | bbox (m) | mass used |
|---|---|---|---|---|
| `004_sugar_box` | 257 verts, 1 watertight part (convex) | `textured.obj` + texture | 0.049 × 0.095 × 0.178 | 0.514 kg (YCB published) |
| `013_apple` | 2856 verts, 6 parts (VHACD); convex hull volume 267 cm³ | `textured.obj` + texture | 0.076 × 0.076 × 0.072 | 0.068 kg (YCB published) |
| `077_rubiks_cube` | 625 verts, 6 parts; bbox 0.059 m | textured | not used: the task cube is a procedural one-body 57 mm cube with six exact face colours (see METHOD.md) |
Collision for the held tools = **convex hull of the YCB collision mesh** (one `<collision>` mesh per link; SAPIEN's URDF loader convexifies).
Declared limitation: the apple's slight non-convexity (stem dimple) is lost; the sugar box is already convex.

## Teacher (multifinger) contact data available
- DexCanvas human demonstrations replayed with a MANO hand in simulation (`results/dexcanvas/traj_*/teacher_record.json`, importer
  `src/bdex/contact_redistribution/dexcanvas_import.py`). Cube (`cube2`, ≈52 mm) table-top demos: `traj_00009610`, `traj_00009611` (tumbles),
  `traj_00009625` (yaw), `traj_00009596`, `traj_00009629`. Records carry per-finger contacts with `p_obj`, `n_obj` (object frame), `mode`
  (stick/slide/…/off), force, confidence, 120 Hz. **Credible contact locations/normals/modes exist** → the optional `contact_prior` teacher is
  built from these (normalized by cube width, canonical cube frame). The hand trajectory itself is never used.
- `results/crt/teachers/*` are synthetic oracle MANO teachers (scripted + trajectory optimisation), not human recordings; not used.

## Compatibility blockers found
- `torch` in `opman` is CPU-only: ensemble training and CEM run on CPU (small MLPs; acceptable).
- Rendering must be opt-in (`render_mode="rgb_array"` only for video jobs); physics pools use `render_backend="none"`.
- PhysX contact `impulse` is the normal impulse only (friction not reported) — documented in earlier stages; contact-mode labels therefore use
  kinematics (relative velocities) rather than friction forces.

## Reproducible install / runtime
```bash
source ~/miniconda3/etc/profile.d/conda.sh && conda activate opman && export PYTHONPATH=src
python -m opportunistic_play.cli inspect
scripts/guard/launch.sh <name> 4G -- python -m opportunistic_play.cli <subcommand> ...
```
Outputs: `results/oplay/` (datasets, models, eval, videos; git-ignored except JSON summaries), site `artifacts/opportunistic-play/`.
