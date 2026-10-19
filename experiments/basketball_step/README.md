# Basketball-step mini test (affordance-guided PPO, four conditions)

Spec: `BASKETBALL_STEP_YCB_PPO_MINI_TEST.md` (task file). Results and interpretation: `docs/BASKETBALL_STEP_RESULTS.md`,
tables `results/summary.md` / `results/comparison.csv`. Equations: `reward_spec.md`. Shared config: `task_config.yaml`;
per-condition files `configs/*.yaml` only name the tool and grasp (reward weights identical).

## Scene (one environment for all conditions: `src/bstep/env.py`, `BasketballStep-v0`)
- ManiSkill 3.0.1 / SAPIEN 3.0.3 / PhysX, GPU-vectorized for PPO (`physx_cuda`), 500 Hz physics, 20 Hz policy
  (25 substeps), 300-step horizon (15 s). TGS solver, 15 position iterations.
- Ground z = 0; one static box step: vertical riser at x = 0, top at H = 0.24 m, 0.60 m deep, 0.80 m wide. No incline.
- Ball: dynamic sphere R = 0.12 m, m = 0.60 kg, thin-shell inertia 2/3 m R², restitution 0.8 (combined 0.7 with
  floor/step 0.6), static friction per parallel env from U(0.7, 0.9) (fixed seed, identical across conditions),
  dynamic = 0.85 × static, linear/angular damping 0.02/0.3 (rolling-resistance stand-in), PhysX bounce threshold 2 m/s,
  max depenetration velocity 0.5 m/s (see "Physics integrity"). Start: center at x = −0.15 (3 cm gap to the riser),
  y = 0, z = R, ±1.5 cm uniform in x and y.
- Robot: fixed-base xArm7 + UFACTORY xArm Gripper G1 (`xarm7_bstep`, bdex port), base at (−0.35, −0.45, 0), yaw 61°,
  chosen by `base_sweep.py` (IK coverage of the task region 99%: behind the ball 100%, over the platform 100%; the first
  guess (−0.10, −0.55) reached only 17% of the region behind the ball). Arm force limits = URDF efforts
  (50/50/30/30/30/20/20 N m); gripper drive 4 N m on the knuckle (bdex calibration, ~70 N per finger); finger
  torsional patch radius 0.015 m (bdex used 0.1 m, which is a torsional-friction boost).
- Same start arm configuration for every condition: TCP at (−0.30, −0.30, 0.40), approach +x, jaws closing along z.
- Action (all conditions): 6-D EE delta pose in the robot root frame (±2 cm, ±0.08 rad per step, normalized to
  [−1, 1]) + 1 normalized absolute jaw command. Measured: the PD arm realizes ~40% of each commanded delta within the
  50 ms step; a +1 rotation command turns the TCP about the negative root axis (sign is internal to the controller).
- Observation (112-D, identical layout, tool fields zero-masked + flag for the bare gripper): robot qpos/qvel, TCP pose
  and twist, ball pose and twist, ball−TCP, scene constants, target, ball−target, riser gap, path distance, contact
  forces on the ball (tool, gripper, step, ground), tool pose/twist/pose-in-TCP, functional-region center/normal in
  world and region−ball, jaw–tool forces. No success label, phase, or scripted target.

## Tool assets (`build_tool_assets.py` → `assets/ycb_tools/`)
| tool | source | collision proxy | mass |
|---|---|---|---|
| 033_spatula | YCB google_16k scan (ManiSkill copy) | 24 slice-wise convex hulls of the scan (ManiSkill's 2-hull proxy turns the 2 cm handle and the angled blade into 3.2–3.4 cm hulls) | 51.5 g |
| 029_plate | YCB google_16k scan (ManiSkill copy) | 49 ring × sector hulls of the scan (ManiSkill's 11 VHACD hulls give a 2.2 cm thick rim) | 279 g |
| 027_skillet | YCB google_16k scan from the YCB S3 bucket (not in ManiSkill's set) | **Blocker:** the scan includes the lid (closed top: surface points only at the bottom and at z = 0.08–0.13 m on the dome/knob, none on an inner wall), so the concave interior does not exist in the asset. Mitigation: lid-free pan proxy with the scan's outer radius 0.137 m, rim height 0.084 m, 4 mm wall, 5 mm bottom (25 hulls) + 12 slice hulls of the scanned handle. Same size as the real pan. | 950 g |
Masses: YCB published values (Calli et al. 2015), uniform density over the proxy. Tool material μs 0.5 / μd 0.4.

## Reset
Robot qpos and tool pose are set to the preflight-settled grasp state (tool held by jaw contact only, jaw command
closed). No fixture or kinematic hold exists during the episode. Preflight closing used a temporary kinematic hold of
the tool for 0.8 s, then released it for 1 s before recording the settled state.

## Gates (all four run before training; outputs in this folder)
1. **Environment gate** (`gates.py` → `gates.json`): ball dropped from 0.5 m bounces 5× and settles at z = R; a ball
   rolled at 1 m/s stops at the riser (center never beyond x_edge − R); a ball dropped on the platform settles at
   z = H + R, the step pushes up with m g = 5.89 N and the success predicate fires after the 0.5 s hold; contact-force
   sign verified. **Physics integrity:** a ball pinched between the gripper and the riser was ejected at ~2 m/s by
   PhysX depenetration; fixed with a 0.5 m/s depenetration cap on ball and tool, plus a detector (ball > 4 m/s or
   ω > 60 rad/s → episode fails as `physics_violation`, no reward). PPO runs began after this fix.
2. **Grasp gate** (`preflight_grasp.py` → `grasp_preflight.json`): bounded candidates per tool, close → settle →
   retention test (±10 cm fast moves, ±19° wrist roll/pitch, 2 s ball-weight load at the functional-region center and
   at its edge); pass = slip ≤ 1 cm and ≤ 5°.
   - spatula: 14/16 pass; frozen `neck_x-0.060_tilt+0_d0.02` (slip 0.16 cm / 0.13°, 71/73 N per finger).
   - plate: 1/8 pass (marginal); frozen radial rim pinch `rim_radial_r0.112_d0.02` (0.73 cm / 3.6°, 31 N per finger,
     rim 2.7 mm thick).
   - skillet: 0/16 in round 1, 0/6 in the pre-registered round 2 (deeper insertion near the junction).
     **Grasp infeasible**: the 0.95 kg pan rotates out of the handle pinch under motion (best 1.66 cm / 8.7°).
     PPO still ran on the least-slipping grasp, labelled infeasible; its policies drop the pan.
   A re-run with the depenetration cap selected the same three grasps.
3. **Reachability gate** (`preflight_reach.py` → `reach_preflight.json`): collision-free IK for 6 key poses per
   condition (functional region under/behind the ball, lift, riser top, platform deposit/far): 24/24 reachable.
4. **Reward gate** (`gates.py`): synthetic trajectories through the shared reward functions; landing 58.1
   (discounted 23.1) vs riser jam −10.0 (−0.7), tool-only lift −13.5 (3.6), over-edge-then-fall −6.0 (3.0),
   held on platform by tool −20.7 (3.7), idle −2.9 (−0.9); only landing earns the success bonus; ordering holds with
   w_contact = 0.

## Compute (RTX 3080 Laptop 8 GB, 31 GB RAM)
GPU sim throughput (skillet scene, `profile_gpu.py`): 64 envs 241 env-steps/s (2.5 GB), 128 → 446, 256 → 798,
512 → 1229 (2.9 GB). The GPU is saturated: two processes give 2 × 576. Training used 512 envs × 32 steps
(batch 16384, 122 updates per 2M steps) plus 100 eval envs (5.2 GB together), one run at a time.

## Running
```bash
# from the repo root; every long job goes through the memory guard
scripts/guard/launch.sh <name> 9G --env bball -- bash -c "cd experiments/basketball_step && PYTHONPATH=../../src \
  python train_ppo.py --condition spatula --seed 1 --num-envs 512 --num-steps 32 --total-timesteps 2000000 --out results/spatula/seed1"
python eval.py run --condition spatula --ckpt results/spatula/seed1/checkpoints/final.pt --out results/spatula/seed1
python aggregate.py   # -> results/comparison.csv, results/summary.md, results/page_data.json
```
Fallback: `scripted.py` (plans), `make_demos.py` (CPU demos, optional DART noise), `scripted_gpu.py` (GPU rollouts),
`bc.py` (BC), `train_ppo.py --init-checkpoint` (BC → PPO).

## Deviations from the task file (all condition-independent unless stated)
- PBRS uses the standard γΦ(s′) − Φ(s) (the task file wrote Φ(s′) − γΦ(s) and asked to check the form).
- Skillet: lid-free proxy (asset blocker above) and a failed grasp gate; reported as infeasible.
- Jaw action dimension initialized closed with lower noise (actor bias +1, log-std −1.5) for every condition.
- PPO γ = 0.99, λ = 0.95, reward scale 0.1 (baseline defaults are tuned for 50-step tasks).
- 1 seed per condition for the matched pilot first (task file sec. 5 fallback). Seeds 2–3 ran later in the queue;
  `docs/BASKETBALL_STEP_RESULTS.md` lists what finished.
- Fallback demonstrations were generated on the CPU PhysX backend (GPU PhysX shares the GPU with training and the plan
  was developed there); BC → PPO fine-tunes on the GPU backend. The CPU/GPU gap is measured and reported.
