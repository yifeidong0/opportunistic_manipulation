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


class ScriptedPlan:
    def __init__(self, env, params: PlanParams):
        self.env = env
        self.u = env.unwrapped
        self.p = params
        self.n = self.u.num_envs
        self.phase = np.zeros(self.n, dtype=int)        # 0 approach-high 1 approach-low 2 lift 3 transfer 4 release 5 done
        self.t_phase = np.zeros(self.n, dtype=int)
        self.tilt_done = np.zeros(self.n)
        g = self.u.geom
        self.g = g
        Rb = self.u.agent.robot.pose.to_transformation_matrix()[0, :3, :3].cpu().numpy()
        self.R_base_T = Rb.T                              # EE translation commands are in the robot root frame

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
            if fr["kind"] == "blade":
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
        u, P, g = self.u, self.p, self.g
        bp = u.ball.pose.p.cpu().numpy()
        e = self.effector_point(bp)
        a = np.zeros((self.n, 7), dtype=np.float32)
        a[:, 6] = 1.0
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
            a[i, :3] = np.clip(self.R_base_T @ (P.gain * (tgt - e[i]) / 0.02), -1, 1)
        return torch.as_tensor(a, device=u.device)


def run_plan(condition, params: PlanParams, seeds, max_steps=None, record=False):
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
        for t in range(max_steps):
            a = plan(obs)
            if record:
                tr["obs"].append(obs[0].cpu().numpy()); tr["act"].append(a[0].cpu().numpy())
                tr["state"].append(env.unwrapped.get_state()[0].cpu().numpy())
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
