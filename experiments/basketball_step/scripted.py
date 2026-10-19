"""Fallback stage A: transparent, handcrafted closed-loop plans per condition (same env, action space and success).

Plan ("riser-assisted lift", hypotheses of sec. 2 adapted to the zero-clearance start):
  approach  move the effector behind/below the ball (above it first, then down, never through it);
  lift      push into the ball's lower -x quadrant along an upward-inclined direction so the ball is pinned against
            the riser face and rolls/slides up it (blade/pan/plate/fingertips support it from below);
  transfer  once the ball center is above H + R + margin, push +x so it rolls over the edge onto the platform;
  release   withdraw -x and up, wait for the ball to settle (success needs no robot/tool contact).
Closed loop: every step re-targets from the measured ball pose. The controller only emits EE delta actions + jaw
command (the PPO action space); it never sets ball or tool state. Parameters (sweepable): push angle, push depth,
contact height, lift speed, transfer height margin, effector point/tilt.

Effector point e (world) = TCP for the bare gripper, else the tool's functional point (spatula leading edge, plate/pan
rim point nearest the ball) taken from the measured tool pose.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import torch
from transforms3d.euler import euler2mat
from transforms3d.quaternions import quat2mat

import bstep.env as E


@dataclass
class PlanParams:
    push_angle_deg: float = 45.0       # push direction above horizontal during the lift
    contact_angle_deg: float = 45.0    # contact point angle below the ball's horizontal on the -x side
    push_depth: float = 0.02           # how far the effector target goes into the ball surface (m)
    approach_clear: float = 0.07       # clearance behind the ball during approach (m)
    transfer_margin: float = 0.03      # ball center above H + R before pushing over the edge (m)
    transfer_angle_deg: float = 25.0   # contact angle below horizontal during the transfer push
    gain: float = 1.0                  # P gain from position error to normalized action (1 = 2 cm/step at 2 cm error)
    tool_tilt_deg: float = 0.0         # rotation about the world y axis applied once at the start (tools)
    effector: str = "auto"             # "tcp" | "edge" | "rim" | "auto"
    settle_steps: int = 25
    lift_offset: float = 0.03          # feed-forward: lift target this far above the contact-following target (m)
    approach_low_z: float = 0.03       # effector height when moving in behind the ball (m)
    phase_timeout: int = 60            # approach phases advance after this many steps
    roll_deg: float = 0.0              # effector orientation: rotation about world x (the start approach axis)
    pitch_deg: float = 0.0             # then about world y (tips down for positive values)
    yaw_deg: float = 0.0               # then about world z
    jaw: float = 1.0                   # jaw command (-1 open .. +1 closed); tools always +1
    lift_speed_cap: float = 1.0        # cap on the normalized translation command during lift/transfer
    plan: str = "push"                 # "push" (riser-assisted push) | "wedge" (insert a thin edge under the ball)
    z_insert: float = 0.006            # wedge: effector (edge) height while sliding under the ball (m)
    insert_beyond: float = 0.02        # wedge: insert until the edge is this far past the ball center in +x (m)
    wall_stop: float = 0.015           # wedge: never push the edge closer than this to the riser face (m)
    lift_clear: float = 0.03           # wedge: lift the edge to H + lift_clear before moving over the platform
    over_dist: float = 0.16            # wedge: +x travel over the platform
    edge_down_deg: float = 0.0         # wedge (tools): pitch the leading edge down by this much
    f_max: float = 25.0                # wedge: measured effector->ball force limit (N); stop advancing / back off
    lat_gain: float = 2.0              # wedge: extra gain on the lateral (y) error to keep the ball centered
    backoff_max: float = 0.015         # wedge: max total back-off in x during the lift (m)
    carry_pitch_deg: float | None = None   # wedge: after insertion, re-orient to this pitch (tips up < 0) to cradle the ball
    tip_pitch_deg: float = 35.0        # wedge (cradle): pitch used over the platform to roll the ball off the fork
    carry_clear: float = 0.04          # wedge (cradle): edge height above H before moving over the platform


def _scale(v, cap):
    """Uniformly shrink a command so its largest component is <= cap (per-component clipping would bend the axis)."""
    m = np.abs(v).max()
    return v if m <= cap else v * (cap / m)


class ScriptedPlan:
    def __init__(self, env, params: PlanParams):
        self.env = env
        self.u = env.unwrapped
        self.p = params
        self.n = self.u.num_envs
        self.phase = np.zeros(self.n, dtype=int)        # 0 approach-high 1 approach-low 2 lift 3 transfer 4 release 5 done
        self.t_phase = np.zeros(self.n, dtype=int)
        self.tilt_done = np.zeros(self.n)
        self.x_lift = np.zeros(self.n)      # wedge: per-env x of the edge during the lift
        self.x_lift0 = np.zeros(self.n)     # wedge: per-env x where the lift started (back-off origin)
        self.z_over_i = np.zeros(self.n)
        g = self.u.geom
        self.g = g
        Rb = self.u.agent.robot.pose.to_transformation_matrix()[0, :3, :3].cpu().numpy()
        self.R_base_T = Rb.T                              # EE commands are in the robot root frame
        R0 = self.u.agent.tcp.pose.to_transformation_matrix()[0, :3, :3].cpu().numpy()
        self.R_goal = euler2mat(np.deg2rad(params.roll_deg), np.deg2rad(params.pitch_deg), np.deg2rad(params.yaw_deg), "sxyz") @ R0
        mk = lambda p: euler2mat(np.deg2rad(params.roll_deg), np.deg2rad(p), np.deg2rad(params.yaw_deg), "sxyz") @ R0
        self.R_carry = mk(params.carry_pitch_deg) if params.carry_pitch_deg is not None else self.R_goal
        self.R_tip = mk(params.tip_pitch_deg)

    def effector_point(self, ball_p):
        u = self.u
        tcp = u.agent.tcp.pose.p.cpu().numpy()
        if u.tool is None or self.p.effector == "tcp":
            return tcp
        T = u.tool.pose
        p, q = T.p.cpu().numpy(), T.q.cpu().numpy()
        fr = u.tool_meta["functional_region"]
        out = np.zeros_like(tcp)
        for i in range(self.n):
            Rm = quat2mat(q[i])
            if self.p.plan == "wedge" and fr["kind"] == "disc":   # leading rim point along +x world
                c = p[i] + Rm @ np.asarray(fr["center"])
                n = Rm[:, 2]
                d = np.array([1.0, 0, 0]) - n * n[0]
                d = d / (np.linalg.norm(d) + 1e-9)
                out[i] = c + d * fr["outer_radius"]
            elif fr["kind"] == "blade":
                out[i] = p[i] + Rm @ np.asarray(fr["leading_edge"])
            else:          # rim point of the disc nearest the ball (in the horizontal plane of the tool)
                c = p[i] + Rm @ np.asarray(fr["center"])
                d = ball_p[i] - c
                n = Rm[:, 2]
                d = d - n * (d @ n)
                d = d / (np.linalg.norm(d) + 1e-9)
                out[i] = c + d * fr["outer_radius"]
        return out

    def __call__(self, obs=None):
        if self.p.plan == "wedge":
            return self.wedge()
        u, P, g = self.u, self.p, self.g
        bp = u.ball.pose.p.cpu().numpy()
        e = self.effector_point(bp)
        a = np.zeros((self.n, 7), dtype=np.float32)
        a[:, 6] = 1.0 if u.tool is not None else P.jaw
        Rc = u.agent.tcp.pose.to_transformation_matrix()[:, :3, :3].cpu().numpy()
        R = g.R
        for i in range(self.n):
            ph = self.phase[i]
            b = bp[i]
            ca = np.deg2rad(P.contact_angle_deg)
            if ph == 0:
                tgt = np.array([b[0] - R - P.approach_clear, b[1], max(e[i][2], 2 * R + 0.06)])
                if np.linalg.norm(tgt[:2] - e[i][:2]) < 0.015 or self.t_phase[i] > P.phase_timeout:
                    self.phase[i] = 1
            elif ph == 1:
                tgt = np.array([b[0] - R - P.approach_clear, b[1], P.approach_low_z])
                if (abs(e[i][2] - tgt[2]) < 0.015 and np.linalg.norm(tgt[:2] - e[i][:2]) < 0.02) or self.t_phase[i] > P.phase_timeout:
                    self.phase[i] = 2
            elif ph == 2:
                pa = np.deg2rad(P.push_angle_deg)
                contact = b + R * np.array([-np.cos(ca), 0, -np.sin(ca)])
                tgt = contact + P.push_depth * np.array([np.cos(pa), 0, np.sin(pa)]) + np.array([0, 0, P.lift_offset])
                if b[2] >= g.H + R + P.transfer_margin:
                    self.phase[i] = 3
            elif ph == 3:
                ta = np.deg2rad(P.transfer_angle_deg)
                contact = b + R * np.array([-np.cos(ta), 0, -np.sin(ta)])
                tgt = contact + P.push_depth * np.array([1.0, 0, 0.3])
                if b[0] >= g.x_edge + R + 0.05:
                    self.phase[i] = 4
            elif ph == 4:
                tgt = np.array([b[0] - R - 0.12, b[1], b[2] + 0.05])
                if self.t_phase[i] > P.settle_steps:
                    self.phase[i] = 5
            else:
                tgt = e[i]
            if self.phase[i] != ph:
                self.t_phase[i] = 0
            self.t_phase[i] += 1
            cap = P.lift_speed_cap if self.phase[i] in (2, 3) else 1.0
            a[i, :3] = _scale(self.R_base_T @ (P.gain * (tgt - e[i]) / 0.02), cap)
            Re = self.R_goal @ Rc[i].T                       # orientation error (world), axis-angle
            ang = np.arccos(np.clip((np.trace(Re) - 1) / 2, -1, 1))
            if ang > 1e-4:
                ax = np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]]) / (2 * np.sin(ang))
                # measured (profile in README): a +1 rotation command turns the TCP about the NEGATIVE root axis
                a[i, 3:6] = -_scale(self.R_base_T @ (ax * ang) / 0.08, 1.0)
        return torch.as_tensor(a, device=u.device)


    # ---------------------------------------------------------------- wedge plan
    def _command(self, a, i, tgt, e, cap=1.0):
        """Lateral (y) centering has priority; the x/z motion gets the remaining command budget (capped)."""
        err = (tgt - e) * self.p.gain / 0.02
        lat = self.R_base_T @ np.array([0.0, self.p.lat_gain * err[1], 0.0])
        lat = _scale(lat, 1.0)
        oth = _scale(self.R_base_T @ np.array([err[0], 0.0, err[2]]), cap)
        lo, hi = 0.0, 1.0
        for _ in range(12):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if np.abs(lat + mid * oth).max() <= 1.0 else (lo, mid)
        a[i, :3] = lat + lo * oth

    def wedge(self):
        u, P, g = self.u, self.p, self.g
        bp = u.ball.pose.p.cpu().numpy()
        e = self.effector_point(bp)
        a = np.zeros((self.n, 7), dtype=np.float32)
        a[:, 6] = 1.0 if u.tool is not None else P.jaw
        Rc = u.agent.tcp.pose.to_transformation_matrix()[:, :3, :3].cpu().numpy()
        R = g.R
        x_wall = g.x_edge - P.wall_stop
        m = getattr(u, "_m", None)
        fb = np.zeros(self.n)
        if m is not None:
            fb = (torch.linalg.norm(m["f_tool"], dim=-1) + torch.linalg.norm(m["f_grip"], dim=-1)).cpu().numpy()
        for i in range(self.n):
            ph, b, cap = self.phase[i], bp[i], 1.0
            if ph == 0:      # high, behind the ball
                tgt = np.array([b[0] - R - P.approach_clear, b[1], max(e[i][2], 2 * R + 0.08)])
                done = np.linalg.norm(tgt[:2] - e[i][:2]) < 0.015
            elif ph == 1:    # down to insertion height, still behind the ball
                tgt = np.array([b[0] - R - P.approach_clear, b[1], P.z_insert])
                done = abs(e[i][2] - tgt[2]) < 0.006 and np.linalg.norm(tgt[:2] - e[i][:2]) < 0.015
            elif ph == 2:    # slide the edge in under the ball (the riser stops the ball)
                xt = min(b[0] + P.insert_beyond, x_wall)
                tgt = np.array([xt, b[1], P.z_insert])
                cap = P.lift_speed_cap
                done = e[i][0] >= xt - 0.01 or fb[i] > P.f_max
                if done:
                    self.x_lift[i] = self.x_lift0[i] = e[i][0]
            elif ph == 3 and P.carry_pitch_deg is not None:   # cradle: tilt tips up and lift clear of the riser top
                tgt = np.array([self.x_lift[i] - 0.02, b[1], g.H + P.carry_clear + 0.03])
                cap = P.lift_speed_cap
                done = e[i][2] >= g.H + P.carry_clear and b[2] - R >= g.H + 0.01
                if self.t_phase[i] > 120:
                    done = True
            elif ph == 4 and P.carry_pitch_deg is not None:   # cradle: carry over the platform
                tgt = np.array([g.x_edge + P.over_dist, b[1], max(e[i][2], g.H + P.carry_clear)])
                cap = P.lift_speed_cap
                done = b[0] >= g.x_edge + R + 0.03 or self.t_phase[i] > 80
            elif ph == 5 and P.carry_pitch_deg is not None:   # cradle: tip the ball off forward, then lower and pull back
                tgt = np.array([e[i][0] - (0.04 if self.t_phase[i] > 20 else 0.0), b[1], max(g.H + 0.01, e[i][2] - 0.01)])
                done = self.t_phase[i] > 45
            elif ph == 3:    # lift vertically, ball riding on the edge/fork and leaning on the riser
                if fb[i] > 2.5 * P.f_max and self.x_lift[i] > self.x_lift0[i] - P.backoff_max:   # squeezing: back off a little
                    self.x_lift[i] -= 0.002
                elif fb[i] < 0.5 * P.f_max and e[i][0] < x_wall:
                    self.x_lift[i] += 0.001
                tgt = np.array([self.x_lift[i], b[1], e[i][2] + 0.03])
                cap = P.lift_speed_cap
                on_corner = b[0] >= g.x_edge - R + 0.02 and b[2] >= g.H + 0.04   # ball resting on the riser edge
                done = (b[2] - R >= g.H + P.lift_clear) or on_corner or e[i][2] >= g.H + 0.15
                if done:
                    self.z_over_i[i] = e[i][2]
            elif ph == 4:    # push the ball's back side over the riser edge onto the platform
                ta = np.deg2rad(P.transfer_angle_deg)
                contact = b + R * np.array([-np.cos(ta), 0, -np.sin(ta)])
                tgt = contact + np.array([P.push_depth + 0.01, 0, 0.0])
                tgt[2] = max(tgt[2], g.H + 0.01)          # never drive the effector into the riser top
                cap = P.lift_speed_cap
                done = b[0] >= g.x_edge + R + 0.05 or self.t_phase[i] > 80
            elif ph == 5:    # lower to just above the platform, then pull back out from under the ball
                tgt = np.array([e[i][0] - 0.03 if self.t_phase[i] > 15 else e[i][0], b[1], g.H + 0.004])
                done = self.t_phase[i] > 15 + 25
            elif ph == 6:    # retreat up and back
                tgt = np.array([g.x_edge - 0.1, b[1], g.H + 0.15])
                done = self.t_phase[i] > P.settle_steps
            else:
                tgt = e[i]
                done = False
            if ph in (0, 1) and self.t_phase[i] > P.phase_timeout:
                done = True
            if done:
                self.phase[i] += 1
                self.t_phase[i] = 0
            self.t_phase[i] += 1
            self._command(a, i, tgt, e[i], cap)
            Rg = self.R_goal
            if P.carry_pitch_deg is not None and self.phase[i] in (3, 4):
                Rg = self.R_carry
            elif P.carry_pitch_deg is not None and self.phase[i] == 5:
                Rg = self.R_tip
            Re = Rg @ Rc[i].T
            ang = np.arccos(np.clip((np.trace(Re) - 1) / 2, -1, 1))
            if ang > 1e-4:
                ax = np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]]) / (2 * np.sin(ang))
                a[i, 3:6] = -_scale(self.R_base_T @ (ax * ang) / 0.08, 1.0)
        return torch.as_tensor(a, device=u.device)


def run_plan(condition, params: PlanParams, seeds, max_steps=None, record=False, exec_noise=0.0):
    """Run the plan on CPU sim, one seed at a time. Returns per-seed outcome dicts (and transitions if record)."""
    import gymnasium as gym
    env = gym.make("BasketballStep-v0", condition=condition, num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose",
                   reward_mode="dense")
    max_steps = max_steps or E.TASK["sim"]["max_episode_steps"]
    out = []
    for s in seeds:
        obs, _ = env.reset(seed=int(s))
        plan = ScriptedPlan(env, params)
        tr = dict(obs=[], act=[], rew=[], next_obs=[], term=[], state=[]) if record else None
        res = dict(seed=int(s), success=False, fail=False, peak_h=0.0, crossed=False, steps=max_steps)
        nrng = np.random.RandomState(int(s) + 7)
        for t in range(max_steps):
            a = plan(obs)
            if record:
                tr["obs"].append(obs[0].cpu().numpy()); tr["act"].append(a[0].cpu().numpy())
                tr["state"].append(env.unwrapped.get_state()[0].cpu().numpy())
            if exec_noise > 0:     # DART-style: execute a perturbed action, record the expert's clean label
                a = a.clone()
                a[:, :6] = torch.clamp(a[:, :6] + torch.as_tensor(nrng.normal(0, exec_noise, (1, 6)), dtype=a.dtype), -1, 1)
            obs, r, term, trunc, info = env.step(a)
            if record:
                tr["rew"].append(float(r[0])); tr["next_obs"].append(obs[0].cpu().numpy()); tr["term"].append(bool(term[0]))
            res["peak_h"] = float(info["peak_h"][0]); res["crossed"] = bool(info["crossed"][0])
            if bool(info["success"][0]) or bool(info["fail"][0]):
                res.update(success=bool(info["success"][0]), fail=bool(info["fail"][0]), steps=t + 1,
                           tool_dropped=bool(info["tool_dropped"][0]))
                break
        res["final_phase"] = int(plan.phase[0])
        if record:
            res["traj"] = {k: np.asarray(v) for k, v in tr.items()}
        out.append(res)
    env.close()
    return out


