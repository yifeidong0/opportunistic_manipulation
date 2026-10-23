"""Batched waypoint follower on the bounded EE-delta action interface (the policy action space).

A plan is executed as a per-env sequence of TCP waypoints (world frame): at every control step the action is the
clipped, normalized pose error to the current waypoint, i.e. a state-conditioned reference controller
u_ref(o) that the planner, the demonstration recorder and the residual-RL baseline all share. The cuboid is only
ever moved by the resulting contact. Sign conventions of the ManiSkill controller are measured once
(`calibrate_rotation_sign`) rather than assumed.
"""

from __future__ import annotations

import numpy as np
import torch

from bdex.contact_redistribution.geometry import (quat_conj_torch, quat_mul_torch, rotvec_from_quat_torch,
                                                  top_down_quat_torch)

ROT_SIGN = -1.0   # ManiSkill PDEEPose multiplies the normalized rotation by rot_lower (negative): measured, see validate_cube_env
TRACK_GAIN = 2.5  # the arm PD realizes ~40% of a commanded delta within one control step (measured in validate_cube_env step 7)


def delta_action(p_now, q_now, p_goal, q_goal, pos_step, rot_step, jaw: torch.Tensor | float = 1.0, gain=1.0):
    """Normalized 7-D action that moves the TCP toward (p_goal, q_goal) by at most one step."""
    dp = (p_goal - p_now) / pos_step * gain
    dp = dp.clamp(-1, 1)
    q_err = quat_mul_torch(q_goal, quat_conj_torch(q_now))        # rotation from now to goal, world/root axes
    rv = rotvec_from_quat_torch(q_err) / rot_step * gain
    n = torch.linalg.norm(rv, dim=-1, keepdim=True).clamp(min=1.0)
    rv = rv / n * ROT_SIGN
    if not torch.is_tensor(jaw):
        jaw = torch.full((p_now.shape[0], 1), float(jaw), device=p_now.device)
    return torch.cat([dp, rv, jaw.reshape(-1, 1)], -1)


class WaypointFollower:
    """Per-env waypoint lists with per-waypoint speed, tolerance and timeout; `act()` returns the batched action."""

    def __init__(self, env, max_wp: int = 24):
        self.env = env
        self.u = env.unwrapped
        n = self.u.num_envs
        dev = self.u.device
        self.n, self.dev = n, dev
        self.max_wp = max_wp
        self.wp_p = torch.zeros(n, max_wp, 3, device=dev)
        self.wp_q = torch.zeros(n, max_wp, 4, device=dev)
        self.wp_q[..., 0] = 1.0
        self.wp_speed = torch.full((n, max_wp), 0.1, device=dev)      # m/s
        self.wp_tol = torch.full((n, max_wp), 0.004, device=dev)
        self.wp_timeout = torch.full((n, max_wp), 60, device=dev, dtype=torch.int32)
        self.wp_hold = torch.zeros(n, max_wp, device=dev, dtype=torch.int32)   # extra steps to hold after reaching
        self.wp_tag = torch.zeros(n, max_wp, device=dev, dtype=torch.int32)    # phase tag (planner bookkeeping)
        self.n_wp = torch.zeros(n, device=dev, dtype=torch.int32)
        self.idx = torch.zeros(n, device=dev, dtype=torch.int32)
        self.t_wp = torch.zeros(n, device=dev, dtype=torch.int32)
        self.held = torch.zeros(n, device=dev, dtype=torch.int32)
        self.pos_step = float(self.u.cfg["robot"]["ee_pos_step"])
        self.rot_step = float(self.u.cfg["robot"]["ee_rot_step"])
        self.dt = 1.0 / self.u.control_freq
        self.jaw = torch.ones(n, 1, device=dev)
        self.hooks = []   # callables(follower, env_mask_reached_waypoint) called when waypoints are reached

    def clear(self, mask=None):
        mask = torch.ones(self.n, dtype=torch.bool, device=self.dev) if mask is None else mask
        self.n_wp[mask] = 0
        self.idx[mask] = 0
        self.t_wp[mask] = 0
        self.held[mask] = 0

    def append(self, mask, p, q, speed=0.1, tol=0.004, timeout=60, hold=0, tag=0):
        """Append one waypoint for every env in `mask` (p: (n,3) or (3,), q: (n,4) or (4,))."""
        i = self.n_wp[mask]
        rows = torch.nonzero(mask).squeeze(-1)
        p = torch.as_tensor(p, device=self.dev, dtype=torch.float32)
        q = torch.as_tensor(q, device=self.dev, dtype=torch.float32)
        p = p.expand(self.n, 3) if p.dim() == 1 else p
        q = q.expand(self.n, 4) if q.dim() == 1 else q
        self.wp_p[rows, i] = p[rows]
        self.wp_q[rows, i] = q[rows]
        self.wp_speed[rows, i] = torch.as_tensor(speed, device=self.dev, dtype=torch.float32).expand(self.n)[rows] if torch.is_tensor(speed) else float(speed)
        self.wp_tol[rows, i] = float(tol)
        self.wp_timeout[rows, i] = int(timeout)
        self.wp_hold[rows, i] = int(hold)
        self.wp_tag[rows, i] = int(tag)
        self.n_wp[rows] = i + 1

    @property
    def done(self) -> torch.Tensor:
        return self.idx >= self.n_wp

    def current_tag(self) -> torch.Tensor:
        i = self.idx.clamp(max=self.max_wp - 1)
        return torch.where(self.done, torch.full_like(self.idx, -1), self.wp_tag[torch.arange(self.n), i])

    def act(self) -> torch.Tensor:
        tcp = self.u.agent.tcp.pose
        p_now, q_now = tcp.p, tcp.q
        i = self.idx.clamp(max=self.max_wp - 1)
        ar = torch.arange(self.n, device=self.dev)
        p_g, q_g = self.wp_p[ar, i], self.wp_q[ar, i]
        speed = self.wp_speed[ar, i]
        # speed-limited step toward the waypoint
        d = p_g - p_now
        dist = torch.linalg.norm(d, dim=-1, keepdim=True)
        step = (speed * self.dt).unsqueeze(-1)
        p_sub = torch.where(dist > step, p_now + d / dist.clamp(min=1e-9) * step, p_g)
        a = delta_action(p_now, q_now, p_sub, q_g, self.pos_step, self.rot_step, self.jaw, gain=TRACK_GAIN)
        a[self.done] = 0.0
        a[self.done, 6] = self.jaw[self.done, 0]
        # progress bookkeeping
        reached = (dist.squeeze(-1) < self.wp_tol[ar, i]) & ~self.done
        self.held = torch.where(reached, self.held + 1, torch.zeros_like(self.held))
        self.t_wp += 1
        advance = ((reached & (self.held > self.wp_hold[ar, i])) | (self.t_wp >= self.wp_timeout[ar, i])) & ~self.done
        self.idx = torch.where(advance, self.idx + 1, self.idx)
        self.t_wp = torch.where(advance, torch.zeros_like(self.t_wp), self.t_wp)
        self.held = torch.where(advance, torch.zeros_like(self.held), self.held)
        for h in self.hooks:
            h(self, advance)
        return a


def top_down_pose(p, yaw):
    """(p, q) tensors for a top-down TCP pose with jaw-frame yaw (batched or scalar)."""
    yaw = torch.as_tensor(yaw, dtype=torch.float32)
    return torch.as_tensor(p, dtype=torch.float32), top_down_quat_torch(yaw.reshape(-1)).reshape(*yaw.shape, 4)


# ------------------------------------------------------------------------------------------------ plan execution

class PlanRunner:
    """Executes per-env contact plans (K push phases, see schemas.PushPhaseParams) through the WaypointFollower.

    Waypoints of a phase are computed when the phase starts, from the cuboid pose measured at that moment
    (state-conditioned reference controller). Effector contact frame: for the jaw, the leading outer finger face
    (finger_geometry.json); for a grasped tool, the tool's functional contact frame from its preflight record."""

    def __init__(self, env, dims, finger_geom: dict, effector_offset: dict | None = None, z_clear=0.10):
        self.env, self.u = env, env.unwrapped
        self.fol = WaypointFollower(env)
        self.n, self.dev = self.fol.n, self.fol.dev
        self.dims = torch.as_tensor(dims, dtype=torch.float32, device=self.dev)
        self.pad_tip_z = float(finger_geom["pad_tip_z"])
        self.lead = float(finger_geom["outer_half_y"])            # distance TCP -> leading finger face along TCP y
        if effector_offset is None and getattr(self.u, "tool", None) is not None and self.u.preflight is not None:
            effector_offset = self.u.preflight.get("effector_offset")
        self.eff = effector_offset                                # tool: dict(x_off, lead, z_off, tip_z) in the TCP frame
        self.z_clear = z_clear
        self.K = 0
        self.params = None
        self.phase = torch.zeros(self.n, dtype=torch.int32, device=self.dev)
        self.phase_start_yaw = torch.zeros(self.n, 3, device=self.dev)
        self.finished = torch.zeros(self.n, dtype=torch.bool, device=self.dev)
        self.wall_in_phase = torch.zeros(self.n, 3, dtype=torch.bool, device=self.dev)
        self.yaw_in_phase = torch.zeros(self.n, 3, device=self.dev)
        self.contact_in_phase = torch.zeros(self.n, 3, dtype=torch.bool, device=self.dev)
        self.t = 0

    def set_plans(self, params: torch.Tensor):
        """params: (n, K, 6) = face, s, h, delta, dist, speed per phase."""
        self.params = params.to(self.dev)
        self.K = params.shape[1]
        self.phase[:] = 0
        self.finished[:] = False
        self.fol.clear()
        self.fol.jaw[:] = 1.0
        self.wall_in_phase[:] = False
        self.yaw_in_phase[:] = 0.0
        self.contact_in_phase[:] = False
        self.t = 0

    def _phase_waypoints(self, mask: torch.Tensor, k: torch.Tensor):
        """Append the waypoints of phase k (per env) for envs in mask, from the current cuboid pose."""
        from bdex.contact_redistribution.geometry import quat_to_mat_torch
        from bdex.envs.cube_contact_transfer import quat_to_euler_zyx
        ar = torch.arange(self.n, device=self.dev)
        P = self.params[ar, k.clamp(max=self.K - 1)]
        face = P[:, 0].long().clamp(0, 3)
        s, h, delta, dist, speed = P[:, 1], P[:, 2], P[:, 3], P[:, 4], P[:, 5]
        L, W, H = self.dims
        pc, qc = self.u.cube.pose.p, self.u.cube.pose.q
        R = quat_to_mat_torch(qc)
        normals = torch.tensor([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]], device=self.dev, dtype=torch.float32)[face]
        tangents = torch.tensor([[0, 1, 0], [-1, 0, 0], [0, -1, 0], [1, 0, 0]], device=self.dev, dtype=torch.float32)[face]
        half_n = torch.where(face % 2 == 0, L / 2, W / 2)
        half_t = torch.where(face % 2 == 0, W / 2, L / 2)
        p_obj = normals * half_n[:, None] + tangents * (s * half_t)[:, None]
        p_obj[:, 2] = (h - 0.5) * H
        c = pc + (R @ p_obj[..., None]).squeeze(-1)
        n_in = -(R @ normals[..., None]).squeeze(-1)
        cz, sz = torch.cos(delta), torch.sin(delta)
        u = torch.stack([cz * n_in[:, 0] - sz * n_in[:, 1], sz * n_in[:, 0] + cz * n_in[:, 1], torch.zeros_like(cz)], -1)
        u = u / torch.linalg.norm(u, dim=-1, keepdim=True)
        yaw_tcp = torch.atan2(u[:, 0], -u[:, 1])
        q = top_down_quat_torch(yaw_tcp)
        lead = self.lead if self.eff is None else float(self.eff["lead"])
        tip_z = self.pad_tip_z if self.eff is None else float(self.eff["tip_z"])
        x_off = 0.0 if self.eff is None else float(self.eff["x_off"])
        z_off = 0.0 if self.eff is None else float(self.eff["z_off"])
        z_tcp = (h * H + z_off).clamp(min=0.008 + tip_z)
        x_tcp = torch.stack([torch.cos(yaw_tcp), torch.sin(yaw_tcp), torch.zeros_like(yaw_tcp)], -1)
        c = c - x_tcp * x_off                                     # functional point offset along the TCP x axis
        pre = c - u * (lead + 0.03); pre[:, 2] = z_tcp
        hi = pre.clone(); hi[:, 2] = self.z_clear
        touch = c - u * lead; touch[:, 2] = z_tcp
        end = touch + u * dist[:, None]; end[:, 2] = z_tcp
        ret = end - u * 0.02; ret[:, 2] = self.z_clear
        self.fol.append(mask, hi, q, speed=0.3, tol=0.01, timeout=50, hold=1, tag=1)
        self.fol.append(mask, pre, q, speed=0.15, tol=0.006, timeout=40, hold=2, tag=1)
        self.fol.append(mask, end, q, speed=speed.clamp(0.02, 0.15), tol=0.004, timeout=80, hold=6, tag=2)
        self.fol.append(mask, ret, q, speed=0.3, tol=0.01, timeout=40, hold=2, tag=3)
        yaw, _, _ = quat_to_euler_zyx(qc)
        self.phase_start_yaw[mask, k[mask].clamp(max=2)] = yaw[mask]

    def step(self, info_prev=None):
        """Schedule phases, act, step the env. Returns (obs, rew, term, trunc, info, action)."""
        from bdex.envs.cube_contact_transfer import quat_to_euler_zyx
        need = self.fol.done & ~self.finished
        start = need & (self.phase < self.K)
        if start.any():
            self._phase_waypoints(start, self.phase)
            self.phase = torch.where(start, self.phase + 1, self.phase)
        done_all = need & (self.phase >= self.K)
        if done_all.any():       # final retreat to a safe pose, then idle (hold for the success predicate)
            tcp = self.u.agent.tcp.pose
            p = tcp.p.clone(); p[:, 2] = self.z_clear + 0.05
            self.fol.append(done_all, p, tcp.q, speed=0.3, tol=0.01, timeout=40, hold=1, tag=4)
            self.finished |= done_all
        a = self.fol.act()
        out = self.env.step(a)
        info = out[4]
        # bookkeeping of what happened during the push waypoint (tag 2) of each phase
        k = (self.phase - 1).clamp(0, 2)
        ar = torch.arange(self.n, device=self.dev)
        pushing = self.fol.current_tag() == 2
        self.wall_in_phase[ar, k] |= pushing & info["wall_contacted"] & (info["f_wall"] > 0.5)
        self.contact_in_phase[ar, k] |= pushing & (info["f_robot"] > 0.5)
        yaw, _, _ = quat_to_euler_zyx(self.u.cube.pose.q)
        self.yaw_in_phase[ar, k] = torch.atan2(torch.sin(yaw - self.phase_start_yaw[ar, k]), torch.cos(yaw - self.phase_start_yaw[ar, k]))
        self.t += 1
        return out + (a,)
