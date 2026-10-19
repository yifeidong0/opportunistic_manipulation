# Basketball-step mini test: results (2026-10-18/19, overnight run)

Branch `basketball-step` (orphan). Setup, assets, gates and deviations: `experiments/basketball_step/README.md`.
Reward equations: `experiments/basketball_step/reward_spec.md`. Full table: `experiments/basketball_step/results/summary.md`
and `comparison.csv` (regenerate with `python aggregate.py`). Results page: see "Page" at the end.

## Question
Can a fixed-base xArm7 with its stock UFACTORY parallel-jaw gripper move a rigid basketball (R = 0.12 m, 0.60 kg) from the floor
onto a vertical step of height 2R = 0.24 m, with a YCB skillet, spatula, plate, or no tool, and does PPO learn it? Four
conditions with identical scene, success predicate, horizon, observation/action spaces, reward weights and 100 held-out seeds.

## Headline
1. **PPO from scratch (2M transitions, 512 GPU envs, 3 seeds per condition = 12 runs): 0 % stable landing in all four conditions, and no ball lift at all**
   (max ball-bottom height 0.000 m on every held-out episode). This triggers the fallback (task file sec. 7).
   What PPO learned: in the tool conditions, mainly to stop dropping the tool (spatula: tool-drop share of finished
   training episodes 97 % → 16 %; plate 100 % → 28 %; skillet see below). The final policies lift the arm up and away
   from the ball while holding the tool. No condition ever produced the ball contact needed for the goal, lift or
   affordance terms to fire.
2. **Skillet is infeasible before learning.** The authentic YCB 027_skillet scan includes its lid (no concave interior,
   lid-free proxy built from the scan) and no handle pinch passes the retention test (0/22 candidates; the 0.95 kg pan
   rotates out of the jaws, best 1.66 cm / 8.7°). The PPO skillet run, trained on the least-slipping grasp, drops the pan.
3. **Fallback A (handcrafted closed-loop plans): only the bare gripper succeeds.** Rolling the wrist 90° and opening the jaws
   turns the two fingers into fork rails 8.8 cm apart; the plan slides them under the ball while the riser stops it,
   lifts, pushes the ball over the riser corner and withdraws. **100/100 held-out seeds on CPU PhysX, but 5/100 on GPU
   PhysX** (same plan; there the ball rolls sideways along the riser and drops off the side of the platform: mean peak
   0.21 m). No tool plan succeeded with the frozen grasps:
   - spatula: the crosswise neck grasp points the blade along +y; aiming it at the riser (the only direction that pins the
     ball) turns the gripper back toward the base, and the arm stalls ~15 cm above the floor. Best lift 2.5 cm.
   - plate: pressing the leading rim to the floor rotates the plate inside the 31 N rim pinch; the rim stays ~5 cm up and
     meets the ball's side. Best lift 8 cm.
   - skillet: grasp infeasible; best lift 11.5 cm.
4. **Fallback B (bare gripper).** BC on clean demonstrations alone: 0/100 (compounding error at the end of the descent,
   where the plan's phase switch is not observable). BC with DART data (executed actions perturbed, clean expert labels):
   **100/100 held-out seeds on CPU PhysX**, 0/100 on GPU PhysX at the start of fine-tuning (lifts to ~0.15 m, then
   loses the ball). BC → PPO on GPU PhysX, 3 seeds: **100 %, 100 %, 99 % held-out stable landings at 2M** (seed 1: 0 → 30 % at 1M → 100 %; seed 2: 95 % already at 0.25M; seed 3: collapsed to no-lift at 0.25–1M, then 99 %). Episodes take 7.6 s on average vs 12.3 s for the demonstrations. PPO from scratch on the same backend and budget: 0 %. The fine-tuning closes the CPU→GPU backend gap that BC alone (0 % on GPU) and the scripted plan (5 % on GPU) could not.
5. Ablation w_contact = 0 (tool conditions): 0 % with no lift for spatula, plate and skillet, identical to w_contact = 5. The affordance term only pays for supported lift, which never happened without ball contact, so the ablation cannot separate shaping from learned contact behavior here.

Interpretation (task file sec. 6): the agent chose tools, grasps and shaping, so a tool outperforming the bare gripper would
only have supported the value of a new contact geometry. In this setup the opposite happened: the bare jaws, used as a
fork, are the only effector that reached the goal at all, and only via demonstrations. The tool conditions are limited
before learning, by asset geometry (skillet lid), by grasp mechanics (skillet, plate) and by grasp orientation relative to
the one available pinning surface (spatula).

## Numbers (100 held-out seeds, Wilson 95 % CI)
| condition | method | seed | physics | success (95% CI) | crossing | max ball-bottom height (rel. step top) | mean ep len | outcomes | grasp | compute |
|---|---|---|---|---|---|---|---|---|---|---|
| skillet | ppo | 1 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | r2_handle_y-0.180_tilt-14_d0.03 (INFEASIBLE) | 58 min, 592 sps, 5.2 GB |
| skillet | ppo | 2 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 293 | no_lift 91, tool_dropped 9 | r2_handle_y-0.180_tilt-14_d0.03 (INFEASIBLE) | 44 min, 784 sps, 5.3 GB |
| skillet | ppo | 3 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 283 | no_lift 69, tool_dropped 31 | r2_handle_y-0.180_tilt-14_d0.03 (INFEASIBLE) | 45 min, 763 sps, 5.3 GB |
| skillet | ppo_wcontact0 | 1 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | r2_handle_y-0.180_tilt-14_d0.03 (INFEASIBLE) | 41 min, 838 sps, 5.2 GB |
| spatula | ppo | 1 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | neck_x-0.060_tilt+0_d0.02 (feasible) | 55 min, 634 sps, 5.2 GB |
| spatula | ppo | 2 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | neck_x-0.060_tilt+0_d0.02 (feasible) | 34 min, 1024 sps, 5.3 GB |
| spatula | ppo | 3 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | neck_x-0.060_tilt+0_d0.02 (feasible) | 33 min, 1053 sps, 5.3 GB |
| spatula | ppo_wcontact0 | 1 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | neck_x-0.060_tilt+0_d0.02 (feasible) | 34 min, 1020 sps, 5.3 GB |
| plate | ppo | 1 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | rim_radial_r0.112_d0.02 (feasible) | 40 min, 858 sps, 5.3 GB |
| plate | ppo | 2 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | rim_radial_r0.112_d0.02 (feasible) | 38 min, 912 sps, 5.3 GB |
| plate | ppo | 3 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | rim_radial_r0.112_d0.02 (feasible) | 36 min, 961 sps, 5.3 GB |
| plate | ppo_wcontact0 | 1 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | rim_radial_r0.112_d0.02 (feasible) | 34 min, 1002 sps, 5.3 GB |
| bare_gripper | ppo | 1 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | none (bare jaws) | 15 min, 2348 sps, 4.8 GB |
| bare_gripper | ppo | 2 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | none (bare jaws) | 14 min, 2450 sps, 4.9 GB |
| bare_gripper | ppo | 3 | gpu | 0.00 [0.00, 0.04] | 0.00 | 0.000 m (-0.240) | 300 | no_lift 100 | none (bare jaws) | 14 min, 2439 sps, 4.8 GB |
| bare_gripper | bc_ppo | 1 | gpu | 1.00 [0.96, 1.00] | 1.00 | 0.240 m (+0.000) | 152 | success 100 | none (bare jaws) | 29 min, 1161 sps, 5.0 GB |
| bare_gripper | bc_ppo | 2 | gpu | 1.00 [0.96, 1.00] | 1.00 | 0.240 m (+0.000) | 154 | success 100 | none (bare jaws) | 23 min, 1498 sps, 5.0 GB |
| bare_gripper | bc_ppo | 3 | gpu | 0.99 [0.95, 1.00] | 1.00 | 0.240 m (+0.000) | 151 | ball_out_of_workspace 1, success 99 | none (bare jaws) | 22 min, 1554 sps, 5.0 GB |
| bare_gripper | bc_nodart | 0 | cpu | 0.00 [0.00, 0.04] | 0.01 | 0.240 m (-0.000) | 289 | ball_out_of_workspace 16, no_lift 83, riser_jam 1 | none (bare jaws) |  |
| bare_gripper | bc | 0 | cpu | 1.00 [0.96, 1.00] | 1.00 | 0.240 m (+0.000) | 246 | success 100 | none (bare jaws) |  |
| bare_gripper | scripted | 0 | cpu | 1.00 [0.96, 1.00] | 1.00 | 0.240 m (+0.000) | 245 | success 100 | none (bare jaws) |  |
| bare_gripper | scripted | 0 | gpu | 0.05 [0.02, 0.11] | n/a | 0.240 m (-0.000) | 300 | fail 95, success 5 | none (bare jaws) |  |

## Gates (before training)
- Environment: ball drop settles at z = R (5 bounces); riser stops a 1 m/s roll exactly at x_edge − R; ball on the platform
  is supported with m g = 5.89 N and the success predicate fires after the 0.5 s hold; contact-force sign verified.
- Physics integrity: PhysX ejected a ball pinched between gripper and riser at ~2 m/s (depenetration). Fixed before any
  counted run: depenetration velocity capped at 0.5 m/s for ball and tool, and balls faster than 4 m/s end the episode
  as `physics_violation` (no reward), so a policy cannot exploit it. The first spatula pilot (started before the fix)
  was discarded and rerun.
- Grasp: spatula 14/16 candidates pass (frozen: neck pinch, 0.16 cm / 0.13°); plate 1/8 (frozen: radial rim pinch,
  0.73 cm / 3.6°, marginal); skillet 0/22.
- Reachability: 24/24 key poses collision-free reachable after placing the base by an IK-coverage sweep.
- Reward: landing has the highest return (58.1; discounted 23.1) against riser jam (−10.0), tool-only lift (−13.5),
  over-edge-then-fall (−6.0), held on the platform by the tool (−20.7) and idle (−2.9); only landing earns the bonus.

## Bugs found and fixed during the night (all before the counted runs unless noted)
- PhysX depenetration ejection (above).
- `get_pairwise_contact_forces(a, b)` already returns the force on `a`; an extra sign flip was removed (found by the
  environment gate).
- Evaluation read the auto-reset `info` at the time limit, zeroing peak height / crossing for timed-out episodes. Fixed in
  `train_ppo.evaluate`; the spatula pilot (evaluated before the fix) was re-evaluated with `eval.py` (unchanged: no lift).
  Training-side statistics use `final_info` and were never affected.
- Grasp preflight: the drop tracker latched while the open jaws travelled to thin rims, wrongly failing plate candidates.
- Scripted controller: per-component clipping bent the rotation axis; the EE rotation command acts about the negative
  root axis (measured); per-env state bug in batched GPU rollouts.

## Compute
RTX 3080 Laptop (8 GB), one GPU job at a time (512 train + 100 eval envs = 5.2 GB). 2M-step PPO runs took 15 min
(bare gripper, ~2300 env-steps/s) to 40–55 min (tools; 630–860 env-steps/s incl. evaluation). GPU sim throughput,
skillet scene: 64 → 241, 128 → 446, 256 → 798, 512 → 1229 env-steps/s; two processes do not add throughput.

## Limitations
- Matched pilot first (1 seed per condition), then seeds 2–3 for every PPO condition (all 12 runs: 0 %). The w_contact = 0 ablation has 1 seed per tool.
- Fallback demonstrations come from the CPU PhysX backend; the GPU backend (used for PPO and evaluation) differs enough
  that the same plan drops from 100 % to 5 %. The gap is reported, not hidden; BC → PPO is the attempt to bridge it.
- v0 ball is rigid; rolling resistance is approximated by angular damping.
- The gripper force calibration (4 N m knuckle, ~70 N per finger) is the existing bdex setting; the finger torsional patch
  radius was reduced from 0.10 m to 0.015 m to remove a torsional-friction boost.
- PPO had no approach-to-ball shaping (by design: shaping measures ball progress only). From a start 0.4 m above the floor
  it never found the zero-clearance contact under the ball. This is the main reason the from-scratch result is negative;
  the task file forbids adding hidden help to make PPO look successful.

## Next steps
- Tools: re-run the grasp preflight with candidate orientations that align each tool's thin edge with the riser direction
  (blade along the approach axis for the spatula, tangential rim pinch with a higher pinch force for the plate), as a
  pre-registered same-tool variant.
- Generate fallback demonstrations on the GPU backend directly (or use the 5 % successful GPU rollouts plus DART) to
  remove the backend gap, then BC → PPO; RLPD (SAC + prior data) as the separate comparison of task file sec. 7C.

## Page
https://claude.ai/artifact/LicrP3vcU5TNSv7eekXTV6 (built by `experiments/basketball_step/build_page.py`; private until shared)
