# Reward and success specification (BasketballStep-v0)

Code: `src/bstep/reward.py` (pure functions), `src/bstep/env.py` (`evaluate`, `reward_terms`). Weights:
`configs/<condition>.yaml` (identical in all four conditions). Gate tests: `gates.py` → `gates.json`.

## Frames and constants
- World: z up; ground top at z = 0; riser face is the plane x = x_edge = 0; platform occupies x ∈ [0, 0.6], |y| ≤ 0.4,
  top at z = H = 0.24. Ball radius R = 0.12, mass m = 0.6 kg. p = ball center, v/ω = linear/angular velocity.
- Target (shaping only): T = (x_T, y_T, H + R), x_T = x_edge + R + 0.06 = 0.18, y_T = 0.
- Corner of the riser inflated by R (configuration-space obstacle for the ball center): C = (x_edge − R, H + R).
- Contact forces F_{A←B} are measured by PhysX pairwise contact impulses / dt on the last substep (sign checked in
  gates.py E4: a resting ball reads F_{ball←ground} = (0, 0, +m g)). F_tool = F_{ball←tool};
  F_grip = Σ F_{ball←l} over left/right finger, left/right inner knuckle, gripper base and link7; F_step = F_{ball←step}.

## Success predicate (identical for all conditions; `reward.landed_now`)
landed(s) = [x ≥ x_edge + R + δ] ∧ [|(z − R) − H| ≤ 0.02] ∧ [‖v‖ < 0.10] ∧ [‖ω‖ < 1.0]
          ∧ [F_step,z ≥ 0.5 m g] ∧ [‖F_tool‖ < 0.2 m g] ∧ [‖F_grip‖ < 0.2 m g],   δ = 0.02.
success at step t ⇔ landed held for the last 10 consecutive policy steps (0.5 s at 20 Hz). Success terminates the
training episode. The robot and tool need not be withdrawn but cannot carry the ball (last two terms).
Failure (terminates): tool slipped > 5 cm or > 30° from the frozen grasp, or out of both jaws for 5 steps; or ball out of
the workspace (|y| > 0.8, x < −0.9, x > 0.7, or z < R/2).

## Potentials
- Path distance d(p) = { ‖(x,z) − (x_T, z_T)‖ if z ≥ C_z or x ≥ x_edge; ‖(x,z) − C‖ + ‖C − (x_T, z_T)‖ otherwise } + |y − y_T|.
  Below platform level the straight line is blocked by the riser, so the potential follows the geodesic over the
  corner; it never rewards pressing into the riser (a ball jammed at the face is still ≥ (H + R − z) from C).
- Φ_goal(p) = 1 − d(p)/d₀, d₀ = (H + clear) + (x_T − C_x) = 0.54, so Φ_goal ≈ 0 at the nominal start and 1 at T.
- Φ_height(p) = clip((z − R)/H, 0, 1).

## Per-step reward (`reward.total_reward`)
r_t = w_goal·(γΦ_goal(s_{t+1}) − Φ_goal(s_t)) + w_lift·(γΦ_height(s_{t+1}) − Φ_height(s_t)) + w_contact·A_t
    + w_success·1[stable landing completed at t] − w_collision·C_t − w_drop·D_t − w_action·‖a_{1:6}‖² − w_time

| term | weight | definition |
|---|---|---|
| goal | 10 | potential-based shaping (Ng et al. 1999), γ = 0.99 = PPO discount. The task file wrote Φ(s′) − γΦ(s); we use the standard policy-invariant form γΦ(s′) − Φ(s) as the task file itself asks to check. |
| lift | 5 | same form on Φ_height |
| contact (affordance) | 5 (0 in ablation) | A_t = max(0, h_sup(t) − max_{τ<t} h_sup(τ)), h_sup(t) = Φ_height(s_t)·1[functional support at t]. Bounded by 1 per episode, not farmable by bouncing (running max). |
| success | 50 | once, at the step the 0.5 s hold completes |
| collision | 0.1 | C_t = 1[max arm-link (link2–link7) net contact force > 10 N] ∨ 1[‖F_tool‖ or ‖F_grip‖ > 60 N] (slam) |
| drop | 10 | D_t = 1 on the step a failure starts (tool drop / ball out of workspace) |
| action | 0.001 | squared norm of the 6 EE action dims (normalized); the jaw command is not penalized |
| time | 0.01 | per step |
PPO multiplies rewards by reward_scale = 0.1 before GAE (same for all conditions).

## Functional support gate (only enters A_t)
Measured upward force from the designated contact, F_z ≥ 0.3 m g, plus a geometric gate on where the ball sits:
- **skillet (EXP-1)**: F_tool,z ≥ 0.3 m g; ball center (tool frame) within the pan's outer radius 0.137 m around the pan
  axis and above the pan bottom; ‖v_ball − v_tool‖ < 0.3 m/s (ball stable relative to the pan; lateral crashes rejected).
- **spatula (EXP-2)**: F_tool,z ≥ 0.3 m g; ball center over the blade part (tool x ≥ 0.045 m) and on the blade's upper side.
  Rewarded only through new supported height, i.e. blade contact that produces positive vertical ball motion.
- **plate (EXP-3)**: F_tool,z ≥ 0.3 m g; ball center within the plate radius 0.13 m, above the plate surface; plate
  normal within 30° of vertical (penalizes using a tilted plate as a pusher).
- **bare gripper (EXP-4)**: F_grip,z ≥ 0.3 m g (any finger/knuckle/palm contact that pushes the ball upward). Same
  scale, no additional terms.

## Reward gate (gates.py, synthetic trajectories through these functions)
Undiscounted / discounted (0.99) episode returns; landing must beat every other trajectory by > 5 in both, with and
without the contact term, and only landing may trigger the success bonus. Results are in gates.json / README.
