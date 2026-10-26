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
        self.last_timeout = torch.zeros(n, dtype=torch.bool, device=dev)   # waypoint advanced by timeout (not reached)
        self.last_tag = torch.zeros(n, dtype=torch.int32, device=dev)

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
        self.last_timeout = advance & ~(reached & (self.held > self.wp_hold[ar, i]))
        self.last_tag = torch.where(self.done, torch.full_like(self.idx, -1), self.wp_tag[ar, i])
        self.idx = torch.where(advance, self.idx + 1, self.idx)
        self.t_wp = torch.where(advance, torch.zeros_like(self.t_wp), self.t_wp)
        self.held = torch.where(advance, torch.zeros_like(self.held), self.held)
        for h in self.hooks:
            h(self, advance)
        return a


def tool_footprint(tool_id: str, preflight: dict, device, radius=0.06, max_pts=600):
    """Tool collision vertices in the TCP frame (settled grasp): `near` = vertices within `radius` (xy) of the functional
    centre, used for the push lead (how far the tool extends beyond its functional centre along the push direction,
    restricted to the vertices that are inside the cuboid's height band at the planned TCP height); `all` = a subsample
    of every vertex, used for the environment-collision screen. Everything is derived from the grasp; no per-tool
    constants."""
    from bdex.contact_redistribution.tools import tool_vertices
    from bdex.geometry import quat_to_mat
    V = tool_vertices(tool_id)
    T = np.eye(4); T[:3, :3] = quat_to_mat(np.asarray(preflight["grasp"]["T_tcp_tool"][3:])); T[:3, 3] = preflight["grasp"]["T_tcp_tool"][:3]
    Vt = (T @ np.c_[V, np.ones(len(V))].T).T[:, :3]
    eff = preflight["effector_offset"]
    f_xy = np.array([eff["x_off"], eff.get("y_off", 0.0)])
    near = Vt[np.linalg.norm(Vt[:, :2] - f_xy, axis=1) < radius]
    if len(near) < 3:
        near = Vt
    rng = np.random.default_rng(0)
    if len(Vt) > max_pts:
        Vt = Vt[rng.choice(len(Vt), max_pts, replace=False)]
    if len(near) > max_pts:
        near = near[rng.choice(len(near), max_pts, replace=False)]
    t = lambda a: torch.as_tensor(np.asarray(a), dtype=torch.float32, device=device)
    return dict(near=t(near), all=t(Vt), f_xy=t(f_xy))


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
        self.fp = None                                            # tool footprint (TCP frame), see tool_footprint
        if self.eff is not None and getattr(self.u, "tool", None) is not None and self.u.preflight is not None:
            self.fp = tool_footprint(self.u.tool_id, self.u.preflight, self.dev)
        cfgw = self.u.cfg["wall"]
        # transit height: clear the wall with the lowest effector point (jaw pad tips or tool tip) by 3 cm
        tip = self.pad_tip_z if self.eff is None else float(self.eff["tip_z"])
        wall_h = cfgw["ledge_height"] if self.u.wall_variant == "ledge" else cfgw["height"]
        self.z_clear = max(z_clear, (wall_h + tip + 0.03) if (self.u.wall is not None and self.fp is not None) else z_clear)
        # environment boxes for the collision screen: [xmin, xmax, ymin, ymax, zmin, zmax], inflated by 1 cm
        boxes = []
        if self.u.wall is not None:
            wh = cfgw["ledge_height"] if self.u.wall_variant == "ledge" else cfgw["height"]
            boxes.append([cfgw["x_center"] - cfgw["length"] / 2, cfgw["x_center"] + cfgw["length"] / 2, cfgw["y_wall"], cfgw["y_wall"] + (cfgw.get("ledge_thickness", cfgw["thickness"]) if self.u.wall_variant == "ledge" else cfgw["thickness"]), 0.0, wh])
        if self.u.corner is not None:
            boxes.append([cfgw["corner_x"], cfgw["corner_x"] + cfgw["thickness"], cfgw["y_wall"] - 0.5, cfgw["y_wall"], 0.0, cfgw["height"]])
        self.boxes = torch.as_tensor(boxes, dtype=torch.float32, device=self.dev) if boxes else None
        ab = torch.tensor([finger_geom["aabb_tcp_min"], finger_geom["aabb_tcp_max"]], dtype=torch.float32, device=self.dev)
        self.grip_pts = torch.stack([torch.tensor([ab[i, 0], ab[j, 1], ab[k, 2]]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]).to(self.dev)
        self.base_xy = torch.as_tensor(self.u.cfg["robot"]["base_pos"][:2], dtype=torch.float32, device=self.dev)
        self.reach = 0.70            # measured: top-down TCP tracks targets up to 0.70 m from the base (z <= 0.10) with < 1 mm error
        import os
        self.goal_type = getattr(self.u, "goal_type", "yaw")
        # v3c: a push/press waypoint ends when the contact force exceeds this (compliant push). Orientation goals only: on the yaw-with-wall task the
        # stop truncates the push against the wall and the CEM finds brittle plans (goal_only held-out 0.12 with the stop vs 0.91 without, CPU, 2026-10-25).
        default_stop = self.u.cfg["robot"].get("push_force_stop", 40.0) if self.goal_type == "flip" else float("inf")
        self.force_stop = float(os.environ.get("BDEX_PUSH_FORCE_STOP", default_stop))
        self.press_force = float(os.environ.get("BDEX_PRESS_FORCE", "0"))          # > 0: force-regulated top presses (N)
        self.press_gain = float(os.environ.get("BDEX_PRESS_GAIN", "0.0002"))       # m of commanded penetration per N of force error per step
        self.press_pen_max = float(os.environ.get("BDEX_PRESS_PEN_MAX", "0.012"))  # m
        if self.press_force > 0:
            self.force_stop = float(os.environ.get("BDEX_PRESS_STOP", "80"))         # the regulator bounds the force; the stop only guards the 80 N failure limit
        self._pen = torch.zeros(self.n, device=self.dev); self._f_last = torch.zeros(self.n, device=self.dev)
        self._was_pressing = torch.zeros(self.n, dtype=torch.bool, device=self.dev); self._contacted = torch.zeros(self.n, dtype=torch.bool, device=self.dev)
        self.K = 0
        self.params = None
        self.phase = torch.zeros(self.n, dtype=torch.int32, device=self.dev)
        self.phase_start_yaw = torch.zeros(self.n, 3, device=self.dev)
        self.phase_start_q = torch.zeros(self.n, 3, 4, device=self.dev); self.phase_start_q[..., 0] = 1.0
        self.atlas = None                                          # optional mesh contact atlas: faces >= 6 index its patches
        self.finished = torch.zeros(self.n, dtype=torch.bool, device=self.dev)
        self.wall_in_phase = torch.zeros(self.n, 3, dtype=torch.bool, device=self.dev)
        self.yaw_in_phase = torch.zeros(self.n, 3, device=self.dev)
        self.contact_in_phase = torch.zeros(self.n, 3, dtype=torch.bool, device=self.dev)
        self.timeout_in_phase = torch.zeros(self.n, 3, dtype=torch.int32, device=self.dev)   # approach waypoints not reached
        self.infeasible_in_phase = torch.zeros(self.n, 3, dtype=torch.bool, device=self.dev) # rejected by the geometric screen
        self.t = 0

    def set_atlas(self, atlas: dict | None):
        """atlas: dict with lists p (N,3) object-frame points, n (N,3) outward normals, t1, t2 (N,3) tangents, spread (N,) metres."""
        if atlas is None:
            self.atlas = None; return
        t = lambda k: torch.as_tensor(np.asarray(atlas[k], np.float32), device=self.dev)
        self.atlas = dict(p=t("p"), n=t("n"), t1=t("t1"), t2=t("t2"), spread=t("spread"))

    def set_plans(self, params: torch.Tensor):
        """params: (n, K, 6..8) = face, s, h, delta, dist, speed[, psi[, elev]] per phase (psi: tool yaw vs push direction;
        elev: elevation angle of the push direction, > 0 = the effector rises while pushing)."""
        params = params.to(self.dev).float()
        if params.shape[-1] < 8:
            params = torch.cat([params, torch.zeros(*params.shape[:-1], 8 - params.shape[-1], device=self.dev)], -1)
        self.params = params
        self.K = params.shape[1]
        self.phase[:] = 0
        self.finished[:] = False
        self.fol.clear()
        self.fol.jaw[:] = 1.0
        self.wall_in_phase[:] = False
        self.yaw_in_phase[:] = 0.0
        self.contact_in_phase[:] = False
        self.timeout_in_phase[:] = 0
        self.infeasible_in_phase[:] = False
        self._pen[:] = 0.0; self._f_last[:] = 0.0; self._was_pressing[:] = False; self._contacted[:] = False
        self.t = 0

    def _phase_waypoints(self, mask: torch.Tensor, k: torch.Tensor):
        """Append the waypoints of phase k (per env) for envs in mask, from the current cuboid pose."""
        from bdex.contact_redistribution.geometry import quat_to_mat_torch
        from bdex.envs.cube_contact_transfer import quat_to_euler_zyx
        ar = torch.arange(self.n, device=self.dev)
        P = self.params[ar, k.clamp(max=self.K - 1)]
        face_raw = P[:, 0].long()
        face = face_raw.clamp(0, 5)
        s, h, delta, dist, speed, psi = P[:, 1], P[:, 2], P[:, 3], P[:, 4], P[:, 5], P[:, 6]
        self._dist = dist
        self._elev = P[:, 7]
        pc, qc = self.u.cube.pose.p, self.u.cube.pose.q
        R = quat_to_mat_torch(qc)
        # six body faces (+x, +y, -x, -y, +z, -z); the contact geometry is built in the WORLD frame from the measured
        # orientation, so the same parametrisation works upright and after a tumble: a face whose outward normal is not
        # horizontal (|n_z| >= 0.5) cannot be pushed horizontally and is rejected for this phase.
        body_n = torch.tensor([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], device=self.dev, dtype=torch.float32)[face]
        n_w = (R @ body_n[..., None]).squeeze(-1)
        n_h = n_w.clone(); n_h[:, 2] = 0.0
        horiz = torch.linalg.norm(n_h, dim=-1)
        vertical_face = horiz < 0.5                                 # face normal (nearly) vertical: top face (pressable) or bottom face (rejected)
        bottom_face = vertical_face & (n_w[:, 2] < 0)
        n_h = n_h / horiz.clamp(min=1e-6)[:, None]
        t_w = torch.stack([-n_h[:, 1], n_h[:, 0], torch.zeros_like(horiz)], -1)
        half = lambda d: (self.dims[None, :] / 2 * (R.transpose(1, 2) @ d[..., None]).squeeze(-1).abs()).sum(-1)   # box half-extent along a world direction
        half_n, half_t = half(n_h), half(t_w)
        e_z = torch.tensor([0.0, 0.0, 1.0], device=self.dev).expand(self.n, 3)
        e_x = torch.tensor([1.0, 0.0, 0.0], device=self.dev).expand(self.n, 3)
        e_y = torch.tensor([0.0, 1.0, 0.0], device=self.dev).expand(self.n, 3)
        H = 2 * half(e_z)                                           # current height of the box in the world (per env)
        c = pc + n_h * half_n[:, None] + t_w * (s * half_t)[:, None]
        c[:, 2] = pc[:, 2] + (h - 0.5) * H
        n_in = -n_h
        cz, sz = torch.cos(delta), torch.sin(delta)
        u = torch.stack([cz * n_in[:, 0] - sz * n_in[:, 1], sz * n_in[:, 0] + cz * n_in[:, 1], torch.zeros_like(cz)], -1)
        u = u / torch.linalg.norm(u, dim=-1, keepdim=True)
        # top face: press from above at (s, h) on the face, direction = down tilted by `elev` toward the horizontal direction delta
        # (the DexCanvas tumble: the finger presses down on the far top edge, then pushes the tilted edge forward)
        c_top = pc + e_z * half(e_z)[:, None] + e_x * (s * half(e_x))[:, None] + e_y * ((2 * h - 1) * half(e_y))[:, None]
        ev = self._elev.clamp(min=0.0)
        u_top = torch.stack([torch.sin(ev) * cz, torch.sin(ev) * sz, -torch.cos(ev)], -1)
        top = vertical_face & ~bottom_face
        c = torch.where(top[:, None], c_top, c)
        u = torch.where(top[:, None], u_top, u)
        if self.atlas is not None:                         # mesh patches: contact point and normal from the atlas, offsets in the patch plane
            patch = face_raw >= 6
            if patch.any():
                idx = (face_raw - 6).clamp(0, self.atlas["p"].shape[0] - 1)
                p_o = self.atlas["p"][idx] + self.atlas["t1"][idx] * (s * self.atlas["spread"][idx])[:, None] + self.atlas["t2"][idx] * ((2 * h - 1) * self.atlas["spread"][idx])[:, None]
                c_p = pc + (R @ p_o[..., None]).squeeze(-1)
                n_p = (R @ self.atlas["n"][idx][..., None]).squeeze(-1)
                n_ph = n_p.clone(); n_ph[:, 2] = 0.0; hz = torch.linalg.norm(n_ph, dim=-1); n_ph = n_ph / hz.clamp(min=1e-6)[:, None]
                top_p = n_p[:, 2] >= 0.5; bottom_p = n_p[:, 2] <= -0.5
                n_in_p = -n_ph
                u_side = torch.stack([cz * n_in_p[:, 0] - sz * n_in_p[:, 1], sz * n_in_p[:, 0] + cz * n_in_p[:, 1], torch.zeros_like(cz)], -1)
                u_p = torch.where(top_p[:, None], u_top, u_side)
                c = torch.where(patch[:, None], c_p, c); u = torch.where(patch[:, None], u_p, u)
                top = torch.where(patch, top_p, top); bottom_face = torch.where(patch, bottom_p, bottom_face)
        self._top = top
        # TCP yaw: with psi = 0 the TCP y axis is the push direction (jaw: leading outer finger face); a tool may be
        # turned by psi about the vertical, its functional centre stays at the contact point.
        yaw, _, _ = quat_to_euler_zyx(qc)
        self.phase_start_yaw[mask, k[mask].clamp(max=2)] = yaw[mask]
        self.phase_start_q[mask, k[mask].clamp(max=2)] = qc[mask]
        yaw_u = torch.where(top, torch.atan2(torch.cos(delta), -torch.sin(delta)), torch.atan2(u[:, 0], -u[:, 1]))   # TCP y axis along the (horizontal) push direction
        tip_z = self.pad_tip_z if self.eff is None else float(self.eff["tip_z"])
        z_off = 0.0 if self.eff is None else float(self.eff["z_off"])
        z_tcp = (c[:, 2] + z_off).clamp(min=0.008 + tip_z)
        z_tcp = torch.where(top, c[:, 2] + tip_z, z_tcp)          # pressing: the lowest effector point (pad tip / tool tip) at the face
        if self.fp is None:
            cands = torch.zeros(1, device=self.dev)
        else:   # tools: the sampled yaw psi is projected onto the nearest geometrically feasible yaw (12 candidates)
            cands = torch.arange(12, device=self.dev) * (2 * np.pi / 12)
        best_ok = torch.zeros(self.n, dtype=torch.bool, device=self.dev)
        best_dpsi = torch.full((self.n,), 1e9, device=self.dev)
        best = {}
        for dpsi in cands:
            psi_c = torch.atan2(torch.sin(psi + dpsi), torch.cos(psi + dpsi)) if self.fp is not None else torch.zeros_like(psi)
            pose = self._effector_poses(c, u, yaw_u, psi_c, z_tcp, H)
            ok = self._screen(pose)
            d = (psi_c - psi).abs() if self.fp is not None else torch.zeros_like(psi)
            d = torch.minimum(d, 2 * np.pi - d)
            take = ok & (~best_ok | (d < best_dpsi))
            if not best:
                best = {kk: v.clone() for kk, v in pose.items()}
            for kk, v in pose.items():
                best[kk][take] = v[take]
            best_dpsi = torch.where(take, d, best_dpsi)
            best_ok |= ok
        pre, hi, touch, end, ret, q = best["pre"], best["hi"], best["touch"], best["end"], best["ret"], best["q"]
        best_ok &= ~bottom_face
        rej = mask & ~best_ok
        self.infeasible_in_phase[rej, k[rej].clamp(max=2)] = True
        mask = mask & best_ok
        if not mask.any():
            return
        self.fol.append(mask, hi, q, speed=0.3, tol=0.01, timeout=50, hold=1, tag=1)
        self.fol.append(mask, pre, q, speed=0.15, tol=0.006, timeout=40, hold=2, tag=1)
        lifted = mask & (self._elev.abs() > 0.05) & ~self._top
        if lifted.any():         # a lifted side push rises only after the touch point, otherwise the pad passes over the object
            self.fol.append(lifted, touch, q, speed=speed.clamp(0.02, 0.15), tol=0.004, timeout=40, hold=0, tag=2)
        self.fol.append(mask, end, q, speed=speed.clamp(0.02, 0.15), tol=0.004, timeout=80, hold=6, tag=2)
        self.fol.append(mask, ret, q, speed=0.3, tol=0.01, timeout=40, hold=2, tag=3)

    def _effector_poses(self, c, u, yaw_u, psi, z_tcp, H):
        """TCP waypoints for contact point c, push direction u, effector yaw psi (about the vertical, relative to u)."""
        yaw_tcp = yaw_u + psi
        q = top_down_quat_torch(yaw_tcp)
        x_tcp = torch.stack([torch.cos(yaw_tcp), torch.sin(yaw_tcp), torch.zeros_like(yaw_tcp)], -1)
        y_tcp = torch.stack([torch.sin(yaw_tcp), -torch.cos(yaw_tcp), torch.zeros_like(yaw_tcp)], -1)
        if self.fp is None:
            lead = torch.full_like(z_tcp, self.lead if self.eff is None else float(self.eff["lead"]))
            x_off = 0.0 if self.eff is None else float(self.eff["x_off"])
            c = c - x_tcp * x_off                                 # functional point offset along the TCP x axis
        else:
            # lead along the push direction from the vertices that will be inside the cuboid's height band
            near, f_xy = self.fp["near"], self.fp["f_xy"]
            d_tcp = torch.stack([(u * x_tcp).sum(-1), (u * y_tcp).sum(-1)], -1)          # push direction in the TCP frame
            vz_world = z_tcp[:, None] - near[None, :, 2]                                  # TCP z points down
            band = (vz_world > 0.003) & (vz_world < H[:, None] - 0.003)
            ext = ((near[None, :, :2] - f_xy[None, None]) * d_tcp[:, None]).sum(-1)
            lead = torch.where(band, ext, torch.full_like(ext, -1.0)).max(1).values.clamp(min=0.0)
            c = c - x_tcp * f_xy[0] - y_tcp * f_xy[1]
        dist = self._dist
        pre = c - u * (lead + 0.03)[:, None]; pre[:, 2] = z_tcp
        hi = pre.clone(); hi[:, 2] = self.z_clear
        touch = c - u * lead[:, None]; touch[:, 2] = z_tcp
        end = touch + u * (dist * torch.cos(self._elev))[:, None]; end[:, 2] = z_tcp + dist * torch.sin(self._elev)
        ret = end - u * 0.02; ret[:, 2] = torch.maximum(torch.full_like(z_tcp, self.z_clear), end[:, 2])
        if hasattr(self, "_top") and self._top.any():          # pressing a top face: approach from above along -u, push along the 3D u
            top = self._top[:, None]
            c_t = c.clone(); c_t[:, 2] = z_tcp
            touch_t = c_t
            pre_t = c_t - u * 0.03
            hi_t = pre_t.clone(); hi_t[:, 2] = torch.maximum(pre_t[:, 2], torch.full_like(z_tcp, self.z_clear))
            end_t = touch_t + u * dist[:, None]
            ret_t = end_t.clone(); ret_t[:, 2] = torch.maximum(end_t[:, 2] + 0.05, torch.full_like(z_tcp, self.z_clear))
            pre, hi, touch, end, ret = (torch.where(top, a, b) for a, b in ((pre_t, pre), (hi_t, hi), (touch_t, touch), (end_t, end), (ret_t, ret)))
        return dict(pre=pre, hi=hi, touch=touch, end=end, ret=ret, q=q, x_tcp=x_tcp, y_tcp=y_tcp)

    def _screen(self, pose):
        """Geometric screen (no physics): effector + gripper must not intersect the walls at the pre / touch / end poses
        and the TCP must stay inside the arm's horizontal reach."""
        ok = torch.ones(self.n, dtype=torch.bool, device=self.dev)
        if self.fp is None:        # jaw: physics is the arbiter (as in the v1 runs); the screen exists for grasped tools,
            return ok              # whose long lever can be pushed out of the grasp by the wall before any force is measured
        x_tcp, y_tcp = pose["x_tcp"], pose["y_tcp"]
        for key in ("pre", "touch", "end"):
            p_t = pose[key]
            ok &= torch.linalg.norm(p_t[:, :2] - self.base_xy, dim=-1) <= self.reach
            if self.boxes is not None:
                pts = [self.grip_pts, self.fp["all"]]
                for v in pts:
                    w = (p_t[:, None] + x_tcp[:, None] * v[None, :, 0:1] + y_tcp[:, None] * v[None, :, 1:2]
                         - torch.tensor([0, 0, 1.0], device=self.dev) * v[None, :, 2:3])
                    for b in self.boxes:
                        inside = ((w[..., 0] > b[0] - 0.01) & (w[..., 0] < b[1] + 0.01) & (w[..., 1] > b[2] - 0.01) & (w[..., 1] < b[3] + 0.01)
                                  & (w[..., 2] < b[5] + 0.01))
                        ok &= ~inside.any(1)
        return ok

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
        if self.press_force > 0 and hasattr(self, "_top") and self._top.any():
            # force-regulated loading for top presses (opt-in, BDEX_PRESS_FORCE=<N>): while the push waypoint of a press runs, the follower keeps
            # the horizontal motion and the vertical command becomes an integrator on the commanded penetration that tracks the target
            # contact force, so the pad stays loaded on the edge whatever the exact contact height (hybrid force / position control)
            pressing = (self.fol.current_tag() == 2) & self._top & ~self.fol.done
            started = pressing & ~self._was_pressing
            self._pen = torch.where(started, torch.zeros_like(self._pen), self._pen)
            self._contacted = torch.where(started, torch.zeros_like(self._contacted), self._contacted) | (pressing & (self._f_last > 1.0))
            reg = pressing & self._contacted                 # approach under position control; regulate only after first contact
            err = self.press_force - self._f_last
            self._pen = torch.where(reg, (self._pen + self.press_gain * err).clamp(0.0, self.press_pen_max), self._pen)
            a_z = (-self._pen * TRACK_GAIN / self.fol.pos_step).clamp(-1, 1)
            a[:, 2] = torch.where(reg, a_z, a[:, 2])
            self._was_pressing = pressing
        out = self.env.step(a)
        info = out[4]
        self._f_last = info["f_robot"].float()
        over = (self.fol.current_tag() == 2) & (info["f_robot"] > self.force_stop) & ~self.fol.done
        if over.any():           # force-limited push: skip the rest of the push waypoint (the retreat follows)
            self.fol.idx = torch.where(over, self.fol.idx + 1, self.fol.idx)
            self.fol.t_wp = torch.where(over, torch.zeros_like(self.fol.t_wp), self.fol.t_wp)
            self.fol.held = torch.where(over, torch.zeros_like(self.fol.held), self.fol.held)
        # bookkeeping of what happened during the push waypoint (tag 2) of each phase
        k = (self.phase - 1).clamp(0, 2)
        ar = torch.arange(self.n, device=self.dev)
        self.timeout_in_phase[ar, k] += (self.fol.last_timeout & (self.fol.last_tag == 1)).int()
        pushing = self.fol.current_tag() == 2
        self.wall_in_phase[ar, k] |= pushing & info["wall_contacted"] & (info["f_wall"] > 0.5)
        self.contact_in_phase[ar, k] |= pushing & (info["f_robot"] > 0.5)
        yaw, _, _ = quat_to_euler_zyx(self.u.cube.pose.q)
        if self.goal_type == "flip":
            dq = (self.u.cube.pose.q * self.phase_start_q[ar, k]).sum(-1).abs().clamp(max=1.0)
            self.yaw_in_phase[ar, k] = 2 * torch.arccos(dq)
        else:
            self.yaw_in_phase[ar, k] = torch.atan2(torch.sin(yaw - self.phase_start_yaw[ar, k]), torch.cos(yaw - self.phase_start_yaw[ar, k]))
        self.t += 1
        return out + (a,)
