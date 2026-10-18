"""Reachability gate (sec. 5 gate 3) and the shared initial arm configuration.

1. Solve IK (SAPIEN pinocchio, from several seeds) for the shared start TCP pose and save `start_qpos`.
2. For each condition, sample the TCP/tool poses needed for a lift/transfer and check for an IK solution that is
   collision-free against step and ground (penetration from PhysX contacts at that configuration).
   With a tool, the TCP pose is derived from the frozen grasp so that the tool's functional-region center reaches
   each key point with the tool held level (pitch varied over a small set).
Writes reach_preflight.json (all samples) and updates start_qpos in grasp_preflight.json.

  PYTHONPATH=src python experiments/basketball_step/preflight_reach.py [--start-only]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
import sapien
import torch
from transforms3d.euler import euler2mat
from transforms3d.quaternions import mat2quat, quat2mat

import bstep.env as E
from bdex.robots.xarm7_gripper import ARM_JOINTS

EXP = E.EXP
OUT = EXP / "reach_preflight.json"


def tcp_start_pose():
    r = E.TASK["robot"]
    # approach (TCP z) = +x world (toward the step), jaw closing axis (TCP y) = +z world, TCP x = y cross z = +y world
    Rm = np.stack([[0, 1.0, 0], [0, 0, 1.0], [1.0, 0, 0]], axis=1)
    return np.asarray(r["start_tcp_pos"], dtype=float), Rm


class IK:
    def __init__(self, env):
        self.u = env.unwrapped
        self.robot = self.u.agent.robot
        self.pin = self.robot._objs[0].create_pinocchio_model()
        self.tcp_idx = [l.name for l in self.robot.get_links()].index("tcp")
        self.arm_idx = self.u.agent.joint_index(ARM_JOINTS)
        self.mask = np.zeros(self.robot.max_dof, dtype=int)
        self.mask[self.arm_idx] = 1
        self.T_base = self.robot.pose.to_transformation_matrix()[0].cpu().numpy()

    def solve(self, p, Rm, seeds, q_rest):
        T = np.eye(4)
        T[:3, :3], T[:3, 3] = Rm, p
        Tb = np.linalg.inv(self.T_base) @ T
        pose = sapien.Pose(p=Tb[:3, 3], q=mat2quat(Tb[:3, :3]))
        best = None
        for s in seeds:
            q0 = q_rest.copy()
            q0[self.arm_idx] = s
            q, ok, err = self.pin.compute_inverse_kinematics(self.tcp_idx, pose, initial_qpos=q0, active_qmask=self.mask, max_iterations=400)
            if ok:
                lo, hi = self.robot.get_qlimits()[0].cpu().numpy().T
                if np.all(q[self.arm_idx] >= lo[self.arm_idx] - 1e-4) and np.all(q[self.arm_idx] <= hi[self.arm_idx] + 1e-4):
                    cost = np.linalg.norm(np.angle(np.exp(1j * (q[self.arm_idx] - q_rest[self.arm_idx]))))
                    if best is None or cost < best[1]:
                        best = (q, cost)
        return None if best is None else best[0]


def penetration(u, qpos, tool_pose=None) -> dict:
    """Deepest penetration between robot/tool and step/ground at a static configuration (PhysX contacts)."""
    u.agent.robot.set_qpos(torch.as_tensor(qpos, dtype=torch.float32)[None])
    u.agent.robot.set_qvel(torch.zeros(1, u.agent.robot.max_dof))
    if u.tool is not None and tool_pose is not None:
        u.tool.set_pose(sapien.Pose(p=tool_pose[:3], q=tool_pose[3:]))
    u.scene.px.timestep  # noqa
    u.scene.step()
    worst = {}
    names_env = {"step", "ground"}
    for c in u.scene.get_contacts():
        n0, n1 = c.bodies[0].entity.name, c.bodies[1].entity.name
        if not ({n0, n1} & names_env):
            continue
        other = n1 if n0 in names_env else n0
        if other.startswith("ball"):
            continue
        sep = min(pt.separation for pt in c.points) if c.points else 0.0
        worst[other] = min(worst.get(other, 0.0), sep)
    return {k: float(v) for k, v in worst.items() if v < -0.003}


def seeds(rng, n=24):
    lo = np.array([-3.0, -2.0, -3.0, -0.19, -3.0, -1.69, -3.0])
    hi = -lo
    hi[3], hi[5] = 3.9, 3.1
    base = [np.zeros(7), E.np.array([0.0, -0.4, 0.0, 0.6, 0.0, 1.0, 0.0])]
    return base + [rng.uniform(lo, hi) for _ in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-only", action="store_true")
    a = ap.parse_args()
    rng = np.random.RandomState(0)
    pre = E.load_preflight()
    env = gym.make("BasketballStep-v0", condition="bare_gripper", num_envs=1, obs_mode="state", control_mode="pd_joint_pos", ball_away=True)
    env.reset(seed=0)
    ik = IK(env)
    u = env.unwrapped
    q_rest = np.zeros(u.agent.robot.max_dof)
    p0, R0 = tcp_start_pose()
    q = ik.solve(p0, R0, seeds(rng, 64), q_rest)
    if q is None:
        sys.exit("start pose unreachable")
    pen = penetration(u, q)
    print("start_qpos", np.round(q, 3).tolist(), "penetration", pen)
    pre["start_qpos"] = q.tolist()
    pre["start_tcp"] = dict(p=p0.tolist(), R=R0.tolist())
    (EXP / "grasp_preflight.json").write_text(json.dumps(pre, indent=2))
    if a.start_only:
        return
    env.close()

    report = {}
    for cond in ["bare_gripper", "skillet", "spatula", "plate"]:
        env = gym.make("BasketballStep-v0", condition=cond, num_envs=1, obs_mode="state", control_mode="pd_joint_pos", ball_away=True)
        env.reset(seed=0)
        u = env.unwrapped
        ik = IK(env)
        g = u.geom
        xb = g.x_edge - g.R - E.TASK["ball"]["start_gap"]
        if cond == "bare_gripper":   # fingertip (TCP) key points on the ball surface and over the platform
            keys = {"ball_low_back": [xb - g.R - 0.01, 0, 0.04], "ball_low_side": [xb, -g.R - 0.01, 0.05],
                    "ball_equator_back": [xb - g.R - 0.01, 0, g.R], "riser_top_edge": [g.x_edge - 0.02, 0, g.H + 0.05],
                    "platform_deposit": [g.x_t, 0, g.H + 2 * g.R + 0.02], "platform_low": [g.x_t, -g.R - 0.01, g.H + 0.05]}
            T_tcp_tool = None
        else:                         # functional-region center key points (tool held level, pitch varied)
            sel = pre["selected"][cond]
            Tt = np.eye(4)
            Tt[:3, 3] = sel["T_tcp_tool"][:3]
            Tt[:3, :3] = quat2mat(sel["T_tcp_tool"][3:])
            T_tcp_tool = Tt
            keys = {"under_ball_side": [xb, -0.02, 0.01], "under_ball_back": [xb - 0.05, 0, 0.01],
                    "lift_mid": [xb, 0, 0.12], "riser_top": [g.x_edge - g.R, 0, g.H + 0.01],
                    "platform_deposit": [g.x_t, 0, g.H + 0.01], "platform_far": [g.x_t + 0.05, 0, g.H + 0.01]}
            T_start_tool = np.eye(4)
            T_start_tool[:3, :3], T_start_tool[:3, 3] = R0, p0
            T_start_tool = T_start_tool @ Tt                  # tool pose at the start configuration
            c_local = np.asarray(u.tool_meta["functional_region"]["center"])
        res = {}
        for k, pt in keys.items():
            found = None
            for pitch in (0.0, -0.25, 0.25, -0.5, 0.5):
                for yaw in (0.0, -0.4, 0.4):
                    Rw = euler2mat(pitch, 0, yaw, "sxyz")
                    if T_tcp_tool is None:
                        Rt, pt_tcp = Rw @ R0, np.asarray(pt)
                    else:
                        R_tool = Rw @ T_start_tool[:3, :3]
                        p_tool = np.asarray(pt) - R_tool @ c_local
                        Tw = np.eye(4)
                        Tw[:3, :3], Tw[:3, 3] = R_tool, p_tool
                        Ttcp = Tw @ np.linalg.inv(T_tcp_tool)
                        Rt, pt_tcp = Ttcp[:3, :3], Ttcp[:3, 3]
                    qk = ik.solve(pt_tcp, Rt, seeds(rng, 10) + [np.asarray(pre["start_qpos"])[:7]], np.asarray(pre["start_qpos"]))
                    if qk is None:
                        continue
                    tool_pose = None
                    if T_tcp_tool is not None:
                        Tw = np.eye(4)
                        Tw[:3, :3], Tw[:3, 3] = Rt, pt_tcp
                        Tw = Tw @ T_tcp_tool
                        tool_pose = np.concatenate([Tw[:3, 3], mat2quat(Tw[:3, :3])])
                    pen = penetration(u, qk, tool_pose)
                    if not pen:
                        found = dict(pitch=pitch, yaw=yaw, qpos=np.round(qk, 4).tolist())
                        break
                    found = found or dict(pitch=pitch, yaw=yaw, collision=pen)
                if found and "qpos" in found:
                    break
            res[k] = dict(point=pt, reachable=bool(found and "qpos" in found), **(found or {}))
            print(cond, k, "OK" if res[k]["reachable"] else f"FAIL {found}")
        report[cond] = res
        env.close()
    OUT.write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
