# Handoff — contact redistribution (branch `contact-redistribution`), 2026-10-23 23:40

## What exists (all committed on this branch)
- Package `src/bdex/contact_redistribution/` (schemas, synthetic + human-video teacher import, phase inference, batched
  waypoint follower / plan runner, CEM planner with graph proposals and 4 methods, YCB tool agent + preflight),
  env `src/bdex/envs/cube_contact_transfer.py` (CubeContactTransfer-v0, agent `xarm7_cr`, reset bank support),
  scripts in `scripts/contact_redistribution/`, config `configs/contact_redistribution/cube_v0.yaml` + preflight JSONs,
  tests `tests/test_cr_core.py` (9 pass), docs `docs/contact_redistribution/{AUDIT,DESIGN,README,VIDEO_ANNOTATION}.md`.
- Real videos `reorient_1.mp4` (white adapter), `reorient_2.mp4` (black power bank) tracked by
  `scripts/contact_redistribution/track_video.py` (MediaPipe hand landmarker, model `assets/models/hand_landmarker.task`;
  object box: colour segmentation for the dark object, manual anchor box + CSRT + texture rotation for the white one:
  `--init-frame 0 --init-box "210,640 380,520 550,790 380,910" --seg-tol 0`). Records in
  `results/contact_redistribution/teacher/video_0{1,2}/` (overlay.mp4, contact_tracks.*, diagnostics.json, phases.txt).
- Results page: `scripts/contact_redistribution/build_page.py` → `results/contact_redistribution/page/index.html` →
  https://claude.ai/artifact/RudUPfmNgajjzfmUYr7F18 (private; republish from that same file path with media/ files).

## Results so far (held-out = 32 unseen starts, GPU PhysX, same CEM budget 64 x 6 rollouts per method/graph)
| cuboid | functional | goal-only | trajectory-only | direct contact | note |
|---|---|---|---|---|---|
| 01 (12x10x6 cm) | 0.78 (jaw+table; wall graph 0.34) | **0.88** | 0.84 | 0.00 | contact info shows no value here |
| 02 (15x9.5x4.5 cm) | **0.62** (jaw+table+wall; no-wall graph 0.00) | 0.22 | 0.22 | 0.00 | wall as passive source is needed; functional used 2x budget (2 graphs) -> budget-matched goal-only queued (`_goal2x`) |
| 01, tool 033_spatula | 0.09 (tool+table), wall graph running | – | – | – | |
Tool agent: spatula / spoon / knife validated by the grasp preflight, both screwdrivers rejected (fell out).
Demos: 12/23 planner episodes counted (9 train / 3 val, 358 reset-bank snapshots) `results/contact_redistribution/demos/cuboid_01_jaw/`.
BC (`results/contact_redistribution/rl/bc/bc.pt`): train MSE 0.0014, val 0.0017, closed loop 0/50 held-out and 0/5 from its own
starts (rotates 25-35 deg then stalls = compounding error). PPO variant B (BC->PPO, sparse reward): 0.00 at 0 / 250k / 500k / 1M
steps (policy converges to standing still); run stopped at 1.48M, last checkpoint `results/contact_redistribution/rl/B_seed1/checkpoints/ckpt_1000000.pt`.
Variants A, C, D (reset banks) have NOT run.

## Still running on the workstation (guard units; `systemctl --user list-units 'bdex-*'`)
`queue-cr-plans` (jobs/cr_plans.txt: c1 spatula wall graph → c2 spatula → ablations no-wall / corner / K=1 / enumerator),
then `queue-cr-real` (jobs/cr_plans_real.txt: real-video teachers for c1/c2 jaw and c1 spatula, budget-matched goal-only).
Logs `results/logs/cr_*.log`; per-run outputs `results/contact_redistribution/plans/<cuboid>_<effector>_<wall><tag>/`.
PPO is PAUSED (queue `queue-cr-rl` stopped).

## To continue on a cluster
1. Env: conda clone with ManiSkill 3.0.1, SAPIEN 3.0.3, torch 2.4.1+cu124, tyro, imageio[ffmpeg], mediapipe 1.1.1, scipy,
   trimesh; YCB assets `~/.maniskill/data/assets/mani_skill2_ycb` (ManiSkill `python -m mani_skill.utils.download_asset ycb`).
   `PYTHONPATH=src` from the repo root; GPU sim `sim_backend="physx_cuda"`.
2. RL (jobs/cr_rl.txt lists the exact commands; drop the guard wrapper on a cluster):
   `python scripts/contact_redistribution/train_student_rl.py --variant D --seed 1 --init results/contact_redistribution/rl/bc/bc.pt --bank results/contact_redistribution/demos/cuboid_01_jaw/bank.npz --bank-mode guided --out results/contact_redistribution/rl/D_seed1`
   (A: no --init; B: --init only; C: --bank-mode uniform). 256 envs ≈ 3 GB GPU, ~270-1300 env-steps/s depending on contention.
   Resume B from `ckpt_1000000.pt` via `--init` if wanted. Open question before scaling PPO (plan §9.5): BC cannot replay the
   demonstrations -> inspect obs/action interface (phase timing is not in the observation) before large runs.
3. Aggregate + page: `python scripts/contact_redistribution/evaluate_baselines.py && python scripts/contact_redistribution/build_page.py`.
4. Not done yet: RESULTS.md write-up, ablation table on the page (fills automatically once runs finish), effector-conditioned
   PPO (RL-2, gated on RL-1 success), real-teacher planner runs (queued).
