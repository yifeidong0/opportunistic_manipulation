# Exploration: human video → stages & contacts → reconstructed scene → tool choice → RL (design note)

Status: exploration plan + first prototypes (see RESULTS.md §5). Written 2026-10-17 on the `borrowed-dexterity` branch.
The research plan (§1.5, §4.6, §7 Stage 6) treats human video as an *optional prior for target-object effects*, not as
a tool identity or a hand trajectory to copy. This note keeps that stance.

## 1. What the video should give us (and what it should not)
| From the video | Used as | Not used as |
|---|---|---|
| B's trajectory (pose over time, 2D→3D) | `StageSpec.goal_B` and stage boundaries (when B's motion changes regime) | ground-truth forces |
| contact events (hand/tool touches B, B starts moving) | `contact_B` regions + phases (`approach/engage/pull/...`) | the robot's contact pose |
| which object the human used as effector | a *hypothesis* for the semantic baseline only | the tool the robot must use |
| scene geometry (fixtures, gaps, clearances) | the simulator scene (Gaussian splat for appearance, simplified collision for physics) | a physics model by itself |

The robot's tool, functional face and grasp are still chosen by the physical grounding (D-05), because a parallel-jaw
gripper cannot hold the human's object the way a hand does.

## 2. Pipeline and what exists today
1. **Video source.** Options, with licensing: (a) the user's own clips in `video/` (personal, never redistributed);
   the headset-as-hook clip (`heaset-roll-long.mp4`) is already an object-as-effector demonstration: a held headset
   is used to hook and drag a paper roll; (b) research datasets with tool use and 3D annotation, e.g. TACO
   (tool–action–object, bimanual, with tool meshes), HOI4D, EPIC-KITCHENS (non-commercial licences, registration);
   (c) web videos only as links, never downloaded into the repo.
2. **Stages and contacts.** ccom-dev already has Claude-assisted contact annotation and optical-flow motion cues for
   the user's clips. New piece: segment B's motion into regimes (start of motion, direction change, rotation vs
   translation) → candidate stage boundaries → `StageSpec` drafts → `stages.schema.validate` (numbers from geometry).
3. **Scene reconstruction.** 3D Gaussian splatting needs many views of a static scene. The user's clips are mostly
   fixed-camera, so they cannot be splatted. Required capture protocol: a 20–40 s slow walk-around of the scene before
   the manipulation (phone video, ~150 frames used), then the manipulation from a fixed camera. Poses from COLMAP /
   gsplat's SfM; scale from a known object. The splat gives appearance (and depth for RGB-D student training); the
   physics scene is still built from fitted primitives / meshes (convex decomposition), because splats are not
   watertight collision geometry.
4. **Tool decision.** The planner (this branch) given the StageSpec and the inventory.
5. **Learning execution (RL).** Reward = measured progress of B toward `goal_B` (plan §4.6: reward the effect on B,
   never a named primitive), plus contact validity and grasp retention. First as residual policy search over the
   contact primitive's parameters (insertion depth, over-rotation, push speed, contact offset) on CPU physics; later
   PPO on ManiSkill GPU physics, which needs a CUDA PyTorch environment (`opman` is CPU-only).

## 3. Prototypes run in this session (see RESULTS.md)
- Isolated env `bdex-gs` (Python 3.11, CUDA PyTorch, gsplat) — does not touch `opman`.
- Synthetic test of the reconstruction step: render a benchmark scene from many viewpoints in SAPIEN (known poses),
  fit a Gaussian splat with gsplat on the RTX 3080, render held-out views; report PSNR. This validates the toolchain
  before any real capture.
- Residual policy search for one brittle execution parameter, reward from B's measured state only.

## 4. What the user can provide
- A walk-around capture + manipulation clip of one benchmark-like scene (e.g. a block in a covered slot, a slotted
  dial in a recess) with an everyday object used as the effector.
- Measurements of the real tool objects (thickness / width / reach) to build their collision models.
